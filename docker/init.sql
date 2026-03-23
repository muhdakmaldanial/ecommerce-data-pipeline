-- Bootstrap the ecommerce warehouse database
CREATE DATABASE ecommerce;

-- Connect to the ecommerce database
\c ecommerce;

CREATE USER warehouse WITH PASSWORD 'warehouse';

-- Create schemas (medallion architecture)
CREATE SCHEMA IF NOT EXISTS raw;        -- Bronze: exact copy of source
CREATE SCHEMA IF NOT EXISTS staging;    -- Silver: cleaned + typed
CREATE SCHEMA IF NOT EXISTS intermediate; -- Silver: joined + enriched
CREATE SCHEMA IF NOT EXISTS marts;      -- Gold: business-ready

-- Grant permissions
GRANT ALL PRIVILEGES ON DATABASE ecommerce TO warehouse;
GRANT ALL PRIVILEGES ON SCHEMA raw, staging, intermediate, marts TO warehouse;
ALTER DEFAULT PRIVILEGES IN SCHEMA raw GRANT ALL ON TABLES TO warehouse;
ALTER DEFAULT PRIVILEGES IN SCHEMA staging GRANT ALL ON TABLES TO warehouse;
ALTER DEFAULT PRIVILEGES IN SCHEMA intermediate GRANT ALL ON TABLES TO warehouse;
ALTER DEFAULT PRIVILEGES IN SCHEMA marts GRANT ALL ON TABLES TO warehouse;
