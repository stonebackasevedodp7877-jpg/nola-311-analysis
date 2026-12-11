-- Load the raw and the clean files. Run from the project folder with --local-infile=1.
USE nola311;

LOAD DATA LOCAL INFILE 'data/raw/nola311_2024.csv' INTO TABLE raw_requests
    FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 LINES;
LOAD DATA LOCAL INFILE 'data/raw/nola311_2025.csv' INTO TABLE raw_requests
    FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 LINES;

LOAD DATA LOCAL INFILE 'data/clean/nola311_clean.csv' INTO TABLE service_requests
    FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"' LINES TERMINATED BY '\n' IGNORE 1 LINES
    (service_request, request_type, request_reason, responsible_agency,
     @created_at, @closed_at, created_date, created_year, created_month, created_weekday,
     created_hour, request_status, @status_detail, @contractor, @contractor_action, outcome,
     @days_to_close, @open_days, close_quality, council_district, @address_clean, @lat, @lon)
    SET created_at       = @created_at,
        closed_at        = NULLIF(@closed_at, ''),
        status_detail    = NULLIF(@status_detail, ''),
        contractor       = NULLIF(@contractor, ''),
        contractor_action= NULLIF(@contractor_action, ''),
        days_to_close    = NULLIF(@days_to_close, ''),
        open_days_as_of  = NULLIF(@open_days, ''),
        address_clean    = NULLIF(@address_clean, ''),
        latitude         = NULLIF(@lat, ''),
        longitude        = NULLIF(@lon, '');

SELECT 'raw_requests' AS table_name, COUNT(*) AS row_count FROM raw_requests
UNION ALL
SELECT 'service_requests', COUNT(*) FROM service_requests;
