import pytest

from app.services.risk import risk_band, validate_incident_transition


@pytest.mark.parametrize(
    ("score", "expected"),
    [(1, "low"), (4, "low"), (5, "medium"), (9, "medium"),
     (10, "high"), (16, "high"), (17, "critical"), (25, "critical")],
)
def test_risk_band_thresholds(score: int, expected: str) -> None:
    assert risk_band(score) == expected


def test_risk_band_rejects_out_of_range_scores() -> None:
    with pytest.raises(ValueError):
        risk_band(0)
    with pytest.raises(ValueError):
        risk_band(26)


def test_incident_transition_rules() -> None:
    assert validate_incident_transition("open", "investigating")
    assert validate_incident_transition("investigating", "contained")
    assert validate_incident_transition("resolved", "investigating")
    assert not validate_incident_transition("closed", "investigating")
    assert not validate_incident_transition("open", "resolved")
