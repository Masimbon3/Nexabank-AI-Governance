from typing import Literal

RiskBand = Literal["low", "medium", "high", "critical"]
IncidentStatus = Literal["open", "investigating", "contained", "resolved", "closed"]

_ALLOWED_INCIDENT_TRANSITIONS = {
    "open": {"investigating", "closed"},
    "investigating": {"contained", "resolved", "closed"},
    "contained": {"investigating", "resolved"},
    "resolved": {"closed", "investigating"},
    "closed": set(),
}


def risk_band(score: int) -> RiskBand:
    if not 1 <= score <= 25:
        raise ValueError("Risk score must be between 1 and 25")
    if score <= 4:
        return "low"
    if score <= 9:
        return "medium"
    if score <= 16:
        return "high"
    return "critical"


def validate_incident_transition(current: str, target: str) -> bool:
    return target in _ALLOWED_INCIDENT_TRANSITIONS.get(current, set())
