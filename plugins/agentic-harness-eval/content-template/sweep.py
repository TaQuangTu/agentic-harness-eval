"""The vocabulary sweep: findings the assessment's own method nearly missed.

Engagement-specific, and optional. An empty SWEEP list drops the frame, and
SWEEP_FRAME is then unused - which is the right state for an engagement that
did not run a second search, because claiming the frame without the work is
worse than not having it.

SWEEP rows are (finding reference, one-word tag, why). A row tagged
FAVOUR_TAG is rendered tinted rather than plain, because it is a correction in
the delivery team's favour rather than a further gap.
"""

# The tag that marks a row as a correction in the delivery team's favour. Must
# match the tag cell exactly.
FAVOUR_TAG = "In our favour"

SWEEP = [
    ("F-n", "Concept",
     "The canvas concept searched for, what the search found, and why the "
     "finding-first pass could not have reached it. Two sentences at most."),
    ("F-n", FAVOUR_TAG,
     "What this assessment claimed, what the sweep showed instead, and the "
     "word Withdrawn."),
]

# The frame around the cards. panels are (extra class, heading, prose).
SWEEP_FRAME = {
    "title": 'What a second search found',
    "eyebrow": 'Method accountability',
    "sub": 'How many findings, found last',
    "lede": 'One sentence on what prompted the second search.',
    # Four (value, label) pairs.
    "stats": [(0, 'hits'), (0, 'subsystems never read'),
              (0, 'documents never opened'), (0, 'dimension levels moved')],
    "panels": [
        ('', 'How the miss happened',
         'The structural reason the first pass could not have found these. Not '
          'an apology - a description of the method\u2019s blind spot.'),
        (' tint', 'The pass that should have run first',
         'The mechanical search that would have caught them, described well '
          'enough that the next engagement can run it.'),
        ('', 'What else the same test found',
         'Where else the sweep was pointed, including at the assessment\u2019s '
          'own document pack.'),
    ],
    "tail": (
        'Whether any dimension level or gate count moved as a result, and what '
        'the honest reading of that is.'),
}
