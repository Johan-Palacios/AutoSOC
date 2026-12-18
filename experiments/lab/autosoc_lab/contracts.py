"""JSON Schemas for the imported DSS envelope and experimental triage."""

from __future__ import annotations

import json
import os
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

LAB = Path(__file__).resolve().parent.parent
ROOT = LAB.parent.parent
ENVELOPE_SCHEMA = (
    ROOT
    / "docs"
    / "dss"
    / "v0.1.0"
    / "AutoSOC_DSS"
    / "contratos"
    / "event-envelope.schema.json"
)
TRIAGE_SCHEMA = LAB / "ollama" / "triage.schema.json"


def runtime_dir() -> Path:
    """Resolve lab state without moving an existing ignored runtime directory."""
    override = os.environ.get("F00_RUNTIME_DIR")
    if override:
        return Path(override).expanduser().resolve()
    current = LAB / ".runtime"
    legacy = ROOT / "experiments" / "f00" / ".runtime"
    current_has_env = (current / "lab.env").is_file()
    legacy_has_env = (legacy / "lab.env").is_file()
    if current_has_env and legacy_has_env:
        raise RuntimeError(
            "Both current and legacy F00 runtimes contain lab.env; "
            "set F00_RUNTIME_DIR to select one."
        )
    if legacy_has_env or (legacy.is_dir() and not current.is_dir()):
        return legacy.resolve()
    return current.resolve()


def validator(path):
    return Draft202012Validator(
        json.loads(path.read_text(encoding="utf-8")), format_checker=FormatChecker()
    )


def validate_triage(output, alert_id, evidence_ids):
    validator(TRIAGE_SCHEMA).validate(output)
    accepted = set(output["evidence_references"])
    if output["alert_id"] != alert_id or not accepted <= set(evidence_ids):
        raise ValueError("unknown alert or evidence reference")
    if any(
        not set(fact["evidence_ids"]) <= accepted for fact in output["observed_facts"]
    ):
        raise ValueError("fact without an accepted evidence reference")
    if output["analysis_status"] == "abstained" and not output["requires_human_review"]:
        raise ValueError("abstention requires human review")
    return output
