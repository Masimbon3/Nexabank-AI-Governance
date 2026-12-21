from app.core.permissions import ROLE_PERMISSIONS


def test_owner_can_manage_assessments_and_issue_reports() -> None:
    permissions = ROLE_PERMISSIONS["tenant_owner"]
    assert {"assessments:read", "assessments:write", "assessments:report"} <= permissions


def test_auditor_can_read_assessments_but_cannot_edit_or_issue_reports() -> None:
    permissions = ROLE_PERMISSIONS["auditor"]
    assert "assessments:read" in permissions
    assert "assessments:write" not in permissions
    assert "assessments:report" not in permissions


def test_governance_lead_can_manage_assessments_and_issue_reports() -> None:
    permissions = ROLE_PERMISSIONS["ai_governance_lead"]
    assert {"assessments:read", "assessments:write", "assessments:report"} <= permissions


def test_read_only_executive_can_read_assessments_only() -> None:
    permissions = ROLE_PERMISSIONS["read_only_executive"]
    assert "assessments:read" in permissions
    assert "assessments:write" not in permissions
    assert "assessments:report" not in permissions

def test_security_administrator_can_manage_assessments_and_reports() -> None:
    permissions = ROLE_PERMISSIONS["security_administrator"]
    assert {"assessments:read", "assessments:write", "assessments:report"} <= permissions
