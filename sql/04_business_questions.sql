-- =============================================================================
-- New Orleans 311 service requests, 2024-2025: 11 business questions (Q1-Q11)
-- Table: service_requests (cleaned). "Today" = 2026-12-11, the download day.
-- Time-to-close numbers use only requests with a trustworthy close date
-- (close_quality = 'ok'); see results/cleaning_log.md.
-- =============================================================================
USE nola311;

-- Q1. How many requests came in each year, and did volume go up or down?
SELECT created_year,
       COUNT(*) AS requests,
       ROUND(100 * (COUNT(*) - LAG(COUNT(*)) OVER (ORDER BY created_year))
                 / LAG(COUNT(*)) OVER (ORDER BY created_year), 1) AS pct_change_vs_prior_year
FROM service_requests
GROUP BY created_year
ORDER BY created_year;

-- Q1b. Requests per month (for the trend line)
SELECT created_month, COUNT(*) AS requests
FROM service_requests
GROUP BY created_month
ORDER BY created_month;

-- Q2. Which request types make up most of the work? (Pareto: running share)
WITH by_type AS (
    SELECT request_type, COUNT(*) AS requests
    FROM service_requests
    GROUP BY request_type
)
SELECT request_type,
       requests,
       ROUND(100 * requests / SUM(requests) OVER (), 1)                           AS pct_of_all,
       ROUND(100 * SUM(requests) OVER (ORDER BY requests DESC, request_type)
                 / SUM(requests) OVER (), 1)                                      AS running_pct
FROM by_type
ORDER BY requests DESC
LIMIT 12;

-- Q3. Inside Trash/Recycling (the biggest type), what are people asking for?
SELECT request_reason,
       COUNT(*) AS requests,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct_of_trash
FROM service_requests
WHERE request_type = 'Trash/Recycling'
GROUP BY request_reason
ORDER BY requests DESC
LIMIT 8;

-- Q4. What finally happened to the requests? Overall, then for the 8 biggest types.
SELECT outcome,
       COUNT(*) AS requests,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM service_requests
GROUP BY outcome
ORDER BY requests DESC;

WITH top_types AS (
    SELECT request_type FROM service_requests
    GROUP BY request_type ORDER BY COUNT(*) DESC LIMIT 8
)
SELECT s.request_type,
       COUNT(*)                                                               AS requests,
       ROUND(100 * AVG(s.outcome = 'Resolved'), 1)                            AS pct_resolved,
       ROUND(100 * AVG(s.outcome = 'Duplicate'), 1)                           AS pct_duplicate,
       ROUND(100 * AVG(s.outcome = 'Invalid / no action'), 1)                 AS pct_invalid,
       ROUND(100 * AVG(s.outcome = 'Referred elsewhere'), 1)                  AS pct_referred,
       ROUND(100 * AVG(s.outcome = 'Still open'), 1)                          AS pct_still_open
FROM service_requests s
JOIN top_types t USING (request_type)
GROUP BY s.request_type
ORDER BY requests DESC;

-- Q5. How long does it take to close a request? Median, 90th percentile and
--     share closed within 7 days, for the 10 biggest types.
WITH valid AS (
    SELECT request_type, days_to_close,
           ROW_NUMBER() OVER (PARTITION BY request_type ORDER BY days_to_close) AS rn,
           COUNT(*)     OVER (PARTITION BY request_type)                        AS n
    FROM service_requests
    WHERE close_quality = 'ok'
),
top_types AS (
    SELECT request_type FROM service_requests
    GROUP BY request_type ORDER BY COUNT(*) DESC LIMIT 10
)
SELECT v.request_type,
       MAX(v.n)                                                         AS closed_with_valid_date,
       ROUND(AVG(CASE WHEN v.rn IN (FLOOR((v.n + 1) / 2), CEIL((v.n + 1) / 2))
                      THEN v.days_to_close END), 1)                     AS median_days,
       MAX(CASE WHEN v.rn = CEIL(0.9 * v.n) THEN v.days_to_close END)   AS p90_days,
       ROUND(100 * AVG(v.days_to_close <= 7), 1)                        AS pct_within_7_days
FROM valid v
JOIN top_types t USING (request_type)
GROUP BY v.request_type
ORDER BY median_days;

-- Q6. Agencies with 1,000+ requests: how fast, and how much is still open?
WITH valid AS (
    SELECT responsible_agency, days_to_close,
           ROW_NUMBER() OVER (PARTITION BY responsible_agency ORDER BY days_to_close) AS rn,
           COUNT(*)     OVER (PARTITION BY responsible_agency)                        AS n
    FROM service_requests
    WHERE close_quality = 'ok'
),
med AS (
    SELECT responsible_agency,
           AVG(CASE WHEN rn IN (FLOOR((n + 1) / 2), CEIL((n + 1) / 2)) THEN days_to_close END) AS median_days,
           AVG(days_to_close <= 7) AS share_7d
    FROM valid GROUP BY responsible_agency
)
SELECT s.responsible_agency,
       COUNT(*)                                          AS requests,
       ROUND(m.median_days, 1)                           AS median_days_to_close,
       ROUND(100 * m.share_7d, 1)                        AS pct_closed_within_7_days,
       SUM(s.request_status = 'Pending')                 AS still_open,
       ROUND(100 * AVG(s.request_status = 'Pending'), 1) AS pct_still_open
FROM service_requests s
JOIN med m USING (responsible_agency)
GROUP BY s.responsible_agency, m.median_days, m.share_7d
HAVING COUNT(*) >= 1000
ORDER BY requests DESC;

-- Q7. Council districts: who asks for what, and whose requests stay open?
WITH valid AS (
    SELECT council_district, days_to_close,
           ROW_NUMBER() OVER (PARTITION BY council_district ORDER BY days_to_close) AS rn,
           COUNT(*)     OVER (PARTITION BY council_district)                        AS n
    FROM service_requests WHERE close_quality = 'ok'
),
med AS (
    SELECT council_district,
           AVG(CASE WHEN rn IN (FLOOR((n + 1) / 2), CEIL((n + 1) / 2)) THEN days_to_close END) AS median_days
    FROM valid GROUP BY council_district
)
SELECT s.council_district,
       COUNT(*)                                                AS requests,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1)        AS pct_of_all,
       ROUND(100 * AVG(s.request_type = 'Trash/Recycling'), 1) AS pct_trash,
       ROUND(m.median_days, 1)                                 AS median_days_to_close,
       SUM(s.request_status = 'Pending')                       AS still_open,
       ROUND(100 * AVG(s.request_status = 'Pending'), 1)       AS pct_still_open
FROM service_requests s
JOIN med m USING (council_district)
GROUP BY s.council_district, m.median_days
ORDER BY s.council_district;

-- Q8. When do people make requests? By weekday, and the busiest hours.
SELECT created_weekday,
       COUNT(*) AS requests,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM service_requests
GROUP BY created_weekday
ORDER BY FIELD(created_weekday, 'Monday','Tuesday','Wednesday','Thursday','Friday','Saturday','Sunday');

SELECT CASE WHEN created_hour BETWEEN 8 AND 16 THEN '8 AM - 4:59 PM'
            WHEN created_hour BETWEEN 17 AND 22 THEN '5 PM - 10:59 PM'
            ELSE '11 PM - 7:59 AM' END AS time_of_day,
       COUNT(*) AS requests,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM service_requests
GROUP BY time_of_day
ORDER BY requests DESC;

-- Q9. Repeat locations: the same address reporting the same type of problem 3+ times.
--     Family Reunification is left out: those requests came from one emergency
--     event on Bourbon Street on 1-3 January 2025, not from a lasting local problem.
WITH loc AS (
    SELECT address_clean, request_type, COUNT(*) AS requests
    FROM service_requests
    WHERE address_clean IS NOT NULL AND request_type <> 'Family Reunification'
    GROUP BY address_clean, request_type
)
SELECT COUNT(*)                                                        AS address_type_pairs,
       SUM(requests >= 3)                                              AS pairs_with_3_plus,
       SUM(CASE WHEN requests >= 3 THEN requests ELSE 0 END)           AS requests_from_those_pairs,
       ROUND(100 * SUM(CASE WHEN requests >= 3 THEN requests ELSE 0 END) / SUM(requests), 1)
                                                                       AS pct_of_requests_with_address
FROM loc;

SELECT address_clean, request_type, COUNT(*) AS requests,
       SUM(outcome = 'Duplicate') AS marked_duplicate,
       MIN(created_date) AS first_request, MAX(created_date) AS last_request
FROM service_requests
WHERE address_clean IS NOT NULL AND request_type <> 'Family Reunification'
GROUP BY address_clean, request_type
ORDER BY requests DESC
LIMIT 10;

-- Q10. The backlog: requests still open on 2026-12-11, by how long they have waited.
SELECT request_type,
       COUNT(*)                                     AS still_open,
       SUM(open_days_as_of < 365)                   AS under_1_year,
       SUM(open_days_as_of >= 365 AND open_days_as_of < 730) AS one_to_2_years,
       SUM(open_days_as_of >= 730)                  AS over_2_years,
       ROUND(AVG(open_days_as_of))                  AS avg_days_open
FROM service_requests
WHERE request_status = 'Pending'
GROUP BY request_type
ORDER BY still_open DESC
LIMIT 8;

-- Q10b. Requests with no responsible agency: do they ever get closed?
SELECT request_type,
       COUNT(*)                          AS requests_without_agency,
       SUM(request_status = 'Pending')   AS still_open,
       ROUND(100 * AVG(request_status = 'Pending'), 1) AS pct_still_open
FROM service_requests
WHERE responsible_agency = 'Unknown'
GROUP BY request_type
ORDER BY requests_without_agency DESC
LIMIT 5;

-- Q11. Hurricane Francine (landfall 11 Sep 2024): tree requests per month, 2024 vs 2025.
--      Includes the special 'Hurricane Francine Tree-Related Issues or Emergencies' type.
SELECT MONTHNAME(created_date) AS month_name,
       SUM(created_year = 2024) AS tree_requests_2024,
       SUM(created_year = 2025) AS tree_requests_2025,
       ROUND(100 * (SUM(created_year = 2024) - SUM(created_year = 2025)) / SUM(created_year = 2025), 0)
           AS pct_more_in_2024
FROM service_requests
WHERE request_type IN ('Tree Service', 'Hurricane Francine Tree-Related Issues or Emergencies')
  AND MONTH(created_date) BETWEEN 8 AND 11
GROUP BY MONTH(created_date), MONTHNAME(created_date)
ORDER BY MONTH(created_date);
