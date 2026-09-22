"""MCP server for the Agentic Harness Evaluation plugin.

Scores an AI/agentic application against the 23-dimension / 4-cluster /
5-level PhoenixDX maturity canvas and returns results in a fixed structured
shape so every run is comparable. Logic lives in plain `_verb` functions;
the `@mcp.tool()` wrappers are thin so the logic is unit-testable without
a running MCP client.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path

from mcp.server.fastmcp import FastMCP

SERVER_DIR = Path(__file__).resolve().parent
CANVAS_PATH = Path(os.environ.get("AHE_CANVAS_PATH", SERVER_DIR / "canvas.json"))
DATA_DIR = Path(os.environ.get("AHE_DATA_DIR", SERVER_DIR / "data" / "runs"))

mcp = FastMCP("agentic-harness-eval")


def _load_canvas() -> dict:
    with open(CANVAS_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


CANVAS = _load_canvas()
DIMENSIONS_BY_ID = {d["id"]: d for d in CANVAS["dimensions"]}
GATE_IDS = {d["id"] for d in CANVAS["dimensions"] if d["gate"]}
VALID_CONFIDENCE = set(CANVAS["confidence_values"])
VALID_MODES = set(CANVAS["assessment_modes"].keys())
# Advisory and Not assessed carry no level: a level recorded against a dimension
# nobody could examine enters the cluster averages and the verdict as though it
# had been observed, which is the one way this instrument can manufacture a
# finding against the solution out of a gap in the engagement.
LEVELLESS_MODES = {"Advisory", "Not assessed"}
VALID_LEVELS = {rung["level"] for rung in CANVAS["ladder"]}
VALID_SEVERITY = set(CANVAS["severity_bands"].keys())
VALID_COMPLEXITY = set(CANVAS["complexity_bands"].keys())
VALID_STATUS = set(CANVAS["status_definitions"].keys())


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _run_path(run_id: str) -> Path:
    safe = "".join(c for c in run_id if c.isalnum() or c in ("-", "_")) or "run"
    return DATA_DIR / f"{safe}.json"


def _load_run(run_id: str) -> dict:
    path = _run_path(run_id)
    if not path.exists():
        return {"run_id": run_id, "app_name": "", "created_at": _now(), "scores": {}, "findings": {}}
    with open(path, "r", encoding="utf-8") as f:
        run = json.load(f)
    run.setdefault("findings", {})
    return run


def _save_run(run: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(_run_path(run["run_id"]), "w", encoding="utf-8") as f:
        json.dump(run, f, indent=2)


def _list_canvas() -> dict:
    return CANVAS


def _start_run(run_id: str, app_name: str = "") -> dict:
    if not run_id:
        raise ValueError("run_id is required")
    path = _run_path(run_id)
    if path.exists():
        return _load_run(run_id)
    run = {"run_id": run_id, "app_name": app_name, "created_at": _now(), "scores": {}, "findings": {}}
    _save_run(run)
    return run


def _record_score(
    run_id: str,
    dimension_id: int,
    level: int = None,
    confidence: str = "",
    evidence: str = "",
    note: str = "",
    recommendation: str = "",
    assessment_mode: str = "Assessed",
) -> dict:
    if dimension_id not in DIMENSIONS_BY_ID:
        raise ValueError(f"unknown dimension_id {dimension_id}; call list_canvas for valid ids 1-23")
    if assessment_mode not in VALID_MODES:
        raise ValueError(f"assessment_mode must be one of {sorted(VALID_MODES)}")

    if assessment_mode in LEVELLESS_MODES:
        if level is not None:
            raise ValueError(
                f"a dimension recorded as {assessment_mode!r} carries no level -- it was never "
                "observed, so any level here would enter the cluster averages and the verdict as "
                "though it had been. Record the mode and say what is missing in `note`, and raise "
                "a finding against the engagement rather than against the solution"
            )
        confidence = confidence or "Not assessed"
    else:
        if level not in VALID_LEVELS:
            raise ValueError(f"level must be one of {sorted(VALID_LEVELS)} for an Assessed dimension")
        if not confidence:
            raise ValueError(f"confidence is required for an Assessed dimension: one of {sorted(VALID_CONFIDENCE)}")
    if confidence not in VALID_CONFIDENCE:
        raise ValueError(f"confidence must be one of {sorted(VALID_CONFIDENCE)}")

    run = _load_run(run_id)
    entry = {
        "dimension_id": dimension_id,
        "dimension_name": DIMENSIONS_BY_ID[dimension_id]["name"],
        "gate": DIMENSIONS_BY_ID[dimension_id]["gate"],
        "target_level": DIMENSIONS_BY_ID[dimension_id].get("target_level", 3),
        "level": level,
        "assessment_mode": assessment_mode,
        "confidence": confidence,
        "evidence": evidence,
        "note": note,
        "recommendation": recommendation,
        "updated_at": _now(),
    }
    run["scores"][str(dimension_id)] = entry
    _save_run(run)
    return entry


def _record_finding(
    run_id: str,
    dimension_id: int,
    title: str,
    severity: str,
    complexity: str,
    description: str = "",
    note: str = "",
    recommendation: str = "",
    status: str = "Open",
    owner: str = "",
    review_date: str = "",
    evidence_of_closure: str = "",
    finding_id: str = "",
) -> dict:
    """Record or update one finding. Findings are the register (Description/Note/Recommendation)
    that sit alongside dimension scores; the go-live verdict checks them for open Critical/High
    items in addition to dimension levels. Call again with the same finding_id to correct one
    (e.g. moving status from Open to Closed with evidence_of_closure filled in)."""
    if dimension_id not in DIMENSIONS_BY_ID:
        raise ValueError(f"unknown dimension_id {dimension_id}; call list_canvas for valid ids 1-23")
    if severity not in VALID_SEVERITY:
        raise ValueError(f"severity must be one of {sorted(VALID_SEVERITY)}")
    if complexity not in VALID_COMPLEXITY:
        raise ValueError(f"complexity must be one of {sorted(VALID_COMPLEXITY)}")
    if status not in VALID_STATUS:
        raise ValueError(f"status must be one of {sorted(VALID_STATUS)}")
    if status == "Closed" and not evidence_of_closure:
        raise ValueError(
            "Closed findings require evidence_of_closure (the eval/test run and what it was run "
            "against) -- an assertion that it is fixed is not evidence"
        )
    if status == "Accepted Risk" and not (owner and review_date):
        raise ValueError("Accepted Risk findings require a named owner and a review_date")

    run = _load_run(run_id)
    fid = finding_id or str(len(run["findings"]) + 1)
    entry = {
        "finding_id": fid,
        "dimension_id": dimension_id,
        "dimension_name": DIMENSIONS_BY_ID[dimension_id]["name"],
        "cluster": DIMENSIONS_BY_ID[dimension_id]["cluster"],
        "gate": DIMENSIONS_BY_ID[dimension_id]["gate"],
        "title": title,
        "severity": severity,
        "complexity": complexity,
        "status": status,
        "description": description,
        "note": note,
        "recommendation": recommendation,
        "owner": owner,
        "review_date": review_date,
        "evidence_of_closure": evidence_of_closure,
        "updated_at": _now(),
    }
    run["findings"][fid] = entry
    _save_run(run)
    return entry


def _list_findings(run_id: str, dimension_id: int = None, status: str = None) -> list:
    run = _load_run(run_id)
    findings = list(run["findings"].values())
    if dimension_id is not None:
        findings = [f for f in findings if f["dimension_id"] == dimension_id]
    if status is not None:
        findings = [f for f in findings if f["status"] == status]
    return findings


def _compute_verdict(dimensions_out: list, findings: list, gates_complete: bool) -> str:
    # A gate nobody could examine is not a gate that failed. Returning a "Not ready"
    # form here would report a gap in the engagement as a defect in the solution,
    # which is the one thing the canvas says never to do.
    if not gates_complete:
        return "Incomplete - not assessable"

    scored = [d for d in dimensions_out if d["level"] is not None]
    gate_rows = [d for d in scored if d["gate"]]
    gates_all_l4 = bool(gate_rows) and all(d["level"] >= 4 for d in gate_rows)
    no_dimension_below_l3 = all(d["level"] >= 3 for d in scored)

    open_findings = [f for f in findings if f["status"] == "Open"]
    open_critical = [f for f in open_findings if f["severity"] == "Critical"]
    open_high = [f for f in open_findings if f["severity"] == "High"]
    open_high_all_owned = all(f.get("owner") and f.get("review_date") for f in open_high)

    if not (gates_all_l4 and no_dimension_below_l3):
        # A gate below L4, or any dimension below L3 -- "Not ready - rebuild" is a
        # judgement call about retirement criteria this heuristic cannot detect on
        # its own; it always returns the remediable form and leaves rebuild to the
        # reviewer's own read of the evidence.
        return "Not ready - remediable"

    if not open_critical and not open_high:
        return "Ready"
    if not open_critical and open_high and open_high_all_owned:
        return "Ready with conditions"
    return "Not ready - remediable"


def _get_evaluation(run_id: str) -> dict:
    run = _load_run(run_id)
    scores = run["scores"]

    dimensions_out = []
    for dim in CANVAS["dimensions"]:
        entry = scores.get(str(dim["id"]))
        dimensions_out.append(
            {
                "dimension_id": dim["id"],
                "cluster": dim["cluster"],
                "name": dim["name"],
                "gate": dim["gate"],
                "target_level": dim.get("target_level", 3),
                "level": entry["level"] if entry else None,
                "assessment_mode": entry.get("assessment_mode", "Assessed") if entry else "Not assessed",
                "confidence": entry["confidence"] if entry else "Not assessed",
                "evidence": entry.get("evidence", "") if entry else "",
                "note": entry.get("note", "") if entry else "",
                "recommendation": entry.get("recommendation", "") if entry else "",
            }
        )

    scored = [d for d in dimensions_out if d["level"] is not None]
    unscored = [d["dimension_id"] for d in dimensions_out if d["level"] is None]

    # A cluster average is only over the dimensions actually observed. The count of
    # what it is over travels with it, because "3.2" over two of five dimensions and
    # "3.2" over five of five are not the same claim, and a bare number cannot be
    # told apart downstream.
    cluster_avgs = {}
    cluster_coverage = {}
    for cluster in CANVAS["clusters"]:
        in_cluster = [d for d in dimensions_out if d["cluster"] == cluster["key"]]
        cluster_scored = [d["level"] for d in in_cluster if d["level"] is not None]
        cluster_avgs[cluster["key"]] = (
            round(sum(cluster_scored) / len(cluster_scored), 2) if cluster_scored else None
        )
        cluster_coverage[cluster["key"]] = {
            "assessed": len(cluster_scored),
            "of": len(in_cluster),
            "not_assessed_ids": [d["dimension_id"] for d in in_cluster if d["level"] is None],
        }

    gate_rows = [d for d in dimensions_out if d["gate"]]
    gate_levels_known = [d["level"] for d in gate_rows if d["level"] is not None]
    gates_complete = len(gate_levels_known) == len(gate_rows)
    gates_not_assessed = [d["dimension_id"] for d in gate_rows if d["level"] is None]

    findings = list(run["findings"].values())
    findings_summary = {
        "total": len(findings),
        "open_critical": sum(1 for f in findings if f["status"] == "Open" and f["severity"] == "Critical"),
        "open_high": sum(1 for f in findings if f["status"] == "Open" and f["severity"] == "High"),
        "open_medium": sum(1 for f in findings if f["status"] == "Open" and f["severity"] == "Medium"),
        "open_low": sum(1 for f in findings if f["status"] == "Open" and f["severity"] == "Low"),
        "closed": sum(1 for f in findings if f["status"] == "Closed"),
        "wont_fix": sum(1 for f in findings if f["status"] == "Won't Fix"),
        "accepted_risk": sum(1 for f in findings if f["status"] == "Accepted Risk"),
    }

    verdict = _compute_verdict(dimensions_out, findings, gates_complete)

    return {
        "run_id": run["run_id"],
        "app_name": run.get("app_name", ""),
        "dimensions": dimensions_out,
        "unscored_dimension_ids": unscored,
        "cluster_averages": cluster_avgs,
        "cluster_coverage": cluster_coverage,
        "cluster_note": CANVAS["cluster_causal_chain"],
        "gates": gate_rows,
        "gates_complete": gates_complete,
        "gates_not_assessed": gates_not_assessed,
        "findings": findings,
        "findings_summary": findings_summary,
        "suggested_verdict": verdict,
        "verdict_is_advisory": True,
        "verdict_note": (
            "Deterministic heuristic against the canvas's own verdict definitions: all 8 gates at "
            "L4, no scored dimension below L3, and open Critical/High findings checked (High "
            "findings must each carry an owner and review_date to allow 'Ready with conditions'). "
            "'Not ready - rebuild' is never inferred automatically -- it requires the reviewer's "
            "own judgement about retirement criteria (repeated failure after constraint updates, "
            "or a gate architecturally unreachable at L4). A gate that was never assessed returns "
            "'Incomplete - not assessable', never a 'Not ready' form: that is a gap in the "
            "engagement and reporting it as a defect in the solution is the one error this "
            "instrument must not make. Always confirm the verdict against the lowest-scoring "
            "dimension and any evidence gaps before it reaches a client or leadership."
        ),
    }


def _format_finding_block(f: dict) -> list:
    lines = [
        f"#### {f['finding_id']}. {f['title']}",
        "",
        f"**{f['severity']} severity · {f['complexity']} complexity"
        + (" · Gate" if f["gate"] else "")
        + f" · {f['dimension_name']} · status {f['status']}**",
        "",
    ]
    if f.get("description"):
        lines.append(f"**Description:** {f['description']}")
    if f.get("note"):
        lines.append(f"**Note:** {f['note']}")
    if f.get("recommendation"):
        lines.append(f"**Recommendation:** {f['recommendation']}")
    if f["status"] == "Closed" and f.get("evidence_of_closure"):
        lines.append(f"**Evidence of closure:** {f['evidence_of_closure']}")
    if f["status"] == "Accepted Risk":
        lines.append(f"**Accepted by:** {f.get('owner', '-')} · **Review date:** {f.get('review_date', '-')}")
    elif f.get("owner") or f.get("review_date"):
        lines.append(f"**Owner:** {f.get('owner', '-')} · **Target date:** {f.get('review_date', '-')}")
    lines.append("")
    return lines


def _export_markdown(run_id: str) -> dict:
    ev = _get_evaluation(run_id)
    lines = [f"# Agentic Maturity Evaluation — {ev['app_name'] or run_id}", ""]
    lines.append(f"Suggested verdict: **{ev['suggested_verdict']}** (advisory — {ev['verdict_note']})")
    if not ev["gates_complete"]:
        blocked = ", ".join("d%d" % i for i in ev["gates_not_assessed"])
        lines.append("")
        lines.append(
            f"> **Not assessable, not failed.** Evidence never arrived for {blocked}. "
            "That is a finding against the engagement, not against the solution — it is not a "
            "statement that these gates are unsafe, only that nobody could look. Name the "
            "missing evidence and who can supply it before this reaches a client."
        )
    lines.append("")

    lines.append("## Gate scorecard")
    lines.append("")
    lines.append("| # | Dimension | Level | Mode | Confidence |")
    lines.append("|---|---|---|---|---|")
    for g in ev["gates"]:
        level = g["level"] if g["level"] is not None else "NO SCORE"
        lines.append(
            f"| {g['dimension_id']} | {g['name']} | {level} | {g['assessment_mode']} | {g['confidence']} |"
        )

    lines.append("")
    lines.append("## Full 23-dimension matrix")
    lines.append("")
    lines.append("| # | Cluster | Dimension | Gate | Level | Target | Mode | Confidence | Evidence | Note | Recommendation |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for d in ev["dimensions"]:
        level = d["level"] if d["level"] is not None else "NO SCORE"
        gate_mark = "GATE" if d["gate"] else ""
        lines.append(
            f"| {d['dimension_id']} | {d['cluster']} | {d['name']} | {gate_mark} | {level} | "
            f"{d['target_level']} | {d['assessment_mode']} | {d['confidence']} | {d['evidence']} | "
            f"{d['note']} | {d['recommendation']} |"
        )

    lines.append("")
    lines.append("## Cluster averages")
    lines.append("")
    lines.append(f"_{ev['cluster_note']}_")
    lines.append("")
    for key, avg in ev["cluster_averages"].items():
        cov = ev["cluster_coverage"][key]
        if avg is None:
            lines.append(f"- {key}: NO SCORE (0 of {cov['of']} dimensions assessed)")
        else:
            lines.append(f"- {key}: {avg} (over {cov['assessed']} of {cov['of']} dimensions assessed)")

    fs = ev["findings_summary"]
    lines.append("")
    lines.append("## Findings summary")
    lines.append("")
    lines.append(
        f"- Total: {fs['total']} (Open Critical: {fs['open_critical']}, Open High: {fs['open_high']}, "
        f"Open Medium: {fs['open_medium']}, Open Low: {fs['open_low']}, Closed: {fs['closed']}, "
        f"Won't Fix: {fs['wont_fix']}, Accepted Risk: {fs['accepted_risk']})"
    )

    if ev["findings"]:
        lines.append("")
        lines.append("## Findings register")
        lines.append("")
        # Pre-go-live gate findings first, then the rest -- matches the report's action-plan ordering.
        gate_findings = [f for f in ev["findings"] if f["gate"]]
        other_findings = [f for f in ev["findings"] if not f["gate"]]
        for f in gate_findings + other_findings:
            lines.extend(_format_finding_block(f))

    content = "\n".join(lines) + "\n"
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    out_path = _run_path(run_id).with_name(f"{_run_path(run_id).stem}_report.md")
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(content)

    return {"run_id": run_id, "path": str(out_path), "content": content}


def _list_runs() -> list:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    runs = []
    for path in sorted(DATA_DIR.glob("*.json")):
        with open(path, "r", encoding="utf-8") as f:
            run = json.load(f)
        runs.append(
            {
                "run_id": run["run_id"],
                "app_name": run.get("app_name", ""),
                "created_at": run.get("created_at", ""),
                "dimensions_scored": len(run.get("scores", {})),
                "findings_recorded": len(run.get("findings", {})),
            }
        )
    return runs


@mcp.tool()
def list_canvas() -> dict:
    """Return the 23-dimension / 4-cluster / 5-level maturity canvas: ladder, clusters, gate flags, per-dimension L1-L5 text, evidence-to-request, standards crosswalk, verdict/severity/complexity/status definitions, governance metrics, method, and glossary."""
    return _list_canvas()


@mcp.tool()
def start_run(run_id: str, app_name: str = "") -> dict:
    """Create (or fetch, if it already exists) an evaluation run for one application under review."""
    return _start_run(run_id, app_name)


@mcp.tool()
def record_score(
    run_id: str,
    dimension_id: int,
    level: int = None,
    confidence: str = "",
    evidence: str = "",
    note: str = "",
    recommendation: str = "",
    assessment_mode: str = "Assessed",
) -> dict:
    """Record or update the maturity score for one dimension (1-23) of a run. assessment_mode: Assessed | Advisory | Not assessed. An Assessed dimension requires level (1-5 per the ladder) and confidence (Confirmed | Plausible | Not assessed). Advisory and Not assessed dimensions must omit level entirely -- they were never observed, so a level would enter the cluster averages and the verdict as though they had been. Use note to say what is missing and who can supply it."""
    return _record_score(
        run_id, dimension_id, level, confidence, evidence, note, recommendation, assessment_mode
    )


@mcp.tool()
def record_finding(
    run_id: str,
    dimension_id: int,
    title: str,
    severity: str,
    complexity: str,
    description: str = "",
    note: str = "",
    recommendation: str = "",
    status: str = "Open",
    owner: str = "",
    review_date: str = "",
    evidence_of_closure: str = "",
    finding_id: str = "",
) -> dict:
    """Record or update one finding against a dimension: severity (Critical|High|Medium|Low), complexity (Low|Medium|High|Very High), status (Open|Closed|Won't Fix|Accepted Risk). Follow the Description/Note/Recommendation structure. Closed requires evidence_of_closure; Accepted Risk requires owner + review_date. Pass finding_id to correct an existing finding rather than duplicating it."""
    return _record_finding(
        run_id, dimension_id, title, severity, complexity, description, note,
        recommendation, status, owner, review_date, evidence_of_closure, finding_id,
    )


@mcp.tool()
def list_findings(run_id: str, dimension_id: int = None, status: str = None) -> list:
    """List findings for a run, optionally filtered by dimension_id and/or status."""
    return _list_findings(run_id, dimension_id, status)


@mcp.tool()
def get_evaluation(run_id: str) -> dict:
    """Return the full structured evaluation for a run: every dimension's score, cluster averages, gate scorecard, findings summary, and an advisory suggested verdict."""
    return _get_evaluation(run_id)


@mcp.tool()
def export_markdown(run_id: str) -> dict:
    """Render the run's evaluation (scores, gates, cluster averages, findings register) as a Markdown report, write it next to the run's data file, and return its path and contents."""
    return _export_markdown(run_id)


@mcp.tool()
def list_runs() -> list:
    """List every evaluation run recorded so far, with basic progress info."""
    return _list_runs()


if __name__ == "__main__":
    mcp.run()
