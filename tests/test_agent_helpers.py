import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

# Prevent the SentenceTransformer dependency conflict during tests.
mock_st = ModuleType("sentence_transformers")
mock_st.SentenceTransformer = MagicMock()
sys.modules["sentence_transformers"] = mock_st

from backend.app import agent


def test_normalise_decision_final():
    assert agent.normalise_decision({"action": "final"}) == ("final", None)


def test_normalise_decision_tool():
    assert agent.normalise_decision({
        "action": "tool",
        "tool": "get_load_results"
    }) == ("tool", "get_load_results")


def test_normalise_decision_direct_tool():
    assert agent.normalise_decision({
        "action": "get_load_results"
    }) == ("tool", "get_load_results")


def test_normalise_decision_invalid():
    with pytest.raises(ValueError):
        agent.normalise_decision({"action": "unknown"})


def test_normalise_decision_non_dict():
    with pytest.raises(ValueError):
        agent.normalise_decision("invalid")


def test_normalise_tool_input_load_ids():
    result = agent.normalise_tool_input(
        "compare_profiles",
        {},
        "Compare load ID 2 with load ID 1"
    )
    assert result["load_id"] == 2
    assert result["comparison_load_id"] == 1


def test_normalise_tool_input_search_docs():
    result = agent.normalise_tool_input(
        "search_docs", {}, "Explain negative fares"
    )
    assert result["question"] == "Explain negative fares"


def test_normalise_tool_input_incident_defaults():
    result = agent.normalise_tool_input("draft_incident", {}, "Investigate load 2")
    assert result["load_id"] == 2
    assert result["title"]
    assert result["description"]
    assert result["recommendation"]


def test_normalise_tool_input_unknown():
    with pytest.raises(ValueError):
        agent.normalise_tool_input("unknown_tool", {}, "test")


def test_execute_tool_get_load_results():
    with patch.object(agent, "get_load_results", return_value={"ok": True}) as tool:
        result = agent.execute_tool(MagicMock(), "get_load_results", {"load_id": 2})
    assert result == {"ok": True}
    tool.assert_called_once()


def test_execute_tool_compare_profiles():
    with patch.object(agent, "compare_profiles", return_value={"ok": True}) as tool:
        result = agent.execute_tool(
            MagicMock(),
            "compare_profiles",
            {"load_id": 2, "comparison_load_id": 1}
        )
    assert result == {"ok": True}
    tool.assert_called_once()


def test_execute_tool_search_docs():
    with patch.object(agent, "search_docs", return_value={"ok": True}) as tool:
        result = agent.execute_tool(MagicMock(), "search_docs", {"question": "test"})
    assert result == {"ok": True}
    tool.assert_called_once()


def test_execute_tool_unknown():
    with pytest.raises(ValueError):
        agent.execute_tool(MagicMock(), "unknown_tool", {})


def test_fallback_recommendation_no_evidence():
    result = agent.fallback_recommendation([])
    assert isinstance(result, str)
    assert result


def test_fallback_recommendation_with_loads_and_comparison():
    history = [
        {
            "tool": "get_load_results",
            "status": "success",
            "output": {
                "load_id": 1,
                "month": "2025-01",
                "total_rows": 100,
                "checks": [
                    {
                        "rule_name": "negative_fares",
                        "status": "FAIL",
                        "failed_records": 10,
                        "severity": "critical"
                    }
                ]
            }
        },
        {
            "tool": "get_load_results",
            "status": "success",
            "output": {
                "load_id": 2,
                "month": "2025-02",
                "total_rows": 110,
                "checks": [
                    {
                        "rule_name": "negative_fares",
                        "status": "FAIL",
                        "failed_records": 15,
                        "severity": "critical"
                    }
                ]
            }
        },
        {
            "tool": "compare_profiles",
            "status": "success",
            "output": {
                "comparison_available": True,
                "previous_rows": 100,
                "current_rows": 110,
                "previous_month": "2025-01",
                "current_month": "2025-02",
                "row_difference": 10,
                "percentage_change": 10.0,
                "exceeds_30_percent_threshold": False
            }
        }
    ]

    result = agent.fallback_recommendation(history)
    assert "negative_fares" in result
    assert "2025-02" in result
    assert isinstance(result, str)


def test_fallback_recommendation_docs_only():
    history = [{
        "tool": "search_docs",
        "status": "success",
        "output": {
            "results": [{
                "source": "data_contract.md",
                "content": "Negative fares require investigation."
            }]
        }
    }]

    result = agent.fallback_recommendation(history)
    assert isinstance(result, str)
    assert "data_contract.md" in result


def test_has_required_evidence_load():
    history = [{
        "tool": "get_load_results",
        "status": "success",
        "output": {"load_id": 2}
    }]
    assert agent.has_required_evidence(history, "Investigate load 2")


def test_has_required_evidence_comparison():
    history = [
        {"tool": "get_load_results", "status": "success", "output": {}},
        {"tool": "compare_profiles", "status": "success", "output": {}}
    ]
    assert agent.has_required_evidence(
        history, "Compare load ID 2 with load ID 1"
    )


def test_has_required_evidence_docs():
    history = [{
        "tool": "search_docs",
        "status": "success",
        "output": {"results": []}
    }]
    assert agent.has_required_evidence(
        history, "Find the relevant documentation"
    )


def test_save_step():
    db = MagicMock()

    agent.save_step(
        db,
        run_id=1,
        step_number=1,
        tool_name="search_docs",
        tool_input={"question": "test"},
        tool_output={"result": "ok"},
        status="success"
    )

    db.add.assert_called_once()
    db.commit.assert_called_once()


def test_complete_run():
    db = MagicMock()
    run = SimpleNamespace(id=7)

    result = agent.complete_run(db, run, [])

    assert result["run_id"] == 7
    assert result["status"] == "completed"
    assert run.status == "completed"
    db.commit.assert_called_once()


def test_run_agent_empty_question():
    with pytest.raises(ValueError):
        agent.run_agent(MagicMock(), "", "tester")
