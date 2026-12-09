#!/usr/bin/env python3
"""Download source data for the nightly routine (run by GitHub Actions).

Writes data/raw/latest.json (a summary per source: fetch time, status, and the
newest observations with their dates) plus raw copies under data/raw/latest/.
It never edits data/snapshots.csv. The nightly routine reads these files and
decides what to append, following ROUTINE.md.

Standard library only.
"""
import datetime as dt
import html
import json
import os
import re
import sys
import traceback
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(ROOT, "data", "raw", "latest")
UA_API = "mayorbyrne-daily-snapshots (github.com/mayorbyrne/daily)"
UA_BROWSER = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
LAT, LON = "36.3048", "-86.62"
NOW = dt.datetime.now(dt.timezone.utc)


def get(url, ua=UA_API, accept="*/*", data=None, ctype=None, timeout=60):
    headers = {"User-Agent": ua, "Accept": accept}
    if ctype:
        headers["Content-Type"] = ctype
    req = urllib.request.Request(url, data=data, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read().decode("utf-8", errors="replace")


def save(name, text):
    with open(os.path.join(RAW, name), "w", encoding="utf-8") as f:
        f.write(text)


def html_to_text(s):
    s = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"(?i)<br\s*/?>|</(p|div|tr|li|h\d|table)>", "\n", s)
    s = re.sub(r"(?i)</t[dh]>", " | ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = re.sub(r"[ \t\r\f\v]+", " ", s)
    s = re.sub(r"\n\s*\n+", "\n", s)
    return s.strip()


# ---------------------------------------------------------------- sources

def fred():
    out = {}
    start = (NOW - dt.timedelta(days=60)).date().isoformat()
    for sid in ["SP500", "CBBTCUSD", "DEXUSEU", "MORTGAGE30US", "MORTGAGE15US",
                "GASREGW", "GASDESW"]:
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={start}"
        try:
            status, text = get(url, accept="text/csv")
            save(f"fred_{sid}.csv", text)
            rows = [l.split(",") for l in text.strip().splitlines()[1:]]
            obs = [{"date": d, "value": v} for d, v in rows if v not in ("", ".")]
            out[sid] = {"ok": True, "url": url, "http": status,
                        "latest": obs[-1] if obs else None, "recent": obs[-10:]}
        except Exception as e:
            out[sid] = {"ok": False, "url": url, "error": repr(e)}
    return out


BLS_SERIES = {
    "APU0000708111": ("eggs_grade_a_large_doz", "US"),
    "APU0300708111": ("eggs_grade_a_large_doz", "South"),
    "APU0000709112": ("milk_whole_gal", "US"),
    "APU0300709112": ("milk_whole_gal", "South"),
    "APU0000702111": ("bread_white_lb", "US"),
    "APU0300702111": ("bread_white_lb", "South"),
    "APU0000703112": ("ground_beef_100pct_lb", "US"),
    "APU0300703112": ("ground_beef_100pct_lb", "South"),
    "APU000074714": ("gasoline_regular_bls", "US"),
    "APU030074714": ("gasoline_regular_bls", "South"),
}


def bls():
    url = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
    y = NOW.year
    body = json.dumps({"seriesid": list(BLS_SERIES), "startyear": str(y - 1),
                       "endyear": str(y)}).encode()
    try:
        status, text = get(url, data=body, ctype="application/json",
                           accept="application/json")
        save("bls.json", text)
        j = json.loads(text)
        series = {}
        for s in j.get("Results", {}).get("series", []):
            item, region = BLS_SERIES.get(s["seriesID"], (s["seriesID"], "?"))
            data = [d for d in s.get("data", []) if d.get("period", "").startswith("M")
                    and d["period"] != "M13" and d.get("value") not in ("-", "")]
            data.sort(key=lambda d: (d["year"], d["period"]))
            latest = data[-1] if data else None
            series[s["seriesID"]] = {
                "item": item, "region": region,
                "latest": ({"month": f"{latest['year']}-{latest['period'][1:]}",
                            "value": latest["value"]} if latest else None)}
        return {"ok": j.get("status") == "REQUEST_SUCCEEDED", "url": url, "http": status,
                "status": j.get("status"), "message": j.get("message"), "series": series}
    except Exception as e:
        return {"ok": False, "url": url, "error": repr(e)}


def nws_cli():
    url = "https://api.weather.gov/products/types/CLI/locations/BNA"
    try:
        _, text = get(url, accept="application/ld+json")
        items = json.loads(text).get("@graph", [])
        products = []
        for it in items[:12]:
            _, ptext = get(it["@id"], accept="application/ld+json")
            p = json.loads(ptext)
            products.append({"id": it["@id"], "issuanceTime": p.get("issuanceTime"),
                             "productText": p.get("productText", "")})
        save("nws_cli_bna.txt", "\n\n==========\n\n".join(
            f"{p['id']}\nissuanceTime: {p['issuanceTime']}\n\n{p['productText']}"
            for p in products))
        summary = []
        for p in products:
            t = p["productText"]
            m = re.search(r"CLIMATE SUMMARY FOR ([A-Z]+ \d+ \d{4})", t)
            summary.append({"issuanceTime": p["issuanceTime"],
                            "summary_for": m.group(1) if m else None})
        return {"ok": bool(products), "url": url, "products": summary,
                "note": "full text in data/raw/latest/nws_cli_bna.txt"}
    except Exception as e:
        return {"ok": False, "url": url, "error": repr(e)}


def nws_forecast():
    url = f"https://api.weather.gov/points/{LAT},{LON}"
    try:
        _, text = get(url, accept="application/geo+json")
        props = json.loads(text)["properties"]
        furl = props["forecast"]
        _, ftext = get(furl, accept="application/geo+json")
        save("nws_forecast.json", ftext)
        fp = json.loads(ftext)["properties"]
        periods = [{k: p.get(k) for k in ("name", "startTime", "isDaytime", "temperature",
                                         "temperatureUnit", "shortForecast", "detailedForecast")}
                   for p in fp.get("periods", [])[:4]]
        alerts = []
        try:
            _, atext = get(f"https://api.weather.gov/alerts/active?point={LAT},{LON}",
                           accept="application/geo+json")
            alerts = [{"event": a["properties"].get("event"),
                       "headline": a["properties"].get("headline")}
                      for a in json.loads(atext).get("features", [])]
        except Exception as e:
            alerts = [{"error": repr(e)}]
        loc = props.get("relativeLocation", {}).get("properties", {})
        return {"ok": True, "url": furl, "point": f"{LAT},{LON}",
                "relative_location": f"{loc.get('city')}, {loc.get('state')}",
                "updateTime": fp.get("updateTime"), "generatedAt": fp.get("generatedAt"),
                "periods": periods, "alerts": alerts}
    except Exception as e:
        return {"ok": False, "url": url, "error": repr(e)}


def aaa():
    url = "https://gasprices.aaa.com/?state=TN"
    try:
        status, text = get(url, ua=UA_BROWSER, accept="text/html")
        plain = html_to_text(text)
        save("aaa_tn.txt", plain)
        m = re.search(r"Price as of\s*([0-9/]+)", plain)
        return {"ok": True, "url": url, "http": status,
                "price_as_of": m.group(1) if m else None,
                "note": "page text in data/raw/latest/aaa_tn.txt"}
    except Exception as e:
        return {"ok": False, "url": url, "error": repr(e)}


EIA_SERIES = {
    "EMM_EPMR_PTE_NUS_DPG": ("regular_weekly", "US"),
    "EMM_EPMR_PTE_R20_DPG": ("regular_weekly", "PADD2_Midwest"),
    "EMD_EPD2D_PTE_NUS_DPG": ("diesel_weekly", "US"),
    "EMD_EPD2D_PTE_R20_DPG": ("diesel_weekly", "PADD2_Midwest"),
}
MONTHS = {m: i for i, m in enumerate(
    "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}


def eia():
    """EIA weekly retail prices (Monday). Tennessee is in PADD 2 (Midwest)."""
    out = {}
    for sid, (item, region) in EIA_SERIES.items():
        url = f"https://www.eia.gov/dnav/pet/hist/LeafHandler.ashx?n=PET&s={sid}&f=W"
        try:
            status, text = get(url, ua=UA_BROWSER, accept="text/html")
            plain = html_to_text(text)
            save(f"eia_{sid}.txt", plain[-6000:])
            obs = []
            # Table rows look like: "2026-Dec | 12/01 | 3.123 | 12/08 | 3.100 | ..."
            for m in re.finditer(r"(\d{4})-([A-Z][a-z]{2})((?:\s*\|\s*\d{2}/\d{2}\s*\|\s*[0-9.]*)+)", plain):
                year = int(m.group(1))
                for md, val in re.findall(r"(\d{2}/\d{2})\s*\|\s*([0-9.]+)", m.group(3)):
                    mo, day = map(int, md.split("/"))
                    y = year + (1 if MONTHS[m.group(2)] == 1 and mo == 12 else 0) - (
                        1 if MONTHS[m.group(2)] == 12 and mo == 1 else 0)
                    y = year if mo == MONTHS[m.group(2)] else y
                    obs.append({"date": f"{y:04d}-{mo:02d}-{day:02d}", "value": val})
            obs.sort(key=lambda o: o["date"])
            out[sid] = {"ok": bool(obs), "url": url, "http": status, "item": item,
                        "region": region, "latest": obs[-1] if obs else None,
                        "recent": obs[-6:]}
        except Exception as e:
            out[sid] = {"ok": False, "url": url, "item": item, "region": region,
                        "error": repr(e)}
    return out


def aaa_newsroom():
    """AAA Tennessee weekly release (Mondays): TN and metro averages."""
    base = "https://newsroom.acg.aaa.com"
    tried = []
    for url in [base + "/?s=tn+gas+prices", base + "/", base + "/feed/"]:
        try:
            status, text = get(url, ua=UA_BROWSER, accept="text/html,application/xml")
        except Exception as e:
            tried.append({"url": url, "error": repr(e)})
            continue
        links = []
        for href in re.findall(r'(?:href="|<link>)((?:https?://newsroom\.acg\.aaa\.com)?/tn-gas-prices[^"<#?]*)', text):
            href = href if href.startswith("http") else base + href
            if href not in links:
                links.append(href)
        tried.append({"url": url, "http": status, "links_found": len(links)})
        if not links:
            continue
        _, page = get(links[0], ua=UA_BROWSER, accept="text/html")
        plain = html_to_text(page)
        save("aaa_newsroom_tn.txt", plain)
        m = re.search(r"([A-Z][a-z]+\.? \d{1,2}, \d{4})", plain)
        return {"ok": True, "url": links[0], "found_via": url, "other_links": links[1:5],
                "date_text": m.group(1) if m else None, "tried": tried,
                "note": "release text in data/raw/latest/aaa_newsroom_tn.txt"}
    try:
        _, home = get(base + "/", ua=UA_BROWSER, accept="text/html")
        save("aaa_newsroom_home_debug.txt", html_to_text(home)[:4000] + "\n\nHREFS:\n" +
             "\n".join(sorted(set(re.findall(r'href="([^"]+)"', home)))[:300]))
    except Exception:
        pass
    return {"ok": False, "error": "no tn-gas-prices link found", "tried": tried}

def main():
    os.makedirs(RAW, exist_ok=True)
    result = {"fetched_at_utc": NOW.isoformat(timespec="seconds")}
    for name, fn in [("fred", fred), ("bls", bls), ("nws_cli_bna", nws_cli),
                     ("nws_forecast", nws_forecast), ("aaa_tn", aaa),
                     ("eia_gas", eia), ("aaa_newsroom_tn", aaa_newsroom)]:
        try:
            result[name] = fn()
        except Exception:
            result[name] = {"ok": False, "error": traceback.format_exc()}
    with open(os.path.join(ROOT, "data", "raw", "latest.json"), "w") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(json.dumps({k: (v.get("ok") if isinstance(v, dict) else v)
                      for k, v in result.items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
