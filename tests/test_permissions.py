from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from backend.app.dependencies import require_role


def test_admin_can_access_approval():
    user = SimpleNamespace(role="admin")
    checker = require_role(["admin"])

    assert checker(current_user=user) is user


@pytest.mark.parametrize("role", ["viewer", "data_engineer", "approver"])
def test_non_admin_cannot_access_approval(role):
    user = SimpleNamespace(role=role)
    checker = require_role(["admin"])

    with pytest.raises(HTTPException) as error:
        checker(current_user=user)

    assert error.value.status_code == 403