-- Run first: does the data look like what we expect?

-- 1. Rows, months and freight per year and source file (one file per year; 2026 is partial)
SELECT year, source_file, COUNT(*) AS rows, COUNT(DISTINCT month) AS months,
       ROUND(SUM(freight_kg) / 1e9, 2) AS freight_million_t
FROM stg_t100 GROUP BY ALL ORDER BY year;

-- 2. Aircraft configuration x service class, with freight and passengers.
--    Expected: config 2 is almost all G/P; a few F/L rows = passengers on freighters.
--    Config 1/3 with class G/P: 'freighter' if an all-cargo carrier (mis-reported config),
--    otherwise 'preighter' (passenger aircraft flown cargo-only). See check 5.
SELECT aircraft_config, operating_model, service_class, COUNT(*) AS rows,
       ROUND(SUM(freight_kg) / 1e6, 1) AS freight_kt, SUM(passengers)::BIGINT AS passengers
FROM stg_t100 GROUP BY ALL ORDER BY aircraft_config, service_class;

-- 3. Countries that fell into 'Other' (extend seeds/country_region.csv if big)
WITH x AS (
    SELECT origin_country AS country, origin_region AS region, freight_kg FROM stg_t100
    UNION ALL
    SELECT dest_country, dest_region, freight_kg FROM stg_t100
)
SELECT country, ROUND(SUM(freight_kg) / 1e6, 1) AS freight_kt
FROM x WHERE region = 'Other' AND country <> 'US'
GROUP BY ALL ORDER BY freight_kt DESC LIMIT 15;

-- 4. Data-quality red flags
SELECT
    SUM(CASE WHEN freight_kg < 0 THEN 1 ELSE 0 END)                    AS negative_freight,
    SUM(CASE WHEN departures = 0 AND freight_kg > 0 THEN 1 ELSE 0 END) AS freight_without_departures,
    SUM(CASE WHEN operating_model = 'freighter' AND freight_kg + mail_kg > payload_kg THEN 1 ELSE 0 END) AS load_above_payload,
    SUM(CASE WHEN operating_model = 'freighter' AND payload_kg = 0 AND freight_kg > 0 THEN 1 ELSE 0 END) AS freighter_without_payload
FROM stg_t100;

-- 5. Config/class mismatches by carrier and month: mis-reported freighters vs preighters
SELECT year, month, carrier, carrier_name, aircraft_config, service_class, operating_model,
       SUM(departures)::INT AS departures, ROUND(SUM(freight_kg) / 1e6, 1) AS freight_kt
FROM stg_t100 WHERE is_config_class_mismatch
GROUP BY ALL HAVING SUM(freight_kg) > 1e6 ORDER BY freight_kt DESC LIMIT 15;
