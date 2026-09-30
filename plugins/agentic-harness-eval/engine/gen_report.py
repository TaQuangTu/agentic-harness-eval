"""Assemble the Agentic Solution Review Report as markdown.

Narrative comes from the content pack's narrative.md; every table, level, count
and finding block is generated from the run record, so nothing is transcribed
by hand.

This module is also the import seam the deck uses. gen_deck.py reads SCORES,
FINDINGS, CLUSTERS, DISPLAY, ACTION, counts() and action_rows() from here, so
the deck and the Word report cannot disagree with each other.
"""
import json
import os

import canvas
import config
import outcomes

import actions
import brand
import candid
import registers

RUN = json.load(open(config.RUN_FILE, encoding="utf-8"))
SCORES = {int(k): v for k, v in RUN["scores"].items()}
FINDINGS = {int(k): v for k, v in RUN["findings"].items()}


def target(dim_id):
    """The bar for this dimension on this engagement. One definition, imported.

    Read this rather than `SCORES[d]["target_level"]`: the recorded value is
    the canvas default frozen at the moment the score was written, and an
    engagement profile added afterwards would not be in it.
    """
    return canvas.target_level(dim_id, RUN)


def at_bar(dim_id):
    return canvas.at_bar(SCORES[dim_id], dim_id, RUN)


def gate_state(dim_id):
    return outcomes.gate_state(SCORES[dim_id], dim_id, at_bar(dim_id))


CLUSTERS = list(canvas.CLUSTER_KEYS)
# Short label for a table cell. The canvas's own label for `outcomes` is
# "Outcomes & Learning", which is the right name for the cluster and the wrong
# width for a column, so the report shortens the first word. Derived from the
# canvas rather than transcribed, so a renamed cluster cannot go unnoticed here.
CLUSTER_LABEL = {c["key"]: c["label"].split(" & ")[0]
                 for c in canvas.CANVAS["clusters"]}
CLUSTER_DIMS = {k: list(v) for k, v in canvas.CLUSTER_DIMS.items()}
# Report display names follow the template's wording, not the canvas ids.
DISPLAY = {
    1: "Purpose & Value",
    2: "Context Engineering",
    3: "Memory & State",
    4: "Team, Ownership & Accountability",
    5: "Security & Trust",
    6: "Identity, Access & Secrets",
    7: "Architectural Governance & Business Rules",
    8: "Boundary Enforcement & Escalation",
    9: "Data Governance, Privacy & Compliance",
    10: "Human-Agent Interaction",
    11: "Workflow & Process",
    12: "Tools, Integration Contracts & AIBOM",
    13: "Inter-Agent Communication & Delegation",
    14: "Execution Sandboxing & Blast Radius",
    15: "Model Selection & Switching",
    16: "Reliability & Operations",
    17: "Performance & Scale",
    18: "Release, Versioning & Environments",
    19: "Verification & Quality",
    20: "Observability & Decision Trail",
    21: "Knowledge & Feedback Loops",
    22: "Drift, Metrics & Retirement",
    23: "Cost & Unit Economics",
}
# Short imperative for the action plan, from the content pack. One per finding.
ACTION = actions.ACTION
for _k in FINDINGS:
    if int(_k) not in ACTION:
        raise SystemExit(
            "finding %s has no ACTION text in the content pack's actions.py"
            % _k)
# Which discipline does the work. Same contract as ACTION: full coverage is
# enforced at import, because a backlog with holes in its routing is worse
# than one with none - the untagged items quietly become nobody's.
DISCIPLINE = actions.DISCIPLINE
for _k in FINDINGS:
    if int(_k) not in DISCIPLINE:
        raise SystemExit(
            "finding %s has no DISCIPLINE in the content pack's actions.py"
            % _k)
SEV_ORDER = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
CPLX_ORDER = {"Low": 0, "Medium": 1, "High": 2, "Very High": 3}


def cluster_findings(cluster):
    fs = [f for f in FINDINGS.values() if f["cluster"] == cluster]
    return sorted(fs, key=lambda f: (f["dimension_id"], int(f["finding_id"])))


def dim_finding_count(dim_id):
    return sum(1 for f in FINDINGS.values() if f["dimension_id"] == dim_id)


def row(cells):
    return "| " + " | ".join(cells) + " |"


def gate_cell(dim_id):
    return "Gate" if SCORES[dim_id]["gate"] else "—"


def mode_cell(dim_id):
    # Read the recorded mode. This column used to be the literal string "Assessed"
    # on every row, so a dimension nobody could examine printed as one that was --
    # the report asserted coverage it did not have.
    #
    # Defaulting to "Assessed" when the key is absent reintroduces exactly that
    # defect for any record written before the field existed or edited by hand,
    # and it did: verify.py applied the same default, so the check that compares
    # the printed mode against the recorded one was comparing a default with
    # itself and could not fail. A missing mode is not an assessed dimension --
    # it is a record we cannot honestly render, so say so and stop.
    try:
        return SCORES[dim_id]["assessment_mode"]
    except KeyError:
        raise SystemExit(
            "run record: dimension %d has no assessment_mode. Every score "
            "carries Assessed / Advisory / Not assessed, and the report will "
            "not guess: guessing is how a dimension nobody examined prints as "
            "one that was. Re-record it with record_score, which always writes "
            "the field." % dim_id)


def level_cell(dim_id):
    lvl = SCORES[dim_id]["level"]
    return "L%d" % lvl if lvl is not None else "NO SCORE"


def dimension_scores_table():
    out = [
        row(["#", "Cluster", "Dimension", "Level", "Target", "Gate", "Mode",
             "Confidence", "Findings"]),
        row(["---"] * 9),
    ]
    for cluster in CLUSTERS:
        for d in CLUSTER_DIMS[cluster]:
            s = SCORES[d]
            out.append(row([
                str(d), CLUSTER_LABEL[cluster], DISPLAY[d],
                level_cell(d), "L%d" % target(d), gate_cell(d),
                mode_cell(d), s["confidence"], str(dim_finding_count(d)),
            ]))
    return "\n".join(out)


def levels_table(cluster):
    out = [
        row(["Dimension", "Level", "Target", "Gate", "Mode", "Findings"]),
        row(["---"] * 6),
    ]
    for d in CLUSTER_DIMS[cluster]:
        out.append(row([
            DISPLAY[d], level_cell(d), "L%d" % target(d),
            gate_cell(d), mode_cell(d), str(dim_finding_count(d)),
        ]))
    return "\n".join(out)


def findings_table(cluster):
    n = CLUSTERS.index(cluster) + 1
    # Ref carries the run-record id. Prose across this report cites findings as
    # F-n, so without this column an F-n citation is unresolvable on paper.
    out = [
        row(["#", "Ref", "Finding", "Dimension", "Severity", "Complexity",
             "Gate", "Status"]),
        row(["---"] * 8),
    ]
    for i, f in enumerate(cluster_findings(cluster), start=1):
        out.append(row([
            "%d.%d" % (n, i), "F-%s" % f["finding_id"], f["title"],
            DISPLAY[f["dimension_id"]],
            f["severity"], f["complexity"], "Y" if f["gate"] else "N", f["status"],
        ]))
    return "\n".join(out)


def details(cluster):
    n = CLUSTERS.index(cluster) + 1
    blocks = []
    for i, f in enumerate(cluster_findings(cluster), start=1):
        blocks.append(
            "#### %d.%d  %s\n\n"
            "F-%s  ·  %s Severity  ·  %s Complexity  ·  %s  ·  %s\n\n"
            "**Description:** %s\n\n"
            "**Note:** %s\n\n"
            "**%s Recommendation:** %s\n"
            % (
                n, i, f["title"], f["finding_id"],
                f["severity"], f["complexity"],
                "Gate" if f["gate"] else "Not a gate",
                DISPLAY[f["dimension_id"]],
                f["description"], f["note"],
                brand.VENDOR, f["recommendation"],
            )
        )
    return "\n".join(blocks)


def action_rows(before_go_live):
    """Before go-live = every finding on a gating dimension, plus Critical findings
    on non-gating dimensions. Everything else is the next engagement."""
    rows = []
    for f in FINDINGS.values():
        is_gate_work = f["gate"] or f["severity"] == "Critical"
        if is_gate_work != before_go_live:
            continue
        rows.append(f)
    rows.sort(key=lambda f: (
        0 if f["gate"] else 1,
        SEV_ORDER[f["severity"]],
        CPLX_ORDER[f["complexity"]],
        f["dimension_id"],
    ))
    return rows


def action_table(before_go_live):
    rows = action_rows(before_go_live)
    out = [
        # Discipline sits next to Cplx on purpose: effort and who spends it
        # are one thought, and splitting them across the table makes a reader
        # do the join in their head.
        row(["#", "Ref", "Action", "Dimension", "Sev", "To", "Cplx",
             "Discipline", "Owner"]),
        row(["---"] * 9),
    ]
    for i, f in enumerate(rows, start=1):
        d = f["dimension_id"]
        out.append(row([
            str(i), "F-%s" % f["finding_id"],
            ACTION[int(f["finding_id"])], DISPLAY[d], f["severity"],
            "L%d" % target(d), f["complexity"],
            DISCIPLINE[int(f["finding_id"])],
            actions.OWNER_CELL,
        ]))
    return "\n".join(out)


# --------------------------------------------------------------- start here
# A plan of N items tells a reader what is wrong. It does not tell them what
# to do on Monday, and a reader who cannot see where to start treats the whole
# plan as unaffordable. So this view is ranked by value per unit of effort and
# nothing in it is hand-picked: value and effort are both read off the
# finding, the arithmetic is printed in the table, and re-running the build
# after a severity or complexity change re-ranks it automatically.
#
# Value leans on the gate flag as well as severity because a gate is, by its
# own definition, a place where failure is unrecoverable or undetectable - a
# High on a gate is worth more than a High that is merely expensive.
VALUE = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}
EFFORT = {"Low": 1, "Medium": 2, "High": 4, "Very High": 8}
N_START = 12


def start_here_rows():
    scored = []
    for f in FINDINGS.values():
        value = VALUE[f["severity"]] + (2 if f["gate"] else 0)
        effort = EFFORT[f["complexity"]]
        scored.append((-value / effort, SEV_ORDER[f["severity"]],
                       f["dimension_id"], int(f["finding_id"]), f,
                       value, effort))
    scored.sort(key=lambda t: t[:4])
    return scored[:N_START]


def start_here_table():
    out = [
        row(["Ref", "Do this", "Dimension", "Sev", "Gate", "Effort",
             "Value / effort"]),
        row(["---"] * 7),
    ]
    for _, _, d, fid, f, value, effort in start_here_rows():
        out.append(row([
            "F-%s" % f["finding_id"], ACTION[fid], DISPLAY[d], f["severity"],
            "Gate" if f["gate"] else "\u2014", f["complexity"],
            "%d / %d = %.1f" % (value, effort, value / effort),
        ]))
    return "\n".join(out)


def counts():
    sev = {}
    for f in FINDINGS.values():
        sev[f["severity"]] = sev.get(f["severity"], 0) + 1
    before = action_rows(True)
    gate_counts = outcomes.summary(SCORES, at_bar)
    c = {
        "N_FINDINGS": len(FINDINGS),
        "N_BEFORE": len(before),
        "N_AFTER": len(action_rows(False)),
        "N_GATE_FINDINGS": sum(1 for f in FINDINGS.values() if f["gate"]),
        "N_NONGATE_CRITICAL": sum(
            1 for f in FINDINGS.values()
            if f["severity"] == "Critical" and not f["gate"]),
        "N_BEFORE_SIMPLE": sum(
            1 for f in before if f["complexity"] in ("Low", "Medium")),
        "N_BEFORE_COMPLEX": sum(
            1 for f in before if f["complexity"] in ("High", "Very High")),
        "N_CRITICAL": sev.get("Critical", 0),
        "N_HIGH": sev.get("High", 0),
        "N_MEDIUM": sev.get("Medium", 0),
        "N_LOW": sev.get("Low", 0),
        # A dimension with no level is counted in neither direction. It is not at
        # the bar and it is not below the floor -- nobody looked.
        #
        # This used to be `level >= 4` here and `level >= target_level` in the
        # deck. The two agree while every gate's target is 4, so the
        # disagreement was latent, which is worse than a live one: the headline
        # count and the gate tiles would have silently parted company the first
        # time a profile moved a bar. Both now call canvas.at_bar.
        "N_GATES_AT_BAR": sum(1 for d in canvas.GATE_IDS if at_bar(d)),
        "N_BELOW_L3": sum(
            1 for s in SCORES.values()
            if s["level"] is not None and s["level"] < canvas.HARD_FLOOR),
        "N_NOT_ASSESSED": sum(1 for s in SCORES.values() if s["level"] is None),
        "GATE_BAR": canvas.bar_label(RUN),
        "N_GATES": canvas.N_GATES,
        "N_DIMENSIONS": canvas.N_DIMENSIONS,
        # The five gate outcome states. A gate nobody could assess is not a
        # gate that failed, and until these existed the report could not say so
        # in a number.
        "N_GATE_PASS": gate_counts["PASS"],
        "N_GATE_FAIL_CONFIRMED": gate_counts["FAIL_CONFIRMED"],
        "N_GATE_NOT_DEMONSTRATED": gate_counts["FAIL_NOT_DEMONSTRATED"],
        "N_GATE_CNA": gate_counts["CNA"],
        "N_GATE_NA": gate_counts["NA"],
        "N_START_HERE": N_START,
        "N_LOW_EFFORT": sum(
            1 for f in FINDINGS.values() if f["complexity"] == "Low"),
        "N_LOW_EFFORT_GATE": sum(
            1 for f in FINDINGS.values()
            if f["complexity"] == "Low" and (f["gate"]
                                             or f["severity"] == "Critical")),
        "N_START_GATE": sum(
            1 for t in start_here_rows() if t[4]["gate"]),
        "N_START_CRITICAL": sum(
            1 for t in start_here_rows() if t[4]["severity"] == "Critical"),
        # Derived from the imperative's own verb rather than counted by hand,
        # so the claim cannot survive a change of ranking that falsifies it.
        "N_START_TRIVIAL": sum(
            1 for t in start_here_rows()
            if ACTION[t[3]].split()[0] in ("Remove", "Delete", "Type",
                                           "Filter")),
    }
    for cluster in CLUSTERS:
        fs = cluster_findings(cluster)
        key = cluster.upper()
        c["N_" + key] = len(fs)
        for band in ("Critical", "High", "Medium", "Low"):
            c["N_%s_%s" % (key, band.upper().replace(" ", ""))] = sum(
                1 for f in fs if f["severity"] == band)
        # Averaged over what was assessed, never over what was assumed. An
        # unassessed dimension entering as a number would drag the cluster toward
        # a position nobody observed.
        levels = [SCORES[d]["level"] for d in CLUSTER_DIMS[cluster]
                  if SCORES[d]["level"] is not None]
        c["AVG_" + key] = "%.2f" % (sum(levels) / len(levels)) if levels else "no score"
        c["COVERAGE_" + key] = "%d of %d" % (len(levels), len(CLUSTER_DIMS[cluster]))
    return c


def main():
    text = open(config.content_path("narrative.md"), encoding="utf-8").read()
    subs = {
        "DIMENSION_SCORES": dimension_scores_table(),
        "START_HERE": start_here_table(),
        "ACTIONS_BEFORE": action_table(True),
        "ACTIONS_NEXT": action_table(False),
        "ASSUMPTIONS": registers.assumptions_table(),
        "DEPENDENCIES": registers.dependencies_table(),
        "CORRECTIONS": registers.corrections_table(),
    }
    for cluster in CLUSTERS:
        key = cluster.upper()
        subs["LEVELS_" + key] = levels_table(cluster)
        subs["FINDTABLE_" + key] = findings_table(cluster)
        subs["DETAILS_" + key] = details(cluster)
    subs.update({k: str(v) for k, v in counts().items()})
    subs.update({k: str(v) for k, v in registers.counts().items()})
    # Candid analysis is generated last: it quotes counts, so it has to be
    # rendered after they exist. Same source as the deck, so the two cannot drift.
    subs["CANDID"] = candid.markdown(subs)

    for k, v in subs.items():
        text = text.replace("{{%s}}" % k, v)

    unresolved = [w for w in text.split("{{")[1:]]
    if unresolved:
        raise SystemExit("unresolved marker: {{%s" % unresolved[0][:60])

    out = config.out_path(brand.REPORT_BASENAME + ".md")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(text)
    print("%s  %d chars" % (out, len(text)))


if __name__ == "__main__":
    main()
