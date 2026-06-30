"""
Projection module: applies a runtime JSON config to reshape the canonical
candidate record into a custom output schema.  Also performs validation.
"""
import re
from typing import Any, Dict, List, Optional
from src.models import Candidate
from src.normalizer import normalize_phone, normalize_skill


class ProjectionError(Exception):
    """Raised when a required field is missing and on_missing == 'error'."""
    pass


def _resolve_path(data: Dict[str, Any], path: str) -> Any:
    """
    Resolve a dot/bracket path against a nested dict.

    Supported patterns:
        "full_name"           → data["full_name"]
        "emails[0]"           → data["emails"][0]
        "links.github"        → data["links"]["github"]
        "skills[].name"       → [item["name"] for item in data["skills"]]
    """
    if not path:
        return None

    # Handle array-map syntax  e.g.  "skills[].name"
    arr_map = re.match(r"^(\w+)\[\]\.(\w+)$", path)
    if arr_map:
        arr_key = arr_map.group(1)
        inner_key = arr_map.group(2)
        arr = data.get(arr_key)
        if not isinstance(arr, list):
            return None
        return [item.get(inner_key) if isinstance(item, dict) else None for item in arr]

    # Handle indexed access  e.g.  "emails[0]"
    idx_match = re.match(r"^(\w+)\[(\d+)\]$", path)
    if idx_match:
        key = idx_match.group(1)
        index = int(idx_match.group(2))
        arr = data.get(key)
        if isinstance(arr, list) and index < len(arr):
            return arr[index]
        return None

    # Handle dot notation  e.g.  "links.github"
    parts = path.split(".")
    current: Any = data
    for part in parts:
        if isinstance(current, dict):
            current = current.get(part)
        else:
            return None
    return current


def _apply_normalize(value: Any, normalize: Optional[str]) -> Any:
    """Apply per-field normalization directives from config."""
    if value is None or normalize is None:
        return value

    norm_lower = normalize.lower().strip()

    if norm_lower == "e.164" or norm_lower == "e164":
        if isinstance(value, str):
            return normalize_phone(value)
        if isinstance(value, list):
            return [normalize_phone(str(v)) for v in value if v]
        return value

    if norm_lower == "canonical":
        if isinstance(value, str):
            return normalize_skill(value)
        if isinstance(value, list):
            return [normalize_skill(str(v)) for v in value if v]
        return value

    return value


def _validate_type(value: Any, expected_type: str) -> bool:
    """Lightweight type check for the projected value."""
    if value is None:
        return True  # null is always allowed at type level; required check is separate
    t = expected_type.lower().strip()
    if t == "string":
        return isinstance(value, str)
    if t == "number":
        return isinstance(value, (int, float))
    if t == "string[]":
        return isinstance(value, list) and all(isinstance(v, str) for v in value)
    if t == "object":
        return isinstance(value, dict)
    if t == "object[]":
        return isinstance(value, list) and all(isinstance(v, dict) for v in value)
    return True  # unknown type → pass


def project(candidate: Candidate, config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Project a canonical Candidate dict through a runtime config.

    Config shape:
    {
      "fields": [
        {"path": "<output_key>", "from": "<canonical_path>", "type": "...",
         "required": bool, "normalize": "E.164"|"canonical"|null},
        ...
      ],
      "include_confidence": true/false,
      "include_provenance": true/false,
      "on_missing": "null" | "omit" | "error"
    }
    """
    canonical = candidate.to_dict()
    on_missing = config.get("on_missing", "null")
    include_confidence = config.get("include_confidence", True)
    include_provenance = config.get("include_provenance", True)

    output: Dict[str, Any] = {}
    fields = config.get("fields", [])

    for field_spec in fields:
        out_key = field_spec.get("path")
        if not out_key:
            continue

        # "from" tells us where to read in the canonical dict;
        # if absent, read from the same path as the output key
        source_path = field_spec.get("from", out_key)
        expected_type = field_spec.get("type", "string")
        required = field_spec.get("required", False)
        norm = field_spec.get("normalize")

        value = _resolve_path(canonical, source_path)

        # Apply normalisation
        value = _apply_normalize(value, norm)

        # Validate type
        if value is not None and not _validate_type(value, expected_type):
            # Try simple coercions
            if expected_type == "string" and not isinstance(value, str):
                value = str(value)
            elif expected_type == "number":
                try:
                    value = float(value)
                except (ValueError, TypeError):
                    value = None

        # Handle missing values
        if value is None or (isinstance(value, (list, dict, str)) and len(value) == 0):
            if required and on_missing == "error":
                raise ProjectionError(
                    f"Required field '{out_key}' (from '{source_path}') is missing."
                )
            if on_missing == "omit":
                continue
            # on_missing == "null" → include the key with None
            output[out_key] = None
        else:
            output[out_key] = value

    # Append metadata
    if include_confidence:
        output["overall_confidence"] = candidate.overall_confidence
    if include_provenance:
        output["provenance"] = [p.to_dict() for p in candidate.provenance]

    return output
