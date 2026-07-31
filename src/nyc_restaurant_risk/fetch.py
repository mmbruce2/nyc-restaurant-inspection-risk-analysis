"""Fetch the current official NYC Open Data CSV without third-party packages."""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
from urllib.request import Request, urlopen

DATASET_ID = "43nn-pn8j"
DATASET_PAGE = "https://data.cityofnewyork.us/Health/DOHMH-New-York-City-Restaurant-Inspection-Results/43nn-pn8j"
FULL_DOWNLOAD_URL = (
    f"https://data.cityofnewyork.us/api/views/{DATASET_ID}/rows.csv?accessType=DOWNLOAD"
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def fetch_current_csv(
    output_path: Path, *, url: str = FULL_DOWNLOAD_URL, timeout: int = 180
) -> dict[str, object]:
    output_path = output_path.expanduser().resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = output_path.with_suffix(output_path.suffix + ".part")
    request = Request(url, headers={"User-Agent": "nyc-inspection-risk-portfolio/0.1"})

    try:
        with (
            urlopen(request, timeout=timeout) as response,
            temporary.open("wb") as destination,
        ):
            while block := response.read(1024 * 1024):
                destination.write(block)
        if temporary.stat().st_size < 100:
            raise ValueError("Official download was unexpectedly small.")
        with temporary.open("rb") as handle:
            header = handle.readline().decode("utf-8-sig", errors="replace").lower()
        if "camis" not in header or "inspection_date" not in header:
            raise ValueError(
                "Official download did not contain the expected NYC inspection header."
            )
        os.replace(temporary, output_path)
    finally:
        if temporary.exists():
            temporary.unlink()

    return {
        "dataset_id": DATASET_ID,
        "source_url": DATASET_PAGE,
        "download_url": url,
        "bytes": output_path.stat().st_size,
        "sha256": sha256_file(output_path),
    }
