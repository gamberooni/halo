from __future__ import annotations

from halo.domain.auth.models import UserRole


class TestUserRoleEnum:
    def test_has_outlet_admin(self) -> None:
        assert hasattr(UserRole, "OUTLET_ADMIN")
        assert UserRole.OUTLET_ADMIN == "outlet_admin"

    def test_has_admin(self) -> None:
        assert UserRole.ADMIN == "admin"

    def test_has_staff(self) -> None:
        assert UserRole.STAFF == "staff"
