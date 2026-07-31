from __future__ import annotations

import csv
from pathlib import Path
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]


def test_release_tree_has_no_private_paths_or_course_material() -> None:
    excluded_parts = {
        ".venv",
        ".pytest_cache",
        ".ruff_cache",
        "__pycache__",
        "artifacts",
        "outputs",
        ".git",
    }
    forbidden_text = (
        "/" + "Users" + "/",
        "max" + "bruce",
        "acct_" + "3543_filled_" + "rubric",
        "idaa-" + "final-project-expectations",
        "example_" + "connie",
        "example_" + "honeybee",
    )
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in excluded_parts for part in path.parts):
            continue
        if path.suffix.lower() in {".pyc", ".png", ".jpg", ".jpeg", ".webp"}:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore").lower()
        for forbidden in forbidden_text:
            assert forbidden.lower() not in text, (
                f"{path.relative_to(ROOT)} contains {forbidden!r}"
            )


def test_raw_or_row_level_exports_are_not_committed() -> None:
    disallowed_suffixes = {".xlsx", ".docx", ".pptx", ".pdf"}
    for path in ROOT.rglob("*"):
        if not path.is_file() or ".venv" in path.parts:
            continue
        assert path.suffix.lower() not in disallowed_suffixes
    assert not (ROOT / "data" / "raw").exists()


def test_required_responsible_use_disclosures_are_prominent() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8").lower()
    limitations = (ROOT / "docs" / "LIMITATIONS.md").read_text(encoding="utf-8").lower()
    for term in ("leakage", "fairness", "forecast", "survivorship", "not causal"):
        assert term in readme + limitations


def test_committed_reference_is_aggregate_only_and_svgs_are_valid() -> None:
    reference = ROOT / "reference" / "verified_2026-06-23"
    forbidden_fields = {
        "camis",
        "dba",
        "phone",
        "building",
        "street",
        "latitude",
        "longitude",
    }
    for path in reference.glob("*.csv"):
        with path.open(encoding="utf-8", newline="") as handle:
            fields = {
                field.lower() for field in (csv.DictReader(handle).fieldnames or [])
            }
        assert fields.isdisjoint(forbidden_fields), path.name
    for path in reference.glob("*.svg"):
        ElementTree.parse(path)
