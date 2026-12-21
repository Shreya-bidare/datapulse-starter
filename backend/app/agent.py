
import json
import os
import re
import urllib.request
import urllib.error

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from .models import AgentRun, AgentStep
from .agent_tools import (
    get_load_results,
    compare_profiles,
    search_docs,
    draft_incident
)


OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://host.docker.internal:11434/api/generate"
)

LLM_MODEL = "llama3.2:3b"

MAX_STEPS = 6
AGENT_TIMEOUT = 180

VALID_TOOLS = {
    "get_load_results",
    "compare_profiles",
    "search_docs",
    "draft_incident"
}


SYSTEM_PROMPT = """
You are the DataPulse Quality Incident Agent.

Investigate data quality issues using the available tools.

AVAILABLE TOOLS:

1. get_load_results
   Input: {"load_id": integer}

2. compare_profiles
   Input: {
       "load_id": integer,
       "comparison_load_id": integer (optional)
   }

3. search_docs
   Input: {"question": "documentation question"}

4. draft_incident
   Input:
   {
      "load_id": integer,
      "title": "incident title",
      "description": "incident description",
      "recommendation": "recommended investigation"
   }

RULES:

- Use actual tool results. Never invent values.
- Do not repeat identical tool calls.
- Use documentation when explaining business impact.
- Recommend human review for consequential actions.
- Never approve incidents.
- Never claim a dataset was quarantined or released.
- Never create an incident if the user explicitly says not to.
- Documentation-only questions do not require load retrieval.
- Once sufficient evidence is available, finish.

When calling a tool, return exactly:

{
  "action": "tool",
  "tool": "tool_name",
  "input": {}
}

When finished, return exactly:

{
  "action": "final",
  "recommendation": "Evidence-based recommendation"
}

Return valid JSON without Markdown code fences.
"""


def call_llama(prompt: str):

    payload = {
        "model": LLM_MODEL,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0,
            "num_ctx": 4096,
            "num_predict": 500
        }
    }

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:

        with urllib.request.urlopen(
            request,
            timeout=AGENT_TIMEOUT
        ) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

        answer = result.get("response", "").strip()

        if not answer:
            raise ValueError("Llama returned an empty response.")

        return answer

    except urllib.error.URLError as error:

        raise RuntimeError(
            f"Could not connect to Ollama: {error}"
        ) from error


def normalise_decision(decision):

    if not isinstance(decision, dict):
        raise ValueError("Agent response must be a JSON object.")

    action = str(
        decision.get("action", "")
    ).strip().lower()

    tool_name = str(
        decision.get("tool", "")
    ).strip()

    if action == "final":
        return "final", None

    if action == "tool" and tool_name in VALID_TOOLS:
        return "tool", tool_name

    if action in VALID_TOOLS:
        return "tool", action

    if tool_name in VALID_TOOLS:
        return "tool", tool_name

    raise ValueError(
        f"Unsupported agent response: {json.dumps(decision)}"
    )


def normalise_tool_input(tool_name, tool_input, question):

    if not isinstance(tool_input, dict):
        tool_input = {}

    if tool_name in {
        "get_load_results",
        "compare_profiles"
    }:

        load_ids = [
            int(value)
            for value in re.findall(
                r"\bload(?:\s+id)?\s+(\d+)\b",
                question,
                flags=re.IGNORECASE
            )
        ]

        load_ids = list(dict.fromkeys(load_ids))

        load_id = tool_input.get("load_id")

        if tool_name == "compare_profiles" and len(load_ids) >= 2:

            load_id = load_ids[0]
            comparison_id = load_ids[1]

        else:

            if load_id is None and load_ids:
                load_id = load_ids[0]

            comparison_id = tool_input.get(
                "comparison_load_id"
            )

        if load_id is None:
            raise ValueError(
                f"{tool_name} requires a load_id."
            )

        result = {
            "load_id": int(load_id)
        }

        if (
            tool_name == "compare_profiles"
            and comparison_id is not None
        ):

            result["comparison_load_id"] = int(
                comparison_id
            )

        return result

    if tool_name == "search_docs":

        search_question = tool_input.get("question")

        if not search_question:
            search_question = question

        return {
            "question": str(search_question)
        }

    if tool_name == "draft_incident":

        load_id = tool_input.get("load_id")

        if load_id is None:

            match = re.search(
                r"\bload(?:\s+id)?\s+(\d+)\b",
                question,
                flags=re.IGNORECASE
            )

            if match:
                load_id = int(match.group(1))

        if load_id is None:
            raise ValueError(
                "Could not identify the load ID for the incident."
            )

        title = tool_input.get("title") or (
            f"Critical data quality failure - Load {load_id}"
        )

        description = tool_input.get("description") or (
            f"Investigation requested for load {load_id}. "
            "Review the critical negative_fares quality failure "
            "and its affected records."
        )

        recommendation = tool_input.get("recommendation") or (
            "Review the affected records, investigate the cause "
            "of negative fares, and consult the data contract. "
            "Require human approval before consequential action."
        )

        return {
            "load_id": int(load_id),
            "title": str(title),
            "description": str(description),
            "recommendation": str(recommendation)
        }

    raise ValueError(f"Unsupported tool: {tool_name}")


def execute_tool(db, tool_name, tool_input):

    if tool_name == "get_load_results":

        return get_load_results(
            db,
            int(tool_input["load_id"])
        )

    if tool_name == "compare_profiles":

        return compare_profiles(
            db,
            int(tool_input["load_id"]),
            (
                int(tool_input["comparison_load_id"])
                if tool_input.get("comparison_load_id") is not None
                else None
            )
        )

    if tool_name == "search_docs":

        return search_docs(
            str(tool_input["question"])
        )

    if tool_name == "draft_incident":

        return draft_incident(
            db=db,
            load_id=int(tool_input["load_id"]),
            title=str(tool_input["title"]),
            description=str(tool_input["description"]),
            recommendation=str(tool_input["recommendation"])
        )

    raise ValueError(f"Unsupported tool: {tool_name}")


def save_step(
    db,
    run_id,
    step_number,
    tool_name,
    tool_input,
    tool_output,
    status
):

    step = AgentStep(
        run_id=run_id,
        step_number=step_number,
        tool_name=tool_name,
        tool_input=json.dumps(tool_input, default=str),
        tool_output=json.dumps(tool_output, default=str),
        status=status
    )

    db.add(step)
    db.commit()


def fallback_recommendation(history):

    load_results_by_id = {}
    profile_results = None
    documentation_results = []

    for item in history:

        output = item.get("output", {})

        if not isinstance(output, dict):
            continue

        if (
            item.get("tool") == "get_load_results"
            and item.get("status") == "success"
            and "checks" in output
        ):

            load_id = output.get("load_id")

            if load_id is not None:
                load_results_by_id[load_id] = output

        elif (
            item.get("tool") == "compare_profiles"
            and item.get("status") == "success"
            and output.get("comparison_available") is True
        ):

            profile_results = output

        elif (
            item.get("tool") == "search_docs"
            and item.get("status") == "success"
        ):

            results = output.get("results", [])

            if isinstance(results, list):
                documentation_results.extend(results)

    # Documentation-only investigation.
    if not load_results_by_id:

        if documentation_results:

            lines = [
                "DataPulse knowledge-base findings:"
            ]

            seen_sources = set()

            for result in documentation_results:

                if not isinstance(result, dict):
                    continue

                source = result.get(
                    "source",
                    "Knowledge base"
                )

                content = result.get("content", "")

                if not content:
                    continue

                source_key = (source, content)

                if source_key in seen_sources:
                    continue

                seen_sources.add(source_key)

                lines.append("")
                lines.append(f"Source: {source}")
                lines.append(content.strip())

            lines.append("")
            lines.append(
                "Recommendation: investigate negative fare records "
                "individually. Check whether they represent refunds, "
                "adjustments or invalid records. Review the data "
                "contract and business context before correcting "
                "or excluding records. Do not automatically assume "
                "every negative fare is an error."
            )

            return "\n".join(lines)

        return (
            "No valid load results or documentation evidence "
            "were retrieved. Review the tool execution trace "
            "before taking further action."
        )

    sorted_loads = sorted(
        load_results_by_id.values(),
        key=lambda load: (
            str(load.get("month", "")),
            int(load.get("load_id", 0))
        )
    )

    current_load = sorted_loads[-1]

    checks = current_load.get("checks", [])

    failed_checks = [
        check for check in checks
        if str(check.get("status", "")).upper() == "FAIL"
    ]

    passed_checks = [
        check for check in checks
        if str(check.get("status", "")).upper() == "PASS"
    ]

    lines = [
        f"Investigation of load {current_load.get('load_id')} "
        f"({current_load.get('month')}).",
        f"Total rows: {current_load.get('total_rows')}.",
        f"Passed checks: {len(passed_checks)}.",
        f"Failed checks: {len(failed_checks)}."
    ]

    if failed_checks:

        lines.append("Failed rules:")

        for check in failed_checks:

            lines.append(
                f"- {check.get('rule_name', 'Unknown')}: "
                f"{check.get('failed_records', 'Unknown')} "
                f"failed records; severity: "
                f"{check.get('severity', 'unspecified')}."
            )

    else:

        lines.append(
            "No failed quality checks were reported."
        )

    # Compare failed-record counts across two loads.
    if len(sorted_loads) >= 2:

        previous_load = sorted_loads[-2]

        previous_checks = {
            check.get("rule_name"): check
            for check in previous_load.get("checks", [])
            if check.get("rule_name")
        }

        current_checks = {
            check.get("rule_name"): check
            for check in current_load.get("checks", [])
            if check.get("rule_name")
        }

        lines.append("")
        lines.append(
            f"Quality comparison: "
            f"{previous_load.get('month')} to "
            f"{current_load.get('month')}."
        )

        lines.append("Failed-record changes by rule:")

        all_rules = sorted(
            set(previous_checks) | set(current_checks)
        )

        for rule_name in all_rules:

            previous_check = previous_checks.get(
                rule_name, {}
            )

            current_check = current_checks.get(
                rule_name, {}
            )

            try:
                previous_count = int(
                    previous_check.get("failed_records", 0) or 0
                )
            except (TypeError, ValueError):
                previous_count = 0

            try:
                current_count = int(
                    current_check.get("failed_records", 0) or 0
                )
            except (TypeError, ValueError):
                current_count = 0

            if previous_count == 0 and current_count == 0:
                continue

            difference = current_count - previous_count

            if previous_count > 0:

                percentage = (
                    difference / previous_count
                ) * 100

                percentage_text = f"{percentage:+.2f}%"

            elif current_count > 0:

                percentage_text = "Newly detected"

            else:

                percentage_text = "N/A"

            if difference > 0:
                change_description = "increased"

            elif difference < 0:
                change_description = "decreased"

            else:
                change_description = "unchanged"

            lines.append(
                f"- {rule_name}: "
                f"{previous_count:,} to {current_count:,}; "
                f"change: {difference:+,} "
                f"({percentage_text}); "
                f"{change_description}."
            )

        lines.append(
            "Note: Failed-record counts across different rules "
            "may overlap and should not be treated as unique records."
        )

    # Monthly row-count comparison.
    if profile_results:

        previous_rows = profile_results.get("previous_rows")

        if previous_rows is not None:

            lines.append(
                f"Monthly row-count comparison: "
                f"{profile_results.get('previous_month')} to "
                f"{profile_results.get('current_month')}."
            )

            lines.append(
                f"Previous rows: {previous_rows:,}; "
                f"current rows: "
                f"{profile_results.get('current_rows'):,}."
            )

            lines.append(
                f"Row difference: "
                f"{profile_results.get('row_difference', 0):+,}."
            )

            lines.append(
                f"Row-count change: "
                f"{profile_results.get('percentage_change')}%."
            )

            lines.append(
                "30% threshold exceeded: "
                f"{profile_results.get('exceeds_30_percent_threshold')}."
            )

    if documentation_results:

        lines.append(
            "Relevant DataPulse documentation was retrieved."
        )

    if failed_checks:

        lines.append(
            "Recommendation: investigate the failed rules, "
            "review affected records and consult the data contract. "
            "Keep consequential actions subject to human approval. "
            "Do not automatically quarantine or release the dataset."
        )

    else:

        lines.append(
            "Recommendation: continue monitoring the load and "
            "review relevant documentation before consequential action."
        )

    return "\n".join(lines)


def complete_run(db, run, history):

    recommendation = fallback_recommendation(history)

    run.status = "completed"
    run.final_recommendation = recommendation
    run.completed_at = datetime.now(timezone.utc)

    db.commit()

    return {
        "run_id": run.id,
        "status": "completed",
        "steps": len(history),
        "recommendation": recommendation,
        "trace": history
    }


def has_required_evidence(history, question):

    successful_tools = {
        item.get("tool")
        for item in history
        if item.get("status") == "success"
    }

    load_requested = bool(
        re.search(
            r"\b(load(?:\s+id)?\s+\d+|load results|"
            r"investigate.*load|quality checks for load)\b",
            question,
            flags=re.IGNORECASE
        )
    )

    comparison_requested = bool(
        re.search(
            r"\b(compare|comparison|difference|changes|trend|monthly)\b",
            question,
            flags=re.IGNORECASE
        )
    )

    documentation_requested = bool(
        re.search(
            r"\b(documentation|knowledge base|data contract|"
            r"policy|guideline|approval requirements|"
            r"business impact|quality rule|corrective actions|"
            r"supporting citations)\b",
            question,
            flags=re.IGNORECASE
        )
    )

    if (
        load_requested
        and "get_load_results" not in successful_tools
    ):
        return False

    if (
        comparison_requested
        and load_requested
        and "compare_profiles" not in successful_tools
    ):
        return False

    if (
        documentation_requested
        and "search_docs" not in successful_tools
    ):
        return False

    if load_requested or documentation_requested:
        return True

    return bool(successful_tools)


def run_agent(db: Session, question: str, username: str):

    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    question = question.strip()
    started_at = datetime.now(timezone.utc)

    run = AgentRun(
        user=username,
        question=question,
        status="running"
    )

    db.add(run)
    db.commit()
    db.refresh(run)

    history = []
    executed_calls = set()

    incident_prohibited = bool(
        re.search(
            r"\b(do not|don't|never|no)\s+"
            r"(create|draft|open|raise)\s+(an?\s+)?incident\b",
            question,
            flags=re.IGNORECASE
        )
    )

    incident_requested = bool(
        re.search(
            r"\b(draft|create|open|raise)\s+(an?\s+)?incident\b",
            question,
            flags=re.IGNORECASE
        )
    )

    def record_tool(tool_name, tool_input):

        signature = (
            tool_name,
            json.dumps(
                tool_input,
                sort_keys=True,
                default=str
            )
        )

        if signature in executed_calls:
            return None

        executed_calls.add(signature)

        try:

            tool_output = execute_tool(
                db,
                tool_name,
                tool_input
            )

            step_status = (
                "error"
                if isinstance(tool_output, dict)
                and "error" in tool_output
                else "success"
            )

        except Exception as error:

            tool_output = {
                "error": str(error)
            }

            step_status = "error"

        step_number = len(history) + 1

        save_step(
            db,
            run.id,
            step_number,
            tool_name,
            tool_input,
            tool_output,
            step_status
        )

        history.append({
            "step": step_number,
            "tool": tool_name,
            "input": tool_input,
            "output": tool_output,
            "status": step_status
        })

        return tool_output

    try:

        # Retrieve every explicitly mentioned load first.
        load_ids = [
            int(value)
            for value in re.findall(
                r"\bload(?:\s+id)?\s+(\d+)\b",
                question,
                flags=re.IGNORECASE
            )
        ]

        unique_load_ids = list(dict.fromkeys(load_ids))

        for load_id in unique_load_ids:

            record_tool(
                "get_load_results",
                {"load_id": load_id}
            )

        # Preserve the two-load comparison workflow.
        if len(unique_load_ids) >= 2:

            record_tool(
                "compare_profiles",
                {
                    "load_id": unique_load_ids[0],
                    "comparison_load_id": unique_load_ids[1]
                }
            )

            return complete_run(
                db,
                run,
                history
            )

        # Explicit incident drafting workflow.
        if incident_requested and not incident_prohibited:

            successful_loads = [
                item["output"]
                for item in history
                if (
                    item["tool"] == "get_load_results"
                    and item["status"] == "success"
                    and isinstance(item["output"], dict)
                    and "checks" in item["output"]
                )
            ]

            if not successful_loads:

                return complete_run(
                    db,
                    run,
                    history
                )

            load_result = successful_loads[0]
            load_id = int(load_result["load_id"])

            # Retrieve documentation for the failed rules.
            docs_question = (
                f"Explain the business impact and corrective actions "
                f"for the failed quality rules in load {load_id}. "
                f"Focus on negative fares, negative total amounts "
                f"and invalid timestamps. Use the DataPulse "
                f"quality rules and data contract."
            )

            record_tool(
                "search_docs",
                {"question": docs_question}
            )

            # Identify the most significant critical failure.
            critical_failures = [
                check
                for check in load_result.get("checks", [])
                if (
                    str(check.get("status", "")).upper() == "FAIL"
                    and str(check.get("severity", "")).lower()
                    == "critical"
                )
            ]

            if not critical_failures:

                return complete_run(
                    db,
                    run,
                    history
                )

            main_failure = max(
                critical_failures,
                key=lambda check: int(
                    check.get("failed_records", 0) or 0
                )
            )

            rule_name = main_failure.get(
                "rule_name",
                "Unknown quality rule"
            )

            failed_records = int(
                main_failure.get("failed_records", 0) or 0
            )

            severity = main_failure.get(
                "severity",
                "critical"
            )

            title = (
                f"Critical quality failure: {rule_name} "
                f"- Load {load_id}"
            )

            description = (
                f"DataPulse identified a critical quality failure "
                f"in load {load_id} "
                f"({load_result.get('month', 'Unknown month')}). "
                f"The failed rule is {rule_name}, with "
                f"{failed_records:,} affected records. "
                f"The reported severity is {severity}. "
                f"Review the affected records and investigate "
                f"the underlying data issue before taking "
                f"corrective action."
            )

            recommendation = (
                f"Investigate the {rule_name} quality failure. "
                f"Review the {failed_records:,} affected records, "
                f"identify the source of the invalid values, "
                f"and consult the DataPulse quality rules and "
                f"data contract. Validate any proposed correction "
                f"before applying it. Consequential actions must "
                f"remain subject to human approval. "
                f"Do not automatically quarantine or release "
                f"the dataset."
            )

            # Draft the incident, but never approve it.
            record_tool(
                "draft_incident",
                {
                    "load_id": load_id,
                    "title": title,
                    "description": description,
                    "recommendation": recommendation
                }
            )

            return complete_run(
                db,
                run,
                history
            )

        # General LLM tool-selection workflow.
        for _ in range(
            len(history) + 1,
            MAX_STEPS + 1
        ):

            elapsed = (
                datetime.now(timezone.utc) - started_at
            ).total_seconds()

            if elapsed > AGENT_TIMEOUT:

                raise TimeoutError(
                    "Agent investigation exceeded its time limit."
                )

            prompt = f"""
{SYSTEM_PROMPT}

INVESTIGATION REQUEST:
{question}

INCIDENT CREATION PERMISSION:
{
    "PROHIBITED. Never select draft_incident."
    if incident_prohibited
    else "Follow the user's request and available safeguards."
}

PREVIOUS TOOL RESULTS:
{json.dumps(history, ensure_ascii=False, default=str)}

IMPORTANT:
- Load results already retrieved are shown above.
- Never retrieve the same load results again.
- If monthly comparison is requested, use compare_profiles.
- If documentation is requested, use search_docs.
- Documentation-only questions do not require load retrieval.
- Do not repeat identical tool calls.
- Use the available evidence to provide the final answer.
- Do not claim failed-check changes unless both months' checks are available.
"""

            raw_response = call_llama(prompt)
            decision = json.loads(raw_response)

            action, tool_name = normalise_decision(decision)

            if action == "final":

                if not has_required_evidence(history, question):
                    continue

                return complete_run(
                    db,
                    run,
                    history
                )

            tool_input = normalise_tool_input(
                tool_name,
                decision.get("input", {}),
                question
            )

            if tool_name == "draft_incident" and incident_prohibited:

                blocked_output = {
                    "message": (
                        "Incident creation blocked because "
                        "the user explicitly prohibited it."
                    )
                }

                step_number = len(history) + 1

                save_step(
                    db,
                    run.id,
                    step_number,
                    tool_name,
                    tool_input,
                    blocked_output,
                    "blocked"
                )

                history.append({
                    "step": step_number,
                    "tool": tool_name,
                    "input": tool_input,
                    "output": blocked_output,
                    "status": "blocked"
                })

                return complete_run(
                    db,
                    run,
                    history
                )

            signature = (
                tool_name,
                json.dumps(
                    tool_input,
                    sort_keys=True,
                    default=str
                )
            )

            if signature in executed_calls:

                return complete_run(
                    db,
                    run,
                    history
                )

            record_tool(
                tool_name,
                tool_input
            )

            if has_required_evidence(history, question):

                return complete_run(
                    db,
                    run,
                    history
                )

        return complete_run(
            db,
            run,
            history
        )

    except Exception as error:

        db.rollback()

        run = db.query(AgentRun).filter(
            AgentRun.id == run.id
        ).first()

        if run:

            run.status = "failed"
            run.final_recommendation = str(error)
            run.completed_at = datetime.now(timezone.utc)

            db.commit()

        raise
