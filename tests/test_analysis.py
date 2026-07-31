from __future__ import annotations

import json
from pathlib import Path

import pytest

from nyc_restaurant_risk.analysis import analyze_files, analyze_to_directory, parse_date
from nyc_restaurant_risk.fetch import fetch_current_csv

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "data" / "synthetic" / "inspection_rows.csv"


def test_date_parser_supports_socrata_formats() -> None:
    assert parse_date("2026-06-21T00:00:00.000").isoformat() == "2026-06-21"
    assert parse_date("06/21/2026 12:00:00 AM").isoformat() == "2026-06-21"
    assert parse_date("") is None


def test_synthetic_fixture_collapses_and_filters_at_event_grain() -> None:
    result = analyze_files([FIXTURE], minimum_cuisine_events=1)
    counts = result.summary["counts"]
    metrics = result.summary["metrics"]
    assert counts == {
        "source_rows_read": 11,
        "unique_source_rows": 10,
        "exact_duplicates_removed": 1,
        "retained_citation_rows": 7,
        "scored_inspection_events": 4,
        "active_restaurant_ids_with_scored_event": 2,
    }
    assert result.summary["window"]["start"] == "2023-06-30"
    assert result.summary["window"]["end"] == "2026-06-30"
    assert metrics["average_score"] == 19.5
    assert metrics["median_score"] == 20.0
    assert metrics["score_28_plus_rate"] == 0.5
    assert metrics["score_13_or_lower_rate"] == 0.5
    assert metrics["average_violation_count"] == 1.25
    assert metrics["average_critical_count"] == 0.75


def test_output_is_aggregate_only_and_deterministic(tmp_path: Path) -> None:
    first = tmp_path / "first"
    second = tmp_path / "second"
    analyze_to_directory([FIXTURE], first, minimum_cuisine_events=1)
    analyze_to_directory([FIXTURE], second, minimum_cuisine_events=1)
    expected = {
        "analysis_summary.json",
        "borough_summary.csv",
        "score_band_by_borough.csv",
        "cuisine_summary.csv",
        "top_violation_codes.csv",
        "charts/average_score_by_borough.svg",
        "charts/score_28_plus_share_by_borough.svg",
    }
    first_files = {
        str(path.relative_to(first)) for path in first.rglob("*") if path.is_file()
    }
    assert first_files == expected
    for relative in expected:
        assert (first / relative).read_bytes() == (second / relative).read_bytes()
    combined = "\n".join(
        path.read_text(encoding="utf-8") for path in first.rglob("*") if path.is_file()
    )
    assert "DEMO BRONX CAFE" not in combined
    assert "90000001" not in combined
    assert "latitude" not in combined.lower()


def test_reference_claim_chain_is_internally_consistent() -> None:
    reference = json.loads(
        (ROOT / "reference" / "verified_2026-06-23" / "summary.json").read_text()
    )
    counts = reference["counts"]
    assert counts["source_rows_observed"] == 294_843
    assert counts["retained_citation_rows"] == 241_212
    assert counts["scored_inspection_events"] == 67_777
    assert counts["active_restaurant_ids_with_scored_event"] == 27_057
    assert (
        sum(part["rows_excluding_header"] for part in reference["source_parts"])
        == 294_843
    )


def test_invalid_cuisine_threshold_is_rejected() -> None:
    with pytest.raises(ValueError, match="at least 1"):
        analyze_files([FIXTURE], minimum_cuisine_events=0)


def test_fetch_path_streams_and_validates_an_official_format_csv(
    tmp_path: Path,
) -> None:
    destination = tmp_path / "download.csv"
    result = fetch_current_csv(destination, url=FIXTURE.as_uri())
    assert destination.read_bytes() == FIXTURE.read_bytes()
    assert result["bytes"] == FIXTURE.stat().st_size
    assert len(result["sha256"]) == 64
    assert not (tmp_path / "download.csv.part").exists()
