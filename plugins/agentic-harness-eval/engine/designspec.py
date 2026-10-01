"""The design spec: the canvas asked in the future tense.

`/design-my-pipeline` walks someone through designing an agentic solution and
hands them a brief a fresh Claude session can build from. That brief has to
state the bar it was written against, and the bar is the same canvas the
solution will later be *scored* against by `/harness-eval`. If the designer and
the assessor hold different ideas of what L4 means, the whole loop is theatre.

So nothing here restates the canvas. Section 3 (autonomy and blast radius) is
the engagement profile under another name and computes the bar through
`canvas.target_level`, the same function the assessment uses. Section 10
(acceptance criteria) is *derived* from the level definitions at that bar. A
hand-written list of acceptance criteria would be a second copy of 115 level
definitions, which is exactly the drift the repo's first rule exists to stop.

Two design decisions worth stating, because both are the kind that get
"simplified" later:

**Nothing is ever silently dropped.** A single-turn assistant with no tools
genuinely does not need an inter-agent delegation design, and asking about it
is noise that trains people to skim. But *skipping* it quietly produces a spec
with a hole in it that reads as complete. So every dimension appears in the
spec with an emphasis and a reason, and anything the profile suggests is out of
scope is marked `confirm` -- it becomes an open decision carrying the user's
name, never an assumption carrying ours.

**Derived criteria say they are derived.** Three dimensions carry `below_at_bar`
anchors written in a builder's language; the other twenty carry level text
written in an assessor's. Both become criteria, and the spec marks which is
which, because a criterion a builder cannot actually check is worse than an
absent one -- it reads as though somebody thought about it.
"""
import canvas
import refdata

# How hard to go on a dimension, given what is being built. Ordered.
DEEP, STANDARD, LIGHT, CONFIRM = "deep", "standard", "light", "confirm"

# Dimensions that only mean something once the system does a particular thing.
# The key is the dimension id; the value says what has to be true for it to be
# live, and what to say when it is not. These are *suggestions to confirm* and
# never silent exclusions -- see the module docstring.
_CONDITIONAL = {
    13: ("agents_delegate",
         "Inter-agent delegation only exists once one agent can hand work to "
         "another. A single agent with tools is not multi-agent."),
    17: ("scale_matters",
         "Performance and scale is a real dimension at low volume, but the "
         "design decisions change completely above it."),
    23: ("cost_matters",
         "Unit economics bites when volume or model spend is material."),
}

# What makes a dimension load-bearing for this build. Read as: if any of these
# facts hold, go deep here.
_DEEPEN = {
    2:  (("advises_only", True),                    # context engineering
         ("uses_knowledge_base", True)),
    3:  (("agency_scope", ("S3", "S4")),),          # memory and state
    5:  (("acts", True),),                          # security and trust
    6:  (("acts", True),),                          # identity and secrets
    8:  (("acts", True),),                          # boundary and escalation
    9:  (("handles_personal_data", True),),         # data governance
    10: (("autonomy_class_observed", ("A2_advise", "A3_act_with_approval")),),
    11: (("agency_scope", ("S3", "S4")),),          # workflow and process
    12: (("uses_tools", True),),                    # tool contracts and AIBOM
    13: (("agents_delegate", True),),               # inter-agent delegation
    14: (("acts", True),),                          # sandboxing and blast radius
    17: (("scale_matters", True),),                 # performance and scale
    16: (("agency_scope", ("S4",)),),               # reliability and operations
    19: (("advises_only", True),),                  # verification and quality
    20: (("acts", True),),                          # observability
    21: (("uses_knowledge_base", True),),           # knowledge and feedback
    22: (("agency_scope", ("S4",)),),               # drift and retirement
    23: (("cost_matters", True),),                  # unit economics
}

_ACTING_CLASSES = ("A3_act_with_approval", "A4_act_autonomously")


def new_design(design_id, name=""):
    """An empty design. Deliberately the same shape as a run record."""
    return {"design_id": design_id, "name": name, "profile": {},
            "decisions": {}, "open_decisions": [],
            "reference_data_version": refdata.VERSION}


def _as_run(design):
    """A design seen as a run, so `canvas.target_level` can read it.

    The profile keys are identical on purpose. The assessment's bar and the
    design's bar are computed by one function, which is the only way the two
    can be guaranteed to agree.
    """
    return {"engagement_profile": design.get("profile") or {}}


def validate_profile(profile):
    """What is being built, checked against the reference data.

    Mirrors `_set_engagement_profile`'s validation rather than inventing a
    second vocabulary: a design recorded in terms the assessor does not use
    cannot be compared to the assessment of the thing that gets built.
    """
    out = {}
    for key, valid in (("autonomy_class_observed", canvas.AUTONOMY_CLASSES),
                       ("agency_scope", canvas.AGENCY_SCOPES),
                       ("consequence_tier", canvas.CONSEQUENCE_TIERS)):
        value = profile.get(key)
        if value and value not in valid:
            raise ValueError("%s must be one of %s" % (key, sorted(valid)))
        out[key] = value
    if not out["autonomy_class_observed"]:
        raise ValueError(
            "a design needs an autonomy class before anything else -- it is "
            "the thing that sets the bar, decides which questions are worth "
            "asking, and determines how much of this design is load-bearing. "
            "One of %s" % sorted(canvas.AUTONOMY_CLASSES))
    for flag in ("uses_tools", "agents_delegate", "handles_personal_data",
                 "uses_knowledge_base", "scale_matters", "cost_matters"):
        out[flag] = bool(profile.get(flag))
    out["acts"] = out["autonomy_class_observed"] in _ACTING_CLASSES
    # A system that only reads or recommends has its entire risk surface in
    # what it says. Nothing it does can be wrong, so everything it produces
    # can be -- which makes context and verification the load-bearing work,
    # not an afterthought once the "real" controls are designed.
    out["advises_only"] = not out["acts"]
    out["reference_data_version"] = refdata.VERSION
    return out


def _holds(profile, fact, want):
    value = profile.get(fact)
    if want is True:
        return bool(value)
    return value in want


def emphasis(design):
    """Per dimension: how hard to go, and why. The 'every pipeline is
    different' engine.

    Returns `{dim_id: (emphasis, reason)}` covering all 23 -- never a subset.
    A dimension the profile cannot justify spending time on comes back as
    `CONFIRM` with the reason, so the walkthrough can ask once and record the
    answer, rather than either interrogating the user about multi-agent
    delegation they do not have or quietly deciding for them.
    """
    profile = design.get("profile") or {}
    out = {}
    for dim_id in sorted(canvas.DIMENSIONS):
        dim = canvas.DIMENSIONS[dim_id]
        if dim_id in _CONDITIONAL:
            fact, why = _CONDITIONAL[dim_id]
            if not profile.get(fact):
                out[dim_id] = (CONFIRM, why)
                continue
        reasons = []
        for fact, want in _DEEPEN.get(dim_id, ()):
            if _holds(profile, fact, want):
                reasons.append(_why(fact, profile))
        if reasons:
            out[dim_id] = (DEEP, " ".join(reasons))
        elif dim["gate"]:
            out[dim_id] = (STANDARD,
                           "A gate: failure here is unrecoverable or "
                           "undetectable, so it is in scope whatever else "
                           "this system does.")
        else:
            out[dim_id] = (LIGHT,
                           "Not load-bearing for this shape of system. The "
                           "canvas floor still applies -- design it, do not "
                           "dwell on it.")
    return out


def _why(fact, profile):
    if fact == "acts":
        return ("This system takes actions with external effect (%s), so a "
                "wrong action reaches the world."
                % profile.get("autonomy_class_observed"))
    if fact == "agency_scope":
        return ("Agency scope %s: the system runs beyond a single bounded "
                "turn." % profile.get("agency_scope"))
    if fact == "autonomy_class_observed":
        return ("A human is in the decision path, so how they are asked is "
                "part of the design rather than a UI detail.")
    if fact == "advises_only":
        return ("This system produces no external action, so everything it "
                "can get wrong, it gets wrong in what it says.")
    return {"uses_tools": "It calls tools.",
            "handles_personal_data": "It handles personal data.",
            "uses_knowledge_base": "It retrieves from a knowledge base.",
            "agents_delegate": "One agent hands work to another.",
            "scale_matters": "Volume is high enough to change the design.",
            "cost_matters": "Model spend or volume makes unit cost material."}[fact]


def criteria(design, dim_id):
    """Section 10 for one dimension: what 'built to the bar' means, as
    statements a builder can check their own work against.

    Derived, never written. Each criterion carries `concrete`:

      True   an at-bar anchor from the canvas, already in build language
      False  the level definition at the bar, in assessment language

    The flag exists because the honest answer to "is this checkable" differs
    by dimension, and a spec that presents twenty paraphrased level
    definitions as though they were testable gives a builder false confidence.
    """
    dim = canvas.DIMENSIONS[dim_id]
    bar = canvas.target_level(dim_id, _as_run(design))
    out = []
    anchors = (dim.get("below_at_bar") or {}).get("at_bar") or []
    for text in anchors:
        out.append({"text": text, "concrete": True, "level": bar})
    if not anchors:
        out.append({"text": dim["levels"][str(bar)], "concrete": False,
                    "level": bar})
    return {"dimension_id": dim_id, "name": dim["name"], "bar": bar,
            "gate": dim["gate"], "question": dim["question"],
            "evidence": dim["evidence_to_request"], "criteria": out}


def acceptance(design):
    """Section 10 whole: every dimension, at the bar this design sets."""
    return [criteria(design, d) for d in sorted(canvas.DIMENSIONS)]


def bar_summary(design):
    """Section 3's headline: what bar this design just set, and why.

    The numbers come from `canvas.target_level`, so the spec cannot claim a
    bar the assessment will not hold the built system to.
    """
    run = _as_run(design)
    profile = design.get("profile") or {}
    gates = {d: canvas.target_level(d, run) for d in canvas.GATE_IDS}
    others = {d: canvas.target_level(d, run)
              for d in canvas.DIMENSIONS if d not in gates}
    return {
        "autonomy_class": profile.get("autonomy_class_observed"),
        "agency_scope": profile.get("agency_scope"),
        "consequence_tier": profile.get("consequence_tier"),
        "acts": bool(profile.get("acts")),
        "gate_bar": canvas.bar_label(run),
        "gate_levels": gates,
        "floor": min(others.values()) if others else canvas.FLOOR,
        "n_gates": canvas.N_GATES,
        "reference_data_version": refdata.VERSION,
    }


def unconfirmed(design):
    """Dimensions the profile parked, which the user has not answered.

    These are section 11 material. A design whose spec quietly omitted
    multi-agent delegation because nobody said the word "agents" is a design
    with an undocumented assumption in it, and undocumented assumptions are
    what the instrument exists to find.
    """
    decided = design.get("decisions") or {}
    out = []
    for dim_id, (level, why) in sorted(emphasis(design).items()):
        if level == CONFIRM and str(dim_id) not in decided:
            out.append({"dimension_id": dim_id,
                        "name": canvas.DIMENSIONS[dim_id]["name"],
                        "question": why})
    return out
