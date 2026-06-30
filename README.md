# Multi-Source Candidate Data Transformer

A deterministic, configurable pipeline that ingests candidate information from
multiple structured and unstructured sources, normalises formats, resolves
conflicts, and produces a single canonical JSON profile per candidate.

## 🌟 Interactive Profiles Dashboard
We have built a beautiful, fully responsive **Candidate Profiles Dashboard** to visualize the resolved output profiles directly in your browser. 
To launch the dashboard, double-click on **`dashboard.html`** or execute:
```bash
open dashboard.html
```
Click on **"View Pipeline Flow"** in the dashboard header to see a detailed step-by-step interactive diagram of the processing stages.

## Quick Start

```bash
# No external dependencies — pure Python 3.10+
cd candidate-transformer

# Run with default config (all fields, provenance + confidence ON)
python3 main.py \
  --inputs data/recruiter_export.csv data/ats_blob.json data/github_profile.json data/recruiter_notes.txt

# Run with custom config (renamed fields, subset, omit missing)
python3 main.py \
  --inputs data/recruiter_export.csv data/ats_blob.json data/github_profile.json data/recruiter_notes.txt \
  --config data/config_custom.json

# Write output to a file instead of stdout
python3 main.py \
  --inputs data/recruiter_export.csv data/ats_blob.json data/github_profile.json data/recruiter_notes.txt \
  --config data/config_default.json \
  --output output/results.json
```

## Run Tests

```bash
python3 -m pytest tests/ -v
# or
python3 -m unittest discover -s tests -v
```

## Project Structure

```
candidate-transformer/
├── main.py                     # CLI entry point
├── README.md
├── data/
│   ├── recruiter_export.csv    # Sample structured source (Recruiter CSV)
│   ├── ats_blob.json           # Sample structured source (ATS JSON)
│   ├── github_profile.json     # Sample unstructured source (GitHub API)
│   ├── recruiter_notes.txt     # Sample unstructured source (free-text)
│   ├── config_default.json     # Default output config
│   └── config_custom.json      # Custom output config (field rename, subset)
├── src/
│   ├── __init__.py
│   ├── models.py               # Canonical data classes
│   ├── normalizer.py           # Phone (E.164), date (YYYY-MM), skill & country normalization
│   ├── merger.py               # Multi-source merge, deduplication & confidence
│   ├── projection.py           # Runtime config → output reshaping + validation
│   └── parsers/
│       ├── __init__.py
│       ├── base.py             # Abstract parser interface
│       ├── csv_parser.py       # Recruiter CSV export parser
│       ├── json_parser.py      # ATS JSON blob parser
│       ├── github_parser.py    # GitHub profile parser
│       └── txt_parser.py       # Recruiter notes (free-text) parser
└── tests/
    ├── __init__.py
    ├── test_normalizer.py      # Normalizer unit tests
    ├── test_merger.py          # Merger unit tests
    └── test_projection.py      # Projection engine unit tests
```

## Pipeline Stages

```
Input Files ─→ Detect ─→ Extract ─→ Normalise ─→ Merge ─→ Project ─→ Validate ─→ Output
```

| Stage       | Description |
|-------------|-------------|
| **Detect**  | Auto-detect file type by extension (.csv, .json, .txt). For JSON, heuristically distinguish ATS blob vs GitHub profile. |
| **Extract** | Parse each file into partial `Candidate` records using source-specific parsers. |
| **Normalise** | Phone → E.164, dates → YYYY-MM, skills → canonical names. |
| **Merge**   | Group candidates by name (case-insensitive), merge fields with confidence-based conflict resolution, deduplicate emails/phones/skills. |
| **Project** | Apply runtime JSON config to reshape the canonical record: select fields, rename, remap from nested paths, apply per-field normalization. |
| **Validate** | Check required fields, verify types, handle missing values per `on_missing` policy (null / omit / error). |

## Source Types Handled

| Source | Type | Confidence | Parser |
|--------|------|-----------|--------|
| Recruiter CSV export | Structured | 0.8 | `CSVParser` |
| ATS JSON blob | Structured | 0.9 | `JSONParser` |
| GitHub profile | Unstructured | 0.7 | `GitHubParser` |
| Recruiter notes (.txt) | Unstructured | 0.5 | `TXTParser` |

## Configurable Output

The output schema is controlled by a JSON config file.  The config can:

- **Select** a subset of fields to include
- **Rename / remap** fields using `"from"` paths (e.g. `"emails[0]"`, `"links.github"`, `"skills[].name"`)
- **Normalise** per-field (e.g. `"normalize": "E.164"` for phones, `"normalize": "canonical"` for skills)
- **Toggle** provenance and confidence metadata
- **Control** missing-value behaviour: `"null"` (include as null), `"omit"` (skip field), or `"error"` (fail if required)

See `data/config_default.json` and `data/config_custom.json` for examples.

## Assumptions & Edge Cases

1. **Candidate matching** — Candidates are matched by normalised full name (case-insensitive). A smarter system could also match by email or phone.
2. **Phone normalisation** — 10-digit US numbers get a `+1` prefix.  Numbers with a `+` prefix are treated as international.
3. **Text parsing** — The TXT parser uses regex heuristics. It handles common patterns (e.g. "Candidate: Name", "reach at email") but won't catch every free-text layout.
4. **No external dependencies** — Runs on Python 3.10+ standard library only.
5. **Garbage input** — Missing or malformed files are skipped with a warning; they never crash the pipeline.
