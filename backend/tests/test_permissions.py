from app.core.permissions import ROLE_PERMISSIONS


def test_tenant_owner_can_manage_members() -> None:
    assert "members:manage" in ROLE_PERMISSIONS["tenant_owner"]


def test_auditor_is_read_only() -> None:
    permissions = ROLE_PERMISSIONS["auditor"]
    assert "audit:read" in permissions
    assert "assets:write" not in permissions
    assert "members:manage" not in permissions


def test_read_only_executive_cannot_write_assets() -> None:
    assert "assets:write" not in ROLE_PERMISSIONS["read_only_executive"]


def test_governance_lead_can_manage_and_activate_policies() -> None:
    permissions = ROLE_PERMISSIONS["ai_governance_lead"]
    assert {"policies:read", "policies:write", "policies:activate", "policies:evaluate"} <= permissions


def test_auditor_can_evaluate_but_not_change_policies() -> None:
    permissions = ROLE_PERMISSIONS["auditor"]
    assert "policies:read" in permissions
    assert "policies:evaluate" in permissions
    assert "policies:write" not in permissions
    assert "policies:activate" not in permissions


def test_read_only_executive_cannot_evaluate_or_change_policies() -> None:
    permissions = ROLE_PERMISSIONS["read_only_executive"]
    assert "policies:read" in permissions
    assert "policies:evaluate" not in permissions
    assert "policies:write" not in permissions
