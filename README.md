# New Orleans 311 Service Requests: Data Cleaning, SQL and Excel Analysis

An analysis of **188,919 real 311 service requests** made to the City of New Orleans in 2024 and 2025: what residents ask for, how long the city takes to respond, where requests get stuck, and what the data itself gets wrong. Cleaned with **Python (pandas)**, analyzed with **MySQL** (11 business questions) and summarized in an **Excel workbook** with pivot tables and charts.

**Interactive version:** [live Tableau dashboard](https://public.tableau.com/app/profile/shuchen.meng/viz/NewOrleans311ServiceRequests2024-2025/NewOrleans311ServiceRequests2024-2025) · built in [nola-311-tableau-dashboard](https://github.com/stonebackasevedodp7877-jpg/nola-311-tableau-dashboard)

## Key findings

- **The city's close times are stored 5-6 hours too early.** 14,697 requests looked closed *before* they were opened. The gap is exactly 5 hours in summer and 6 hours in winter, the same as Central Time's offset from UTC, so it looks like a time-zone conversion error (my inference; the city does not document it). After the fix only 97 such rows remain. [Evidence](#the-close-time-problem)
- **Trash/Recycling is 54.9% of all requests** and closes in a median of **3.4 days**; streetlights take a median of **114.7 days**, street signs 96.1.
- **About 3 in 10 road and streetlight requests are duplicates** (29.2% and 28.0%): one address had 150 road requests in 8 months.
- **Utility Pole requests have no responsible agency:** 1,343 requests, **99.3% still open**.
- **15,389 requests from 2024-2025 were still open** in December 2026; requests overall fell 10.4% from 2024 to 2025.

![Summary](dashboard/dashboard.png)

## The problem

New Orleans publishes every 311 request (potholes, missed trash pick-ups, broken streetlights). A city manager would ask:

1. **What do residents need most**, and is demand going up or down?
2. **How fast does each department respond**, and what is stuck?
3. **How much of the work is wasted** on duplicate or invalid requests?
4. **Can the data be trusted** as published?

## Tools

- **Python 3 (pandas)** to clean the data, and matplotlib for the summary image
- **MySQL 8.0** for data-quality checks and the analysis (CTEs, window functions, CASE, running totals, medians with `ROW_NUMBER`)
- **Excel** (built with openpyxl + LibreOffice): COUNTIFS / AVERAGEIFS summary tables, 3 pivot tables, 3 charts

## Repository layout

```
python/download_data.py        download 2024-2025 from data.nola.gov
python/clean_data.py           cleaning rules -> data/clean/, results/cleaning_log.md
python/check_time_offset.py    tests the close-time offset by season -> results/time_offset_check.txt
sql/01_schema.sql              raw and clean tables
sql/02_load_data.sql           LOAD DATA for both
sql/03_data_quality.sql        6 data-quality checks on the raw data
sql/04_business_questions.sql  11 business questions (Q1-Q11)
python/build_dashboard.py      dashboard/dashboard.png
python/build_excel.py          Excel step 1: data, formula tables, charts
python/add_pivots_libreoffice.py  Excel step 2: pivot tables, recalculation
excel/NOLA_311_Analysis.xlsx   the workbook, built by run_project.sh (13 MB, not stored in this repo)
docs/data_dictionary.md        every column of the cleaned table
run_project.sh                 runs everything in order
```

## How to run

```bash
python3 -m pip install pandas matplotlib openpyxl
mysql_config_editor set --login-path=local --host=localhost --user=root --password   # once
bash run_project.sh
```

The Excel pivot tables need LibreOffice (`soffice`) and its Python `uno` module; without them the script still builds the data, formula tables and charts.

## Data

- **Source:** City of New Orleans open data portal, [311 OPCD Calls (2012-Present)](https://data.nola.gov/d/2jgv-pqrq), dataset `2jgv-pqrq`, public domain (CC0). No sign-in needed.
- **Scope:** requests created 1 Jan 2024 - 31 Dec 2025, downloaded 11 Dec 2026: 99,630 in 2024 and 89,289 in 2025. 14 of the source's columns.
- `python/download_data.py` downloads the same files. The full files are not in this repo because of their size (46 MB); a 2,000-row random sample of the cleaned table is in [`data/nola311_clean_sample_2000.csv`](data/nola311_clean_sample_2000.csv), and `run_project.sh` rebuilds the full cleaned table.
- **Excel workbook:** `excel/NOLA_311_Analysis.xlsx` (13 MB, full cleaned table + 3 pivot tables + 3 charts) is not stored here because of its size. `run_project.sh` rebuilds it (step 5, `python/build_excel.py` and `python/add_pivots_libreoffice.py`); its key figures are in the findings below and in the [Tableau dashboard](https://public.tableau.com/app/profile/shuchen.meng/viz/NewOrleans311ServiceRequests2024-2025/NewOrleans311ServiceRequests2024-2025).

## Cleaning: what was wrong and what I did

Every rule and the number of rows it touched is in [`results/cleaning_log.md`](results/cleaning_log.md), produced by [`python/clean_data.py`](python/clean_data.py). The main ones:

| Problem found | Rows | Fix |
|---|---:|---|
| **Close times stored 5-6 hours early.** Requests are created mostly 8 AM-5 PM, but "closed" times peak at 3-10 AM, and 14,697 requests appear closed *before* they were created. | 165,526 close times | Shifted forward by New Orleans's offset from UTC. Afterwards close times peak during office hours and only 97 requests close before they open. |
| Requests marked Closed with no close date (7,910 of them abandoned-vehicle cases) | 8,104 | Kept, but left out of time-to-close numbers |
| Same agency or status spelled several ways (`Parks & Parkway` / `Parks & Parkways`, `Question Answered.` / `Question Answered`, three spellings of `Not Enough Information - Resubmittal Required`) | 784 agency + 1,673 status | Standardized |
| Stray spaces and tab characters in text | 1,494 cells | Trimmed |
| Blank agency or council district | 1,368 / 652 | Set to `Unknown` so they still count |
| Map points at latitude 0, longitude 0 | 609 | Set to blank |
| 47 detailed status labels (plus blanks) | all | Grouped into 8 plain outcomes; for work sent to a contractor, the contractor's answer (Completed / Invalid / Duplicate) decides the outcome |

The time-zone fix is explained in the next section.

## The close-time problem

Three pieces of evidence, all reproducible:

1. **Hour of day** ([`sql/03_data_quality.sql`](sql/03_data_quality.sql), DQ4): requests are created mostly 8 AM-5 PM, but raw close times peak at 3-10 AM, when offices are closed.
2. **Impossible order** (DQ5): 14,697 requests are closed before they were created.
3. **The size of the gap follows daylight saving time** ([`python/check_time_offset.py`](python/check_time_offset.py), output in [`results/time_offset_check.txt`](results/time_offset_check.txt)). Counting closed requests whose close time is still before their created time after adding N hours:

| Season | +4 h | +5 h | +6 h |
|---|---:|---:|---:|
| Summer (May-Sep, Central Daylight Time, UTC-5) | 3,830 | **1** | 1 |
| Winter (Dec-Feb, Central Standard Time, UTC-6) | 2,587 | 2,064 | **43** |

In summer the problem disappears at exactly 5 hours, in winter at exactly 6: the offset between Central Time and UTC. So the close times look like local times that went through one extra time-zone conversion. This is an inference from the data, not something the city documents. `python/clean_data.py` adds New Orleans's real UTC offset for each date (5 or 6 hours); afterwards close times peak during office hours and only 97 requests close before they open.

**Why it matters:** without the fix, the 14,697 "negative" requests (mostly quick, same-day closes) either distort averages or have to be thrown away. Throwing them away raises the median time to close from 5.0 to 5.8 days, so the city would look slower than it is.

## Findings in detail

All numbers come from [`sql/04_business_questions.sql`](sql/04_business_questions.sql); the full output is in [`results/business_questions_output.txt`](results/business_questions_output.txt). Time-to-close uses only requests with a trustworthy close date.

**Demand (Q1-Q3)**
- Requests fell **10.4%**, from 99,630 in 2024 to 89,289 in 2025.
- **Trash/Recycling is 54.9%** of all requests, and the top 5 types make up **82.7%**. Inside trash, **42.3%** are requests for a large-item pick-up.
- Hurricane Francine (September 2024) nearly tripled tree requests: **593** in September 2024 against 203 in September 2025 (Q11).

**Speed (Q5-Q7)**
- Sanitation is fast: trash requests close in a **median of 3.4 days**, 74.0% within a week.
- Other work is slow: median **114.7 days** for streetlights (8.4% within a week), 96.1 for street signs, 52.0 for drainage.
- Public Works handled 45,870 requests; **7,796 (17.0%) are still open**. Parks & Parkways has 24.8% still open.
- Council districts get similar service (4.2-5.8 median days); District E has the most requests (22.6%, 70.3% of them trash) and the fewest still open (4.8%, against 8.6-9.5% elsewhere).

**Waste and stuck work (Q4, Q9, Q10)**
- Only **60.4%** of requests end as resolved. 7.2% are duplicates and 8.9% invalid.
- Duplicates are concentrated: **29.2% of Roads and Streets** and **28.0% of Streetlights** requests are duplicates. One address, 1312 Milan St, received 150 road requests between January and August 2024, all marked duplicate.
- **35.4%** of requests with a usable address come from an address that reported the same type of problem 3 or more times.
- **15,389** requests from 2024-2025 were still open on 11 Dec 2026. Roads and Streets has the most (3,149), open for 718 days on average.
- **Utility Pole requests have no responsible agency:** 1,343 requests, 1,334 (99.3%) still open (Q10b). They appear to fall between departments.

**Data quality (DQ6)**
- Old requests are closed in batches: on 24 Jul 2025, 4,134 requests were closed, 1,297 of them over a year old. This makes "days to close" look worse than the day-to-day work, so medians are used instead of averages.

## Recommendations

1. **Give Utility Pole requests an owner.** 99.3% are still open because no agency is assigned.
2. **Link duplicates at intake.** When a new road or streetlight request matches an open one at the same address, attach it to the open case instead of creating a new one; this would remove roughly 3 in 10 of those requests.
3. **Clear the two-year backlog** in Public Works and Parks & Parkways, and publish an expected response time for each request type.
4. **Fix the data at the source:** store close times in the same time zone as created times, and require a close date when a case is closed.

## How I checked the numbers

- Row counts: 99,630 + 89,289 = 188,919, the same as the city's own API count for the date range; no duplicate request numbers.
- Medians and percentages from SQL were recalculated in pandas and match.
- Every formula cell in the Excel Summary sheet was compared with pandas; each pivot table totals 188,919.

## Inspiration and credits

I searched GitHub for earlier 311 projects before starting. No code was copied; these shaped the questions:

- [codefornola/311](https://github.com/codefornola/311) (MIT): Code for New Orleans' 311 app, which listed "median time, types that stay open the longest" as an analysis idea.
- [nukesf/nyc-311-sql-analysis](https://github.com/nukesf/nyc-311-sql-analysis): a NYC 311 SQL analysis whose structure (a data-quality step, a running-total Pareto, repeat locations) I adapted to New Orleans. It has no license, so only the ideas were used.

All code, cleaning rules and findings in this repository are my own.

## Author

**Iris Meng** · M.S. Computer Science, Alcorn State University (December 2026) · New Orleans, LA

[GitHub profile](https://github.com/stonebackasevedodp7877-jpg) · [Tableau Public](https://public.tableau.com/app/profile/shuchen.meng)

More of my projects:

- [Clinic Operations Analysis](https://github.com/stonebackasevedodp7877-jpg/clinic-data-analysis): MySQL, Python, query tuning
- [Pet Care Database Migration](https://github.com/stonebackasevedodp7877-jpg/petcare-db-migration): MySQL design, migration, reconciliation
- [New Orleans 311 Tableau Dashboard](https://github.com/stonebackasevedodp7877-jpg/nola-311-tableau-dashboard): Tableau
- [Online Store Customer Analysis](https://github.com/stonebackasevedodp7877-jpg/ecommerce-customer-analysis): pandas, cohorts, RFM, SQL cross-check
