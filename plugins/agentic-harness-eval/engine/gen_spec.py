"""Render a design into `PIPELINE-SPEC.md`, the thing the user walks away with.

The reader of this document is a **fresh Claude session with no context**: it
did not sit through the walkthrough, cannot ask a follow-up question, and will
build exactly what the page says. That single fact decides most of the format.

  * Every section states its own purpose, because the builder cannot ask why
    it is there.
  * Decisions are quoted as the user made them, not summarised. A paraphrase
    of a decision is a second version of it.
  * Section 10 is the acceptance criteria, derived from the canvas, so the
    builder can check its own work before handing back.
  * Section 11 lists what nobody has decided yet, by name. A spec that silently
    fills a gap with a sensible default produces a system built on an
    assumption the user never saw.

The last point is the one that matters most and is easiest to lose. A long
guided session produces a confident-looking document, and the risk is that half
of it is the tool's suggestions that the user nodded at. Anything genuinely
undecided has to survive into the output as undecided.
"""
import datetime

import canvas
import designspec

SECTIONS = (
    (1, "What this is"),
    (2, "What done looks like"),
    (3, "Autonomy and blast radius"),
    (4, "The work"),
    (5, "Humans in it"),
    (6, "Tools and MCP servers"),
    (7, "Knowledge"),
    (8, "Agent architecture"),
    (9, "Skills"),
    (10, "Token economics"),
    (11, "Evidence and operations"),
    (12, "Build order"),
    (13, "Acceptance criteria"),
    (14, "Open decisions"),
)

BAR_SECTION = 3
BUILD_ORDER_SECTION = 12
ACCEPTANCE_SECTION = 13
OPEN_SECTION = 14

_PURPOSE = {
    1: "What this system is for, and the decision it changes. If this section "
       "and section 2 disagree with anything later, these two win.",
    2: "Observable outcomes. Not features -- things that are true about the "
       "world once this works.",
    3: "What this system is allowed to do, and what it costs when it is "
       "wrong. This section sets the bar every acceptance criterion in "
       "section %d is written against." % ACCEPTANCE_SECTION,
    4: "The actual work: steps, state, what triggers a run, and what happens "
       "when a step fails. Exception paths are designed here or discovered "
       "in production.",
    5: "Where a human sits in the loop, what they are shown, and what they "
       "can stop. Decision rights, not UI.",
    6: "Named tools and MCP servers, with auth model and write scope. A tool "
       "list without write scope is half a security design.",
    7: "What the system knows, where that comes from, and how it stays true.",
    8: "Which agents exist, what each one is for, which model it runs on, and "
       "what it is allowed to touch. An agent with no stated boundary is an "
       "agent with every boundary.",
    9: "Every skill to be written, specified closely enough to build: name, "
       "trigger, what it must not do, and where it ends. A skill is standing "
       "instruction text the model obeys, so a vague one is a vague "
       "instruction that fires on every matching turn.",
    10: "What enters the context window, when, and at whose cost. This is a "
        "design constraint, not an optimisation -- a pipeline that cannot "
        "state its context budget will find it at runtime.",
    11: "What the system emits so that somebody can tell, later, what it did "
        "and why.",
    12: "What to build first. The order is not arbitrary -- it is chosen so "
        "that the riskiest assumption is tested earliest.",
    13: "How the builder checks its own work. Derived from the PhoenixDX "
        "Agentic Solution Health Check canvas at the bar section 3 sets, so "
        "the same instrument that scores this later is the one it was built "
        "against.",
    14: "What nobody has decided yet. Each of these is a real choice that was "
        "raised and left open -- not an oversight, and not something to "
        "quietly pick a default for.",
}

# What each section must contain before the spec is buildable. The walkthrough
# fills these; `missing()` reports any that are still empty, and the renderer
# marks them in place rather than leaving a confident-looking gap.
REQUIRED = {
    1: "purpose, the decision it changes, who it is for",
    2: "observable outcomes",
    4: "steps, state, triggers, failure and exception paths",
    5: "decision rights, HIL/HOL points, what the human sees, kill switch",
    6: "named tools and MCP servers with auth model and write scope",
    8: "the agents, their models, and their boundaries",
    9: "every skill, with name, trigger and limits",
    10: "context budget and delegation strategy",
    12: "build order",
}


def _h(text, level=2):
    return "%s %s" % ("#" * level, text)


def _bar_block(design):
    """Section 3's headline, drawn, because it is the load-bearing fact."""
    s = designspec.bar_summary(design)
    classes = list(canvas.AUTONOMY_CLASSES)
    here = s["autonomy_class"]
    labels = {"A1_observe": "observe", "A2_advise": "advise",
              "A3_act_with_approval": "act w/ approval",
              "A4_act_autonomously": "act autonomously"}
    cells = [labels.get(c, c) for c in classes]
    line = " ---- ".join(cells)
    try:
        idx = classes.index(here)
    except ValueError:
        idx = -1
    out = ["```", line]
    if idx >= 0:
        pad = 0
        for i in range(idx):
            pad += len(cells[i]) + 6
        pad += max(0, (len(cells[idx]) - 1) // 2)
        out.append(" " * pad + "^")
        out.append(" " * max(0, pad - 5) + "you are here")
    out.append("```")
    return out


def render(design, today=None):
    """The whole document."""
    today = today or datetime.date.today()
    profile = design.get("profile") or {}
    decisions = design.get("decisions") or {}
    name = design.get("name") or design.get("design_id") or "Unnamed pipeline"
    s = designspec.bar_summary(design)

    out = ["# %s -- pipeline spec" % name, ""]
    out += [
        "> **This is a build brief.** It was produced by `/design-my-pipeline` "
        "and is written to be handed to a fresh Claude session that did not "
        "see the conversation behind it. Build what it says. Where it says a "
        "decision is open (section %d), ask rather than assume."
        % OPEN_SECTION,
        "",
        "| | |", "|---|---|",
        "| Designed | %s |" % today.isoformat(),
        "| Autonomy class | `%s` |" % (s["autonomy_class"] or "--"),
        "| Agency scope | `%s` |" % (s["agency_scope"] or "--"),
        "| Consequence tier | `%s` |" % (s["consequence_tier"] or "--"),
        "| Bar | **%s on all %d gates**, L%d floor elsewhere |"
        % (s["gate_bar"], s["n_gates"], s["floor"]),
        "| Canvas | PhoenixDX Agentic Solution Health Check, "
        "reference data `%s` |" % s["reference_data_version"],
        "",
    ]

    # A spec is handed to a session that cannot ask what was left out. So an
    # unfinished one has to say so on the first screen, not bury it in the
    # section that happens to be empty.
    gaps = missing(design)
    if gaps:
        out += [
            "> [!WARNING]",
            "> **This spec is not finished.** %d required section%s "
            "unfilled: %s. Each is marked in place below. Build nothing that "
            "depends on them until they are answered -- a builder that infers "
            "them produces a system nobody chose."
            % (len(gaps), "" if len(gaps) == 1 else "s are",
               ", ".join("\u00a7%d" % n for n, _ in gaps)),
            "",
        ]

    out += _start_here(name, s, gaps)

    for number, title in SECTIONS:
        out += ["", "---", "", _h("%d. %s" % (number, title)), "",
                "*%s*" % _PURPOSE[number], ""]
        if number == BAR_SECTION:
            out += _section_bar(design, s)
        elif number == ACCEPTANCE_SECTION:
            out += _section_acceptance(design)
        elif number == OPEN_SECTION:
            out += _section_open(design)
        else:
            out += _free_section(decisions, number)
    return "\n".join(out).rstrip() + "\n"


def _start_here(name, s, gaps):
    """The first message to send the fresh session, written out in full.

    This section exists because of a gap that only shows up at handover. The
    walkthrough ends with a good document and the instruction "hand this to a
    fresh Claude session" -- and that instruction is vaguer than it sounds.
    What the fresh session needs to be told is not "build this": it is to build
    in the stated order, to ask rather than infer on the open decisions, and to
    check itself against the acceptance criteria before handing back. Left
    unsaid, a capable model will do the agreeable thing and build everything at
    once from the sections it finds most concrete, which is how the riskiest
    assumption ends up tested last.

    So it is a copy-paste block rather than advice about what to say. Advice
    about what to say gets paraphrased; a block gets pasted.
    """
    unfinished = (
        "\n\nThis spec is marked incomplete (%s). Do not infer those sections "
        "-- ask me." % ", ".join("section %d" % n for n, _ in gaps)
        if gaps else "")
    return [
        _h("Start here", 2), "",
        "Open a **fresh** Claude Code session in the project directory -- fresh "
        "because this document is written to stand on its own, and a session "
        "that watched it being written cannot tell you where it does not. "
        "Paste this:", "",
        "```",
        "Read PIPELINE-SPEC.md. It is the build brief for %s." % name,
        "",
        "Build it in the order section %d gives, not all at once -- that order "
        "exists so the riskiest assumption is tested first."
        % BUILD_ORDER_SECTION,
        "",
        "Section %d lists decisions nobody has made. Ask me about each one when "
        "you reach it. Do not pick a default and carry on." % OPEN_SECTION,
        "",
        "Section %d is the acceptance criteria. Check your work against it "
        "before you hand anything back, and tell me which criteria you could "
        "not meet rather than which you could.%s"
        % (ACCEPTANCE_SECTION, unfinished),
        "```", "",
        "The bar in section %d (**%s on all %d gates**) is not advice. It is "
        "the same canvas `/harness-eval` will score the built system against, "
        "so the gap between what this spec intended and what got delivered is "
        "measurable rather than arguable." % (BAR_SECTION, s["gate_bar"],
                                              s["n_gates"]), "",
    ]


def missing(design):
    """Required sections the walkthrough never filled.

    A spec handed over with section 9 empty does not produce a builder that
    asks about skills -- it produces one that invents them. So an unfilled
    required section is reported here, marked in the document, and counted
    against the spec being finished.
    """
    decisions = design.get("decisions") or {}
    return [(n, what) for n, what in sorted(REQUIRED.items())
            if not (decisions.get(str(n)) or "").strip()]


def _free_section(decisions, number):
    """A section the walkthrough fills in prose."""
    body = (decisions.get(str(number)) or "").strip()
    if body:
        return [body, ""]
    if number in REQUIRED:
        return ["> **NOT CAPTURED -- this spec is incomplete.** This section "
                "must state: %s. The design session did not reach it. Do not "
                "infer it from the rest of the document: ask, then write it "
                "down here before building." % REQUIRED[number], ""]
    return ["> **Not captured.** Nothing was recorded here. Treat it as an "
            "open question rather than as 'nothing to say'.", ""]


def _section_bar(design, s):
    out = _bar_block(design)
    out += [""]
    profile = design.get("profile") or {}
    if s["acts"]:
        out += ["This system **takes actions with external effect**. A wrong "
                "action reaches the world, so the questions below are not "
                "paperwork: they decide what it costs when the system is "
                "wrong, which it will be.", ""]
    else:
        out += ["This system **produces no external action** -- it reads, "
                "summarises or recommends, and a human authors anything that "
                "happens next. The bar is set accordingly. If that stops "
                "being true, this spec is out of date and the bar moves.", ""]
    out += ["| Fact | Value | Why it matters |", "|---|---|---|"]
    # The consequence column has to flip with the answer. A row reading
    # "Delegates to other agents | no | Inter-agent delegation becomes
    # load-bearing" is worse than no row: a builder skimming the table comes
    # away believing they have to design something this system does not have.
    facts = [
        ("Autonomy class", s["autonomy_class"],
         "Sets the bar on every gate.", None),
        ("Agency scope", s["agency_scope"],
         "How far the system runs without returning to a human.", None),
        ("Consequence tier", s["consequence_tier"],
         "Raises the bar where being wrong is expensive.", None),
        ("Calls tools", profile.get("uses_tools"),
         "Tool contracts and an AIBOM become load-bearing.",
         "No tool surface, so d12 holds at the canvas floor."),
        ("Delegates to other agents", profile.get("agents_delegate"),
         "Inter-agent trust and delegation become load-bearing.",
         "Single agent. d13 is still a gate, and is met by saying so."),
        ("Handles personal data", profile.get("handles_personal_data"),
         "Data governance and privacy become load-bearing.",
         "No personal data, so d9 is met by keeping it that way."),
        ("Retrieves from a knowledge base", profile.get("uses_knowledge_base"),
         "Retrieval quality and knowledge freshness become load-bearing.",
         "Nothing retrieved, so everything it knows is in its context."),
    ]
    for label, value, why, why_not in facts:
        shown = "--" if value in (None, "") else (
            "yes" if value is True else "no" if value is False else "`%s`" % value)
        out.append("| %s | %s | %s |"
                   % (label, shown, why_not if value is False and why_not
                      else why))
    out += ["", _h("The bar this sets", 3), "",
            "All %d gates must reach **%s** before this goes live, whatever "
            "the other %d dimensions score. A gate is a dimension where "
            "failure is either unrecoverable or undetectable."
            % (s["n_gates"], s["gate_bar"],
               canvas.N_DIMENSIONS - s["n_gates"]), ""]
    out += ["| Gate | Dimension | Bar |", "|---|---|---|"]
    for dim_id in canvas.GATE_IDS:
        out.append("| d%d | %s | L%d |"
                   % (dim_id, canvas.DIMENSIONS[dim_id]["name"],
                      s["gate_levels"][dim_id]))
    out += [""]
    emph = designspec.emphasis(design)
    deep = [d for d, (lvl, _) in sorted(emph.items())
            if lvl == designspec.DEEP]
    if deep:
        out += [_h("Where this design has to be strongest", 3), "",
                "Derived from the facts above, not chosen by hand:", ""]
        for dim_id in deep:
            out.append("- **d%d %s** -- %s"
                       % (dim_id, canvas.DIMENSIONS[dim_id]["name"],
                          emph[dim_id][1]))
        out += [""]
    return out


def _section_acceptance(design):
    out = ["The builder checks its own work against these before handing "
           "back. They are derived from the canvas at the bar section %d "
           "sets -- not written for this project -- so the instrument that "
           "scores the built system is the one it was built against."
           % BAR_SECTION, "",
           "Criteria marked **anchor** come from the canvas in build "
           "language and are directly checkable. Criteria marked *level* "
           "are the maturity definition at the bar, which is written for an "
           "assessor: treat those as the standard to meet and work out the "
           "concrete test for this system.", ""]
    emph = designspec.emphasis(design)
    for block in designspec.acceptance(design):
        dim_id = block["dimension_id"]
        level, _why = emph[dim_id]
        tags = []
        if block["gate"]:
            tags.append("**GATE**")
        if level == designspec.DEEP:
            tags.append("load-bearing here")
        if level == designspec.CONFIRM:
            tags.append("*applicability unconfirmed -- see section %d*"
                        % OPEN_SECTION)
        suffix = " -- %s" % ", ".join(tags) if tags else ""
        out += [_h("d%d %s (L%d)%s"
                   % (dim_id, block["name"], block["bar"], suffix), 3), "",
                "*%s*" % block["question"], ""]
        for crit in block["criteria"]:
            tag = "**anchor**" if crit["concrete"] else "*level*"
            out.append("- [ ] %s %s" % (tag, crit["text"]))
        out += ["", "Evidence to produce: %s" % block["evidence"], ""]
    return out


def _section_open(design):
    open_items = list(design.get("open_decisions") or [])
    unconfirmed = designspec.unconfirmed(design)
    if not open_items and not unconfirmed:
        return ["Nothing recorded as open. That is unusual for a first pass "
                "-- if the design session moved quickly, it is worth asking "
                "what was assumed rather than decided.", ""]
    out = []
    if open_items:
        out += [_h("Raised and left open", 3), ""]
        for item in open_items:
            if isinstance(item, dict):
                out.append("- **%s** -- %s" % (item.get("title", "Decision"),
                                               item.get("detail", "")))
            else:
                out.append("- %s" % item)
        out += [""]
    if unconfirmed:
        out += [_h("Applicability not confirmed", 3), "",
                "The profile suggests these may not apply to this system, "
                "but nobody confirmed it. They are listed rather than "
                "dropped, because a spec that silently omits a dimension "
                "reads as complete when it is not.", ""]
        for item in unconfirmed:
            out.append("- **d%d %s** -- %s"
                       % (item["dimension_id"], item["name"],
                          item["question"]))
        out += [""]
    return out
