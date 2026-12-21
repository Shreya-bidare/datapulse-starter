from types import SimpleNamespace
from unittest.mock import MagicMock

from backend.app.audit import log_action


def test_log_action_creates_audit_entry():
    db = MagicMock()
    user = SimpleNamespace(username="shreya")

    log_action(
        db,
        user,
        "incident_approved",
        "Incident 12 approved"
    )

    db.add.assert_called_once()

    entry = db.add.call_args[0][0]

    assert entry.user is user
    assert entry.action == "incident_approved"
    assert entry.details == "Incident 12 approved"


def test_log_action_commits_database():
    db = MagicMock()
    user = SimpleNamespace(username="admin")

    log_action(db, user, "incident_rejected")

    db.commit.assert_called_once()


def test_log_action_without_details():
    db = MagicMock()
    user = SimpleNamespace(username="viewer")

    log_action(db, user, "login")

    entry = db.add.call_args[0][0]

    assert entry.action == "login"
    assert entry.details is None
