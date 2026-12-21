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
