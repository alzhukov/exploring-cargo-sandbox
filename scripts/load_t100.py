"""Load BTS T-100 Segment CSVs from data/raw/ into a local DuckDB file.

Usage: python scripts/load_t100.py
Creates cargo.duckdb with:
  raw_t100            - all CSV rows as-is (BTS upper-case headers; DuckDB identifiers are case-insensitive)
  seed_country_region - country -> region lookup
  stg_t100            - typed, renamed, kg instead of lb, region labels

File names do not matter (BTS exports are all called T_T100_SEGMENT_ALL_CARRIER*.csv).
Byte-identical files are skipped, and the load stops if two files contain the same year.
"""
from pathlib import Path
import hashlib
import duckdb

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
DB = ROOT / "cargo.duckdb"
LB_TO_KG = 0.45359237


def md5(path: Path) -> str:
    h = hashlib.md5()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


files, seen = [], {}
for f in sorted(RAW.glob("*.csv")):
    digest = md5(f)
    if digest in seen:
        print(f"skip duplicate: {f.name} (same content as {seen[digest].name})")
        continue
    seen[digest] = f
    files.append(f)
if not files:
    raise SystemExit(f"No CSV files in {RAW}. See docs/data_sources.md")

con = duckdb.connect(str(DB))
csv_list = ", ".join(f"'{f.as_posix()}'" for f in files)

con.execute(f"""
CREATE OR REPLACE TABLE raw_t100 AS
SELECT * FROM read_csv_auto([{csv_list}], union_by_name = true, filename = true)
""")

# Guard: one year must come from exactly one file (catches re-downloads with different bytes).
dupes = con.execute("""
    SELECT year, string_agg(DISTINCT filename, ', ') FROM raw_t100
    GROUP BY year HAVING COUNT(DISTINCT filename) > 1
""").fetchall()
if dupes:
    raise SystemExit(f"Same year in several files, remove the extra ones: {dupes}")
for year, fname in con.execute(
        "SELECT DISTINCT year, filename FROM raw_t100 ORDER BY year").fetchall():
    print(f"{year}: {Path(fname).name}")

con.execute(f"""
CREATE OR REPLACE TABLE seed_country_region AS
SELECT * FROM read_csv_auto('{(ROOT / "seeds" / "country_region.csv").as_posix()}')
""")

# Staging: one row per carrier x segment x aircraft type x class x month (as in the source).
# AIRCRAFT_CONFIG (BTS T-100 reporting guide): 1 = pax/cargo, 2 = all cargo,
# 3 = convertible/quick change, 4 = amphibious. CLASS G/P = all-cargo service (no passengers).
# operating_model:
#   freighter  - config 2 (a seat sold on an all-cargo aircraft is still config 2, class F/L),
#                or class G/P flown by an all-cargo carrier that mis-reported config 1/3
#                (e.g. Atlas Air 747F from China in Nov 2025)
#   preighter  - passenger aircraft flown cargo-only (class G/P) by a passenger airline,
#                e.g. United in 2020
#   belly / convertible / other - config 1 / 3 / 4 with passenger service
con.execute(f"""
CREATE OR REPLACE TABLE stg_t100 AS
WITH carrier_profile AS (
    -- all-cargo carrier = at least 90% of its freight is carried on config-2 aircraft
    SELECT unique_carrier,
           SUM(CASE WHEN aircraft_config = 2 THEN freight ELSE 0 END) / NULLIF(SUM(freight), 0) >= 0.9
               AS is_all_cargo_carrier
    FROM raw_t100 GROUP BY unique_carrier
)
SELECT
    CAST(r.year AS INTEGER)                  AS year,
    CAST(r.month AS INTEGER)                 AS month,
    make_date(CAST(r.year AS INTEGER), CAST(r.month AS INTEGER), 1) AS month_start,
    r.unique_carrier                         AS carrier,
    carrier_name,
    origin, origin_country,
    dest,   dest_country,
    COALESCE(ro.region, 'Other')             AS origin_region,
    COALESCE(rd.region, 'Other')             AS dest_region,
    CAST(aircraft_type AS INTEGER)           AS aircraft_type,
    CAST(aircraft_config AS INTEGER)         AS aircraft_config,
    CASE WHEN aircraft_config = 2 THEN 'freighter'
         WHEN "class" IN ('G', 'P') AND cp.is_all_cargo_carrier THEN 'freighter'
         WHEN "class" IN ('G', 'P') THEN 'preighter'
         WHEN aircraft_config = 1 THEN 'belly'
         WHEN aircraft_config = 3 THEN 'convertible'
         ELSE 'other' END                    AS operating_model,
    aircraft_config <> 2 AND "class" IN ('G', 'P') AS is_config_class_mismatch,
    "class"                                  AS service_class,
    "class" IN ('F', 'G')                    AS is_scheduled,
    CAST(departures_performed AS DOUBLE)     AS departures,
    CAST(payload AS DOUBLE) * {LB_TO_KG}     AS payload_kg,
    CAST(freight AS DOUBLE) * {LB_TO_KG}     AS freight_kg,
    CAST(mail AS DOUBLE) * {LB_TO_KG}        AS mail_kg,
    CAST(passengers AS DOUBLE)               AS passengers,
    CAST(distance AS DOUBLE)                 AS distance_miles,
    regexp_extract(filename, '[^/\\\\]+$') AS source_file
FROM raw_t100 r
LEFT JOIN carrier_profile cp ON cp.unique_carrier = r.unique_carrier
LEFT JOIN seed_country_region ro ON ro.country = r.origin_country
LEFT JOIN seed_country_region rd ON rd.country = r.dest_country
""")

for (name,) in con.execute("SHOW TABLES").fetchall():
    n = con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
    print(f"{name:22s} {n:>12,} rows")
con.close()
print(f"Done -> {DB}")
