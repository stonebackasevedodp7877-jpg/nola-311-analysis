#!/usr/bin/env bash
# =============================================================================
# New Orleans 311 analysis - one-command runner
#   STEP 1  download 2024-2025 requests from data.nola.gov  -> data/raw/
#   STEP 2  clean them                                       -> data/clean/, results/cleaning_log.md,
#           and test the close-time offset                  -> results/time_offset_check.txt
#   STEP 3  load MySQL, run data-quality checks and 11 business questions -> results/
#   STEP 4  draw the summary image                           -> dashboard/dashboard.png
#   STEP 5  build the Excel workbook (needs LibreOffice for the pivot tables)
# Needs: python3 with pandas + matplotlib, MySQL 8.0 server and client, LibreOffice (step 5 only).
# One-time MySQL login setup (keeps your password out of this project):
#     mysql_config_editor set --login-path=local --host=localhost --user=root --password
# =============================================================================
set -euo pipefail
cd "$(dirname "$0")"
[ -d /usr/local/mysql/bin ] && export PATH="/usr/local/mysql/bin:$PATH"
MYSQL_CMD="${MYSQL_CMD:-mysql --login-path=local}"
step() { printf '\n========== %s ==========\n' "$1"; }

step "STEP 1  Download"
if [ -f data/raw/nola311_2024.csv ] && [ -f data/raw/nola311_2025.csv ]; then
    echo "data/raw already has the 2024 and 2025 files; skipping download."
else
    python3 python/download_data.py
fi

step "STEP 2  Clean"
python3 python/clean_data.py > /dev/null && echo "Saved data/clean/nola311_clean.csv and results/cleaning_log.md"
python3 python/check_time_offset.py > /dev/null && echo "Saved results/time_offset_check.txt"

step "STEP 3  MySQL"
$MYSQL_CMD -e "SET GLOBAL local_infile = 1;"
$MYSQL_CMD < sql/01_schema.sql
$MYSQL_CMD --local-infile=1 --table < sql/02_load_data.sql
$MYSQL_CMD --table < sql/03_data_quality.sql      > results/data_quality_output.txt
$MYSQL_CMD --table < sql/04_business_questions.sql > results/business_questions_output.txt
echo "Saved results/data_quality_output.txt and results/business_questions_output.txt"

step "STEP 4  Summary image"
python3 python/build_dashboard.py

step "STEP 5  Excel workbook"
python3 python/build_excel.py
if command -v soffice > /dev/null; then
    soffice --headless --invisible --norestore --accept="socket,host=localhost,port=2002;urp;" &
    LO_PID=$!
    python3 python/add_pivots_libreoffice.py
    kill "$LO_PID" 2> /dev/null || true
    rm -f excel/_stage1.xlsx
else
    echo "LibreOffice not found: excel/_stage1.xlsx has the data, formulas and charts but no pivot tables."
fi
step "Done"
