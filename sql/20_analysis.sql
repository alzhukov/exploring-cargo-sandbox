-- Layer 1 candidate stories (A-E). Run, look, pick ONE headline + 2 supporting charts.
-- Scope: international segments touching the US (one end US, other end not US).

-- A. Directional imbalance: US <-> region, tonnes each way and headhaul/backhaul ratio
WITH intl AS (
    SELECT *,
        CASE WHEN origin_country = 'US' THEN dest_region ELSE origin_region END AS partner_region,
        CASE WHEN origin_country = 'US' THEN 'export_from_US' ELSE 'import_to_US' END AS direction
    FROM stg_t100
    WHERE (origin_country = 'US') <> (dest_country = 'US')
)
SELECT year, partner_region,
    ROUND(SUM(freight_kg) FILTER (WHERE direction = 'import_to_US') / 1e6, 1) AS import_kt,
    ROUND(SUM(freight_kg) FILTER (WHERE direction = 'export_from_US') / 1e6, 1) AS export_kt,
    ROUND(SUM(freight_kg) FILTER (WHERE direction = 'import_to_US')
        / NULLIF(SUM(freight_kg) FILTER (WHERE direction = 'export_from_US'), 0), 2) AS import_export_ratio
FROM intl GROUP BY ALL ORDER BY partner_region, year;

-- B. Belly vs freighter share of international freight, by partner region and year
WITH intl AS (
    SELECT *, CASE WHEN origin_country = 'US' THEN dest_region ELSE origin_region END AS partner_region
    FROM stg_t100 WHERE (origin_country = 'US') <> (dest_country = 'US')
)
SELECT year, partner_region,
    ROUND(100 * SUM(freight_kg) FILTER (WHERE operating_model = 'freighter') / SUM(freight_kg), 1) AS freighter_share_pct,
    ROUND(SUM(freight_kg) / 1e6, 1) AS total_kt
FROM intl GROUP BY ALL ORDER BY partner_region, year;

-- C. Seasonality: monthly freight index (month / yearly average), all international
WITH m AS (
    SELECT year, month, SUM(freight_kg) AS kg
    FROM stg_t100 WHERE (origin_country = 'US') <> (dest_country = 'US')
      AND year < 2026  -- 2026 is partial (Jan-Aug): a yearly average would be biased
    GROUP BY ALL
)
SELECT year, month, ROUND(kg / AVG(kg) OVER (PARTITION BY year), 3) AS index_vs_year_avg
FROM m ORDER BY year, month;

-- D. Freighter load factor by weight (freight + mail) / payload, on freighters only
SELECT year,
    CASE WHEN origin_country = 'US' THEN dest_region ELSE origin_region END AS partner_region,
    CASE WHEN origin_country = 'US' THEN 'export_from_US' ELSE 'import_to_US' END AS direction,
    ROUND(100 * SUM(freight_kg + mail_kg) / NULLIF(SUM(payload_kg), 0), 1) AS freighter_weight_lf_pct
FROM stg_t100
WHERE operating_model = 'freighter' AND (origin_country = 'US') <> (dest_country = 'US')
GROUP BY ALL ORDER BY partner_region, direction, year;

-- E. De minimis natural experiment: Asia -> US freight by month, China+HK vs rest of Asia.
--    US ended the de minimis exemption for China and Hong Kong on 2 May 2025.
--    Country level is safe for Anchorage tech stops: PVG->ANC already has dest_country = 'US'.
SELECT year, month,
    CASE WHEN origin_country IN ('CN', 'HK') THEN 'China+HK' ELSE 'Other Asia' END AS origin_group,
    operating_model,
    ROUND(SUM(freight_kg) / 1e6, 1) AS freight_kt
FROM stg_t100
WHERE dest_country = 'US'
  AND origin_country IN ('CN', 'HK', 'TW', 'KR', 'JP', 'VN', 'TH', 'MY', 'SG', 'PH', 'ID', 'IN')
  AND year >= 2024
  AND operating_model IN ('belly', 'freighter')
GROUP BY ALL ORDER BY origin_group, operating_model, year, month;
