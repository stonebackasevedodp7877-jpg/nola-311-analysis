# Data dictionary: `service_requests` (data/clean/nola311_clean.csv)

One row per 311 service request created between 2024-01-01 and 2025-12-31. 188,919 rows.

| Column | Type | Meaning |
|---|---|---|
| service_request | text, key | the city's request number, e.g. `2024-1058393` |
| request_type | text | broad category, e.g. `Trash/Recycling` (36 values) |
| request_reason | text | detail inside the type, e.g. `Request a Large Item Pick Up` (120 values) |
| responsible_agency | text | city department that owns the request; `Unknown` when blank in the source |
| created_at | datetime | when the request was made (New Orleans local time) |
| closed_at | datetime | when it was closed, corrected for the 5-6 hour shift; blank if open or missing |
| created_date / created_year / created_month / created_weekday / created_hour | derived | parts of created_at, for grouping |
| request_status | text | `Closed` or `Pending` (still open on the download day) |
| status_detail | text | the city's detailed status, with spelling variants merged |
| contractor / contractor_action | text | for work sent to a contractor: who, and what they reported |
| outcome | text | what finally happened, 8 groups: Resolved, Invalid / no action, Still open, Referred elsewhere, Duplicate, Closed no result recorded, Needs more information, Unknown |
| days_to_close | number | days from created to closed; blank when the close date is missing or earlier than the created date |
| open_days_as_of | number | for open requests: days open on 2026-12-11 |
| close_quality | text | `ok`, `still open`, `no close date`, `close before create`; only `ok` rows are used for time-to-close |
| council_district | text | A-E, or `Unknown` |
| address_clean | text | address in capitals, city/state/ZIP suffix removed; blank when unusable |
| latitude / longitude | number | map point; blank when the source had 0,0 |

## Source columns not kept
The source also has map projection coordinates (X, Y), empty geocoder columns and computed region IDs. They were not downloaded.
