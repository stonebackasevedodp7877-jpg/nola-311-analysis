-- =============================================================================
-- Data-quality checks on the RAW file, before any cleaning.
-- Each check says what is wrong and how many rows have it.
-- =============================================================================
USE nola311;

-- DQ1. Blank or missing values in the columns the analysis needs
SELECT
    COUNT(*)                                                    AS total_rows,
    SUM(case_close_date = '')                                   AS no_close_date,
    SUM(case_close_date = '' AND request_status = 'Closed')     AS closed_but_no_close_date,
    SUM(responsible_agency = '')                                AS no_agency,
    SUM(address_councildis = '')                                AS no_council_district,
    SUM(latitude IN ('0', '0.0') OR longitude IN ('0', '0.0'))  AS map_point_zero,
    SUM(TRIM(final_address) IN ('', 'New Orleans,LA'))          AS address_blank_or_city_only
FROM raw_requests;

-- DQ2. The same agency written in different ways (spaces, spelling)
SELECT responsible_agency, CONCAT('[', responsible_agency, ']') AS shown_with_brackets, COUNT(*) AS n_rows
FROM raw_requests
WHERE responsible_agency LIKE 'Sewerage%' OR responsible_agency LIKE '%Parkway%'
   OR responsible_agency LIKE '%Risk Man%'
GROUP BY responsible_agency
ORDER BY responsible_agency;

-- DQ3. Status labels that differ only by punctuation or capital letters
SELECT LOWER(REGEXP_REPLACE(status, '[^A-Za-z]', '')) AS same_after_cleanup,
       GROUP_CONCAT(DISTINCT CONCAT('"', status, '"') SEPARATOR '  |  ') AS spellings_found,
       COUNT(*) AS n_rows
FROM raw_requests
GROUP BY same_after_cleanup
HAVING COUNT(DISTINCT status) > 1
ORDER BY n_rows DESC;

-- DQ4. Close time looks shifted: most requests are created in office hours,
--      but most are closed between 3 and 10 AM. Count by hour of day.
SELECT h.hour_of_day,
       SUM(CAST(SUBSTRING(r.date_created, 12, 2) AS UNSIGNED) = h.hour_of_day)          AS created_in_hour,
       SUM(r.case_close_date <> ''
           AND CAST(SUBSTRING(r.case_close_date, 12, 2) AS UNSIGNED) = h.hour_of_day) AS closed_in_hour
FROM raw_requests r
JOIN (WITH RECURSIVE hrs AS (SELECT 0 AS hour_of_day UNION ALL SELECT hour_of_day + 1 FROM hrs WHERE hour_of_day < 23)
      SELECT hour_of_day FROM hrs) h
GROUP BY h.hour_of_day
ORDER BY h.hour_of_day;

-- DQ5. Effect of the shift: close date earlier than the created date, before and after the fix
SELECT
    SUM(case_close_date <> '' AND STR_TO_DATE(LEFT(case_close_date, 19), '%Y-%m-%dT%H:%i:%s')
                                < STR_TO_DATE(LEFT(date_created, 19), '%Y-%m-%dT%H:%i:%s'))  AS raw_close_before_create
FROM raw_requests;
SELECT COUNT(*) AS cleaned_close_before_create
FROM service_requests WHERE close_quality = 'close before create';

-- DQ6. Big batches of old requests closed on the same day (clean-up days, not real work speed)
SELECT DATE(closed_at) AS close_day, COUNT(*) AS closed_that_day,
       SUM(days_to_close > 365) AS of_which_older_than_1_year
FROM service_requests
WHERE closed_at IS NOT NULL
GROUP BY DATE(closed_at)
ORDER BY of_which_older_than_1_year DESC
LIMIT 10;
