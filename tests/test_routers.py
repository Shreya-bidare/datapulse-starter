from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest
from fastapi import HTTPException

from backend.app.routers import auth, incidents, quality


# ---------------- AUTH ROUTER ----------------

def test_register_new_user():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None

    user = SimpleNamespace(username="testuser", password="password123")

    with patch.object(auth, "hash_password", return_value="hashed"):
        result = auth.register(user, db)

    assert result["message"] == "User registered successfully"
    db.add.assert_called_once()
    db.commit.assert_called_once()


def test_register_existing_user():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = SimpleNamespace(
        username="testuser"
    )

    user = SimpleNamespace(username="testuser", password="password123")

    with pytest.raises(HTTPException) as error:
        auth.register(user, db)

    assert error.value.status_code == 400
    assert error.value.detail == "Username already exists"
    db.add.assert_not_called()


def test_login_success():
    db = MagicMock()
    existing_user = SimpleNamespace(
        username="testuser",
        hashed_password="hashed",
        role="admin",
    )
    db.query.return_value.filter.return_value.first.return_value = existing_user

    form = SimpleNamespace(username="testuser", password="password123")

    with patch.object(auth, "verify_password", return_value=True), \
         patch.object(auth, "create_access_token", return_value="test-token"):
        result = auth.login(form, db)

    assert result == {
        "access_token": "test-token",
        "token_type": "bearer",
    }


def test_login_unknown_user():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None

    form = SimpleNamespace(username="unknown", password="password123")

    with pytest.raises(HTTPException) as error:
        auth.login(form, db)

    assert error.value.status_code == 401
    assert error.value.detail == "Invalid username or password"


def test_login_wrong_password():
    db = MagicMock()
    existing_user = SimpleNamespace(
        username="testuser",
        hashed_password="hashed",
        role="viewer",
    )
    db.query.return_value.filter.return_value.first.return_value = existing_user

    form = SimpleNamespace(username="testuser", password="wrong")

    with patch.object(auth, "verify_password", return_value=False):
        with pytest.raises(HTTPException) as error:
            auth.login(form, db)

    assert error.value.status_code == 401


# ---------------- INCIDENT ROUTER ----------------

def test_get_incidents():
    db = MagicMock()
    expected = [SimpleNamespace(id=1), SimpleNamespace(id=2)]
    db.query.return_value.order_by.return_value.all.return_value = expected

    result = incidents.get_incidents(db, SimpleNamespace(username="admin"))

    assert result == expected


def test_get_incident_found():
    db = MagicMock()
    expected = SimpleNamespace(id=1, title="Test incident")
    db.query.return_value.filter.return_value.first.return_value = expected

    result = incidents.get_incident(
        1, db, SimpleNamespace(username="admin")
    )

    assert result == expected


def test_get_incident_not_found():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None

    with pytest.raises(HTTPException) as error:
        incidents.get_incident(
            99, db, SimpleNamespace(username="admin")
        )

    assert error.value.status_code == 404


def test_draft_incident():
    db = MagicMock()
    db.refresh.side_effect = lambda incident: setattr(incident, "id", 10)

    request = SimpleNamespace(
        load_id=1,
        title="Negative fares",
        description="Negative fare values detected",
        recommendation="Review failed records",
    )

    result = incidents.draft_incident(
        request, db, SimpleNamespace(username="admin")
    )

    assert result.status == "pending"
    assert result.id == 10
    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_called_once()


def test_approve_incident_success():
    db = MagicMock()
    incident = SimpleNamespace(id=1, status="pending")

    db.query.return_value.filter.return_value.first.return_value = incident

    decision = SimpleNamespace(status="approved")
    current_user = SimpleNamespace(username="admin")

    with patch.object(incidents, "log_action") as mock_log:
        result = incidents.approve_incident(
            1, decision, db, current_user
        )

    assert result.status == "approved"
    mock_log.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_called_once()


def test_reject_incident_success():
    db = MagicMock()
    incident = SimpleNamespace(id=2, status="pending")

    db.query.return_value.filter.return_value.first.return_value = incident

    decision = SimpleNamespace(status="rejected")
    current_user = SimpleNamespace(username="admin")

    with patch.object(incidents, "log_action"):
        result = incidents.approve_incident(
            2, decision, db, current_user
        )

    assert result.status == "rejected"


def test_approve_incident_not_found():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None

    decision = SimpleNamespace(status="approved")

    with pytest.raises(HTTPException) as error:
        incidents.approve_incident(
            99, decision, db, SimpleNamespace(username="admin")
        )

    assert error.value.status_code == 404


def test_approve_incident_invalid_decision():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = (
        SimpleNamespace(id=1, status="pending")
    )

    decision = SimpleNamespace(status="pending")

    with pytest.raises(HTTPException) as error:
        incidents.approve_incident(
            1, decision, db, SimpleNamespace(username="admin")
        )

    assert error.value.status_code == 400


def test_approve_incident_already_processed():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = (
        SimpleNamespace(id=1, status="approved")
    )

    decision = SimpleNamespace(status="rejected")

    with pytest.raises(HTTPException) as error:
        incidents.approve_incident(
            1, decision, db, SimpleNamespace(username="admin")
        )

    assert error.value.status_code == 409


# ---------------- QUALITY ROUTER ----------------

def test_get_quality_checks():
    db = MagicMock()
    expected = [SimpleNamespace(id=1), SimpleNamespace(id=2)]
    db.query.return_value.order_by.return_value.all.return_value = expected

    result = quality.get_quality_checks(
        db, SimpleNamespace(username="admin")
    )

    assert result == expected


def test_quality_summary_with_checks():
    db = MagicMock()

    total_query = MagicMock()
    total_query.count.return_value = 10

    passed_query = MagicMock()
    passed_query.filter.return_value.count.return_value = 8

    failed_query = MagicMock()
    failed_query.filter.return_value.count.return_value = 2

    db.query.side_effect = [total_query, passed_query, failed_query]

    result = quality.get_quality_summary(
        db, SimpleNamespace(username="admin")
    )

    assert result == {
        "total_checks": 10,
        "passed_checks": 8,
        "failed_checks": 2,
        "quality_score": 80.0,
    }


def test_quality_summary_with_no_checks():
    db = MagicMock()

    total_query = MagicMock()
    total_query.count.return_value = 0

    passed_query = MagicMock()
    passed_query.filter.return_value.count.return_value = 0

    failed_query = MagicMock()
    failed_query.filter.return_value.count.return_value = 0

    db.query.side_effect = [total_query, passed_query, failed_query]

    result = quality.get_quality_summary(
        db, SimpleNamespace(username="admin")
    )

    assert result["quality_score"] == 0


def test_create_quality_check():
    db = MagicMock()
    db.refresh.side_effect = lambda check: setattr(check, "id", 5)

    check_data = SimpleNamespace(
        model_dump=lambda: {
            "load_id": 1,
            "rule_name": "null_pickup",
            "status": "PASS",
            "failed_records": 0,
            "severity": "critical",
            "details": "No null values found",
        }
    )

    result = quality.create_quality_check(
        check_data, db, SimpleNamespace(username="admin")
    )

    assert result.id == 5
    assert result.rule_name == "null_pickup"
    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_called_once()


# ---------------- AGENT CITATION TESTS ----------------

def test_extract_citations_from_successful_search_docs():
    import json
    from types import SimpleNamespace

    steps = [
        SimpleNamespace(
            tool_name="search_docs",
            status="success",
            tool_output=json.dumps({
                "results": [
                    {"source": "quality_rules_guide.md", "chunk_index": 3},
                    {"source": "data_contract.md", "chunk_index": 2},
                    {"source": "quality_rules_guide.md", "chunk_index": 3}
                ]
            })
        )
    ]

    import ast
    from pathlib import Path

    source = Path("backend/app/routers/agent.py").read_text()
    tree = ast.parse(source)
    node = next(
        n for n in tree.body
        if isinstance(n, ast.FunctionDef) and n.name == "extract_citations"
    )
    namespace = {"parse_json": json.loads}
    exec(compile(ast.Module(body=[node], type_ignores=[]), "agent.py", "exec"), namespace)
    result = namespace["extract_citations"](steps)

    assert len(result) == 2
    assert result[0]["source"] == "quality_rules_guide.md"
    assert result[1]["source"] == "data_contract.md"


def test_extract_citations_ignores_failed_search_docs():
    import json
    from types import SimpleNamespace

    steps = [
        SimpleNamespace(
            tool_name="search_docs",
            status="failed",
            tool_output=json.dumps({
                "results": [
                    {"source": "data_contract.md", "chunk_index": 2}
                ]
            })
        )
    ]

    import ast
    from pathlib import Path

    source = Path("backend/app/routers/agent.py").read_text()
    tree = ast.parse(source)
    node = next(
        n for n in tree.body
        if isinstance(n, ast.FunctionDef) and n.name == "extract_citations"
    )
    namespace = {"parse_json": json.loads}
    exec(compile(ast.Module(body=[node], type_ignores=[]), "agent.py", "exec"), namespace)
    assert namespace["extract_citations"](steps) == []
