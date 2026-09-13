"""The candid analysis: the same findings, said plainly.

One source, consumed by both the Word report and the HTML deck, so the blunt
version and the formal version can never drift apart. Everything asserted here
is carried by a numbered finding elsewhere in the report - this section adds
judgement and tone, never a new claim.

House style for this section, deliberately different from the rest of the
report and worth keeping if it is edited:

  * Say the thing. No hedging stacks, no "it is worth noting that".
  * Short sentences are fine. So are fragments, occasionally.
  * Give credit by name and specifically, or it reads as a formality.
  * Own the mistakes before someone else finds them.
  * No consultant vocabulary. If a word would not survive being said out loud
    across a table, it does not go in.

Counts are substituted at build time from the run record so this text cannot
quote a number the assessment has since moved.
"""

# Each block is (heading, [paragraph, ...]). Markers in {{BRACES}} are filled
# by the caller from the run record.
#
# The headings below are the eight the instrument expects. Keep, drop or add as
# the engagement needs - the count is not fixed, but every block must be laid
# out by DECK_FRAMES below.
BLOCKS = [
    ("What is genuinely good here.", [
        "Name the strongest thing in the solution and say why it is hard. "
        "Specific, not a compliment.",
    ]),

    ("What the delivery team said, and whether it was fair.", [
        "Quote the claim made about readiness, then say what it is fair "
        "measured against and what it is not.",
    ]),

    ("If we could only get one thing fixed.", [
        "The single upstream finding that most of the others run downstream "
        "of. Cite it as F-n.",
    ]),

    ("What this costs to put right.", [
        "The shape of the remaining work: {{N_BEFORE}} before go-live, "
        "{{N_AFTER}} after. Say which of it is ordinary and which is not.",
    ]),

    ("What we got wrong.", [
        "The assessment's own errors, named before anyone else finds them. "
        "Point at the corrections register.",
    ]),

    ("Where we would start on Monday.", [
        "The first week of work, in order, and what it unblocks.",
    ]),

    ("What we could not see.", [
        "The access that was not granted and which findings would move if it "
        "had been. Point at the assumptions register.",
    ]),

    ("What happens if nothing changes.", [
        "The consequence, stated once, without threat inflation.",
    ]),
]

LEDE = ("The rest of this report is written to be defensible. This part is "
        "written to be useful. Same evidence, said the way we would say it "
        "across a table.")

# How the deck lays the blocks out: one entry per frame, block indices into
# BLOCKS. The engine checks that these cover every block exactly once, so the
# frame count follows this list rather than being hard-coded.
#
# Pair long blocks with long blocks: the grid gives both cells in a row the same
# height, so mixing lengths leaves one card visibly half empty.
#
# "lede" is True to reuse LEDE above, a string to give this frame its own
# (written as HTML, so <b> and <em> are live), or False for no lede at all.
# Prefer one of the first two: a frame that opens with no explanation of what
# the reader is looking at is the single most common complaint about this deck.
DECK_FRAMES = [
    {"title": "Said plainly", "sub": "Same evidence, less armour",
     "lede": True, "blocks": [0, 1, 2, 3]},
    {"title": "What we got wrong, and where we would start",
     "sub": "Including about ourselves",
     "lede":
         "Two or three sentences. This frame is candid about the assessment "
         "rather than about the solution, so say that, and say why publishing "
         "your own withdrawn claims is what makes the rest checkable.",
     "blocks": [5, 6, 4, 7]},
]


def resolve(subs):
    """Return BLOCKS with {{MARKERS}} substituted, or raise if one is unknown."""
    out = []
    for head, paras in BLOCKS:
        done = []
        for p in paras:
            for k, v in subs.items():
                p = p.replace("{{%s}}" % k, str(v))
            if "{{" in p:
                raise SystemExit("candid: unresolved marker %r"
                                 % p[p.index("{{"):p.index("{{") + 40])
            done.append(p)
        out.append((head, done))
    return out


def markdown(subs):
    """The candid analysis as a report chapter."""
    parts = ["# Candid Analysis", "", LEDE, ""]
    for head, paras in resolve(subs):
        parts.append("## %s" % head)
        parts.append("")
        for p in paras:
            parts.append(p)
            parts.append("")
    return "\n".join(parts).rstrip() + "\n"
