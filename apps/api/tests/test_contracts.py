from uuid import uuid4

import pytest

from autosoc.domain.contracts import Alert, Analysis, Severity, validate_analysis


def test_analysis_does_not_modify_critical_severity():
    evidence = uuid4()
    alert = Alert(
        uuid4(),
        uuid4(),
        uuid4(),
        Severity.CRITICAL,
        Severity.CRITICAL,
        "P0",
        (evidence,),
    )
    validate_analysis(alert, Analysis(alert.id, Severity.LOW, (evidence,), True))
    assert alert.effective_severity == Severity.CRITICAL


def test_analysis_with_unrelated_evidence_is_rejected():
    alert = Alert(uuid4(), uuid4(), uuid4(), Severity.HIGH, Severity.HIGH, "P1", ())
    with pytest.raises(ValueError):
        validate_analysis(alert, Analysis(alert.id, Severity.LOW, (uuid4(),), True))
