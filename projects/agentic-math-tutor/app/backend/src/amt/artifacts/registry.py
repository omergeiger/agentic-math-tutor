"""Artifact registry (ADR-0007 section 1): loads `app/shared/artifact-schemas` and is the parameter validation gate.

A deliberately small validator covers the JSON Schema subset the template schemas use (type, enum, const, bounds, pattern,
items, required, additionalProperties). Reason codes are the fixed list of ladder-config `artifact_events.reason_code_values`;
messages never carry parameter values.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from typing import Any

import yaml

SHARED_DIR = Path(__file__).resolve().parents[4] / "shared" / "artifact-schemas"
REASON_CODES = frozenset(
    {
        "render_error",
        "params_invalid",
        "template_not_allowed",
        "mode_not_allowed_at_rung",
        "answer_leak_guard",
        "load_timeout",
    }
)


class ArtifactError(ValueError):
    """A gateway refusal. `reason_code` is from the fixed list; the message holds no parameter values."""

    def __init__(self, reason_code: str) -> None:
        if reason_code not in REASON_CODES:
            raise ValueError("unknown reason code")
        super().__init__(reason_code)
        self.reason_code = reason_code


@dataclass(frozen=True)
class Mode:
    id: str
    student_acts: bool
    reveals_method: bool
    reveals_solution: bool
    min_rung: int
    min_rung_free_response: int | None


def _as_dict(doc: Any) -> dict[str, Any]:
    if not isinstance(doc, dict):
        raise ArtifactError("params_invalid")
    return doc


@cache
def manifest() -> dict[str, Any]:
    doc = yaml.safe_load((SHARED_DIR / "manifest.yaml").read_text(encoding="utf-8"))
    return _as_dict(doc)


@cache
def schema(template_id: str) -> dict[str, Any]:
    if template_id not in manifest():
        raise ArtifactError("template_not_allowed")
    doc = json.loads((SHARED_DIR / f"{template_id}.schema.json").read_text(encoding="utf-8"))
    return _as_dict(doc)


def modes(template_id: str) -> dict[str, Mode]:
    if template_id not in manifest():
        raise ArtifactError("template_not_allowed")
    return {
        m["id"]: Mode(
            m["id"],
            m["student_acts"],
            m["reveals_method"],
            m["reveals_solution"],
            m.get("min_rung", 1),
            m.get("min_rung_free_response"),
        )
        for m in manifest()[template_id]["modes"]
    }


def _ok(value: Any, sch: dict[str, Any]) -> bool:
    if "const" in sch and value != sch["const"]:
        return False
    if "enum" in sch and value not in sch["enum"]:
        return False
    t = sch.get("type")
    if t == "string":
        return (
            isinstance(value, str)
            and len(value) <= sch.get("maxLength", 10**6)
            and ("pattern" not in sch or re.search(sch["pattern"], value) is not None)
        )
    if t == "boolean":
        return isinstance(value, bool)
    if t == "integer":
        return (
            isinstance(value, int)
            and not isinstance(value, bool)
            and sch.get("minimum", value) <= value <= sch.get("maximum", value)
        )
    if t == "array":
        return (
            isinstance(value, list)
            and sch.get("minItems", 0) <= len(value) <= sch.get("maxItems", len(value))
            and all(_ok(v, sch["items"]) for v in value)
        )
    if t == "object":
        if not isinstance(value, dict):
            return False
        props: dict[str, Any] = sch.get("properties", {})
        if sch.get("additionalProperties") is False and set(value) - set(props):
            return False
        if any(r not in value for r in sch.get("required", [])):
            return False
        return all(_ok(v, props[k]) for k, v in value.items() if k in props)
    return True


def validate_params(template_id: str, params: Any) -> dict[str, Any]:
    """Return the params when valid for the template schema, else raise `params_invalid` (or `template_not_allowed`)."""
    if not _ok(params, schema(template_id)):
        raise ArtifactError("params_invalid")
    return _as_dict(params)


def check_mode_for_rung(template_id: str, mode_id: str, rung: int, *, free_response: bool = False) -> Mode:
    """ADR-0007 Amendment 1 rule: refuse below the effective `min_rung`; a solution-revealing mode only at rung 4."""
    mode = modes(template_id).get(mode_id)
    if mode is None:
        raise ArtifactError("params_invalid")
    floor = mode.min_rung_free_response if free_response and mode.min_rung_free_response else mode.min_rung
    if (mode.reveals_solution and rung != 4) or (mode.reveals_method and rung < 2) or rung < floor:
        raise ArtifactError("mode_not_allowed_at_rung")
    return mode
