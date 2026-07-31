# Verification record

Verified locally on 2026-07-31 before public-repository initialization. Repository
publication and remote CI are separate destination checks performed after this local
verification record was completed.

## Historical snapshot reproduction

The clean-room standard-library implementation was run against the two retained official-format CSV parts identified by these SHA-256 digests:

- `f140f6cd3516137e1113f29a58170cf04859c7ef41c2836253fa5a536f263cb8`
- `c6ad0ade6ff4d27b161757730c0d7cc716392c1bdbe701b9c560d98d4b99d3de`

The independent run reproduced every locked headline value:

| Check | Reproduced value | Result |
| --- | ---: | --- |
| Source rows read | 294,843 | Pass |
| Exact duplicates removed | 121 | Pass |
| Unique source rows | 294,722 | Pass |
| Retained three-year citation rows | 241,212 | Pass |
| Scored inspection events | 67,777 | Pass |
| Active restaurant permit IDs represented | 27,057 | Pass |
| Average score | 18.25 | Pass |
| Median score | 13.0 | Pass |
| Score 28-plus share | 19.02% | Pass |
| Score 13-or-lower share | 59.19% | Pass |
| Analysis window | 2023-06-21 through 2026-06-21 | Pass |
| Source-part hashes | Exact match | Pass |
| Borough event and restaurant counts | Exact match | Pass |

The run emitted seven aggregate-only files totaling approximately 32 KB. It did not emit restaurant-level events, CAMIS values, business names, addresses, phones, or coordinates.

## Package and test verification

- Editable installation from `requirements-dev.txt`: passed.
- Installed console entry point and deterministic demo: passed.
- Pytest: **10 passed**.
- Dependency compatibility check: passed for all six installed packages in the isolated development environment.
- Ruff source and test checks: passed.
- Ruff formatting check: passed for all seven Python files.
- Python 3.9 command-line demo: passed.
- Reference SVG XML validation and visual inspection: passed; the committed chart has a zero baseline, readable labels, exact aggregate values, and a visible non-causal note.
- Official full-download route: returned HTTP 200 with `text/csv` on the verification date.

## Release scan

The 22 intended release files were scanned, including the license and CI workflow added during final review, and excluding ignored environments, caches, generated local artifacts, bytecode, and package-install metadata:

- private absolute-path hits: 0;
- private user-name hits: 0;
- course/rubric/example-source identifiers: 0;
- raw or restaurant-level data files: 0;
- DOCX, XLSX, PPTX, PDF, ZIP, or other course artifacts: 0; and
- Git repositories/remotes/commit metadata: 0.

## Publication review notes

1. The historical raw snapshot is intentionally absent. Exact historical reproduction requires inputs matching the recorded hashes; the included official fetch path analyzes the current mutable dataset instead.
2. Repository initialization and publication are release actions outside this local
   verification record; the current public destination and Actions run are the
   authoritative evidence for those steps.
