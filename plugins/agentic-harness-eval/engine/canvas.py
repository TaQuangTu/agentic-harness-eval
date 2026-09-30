"""The canvas, read by the engine rather than remembered by it.

`server/canvas.json` is the source of truth for the 23 dimensions, the 8 gates,
the enforcement ladder, the assessment modes and the five verdict forms. Until
this module existed the engine knew all of that by heart: the number of gates
was a literal in one file, the bar was `>= 4` in another and
`>= target_level` in a third, and the verdict forms were prose in the README.
That is the repo's own headline rule -- a number exists in exactly one place --
broken at the largest scale in the codebase, and it is the reason the README
could claim four verdict forms for as long as it did.

So: nothing downstream may hard-code a canvas fact. Read it from here.

This module deliberately does not import `config`, because `config` exits when
there is no content pack and the canvas is meaningful without one -- the docs
generator and several consistency checks read the canvas with no engagement in
sight.
"""
import json
import os

import refdata

CANVAS_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "server", "canvas.json")

with open(CANVAS_FILE, encoding="utf-8") as _f:
    CANVAS = json.load(_f)

DIMENSIONS = {d["id"]: d for d in CANVAS["dimensions"]}
GATE_IDS = tuple(sorted(d["id"] for d in CANVAS["dimensions"] if d["gate"]))
N_GATES = len(GATE_IDS)
N_DIMENSIONS = len(DIMENSIONS)

LADDER = {rung["level"]: rung for rung in CANVAS["ladder"]}
CLUSTER_KEYS = tuple(c["key"] for c in CANVAS["clusters"])
CLUSTER_DIMS = {
    key: tuple(d["id"] for d in CANVAS["dimensions"] if d["cluster"] == key)
    for key in CLUSTER_KEYS
}

# Insertion order is load-bearing: "Incomplete - not assessable" is tested
# first, because a gate nobody looked at must never read as a gate that failed.
VERDICTS = tuple(CANVAS["verdicts"])
ASSESSMENT_MODES = tuple(CANVAS["assessment_modes"])
CONFIDENCE_VALUES = tuple(CANVAS["confidence_values"])

# The bar as the canvas states it, not as any renderer remembers it.
GATE_BAR = max(d["target_level"] for d in CANVAS["dimensions"] if d["gate"])
FLOOR = max(d["target_level"] for d in CANVAS["dimensions"] if not d["gate"])

# Nothing may take a dimension below this, whatever the profile says. An
# assessment that can be talked down to L1 by describing the solution as
# low-consequence is not an assessment, it is a negotiation.
HARD_FLOOR = 3

_AUTONOMY = refdata.load("autonomy_classes")
AUTONOMY_CLASSES = tuple(_AUTONOMY["classes"])
CONSEQUENCE_TIERS = tuple(_AUTONOMY["consequence_tier_uplift"])
ACCESS_TIERS = tuple(_AUTONOMY["access_tiers"])
AGENCY_SCOPES = tuple(_AUTONOMY["agency_scope"])


def profile(run):
    """The engagement profile, or an empty dict. Every v1 run has none."""
    return (run or {}).get("engagement_profile") or {}


def observed_class(run):
    """The class the assessor observed, falling back to the declared one.

    The pair is recorded because the gap between them is one of the most
    informative things an assessment produces -- a solution declared
    "advises only" whose tool layer can write is acting, whatever the design
    document says. The bar is set by what was observed, because the bar is
    about what the system can do.
    """
    p = profile(run)
    return p.get("autonomy_class_observed") or p.get("autonomy_class_declared")


def target_level(dim_id, run=None):
    """The level this dimension has to reach on this engagement.

    The canvas sets a fixed bar: L4 on a gate, L3 everywhere else. That single
    bar is the instrument's biggest proportionality error -- an assistant that
    drafts an answer and an agent that moves money were held to the same L4,
    and one of those two judgements has to be wrong. So an engagement profile
    may move a *gate's* bar, up or down, within `HARD_FLOOR`:

      * `required_level_by_class` sets the gate bar from the observed autonomy
        class. L3 for a system that only observes or advises, because system
        enforcement of an action that does not exist is not a meaningful bar;
        L4 for anything that acts.
      * `consequence_tier_uplift` adds back on top, so an advisory system whose
        advice concerns liberty, safety, credit or care is not held to an
        advisory bar just because a human retypes the answer.
      * An explicit `required_level` map in the profile overrides both, for the
        case the scheme does not anticipate. It is recorded, so it is arguable.

    Non-gate dimensions keep the canvas floor. The profile scales the bar where
    the bar is load-bearing, and leaves the baseline of competent practice
    alone.

    With no profile this returns the canvas value unchanged, which is why every
    v1 run record still renders exactly as it did.
    """
    base = DIMENSIONS[dim_id]["target_level"]
    p = profile(run)
    if not p:
        return base

    override = p.get("required_level") or {}
    if str(dim_id) in override:
        return _clamp(int(override[str(dim_id)]))

    if not DIMENSIONS[dim_id]["gate"]:
        return base

    cls = observed_class(run)
    if cls not in _AUTONOMY["required_level_by_class"]:
        return base
    level = _AUTONOMY["required_level_by_class"][cls]
    level += _AUTONOMY["consequence_tier_uplift"].get(
        p.get("consequence_tier"), 0)
    return _clamp(level)


def _clamp(level):
    # L5 is directional and is never a target; the deck refuses to render one.
    return max(HARD_FLOOR, min(4, level))


def at_bar(score, dim_id, run=None):
    """One definition of 'at the bar', because there used to be two.

    `gen_report` counted a gate as met at `level >= 4` while `gen_deck` used
    `level >= target_level`. They agree while every gate's target is 4, so the
    disagreement was latent rather than live -- which is worse, because the
    headline count and the gate tiles would have silently parted company the
    first time a profile moved a bar. A dimension with no level is not at the
    bar and not below the floor: nobody looked.
    """
    return (score.get("level") is not None
            and score["level"] >= target_level(dim_id, run))


def bar_label(run=None):
    """How to name the bar in prose, since it is no longer always L4."""
    levels = sorted({target_level(d, run) for d in GATE_IDS})
    if len(levels) == 1:
        return "L%d" % levels[0]
    return "L%d-L%d" % (levels[0], levels[-1])
