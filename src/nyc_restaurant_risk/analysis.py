"""Deterministic, aggregate-only analysis at scored-inspection grain."""

from __future__ import annotations

import csv
import hashlib
import json
import statistics
from collections import defaultdict
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

from .charts import write_borough_charts
from .fetch import DATASET_ID, DATASET_PAGE, sha256_file

REQUIRED_COLUMNS = {
    "camis",
    "boro",
    "cuisine_description",
    "inspection_date",
    "inspection_type",
    "record_date",
    "score",
    "violation_code",
    "violation_description",
    "critical_flag",
}

SCORE_BANDS = ("0-13", "14-27", "28+")


def normalize_column(name: str) -> str:
    return name.strip().lower().replace(" ", "_")


def parse_date(value: str) -> date | None:
    value = (value or "").strip()
    if not value:
        return None
    iso_value = value.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(iso_value).date()
    except ValueError:
        pass
    for pattern in ("%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, pattern).date()  # noqa: DTZ007 - source calendar date has no timezone.
        except ValueError:
            continue
    return None


def parse_timestamp(value: str) -> datetime | None:
    value = (value or "").strip()
    if not value:
        return None
    iso_value = value.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(iso_value)
    except ValueError:
        pass
    for pattern in ("%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, pattern)  # noqa: DTZ007 - NYC record timestamp is published without a zone.
        except ValueError:
            continue
    return None


def parse_score(value: str) -> float | None:
    try:
        return float((value or "").strip())
    except ValueError:
        return None


def subtract_years(value: date, years: int) -> date:
    try:
        return value.replace(year=value.year - years)
    except ValueError:
        return value.replace(year=value.year - years, day=28)


def score_band(score: float) -> str:
    if score <= 13:
        return "0-13"
    if score <= 27:
        return "14-27"
    return "28+"


def _row_fingerprint(row: Mapping[str, str]) -> bytes:
    payload = json.dumps(sorted(row.items()), ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).digest()


def _iter_rows(paths: Sequence[Path]) -> Iterator[dict[str, str]]:
    for path in paths:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if not reader.fieldnames:
                raise ValueError(f"CSV has no header: {path.name}")
            normalized_fields = [normalize_column(name) for name in reader.fieldnames]
            if len(set(normalized_fields)) != len(normalized_fields):
                raise ValueError(f"CSV has duplicate normalized columns: {path.name}")
            missing = sorted(REQUIRED_COLUMNS.difference(normalized_fields))
            if missing:
                raise ValueError(
                    f"CSV is missing required columns {missing}: {path.name}"
                )
            field_map = dict(zip(reader.fieldnames, normalized_fields))
            for raw in reader:
                yield {
                    field_map[key]: (value or "")
                    for key, value in raw.items()
                    if key is not None
                }


@dataclass(frozen=True)
class SourceProfile:
    source_rows_read: int
    unique_source_rows: int
    exact_duplicates_removed: int
    latest_valid_inspection_date: date
    input_sha256: tuple[str, ...]


def profile_source(paths: Sequence[Path]) -> SourceProfile:
    seen: set[bytes] = set()
    source_rows = 0
    latest: date | None = None
    for row in _iter_rows(paths):
        source_rows += 1
        fingerprint = _row_fingerprint(row)
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        inspection_date = parse_date(row["inspection_date"])
        if (
            inspection_date is None
            or inspection_date.year < 2000
            or row["boro"].strip() == "0"
        ):
            continue
        if latest is None or inspection_date > latest:
            latest = inspection_date
    if latest is None:
        raise ValueError(
            "No valid inspection date was found in the supplied CSV input."
        )
    return SourceProfile(
        source_rows_read=source_rows,
        unique_source_rows=len(seen),
        exact_duplicates_removed=source_rows - len(seen),
        latest_valid_inspection_date=latest,
        input_sha256=tuple(sha256_file(path) for path in paths),
    )


@dataclass
class EventAccumulator:
    camis: str
    inspection_date: date
    inspection_type: str
    borough: str = ""
    cuisine: str = ""
    score: float | None = None
    row_count: int = 0
    violation_codes: set[str] = field(default_factory=set)
    critical_count: int = 0
    is_initial: bool = False

    def update(self, row: Mapping[str, str]) -> None:
        self.row_count += 1
        if not self.borough and row["boro"].strip():
            self.borough = row["boro"].strip()
        if not self.cuisine and row["cuisine_description"].strip():
            self.cuisine = row["cuisine_description"].strip()
        candidate_score = parse_score(row["score"])
        if candidate_score is not None and (
            self.score is None or candidate_score > self.score
        ):
            self.score = candidate_score
        violation_code = row["violation_code"].strip()
        if violation_code:
            self.violation_codes.add(violation_code)
        if row["critical_flag"].strip().lower() == "critical":
            self.critical_count += 1
        if "initial" in row["inspection_type"].lower():
            self.is_initial = True


@dataclass(frozen=True)
class InspectionEvent:
    camis: str
    inspection_date: date
    inspection_type: str
    borough: str
    cuisine: str
    score: float
    row_count: int
    violation_count: int
    critical_count: int
    is_initial: bool

    @property
    def band(self) -> str:
        return score_band(self.score)


@dataclass
class ViolationAccumulator:
    citation_rows: int = 0
    critical_rows: int = 0
    restaurants: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class AnalysisResult:
    summary: dict[str, object]
    borough_summary: list[dict[str, object]]
    score_band_by_borough: list[dict[str, object]]
    cuisine_summary: list[dict[str, object]]
    top_violation_codes: list[dict[str, object]]


def _mean(values: Iterable[float]) -> float:
    sequence = list(values)
    return float(statistics.fmean(sequence)) if sequence else 0.0


def _rate(values: Iterable[bool]) -> float:
    sequence = list(values)
    return float(sum(sequence) / len(sequence)) if sequence else 0.0


def _build_borough_summary(
    events: Sequence[InspectionEvent],
) -> list[dict[str, object]]:
    groups: dict[str, list[InspectionEvent]] = defaultdict(list)
    for event in events:
        groups[event.borough or "Missing"].append(event)
    rows = []
    for borough, group in groups.items():
        scores = [event.score for event in group]
        rows.append(
            {
                "borough": borough,
                "inspection_events": len(group),
                "active_restaurant_ids": len({event.camis for event in group}),
                "average_score": _mean(scores),
                "median_score": float(statistics.median(scores)),
                "score_28_plus_rate": _rate(event.score >= 28 for event in group),
                "score_13_or_lower_rate": _rate(event.score <= 13 for event in group),
                "average_critical_count": _mean(
                    event.critical_count for event in group
                ),
                "average_violation_count": _mean(
                    event.violation_count for event in group
                ),
            }
        )
    return sorted(
        rows, key=lambda row: (-float(row["average_score"]), str(row["borough"]))
    )


def _build_score_bands(events: Sequence[InspectionEvent]) -> list[dict[str, object]]:
    borough_totals: dict[str, int] = defaultdict(int)
    counts: dict[tuple[str, str], int] = defaultdict(int)
    for event in events:
        borough = event.borough or "Missing"
        borough_totals[borough] += 1
        counts[(borough, event.band)] += 1
    rows = []
    for borough in sorted(borough_totals):
        for band in SCORE_BANDS:
            count = counts[(borough, band)]
            rows.append(
                {
                    "borough": borough,
                    "score_band": band,
                    "inspection_events": count,
                    "share_within_borough": count / borough_totals[borough],
                }
            )
    return rows


def _build_cuisine_summary(
    events: Sequence[InspectionEvent], minimum_events: int
) -> list[dict[str, object]]:
    groups: dict[str, list[InspectionEvent]] = defaultdict(list)
    for event in events:
        groups[event.cuisine or "Missing"].append(event)
    rows = []
    for cuisine, group in groups.items():
        if len(group) < minimum_events:
            continue
        rows.append(
            {
                "cuisine": cuisine,
                "inspection_events": len(group),
                "active_restaurant_ids": len({event.camis for event in group}),
                "average_score": _mean(event.score for event in group),
                "score_28_plus_rate": _rate(event.score >= 28 for event in group),
                "score_13_or_lower_rate": _rate(event.score <= 13 for event in group),
            }
        )
    return sorted(
        rows, key=lambda row: (-float(row["score_28_plus_rate"]), str(row["cuisine"]))
    )


def analyze_files(
    input_paths: Sequence[Path], *, minimum_cuisine_events: int = 250
) -> AnalysisResult:
    paths = tuple(Path(path).expanduser().resolve() for path in input_paths)
    if not paths:
        raise ValueError("At least one input CSV is required.")
    for path in paths:
        if not path.is_file():
            raise FileNotFoundError(path)
    if minimum_cuisine_events < 1:
        raise ValueError("minimum_cuisine_events must be at least 1.")

    profile = profile_source(paths)
    cutoff = subtract_years(profile.latest_valid_inspection_date, 3)
    seen: set[bytes] = set()
    retained_rows = 0
    latest_record_timestamp: datetime | None = None
    event_groups: dict[tuple[str, date, str], EventAccumulator] = {}
    violations: dict[tuple[str, str], ViolationAccumulator] = defaultdict(
        ViolationAccumulator
    )

    for row in _iter_rows(paths):
        fingerprint = _row_fingerprint(row)
        if fingerprint in seen:
            continue
        seen.add(fingerprint)
        inspection_date = parse_date(row["inspection_date"])
        if inspection_date is None or inspection_date.year < 2000:
            continue
        if row["boro"].strip() == "0" or inspection_date < cutoff:
            continue
        retained_rows += 1
        record_timestamp = parse_timestamp(row["record_date"])
        if record_timestamp is not None and (
            latest_record_timestamp is None
            or record_timestamp > latest_record_timestamp
        ):
            latest_record_timestamp = record_timestamp
        key = (row["camis"].strip(), inspection_date, row["inspection_type"].strip())
        event = event_groups.get(key)
        if event is None:
            event = EventAccumulator(*key)
            event_groups[key] = event
        event.update(row)

        violation_code = row["violation_code"].strip()
        if violation_code:
            description = row["violation_description"].strip()
            aggregate = violations[(violation_code, description)]
            aggregate.citation_rows += 1
            aggregate.critical_rows += int(
                row["critical_flag"].strip().lower() == "critical"
            )
            aggregate.restaurants.add(row["camis"].strip())

    events = [
        InspectionEvent(
            camis=event.camis,
            inspection_date=event.inspection_date,
            inspection_type=event.inspection_type,
            borough=event.borough,
            cuisine=event.cuisine,
            score=float(event.score),
            row_count=event.row_count,
            violation_count=len(event.violation_codes),
            critical_count=event.critical_count,
            is_initial=event.is_initial,
        )
        for event in event_groups.values()
        if event.score is not None
    ]
    events.sort(
        key=lambda event: (event.inspection_date, event.camis, event.inspection_type)
    )
    if not events:
        raise ValueError("No scored inspection events remained after cleaning.")

    scores = [event.score for event in events]
    borough_summary = _build_borough_summary(events)
    score_bands = _build_score_bands(events)
    cuisine_summary = _build_cuisine_summary(events, minimum_cuisine_events)
    violation_rows = [
        {
            "violation_code": code,
            "violation_description": description,
            "citation_rows": aggregate.citation_rows,
            "critical_share": aggregate.critical_rows / aggregate.citation_rows,
            "active_restaurant_ids": len(aggregate.restaurants),
        }
        for (code, description), aggregate in violations.items()
    ]
    violation_rows.sort(
        key=lambda row: (
            -int(row["citation_rows"]),
            str(row["violation_code"]),
            str(row["violation_description"]),
        )
    )

    summary: dict[str, object] = {
        "project_title": "NYC Restaurant Inspection Risk Analysis",
        "source": {
            "dataset_id": DATASET_ID,
            "dataset_url": DATASET_PAGE,
            "input_sha256": list(profile.input_sha256),
        },
        "window": {
            "start": cutoff.isoformat(),
            "end": profile.latest_valid_inspection_date.isoformat(),
            "latest_record_timestamp": latest_record_timestamp.isoformat(sep=" ")
            if latest_record_timestamp
            else None,
        },
        "counts": {
            "source_rows_read": profile.source_rows_read,
            "unique_source_rows": profile.unique_source_rows,
            "exact_duplicates_removed": profile.exact_duplicates_removed,
            "retained_citation_rows": retained_rows,
            "scored_inspection_events": len(events),
            "active_restaurant_ids_with_scored_event": len(
                {event.camis for event in events}
            ),
        },
        "metrics": {
            "average_score": round(_mean(scores), 2),
            "median_score": round(float(statistics.median(scores)), 2),
            "score_28_plus_rate": round(
                _rate(event.score >= 28 for event in events), 4
            ),
            "score_13_or_lower_rate": round(
                _rate(event.score <= 13 for event in events), 4
            ),
            "average_violation_count": round(
                _mean(event.violation_count for event in events), 2
            ),
            "average_critical_count": round(
                _mean(event.critical_count for event in events), 2
            ),
        },
        "responsible_use": {
            "grain": "one scored event per CAMIS + inspection_date + inspection_type",
            "leakage": "Concurrent violation counts are outcome components, not prospective predictors.",
            "fairness": "Borough and cuisine aggregates must not be used for targeting or adverse decisions.",
            "forecast": "No future restaurant score or citywide trend is forecast.",
        },
    }
    return AnalysisResult(
        summary=summary,
        borough_summary=borough_summary,
        score_band_by_borough=score_bands,
        cuisine_summary=cuisine_summary,
        top_violation_codes=violation_rows[:25],
    )


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def write_result(result: AnalysisResult, output_dir: Path) -> list[Path]:
    output_dir = Path(output_dir).expanduser().resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    summary_path = output_dir / "analysis_summary.json"
    summary_path.write_text(
        json.dumps(result.summary, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    outputs = [summary_path]
    tables = {
        "borough_summary.csv": result.borough_summary,
        "score_band_by_borough.csv": result.score_band_by_borough,
        "cuisine_summary.csv": result.cuisine_summary,
        "top_violation_codes.csv": result.top_violation_codes,
    }
    for name, rows in tables.items():
        path = output_dir / name
        _write_csv(path, rows)
        outputs.append(path)
    scope = (
        f"{result.summary['window']['start']} through {result.summary['window']['end']}"
    )
    outputs.extend(
        write_borough_charts(result.borough_summary, output_dir / "charts", scope=scope)
    )
    return outputs


def analyze_to_directory(
    input_paths: Sequence[Path], output_dir: Path, *, minimum_cuisine_events: int = 250
) -> AnalysisResult:
    result = analyze_files(input_paths, minimum_cuisine_events=minimum_cuisine_events)
    write_result(result, output_dir)
    return result
