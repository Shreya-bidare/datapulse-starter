import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock, patch

# Prevent the local TensorFlow/Keras dependency conflict during testing.
mock_st = ModuleType("sentence_transformers")
mock_st.SentenceTransformer = MagicMock()
sys.modules["sentence_transformers"] = mock_st

from backend.app.agent_tools import (
    get_load_results,
    compare_profiles,
    search_docs,
    draft_incident,
)


def mock_query(db, first_result=None, all_results=None):
    query = MagicMock()
    query.filter.return_value = query
    query.order_by.return_value = query
    query.first.return_value = first_result
    query.all.return_value = all_results or []
    db.query.return_value = query
    return query


def test_get_load_results_not_found():
    db = MagicMock()
    mock_query(db)

    result = get_load_results(db, 99)

    assert result == {"error": "Load 99 was not found."}


def test_get_load_results_returns_check_summary():
    load = SimpleNamespace(
        id=1, month="2025-01", total_rows=1000, status="completed"
    )
    checks = [
        SimpleNamespace(
            rule_name="null_pickup", status="PASS",
            failed_records=0, severity="critical", details="No null values"
        ),
        SimpleNamespace(
            rule_name="negative_fares", status="FAIL",
            failed_records=12, severity="high", details="Negative fares found"
        ),
    ]

    db = MagicMock()
    query = MagicMock()
    query.filter.return_value = query
    query.order_by.return_value = query
    query.first.return_value = load
    query.all.return_value = checks
    db.query.return_value = query

    result = get_load_results(db, 1)

    assert result["load_id"] == 1
    assert result["total_checks"] == 2
    assert result["passed_checks"] == 1
    assert result["failed_checks"] == 1
    assert result["checks"][1]["rule_name"] == "negative_fares"


def test_compare_profiles_load_not_found():
    db = MagicMock()
    mock_query(db)

    result = compare_profiles(db, 99)

    assert result == {"error": "Load 99 was not found."}


def test_compare_profiles_first_month_has_no_comparison():
    load = SimpleNamespace(id=1, month="2025-01", total_rows=1000)

    db = MagicMock()
    query = MagicMock()
    query.filter.return_value = query
    query.order_by.return_value = query
    query.first.return_value = load
    query.all.return_value = [load]
    db.query.return_value = query

    result = compare_profiles(db, 1)

    assert result["comparison_available"] is False
    assert result["current_rows"] == 1000


def test_compare_profiles_normal_change():
    previous = SimpleNamespace(id=1, month="2025-01", total_rows=1000)
    current = SimpleNamespace(id=2, month="2025-02", total_rows=1200)

    db = MagicMock()
    query = MagicMock()
    query.filter.return_value = query
    query.order_by.return_value = query
    query.first.return_value = current
    query.all.return_value = [previous, current]
    db.query.return_value = query

    result = compare_profiles(db, 2)

    assert result["percentage_change"] == 20.0
    assert result["exceeds_30_percent_threshold"] is False


def test_compare_profiles_exceeds_30_percent():
    previous = SimpleNamespace(id=1, month="2025-01", total_rows=1000)
    current = SimpleNamespace(id=2, month="2025-02", total_rows=1500)

    db = MagicMock()
    query = MagicMock()
    query.filter.return_value = query
    query.order_by.return_value = query
    query.first.return_value = current
    query.all.return_value = [previous, current]
    db.query.return_value = query

    result = compare_profiles(db, 2)

    assert result["percentage_change"] == 50.0
    assert result["exceeds_30_percent_threshold"] is True


def test_compare_profiles_previous_rows_zero():
    previous = SimpleNamespace(id=1, month="2025-01", total_rows=0)
    current = SimpleNamespace(id=2, month="2025-02", total_rows=500)

    db = MagicMock()
    query = MagicMock()
    query.filter.return_value = query
    query.order_by.return_value = query
    query.first.return_value = current
    query.all.return_value = [previous, current]
    db.query.return_value = query

    result = compare_profiles(db, 2)

    assert result["percentage_change"] is None
    assert result["exceeds_30_percent_threshold"] is None


def test_search_docs_rejects_empty_question():
    result = search_docs("   ")

    assert result == {"error": "Search question cannot be empty."}


@patch("backend.app.agent_tools.search_documents")
def test_search_docs_returns_retrieved_documents(mock_search):
    mock_search.return_value = [
        {
            "source": "quality_rules_guide.md",
            "chunk_index": 2,
            "content": "Critical rules require review.",
            "distance": 0.123456,
        }
    ]

    result = search_docs("What happens after a critical failure?")

    mock_search.assert_called_once_with(
        "What happens after a critical failure?", top_k=5
    )
    assert len(result["results"]) == 1
    assert result["results"][0]["distance"] == 0.1235
    assert result["results"][0]["source"] == "quality_rules_guide.md"


def test_draft_incident_load_not_found():
    db = MagicMock()
    mock_query(db)

    result = draft_incident(
        db, 99, "Test incident", "Test description", "Review the records"
    )

    assert "not found" in result["error"]
    db.add.assert_not_called()


def test_draft_incident_creates_pending_incident():
    load = SimpleNamespace(id=1)

    db = MagicMock()
    query = MagicMock()
    query.filter.return_value = query
    query.first.return_value = load
    db.query.return_value = query

    def assign_incident_id(incident):
        incident.id = 10

    db.refresh.side_effect = assign_incident_id

    result = draft_incident(
        db,
        1,
        "Negative fares detected",
        "Several negative fare values found.",
        "Review failed records.",
    )

    assert result["incident_id"] == 10
    assert result["load_id"] == 1
    assert result["status"] == "pending"
    assert "Human approval is required" in result["message"]
    db.add.assert_called_once()
    db.commit.assert_called_once()
    db.refresh.assert_called_once()
