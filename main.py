#!/usr/bin/env python3
"""
Multi-Source Candidate Data Transformer — CLI entry point.

Usage:
    python main.py --inputs <file1> <file2> ... [--config <config.json>] [--output <output.json>]

If --config is omitted the default schema (data/config_default.json) is used.
"""
import argparse
import json
import os
import sys

# Ensure the project root is on sys.path so `src.*` imports work
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.parsers.csv_parser import CSVParser
from src.parsers.json_parser import JSONParser
from src.parsers.github_parser import GitHubParser
from src.parsers.txt_parser import TXTParser
from src.merger import merge_candidates
from src.projection import project, ProjectionError


PARSERS_BY_EXT = {
    ".csv": CSVParser,
    ".json": None,  # resolved at runtime (ATS vs GitHub)
    ".txt": TXTParser,
}

DEFAULT_CONFIG = os.path.join(os.path.dirname(__file__), "data", "config_default.json")


def _detect_json_type(file_path: str) -> type:
    """Heuristic: if the JSON contains 'login' or 'html_url' it's a GitHub profile."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and ("login" in data or "html_url" in data):
            return GitHubParser
    except Exception:
        pass
    return JSONParser


def detect_and_parse(file_path: str):
    """Auto-detect file type and return parsed Candidate list."""
    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".csv":
        return CSVParser().parse(file_path)
    elif ext == ".json":
        parser_cls = _detect_json_type(file_path)
        return parser_cls().parse(file_path)
    elif ext == ".txt":
        return TXTParser().parse(file_path)
    else:
        print(f"⚠  Unsupported file type '{ext}' for {file_path} — skipping.")
        return []


def run_pipeline(input_files: list, config_path: str, output_path: str | None):
    """Full pipeline: detect → extract → normalise → merge → project → validate."""

    # ── 1. Parse all sources ────────────────────────────────────────────
    all_candidates = []
    for fpath in input_files:
        if not os.path.isfile(fpath):
            print(f"⚠  File not found: {fpath} — skipping.")
            continue
        parsed = detect_and_parse(fpath)
        print(f"  ✓ Parsed {len(parsed)} candidate(s) from {os.path.basename(fpath)}")
        all_candidates.extend(parsed)

    if not all_candidates:
        print("✗ No candidates extracted from any source.")
        return

    print(f"\n  Total partial records extracted: {len(all_candidates)}")

    # ── 2. Merge & deduplicate ──────────────────────────────────────────
    merged = merge_candidates(all_candidates)
    print(f"  Merged into {len(merged)} unique candidate(s).\n")

    # ── 3. Load config ──────────────────────────────────────────────────
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    # ── 4. Project each candidate & collect results ─────────────────────
    results = []
    for candidate in merged:
        try:
            projected = project(candidate, config)
            results.append(projected)
        except ProjectionError as e:
            print(f"  ✗ Projection error for '{candidate.full_name}': {e}")

    # ── 5. Output ───────────────────────────────────────────────────────
    output_json = json.dumps(results, indent=2, ensure_ascii=False)

    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(output_json)
        print(f"  ✓ Output written to {output_path}")
    else:
        print("─" * 60)
        print(output_json)
        print("─" * 60)

    return results


def main():
    parser = argparse.ArgumentParser(
        description="Multi-Source Candidate Data Transformer"
    )
    parser.add_argument(
        "--inputs", "-i",
        nargs="+",
        required=True,
        help="One or more input files (CSV, JSON, TXT).",
    )
    parser.add_argument(
        "--config", "-c",
        default=DEFAULT_CONFIG,
        help="Path to output-config JSON (default: data/config_default.json).",
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="Path to write the output JSON file. If omitted, prints to stdout.",
    )
    args = parser.parse_args()

    print("=" * 60)
    print("  Multi-Source Candidate Data Transformer")
    print("=" * 60)
    print(f"\n  Config : {os.path.basename(args.config)}")
    print(f"  Inputs : {', '.join(os.path.basename(f) for f in args.inputs)}\n")

    run_pipeline(args.inputs, args.config, args.output)


if __name__ == "__main__":
    main()
