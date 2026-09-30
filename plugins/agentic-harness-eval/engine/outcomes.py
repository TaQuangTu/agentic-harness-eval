"""Gate outcome states and evidence grades, derived rather than stored.

A gate used to have two states, pass and fail, and so a gate nobody could
assess printed as a gate that had been assessed and failed. Those are different
claims about the world and only one of them is defensible. `gate_states.json`
carries five states; this module decides which one a score is in, from the
score itself, so the state cannot drift out of agreement with the level that
produced it.

Nothing here stores a state. The run record holds the *inputs* -- level,
assessment mode, evidence grade, an explicit not-applicable basis, a
could-not-assess reason -- and the state is computed from them everywhere it is
needed. That is the repo's first rule applied to the thing most likely to break
it, because a stored state is a number in a second place and the first time
somebody re-scores a dimension without re-deriving it the report will say two
things at once.
"""
import re

import refdata

_GRADES = refdata.load("evidence_grades")
_STATES = refdata.load("gate_states")
_WORDING = refdata.load("wording")

GRADES = tuple(_GRADES["grades"])                     # E0 .. E4
GRADE_ORDER = {g: i for i, g in enumerate(GRADES)}
STATES = tuple(_STATES["states"])
CNA_REASONS = tuple(_STATES["cna_reason_codes"])
REPOSITORY_CEILING = _GRADES["repository_ceiling"]["max_grade"]

# The binding rules of section 10.2, as a level ceiling per grade. EG-1 caps
# assertion and documentation at L2; EG-2 and EG-3 are the same rule read the
# other way -- L3 needs E3, L4 needs E4.
MAX_LEVEL_FOR_GRADE = {
    "E0": 5,   # E0 is a finding about absence, not a ceiling on a level
    "E1": 2,
    "E2": 2,
    "E3": 3,
    "E4": 5,
}

# EG-5. The language of failure is available once somebody has looked.
CONFIRMING_GRADES = ("E3", "E4")


def best_grade(score):
    """The highest grade among the evidence recorded for one dimension.

    A dimension's level is bound by its *best* evidence, not its worst: one
    tested item earns L4 even if five assertions sit next to it. The reverse
    reading would punish an assessor for writing down what they were told.
    """
    graded = [g for g in _grades_on(score) if g in GRADE_ORDER]
    if not graded:
        return None
    return max(graded, key=lambda g: GRADE_ORDER[g])


def _grades_on(score):
    one = score.get("evidence_grade")
    if one:
        return [one]
    return [item.get("grade") for item in score.get("evidence_items") or []]


def level_ceiling(score):
    """The highest level this score's evidence can support, or None if ungraded.

    None is not a pass. It means the question was never asked, and the
    consistency gate reports ungraded gate scores rather than the engine
    silently assuming the best case.
    """
    grade = best_grade(score)
    if grade is None:
        return None
    return MAX_LEVEL_FOR_GRADE[grade]


def grade_violation(score):
    """The binding rule this score breaks, as a sentence, or None."""
    ceiling = level_ceiling(score)
    level = score.get("level")
    if ceiling is None or level is None or level <= ceiling:
        return None
    grade = best_grade(score)
    return (
        "L%d recorded on %s evidence (%s). %s"
        % (level, grade, _GRADES["grades"][grade]["name"],
           _rule_for(grade)["why"]))


def _rule_for(grade):
    wanted = {"E0": "EG-1", "E1": "EG-1", "E2": "EG-1",
              "E3": "EG-3"}[grade]
    for rule in _GRADES["binding_rules"]:
        if rule["id"] == wanted:
            return rule
    raise KeyError(wanted)


def gate_state(score, dim_id, at_bar):
    """Which of the five states this dimension is in.

    `at_bar` is passed in rather than computed, because the bar depends on the
    engagement profile and this module has no business knowing about one.
    """
    if score.get("not_applicable_basis"):
        return "NA"
    if score.get("assessment_mode") == "Not assessed" or score.get("level") is None:
        return "CNA"
    if at_bar:
        return "PASS"
    if best_grade(score) in CONFIRMING_GRADES:
        return "FAIL_CONFIRMED"
    # Below the bar, and nobody looked hard enough to say the control is
    # deficient. EG-5: "we confirmed this is broken" and "we could not confirm
    # this is safe" are different claims, and only the first may be written in
    # the language of failure.
    return "FAIL_NOT_DEMONSTRATED"


def label(state):
    return _STATES["states"][state]["label"]


def is_failure(state):
    return _STATES["states"][state]["counts_as_failure"]


def is_assessed(state):
    return _STATES["states"][state]["counts_as_assessed"]


def blocks_ready(state):
    return _STATES["states"][state]["blocks_ready"]


def definition(state):
    return _STATES["states"][state]["definition"]


def summary(scores, at_bar_fn):
    """Count every gate by state. `at_bar_fn(dim_id)` answers the bar question."""
    out = {s: 0 for s in STATES}
    for dim_id, score in scores.items():
        if not score.get("gate"):
            continue
        out[gate_state(score, dim_id, at_bar_fn(dim_id))] += 1
    return out


# ----------------------------------------------------------------- wording ---
# The overclaim does not happen in the assessor's head. It happens between the
# assessor writing "could not confirm" and the artefact printing FAILED above
# it, and it happens in prose nobody re-reads because the numbers were checked.
# So the rule is enforced where the prose is, not where the judgement was.

# Read off the reference data rather than listed here, so the rule and the set
# it applies to cannot be edited apart. NA carries no wording_rule on purpose:
# "this gate does not apply" is a claim about scope and is fully defensible.
_HEDGED_STATES = tuple(
    s for s, spec in _STATES["states"].items()
    if spec.get("wording_rule") == "not_demonstrated")

_PROHIBITED = tuple(_WORDING["rules"]["not_demonstrated"]["must_not_contain"])
PREFERRED_OPENERS = tuple(_WORDING["rules"]["not_demonstrated"]["preferred_openers"])

# Word boundaries on both sides, so "failed" is caught and "failover" is not.
# The terms are matched case-insensitively because a heading shouts them.
_PROHIBITED_RE = re.compile(
    r"\b(%s)\b" % "|".join(re.escape(t) for t in _PROHIBITED), re.I)


def requires_hedged_wording(state):
    """True where the only thing established is a state of our knowledge."""
    return state in _HEDGED_STATES


def wording_violations(text):
    """Every prohibited term in one piece of prose, in the order they appear.

    Each of these words asserts a state of the world. Attached to a finding
    whose state is "could not confirm", each one is a claim the assessment did
    not make and cannot defend -- and a client who disproves one has been handed
    a reason to discount every other sentence in the report, including the ones
    that were right.
    """
    if not text:
        return []
    seen, out = set(), []
    for m in _PROHIBITED_RE.finditer(str(text)):
        term = m.group(1).lower()
        if term not in seen:
            seen.add(term)
            out.append(term)
    return out


def wording_review(score, state, findings=()):
    """Prohibited language written in the assessor's own voice, for one gate.

    Deliberately narrower than "every field". `evidence` and a finding's
    `description` are where the subject's own strings land -- an error message
    reading "auth failed", a control named `vulnerability-scan`, a log line -- and
    a rule that cannot tell a quotation from a claim gets switched off within a
    week. The claim is made in the note, the recommendation and the title, so
    that is what is held to the rule.
    """
    if not requires_hedged_wording(state):
        return []
    out = []
    for field in ("note", "recommendation"):
        for term in wording_violations(score.get(field)):
            out.append(("score.%s" % field, term))
    for finding in findings:
        for field in ("title", "note", "recommendation"):
            for term in wording_violations(finding.get(field)):
                out.append(("F-%s.%s" % (finding.get("finding_id"), field), term))
    return out
