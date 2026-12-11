-- =============================================================================
-- New Orleans 311 analysis: database and tables
-- raw_requests     : the city's file exactly as downloaded (all text), for data-quality checks
-- service_requests : the cleaned table built by python/clean_data.py, with real data types
-- =============================================================================
DROP DATABASE IF EXISTS nola311;
CREATE DATABASE nola311 CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE nola311;

CREATE TABLE raw_requests (
    service_request     VARCHAR(20),
    request_type        VARCHAR(100),
    request_reason      VARCHAR(150),
    date_created        VARCHAR(30),
    case_close_date     VARCHAR(30),
    request_status      VARCHAR(20),
    responsible_agency  VARCHAR(100),
    final_address       VARCHAR(200),
    address_councildis  VARCHAR(10),
    status              VARCHAR(100),
    contractor          VARCHAR(60),
    contractor_action   VARCHAR(100),
    latitude            VARCHAR(30),
    longitude           VARCHAR(30)
);

CREATE TABLE service_requests (
    service_request     VARCHAR(20)   NOT NULL PRIMARY KEY,
    request_type        VARCHAR(100)  NOT NULL,
    request_reason      VARCHAR(150)  NOT NULL,
    responsible_agency  VARCHAR(100)  NOT NULL,
    created_at          DATETIME      NOT NULL,
    closed_at           DATETIME      NULL,
    created_date        DATE          NOT NULL,
    created_year        SMALLINT      NOT NULL,
    created_month       CHAR(7)       NOT NULL,      -- 'YYYY-MM'
    created_weekday     VARCHAR(9)    NOT NULL,
    created_hour        TINYINT       NOT NULL,
    request_status      VARCHAR(20)   NOT NULL,      -- Closed / Pending
    status_detail       VARCHAR(100)  NULL,
    contractor          VARCHAR(60)   NULL,
    contractor_action   VARCHAR(100)  NULL,
    outcome             VARCHAR(40)   NOT NULL,
    days_to_close       DECIMAL(8,2)  NULL,          -- blank when the close date is missing or wrong
    open_days_as_of     DECIMAL(8,1)  NULL,          -- age of still-open requests on 2026-12-11
    close_quality       VARCHAR(30)   NOT NULL,
    council_district    VARCHAR(10)   NOT NULL,
    address_clean       VARCHAR(200)  NULL,
    latitude            DECIMAL(10,6) NULL,
    longitude           DECIMAL(10,6) NULL,
    INDEX ix_type_created (request_type, created_at),
    INDEX ix_agency (responsible_agency),
    INDEX ix_district (council_district),
    INDEX ix_address_type (address_clean, request_type)
);
