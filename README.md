# daily

A repo that grows by one day at a time. Three things accumulate here:

1. **Snapshots** (`data/`): a long-running record of prices and conditions that are hard
   to reconstruct later. Gas, groceries, mortgage rates, a few markets, and local
   weather for Hendersonville, TN.
2. **The manual** (`manual/`): a plain-text reference library of practical how-to pages
   (home, car, food, first aid, money, tools). One new page per day, meant to be
   useful offline and without any AI.
3. **Morning prayer** (`prayer/`): a short daily prayer guide following the F260
   Bible reading plan (CSB), written each morning around 5am Central.

Everything is plain text: CSV and Markdown. No build step, no dependencies. Open
it in any editor, grep it, or load the CSV into a spreadsheet.

## Layout

```
data/
  snapshots.csv     one row per observation (long format, append-only)
  SOURCES.md        what each series is, where it comes from, how often it updates
log/YYYY/MM/        one short note per day: what was captured, what was missing
manual/
  README.md         index of every page, grouped by section
  TOPICS.md         queue of upcoming topics (checked off as written)
  <section>/<slug>.md
prayer/
  README.md         what the prayer guides are and their format
  YYYY/MM/YYYY-MM-DD.md  one guide per morning
rollups/YYYY-MM.md  monthly summary: min/max/change for each series, pages written
ROUTINE.md          the exact steps the nightly job follows (the morning prayer
                    task is separate; see prayer/README.md)
```

## Reading the data

`data/snapshots.csv` columns:

| column | meaning |
|---|---|
| `captured_on` | date the row was recorded |
| `as_of` | date the source says the value applies to (may lag: CPI is monthly, mortgage weekly) |
| `category` | `gas`, `grocery`, `mortgage`, `market`, `weather` |
| `item` | short series id, e.g. `regular_tn_avg` (see `data/SOURCES.md`) |
| `value` | number only |
| `unit` | e.g. `usd_per_gal`, `pct`, `degF` |
| `region` | `US`, `TN`, `South`, `Nashville_metro`, `Hendersonville_TN` |
| `source_url` | where the number came from |
| `notes` | anything worth knowing (conditions text, caveats) |

A series is only appended when its `as_of` date is newer than the last row for
that item, so weekly and monthly series don't produce duplicate rows.

To pull one series into a spreadsheet: filter on `item`, plot `value` against `as_of`.

## Caveats

- Entries are gathered and written by an automated assistant from the linked
  sources. Numbers are copied from those sources, not estimated. If a value
  couldn't be found that day, it's skipped and noted in that day's log.
  Nothing is filled in.
- Manual pages draw on the sources listed at the bottom of each page. For anything
  safety-critical (electrical, gas, medical), treat them as a starting point
  and check the source.
