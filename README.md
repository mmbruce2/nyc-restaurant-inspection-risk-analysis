# NYC Restaurant Inspection Risk Analysis

[![analysis-ci](https://github.com/mmbruce2/nyc-restaurant-inspection-risk-analysis/actions/workflows/ci.yml/badge.svg)](https://github.com/mmbruce2/nyc-restaurant-inspection-risk-analysis/actions/workflows/ci.yml)

This is a clean, reproducible portfolio version of an individual academic analysis of the **DOHMH New York City Restaurant Inspection Results** dataset. It demonstrates source validation, violation-row-to-inspection-grain modeling, deterministic aggregation, data-quality controls, and honest analytical limits.

The project is descriptive. An inspection score is not a direct measure of a restaurant's overall quality, ethics, profitability, or future behavior.

## Verified evidence chain

The retained June 2026 snapshot supports this precise transformation:

```text
294,843 source citation rows observed
        ↓ exact-row deduplication, valid date/borough rules, trailing 3-year window
241,212 retained violation-citation rows
        ↓ group by CAMIS + inspection date + inspection type; require a numeric score
 67,777 scored inspection events
        ↓ distinct active CAMIS values represented by a scored event
 27,057 active restaurant permit IDs
```

The analysis window was **2023-06-21 through 2026-06-21**, and the maximum source record timestamp was **2026-06-23 06:00:17**. The verified inspection-event metrics were:

- average score: **18.25**;
- median score: **13.0**;
- share scoring 28 or higher: **19.02%**;
- share scoring 13 or lower: **59.19%**; and
- average distinct violations per scored inspection: **3.37**.

![Share of scored inspection events at 28 or higher by borough](reference/verified_2026-06-23/score_28_plus_share_by_borough.svg)

These counts are a dated snapshot, not permanent properties of the live dataset. The official source contains only establishments active on its record date and is revised over time. The committed [`reference/verified_2026-06-23`](reference/verified_2026-06-23) folder contains aggregate evidence and source-part hashes, never raw restaurant records.

## Source and attribution

Data source: [DOHMH New York City Restaurant Inspection Results](https://data.cityofnewyork.us/Health/DOHMH-New-York-City-Restaurant-Inspection-Results/43nn-pn8j), dataset ID `43nn-pn8j`, published by the New York City Department of Health and Mental Hygiene through NYC Open Data.

NYC explains that the dataset is at violation-citation grain: fields repeat when one inspection has multiple violations. It also warns that administrative-system transfers can create illogical or missing values. Review the dataset page, data dictionary, and [NYC Open Data Terms of Use](https://opendata.cityofnewyork.us/overview/#termsofuse) before redistributing source data.

No raw NYC CSV is committed here. Raw records include business names, addresses, phone numbers, and coordinates that are unnecessary for this portfolio artifact.

## Ownership and project boundary

This is Max Bruce's individual academic analysis, rebuilt as a reviewed public
portfolio package. Max is responsible for the analytical decisions, source evidence,
verification, and public claims; coding and documentation for the clean-room package
were developed with AI assistance and reviewed against the retained individual
submission and source snapshot.

Treat the repository as academic and portfolio evidence, not professional data-
analysis tenure, production deployment, client work, or proof of business outcomes.

## Reproduce it

Python 3.9 or newer is required. The runtime uses only the standard library.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt

# Fast, offline, deterministic demonstration.
nyc-inspection-risk demo --output artifacts/demo

# Tests.
pytest
```

To analyze the current official dataset:

```bash
nyc-inspection-risk fetch --output data/raw/nyc_restaurant_inspections.csv
nyc-inspection-risk analyze \
  --input data/raw/nyc_restaurant_inspections.csv \
  --output artifacts/current
```

The live counts will differ from the June 2026 reference because the source is mutable. A run writes only aggregate JSON, CSV, and SVG files; it never writes restaurant-level records.

For a split historical extract, pass `--input` more than once. Exact rows are deduplicated across all supplied parts before the three-year window is applied.

## What the code does

1. Normalizes column names and validates the required NYC fields.
2. Deduplicates exact source rows across one or more input files.
3. Removes invalid inspection dates, the `1900-01-01` not-yet-inspected sentinel, and invalid borough `0` rows.
4. Uses a trailing three-year window anchored to the latest valid inspection date in the input.
5. Collapses citation rows to one event per `CAMIS + inspection_date + inspection_type`.
6. Excludes inspection groups without a numeric score from score analysis.
7. Writes aggregate-only borough, score-band, cuisine, and violation-code summaries plus accessible SVG charts whose axes start at zero.

See [Methodology](docs/METHODOLOGY.md) for exact definitions and [Limitations](docs/LIMITATIONS.md) for the public-use boundary.

## Leakage, fairness, and forecast boundary

### Leakage

Violation counts are observed during the same inspection and are components of the inspection score. A regression of score on concurrent critical and noncritical violations can explain the score mechanically, but it is **not a prospective prediction model**. The academic analysis reported an adjusted R-squared of 79.3%; this public version deliberately excludes that model from its release claims.

A defensible future prediction study would define a cutoff before the target inspection, build features only from prior inspections and other pre-cutoff records, split train/test data by time and restaurant, and measure out-of-time performance.

### Fairness

Borough and cuisine are coarse administrative labels, not measures of management quality or individual behavior. Group differences may reflect inspection mix, reinspection policy, business age and size, neighborhood conditions, preparation complexity, missing data, or other unmeasured factors. Do not use this analysis to stigmatize cuisines or neighborhoods, target enforcement, price services, or make adverse decisions about a restaurant or owner.

### Forecasts

The original coursework included a six-month straight-line extrapolation of recent monthly averages. That forecast is excluded here: the source is mutable and active-establishment-only, recent months may be incomplete, inspection activity is seasonal, and a 24-month linear trend does not model policy or operational changes. Nothing in this repository forecasts a restaurant's future score.

## Public-release checklist

- The repository has no raw data, course rubric, instructor material, examples, personal filesystem paths, or private metadata.
- The synthetic fixture is fictional and deterministic.
- The reference folder contains aggregate counts only.
- The public repository contains only the reviewed aggregate evidence, synthetic
  fixture, portable source, tests, documentation, license, and CI workflow.
- The original code and documentation are prepared under the MIT License. NYC source
  data is not included and remains governed by NYC Open Data's terms.
