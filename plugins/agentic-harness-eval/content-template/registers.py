"""Assumptions, dependencies and corrections registers.

These three tables exist so that the confidence attached to every finding in
this report is auditable. An assessment performed on artefacts alone rests on
assumptions; naming them is the only way a reader can judge which findings
would survive being wrong. Each register row is deliberately actionable: an
assumption has a way to close it, a dependency has a party who can supply it.

Consumed by engine/gen_report.py through the {{ASSUMPTIONS}}, {{DEPENDENCIES}}
and {{CORRECTIONS}} markers, and by engine/gen_deck.py for the register frames.

Ids are the strings the prose cites, and engine/verify.py resolves every A-n
and D-n mentioned anywhere in either artefact back to a row here. Number them
zero-padded and never renumber a row once it has been cited.
"""

# id, assumption, why it had to be made, what changes if it is wrong,
# what it affects, how to close it
ASSUMPTIONS = [
    (
        "A-01",
        "The single sentence a reader has to accept.",
        "Why the assessment could not avoid assuming it.",
        "What the report would say instead if the assumption is false.",
        "Which findings or dimensions ride on it.",
        "The specific act that closes it.",
    ),
]

# id, dependency, party who can supply it, what it unblocks,
# risk if it is not supplied
#
# counts() reads the risk cell and treats a row whose risk text starts with
# "Critical" as a critical dependency, so keep that first word deliberate.
DEPENDENCIES = [
    (
        "D-01",
        "The artefact, access or answer that is missing.",
        "Client / delivery team",
        "What becomes assessable once it arrives.",
        "Critical. What stays unknown, and which assumption stays open, if it "
        "never arrives.",
    ),
]

# claim made earlier, what the measurement showed, where it now sits
#
# counts() treats a row whose middle cell starts with "Withdrawn" or "Refuted"
# as a withdrawal, which is the number the report quotes, so start those cells
# with one of those two words.
CORRECTIONS = [
    (
        "A claim this engagement made and later measured.",
        "Withdrawn. What the evidence actually showed.",
        "Which finding or dimension was re-issued as a result.",
    ),
]


def _row(cells):
    return "| " + " | ".join(cells) + " |"


def assumptions_table():
    out = [
        _row(["#", "Assumption", "Why it had to be made", "If it is wrong",
              "What it affects", "How to close it"]),
        _row(["---"] * 6),
    ]
    for a in ASSUMPTIONS:
        out.append(_row(list(a)))
    return "\n".join(out)


def dependencies_table():
    out = [
        _row(["#", "Dependency", "Party", "What it unblocks",
              "Risk if not supplied"]),
        _row(["---"] * 5),
    ]
    for d in DEPENDENCIES:
        out.append(_row(list(d)))
    return "\n".join(out)


def corrections_table():
    out = [
        _row(["Claim made earlier in this engagement", "What the measurement "
              "showed", "Where it now sits"]),
        _row(["---"] * 3),
    ]
    for c in CORRECTIONS:
        out.append(_row(list(c)))
    return "\n".join(out)


def counts():
    crit = sum(1 for d in DEPENDENCIES if d[4].startswith("Critical"))
    return {
        "N_ASSUMPTIONS": len(ASSUMPTIONS),
        "N_DEPENDENCIES": len(DEPENDENCIES),
        "N_DEPS_CRITICAL": crit,
        "N_CORRECTIONS": len(CORRECTIONS),
        "N_CORRECTIONS_WITHDRAWN": sum(
            1 for c in CORRECTIONS
            if c[1].startswith(("Withdrawn", "Refuted"))),
    }
