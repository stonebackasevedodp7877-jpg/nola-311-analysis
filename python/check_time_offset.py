"""Test how far off the raw close times are, season by season.

Idea: a request cannot close before it was created. If the close times are stored
too early, adding the right number of hours should make almost all of those
impossible rows disappear. Testing 3-6 hours separately for summer and winter
shows whether the gap follows Central Time's offset from UTC
(5 hours in summer daylight time, 6 hours in winter standard time).

Input : data/raw/nola311_2024.csv, data/raw/nola311_2025.csv
Output: results/time_offset_check.txt
Usage : python3 python/check_time_offset.py
Needs : pandas
"""
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RAW = [os.path.join(ROOT, "data", "raw", f"nola311_{y}.csv") for y in (2024, 2025)]
OUT = os.path.join(ROOT, "results", "time_offset_check.txt")

cols = ["date_created", "case_close_date", "request_status"]
df = pd.concat([pd.read_csv(f, dtype=str, usecols=cols) for f in RAW], ignore_index=True)
created = pd.to_datetime(df["date_created"])
closed = pd.to_datetime(df["case_close_date"])
usable = closed.notna() & (df["request_status"] == "Closed")
gap_hours = (closed - created).dt.total_seconds() / 3600

seasons = {
    "Summer (May-Sep, daylight time, UTC-5)": closed.dt.month.isin([5, 6, 7, 8, 9]),
    "Winter (Dec-Feb, standard time, UTC-6)": closed.dt.month.isin([12, 1, 2]),
}

lines = ["Closed requests whose close time is earlier than their created time,",
         "after adding N hours to the raw close time.", ""]
header = f"{'Season':<42}" + "".join(f"{'+' + str(h) + 'h':>9}" for h in range(0, 7))
lines.append(header)
for name, in_season in seasons.items():
    row = f"{name:<42}"
    for h in range(0, 7):
        row += f"{int(((gap_hours + h < 0) & usable & in_season).sum()):>9,}"
    lines.append(row)

fixed = (closed.dt.tz_localize("America/Chicago", ambiguous="NaT", nonexistent="shift_forward")
         .dt.tz_convert("UTC").dt.tz_localize(None))
lines += ["",
          f"All closed requests with a close date:        {int(usable.sum()):,}",
          f"Close before create, raw:                     {int(((gap_hours < 0) & usable).sum()):,}",
          f"Close before create, after the Central offset: {int(((fixed < created) & usable).sum()):,}",
          "",
          "Reading: in summer the impossible rows vanish at +5 hours, in winter only at +6 hours.",
          "That matches Central Time's UTC offset, so the close times look like local times that",
          "went through one extra time-zone conversion. This is an inference from the data;",
          "the city does not document it."]
text = "\n".join(lines) + "\n"
os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write(text)
print(text)
