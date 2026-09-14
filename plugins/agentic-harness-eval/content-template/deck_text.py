"""Authored prose for the deck.

Everything here is narrative. It is the deck's equivalent of narrative.md, and
the same rule applies: no number is written here that the run record could
compute instead. Where a sentence needs a count, it carries a printf
placeholder and the engine fills it.

  VERDICT                          the one human judgement, stated once
  EXEC_LEDE                        unpacks the verdict, over the summary
  EXEC_INSIGHT / EXEC_CREDIT       the executive summary's two columns
  CLUSTER_NOTE                     the bottleneck commentary, one per cluster
  LIMITS / METHOD                  the confidence and method frames
  FLOW / SEQUENCE                  the two drawn frames' surrounding prose
  RADAR_*                          the radar's side notes
  OWNER_NOTE                       why the action plan's Owner column reads as
                                   it does
  ASSUMPTIONS_* / DEPENDENCIES_*   the register frames' commentary
  DIFF / SECOND                    the second-assessment reconciliation
                                   (delete both to drop that frame)

Panels are (extra CSS class, eyebrow, prose). The class is '' for plain,
' tint' for the tinted panel, ' warn' for the red-edged one - note the leading
space.

Every name below is required. Where a frame is optional the engine says so.
"""

# The single human judgement in the whole instrument. engine/verify.py asserts
# it appears exactly once in the deck, so do not paraphrase it elsewhere.
VERDICT = ('One sentence. Is it ready, and if not, what has to be true first.')

# The lede over the executive summary. Authored, not derived: it unpacks
# VERDICT word by word, so a different verdict needs a different unpacking.
# Rendered as HTML, so <b> and <em> are live.
EXEC_LEDE = (
    'Two or three sentences. First what this frame contains, then what the '
    'verdict above actually means read word by word - the reader should not '
    'have to infer whether it is a statement about today or about the '
    'ceiling.')

# The executive summary's two columns. The first is what the evidence means,
# the second is what the delivery team got right. Both are required: a report
# that only carries the first is not read as fair.
# Why this review exists and what it is not. Required: the engine puts it
# first on the orientation frame. Say what the previous phase was FOR and
# whether it achieved that, before any finding is counted. A reader who
# thinks their work is being marked reads every number as an accusation,
# and defensiveness is the main reason a good backlog goes unused.
PURPOSE = (
    "STUB: what the previous phase was for, that it met that goal, and that "
    "this document is a starting backlog for the next one rather than a "
    "judgement on the last one.")

EXEC_INSIGHT = (
    'What the pattern of findings actually means, in three or four sentences. '
    'No new claims - every assertion here is a numbered finding elsewhere.')
EXEC_CREDIT = (
    'What is genuinely good, named specifically enough that the team can tell '
    'you read their work rather than scored it.')

# One note per cluster, keyed by the cluster ids in engine/gen_report.py
# CLUSTERS. All four keys are required.
CLUSTER_NOTE = {
    "foundation": 'Which dimension is the bottleneck in this cluster and why.',
    "governance": 'Which dimension is the bottleneck in this cluster and why.',
    "delivery": 'Which dimension is the bottleneck in this cluster and why.',
    "outcomes": 'Which dimension is the bottleneck in this cluster and why.',
}

# Limitations, verbatim. (heading, prose)
# Anything that would change a finding if it were not true belongs here, not in
# a footnote. Start with independence if the assessor delivered the solution.
LIMITS = [
    ("Independence",
     "Who built the solution, who reviewed it, and whether that makes this a "
     "self-review."),
    ("Access",
     "What could not be read, and what that means for the findings that "
     "depend on it."),
    ("Evidence type",
     "Artefacts, runtime, sessions - say which of the three this rests on."),
]

# The nine-step method, with what this engagement actually ran.
# (step, what it is, "yes" | "part" | "no", what happened on this run)
# The nine steps are the instrument and should not be renamed. The third and
# fourth cells are engagement-specific and are the honest part.
METHOD = [
    ("Discovery", "Areas of focus, the strategic destination, and which "
     "dimensions are assessed rather than advisory. Pin the version.",
     "part", "What actually happened on this run."),
    ("Automated collection", "Tooling runs against the granted access and "
     "emits the agent, tool, prompt, identity, memory, model and pipeline "
     "inventory.", "yes", "What actually happened on this run."),
    ("Artefact review", "Every supplied document read against the canvas.",
     "yes", "What actually happened on this run."),
    ("Runtime observation", "Watch the system do the thing.",
     "no", "What actually happened on this run."),
    ("Sessions", "Structured conversations with the delivery team.",
     "no", "What actually happened on this run."),
    ("Scoring", "Each dimension placed on the ladder against evidence.",
     "yes", "What actually happened on this run."),
    ("Finding write-up", "Description, note and recommendation per finding.",
     "yes", "What actually happened on this run."),
    ("Vocabulary sweep", "Every concept the canvas scores searched across "
     "every module, accounting for every hit.",
     "yes", "What actually happened on this run."),
    ("Review and sign-off", "Second reviewer on every gate finding.",
     "no", "What actually happened on this run."),
]

# The pipeline frame's prose. The diagram itself comes from
# diagram_data.STAGES / FEEDS / GAPS. Empty those and this is unused.
FLOW = {
    "title": 'How it works, and where it leaks',
    "eyebrow": 'Five stages \u00b7 the external feeds \u00b7 the gaps',
    "sub": 'The pipeline',
    "lede": 'One sentence establishing that every box was read out of the '
        'artefacts and every marker is a numbered finding.',
    "panels": [
        (' tint', 'ACROSS THE TOP',
         'What the external feeds have in common.'),
        ('', 'THE SHAPE OF IT',
         'What the diagram shows that a list of findings does not.'),
        (' warn', 'THE ONE TO FIX FIRST',
         'The gap the others run downstream of.'),
    ],
}

# The radar's side notes. RADAR_SHAPE takes the spoke count; RADAR_SPLIT takes
# the number at or above target and the number below it. Keep the placeholders.
RADAR_SHAPE = (
    'What the shape of the plot says, over %d spokes, that the individual '
    'levels do not.')
RADAR_SPLIT = (
    '%d dimensions are at or above the level required of them. %d are not. '
    'What that split means.')
RADAR_HINT = (
    'Hover any point for the dimension, its measured level and its required '
    'level.')

# Why the Owner column reads as it does. If the engagement has named owners,
# say so here instead - the column is populated from actions.OWNER_CELL.
OWNER_NOTE = (
    'Why the Owner column reads as it does, and whether that is itself a '
    'finding.')

# How many assumptions would move the verdict if they turned out wrong. A
# judgement about the register, so it is authored rather than counted.
ASSUMPTIONS_MOVERS = 1
ASSUMPTIONS_PANEL = (
    'The ones that matter most',
    'Which A-n rows would actually change the verdict, and how. Bold the ids '
    'with &lt;b&gt; tags - this string is inserted as HTML.')
DEPENDENCIES_PANEL = (
    'The concentration',
    'Whether the missing evidence is spread across the engagement or bunched '
    'behind one or two D-n rows.')

# Whether the deck publishes the review's own quality-assurance material: the
# corrections register (claims this review changed or withdrew) and the
# two-reviewer comparison. Both are honest and both are useful internally, and
# on a client-facing deck they are usually noise: the reader is being asked to
# act on findings, not to grade the reviewer.
#
# Setting this False drops exactly two frames. It removes NO evidence. Every
# finding, the verdict, the gate count, the confidence column, the
# access-not-granted statements and the "what we still cannot tell you" card
# all stay, because those describe the limits of the AUDIT rather than the
# performance of the auditor, and a reader needs them to weigh the result.
SHOW_SELF_REVIEW = True

# Where two independent reviews landed differently, published rather than
# reconciled silently. (what the second review found, where it lands, why)
#
# OPTIONAL. There was only one review on most engagements. Set DIFF = [] and
# the engine drops the whole second-assessment frame; SECOND is then unused.
DIFF = [
    ("What the other review found",
     "Adopted / Withdrawn \u2014 and in whose favour",
     "Why, in one or two sentences."),
]

SECOND = {
    "title": 'Two audits, one report',
    "eyebrow": 'The second assessment, merged',
    "sub": 'Same verdict, different evidence',
    "lede": 'One sentence on how the two reviews were run and when they were '
        'merged.',
    # Column headings for the DIFF table, with their widths. Three required.
    "heads": [('What the second review found', '30%'),
              ('Where it lands', '22%'),
              ('Why', '48%')],
    # Four (value, label) pairs. A value may be a number or a string.
    "stats": [(2, 'independent reviews'), ('0 MB', 'read here'),
              ('0 MB', 'read by the second review'),
              (1, 'verdict, reached twice')],
    "panels": [
        (' tint', 'Where they agree', 'What both reviews found.'),
        ('', 'Where they do not', 'What only one of them found, and why.'),
    ],
    "tail": 'Why every row is published rather than reconciled silently.',
}

# The order-of-events frame's prose. The diagram comes from diagram_data.SEQ.
# Empty SEQ and this is unused.
SEQUENCE = {
    "title": 'How this happened, in order',
    "eyebrow": 'No dates claimed',
    "sub": 'The sequence',
    "lede": 'One sentence on why the findings read differently as a sequence '
        'than as a list.',
    "panels": [
        (' warn', 'THE ONE THAT EXPLAINS THE REST',
         'The step that made the rest of it likely.'),
        ('', 'WHAT WE OWN',
         'The step that is the assessment\u2019s own, said first.'),
    ],
}

# The opener for each part of the deck, keyed by the engine's section name.
# Answer three questions for a reader arriving at a new part of a long
# document: what is this part, why is it here, and what should I do with it.
# The engine raises SystemExit if a section the build emits has no entry here.
#
# Keep the third line honest. Telling a skimming reader that a section is
# reference rather than reading is more useful than pretending every part is
# equally load-bearing for every audience.
SECTION_INTRO = {
    "Start": (
        "One line: what this part is.",
        "One or two sentences: what it contains and why it exists.",
        "One sentence: who should read it and what for."),
    "Instrument": (
        "One line: what this part is.",
        "One or two sentences: what it contains and why it exists.",
        "One sentence: who should read it and what for."),
    "Position": (
        "One line: what this part is.",
        "One or two sentences: what it contains and why it exists.",
        "One sentence: who should read it and what for."),
    "Candid": (
        "One line: what this part is.",
        "One or two sentences: what it contains and why it exists.",
        "One sentence: who should read it and what for."),
    "Clusters": (
        "One line: what this part is.",
        "One or two sentences: what it contains and why it exists.",
        "One sentence: who should read it and what for."),
    "Register": (
        "One line: what this part is.",
        "One or two sentences: what it contains and why it exists.",
        "One sentence: who should read it and what for."),
    "Plan": (
        "One line: what this part is.",
        "One or two sentences: what it contains and why it exists.",
        "One sentence: who should read it and what for."),
    "Limits": (
        "One line: what this part is.",
        "One or two sentences: what it contains and why it exists.",
        "One sentence: who should read it and what for."),
    "Method": (
        "One line: what this part is.",
        "One or two sentences: what it contains and why it exists.",
        "One sentence: who should read it and what for."),
}
