"""MCP server for the Agentic Harness Evaluation plugin.

Scores an AI/agentic application against the 23-dimension / 4-cluster /
5-level PhoenixDX maturity canvas and returns results in a fixed structured
shape so every run is comparable. Logic lives in plain `_verb` functions;
the `@mcp.tool()` wrappers are thin so the logic is unit-testable without
a running MCP client.
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from mcp.server.fastmcp import FastMCP

SERVER_DIR = Path(__file__).resolve().parent
CANVAS_PATH = Path(os.environ.get("AHE_CANVAS_PATH", SERVER_DIR / "canvas.json"))
DATA_DIR = Path(os.environ.get("AHE_DATA_DIR", SERVER_DIR / "data" / "runs"))
# Designs are kept apart from runs. A design is what somebody intends to build
# and a run is what was found in a thing that exists; letting them share a
# directory would mean `list_runs` eventually reports an intention as an
# assessment, which is the one confusion this instrument cannot afford.
DESIGN_DIR = Path(os.environ.get("AHE_DESIGN_DIR",
                                 SERVER_DIR / "data" / "designs"))

# The engine holds the bar, the evidence grades and the five gate outcome
# states as one definition each. The server imports them rather than keeping a
# second copy, because a server that scores a gate one way and a report that
# renders it another is the exact failure the canvas module was written to end.
sys.path.insert(0, str(SERVER_DIR.parent / "engine"))
import canvas as engine_canvas   # noqa: E402
import designspec                # noqa: E402
import gen_spec                  # noqa: E402
import outcomes                  # noqa: E402
import refdata                   # noqa: E402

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

VALID_GRADES = set(outcomes.GRADES)
VALID_AUTONOMY = set(engine_canvas.AUTONOMY_CLASSES)
VALID_CONSEQUENCE = set(engine_canvas.CONSEQUENCE_TIERS)
VALID_ACCESS = set(engine_canvas.ACCESS_TIERS)
VALID_SCOPE = set(engine_canvas.AGENCY_SCOPES)
VALID_CNA_REASONS = set(outcomes.CNA_REASONS)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _run_path(run_id: str) -> Path:
    safe = "".join(c for c in run_id if c.isalnum() or c in ("-", "_")) or "run"
    return DATA_DIR / f"{safe}.json"


def _load_run(run_id: str) -> dict:
    """Read one run. A run that does not exist is an error, not an empty one.

    This used to synthesise a blank run for any unknown id. The consequence was
    that a typo in a run_id produced a clean, complete, entirely fictional
    evaluation -- 23 unscored dimensions, no findings, and the verdict
    "Incomplete - not assessable", which reads exactly like a real assessment
    that had not finished. Recording against a mistyped id silently started a
    second run nobody would look at again. Say so instead.
    """
    path = _run_path(run_id)
    if not path.exists():
        raise ValueError(
            f"no run named {run_id!r}. Call start_run first, or list_runs to see the "
            "ids that exist. This used to return an empty run, which meant a mistyped "
            "id produced a plausible-looking evaluation of nothing at all."
        )
    with open(path, "r", encoding="utf-8") as f:
        run = json.load(f)
    run.setdefault("findings", {})
    run.setdefault("scores", {})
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
    evidence_grade: str = "",
    evidence_provenance: str = "",
    not_applicable_basis: str = "",
    cna_reason: str = "",
) -> dict:
    if dimension_id not in DIMENSIONS_BY_ID:
        raise ValueError(f"unknown dimension_id {dimension_id}; call list_canvas for valid ids 1-23")
    if assessment_mode not in VALID_MODES:
        raise ValueError(f"assessment_mode must be one of {sorted(VALID_MODES)}")
    if evidence_grade and evidence_grade not in VALID_GRADES:
        raise ValueError(
            f"evidence_grade must be one of {sorted(VALID_GRADES)}: "
            "E0 None, E1 Asserted, E2 Documented, E3 Observed, E4 Tested"
        )
    if cna_reason and cna_reason not in VALID_CNA_REASONS:
        raise ValueError(f"cna_reason must be one of {sorted(VALID_CNA_REASONS)}")
    if assessment_mode == "Not assessed" and not (cna_reason or not_applicable_basis):
        raise ValueError(
            "a dimension recorded as 'Not assessed' needs a cna_reason (one of "
            f"{sorted(VALID_CNA_REASONS)}) or a not_applicable_basis. 'Could not assess' "
            "and 'does not apply' are different claims and a report that cannot tell them "
            "apart cannot tell a client which one to act on"
        )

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
        "target_level": engine_canvas.target_level(dimension_id, run),
        "level": level,
        "assessment_mode": assessment_mode,
        "confidence": confidence,
        "evidence": evidence,
        "evidence_grade": evidence_grade,
        "evidence_provenance": evidence_provenance,
        "not_applicable_basis": not_applicable_basis,
        "cna_reason": cna_reason,
        "note": note,
        "recommendation": recommendation,
        "updated_at": _now(),
    }

    # The binding rules of the evidence grades. A level records how good the
    # solution is; a grade records how well we know it, and the instrument had
    # the first without the second -- so a dimension scored off a design
    # document and one scored off a test the assessor ran printed the same
    # number. These refuse the combinations that cannot both be true.
    violation = outcomes.grade_violation(entry)
    if violation:
        raise ValueError(
            f"{violation} Record the level the evidence supports, or go and get better "
            "evidence. Awarding the level and hoping is the one thing this instrument "
            "must not do, because L4 is the go-live bar."
        )
    if (entry["gate"] and level is not None
            and level >= entry["target_level"]
            and evidence_grade in ("E1", "E2")):
        raise ValueError(
            "EG-4: a gate dimension cannot reach its bar on asserted or documented "
            "evidence alone. A gate is a dimension where being wrong is unrecoverable "
            "or undetectable, and passing one on somebody's word inverts the reason it "
            "is a gate."
        )

    # Bind a waiver to the facts it rests on, so it can go stale. A basis was
    # free text tied to nothing: "sandboxing does not apply, the agent only
    # reads" outlived the sprint that gave the agent a shell, because no part
    # of the record knew what the sentence depended on.
    _waived = outcomes.recorded_waiver(entry)
    if _waived:
        profile = run.get("engagement_profile")
        if not profile:
            raise ValueError(
                f"d{dimension_id} cannot be waived before the engagement profile is "
                "set. 'Does not apply' and 'could not assess' are claims about the "
                "engagement -- what the system does, and what access we were given -- "
                "so a waiver recorded before either is written down is bound to "
                "nothing and can never be shown to have gone stale. "
                "Call set_engagement_profile first."
            )
        entry["waiver_binding"] = outcomes.waiver_binding(_waived, profile)

    run["scores"][str(dimension_id)] = entry
    _save_run(run)
    return entry


def _set_engagement_profile(
    run_id: str,
    autonomy_class_declared: str = "",
    autonomy_class_observed: str = "",
    agency_scope: str = "",
    consequence_tier: str = "",
    access_tier: str = "",
    probe_authority: bool = False,
    pdx_relationship: str = "",
    residency_requirement: str = "",
    basis: str = "",
) -> dict:
    """Record what kind of thing is being assessed, and under what access.

    This is step 0 and it sets the bar. Until it existed every solution was
    held to L4 on all eight gates, so a retrieval assistant that drafts an
    answer and an agent that moves money were measured against the same
    standard -- and one of those two judgements had to be wrong.
    """
    run = _load_run(run_id)
    for name, value, valid in (
        ("autonomy_class_declared", autonomy_class_declared, VALID_AUTONOMY),
        ("autonomy_class_observed", autonomy_class_observed, VALID_AUTONOMY),
        ("agency_scope", agency_scope, VALID_SCOPE),
        ("consequence_tier", consequence_tier, VALID_CONSEQUENCE),
        ("access_tier", access_tier, VALID_ACCESS),
    ):
        if value and value not in valid:
            raise ValueError(f"{name} must be one of {sorted(valid)}")
    if not (autonomy_class_declared or autonomy_class_observed):
        raise ValueError(
            "an engagement profile needs an autonomy class -- it is the thing that sets "
            f"the bar. One of {sorted(VALID_AUTONOMY)}"
        )
    if not basis:
        raise ValueError(
            "basis is required: say what this profile was read from. A profile changes "
            "the standard the solution is measured against, so an unattributed one is a "
            "bar nobody can argue with"
        )

    profile = {
        "autonomy_class_declared": autonomy_class_declared,
        "autonomy_class_observed": autonomy_class_observed or autonomy_class_declared,
        "agency_scope": agency_scope,
        "consequence_tier": consequence_tier,
        "access_tier": access_tier,
        "probe_authority": bool(probe_authority),
        "pdx_relationship": pdx_relationship,
        "residency_requirement": residency_requirement,
        "basis": basis,
        "reference_data_version": refdata.VERSION,
        "updated_at": _now(),
    }
    # The divergence is itself a finding. A solution declared "advises only"
    # whose tool layer can write is acting, whatever the design document says,
    # and the bar follows what it can do rather than what it was called.
    if (autonomy_class_declared and autonomy_class_observed
            and autonomy_class_declared != autonomy_class_observed):
        profile["divergence"] = (
            f"declared {autonomy_class_declared}, observed {autonomy_class_observed}. "
            "The bar is set by the observed class. Raise a finding against the gap "
            "between what the solution is described as and what it can do."
        )
    # Without probe authority nobody can produce E4, and L4 requires it (EG-3).
    # That is a hard ceiling of L3 on every control dimension, and it is a
    # commercial fact that belongs in front of the client before the engagement
    # rather than in the limitations statement afterwards.
    if not probe_authority:
        profile["evidence_ceiling"] = "E3"
        profile["ceiling_note"] = (
            "No probe authority recorded. Nobody can produce E4 evidence, L4 requires "
            "E4 (EG-3), so every control dimension has a hard ceiling of L3 on this "
            "engagement. Either contract for probe authority, or accept that the "
            "assessment cannot reach the go-live bar and say so up front."
        )

    run["engagement_profile"] = profile
    # The bar moved, so every score's recorded target moves with it. Leaving
    # stale targets behind would put two bars in one run record.
    for key, score in run.get("scores", {}).items():
        score["target_level"] = engine_canvas.target_level(int(key), run)
    _save_run(run)
    return profile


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
    gates_all_l4 = bool(gate_rows) and all(d["at_bar"] for d in gate_rows)
    no_dimension_below_l3 = all(
        d["level"] >= engine_canvas.HARD_FLOOR for d in scored)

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
        entry = scores.get(str(dim["id"])) or {}
        target = engine_canvas.target_level(dim["id"], run)
        at_bar = engine_canvas.at_bar(entry, dim["id"], run)
        row = {
            "dimension_id": dim["id"],
            "cluster": dim["cluster"],
            "name": dim["name"],
            "gate": dim["gate"],
            "target_level": target,
            "level": entry.get("level"),
            "at_bar": at_bar,
            "assessment_mode": entry.get("assessment_mode", "Not assessed"),
            "confidence": entry.get("confidence", "Not assessed"),
            "evidence": entry.get("evidence", ""),
            "evidence_grade": entry.get("evidence_grade", ""),
            "note": entry.get("note", ""),
            "recommendation": entry.get("recommendation", ""),
        }
        if dim["gate"]:
            state = outcomes.gate_state(entry, dim["id"], at_bar)
            row["gate_state"] = state
            row["gate_state_label"] = outcomes.label(state)
            row["gate_state_definition"] = outcomes.definition(state)
            row["counts_as_failure"] = outcomes.is_failure(state)
        dimensions_out.append(row)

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

    gate_state_counts = {s: 0 for s in outcomes.STATES}
    for d in gate_rows:
        gate_state_counts[d["gate_state"]] += 1

    return {
        "run_id": run["run_id"],
        "app_name": run.get("app_name", ""),
        "engagement_profile": run.get("engagement_profile"),
        "bar": engine_canvas.bar_label(run),
        "reference_data_version": refdata.VERSION,
        "dimensions": dimensions_out,
        "unscored_dimension_ids": unscored,
        "cluster_averages": cluster_avgs,
        "cluster_coverage": cluster_coverage,
        "cluster_note": CANVAS["cluster_causal_chain"],
        "gates": gate_rows,
        "gates_complete": gates_complete,
        "gates_not_assessed": gates_not_assessed,
        "gate_state_counts": gate_state_counts,
        "gate_state_note": (
            "Five states, not two. 'Not demonstrated' and 'Could not assess' are not "
            "failures and must never be counted, coloured or worded as though they "
            "were: what they establish is a limit on our knowledge, not a defect in the "
            "solution. They still block Ready, because blocking and failing are "
            "different properties."
        ),
        "findings": findings,
        "findings_summary": findings_summary,
        "suggested_verdict": verdict,
        "verdict_is_advisory": True,
        "verdict_note": (
            "Deterministic heuristic against the canvas's own verdict definitions: every gate "
            "at its bar (%s on this engagement), no scored dimension below L%d, and open "
            "Critical/High findings checked (High "
            % (engine_canvas.bar_label(run), engine_canvas.HARD_FLOOR) +
            "findings must each carry an owner and review_date to allow 'Ready with conditions'). "
            "'Not ready - rebuild' is never inferred automatically -- it requires the reviewer's "
            "own judgement about retirement criteria (repeated failure after constraint updates, "
            "or a gate architecturally unreachable at its bar). A gate that was never assessed returns "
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

    if ev.get("engagement_profile"):
        p = ev["engagement_profile"]
        lines.append("## Engagement profile")
        lines.append("")
        lines.append(
            f"Autonomy class **{p['autonomy_class_observed']}** (observed)"
            + (f", declared {p['autonomy_class_declared']}" if p.get("autonomy_class_declared") else "")
            + f" · consequence tier {p.get('consequence_tier') or '—'}"
            + f" · access {p.get('access_tier') or '—'}"
            + f" · the gate bar is **{ev['bar']}**."
        )
        lines.append("")
        lines.append(f"_Basis: {p['basis']}_")
        for key in ("divergence", "ceiling_note"):
            if p.get(key):
                lines.append("")
                lines.append(f"> **{key.replace('_', ' ').capitalize()}.** {p[key]}")
        lines.append("")

    lines.append("## Gate scorecard")
    lines.append("")
    # State, not a tick. A gate nobody could assess used to render identically
    # to a gate that was assessed and found deficient.
    lines.append("| # | Dimension | Level | Bar | State | Evidence | Mode | Confidence |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for g in ev["gates"]:
        level = f"L{g['level']}" if g["level"] is not None else "NO SCORE"
        lines.append(
            f"| {g['dimension_id']} | {g['name']} | {level} | L{g['target_level']} | "
            f"{g['gate_state_label']} | {g['evidence_grade'] or 'ungraded'} | "
            f"{g['assessment_mode']} | {g['confidence']} |"
        )
    counts = ev["gate_state_counts"]
    lines.append("")
    lines.append(
        f"- Pass {counts['PASS']} · Confirmed deficient {counts['FAIL_CONFIRMED']} · "
        f"Not demonstrated {counts['FAIL_NOT_DEMONSTRATED']} · Could not assess {counts['CNA']} · "
        f"Not applicable {counts['NA']}"
    )
    lines.append(f"- _{ev['gate_state_note']}_")

    lines.append("")
    lines.append(f"## Full {len(ev['dimensions'])}-dimension matrix")
    lines.append("")
    lines.append("| # | Cluster | Dimension | Gate | Level | Target | Grade | Mode | Confidence | Evidence | Note | Recommendation |")
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for d in ev["dimensions"]:
        level = d["level"] if d["level"] is not None else "NO SCORE"
        gate_mark = "GATE" if d["gate"] else ""
        lines.append(
            f"| {d['dimension_id']} | {d['cluster']} | {d['name']} | {gate_mark} | {level} | "
            f"{d['target_level']} | {d['evidence_grade'] or '—'} | {d['assessment_mode']} | "
            f"{d['confidence']} | {d['evidence']} | {d['note']} | {d['recommendation']} |"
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


def _design_path(design_id: str) -> Path:
    safe = "".join(c for c in design_id if c.isalnum() or c in ("-", "_")) or "design"
    return DESIGN_DIR / f"{safe}.json"


def _load_design(design_id: str) -> dict:
    path = _design_path(design_id)
    if not path.exists():
        raise ValueError(
            f"no design named {design_id!r}. Call start_design first, or list_designs "
            "to see the ids that exist."
        )
    with open(path, "r", encoding="utf-8") as f:
        design = json.load(f)
    design.setdefault("profile", {})
    design.setdefault("decisions", {})
    design.setdefault("open_decisions", [])
    return design


def _save_design(design: dict) -> None:
    DESIGN_DIR.mkdir(parents=True, exist_ok=True)
    with open(_design_path(design["design_id"]), "w", encoding="utf-8") as f:
        json.dump(design, f, indent=2)


def _start_design(design_id: str, name: str = "") -> dict:
    if not design_id:
        raise ValueError("design_id is required")
    if _design_path(design_id).exists():
        return _load_design(design_id)
    design = designspec.new_design(design_id, name)
    design["created_at"] = _now()
    _save_design(design)
    return design


def _set_design_profile(design_id: str, **kwargs) -> dict:
    """What is being built. Step 0, and it decides most of the walkthrough.

    Refused without an autonomy class, for the same reason `record_score` is
    refused without an engagement profile: the class sets the bar, decides
    which dimensions are load-bearing, and determines which questions are
    worth the user's time. A design recorded before it is a design bound to
    nothing.
    """
    design = _load_design(design_id)
    design["profile"] = designspec.validate_profile(kwargs)
    design["profile"]["updated_at"] = _now()
    _save_design(design)
    return {"profile": design["profile"],
            "bar": designspec.bar_summary(design),
            "emphasis": {str(k): {"emphasis": v[0], "why": v[1]}
                         for k, v in designspec.emphasis(design).items()}}


def _record_design_decision(design_id: str, section: int, body: str) -> dict:
    design = _load_design(design_id)
    if not design.get("profile"):
        raise ValueError(
            "set_design_profile first. Until the autonomy class is recorded there is "
            "no bar, so a decision written now cannot be checked against anything -- "
            "and the walkthrough cannot tell which questions are worth asking."
        )
    if section not in dict(gen_spec.SECTIONS):
        raise ValueError(
            f"section must be one of {sorted(dict(gen_spec.SECTIONS))}: "
            + ", ".join(f"{n} {t}" for n, t in gen_spec.SECTIONS)
        )
    if section in (gen_spec.BAR_SECTION, gen_spec.ACCEPTANCE_SECTION):
        raise ValueError(
            f"section {section} is derived from the canvas and the profile, not "
            "written by hand. Change it by changing the profile -- otherwise the "
            "spec would state a bar the assessment will not hold the built system to."
        )
    if not (body or "").strip():
        raise ValueError(
            "body is empty. An empty section is recorded as not captured, which is "
            "the honest outcome -- do not overwrite it with a placeholder."
        )
    design["decisions"][str(section)] = body
    design["updated_at"] = _now()
    _save_design(design)
    return {"section": section, "recorded": True,
            "still_missing": [n for n, _ in gen_spec.missing(design)]}


def _record_open_decision(design_id: str, title: str, detail: str = "") -> dict:
    """Something raised and deliberately left open.

    The most valuable section of the spec and the easiest to lose. A long
    guided session produces a confident-looking document, and the risk is that
    half of it is this tool's suggestions that the user nodded at. Anything
    genuinely undecided has to survive into the output as undecided.
    """
    design = _load_design(design_id)
    if not (title or "").strip():
        raise ValueError("title is required")
    design["open_decisions"].append({"title": title, "detail": detail,
                                     "raised_at": _now()})
    design["updated_at"] = _now()
    _save_design(design)
    return {"open_decisions": len(design["open_decisions"])}


def _get_design(design_id: str) -> dict:
    design = _load_design(design_id)
    out = {"design_id": design["design_id"], "name": design.get("name", ""),
           "profile": design.get("profile", {}),
           "sections_captured": sorted(int(k) for k in design["decisions"]),
           "open_decisions": design["open_decisions"],
           "still_missing": [{"section": n, "must_state": what}
                             for n, what in gen_spec.missing(design)]}
    if design.get("profile"):
        out["bar"] = designspec.bar_summary(design)
        out["emphasis"] = {str(k): {"emphasis": v[0], "why": v[1]}
                           for k, v in designspec.emphasis(design).items()}
        out["unconfirmed"] = designspec.unconfirmed(design)
    return out


def _export_spec(design_id: str) -> dict:
    """The spec as Markdown, plus where the record itself lives.

    The Markdown comes back through this channel because it is the thing the
    caller writes to disk. `PIPELINE.html` does not: it is around a megabyte,
    and a megabyte returned through a tool result is a megabyte of context
    window spent on a file nobody is going to read as text. So the path to the
    record travels instead, and `engine/gen_pipeline.py` reads it directly.
    """
    design = _load_design(design_id)
    if not design.get("profile"):
        raise ValueError(
            "set_design_profile first -- there is no bar to write the spec against."
        )
    markdown = gen_spec.render(design)
    gaps = gen_spec.missing(design)
    return {"design_id": design_id, "markdown": markdown,
            "complete": not gaps,
            "still_missing": [{"section": n, "must_state": what}
                              for n, what in gaps],
            "suggested_filename": "PIPELINE-SPEC.md",
            "design_file": str(_design_path(design_id).resolve()),
            "visual_build": (
                'uv run python "$CLAUDE_PLUGIN_ROOT/engine/gen_pipeline.py" '
                '--design "%s" --out .' % _design_path(design_id).resolve())}


def _list_designs() -> list:
    DESIGN_DIR.mkdir(parents=True, exist_ok=True)
    out = []
    for path in sorted(DESIGN_DIR.glob("*.json")):
        with open(path, "r", encoding="utf-8") as f:
            design = json.load(f)
        out.append({"design_id": design["design_id"],
                    "name": design.get("name", ""),
                    "created_at": design.get("created_at", ""),
                    "sections_captured": len(design.get("decisions", {})),
                    "open_decisions": len(design.get("open_decisions", []))})
    return out


@mcp.tool()
def list_canvas() -> dict:
    """Return the 23-dimension / 4-cluster / 5-level maturity canvas: ladder, clusters, gate flags, per-dimension L1-L5 text, evidence-to-request, standards crosswalk, verdict/severity/complexity/status definitions, governance metrics, method, and glossary."""
    return _list_canvas()


@mcp.tool()
def start_run(run_id: str, app_name: str = "") -> dict:
    """Create (or fetch, if it already exists) an evaluation run for one application under review."""
    return _start_run(run_id, app_name)


@mcp.tool()
def set_engagement_profile(
    run_id: str,
    autonomy_class_declared: str = "",
    autonomy_class_observed: str = "",
    agency_scope: str = "",
    consequence_tier: str = "",
    access_tier: str = "",
    probe_authority: bool = False,
    pdx_relationship: str = "",
    residency_requirement: str = "",
    basis: str = "",
) -> dict:
    """Step 0. Record what kind of system this is and under what access, which is what sets the bar. autonomy_class_declared/observed: A1_observe | A2_advise | A3_act_with_approval | A4_act_autonomously -- record both, because the gap between what a solution is described as and what its tool layer can actually do is itself a finding, and the bar follows the observed one. consequence_tier: low | moderate | high | severe, which adds a level where the decisions concern liberty, safety, credit or care. access_tier: white_box | grey_box | black_box | documents_only. probe_authority=False means nobody can produce E4 evidence, so every control dimension has a hard ceiling of L3 -- say so before the engagement, not in the limitations afterwards. basis is required: say what the profile was read from."""
    return _set_engagement_profile(
        run_id, autonomy_class_declared, autonomy_class_observed, agency_scope,
        consequence_tier, access_tier, probe_authority, pdx_relationship,
        residency_requirement, basis,
    )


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
    evidence_grade: str = "",
    evidence_provenance: str = "",
    not_applicable_basis: str = "",
    cna_reason: str = "",
) -> dict:
    """Record or update the maturity score for one dimension (1-23) of a run. assessment_mode: Assessed | Advisory | Not assessed. An Assessed dimension requires level (1-5 per the ladder) and confidence (Confirmed | Plausible | Not assessed). Advisory and Not assessed dimensions must omit level entirely -- they were never observed, so a level would enter the cluster averages and the verdict as though they had been. Use note to say what is missing and who can supply it.

evidence_grade records how well we know it, as distinct from how good it is: E0 None (searched, found nothing) | E1 Asserted (somebody told us) | E2 Documented (a document describes it) | E3 Observed (the assessor inspected the artefact at a pinned version) | E4 Tested (the assessor ran something and captured the result). The binding rules are enforced here: E1/E2 cannot support above L2, L3 needs E3, L4 needs E4, and no gate reaches its bar on E1/E2. A repository read can never be graded E4 -- a CI job in a config file proves the job is configured, not that it ran, and that distinction is the whole of the gap between L3 and L4.

'Not assessed' requires either cna_reason (access_not_granted | artefact_not_provided | probe_authority_withheld | out_of_scope | environment_unavailable | insufficient_time | third_party_controlled) or not_applicable_basis. Could-not-assess and does-not-apply are different claims. Either one needs the engagement profile set first and is refused without it: a waiver is bound to the facts it rests on -- NA to what the system does, CNA to the access we were given -- so that it re-activates when they change. A waiver bound to nothing outlives the change that falsified it."""
    return _record_score(
        run_id, dimension_id, level, confidence, evidence, note, recommendation,
        assessment_mode, evidence_grade, evidence_provenance, not_applicable_basis,
        cna_reason,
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


# ---------------------------------------------------------------------------
# Designing a pipeline, rather than assessing one.
#
# The same canvas, asked in the future tense. These tools record what somebody
# intends to build and render it as a spec a fresh Claude session can build
# from. The bar comes from `canvas.target_level` -- the identical function the
# assessment uses -- so a design and the later evaluation of what got built
# cannot hold different ideas of what L4 means.
# ---------------------------------------------------------------------------


@mcp.tool()
def start_design(design_id: str, name: str = "") -> dict:
    """Create (or fetch) a pipeline design. Step 1 of /design-my-pipeline."""
    return _start_design(design_id, name)


@mcp.tool()
def set_design_profile(
    design_id: str,
    autonomy_class_observed: str = "",
    agency_scope: str = "",
    consequence_tier: str = "",
    uses_tools: bool = False,
    agents_delegate: bool = False,
    handles_personal_data: bool = False,
    uses_knowledge_base: bool = False,
    scale_matters: bool = False,
    cost_matters: bool = False,
) -> dict:
    """Record what is being built: autonomy class, agency scope, consequence tier and what the system touches. Step 2, and required before any decision can be recorded -- the autonomy class sets the bar on all 8 gates and decides which dimensions are load-bearing, so it determines which questions the walkthrough should spend the user's time on. Returns the computed bar and a per-dimension emphasis map."""
    return _set_design_profile(
        design_id,
        autonomy_class_observed=autonomy_class_observed,
        agency_scope=agency_scope,
        consequence_tier=consequence_tier,
        uses_tools=uses_tools,
        agents_delegate=agents_delegate,
        handles_personal_data=handles_personal_data,
        uses_knowledge_base=uses_knowledge_base,
        scale_matters=scale_matters,
        cost_matters=cost_matters,
    )


@mcp.tool()
def record_design_decision(design_id: str, section: int, body: str) -> dict:
    """Record one section of the spec as Markdown prose. Sections 3 (autonomy and blast radius) and 13 (acceptance criteria) are derived from the profile and the canvas and are refused here. Returns which required sections are still unfilled."""
    return _record_design_decision(design_id, section, body)


@mcp.tool()
def record_open_decision(design_id: str, title: str, detail: str = "") -> dict:
    """Record something raised and deliberately left open, to appear in the spec's final section. Use this whenever the user defers a real choice -- an open decision carrying their name is worth more than a sensible default carrying ours."""
    return _record_open_decision(design_id, title, detail)


@mcp.tool()
def get_design(design_id: str) -> dict:
    """Return the design so far: profile, computed bar, per-dimension emphasis with reasons, which sections are captured, which required ones are still missing, and which dimensions have unconfirmed applicability."""
    return _get_design(design_id)


@mcp.tool()
def export_spec(design_id: str) -> dict:
    """Render the design as PIPELINE-SPEC.md -- the single self-contained build brief to hand to a fresh Claude session. Returns the Markdown, whether it is complete, any required sections still unfilled, and the path to the design record plus the command that turns it into the visual PIPELINE.html walkthrough."""
    return _export_spec(design_id)


@mcp.tool()
def list_designs() -> list:
    """List every pipeline design recorded so far, with progress info."""
    return _list_designs()


if __name__ == "__main__":
    mcp.run()
