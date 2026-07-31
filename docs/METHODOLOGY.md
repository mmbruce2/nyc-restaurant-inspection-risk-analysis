# Methodology

## Question and unit of analysis

The portfolio question is: **What patterns are associated with higher recorded NYC restaurant inspection scores?**

The source is not naturally at inspection grain. One row represents one sustained or not-yet-adjudicated violation citation, while an inspection with several violations repeats the restaurant, date, type, score, and grade fields. The intended analytical grain is one scored inspection event:

```text
CAMIS + inspection_date + inspection_type
```

`CAMIS` identifies a restaurant permit in the source. It is used in memory to form the event key and count distinct active permits, but it is never written to an output file.

## Source-window rules

For every supplied CSV part, the pipeline:

1. normalizes headers to lowercase snake-style field names;
2. validates that the required source fields exist;
3. fingerprints the complete normalized row and removes exact duplicates across parts;
4. parses inspection dates, retaining years 2000 or later and removing borough `0`;
5. finds the latest valid inspection date; and
6. retains rows on or after the same calendar date three years earlier.

The `1900-01-01` source sentinel is excluded by the year rule. The date parser accepts both Socrata ISO timestamps and common full-download date formats.

The June 2026 snapshot contained 294,843 rows across two non-overlapping API pages. After exact deduplication and the validity/window rules, 241,212 citation rows remained.

## Event construction

For each event key:

- score is the maximum numeric score repeated across its citation rows;
- distinct nonblank violation codes form `violation_count`;
- citation rows marked `Critical` form `critical_count`;
- `is_initial` indicates whether the inspection type contains `initial`;
- borough and cuisine use the first nonblank value in source order; and
- groups without a numeric score are excluded from score summaries.

Score bands are descriptive thresholds used by the original coursework:

- `0–13`;
- `14–27`; and
- `28+`.

The code does not claim that these bands measure the full safety, quality, or future risk of a restaurant.

## Aggregate outputs

Each run writes:

- `analysis_summary.json`;
- `borough_summary.csv`;
- `score_band_by_borough.csv`;
- `cuisine_summary.csv`, limited to groups meeting the configured minimum event count;
- `top_violation_codes.csv`; and
- zero-baseline SVG charts for average score and 28-plus score share by borough.

No row-level event or restaurant file is emitted.

## Reproducibility evidence

The reference summary records the SHA-256 digest and row count of each retained source part. The exact raw extracts are intentionally excluded due to size, mutability, and unnecessary row-level business details. A current official download is reproducible as a method, not as an immutable historical snapshot.

The synthetic fixture covers exact duplicates, multiple citations per inspection, reinspections, cutoff exclusion, invalid boroughs, the `1900-01-01` sentinel, missing scores, and aggregate-only output behavior.

