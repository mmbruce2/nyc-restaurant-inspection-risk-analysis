# Limitations and responsible-use boundary

## Concurrent-feature leakage

Inspection violations and the inspection score are produced during the same inspection. Critical and noncritical violation counts therefore contain direct information about the target score. A high in-sample regression fit using those fields is expected and cannot establish forward-looking predictive ability.

This release preserves the verified descriptive counts but excludes the original regression table and prediction language. A future model must use only information available before the target inspection and must be evaluated out of time, with restaurant-level separation between training and test data.

## Selection and survivorship

NYC states that the dataset represents restaurants and college cafeterias active on the record date. Businesses that closed before the snapshot may be absent. The 27,057 figure is therefore the number of distinct active permit IDs with a scored event in the retained window, not the number of all restaurants that operated during those three years.

Repeated inspections are not independent observations. Restaurants with more reinspections contribute more events, so citywide and group averages are event-weighted rather than restaurant-weighted.

## Fairness and group interpretation

Cuisine and borough are broad administrative categories. The data does not support claims that a cuisine, neighborhood, owner, or community is inherently less safe. Observed gaps can reflect:

- different inspection and reinspection mixes;
- establishment size, age, menu, and operating model;
- preparation and storage complexity;
- neighborhood and building conditions;
- data-entry or classification differences;
- unequal missingness; and
- unmeasured policy or operational factors.

Group summaries are suitable for demonstrating aggregation and uncertainty, not for enforcement targeting, reputational ranking, pricing, eligibility, or other adverse action. Small groups are suppressed from cuisine output by a configurable minimum event threshold, but a size threshold alone does not solve fairness or confounding.

## Causality

Every relationship in the release is observational. The results are not causal: borough, cuisine, violation frequency, and score associations do not prove causes. Recommendations should focus on generally applicable food-safety controls backed by authoritative health guidance, not on demographic or cuisine targeting.

## Time and forecast limits

The source changes as establishments open, close, are inspected, or have records corrected. Current counts cannot recreate the June 2026 snapshot exactly. Recent months may be incomplete, and inspection activity can be seasonal or affected by policy and staffing.

The coursework's six-month linear extrapolation is not retained. It used a short monthly series, did not model seasonality or structural breaks, and did not produce calibrated uncertainty intervals. It should not be used for planning or individual prediction.

## Data quality and definitions

NYC warns that missing and illogical values may arise from administrative data entry or transfer. The project removes known invalid dates and borough `0`, requires numeric scores for score analysis, and exposes row counts at each major transformation. It does not independently audit inspector behavior, adjudication status, every grade rule, or every historical schema change.

## Privacy and public release

The official source includes public business names, addresses, phone numbers, and coordinates. They are unnecessary for this portfolio purpose, so the pipeline ignores them and writes only aggregates. The repository must not add raw extracts, restaurant-level predictions, contact lists, or maps that enable unnecessary targeting.
