# Nightly routine

This is what the scheduled job does each night. Edit this file to change its behavior;
the job reads it fresh every run.

Run date = the current date in America/Chicago.

## 1. Snapshots → `data/snapshots.csv`

For each series in `data/SOURCES.md`:

1. First read `data/raw/latest.json` and the files in `data/raw/latest/`. A GitHub Actions
   workflow (`.github/workflows/fetch-sources.yml`) downloads them at 02:15 and 17:15 UTC
   from FRED (S&P 500, bitcoin, USD/EUR, mortgage rates), the BLS API (groceries), and the
   NWS API (BNA climate reports, Hendersonville forecast). Check `fetched_at_utc` and each
   source's `ok` flag. If the file is older than ~24 hours or a source shows `ok: false`, log it
   and use step 1b for that series. FRED observations listed with a date count as explicit
   values, so fill every dated observation newer than the last row, not just the latest.
   For the BNA climate report, use the final report (issued the next morning) where one exists.
   Skip a precipitation value shown as `MM` (missing). A trailing `R` means a record: drop
   the `R` from the value and note it.
1b. Gas: weekly EIA/BLS gas series are in the fetch file. For the AAA series, use
   `data/raw/latest/aaa_newsroom_tn.txt` (the newest AAA Tennessee release, usually Monday) when
   its date is newer than the last row; AAA's price page blocks GitHub's servers.
   For anything still not covered, open
   the listed source page directly (WebFetch). Fall back to a web search only if the
   page fails, and only accept a value that has an explicit date on it.
2. Read the value and the date the source says it applies to (`as_of`).
3. Append a row **only if** `as_of` is newer than the latest existing row for that
   `item` + `region`. Weekly/monthly series will usually be skipped. That's expected.
4. Never estimate, interpolate, or carry a value forward. If it can't be found, skip it
   and say so in the daily log.
5. Keep the CSV valid: quote any `notes` field containing a comma.

## 2. One manual page → `manual/`

1. Take the first unchecked topic in `manual/TOPICS.md`. In winter, a seasonal topic
   further down may go first.
2. Research it from reputable sources (government agencies, university extension services,
   manufacturer docs, Red Cross, etc.). Two or more sources.
3. Write `manual/<section>/<slug>.md` using the template below. Aim for something you could
   follow with dirty hands and no internet: short steps, specific numbers, warnings
   up front. 300–900 words.
4. Check the topic off in `TOPICS.md` and add the page to `manual/README.md` under its section.
5. When fewer than 15 topics remain unchecked, add 20 more varied practical topics
   to the end of the queue.

Page template:

```markdown
# <Title>

> One-sentence summary of when you'd need this.

**Safety:** <only if relevant>

**You'll need:** <tools/materials>

## Steps / Key facts
...

## When to call a pro / get help
...

---
Sources: <linked list>
Written: YYYY-MM-DD
```

## 3. Daily log → `log/YYYY/MM/YYYY-MM-DD.md`

A few lines: rows appended (count and notable moves, e.g. "TN gas −3¢ vs last row"),
series skipped and why, manual page written. No commentary beyond that.

## 4. Monthly rollup (on the 1st of each month) → `rollups/YYYY-MM.md`

For the month just ended: for each series, the first value, last value, min, max, and change.
Compute these from the CSV with code; don't do the arithmetic by hand. Also list the
manual pages written that month.

## 5. Commit

One commit per run on `main`: `daily: YYYY-MM-DD` (add `+ rollup YYYY-MM` when
applicable). Push. If the push is rejected, pull with rebase and push again. Never
force-push.
