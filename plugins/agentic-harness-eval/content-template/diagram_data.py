"""Diagram data for this engagement.

The drawing code is engine/diagrams.py. This file is only the content it draws:
the pipeline stages, the external feeds, the control gaps, and the ordered
sequence of what happened. Every finding reference here must exist in the run
record - engine/verify.py checks.

  STAGES / FEEDS / GAPS + FLOW_ARIA   ->  the "how it works, and where it
                                          leaks" frame
  SEQ / SEQ_TONE + SEQ_ARIA           ->  the "how this happened, in order"
                                          frame

The x coordinates are the stage columns; a feed or a gap is aligned to the
stage it belongs to by sharing that stage's x. Leave a list empty and the
engine drops the frame that draws it.

Stage columns are 220px apart starting at 52. Five stages fit the frame
comfortably; the sequence frame sizes itself to len(SEQ).
"""

# x, tag, title, [(box title, box subtitle), ...]
# Two boxes per stage. The subtitle is where the uncomfortable detail goes.
STAGES = [
    (52, "Intake", "What arrives", [
        ("Component", "the detail that matters"),
        ("Component", "the detail that matters"),
    ]),
    (272, "Extraction", "What reads it", [
        ("Component", "the detail that matters"),
        ("Component", "the detail that matters"),
    ]),
    (492, "Orchestration", "What drives it", [
        ("Component", "the detail that matters"),
        ("Component", "the detail that matters"),
    ]),
    (712, "Assessment", "What decides", [
        ("Component", "the detail that matters"),
        ("Component", "the detail that matters"),
    ]),
    (932, "Decision", "What is recorded", [
        ("Component", "the detail that matters"),
        ("Component", "the detail that matters"),
    ]),
]

# x (matching the stage it feeds), source, what is unresolved about it (F-n)
FEEDS = [
    (272, "External source", "what was never decided about it (F-n)"),
]

# x (matching the stage it sits in), the gap, the evidence (F-n)
GAPS = [
    (52, "The control that is absent", "how we know (F-n)"),
]

# One sentence for a screen reader: the stages in order, then the feeds, then
# the gaps. No numbers the diagram does not draw.
FLOW_ARIA = (
    'The pipeline in five stages, with the external data sources feeding in '
    'and the control gaps marked against the stage each one sits in.')

# The order things happened in, not a schedule. Do not imply dates the evidence
# cannot carry.
# title, tone key, why, finding reference or None
SEQ = [
    ("What happened first", "own",
     "One sentence on what it was and why it mattered later", "F-n"),
    ("What was built", "ok",
     "The genuinely good work, named", None),
    ("What we missed", "bad",
     "The assessment's own gap, owned", "F-n"),
]

# The three tones, in the order the legend prints them. Keys are the tone keys
# used in SEQ; values are the legend labels.
SEQ_TONE = {"ok": "Went well", "own": "Never bought", "bad": "Ours to own"}

SEQ_ARIA = (
    'The steps in order, each marked as something that went well, something '
    'that was never bought, or something the assessment owns.')
