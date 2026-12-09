# Expected outputs for the three questions (screenshot reference)

Fetched live from the published Gold materialized views on 2026-12-09. Each
screenshot's numbers must match these exactly. The same values are independently
cross-checked in `docs/evidence/dq07_gold_cross_implementation_validation.csv`
(SQL vs PySpark, zero mismatches).

## Q1 — US population mean and std dev, 2013–2018

Query: `SELECT * FROM main.rearc_quest.gold_population_stats_2013_2018`
(1 row)

| mean_population | stddev_population | first_year | last_year | years_count |
| --- | --- | --- | --- | --- |
| 322881748.17 | 4474712.10 | 2013 | 2018 | 6 |

## Q2 — Best year per series (year with the highest summed quarterly output)

Row count: **283 series** (verify with `SELECT COUNT(*) FROM
main.rearc_quest.gold_best_year_per_series`). The full 283-row result is too
long to mirror here; the top 10 by quarterly_sum are below, and the top of the
rows must match exactly.

| series_id | best_year | quarterly_sum | series_title |
| --- | --- | --- | --- |
| PRS84006054 | 2025 | 95020.742 | Value-added output for the Business sector, Level (Billions of current dollars) |
| PRS85006054 | 2025 | 94206.547 | Value-added output for the Nonfarm business sector, Level (Billions of current dollars) |
| PRS88003054 | 2025 | 62946.824 | Value-added output for the Nonfinancial corporate sector, Level (Billions of current dollars) |
| PRS84006064 | 2025 | 51337.252 | Labor compensation for the Business sector, Level (Billions of current dollars) |
| PRS85006064 | 2025 | 51079.228 | Labor compensation for the Nonfarm business sector, Level (Billions of current dollars) |
| PRS84006084 | 2025 | 43683.49 | Nonlabor payments for the Business sector, Level (Billions of current dollars) |
| PRS85006084 | 2025 | 43127.319 | Nonlabor payments for the Nonfarm business sector, Level (Billions of current dollars) |
| PRS88003064 | 2025 | 35247.175 | Labor compensation for the Nonfinancial corporate sector, Level (Billions of current dollars) |
| PRS88003084 | 2025 | 27699.649 | Nonlabor payments for the Nonfinancial corporate sector, Level (Billions of current dollars) |
| PRS88003184 | 2025 | 10689.743 | Profits for the Nonfinancial corporate sector, Level (Billions of current dollars) |

## Q3 — PRS30006032 Q01 observations vs annual US population

Query: `SELECT * FROM main.rearc_quest.gold_prs30006032_q01_vs_population
ORDER BY year` (31 rows, 1995–2025, all population_source = worldbank; series
PRS30006032 = hourly compensation for the Business sector)

| year | q01_value | annual_population | population_source |
| --- | --- | --- | --- |
| 1995 | 0.0 | 266278000 | worldbank |
| 1996 | -4.2 | 269394000 | worldbank |
| 1997 | 2.8 | 272657000 | worldbank |
| 1998 | 0.9 | 275854000 | worldbank |
| 1999 | -4.1 | 279040000 | worldbank |
| 2000 | 0.5 | 282162411 | worldbank |
| 2001 | -6.3 | 284968955 | worldbank |
| 2002 | -6.6 | 287625193 | worldbank |
| 2003 | -5.7 | 290107933 | worldbank |
| 2004 | 2.0 | 292805298 | worldbank |
| 2005 | -0.5 | 295516599 | worldbank |
| 2006 | 1.8 | 298379912 | worldbank |
| 2007 | -0.8 | 301231207 | worldbank |
| 2008 | -3.5 | 304093966 | worldbank |
| 2009 | -21.0 | 306771529 | worldbank |
| 2010 | 3.2 | 309378227 | worldbank |
| 2011 | 1.5 | 311839461 | worldbank |
| 2012 | 2.5 | 314339099 | worldbank |
| 2013 | 0.5 | 316726282 | worldbank |
| 2014 | -0.1 | 319257560 | worldbank |
| 2015 | -1.7 | 321815121 | worldbank |
| 2016 | -1.4 | 324353340 | worldbank |
| 2017 | 0.9 | 326608609 | worldbank |
| 2018 | 0.5 | 328529577 | worldbank |
| 2019 | -1.6 | 330226227 | worldbank |
| 2020 | -7.0 | 331578104 | worldbank |
| 2021 | 0.5 | 332100166 | worldbank |
| 2022 | 5.3 | 333996304 | worldbank |
| 2023 | 0.5 | 336755052 | worldbank |
| 2024 | -0.7 | 340003797 | worldbank |
| 2025 | -0.6 | 341784857 | worldbank |

Sanity anchors a reviewer can spot in a screenshot: the 2009 recession dip
(-21.0) and the 2022 spike (+5.3) in Q3, and the steady population climb from
266.3M to 341.8M across the 31 years.
