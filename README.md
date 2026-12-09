# Cargo Onboarding Sandbox

A learning project: simulating how a fictional airline ("SkyNorth Cargo") is onboarded onto a cargo revenue-management tool — from market analysis and data requirements to integration formats, UAT reconciliation and go-live.

> Status: work in progress. Layer 1 (market analytics) first.

## Layers

| # | Layer | Status |
|---|-------|--------|
| 1 | Market analytics on public data (BTS T-100; Eurostat optional) | in progress |
| 2 | Synthetic booking generator (tender variance, offloads) | planned |
| 3 | Integration formats: simplified Cargo-IMP-like messages vs IATA ONE Record (JSON-LD) + field mapping | planned |
| 5 | Delivery docs: data requirements spec, implementation plan, RAID log, UAT checklist, go-live runbook | planned |
| 6 | AI: free-text RFQ → structured booking validated against a data contract | roadmap |

## Quick start (Layer 1)

1. Download T-100 data (see `docs/data_sources.md`) into `data/raw/`.
2. `pip install duckdb pandas`
3. `python scripts/load_t100.py` → creates `cargo.duckdb`
4. `python scripts/run_sql.py sql/10_sanity_checks.sql sql/20_analysis.sql` → prints results and saves them as CSV in `results/`

Analysis queries (`sql/20_analysis.sql`), international segments touching the US:

| | Question |
|---|---|
| A | Directional imbalance: import vs export tonnes, US ↔ region |
| B | Belly vs freighter share, 2019 → 2020 → 2024-26 |
| C | Seasonality: is the Q4 peak flattening? |
| D | Freighter weight load factor by lane and direction |
| E | De minimis (2 May 2025): Asia → US freight, China+HK vs rest of Asia |

## Data and limitations

- Public data only. T-100 covers flights to/from/within the US (US and foreign carriers), monthly aggregates, weights in pounds.
- T-100 is **segment** data: a Shanghai → Anchorage → Chicago freighter shows up as two segments, and transfer cargo via Seoul or Taipei is credited to Korea or Taiwan. It is not origin-destination demand.
- `payload` is total available capacity for passengers + freight + mail, so a freight load factor is only meaningful for all-cargo aircraft.
- Anything synthetic is labelled as synthetic. "SkyNorth Cargo" is fictional.
