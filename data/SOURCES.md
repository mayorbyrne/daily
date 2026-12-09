# Series and sources

Preferred source per series. Use the listed page directly, not a search
result: search snippets are often stale. Record the `as_of` date the source shows.

| item | category | region | unit | source | updates |
|---|---|---|---|---|---|
| `regular_us_avg` | gas | US | usd_per_gal | https://gasprices.aaa.com/?state=TN | daily |
| `regular_tn_avg` | gas | TN | usd_per_gal | https://gasprices.aaa.com/?state=TN | daily |
| `regular_nashville` | gas | Nashville_metro | usd_per_gal | https://gasprices.aaa.com/?state=TN | daily |
| `diesel_nashville` | gas | Nashville_metro | usd_per_gal | https://gasprices.aaa.com/?state=TN | daily |
| `regular_weekly` | gas | US, PADD2_Midwest | usd_per_gal | EIA weekly retail (automated fetch; `EMM_EPMR_PTE_NUS_DPG`, `EMM_EPMR_PTE_R20_DPG`); FRED `GASREGW` backup for US | weekly (Mon) |
| `diesel_weekly` | gas | US, PADD2_Midwest | usd_per_gal | EIA weekly retail (automated fetch; `EMD_EPD2D_PTE_NUS_DPG`, `EMD_EPD2D_PTE_R20_DPG`); FRED `GASDESW` backup for US | weekly (Mon) |
| `gasoline_regular_bls` | gas | US, South | usd_per_gal | BLS average price (automated fetch; `APU000074714`, `APU030074714`) | monthly (~10th) |
| `eggs_grade_a_large_doz` | grocery | US, South | usd_per_dozen | https://www.bls.gov/regions/mid-atlantic/data/averageretailfoodandenergyprices_usandsouth_table.htm | monthly (~10th) |
| `milk_whole_gal` | grocery | US, South | usd_per_gal | same BLS table | monthly |
| `bread_white_lb` | grocery | US, South | usd_per_lb | same BLS table | monthly |
| `ground_beef_100pct_lb` | grocery | US, South | usd_per_lb | same BLS table | monthly |
| `fixed_30yr` | mortgage | US | pct | https://www.freddiemac.com/pmms (or FRED `MORTGAGE30US`) | weekly (Thu) |
| `fixed_15yr` | mortgage | US | pct | https://www.freddiemac.com/pmms (or FRED `MORTGAGE15US`) | weekly (Thu) |
| `sp500_close` | market | US | index_pts | https://fred.stlouisfed.org/series/SP500 | trading days (lags 1–2 days) |
| `btc_usd` | market | US | usd | https://fred.stlouisfed.org/series/CBBTCUSD | daily (lags 1 day) |
| `usd_per_eur` | market | US | usd_per_eur | https://fred.stlouisfed.org/series/DEXUSEU | weekly-ish (lags ~1 week) |
| `obs_high` / `obs_low` / `obs_precip_in` | weather | Nashville_BNA | degF / in | NWS daily climate report for Nashville (CLI BNA): https://forecast.weather.gov/product.php?site=OHX&issuedby=BNA&product=CLI | daily (yesterday's observations) |
| `fcst_tonight_low` / `fcst_next_high` | weather | Hendersonville_TN | degF | https://forecast.weather.gov/MapClick.php?lat=36.3048&lon=-86.62&FcstType=text | several times a day |

Notes:
- Automated fetch: `scripts/fetch_sources.py` (run by GitHub Actions) saves these to
  `data/raw/latest.json` and `data/raw/latest/`:
  FRED `SP500`, `CBBTCUSD`, `DEXUSEU`, `MORTGAGE30US`, `MORTGAGE15US` (fredgraph.csv);
  BLS API series `APU0000708111`/`APU0300708111` (eggs), `APU0000709112`/`APU0300709112` (milk),
  `APU0000702111`/`APU0300702111` (bread), `APU0000703112`/`APU0300703112` (ground beef);
  NWS API CLI products for BNA (last 12) and the forecast for point 36.3048,-86.62.
  EIA weekly gas/diesel (US and PADD 2 Midwest; Tennessee is in PADD 2), FRED `GASREGW`/`GASDESW`,
  BLS `APU000074714`/`APU030074714` (gasoline). The AAA price page returns HTTP 403 to GitHub's
  servers, but the newest AAA Tennessee weekly release (Mondays, found via the newsroom RSS feed)
  is saved to `data/raw/latest/aaa_newsroom_tn.txt` with its date. Use it for `regular_tn_avg` /
  `regular_nashville` (and US/diesel if it gives exact values) when it's newer than the last row.
- Observed weather (what actually happened) is worth more long-term than
  forecasts. Forecasts are kept as context, with conditions text in `notes`.
- BLS has no Oct 2025 data because of the 2025 lapse in appropriations.
- Adding a series: add a row here, then start appending. Don't backfill
  unless the source gives an explicit historical value and date.
