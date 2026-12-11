"""Clean the raw New Orleans 311 files and write one tidy table plus a cleaning log.

Input : data/raw/nola311_2024.csv, data/raw/nola311_2025.csv
Output: data/clean/nola311_clean.csv      (one row per service request)
        results/cleaning_log.md           (every rule, with how many rows it touched)

Usage:  python3 python/clean_data.py
Needs:  pandas
"""
import os
import re

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = [os.path.join(ROOT, "data", "raw", f) for f in ("nola311_2024.csv", "nola311_2025.csv")]
OUT = os.path.join(ROOT, "data", "clean", "nola311_clean.csv")
LOG = os.path.join(ROOT, "results", "cleaning_log.md")

AS_OF = pd.Timestamp("2026-12-11")   # the day the data was downloaded

AGENCY_FIX = {
    "Department of Parks & Parkway": "Department of Parks & Parkways",
    "Office of Risk Managment": "Office of Risk Management",
    "Office Of Homeless Services And Strategy": "Office of Homeless Services and Strategy",
}

STATUS_FIX = {
    "Question Answered.": "Question Answered",
    "Not Enough Information- Resubmittal Required": "Not Enough Information - Resubmittal Required",
    "Not Enough Information-Resubmittal Required": "Not Enough Information - Resubmittal Required",
    "Referred to external agency": "Referred to External Agency",
    "Referred to property owner.": "Referred to Property Owner",
    "Duplicate": "Duplicate Request",
    "Sent to Contractor": "Assigned to Contractor",
    "Additional Information Requested": "Additional information requested from citizen",
}

# What finally happened to the request, in 7 plain groups.
OUTCOME_BY_STATUS = {
    "Resolved": "Resolved", "Completed": "Resolved", "Closed": "Resolved",
    "Question Answered": "Resolved", "Processed": "Resolved", "Captured by Project": "Resolved",
    "Misplaced Citizen Reunited": "Resolved", "Misplaced Citizen Found": "Resolved",
    "Alive & Well (Confirmed By Phone)": "Resolved", "Located at Hospital": "Resolved",
    "Deceased - Contact Coroner for Further Info": "Resolved",
    "Duplicate Request": "Duplicate",
    "Invalid Request": "Invalid / no action", "Invalid Case": "Invalid / no action",
    "Unfounded": "Invalid / no action", "GOA - Gone on Arrival": "Invalid / no action",
    "Ineligible": "Invalid / no action", "Canceled By Citizen": "Invalid / no action",
    "Not Enough Information - Resubmittal Required": "Needs more information",
    "Additional information requested from citizen": "Needs more information",
    "Need Further Information from Resident": "Needs more information",
    "Wrong Agency": "Referred elsewhere",
    "Pending": "Closed, no result recorded", "Inspected": "Closed, no result recorded", "Scheduled": "Closed, no result recorded",
    "Scheduled for Inspection": "Closed, no result recorded", "Scheduled for Repair": "Closed, no result recorded",
    "Reviewed": "Closed, no result recorded", "Reopen": "Closed, no result recorded", "Stump": "Closed, no result recorded",
    "Assigned to Contractor": "Closed, no result recorded",
}
# For requests handed to a contractor, the contractor's own answer is the real outcome.
OUTCOME_BY_CONTRACTOR = {
    "Completed": "Resolved", "Resolve Issues": "Resolved",
    "Invalid": "Invalid / no action", "Invalid Request": "Invalid / no action",
    "Invalid Pick-Up": "Invalid / no action", "Trash Cart Not Curbside": "Invalid / no action",
    "Duplicate": "Duplicate",
    "Additional information required from resident": "Needs more information",
    "Referred to External Agency": "Referred elsewhere",
    "Not for Richards for CNO": "Referred elsewhere",
    "Reviewed": "Closed, no result recorded",
}

log = []


def note(rule, n, detail=""):
    log.append((rule, n, detail))


def clean_address(a: str):
    a = re.sub(r"\s+", " ", a).strip()
    a = re.sub(r",\s*New Orleans,\s*Louisiana,?\s*\d{5}$", "", a, flags=re.I)
    if a == "" or a.upper() in ("NEW ORLEANS,LA", "NEW ORLEANS, LA") or a.startswith("&"):
        return None
    return a.upper()


def main() -> None:
    parts = [pd.read_csv(p, dtype=str, keep_default_na=False) for p in RAW]
    df = pd.concat(parts, ignore_index=True)
    note("Rows read from the two raw files", len(df),
         " + ".join(f"{len(p):,}" for p in parts))
    dupes = df.duplicated("service_request").sum()
    note("Duplicate Service Request numbers", int(dupes), "none removed" if dupes == 0 else "removed")
    df = df.drop_duplicates("service_request")

    # 1. Trim stray spaces and tab characters in every text column
    changed = 0
    for c in df.columns:
        s = df[c].str.replace(r"\s+", " ", regex=True).str.strip()
        changed += int((s != df[c]).sum())
        df[c] = s
    note("Text cells with extra spaces or tab characters trimmed", changed,
         "e.g. 'Sewerage & Water Board ' and a tab at the end of the Hurricane Francine type")

    # 2. Agency names spelled more than one way
    n = int(df["responsible_agency"].isin(AGENCY_FIX).sum())
    df["responsible_agency"] = df["responsible_agency"].replace(AGENCY_FIX)
    note("Agency names standardized", n, "e.g. 'Parks & Parkway' -> 'Parks & Parkways'")
    n = int((df["responsible_agency"] == "").sum())
    df.loc[df["responsible_agency"] == "", "responsible_agency"] = "Unknown"
    note("Blank agency set to 'Unknown'", n)

    # 3. Status labels spelled more than one way
    n = int(df["status"].isin(STATUS_FIX).sum())
    df["status"] = df["status"].replace(STATUS_FIX)
    note("Status labels standardized", n, "e.g. 'Question Answered.' -> 'Question Answered'")

    # 4. One outcome group per request
    outcome = df["status"].map(OUTCOME_BY_STATUS)
    outcome = outcome.where(~df["status"].str.startswith("Referred"), "Referred elsewhere")
    by_contractor = df["contractor_action"].map(OUTCOME_BY_CONTRACTOR)
    use_c = (df["status"] == "Assigned to Contractor") & by_contractor.notna()
    outcome = outcome.where(~use_c, by_contractor)
    note("Outcome taken from the contractor's answer (status was 'Assigned to Contractor')", int(use_c.sum()))
    still_open = df["request_status"] == "Pending"
    outcome = outcome.where(~still_open, "Still open")
    outcome = outcome.fillna("Unknown")
    df["outcome"] = outcome
    note("Requests still open on the download day (outcome 'Still open')", int(still_open.sum()))
    note("Outcome 'Unknown' (blank status)", int((outcome == "Unknown").sum()))

    # 5. Dates. The closed time is stored about 5-6 hours early (hour-of-day check in the README),
    #    so it is shifted forward by New Orleans's offset from UTC.
    created = pd.to_datetime(df["date_created"])
    closed_raw = pd.to_datetime(df["case_close_date"].replace("", None))
    closed = (closed_raw.dt.tz_localize("America/Chicago", ambiguous="NaT", nonexistent="shift_forward")
              .dt.tz_convert("UTC").dt.tz_localize(None))
    note("Close times shifted forward by New Orleans's UTC offset (5 or 6 hours)", int(closed.notna().sum()))
    date_only = closed_raw.dt.strftime("%H:%M:%S").isin(["18:00:00", "19:00:00"])
    note("Close times that are really a date only (midnight)", int(date_only.sum()))

    is_closed = df["request_status"] == "Closed"
    closed_no_date = is_closed & closed.isna()
    note("Closed requests with no close date (days to close left blank)", int(closed_no_date.sum()),
         "almost all Abandoned Vehicles")
    open_with_date = ~is_closed & closed.notna()
    note("Open requests that still carry a close date (close date ignored)", int(open_with_date.sum()))
    closed = closed.where(is_closed)

    days = (closed - created).dt.total_seconds() / 86400
    before = days < 0
    note("Close date earlier than the created date (days to close left blank)", int(before.sum()))
    days = days.where(~before)

    df["created_at"] = created.dt.strftime("%Y-%m-%d %H:%M:%S")
    df["closed_at"] = closed.dt.strftime("%Y-%m-%d %H:%M:%S")
    df["created_date"] = created.dt.strftime("%Y-%m-%d")
    df["created_year"] = created.dt.year
    df["created_month"] = created.dt.strftime("%Y-%m")
    df["created_weekday"] = created.dt.day_name()
    df["created_hour"] = created.dt.hour
    df["days_to_close"] = days.round(2)
    df["open_days_as_of"] = ((AS_OF - created).dt.total_seconds() / 86400).where(~is_closed).round(1)
    df["close_quality"] = "ok"
    df.loc[~is_closed, "close_quality"] = "still open"
    df.loc[closed_no_date, "close_quality"] = "no close date"
    df.loc[is_closed & before, "close_quality"] = "close before create"

    # 6. Location
    n = int((df["address_councildis"] == "").sum())
    df.loc[df["address_councildis"] == "", "address_councildis"] = "Unknown"
    note("Blank council district set to 'Unknown'", n)
    lat = pd.to_numeric(df["latitude"]); lon = pd.to_numeric(df["longitude"])
    bad = (lat == 0) | (lon == 0)
    note("Map points at 0,0 (not geocoded) set to blank", int(bad.sum()))
    df["latitude"] = lat.where(~bad).round(6)
    df["longitude"] = lon.where(~bad).round(6)
    addr = df["final_address"].map(clean_address)
    note("Addresses that are blank, only 'New Orleans,LA', or missing a street set to blank",
         int(addr.isna().sum()))
    df["address_clean"] = addr

    out = df.rename(columns={
        "address_councildis": "council_district", "final_address": "address_raw",
        "status": "status_detail", "request_status": "request_status",
    })[[
        "service_request", "request_type", "request_reason", "responsible_agency",
        "created_at", "closed_at", "created_date", "created_year", "created_month",
        "created_weekday", "created_hour", "request_status", "status_detail",
        "contractor", "contractor_action", "outcome", "days_to_close", "open_days_as_of",
        "close_quality", "council_district", "address_clean", "latitude", "longitude",
    ]]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    out.to_csv(OUT, index=False)
    note("Rows written to data/clean/nola311_clean.csv", len(out))

    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "w", encoding="utf-8") as f:
        f.write("# Cleaning log\n\nGenerated by `python/clean_data.py`. Every number is counted by the script.\n\n")
        f.write("| # | Rule | Rows | Note |\n|---:|---|---:|---|\n")
        for i, (rule, n, d) in enumerate(log, 1):
            f.write(f"| {i} | {rule} | {n:,} | {d} |\n")
    print(open(LOG, encoding="utf-8").read())


if __name__ == "__main__":
    main()
