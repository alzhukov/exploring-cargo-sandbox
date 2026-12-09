# Data sources

## Core: BTS T-100 Segment (All Carriers)

- Site: https://www.transtats.bts.gov/DatabaseInfo.asp?QO_VQ=EEE → table **T-100 Segment (All Carriers)** → Download.
- Years in this project: **2019** (pre-COVID baseline), **2020** (COVID shock), **2024**, **2025**, **2026** (Jan-Aug, partial). One file per year. International data lags domestic by ~3 months.
- Fields to tick:
  `YEAR, QUARTER, MONTH, UNIQUE_CARRIER, CARRIER_NAME, ORIGIN, ORIGIN_COUNTRY, DEST, DEST_COUNTRY, AIRCRAFT_TYPE, AIRCRAFT_CONFIG, CLASS, DEPARTURES_SCHEDULED, DEPARTURES_PERFORMED, PAYLOAD, SEATS, PASSENGERS, FREIGHT, MAIL, DISTANCE`
  (BTS adds a few ID/name columns on its own; harmless).
- Unzip the CSVs into `data/raw/`. File names do not matter: BTS calls every export `T_T100_SEGMENT_ALL_CARRIER.csv`, the OS adds ` 2`, ` 3`... The loader skips byte-identical copies and stops if one year comes from two files.
- Regions are **not** a BTS field: `stg_t100.origin_region` / `dest_region` come from `seeds/country_region.csv` joined on the 2-letter country code.
- Codes (checked against the BTS T-100 Traffic Reporting Guide and 14 CFR 217/241):
  - `AIRCRAFT_CONFIG`: 1 = passenger/cargo, 2 = all cargo, 3 = convertible/quick change, 4 = amphibious
  - `CLASS`: F = scheduled passenger/cargo, G = scheduled all-cargo, L = non-scheduled passenger/cargo charter, P = non-scheduled all-cargo charter. (N/R military and Q are defined in the rules but do not appear in this extract.)
  - A seat sold on an all-cargo aircraft is reported as class F/L with config 2, so **freighter is defined by configuration, not by class**. Exception: some all-cargo carriers report config 1 with class P (e.g. Atlas Air in Nov 2025) - treated as freighter. Passenger airlines flying cargo-only (class G/P, config 1, e.g. United in 2020) are labelled `preighter`.
  - `FREIGHT`, `MAIL`, `PAYLOAD` in **pounds** (converted to kg in `stg_t100`)
- Licence: public domain (CC0) per data.gov.

## Optional: Eurostat route data (Europe)

- Tables `avia_gor_<country>` (e.g. `avia_gor_nl`, `avia_gor_de`, `avia_gor_fr`): freight and mail in tonnes between main airports of a country and partner airports.
- Pros: Europe ↔ Asia lanes, directional flows, seasonality (monthly).
- Cons vs T-100: no carrier, no capacity/payload, belly vs freighter split not at route level → no load factor.
- Access: Eurostat API, e.g. `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/avia_gor_nl?format=JSON&freq=M` (check parameters in the Eurostat data browser).

## Context only (not raw data)

- ICAO Air Cargo Profiles 2025 (PDF per country): belly vs freighter share, directional imbalance, load factor.
- data.gov.sg (Changi cargo by region/country), Hong Kong C&SD air cargo tables, UK CAA "Freight by aircraft configuration".
