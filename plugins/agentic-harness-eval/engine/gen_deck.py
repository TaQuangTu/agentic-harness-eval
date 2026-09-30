"""Generate the Agentic Solution Health Check presentation deck.

Reads the run record and emits one self-contained HTML file into the output
directory. No score, level, count, severity or word of finding text is
transcribed by hand: every one is read from the run file at build time. The
cluster map, dimension display names, per-finding ACTION text and the
before-go-live / next-engagement split are imported from gen_report.py so the
deck and the Word report can never disagree with each other.

Everything engagement-specific comes from the content pack: brand.py for
naming and colour, deck_text.py and sweep.py for authored prose, registers.py
and candid.py for the registers and the candid analysis, diagram_data.py for
what the two drawn frames draw. Nothing about a particular client is written
here.

The run file is opened read-only. Nothing outside the output directory is
written.

Accuracy rules enforced here (from the instrument, not preference):
  * The verdict is stated once, on the executive summary frame, and nowhere else.
  * The dimensions are never averaged into a single number. The four cluster
    averages are reported separately and the lowest is named as the bottleneck.
  * Confidence is printed beside every level and every finding.
  * L4 is the bar. L5 is directional and is never presented as a target.
  * Finding text is emitted verbatim; the card truncates nothing that is not also
    reachable in the same card's expanded body.

Usage (Windows):
    set PYTHONIOENCODING=utf-8
    python engine/gen_deck.py --content content-x --run runs/x.json --out out
"""

import html

import canvas
import config
import deck_audit
import deck_theme
import diagrams
import outcomes

try:
    import gen_report as gen   # single source of the report's own logic
    import brand               # naming, colour, output file names
    import deck_text           # authored prose for the deck
    import diagram_data        # what the drawn frames draw
    import sweep               # the optional vocabulary-sweep frame
    import registers           # assumptions, dependencies, corrections
    import candid              # the candid analysis, shared verbatim
except Exception as exc:  # deliberately not swallowed
    raise SystemExit(
        "cannot import the engine's report side or the content pack: %r"
        % (exc,))

OUT = config.out_path(brand.DECK_BASENAME + ".html")

RUN = gen.RUN
SCORES = gen.SCORES              # {int dim_id: score dict}
FINDINGS = gen.FINDINGS          # {int finding_id: finding dict}
CLUSTERS = gen.CLUSTERS          # ordered: foundation, governance, delivery, outcomes
CLUSTER_DIMS = gen.CLUSTER_DIMS
DISPLAY = gen.DISPLAY            # report wording for each dimension name
ACTION = gen.ACTION              # one imperative per finding
DISCIPLINE = gen.DISCIPLINE      # which discipline does that work
COUNTS = gen.counts()
RCOUNTS = registers.counts()

# ---------------------------------------------------------------- integrity ---
# Fail loudly rather than render a deck that misstates the client's position.
#
# These three checks used to carry the canvas's shape as literals -- 23, 1..23,
# and the eight gate ids written out. They now assert the run record agrees
# with the canvas, which is the check that was actually wanted: a gate set that
# changes in the canvas should change here, and a run record that disagrees
# with the canvas should stop the build.
if sorted(SCORES) != sorted(canvas.DIMENSIONS):
    raise SystemExit(
        "run record scores %d dimensions, the canvas has %d: %r"
        % (len(SCORES), canvas.N_DIMENSIONS, sorted(SCORES)))
GATE_DIMS = sorted(d for d in SCORES if SCORES[d]["gate"])
if GATE_DIMS != list(canvas.GATE_IDS):
    raise SystemExit(
        "run record's gate set is not the canvas's: %r, canvas says %r"
        % (GATE_DIMS, list(canvas.GATE_IDS)))
UNASSESSED = sorted(d for d, s in SCORES.items() if s["level"] is None)
if UNASSESSED:
    raise SystemExit(
        "dimensions %s carry no level (Advisory or Not assessed), and this deck charts "
        "every dimension as a level -- a radar with a missing spoke reads as a low score, "
        "which is exactly the misreading the instrument forbids. Either finish assessing "
        "them, or build the report alone and state the coverage gap in the narrative. Do "
        "not fill the cells to make the build pass."
        % ", ".join("d%d" % d for d in UNASSESSED))
# The bar, per dimension, for this engagement. One definition, imported from
# canvas.py; the deck used to compare against `s["target_level"]` while the
# report compared against a literal 4.
TARGET = {d: gen.target(d) for d in SCORES}
AT_BAR = {d: gen.at_bar(d) for d in SCORES}
GATE_STATE = {d: gen.gate_state(d) for d in GATE_DIMS}
BAR = canvas.GATE_BAR
BAR_LABEL = canvas.bar_label(RUN)

for d, s in SCORES.items():
    if not 1 <= s["level"] <= 5 or not 1 <= TARGET[d] <= 5:
        raise SystemExit("dimension %d has an off-ladder level" % d)
    if TARGET[d] == 5:
        raise SystemExit(
            "dimension %d targets L5; L5 is directional and is never a target" % d)

# -------------------------------------------------------------------- brand ---
# Naming, colour and the severity ramp all come from the content pack. The
# token names in BRAND are a contract with deck_theme.py.
BRAND = brand.BRAND
SEV_INK = brand.SEV_INK
SEV_ORDER = ["Critical", "High", "Medium", "Low"]
CPLX_ORDER = ["Low", "Medium", "High", "Very High"]

# Where the work lands. The keys are the engine's contract with the content
# pack's DISCIPLINE dict; the labels are what a reader sees. These are
# deliberately about *skills and availability* rather than about components,
# because the question they answer is who is free to do the next phase.
# Governance earns its place as a discipline: a large share of what a health
# check raises is a document, a decision or a named owner, and hiding that
# inside a development backlog is how it never gets done.
DISCIPLINE_LABEL = {
    "OutSystems": "OutSystems development",
    "Agent": "Agentic / prompt engineering",
    "Platform": "Platform configuration",
    "Model": "Model selection & tuning",
    "Governance": "Governance & decisions",
    "Testing": "Test assets",
}

TITLE = brand.TITLE
SUBJECT = brand.SUBJECT
SUBJECT_SHORT = brand.SUBJECT_SHORT
CLIENT = brand.CLIENT
KICKER = brand.KICKER
FOOTMARK = brand.FOOTMARK
VENDOR = brand.VENDOR

# ------------------------------------------------------- authored constants ---
# The constants below are the instrument itself: the cluster map, the ladder,
# and the definitions of severity, complexity, status and confidence. They are
# the same on every engagement, which is why they are here and not in the
# content pack. Numbers are never quoted here; they are computed from the run
# file.

# Cluster identity: labels and causal roles from the approved explainer artefact.
CLUSTER_FULL = {
    "foundation": "Foundation",
    "governance": "Governance",
    "delivery": "Delivery",
    "outcomes": "Outcomes & Learning",
}
CLUSTER_ROLE = {
    "foundation": "Inputs",
    "governance": "Constraints",
    "delivery": "Execution",
    "outcomes": "Measurement",
}
CLUSTER_ARROW = {
    "foundation": "inputs \u2192",
    "governance": "constraints \u2192",
    "delivery": "execution \u2192",
    "outcomes": "measurement \u27f2",
}
CHAIN_LEDE = (
    "Twenty-three dimensions in four clusters that form a causal chain. Inputs feed "
    "constraints, constraints shape execution, execution produces the outcomes that "
    "feed the next iteration. A weak cluster caps the value of a strong one, so the "
    "weaker dimension is the bottleneck rather than the stronger one.")
GATE_DEF = (
    "A gate is a dimension where failure is either unrecoverable, meaning the action "
    "cannot be undone, or undetectable, meaning it cannot be proven afterwards. "
    "There are eight, and they are not the eight most likely to be wrong. They are "
    "the eight where being wrong is worst.")

# The maturity ladder, verbatim from the report's ladder table.
#
# This is the one instrument every score in the deck is produced by, so it is
# where assumed knowledge costs the most: a reader who does not follow the
# ladder cannot use any other frame. The wording was reviewed on exactly that
# basis and rewritten. "A rule, which is a hope" was clever and said nothing
# to somebody meeting the ladder for the first time; "Technical gate" and
# "Beyond the canvas" both named a concept this frame had not introduced.
# Every cell now answers a question printed above it, in words that assume no
# prior exposure to maturity models.
LADDER = [
    (1, "Absent or implicit",
     "There is no control. Somebody may intend it, but nothing says so. What "
     "happens depends on who is on shift that day.",
     "Nobody"),
    (2, "Stated",
     "It is written down \u2014 in a prompt, a design document or a wiki page. "
     "Nothing checks that it actually happens.",
     "Nobody. It is written down and left there"),
    (3, "Human enforced",
     "A named person checks it, either every time or on an agreed sample, and "
     "the check is recorded so it can be shown to someone later.",
     "A person, every time"),
    (4, "System enforced",
     "Built into the system itself, outside the AI model. If it breaks it "
     "stops the work rather than waving it through, it is tested, and it "
     "leaves its own evidence without anyone writing anything down.",
     "The system, automatically"),
    (5, "Self improving",
     "The system notices when it is drifting away from the standard and "
     "either corrects itself or proposes the correction for a person to "
     "approve.",
     "The system, and it improves itself"),
]
# Printed above the rungs so the four columns are not four unlabelled things.
LADDER_COLS = ("Level", "What we call it", "What it means in practice",
               "Who or what makes it happen")
LADDER_BAR = ("The bar. Level 4 on every one of the eight gating dimensions and no "
              "dimension below level 3. Level 5 is directional and is not a target.")
# "Gating dimension" is used on this frame before the frame that defines it,
# so it is defined here too. Both documents have to stand alone, and so does
# each frame within them.
LADDER_GATE = ("A gating dimension is one of the eight where falling short is not "
               "a quality problem to improve later \u2014 it is a reason not to go "
               "live. The other fifteen are scored the same way but do not stop "
               "a release on their own.")
# The ladder stays abstract until it is run on a sentence the reader
# recognises, which means a sentence about their own solution - so the worked
# example belongs to the content pack, not to the engine.
LADDER_WORKED = deck_text.LADDER_WORKED

# The verdict. The one human judgement in the deck, stated once on the
# executive summary frame and checked for in main().
VERDICT = deck_text.VERDICT

# Why the flat distribution is one characteristic and not N failures.
EXEC_INSIGHT = deck_text.EXEC_INSIGHT
EXEC_CREDIT = deck_text.EXEC_CREDIT
NO_AVERAGE = (
    "The twenty-three dimensions are not averaged into a single number, because "
    "averaging destroys the only useful signal, which is which dimension is the "
    "bottleneck. Cluster averages are given for comparison between clusters only.")

# Bottleneck commentary, verbatim per cluster.
CLUSTER_NOTE = deck_text.CLUSTER_NOTE

SEV_DEF = {
    "Critical": ("An action the solution can take today that is irreversible, or a "
                 "condition meaning an incident could not be reconstructed "
                 "afterwards. Client-facing or regulated exposure.",
                 "Immediately, and before go-live without exception"),
    "High": ("A control that exists only as instruction to the model rather than as "
             "enforcement, on a path with real-world side effects. Or a failure mode "
             "with no defined detection.", "As quickly as possible"),
    "Medium": ("A control that depends on a person remembering, or that works but "
               "does not scale with volume. Detection exists but is slow.",
               "When capacity is available"),
    "Low": ("Hygiene, consistency and documentation. No immediate exposure, but it "
            "compounds.", "Backlog"),
}
CPLX_DEF = {
    "Low": "Prompt or configuration change, with no retest beyond the affected path",
    "Medium": "Code change within one component, plus a regression run",
    "High": ("Change spanning components, or a new control to be built, or a "
             "client-side access or policy change"),
    "Very High": ("Architectural rework, or dependent on a client decision or "
                  "procurement outside %s's control" % VENDOR),
}
STATUS_DEF = {
    "Open": "Live finding, not yet addressed",
    "Closed": "Remediated during the engagement, evidenced by a recorded passing run",
    "Won't Fix": "Does not apply, or the exception is legitimate",
    "Accepted Risk": ("Applies, and the client accepts it. Requires a named "
                      "accepting individual, the reason and a review date."),
}
CONF_DEF = {
    "Confirmed": "The position was measured against an artefact in the bundle.",
    "Plausible": ("It rests on inference from what the artefacts do not contain, and "
                  "the access that would settle it was not granted. Provisional; "
                  "may move in either direction once access is granted."),
    "Not assessed": ("The access the dimension depends on was not granted, so no "
                     "position is taken."),
}

# Limitations, verbatim.
LIMITS = deck_text.LIMITS

# The nine-step method, with what this engagement actually ran.
METHOD = deck_text.METHOD

# ------------------------------------------------------------------ helpers ---
E = html.escape


def pct(n, d=5):
    """A level expressed as a share of the five-rung ladder."""
    return "%.4f%%" % (100.0 * float(n) / d)


def slug(text):
    keep = []
    for ch in text.lower():
        keep.append(ch if ch.isalnum() else "-")
    out = "".join(keep)
    while "--" in out:
        out = out.replace("--", "-")
    return out.strip("-")


_WORDS = ("no", "one", "two", "three", "four", "five", "six", "seven", "eight",
          "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
          "sixteen", "seventeen", "eighteen", "nineteen", "twenty",
          "twenty-one", "twenty-two", "twenty-three", "twenty-four",
          "twenty-five", "twenty-six", "twenty-seven", "twenty-eight",
          "twenty-nine", "thirty")


def w(n):
    """Small counts spelled out, so a derived sentence still reads as prose.

    The ledes below are generated from the run record, so every count in them
    is a variable. "8 of the 23 dimensions are gates" is correct and reads as
    machine output; "Eight of the twenty-three" reads as a sentence. Above
    thirty the digits are clearer anyway, so it falls back.
    """
    return _WORDS[n] if 0 <= n <= 30 else str(n)


def plural(n, word, suffix="s"):
    """"1 gate", "0 gates" - agreement for a count nothing guarantees is >1.

    Every count in this deck is read from the run record, so a caption written
    as "%d gates" is correct until the day a cluster has exactly one. It
    shipped as "1 gates" in the reference engagement's Governance caption.
    """
    return "%d %s" % (n, word if n == 1 else word + suffix)


def num(value, label=None, cls=""):
    """A count-up figure that already carries its final value, so it is correct
    with JavaScript disabled and in print."""
    inner = '<b class="fig" data-to="%s">%s</b>' % (E(str(value)), E(str(value)))
    if label:
        inner += "<span>%s</span>" % E(label)
    return '<div class="stat %s">%s</div>' % (cls, inner)


def conf_pill(confidence):
    return '<span class="pill conf c-%s" title="%s">%s</span>' % (
        slug(confidence), E(CONF_DEF.get(confidence, "")), E(confidence))


def sev_pill(sev):
    return '<span class="pill sev s-%s">%s</span>' % (slug(sev), E(sev))


def gate_badge(is_gate):
    if is_gate:
        return '<span class="pill gate" title="%s">GATE</span>' % E(GATE_DEF)
    return ""


def dim_findings(dim_id):
    out = [f for f in FINDINGS.values() if f["dimension_id"] == dim_id]
    return sorted(out, key=lambda f: (SEV_ORDER.index(f["severity"]),
                                      int(f["finding_id"])))


def cluster_avg(cluster):
    return float(COUNTS["AVG_" + cluster.upper()])


BOTTLENECK = min(CLUSTERS, key=lambda c: (cluster_avg(c), CLUSTERS.index(c)))
WORST_GATE = min(GATE_DIMS, key=lambda d: (SCORES[d]["level"], d))
BEFORE = gen.action_rows(True)
NEXT = gen.action_rows(False)
BEFORE_IDS = set(int(f["finding_id"]) for f in BEFORE)


def cluster_bottleneck_dim(cluster):
    return min(CLUSTER_DIMS[cluster], key=lambda d: (SCORES[d]["level"], d))


# ---------------------------------------------------------------------- css ---
# The stylesheet lives in deck_theme.py. gen_deck.py owns the numbers; the
# theme owns nothing but appearance, so a restyle cannot change a measurement.
CSS = deck_theme.css(BRAND, SEV_INK)



# ------------------------------------------------------------- hyperframes ---
# Each builder returns (section, title, body_html). Slide ids are derived from the
# title, so the URL hash of a hyperframe is stable across regenerations.


def s_cover():
    created = str(RUN.get("created_at", ""))[:10]
    stats = "".join([
        num(len(SCORES), "dimensions", "on-dark"),
        num(len(CLUSTERS), "clusters", "on-dark"),
        num(len(GATE_DIMS), "go-live gates", "on-dark"),
        num(len(FINDINGS), "findings raised", "on-dark"),
    ])
    # Flat children, not a wrapper: each one is a beat the opening hyperframe
    # can hand to the scroll separately.
    body = (
        '<p class="kick">%s</p>'
        '<h1>%s</h1>'
        '<p class="who">%s</p><p class="who">%s</p>'
        '<p class="meta">Assessed against the %s %s: %d dimensions, %d '
        'clusters, %d go-live gates, a five-level enforcement ladder.</p>'
        '<p class="meta">Run <code>%s</code> &middot; scored %s &middot; '
        '%s &middot; %s</p>'
        '<div class="stats">%s</div>'
        '<p class="hint">Scroll to read it in order &middot; <kbd>/</kbd> to find '
        'any dimension or finding by name &middot; <kbd>PgDn</kbd> / <kbd>PgUp</kbd> '
        'to step frame by frame when presenting &middot; every frame has its own '
        'link in the address bar, so a single frame can be shared.</p>'
        % (E(KICKER), E(TITLE), E(SUBJECT), E(CLIENT), E(VENDOR), E(TITLE),
           len(SCORES), len(CLUSTERS), len(GATE_DIMS),
           E(str(RUN.get("run_id", ""))), E(created),
           E(brand.VERSION_LABEL), E(brand.CONFIDENTIALITY), stats))
    return ("Start", "Cover", body, {"eyebrow": None, "plain": True})


def s_howto():
    conf_used = sorted(set(s["confidence"] for s in SCORES.values()))
    cards = [
        # First card, and deliberately not about the instrument. A reader who
        # thinks the previous phase is being marked reads every number below
        # as an accusation. The framing has to land before the first count.
        ("What this is for", deck_text.PURPOSE, "good"),
        ("Four clusters, one causal chain",
         "%s Inputs feed constraints, constraints shape execution, execution "
         "produces the outcomes that feed the next iteration." % (
             " &middot; ".join("<b>%s</b> (%s)" % (E(CLUSTER_FULL[c]),
                                                   E(CLUSTER_ROLE[c].lower()))
                               for c in CLUSTERS)), ""),
        ("Twenty-three dimensions, five levels",
         "Every dimension is scored L1 to L4 against written definitions, so two "
         "reviewers reach the same number. <b>L4 is the bar.</b> L5 is directional "
         "and is never a target.", "tint"),
        ("Eight gates", E(GATE_DEF), "warn"),
        ("Confidence is shown everywhere",
         "Each score and each finding carries the confidence of the dimension it "
         "sits on: %s. That column is part of the finding, not a caveat on it."
         % E(", ".join(conf_used)), ""),
        ("No single score",
         E(NO_AVERAGE), "tint"),
        ("How to move around",
         "This is one continuous scroll, so scrolling is the only navigation you "
         "need. The ticks on the left edge are the frames, grouped by section; "
         "the bar across the top is progress; the label top-left names the frame "
         "you are in. <kbd>/</kbd> searches every dimension and every finding by "
         "name, and <kbd>PgDn</kbd> / <kbd>PgUp</kbd> step frame by frame if you "
         "are presenting. The findings register is filterable and every finding "
         "expands to its full text.", ""),
    ]
    grid = "".join(
        '<div class="panel %s"><h4>%s</h4><p class="small">%s</p></div>'
        % (cls, E(head), text) for head, text, cls in cards)
    return ("Start", "How to read this deck",
            '<div class="grid g3">%s</div>' % grid,
            {"eyebrow": "Orientation",
             "sub": "The instrument, in one screen",
             "lede":
                 "This is a scroll, not a slide deck: there is nothing to "
                 "click through, and everything below is in one continuous "
                 "page. %s things are worth knowing before you start, because "
                 "each of them is a place where a reasonable assumption about "
                 "what the numbers mean would be wrong. <b>The one that "
                 "matters most is &lsquo;no single score&rsquo;: this "
                 "instrument deliberately never averages into one "
                 "number.</b>" % w(len(cards)).capitalize()})


def s_ladder():
    # Column headings, sharing --ladder-cols with the rungs so the two cannot
    # drift apart. Without them the fourth column is an unattributed answer.
    key = '<div class="rungkey">%s</div>' % "".join(
        '<span>%s</span>' % E(c) for c in LADDER_COLS)
    rows = []
    for lv, name, meaning, enforce in LADDER:
        cls = "rung"
        flag = ""
        # "The bar" and "Directional only" were labels for someone who already
        # knew what they referred to. The flags now say what they mean.
        if lv == 4:
            cls += " bar"
            flag = '<span class="flag">This is the bar we score against</span>'
        if lv == 5:
            cls += " dir"
            flag = '<span class="flag">Not asked for, not scored against</span>'
        rows.append(
            '<div class="%s" style="--w:%s"><i class="wash"></i>%s'
            '<div class="lv">L%d</div>'
            '<div class="nm">%s</div>'
            '<div class="ds">%s</div>'
            '<div class="en">%s</div></div>'
            % (cls, pct(lv), flag, lv, E(name), E(meaning), E(enforce)))
    # One control, three levels. The frequent misreading is that the levels
    # are five different controls rather than five answers about one, and no
    # amount of defining the levels separately fixes that - only walking one
    # sentence up the ladder does.
    worked = "".join(
        '<li><span class="wl">L%d</span><span>%s</span></li>' % (lv, E(t))
        for t, lv in LADDER_WORKED)
    body = (
        '<div class="panel"><p class="small"><b>The one question the ladder '
        'asks.</b> Not whether something is a good idea, and not whether it is '
        'written down well. Only this: <b>if someone tried to skip this step '
        'tomorrow, what would stop them?</b> A sentence in a document stops '
        'nobody. A person checking stops most things, for as long as that '
        'person is there and is looking. A check built into the system stops '
        'everyone, every time, and leaves a record that it did. Those three '
        'answers are levels 2, 3 and 4.</p></div>'
        + key + "".join(rows)
        + '<div class="worked"><p class="wh">The same control, at three '
          'different levels</p><ul>' + worked + '</ul></div>'
        + '<div class="panel warn"><p class="small"><b>%s</b> %s</p></div>'
        % (E(LADDER_BAR), E(LADDER_GATE)))
    return ("Instrument", "The enforcement ladder", body,
            {"eyebrow": "How a level is earned",
             "sub": "The same five levels for all %d dimensions" % len(SCORES),
             "lede": "Every dimension in this report is scored on one five-level "
                     "scale, and the scale measures a single thing: what actually "
                     "enforces the control. Not how well it is described \u2014 "
                     "what would stop it being skipped."})


def s_chain():
    cols = []
    for i, c in enumerate(CLUSTERS):
        items = []
        for d in CLUSTER_DIMS[c]:
            s = SCORES[d]
            items.append(
                '<li class="%s"><span class="n">%d</span>%s</li>'
                % ("gate" if s["gate"] else "", d, E(DISPLAY[d])))
        cols.append(
            '<div class="col" style="--d:%.2fs"><h4>%s</h4>'
            '<div class="role">%s</div><ol>%s</ol></div>'
            % (0.08 * i, E(CLUSTER_FULL[c]), E(CLUSTER_ROLE[c]), "".join(items)))
    arrows = "".join('<div>%s</div>' % E(CLUSTER_ARROW[c]) for c in CLUSTERS)
    return ("Instrument", "What is assessed",
            '<div class="chain">%s</div><div class="arrows">%s</div>'
            '<p class="small"><b>Dimensions in bold with a red number are gates.</b> '
            '%s</p>' % ("".join(cols), arrows, E(GATE_DEF)),
            {"eyebrow": "%d dimensions \u00b7 %d clusters \u00b7 %d gates"
                        % (len(SCORES), len(CLUSTERS), len(GATE_DIMS)),
             "sub": "The canvas", "lede": E(CHAIN_LEDE)})


def s_exec():
    n_gate = len(GATE_DIMS)
    basis = (
        "%d of the %d gating dimensions are at %s, and the lowest-scoring "
        "gate, %s, sits at level %d."
        % (COUNTS["N_GATES_AT_BAR"], n_gate, BAR_LABEL, DISPLAY[WORST_GATE],
           SCORES[WORST_GATE]["level"]))
    stats = "".join([
        num("%d of %d" % (COUNTS["N_GATES_AT_BAR"], n_gate),
            "gates at " + BAR_LABEL, "alarm"),
        num(COUNTS["N_BELOW_L3"], "dimensions below L3"),
        num(len(FINDINGS), "findings"),
        num(COUNTS["N_CRITICAL"], "Critical", "alarm"),
        num(COUNTS["N_HIGH"], "High"),
        num(len(BEFORE), "before go-live"),
    ])
    caps = ", ".join(
        "%s %s" % (E(CLUSTER_FULL[c]), COUNTS["AVG_" + c.upper()])
        for c in CLUSTERS)
    split_para = (
        "The work divides cleanly. The before go-live list is %d items \u2014 the "
        "%d findings on gating dimensions plus the %d Criticals outside them \u2014 "
        "of which %d are configuration or code changes within a single component "
        "and %d either span components or turn on a client-side access or policy "
        "decision. The remaining %d items form the next engagement backlog, "
        "sequenced by which dimension is capping the others rather than by ease."
        % (len(BEFORE), COUNTS["N_GATE_FINDINGS"], COUNTS["N_NONGATE_CRITICAL"],
           COUNTS["N_BEFORE_SIMPLE"], COUNTS["N_BEFORE_COMPLEX"], len(NEXT)))
    body = (
        '<div class="panel warn"><p class="tiny" style="margin:0 0 .2rem">'
        'VERDICT</p><h3 style="font-size:1.6rem;color:var(--red)">%s</h3>'
        '<p class="small" style="margin-top:.4rem">%s</p></div>'
        '<div class="row" style="gap:2.2rem;margin:1.2rem 0 1.4rem">%s</div>'
        '<div class="grid g2"><div><p class="small">%s</p></div>'
        '<div><p class="small">%s</p>'
        '<p class="small"><b>Cluster averages, reported separately:</b> %s. '
        'The bottleneck cluster is <b>%s</b>, and within it the bottleneck '
        'dimension is <b>%s</b> at level %d. %s</p></div></div>'
        '<div class="panel tint"><p class="small">%s</p></div>'
        % (E(VERDICT), E(basis), stats, E(EXEC_INSIGHT), E(EXEC_CREDIT), caps,
           E(CLUSTER_FULL[BOTTLENECK]),
           E(DISPLAY[cluster_bottleneck_dim(BOTTLENECK)]),
           SCORES[cluster_bottleneck_dim(BOTTLENECK)]["level"], E(NO_AVERAGE),
           E(split_para)))
    return ("Position", "Executive summary", body,
            {"eyebrow": "%s \u00b7 %s" % (SUBJECT, CLIENT),
             "sub": "Stated once, here",
             "lede": deck_text.EXEC_LEDE})


def s_flow():
    """The pipeline drawn, with the control gaps sitting where they are."""
    if not diagram_data.STAGES:
        return None
    spec = deck_text.FLOW
    panels = "".join(
        '<div class="panel%s"><p class="tiny">%s</p>'
        '<p class="small">%s</p></div>' % (cls, label, text)
        for cls, label, text in spec["panels"])
    body = (
        '<div class="flowscroll">%s</div>'
        '<div class="grid g3" style="margin-top:1rem">%s</div>'
        % (diagrams.flow(diagram_data.STAGES, diagram_data.FEEDS,
                         diagram_data.GAPS, diagram_data.FLOW_ARIA), panels))
    return ("Position", spec["title"], body,
            {"eyebrow": spec["eyebrow"], "sub": spec["sub"],
             "lede": spec["lede"]})


def s_radar():
    """Measured against required, all 23 dimensions in one shape."""
    below = sum(1 for d in SCORES
                if not AT_BAR[d])
    at = len(SCORES) - below
    body = (
        '<div class="radarwrap">%s'
        '<div class="radarside">'
        '<div class="rkey">'
        '<div><i class="k-need"></i>Required level (the dashed outer shape)</div>'
        '<div><i class="k-now"></i>Measured level (the solid inner shape)</div>'
        '<div><i class="k-bar"></i>Level 4, the go-live bar</div>'
        '<div><i class="k-gate"></i>One of the eight gating dimensions</div>'
        '</div>'
        '<p class="small">%s</p>'
        '<p class="small">%s</p>'
        '<p class="tiny">%s</p>'
        '</div></div>'
        % (diagrams.radar(SCORES, DISPLAY, set(GATE_DIMS), TARGET, BAR),
           deck_text.RADAR_SHAPE % len(SCORES),
           deck_text.RADAR_SPLIT % (at, below), deck_text.RADAR_HINT))
    return ("Position", "Measured against required", body,
            {"eyebrow": "%d dimensions \u00b7 one shape" % len(SCORES),
             "sub": "The maturity radar",
             "lede": "Twenty-three spokes, one per dimension. How far out the "
                     "point sits is the level the assessment measured. The "
                     "dashed outline is the level the dimension has to reach."})


def s_gates():
    tiles = []
    for i, d in enumerate(GATE_DIMS):
        s = SCORES[d]
        at_bar = AT_BAR[d]
        tiles.append(
            '<div class="gt %s" style="--d:%.2fs">'
            '<div class="gnum">GATE &middot; DIMENSION %d</div>'
            '<div class="gname">%s</div>'
            '<div class="glv"><b>L%d</b> <span class="tiny">now</span> '
            '&nbsp;/&nbsp; <b>L%d</b> <span class="tiny">required</span></div>'
            '<div class="gres">%s</div>'
            '<div class="gfoot">%s<span class="pill">%d finding%s</span></div>'
            '</div>'
            % ("pass" if at_bar else "fail", 0.09 * i, d, E(DISPLAY[d]),
               s["level"], TARGET[d],
               ("AT L%d" % TARGET[d]) if at_bar
               else outcomes.label(GATE_STATE[d]).upper(),
               conf_pill(s["confidence"]), len(dim_findings(d)),
               "" if len(dim_findings(d)) == 1 else "s"))
    at = COUNTS["N_GATES_AT_BAR"]
    n_met = at
    n_prov = sum(1 for d in GATE_DIMS if SCORES[d]["confidence"] == "Plausible")
    return ("Position", "The %s gates" % w(len(GATE_DIMS)), (
        '<div class="row" style="gap:2.2rem;margin-bottom:.4rem">%s</div>'
        '<div class="gates">%s</div>'
        '<p class="small">%s All %s must reach %s before go-live regardless of '
        'how the other %d dimensions score.</p>'
        % ("".join([num("%d of %d" % (at, len(GATE_DIMS)),
                        "at " + BAR_LABEL, "alarm"),
                    num(len(GATE_DIMS) - at, "below the bar"),
                    num(COUNTS["N_GATE_FINDINGS"], "findings on gates"),
                    num(n_prov, "provisional, access not granted")]),
           "".join(tiles), E(GATE_DEF), w(len(GATE_DIMS)), BAR_LABEL,
           len(SCORES) - len(GATE_DIMS))),
        {"eyebrow": "Pass / fail against " + BAR_LABEL,
         "sub": "The go-live gate strip",
         "lede":
             "%s of the %s dimensions are gates. A gate is not simply an "
             "important dimension - it is one where a failure is either "
             "<b>unrecoverable</b> or <b>undetectable</b>, so no amount of "
             "strength elsewhere compensates for it. Each tile below shows "
             "one gate: where it sits now, where it has to be, and how many "
             "findings are open against it. <b>Red means the gate is not "
             "met.</b> The two figures worth pausing on are the first and "
             "the last: %s of the %s are met, and %s could not be fully "
             "verified because access was not granted - so those could be "
             "worse than shown, not better."
             % (w(len(GATE_DIMS)).capitalize(), w(len(SCORES)),
                # w(0) is "no", which is right in "no findings" and wrong in
                # "no of the eight are met".
                "none" if not n_met else w(n_met),
                w(len(GATE_DIMS)), w(n_prov))})


def s_scorecard():
    groups = []
    for c in CLUSTERS:
        rows = []
        for d in CLUSTER_DIMS[c]:
            s = SCORES[d]
            lv, tg = s["level"], TARGET[d]
            gap = max(0, tg - lv)
            fcount = len(dim_findings(d))
            meta = gate_badge(s["gate"]) + conf_pill(s["confidence"])
            if fcount:
                meta += '<span class="pill">%d finding%s</span>' % (
                    fcount, "" if fcount == 1 else "s")
            detail = (
                '<div class="dimbody">'
                '<h5>Evidence</h5><p>%s</p>'
                '<h5>What it means</h5><p>%s</p>'
                '<h5>%s recommendation</h5><p>%s</p>'
                '<p class="tiny" style="margin-top:.6rem">Confidence %s. %s</p>'
                '</div>'
                % (E(s.get("evidence", "")), E(s.get("note", "")),
                   E(VENDOR), E(s.get("recommendation", "")),
                   E(s["confidence"]),
                   E(CONF_DEF.get(s["confidence"], ""))))
            rows.append(
                '<details class="dim%s" id="d%02d">'
                '<summary><div class="dnum">%d</div>'
                '<div class="dcell"><div class="dname">%s</div>'
                '<div class="dmeta">%s</div></div>'
                '<div class="track" style="--now:%s;--gap:%s;--tgt:%s">'
                '<div class="ticks"><i></i><i></i><i></i><i></i><i></i></div>'
                '<div class="fill"></div><div class="gap"></div>'
                '<div class="mark"></div>'
                '<div class="lvtext">L1 &nbsp; L2 &nbsp; L3 &nbsp; L4 &nbsp; L5</div>'
                '</div>'
                '<div class="delta"><b>L%d</b> &rarr; <b>L%d</b>'
                '<em>%s</em></div></summary>%s</details>'
                % (" is-gate" if s["gate"] else "", d, d, E(DISPLAY[d]), meta,
                   pct(lv), pct(gap), pct(tg), lv, tg,
                   "at target" if gap == 0 else
                   E("gap %d level%s" % (gap, "" if gap == 1 else "s")),
                   detail))
        groups.append(
            '<div class="cgroup"><h4><b>%s</b> &middot; %s &middot; average %s'
            '</h4>%s</div>'
            % (E(CLUSTER_FULL[c]), E(CLUSTER_ROLE[c].lower()),
               COUNTS["AVG_" + c.upper()], "".join(rows)))
    legend = (
        '<div class="legend"><span><i class="k-now"></i>assessed level</span>'
        '<span><i class="k-gap"></i>the gap to target \u2014 this is the subject'
        '</span><span><i class="k-mark"></i>target</span>'
        '<span>each row expands to its evidence, meaning and recommendation</span>'
        '</div>')
    return ("Position", "The scorecard", legend + "".join(groups),
            {"eyebrow": "%d dimensions, current level against target"
                        % len(SCORES),
             "sub": "The gap is the subject",
             "lede": "No dimension is shown without its confidence. %s" % E(
                 NO_AVERAGE)})


def s_clusters():
    bars, names = [], []
    cap = cluster_avg(BOTTLENECK)
    for i, c in enumerate(CLUSTERS):
        avg = cluster_avg(c)
        low = c == BOTTLENECK
        # Both labels are siblings of the bar, never children of it. The bar
        # is a box that grows from 0 to its final height over a second, so
        # anything inside it sits wherever the animation has got to rather
        # than where it belongs. The value label used to ride the bar's top
        # edge, which put it at the foot of the column for the first frames
        # and dropped it onto the role label - 44x12px of overlapping text at
        # every viewport width from 768 up. The CSS places both against the
        # column, the value at --h from its floor, so the markup must keep
        # them out of the bar for that to be possible.
        bars.append(
            '<div class="cb%s" style="--h:%s;--d:%.2fs">'
            '<div class="val">%s</div><div class="bar"></div>'
            '<div class="role">%s</div></div>'
            % (" low" if low else "", pct(avg), 0.12 * i,
               COUNTS["AVG_" + c.upper()], E(CLUSTER_ROLE[c])))
        # "1 gates" shipped in a cluster caption. Every count on this line
        # is derived from the run record, so any of them can land on one.
        n_g = sum(1 for d in CLUSTER_DIMS[c] if SCORES[d]["gate"])
        names.append(
            '<div><h4>%s</h4><div class="tiny">%s &middot; %s '
            '&middot; %s &middot; %s</div>'
            '<div class="tiny" style="margin-top:.2rem">bottleneck: <b>%s</b> '
            'at L%d</div>%s</div>'
            % (E(CLUSTER_FULL[c]), E(CLUSTER_ARROW[c]),
               plural(len(CLUSTER_DIMS[c]), "dimension"),
               plural(n_g, "gate"),
               plural(COUNTS["N_" + c.upper()], "finding"),
               E(DISPLAY[cluster_bottleneck_dim(c)]),
               SCORES[cluster_bottleneck_dim(c)]["level"],
               '<div class="pill" style="margin-top:.35rem;background:var(--red);'
               'color:#fff;border-color:var(--red)">CAPS THE CHAIN</div>'
               if low else ""))
    return ("Position", "The causal chain", (
        '<div class="cplot">%s<div class="capline" style="--cap:%s">'
        '<span>capped at %s by %s</span></div></div>'
        '<div class="cnames">%s</div>'
        '<div class="panel tint"><p class="small">%s</p></div>'
        % ("".join(bars), pct(cap), COUNTS["AVG_" + BOTTLENECK.upper()],
           E(CLUSTER_FULL[BOTTLENECK]), "".join(names), E(NO_AVERAGE))),
        {"eyebrow": "Four averages, never one number",
         "sub": "A weak cluster caps a strong one",
         # Not CHAIN_LEDE. That text explains what the chain *is* and belongs
         # on the instrument frame. By the time the reader reaches this one
         # they know the model; what they do not know is where this solution's
         # own chain breaks, so this lede reads the result off the chart.
         "lede":
             "Four bars, one per cluster, each the average of its own "
             "dimensions. Read them left to right as the chain runs: "
             "%s inputs, %s constraints, %s execution, %s measurement. "
             "The dashed line is the cap. <b>%s is the lowest at %s, so it "
             "sets the ceiling</b> \u2014 the clusters after it cannot deliver "
             "more assurance than it lets through, which is why a strong "
             "score downstream does not rescue a weak one upstream. Inside "
             "%s the dimension pulling hardest is <b>%s</b>, at L%d."
             % (COUNTS["AVG_FOUNDATION"], COUNTS["AVG_GOVERNANCE"],
                COUNTS["AVG_DELIVERY"], COUNTS["AVG_OUTCOMES"],
                E(CLUSTER_FULL[BOTTLENECK]),
                COUNTS["AVG_" + BOTTLENECK.upper()],
                E(CLUSTER_FULL[BOTTLENECK]),
                E(DISPLAY[cluster_bottleneck_dim(BOTTLENECK)]),
                SCORES[cluster_bottleneck_dim(BOTTLENECK)]["level"])})


def s_severity():
    top = max(COUNTS["N_" + s.upper()] for s in SEV_ORDER) or 1
    bars, names = [], []
    for i, s in enumerate(SEV_ORDER):
        n = COUNTS["N_" + s.upper()]
        bars.append(
            '<div class="sb" style="--h:%s;--d:%.2fs">'
            '<div class="v">%d</div><i style="background:%s"></i></div>'
            % (pct(n, top), 0.1 * i, n, SEV_INK[s]))
        names.append('<div><b>%s</b><span class="tiny">%s</span></div>'
                     % (E(s), E(SEV_DEF[s][1])))
    head = "".join('<th class="n">%s</th>' % E(s) for s in SEV_ORDER)
    rows = []
    for c in CLUSTERS:
        cells = "".join(
            '<td class="n">%d</td>' % COUNTS["N_%s_%s" % (c.upper(), s.upper())]
            for s in SEV_ORDER)
        rows.append(
            '<tr class="%s"><td><b>%s</b> <span class="tiny">%s</span></td>%s'
            '<td class="n"><b>%d</b></td><td class="n">%s</td></tr>'
            % ("hi" if c == BOTTLENECK else "", E(CLUSTER_FULL[c]),
               E(CLUSTER_ROLE[c].lower()), cells, COUNTS["N_" + c.upper()],
               COUNTS["AVG_" + c.upper()]))
    gate_sev = "".join(
        '<td class="n">%d</td>' % sum(
            1 for f in FINDINGS.values() if f["gate"] and f["severity"] == s)
        for s in SEV_ORDER)
    rows.append(
        '<tr><td><b>of which on a gating dimension</b></td>%s'
        '<td class="n"><b>%d</b></td><td class="n">\u2014</td></tr>'
        % (gate_sev, COUNTS["N_GATE_FINDINGS"]))
    return ("Position", "Severity distribution", (
        '<div class="sevplot">%s</div><div class="sevnames">%s</div>'
        '<table class="matrix"><thead><tr><th>Cluster</th>%s'
        '<th class="n">All</th><th class="n">Average</th></tr></thead>'
        '<tbody>%s</tbody></table>'
        '<p class="tiny">Severity answers one question: can the action be undone, '
        'and would anyone find out. Complexity is scored separately. No severity in '
        'this deck has been softened from the register.</p>'
        % ("".join(bars), "".join(names), head, "".join(rows))),
        {"eyebrow": "%d findings" % len(FINDINGS),
         "sub": "By severity and by cluster",
         "lede":
             "How the %d findings distribute - first by how bad each one is, "
             "then by which part of the system it lands in. <b>Read the "
             "shape, not the total.</b> A long tail of Medium findings is "
             "ordinary; %d Critical and %d High concentrated in one cluster "
             "is not, and the table underneath shows which cluster that is. "
             "Severity here answers exactly one question: can the action be "
             "undone, and would anyone find out."
             % (len(FINDINGS), COUNTS["N_CRITICAL"], COUNTS["N_HIGH"])})


def s_impact():
    """Severity against complexity, and where the work actually lands.

    Severity alone ranks a backlog but does not let anyone plan one. The two
    questions a delivery lead asks next are "what do I get for the least
    work" and "who does it", and neither is answerable from a severity
    count. This frame answers both on one screen.

    Nothing here is a new judgement. Severity and complexity are already on
    every finding; DISCIPLINE is the only added field, and it is a routing
    label rather than an assessment.
    """
    cell = {}
    for f in FINDINGS.values():
        cell.setdefault((f["severity"], f["complexity"]), []).append(f)

    head = "".join('<th class="n">%s effort</th>' % E(c) for c in CPLX_ORDER)
    rows = []
    for s in SEV_ORDER:
        tds = []
        for c in CPLX_ORDER:
            got = cell.get((s, c), [])
            # The top-left corner is the whole point of the grid: high
            # severity for low effort. Mark it rather than leaving the
            # reader to find it.
            win = got and s in ("Critical", "High") and c == "Low"
            tds.append('<td class="n%s">%s</td>'
                       % (" win" if win else "",
                          ("<b>%d</b>" % len(got)) if got
                          else '<span class="tiny">&middot;</span>'))
        rows.append('<tr><td>%s</td>%s<td class="n"><b>%d</b></td></tr>'
                    % (sev_pill(s), "".join(tds),
                       COUNTS["N_" + s.upper()]))
    totals = "".join('<td class="n"><b>%d</b></td>'
                     % sum(1 for f in FINDINGS.values()
                           if f["complexity"] == c) for c in CPLX_ORDER)
    rows.append('<tr><td><b>All</b></td>%s<td class="n"><b>%d</b></td></tr>'
                % (totals, len(FINDINGS)))

    quick = [f for f in FINDINGS.values()
             if f["severity"] in ("Critical", "High")
             and f["complexity"] == "Low"]
    quick_list = "".join(
        '<li style="margin:.34rem 0"><b>F-%s</b> %s '
        '<span class="tiny">%s</span></li>'
        % (E(str(f["finding_id"])), E(ACTION[int(f["finding_id"])]),
           E(DISCIPLINE_LABEL[DISCIPLINE[int(f["finding_id"])]]))
        for f in sorted(quick, key=lambda f: SEV_ORDER.index(f["severity"])))

    # Where the effort lands. This is the staffing question, and it is the
    # one thing a severity-ordered backlog cannot answer at all.
    dcount = {}
    for f in FINDINGS.values():
        k = DISCIPLINE[int(f["finding_id"])]
        dcount[k] = dcount.get(k, 0) + 1
    # default=1, because a run with no findings is a result, not a crash. An
    # empty max() took the whole build down on exactly the outcome this
    # instrument most needs to be able to report: we looked and found nothing.
    dtop = max(dcount.values(), default=1) or 1
    dbars = "".join(
        '<div class="dbar"><div class="dl">%s</div>'
        '<div class="dt"><i style="width:%s"></i></div>'
        '<div class="dn"><b>%d</b> <span class="tiny">%d crit/high</span>'
        '</div></div>'
        % (E(DISCIPLINE_LABEL[k]), pct(dcount[k], dtop), dcount[k],
           sum(1 for f in FINDINGS.values()
               if DISCIPLINE[int(f["finding_id"])] == k
               and f["severity"] in ("Critical", "High")))
        for k in sorted(dcount, key=lambda k: -dcount[k]))

    return ("Position", "Impact against effort", (
        '<table class="matrix"><thead><tr><th>Severity</th>%s'
        '<th class="n">All</th></tr></thead><tbody>%s</tbody></table>'
        '<div class="grid g2" style="margin-top:1.4rem">'
        '<div class="panel good"><h4>Start here &mdash; %d high-severity, '
        'low-effort items</h4><ul style="list-style:none;padding:0;margin:.4rem 0 0">%s</ul></div>'
        '<div class="panel"><h4>Where the effort lands</h4>%s'
        '<p class="tiny">One discipline per finding, chosen by where the '
        'bulk of the work sits rather than where the symptom shows. A '
        'finding routed to Governance produces a document, a decision or a '
        'named owner rather than a code change.</p></div></div>'
        % (head, "".join(rows), len(quick), quick_list, dbars)),
        {"eyebrow": "%d findings" % len(FINDINGS),
         "sub": "Severity, complexity, and the discipline that does the work",
         "lede":
             "Severity ranks a backlog; it does not let anyone plan one. "
             "This is the same %d findings cut by the two questions that "
             "come next. <b>The top-right of the grid is where to start: "
             "%d findings are Critical or High and cost the least to fix.</b> "
             "Underneath, the same set split by who does the work, because "
             "%d items is not a plan until you know how much of it is "
             "OutSystems development and how much is not."
             % (len(FINDINGS), len(quick), len(FINDINGS))})


def s_cluster(c):
    rows = []
    for d in CLUSTER_DIMS[c]:
        s = SCORES[d]
        gap = max(0, TARGET[d] - s["level"])
        rows.append(
            '<tr class="%s"><td><b>%d</b></td><td>%s</td>'
            '<td class="n">L%d</td><td class="n">L%d</td><td class="n">%s</td>'
            '<td>%s</td><td>%s</td><td class="n">%d</td></tr>'
            % ("hi" if d == cluster_bottleneck_dim(c) else "", d, E(DISPLAY[d]),
               s["level"], TARGET[d],
               "\u2014" if gap == 0 else "+%d" % gap,
               "Gate" if s["gate"] else "\u2014", conf_pill(s["confidence"]),
               len(dim_findings(d))))
    fs = gen.cluster_findings(c)
    items = []
    for f in sorted(fs, key=lambda f: (SEV_ORDER.index(f["severity"]),
                                       f["dimension_id"], int(f["finding_id"]))):
        items.append(
            '<li style="padding:.3rem 0;border-top:1px solid var(--line);'
            'display:flex;gap:.5rem;align-items:baseline">%s'
            '<a href="#the-findings-register" data-jump="%s">%s</a>'
            '<span class="tiny">%s%s</span></li>'
            % (sev_pill(f["severity"]), E(str(f["finding_id"])), E(f["title"]),
               E(DISPLAY[f["dimension_id"]]),
               " \u00b7 gate" if f["gate"] else ""))
    sev_line = " &middot; ".join(
        "%d %s" % (COUNTS["N_%s_%s" % (c.upper(), s.upper())], E(s))
        for s in SEV_ORDER if COUNTS["N_%s_%s" % (c.upper(), s.upper())])
    stats = "".join([
        num(COUNTS["AVG_" + c.upper()], "cluster average"),
        num(COUNTS["N_" + c.upper()], "findings"),
        num(sum(1 for d in CLUSTER_DIMS[c] if SCORES[d]["gate"]), "gates"),
        num(sum(1 for d in CLUSTER_DIMS[c]
                if SCORES[d]["confidence"] == "Plausible"), "provisional"),
    ])
    body = (
        '<div class="row" style="gap:2.2rem;margin-bottom:.6rem">%s</div>'
        '<table class="matrix"><thead><tr><th>#</th><th>Dimension</th>'
        '<th class="n">Level</th><th class="n">Target</th><th class="n">Gap</th>'
        '<th>Gate</th><th>Confidence</th><th class="n">Findings</th></tr></thead>'
        '<tbody>%s</tbody></table>'
        '<div class="panel%s"><p class="small">%s</p></div>'
        '<h4 style="margin-top:1.2rem;font-size:.95rem">Findings in this cluster '
        '<span class="tiny">%s \u2014 full text in the register</span></h4>'
        '<ul style="list-style:none;padding:0;margin:.4rem 0 0">%s</ul>'
        % (stats, "".join(rows),
           " warn" if c == BOTTLENECK else " tint", E(CLUSTER_NOTE[c]),
           sev_line, "".join(items)))
    n_gate = sum(1 for d in CLUSTER_DIMS[c] if SCORES[d]["gate"])
    n_dim = len(CLUSTER_DIMS[c])
    n_under = sum(1 for d in CLUSTER_DIMS[c]
                  if not AT_BAR[d])
    n_find = sum(1 for f in FINDINGS.values()
                 if f["dimension_id"] in CLUSTER_DIMS[c])
    # "0 of its 4 dimensions are gates" and "1 of its 5 dimensions are gates"
    # both read as machine output. The counts are derived, so the sentence has
    # to agree with whatever they turn out to be.
    gate_clause = ("none of its %d dimensions is a gate" % n_dim if not n_gate
                   else "one of its %d dimensions is a gate" % n_dim
                   if n_gate == 1
                   else "%d of its %d dimensions are gates" % (n_gate, n_dim))
    under_clause = ("every one of them sits below target" if n_under == n_dim
                    else "%d of them sit below target" % n_under)
    lede = (
        "The <b>%s</b> cluster covers %s - dimensions %d to %d. "
        "%s "
        "The table reads left to right as <em>where it is now</em>, "
        "<em>where it has to be</em>, and <em>the gap between them</em>; a row "
        "highlighted in red is the weakest dimension in this cluster, the one "
        "holding the rest of it down. The list underneath is every finding "
        "raised here, worst first, and each title links to its full text in "
        "the register."
        % (E(CLUSTER_FULL[c]), E(CLUSTER_ROLE[c].lower()),
           CLUSTER_DIMS[c][0], CLUSTER_DIMS[c][-1],
           ("<b>This is the bottleneck cluster</b> - at %s it is the lowest "
            "average of the four, and it caps what the other three can be "
            "worth. %s, and %d findings were raised here."
            % (COUNTS["AVG_" + c.upper()],
               gate_clause[0].upper() + gate_clause[1:], n_find)
            if c == BOTTLENECK else
            # Each non-bottleneck cluster used to share one sentence, which
            # read as boilerplate three frames running. Its own numbers are
            # already derived, so it may as well say them.
            "It averages %s against %s in %s, so it is not what caps the "
            "chain - but %s, %s, and %d findings were raised here."
            % (COUNTS["AVG_" + c.upper()],
               COUNTS["AVG_" + BOTTLENECK.upper()],
               E(CLUSTER_FULL[BOTTLENECK]), gate_clause, under_clause,
               n_find))))
    return ("Clusters", CLUSTER_FULL[c], body,
            {"eyebrow": "%s \u00b7 dimensions %d\u2013%d"
                        % (CLUSTER_ROLE[c], CLUSTER_DIMS[c][0],
                           CLUSTER_DIMS[c][-1]),
             "sub": "%s" % ("the bottleneck cluster" if c == BOTTLENECK
                            else "cluster detail"),
             "lede": lede})


def s_register():
    cards = []
    order = sorted(FINDINGS.values(),
                   key=lambda f: (SEV_ORDER.index(f["severity"]),
                                  CPLX_ORDER.index(f["complexity"]),
                                  f["dimension_id"], int(f["finding_id"])))
    for f in order:
        d = f["dimension_id"]
        s = SCORES[d]
        fid = int(f["finding_id"])
        phase = "Before go-live" if fid in BEFORE_IDS else "Next engagement"
        meta = "".join([
            sev_pill(f["severity"]),
            '<span class="pill">%s complexity</span>' % E(f["complexity"]),
            gate_badge(f["gate"]),
            '<span class="pill">%s</span>' % E(f["status"]),
            '<span class="pill">D%d %s</span>' % (d, E(DISPLAY[d])),
            conf_pill(s["confidence"]),
            '<span class="pill">%s</span>' % E(phase),
        ])
        cards.append(
            '<details class="fcard s-%s" id="f%s" data-sev="%s" data-cluster="%s"'
            ' data-gate="%s" data-dim="%d">'
            '<summary><div class="fid">F-%s</div>'
            '<div><div class="ftitle">%s</div><div class="fmeta">%s</div>'
            '<div class="ffix"><b>Fix</b> %s</div></div>'
            '<div class="fmore">full text &#9662;</div></summary>'
            '<div class="fbody">'
            '<h5>Description</h5><p>%s</p>'
            '<h5>Note</h5><p>%s</p>'
            '<h5>%s recommendation</h5><p>%s</p>'
            '<div class="act"><b>Action:</b> %s. '
            '<span class="tiny">Moves dimension %d towards L%d. '
            'Owner <span class="owner">%s</span>. '
            'Dimension confidence %s.</span></div>'
            '</div></details>'
            % (slug(f["severity"]), E(str(f["finding_id"])), slug(f["severity"]),
               E(f["cluster"]), "y" if f["gate"] else "n", d,
               E(str(f["finding_id"])), E(f["title"]), meta, E(ACTION[fid]),
               E(f["description"]), E(f["note"]), E(VENDOR),
               E(f["recommendation"]),
               E(ACTION[fid]), d, TARGET[d], E(gen.actions.OWNER_LABEL),
               E(s["confidence"])))

    sev_chips = "".join(
        '<button class="chip s-%s" data-f="sev" data-v="%s" aria-pressed="false">'
        '%s <b>%d</b></button>'
        % (slug(s), slug(s), E(s), COUNTS["N_" + s.upper()]) for s in SEV_ORDER)
    cl_chips = "".join(
        '<button class="chip" data-f="cluster" data-v="%s" aria-pressed="false">'
        '%s <b>%d</b></button>'
        % (E(c), E(CLUSTER_FULL[c]), COUNTS["N_" + c.upper()]) for c in CLUSTERS)
    gate_chips = (
        '<button class="chip" data-f="gate" data-v="y" aria-pressed="false">'
        'On a gating dimension <b>%d</b></button>'
        '<button class="chip" data-f="gate" data-v="n" aria-pressed="false">'
        'Not a gate <b>%d</b></button>'
        % (COUNTS["N_GATE_FINDINGS"], len(FINDINGS) - COUNTS["N_GATE_FINDINGS"]))
    opts = ['<option value="">All %d dimensions</option>' % len(SCORES)]
    for d in sorted(SCORES):
        opts.append('<option value="%d">%d &middot; %s (%d)</option>'
                    % (d, d, E(DISPLAY[d]), len(dim_findings(d))))
    # Four labelled rows came to 204px of sticky panel. On a 583px-tall
    # viewport - a 1920x1080 laptop at the Windows default 175% scaling - that
    # put the list top at 266 and its bottom at 627, so the findings list
    # could not fit on screen at any scroll position. Severity and Gate share
    # a row, Cluster carries the count, controls take the last row.
    filters = (
        '<div class="filters">'
        '<div class="fgroup"><span class="lab">Severity</span>%s'
        '<span class="fsep"></span>'
        '<span class="lab">Gate</span>%s</div>'
        '<div class="fgroup"><span class="lab">Cluster</span>%s'
        '<span id="fcount">%d of %d shown</span></div>'
        '<div class="fgroup"><span class="lab">Dimension</span>'
        '<select id="fdim">%s</select>'
        '<input type="search" id="fq" placeholder="search title and text">'
        '<button class="chip" id="fclear">Clear all</button>'
        '<button class="chip" id="fexpand">Expand all</button>'
        '<button class="chip" id="fcollapse">Collapse all</button></div>'
        '</div>'
        % (sev_chips, gate_chips, cl_chips, len(FINDINGS), len(FINDINGS),
           "".join(opts)))
    return ("Register", "The findings register",
            filters + '<div id="flist" class="scrollbox">%s</div>'
            % "".join(cards),
            {"eyebrow": "%d findings, verbatim" % len(FINDINGS),
             "sub": "Filter, then expand",
             "lede": "Nothing here is summarised. Each card carries the "
                     "finding's own Description, Note and %s recommendation "
                     "as written in the register, with the confidence of the "
                     "dimension it sits on." % E(VENDOR)})


def s_plan(before):
    rows = BEFORE if before else NEXT
    items = []
    for i, f in enumerate(rows, start=1):
        d = f["dimension_id"]
        items.append(
            '<div class="pitem" style="--d:%.2fs"><div class="pn">%d</div>'
            '<div><div class="pa">%s</div>'
            '<div class="pd">D%d %s &middot; F-%s &middot; to L%d &middot; '
            'confidence %s</div></div>'
            '<div class="pt">%s%s<span class="pill">%s</span></div></div>'
            % (min(0.6, 0.02 * i), i, E(ACTION[int(f["finding_id"])]), d,
               E(DISPLAY[d]), E(str(f["finding_id"])),
               TARGET[d], E(SCORES[d]["confidence"]),
               sev_pill(f["severity"]), gate_badge(f["gate"]),
               E(f["complexity"])))
    if before:
        stats = "".join([
            num(len(BEFORE), "items"),
            num(COUNTS["N_GATE_FINDINGS"], "on gating dimensions"),
            num(COUNTS["N_NONGATE_CRITICAL"], "Criticals outside the gates"),
            num(COUNTS["N_BEFORE_SIMPLE"], "single-component changes"),
            num(COUNTS["N_BEFORE_COMPLEX"], "span components or need a client "
                                            "decision"),
        ])
        lede = ("Every finding on a gating dimension, plus every Critical outside "
                "them. Sequence is gate status first, then severity, then "
                "complexity. None of it requires architectural rework.")
        title = "Action plan \u2014 before go-live"
        eyebrow = "%d items" % len(BEFORE)
    else:
        cplx = {}
        for f in rows:
            cplx[f["complexity"]] = cplx.get(f["complexity"], 0) + 1
        stats = "".join([num(len(NEXT), "items")] + [
            num(cplx.get(k, 0), "%s complexity" % k.lower())
            for k in CPLX_ORDER])
        lede = ("The remainder, sequenced by which dimension is capping the others "
                "rather than by ease.")
        title = "Action plan \u2014 next engagement"
        eyebrow = "%d items" % len(NEXT)
    owner_note = ('<div class="panel warn"><p class="small">%s</p></div>'
                  % deck_text.OWNER_NOTE)
    return ("Plan", title,
            '<div class="row" style="gap:2.2rem;margin-bottom:.8rem">%s</div>'
            '<div class="scrollbox"><div class="plan">%s</div></div>%s'
            % (stats, "".join(items), owner_note if before else ""),
            {"eyebrow": eyebrow, "sub": "Action, dimension, severity, complexity",
             "lede": E(lede)})


def s_start():
    """The first twelve things to do, ranked by value per unit of effort.

    Shares gen.start_here_rows() with the report, so the two cannot disagree,
    and nothing in it is hand-picked - the arithmetic is printed in the frame
    so the audience can check the ranking rather than take it on trust. This
    frame exists because a plan of eighty items reads as unaffordable, and a
    reader who cannot see where to start does none of it.
    """
    if not deck_text.START_PANEL:
        return None
    rows = gen.start_here_rows()
    items = []
    for i, (_, _, d, fid, f, value, effort) in enumerate(rows, start=1):
        items.append(
            '<div class="pitem" style="--d:%.2fs"><div class="pn">%d</div>'
            '<div><div class="pa">%s</div>'
            '<div class="pd">D%d %s &middot; F-%s &middot; value %d &divide; '
            'effort %d = <strong>%.1f</strong></div></div>'
            '<div class="pt">%s%s<span class="pill">%s</span></div></div>'
            % (min(0.6, 0.03 * i), i, E(ACTION[fid]), d, E(DISPLAY[d]),
               E(str(f["finding_id"])), value, effort, value / effort,
               sev_pill(f["severity"]), gate_badge(f["gate"]),
               E(f["complexity"])))
    stats = "".join([
        num(COUNTS["N_START_GATE"], "of the %d are on gates"
            % COUNTS["N_START_HERE"]),
        num(COUNTS["N_START_CRITICAL"], "of them are Critical"),
        num(COUNTS["N_START_TRIVIAL"],
            "are a deletion or a one-line change"),
        num(COUNTS["N_LOW_EFFORT"], "Low-effort findings in the whole report"),
    ])
    # The ranking panel explains this engine's own arithmetic - the value
    # weights, the effort weights and the division - so it is written here and
    # not in the pack. It has to state the same numbers gen_report.py ranks
    # by, which is why they are read from gen rather than typed again.
    ranked = ('<div class="panel tint" style="margin-bottom:1rem">'
              '<h4>How this is ranked, so you can check it</h4>'
              '<p class="small">Value is the finding\u2019s own severity '
              '\u2014 Critical %d, High %d, Medium %d, Low %d \u2014 plus 2 if '
              'it sits on a gate, because a gate is by definition a place '
              'where failure is unrecoverable or undetectable. Effort is the '
              'finding\u2019s own complexity: Low %d, Medium %d, High %d, Very '
              'High %d. Rank is value divided by effort, recomputed from the '
              'register on every build. Nothing here is hand-picked, and '
              'correcting an estimate re-orders the list rather than leaving '
              'stale prose behind.</p></div>'
              % (gen.VALUE["Critical"], gen.VALUE["High"], gen.VALUE["Medium"],
                 gen.VALUE["Low"], gen.EFFORT["Low"], gen.EFFORT["Medium"],
                 gen.EFFORT["High"], gen.EFFORT["Very High"]))
    body = ('<div class="row" style="gap:2.2rem;margin-bottom:.8rem">%s</div>'
            '%s'
            '<div class="scrollbox"><div class="plan">%s</div></div>'
            '<div class="panel warn"><h4>%s</h4><p class="small">%s</p></div>'
            % (stats, ranked, "".join(items), E(deck_text.START_PANEL[0]),
               deck_text.START_PANEL[1]))
    return ("Plan", "Start here", body,
            {"eyebrow": "The first %d, ranked by value per unit of effort"
                        % COUNTS["N_START_HERE"],
             "sub": "Mostly deletions. None of it needs a design decision",
             "lede": "A plan of %d items tells you what is wrong. It does not "
                     "tell you what to do on Monday. These are the highest "
                     "value per unit of effort in the report, and the "
                     "intersection is unusually large here because the "
                     "failures are of omission rather than of design."
                     % COUNTS["N_FINDINGS"]})


def s_confidence():
    prov = [d for d in sorted(SCORES) if SCORES[d]["confidence"] == "Plausible"]
    not_assessed = [d for d in sorted(SCORES)
                    if SCORES[d]["confidence"] == "Not assessed"]
    rows = []
    for d in prov:
        s = SCORES[d]
        rows.append(
            '<tr><td><b>%d</b></td><td>%s</td><td class="n">L%d</td>'
            '<td class="n">L%d</td><td>%s</td><td>%s</td></tr>'
            % (d, E(DISPLAY[d]), s["level"], TARGET[d],
               "Gate" if s["gate"] else "\u2014", conf_pill(s["confidence"])))
    limits = "".join(
        '<div class="panel"><h4>%s</h4><p class="small">%s</p></div>'
        % (E(head), E(text)) for head, text in LIMITS)
    stats = "".join([
        num(sum(1 for s in SCORES.values() if s["confidence"] == "Confirmed"),
            "Confirmed"),
        num(len(prov), "Plausible / provisional"),
        num(len(not_assessed), "Not assessed"),
        num(sum(1 for d in prov if SCORES[d]["gate"]), "of them gates"),
    ])
    return ("Method", "Confidence and limitations", (
        '<div class="row" style="gap:2.2rem;margin-bottom:.8rem">%s</div>'
        '<table class="matrix"><thead><tr><th>#</th><th>Provisional dimension</th>'
        '<th class="n">Level</th><th class="n">Target</th><th>Gate</th>'
        '<th>Confidence</th></tr></thead><tbody>%s</tbody></table>'
        '<p class="small">%s <b>Plausible</b> %s</p>'
        '<div class="grid g2" style="margin-top:.6rem">%s</div>'
        % (stats, "".join(rows),
           E("Confirmed: " + CONF_DEF["Confirmed"]), E(CONF_DEF["Plausible"]),
           limits)),
        {"eyebrow": "What the evidence base can and cannot carry",
         "sub": "Read with the scorecard, not after it",
         "lede": "The confidence column is part of the finding. These dimensions "
                 "should be re-confirmed once access is granted, and they may move "
                 "in either direction."})


def _reg_table(headings, rows, keyed=True, crit=None, wide=None):
    """A register rendered as a data table.

    headings  column labels
    rows      tuples of cell strings, already in register order
    keyed     first column is an identifier and is set in the mono face
    crit      index of the column whose text may open with "Critical."; those
              rows are flagged, because criticality is stated in the register's
              own prose and is not a separate field
    wide      set of column indices to leave unconstrained
    """
    wide = wide or set()
    th = "".join('<th%s>%s</th>'
                 % (' style="width:%s"' % w if w else "", E(h))
                 for h, w in headings)
    body = []
    for r in rows:
        is_crit = crit is not None and str(r[crit]).strip().startswith("Critical")
        cells = []
        for n, cell in enumerate(r):
            cls = "key" if (keyed and n == 0) else ""
            text = E(str(cell))
            if crit is not None and n == crit and is_crit:
                # Lift the single word so the table can be skimmed for it.
                text = ('<span class="flagword">Critical</span>'
                        + E(str(cell)[len("Critical"):]))
            cells.append('<td%s>%s</td>'
                         % (' class="%s"' % cls if cls else "", text))
        body.append('<tr%s>%s</tr>'
                    % (' class="crit"' if is_crit else "", "".join(cells)))
    # Capped and internally scrollable. A register is looked up, not read on the
    # way past, and six of them at full height were 40 per cent of the whole
    # document - which is what made the page scroll feel endless.
    return ('<div class="scrollbox"><table class="matrix"><thead><tr>%s</tr>'
            '</thead><tbody>%s</tbody></table></div>' % (th, "".join(body)))


def s_assumptions():
    rows = registers.ASSUMPTIONS
    heads = [("#", "4.5rem"), ("Assumption", "23%"),
             ("Why it had to be made", "21%"), ("If it is wrong", "21%"),
             ("Affects", "9%"), ("How to close it", "21%")]
    stats = "".join([
        num(len(rows), "assumptions on the record"),
        num(deck_text.ASSUMPTIONS_MOVERS, "that would move the verdict"),
        num(len(registers.DEPENDENCIES), "closable by a dependency"),
    ])
    return ("Limits", "Assumptions", (
        '<div class="row" style="gap:2.4rem;margin-bottom:1rem">%s</div>'
        '<div class="panel warn"><h4>%s</h4>'
        '<p class="small">%s</p></div>%s'
        % (stats, E(deck_text.ASSUMPTIONS_PANEL[0]),
           deck_text.ASSUMPTIONS_PANEL[1],
           _reg_table(heads, rows, crit=None))),
        {"eyebrow": "What this assessment took as given",
         "sub": "Each one is stated so it can be challenged",
         "lede": "An assumption is not a hedge. Each row below is a specific "
                 "thing the assessment could not verify, what the assessment did "
                 "instead, and what would have to change in the report if the "
                 "assumption turned out to be wrong."})


def s_dependencies():
    rows = registers.DEPENDENCIES
    heads = [("#", "4.5rem"), ("Dependency", "27%"), ("From", "11%"),
             ("What it unblocks", "27%"), ("Risk if it is not supplied", "27%")]
    ncrit = int(RCOUNTS["N_DEPS_CRITICAL"])
    stats = "".join([
        num(len(rows), "dependencies"),
        num(ncrit, "of them critical", "alarm"),
        num(len(registers.ASSUMPTIONS), "assumptions they would close"),
    ])
    return ("Limits", "Dependencies", (
        '<div class="row" style="gap:2.4rem;margin-bottom:1rem">%s</div>'
        '<div class="panel warn"><h4>%s</h4>'
        '<p class="small">%s</p></div>%s'
        % (stats, E(deck_text.DEPENDENCIES_PANEL[0]),
           deck_text.DEPENDENCIES_PANEL[1],
           _reg_table(heads, rows, crit=4))),
        {"eyebrow": "What is needed, from whom, and what it unblocks",
         "sub": "%d rows, %d of them critical" % (len(rows), ncrit),
         "lede": "This is the shortest path to closing the gaps in the "
                 "assessment. Every row names a party, so nothing here is "
                 "addressed to no-one."})


def s_corrections():
    """Claims this review changed or withdrew. Off unless the pack asks."""
    if not deck_text.SHOW_SELF_REVIEW or not registers.CORRECTIONS:
        return None
    rows = registers.CORRECTIONS
    heads = [("Claim made earlier in this assessment", "34%"),
             ("What the measurement showed", "34%"),
             ("Where it now sits", "32%")]
    stats = "".join([
        num(len(rows), "claims re-measured"),
        num(int(RCOUNTS["N_CORRECTIONS_WITHDRAWN"]), "withdrawn or refuted"),
        num(len(FINDINGS), "findings in the register"),
    ])
    return ("Limits", "Corrections to this assessment", (
        '<div class="row" style="gap:2.4rem;margin-bottom:1rem">%s</div>'
        '<div class="panel tint"><h4>Why this register exists</h4>'
        '<p class="small">Several claims made in earlier passes of this '
        'assessment were later measured directly and did not survive. Some of '
        'them were corrected in the solution\u2019s favour. The register is '
        'published rather than quietly edited, because a reader who saw an '
        'earlier draft needs to know which sentences changed and why, and '
        'because a finding that cannot be traced to a measurement should not be '
        'trusted \u2014 including when the finding is ours.</p></div>%s'
        % (stats, _reg_table(heads, rows, keyed=False))),
        {"eyebrow": "Claims this assessment withdrew or narrowed",
         "sub": "Measure first, then write",
         "lede": "Nothing in this register is still asserted anywhere in the "
                 "report or in this deck. It is here so the change is on the "
                 "record."})


def s_second():
    """A second independent review, merged. Dropped if the pack has none."""
    if not deck_text.SHOW_SELF_REVIEW or not deck_text.DIFF:
        return None
    spec = deck_text.SECOND
    rows = [(a, b, c) for a, b, c in deck_text.DIFF]
    stats = "".join(num(value, label) for value, label in spec["stats"])
    panels = "".join(
        '<div class="panel%s"><h4>%s</h4><p class="small">%s</p></div>'
        % (cls, E(head), text) for cls, head, text in spec["panels"])
    body = ('<div class="row" style="gap:2.4rem;margin-bottom:1rem">%s</div>'
            '<div class="grid g2" style="margin-bottom:1rem">%s</div>'
            '%s'
            '<p class="tiny">%s</p>'
            % (stats, panels, _reg_table(spec["heads"], rows, keyed=False),
               spec["tail"]))
    return ("Limits", spec["title"], body,
            {"eyebrow": spec["eyebrow"], "sub": spec["sub"],
             "lede": spec["lede"]})


def s_sweep():
    """The vocabulary sweep: what a mechanical search of every module found.

    This frame is NOT self-review and is not gated by SHOW_SELF_REVIEW. It
    carries findings, and the reason it exists is a property of any
    follow-what-it-points-at reading rather than an error by this reviewer.
    """
    if not sweep.SWEEP:
        return None
    spec = sweep.SWEEP_FRAME
    stats = "".join(num(value, label) for value, label in spec["stats"])
    panels = "".join(
        '<div class="panel%s"><h4>%s</h4><p class="small">%s</p></div>'
        % (cls, E(head), text) for cls, head, text in spec["panels"])
    cards = "".join(
        '<div class="panel%s" style="--d:%.2fs"><h4>%s &middot; %s</h4>'
        '<p class="small">%s</p></div>'
        % (" tint" if tag == sweep.FAVOUR_TAG else "", 0.04 * i, E(fid),
           E(tag), E(why))
        for i, (fid, tag, why) in enumerate(sweep.SWEEP))
    body = ('<div class="row" style="gap:2.4rem;margin-bottom:1rem">%s</div>'
            '<div class="grid g3" style="margin-bottom:1rem">%s</div>'
            '<div class="grid g3">%s</div>'
            '<p class="tiny">%s</p>'
            % (stats, panels, cards, spec["tail"]))
    return ("Limits", spec["title"], body,
            {"eyebrow": spec["eyebrow"], "sub": spec["sub"],
             "lede": spec["lede"]})


def s_design():
    """The workflow design supplied on 09 September, and what it changed.

    This frame exists because the balance matters. Six of the seven findings it
    produced are questions for the client, but the reason the diagram produced
    them is that it is a considered piece of architecture - and this report had
    been characterising the architecture from the call graph alone. Crediting
    that is not politeness, it is accuracy.
    """
    if not deck_text.DESIGN_CREDIT:
        return None
    spec = deck_text.DESIGN_FRAME
    stats = "".join(num(value, label) for value, label in spec["stats"])
    credit = "".join(
        '<div class="panel tint" style="--d:%.2fs"><h4>%s</h4>'
        '<p class="small">%s</p></div>' % (0.04 * i, E(t), E(w))
        for i, (t, w) in enumerate(deck_text.DESIGN_CREDIT))
    ask = "".join(
        '<div class="panel%s" style="--d:%.2fs"><h4>%s &middot; %s</h4>'
        '%s<p class="small">%s</p></div>'
        % (" warn" if sev == "Critical" else "", 0.04 * i, E(fid), E(tag),
           sev_pill(sev), E(w))
        for i, (fid, sev, tag, w) in enumerate(deck_text.DESIGN_ASK))
    body = ('<div class="row" style="gap:2.4rem;margin-bottom:1rem">%s</div>'
            '<div class="panel" style="margin-bottom:1rem">'
            '<p class="tiny">%s</p>'
            '<p class="small">%s</p></div>'
            '<div class="grid g3" style="margin-bottom:1.4rem">%s</div>'
            '<p class="tiny">%s</p>'
            '<div class="grid g3">%s</div>'
            '<p class="tiny">%s</p>'
            % (stats, spec["intro"][0], spec["intro"][1], credit,
               spec["ask_label"], ask, spec["tail"]))
    return ("Limits", spec["title"], body,
            {"eyebrow": spec["eyebrow"], "sub": spec["sub"],
             "lede": spec["lede"]})


def s_platform():
    """Whether L4 is reachable on ODC at all - validated, not assumed.

    This frame is here because the deck would otherwise invite exactly one
    objection: that the bar is unreachable on this platform. We started by
    assuming it partly was. It mostly is not, and the honest answer is
    three-way rather than two-way, which is the only reason the plan is
    costable.
    """
    if not deck_text.PLATFORM_CEILING:
        return None
    spec = deck_text.PLATFORM_FRAME
    stats = "".join(num(value, label) for value, label in spec["stats"])
    ready = "".join(
        '<div class="panel tint" style="--d:%.2fs">'
        '<p class="tiny">%s &middot; %s BEFORE EXPORT</p><h4>%s</h4>'
        '<p class="small">%s</p></div>'
        % (0.04 * i, E(d), E(age.upper()), E(t), E(w))
        for i, (d, t, w, age) in enumerate(deck_text.PLATFORM_TIMELINE))
    late = "".join(
        '<div class="panel" style="--d:%.2fs">'
        '<p class="tiny">%s &middot; %s BEFORE EXPORT</p><h4>%s</h4></div>'
        % (0.04 * i, E(d), E(age.upper()), E(t))
        for i, (d, t, age) in enumerate(deck_text.PLATFORM_LATE))
    ceiling = "".join(
        '<div class="panel" style="--d:%.2fs"><h4>%s</h4>'
        '<p class="tiny">%s</p><p class="small">%s</p></div>'
        % (0.04 * i, E(t), E(refs), E(w))
        for i, (t, refs, w) in enumerate(deck_text.PLATFORM_CEILING))
    body = ('<div class="row" style="gap:2.4rem;margin-bottom:1rem">%s</div>'
            '<p class="tiny">%s</p>'
            '<div class="grid g3" style="margin-bottom:1.4rem">%s</div>'
            '<div class="panel warn" style="margin-bottom:1.4rem">'
            '<h4>%s</h4><p class="small">%s</p></div>'
            '<p class="tiny">%s</p>'
            '<div class="grid g3" style="margin-bottom:1.4rem">%s</div>'
            '<p class="tiny">%s</p>'
            '<div class="grid g3" style="margin-bottom:1rem">%s</div>'
            '<div class="panel tint"><h4>%s</h4>'
            '<p class="small">%s</p></div>'
            '<p class="tiny">%s</p>'
            % (stats, spec["group_ready"], ready,
               E(spec["cost_panel"][0]), spec["cost_panel"][1],
               spec["group_late"], late,
               spec["group_ceiling"], ceiling,
               E(spec["ceiling_panel"][0]), spec["ceiling_panel"][1],
               spec["tail"]))
    return ("Limits", spec["title"], body,
            {"eyebrow": spec["eyebrow"], "sub": spec["sub"],
             "lede": spec["lede"]})


def s_sequence():
    """The order things happened in, which is the explanation.

    Deliberately undated: a schedule we were not given would be a claim the
    evidence cannot carry. The order is what matters anyway.
    """
    if not diagram_data.SEQ:
        return None
    spec = deck_text.SEQUENCE
    panels = "".join(
        '<div class="panel%s"><p class="tiny">%s</p>'
        '<p class="small">%s</p></div>' % (cls, label, text)
        for cls, label, text in spec["panels"])
    body = (
        '<div class="flowscroll">%s</div>'
        '<div class="grid g2" style="margin-top:1rem">%s</div>'
        % (diagrams.sequence(diagram_data.SEQ, diagram_data.SEQ_TONE,
                             diagram_data.SEQ_ARIA), panels))
    return ("Limits", spec["title"], body,
            {"eyebrow": spec["eyebrow"], "sub": spec["sub"],
             "lede": spec["lede"]})


CANDID_EYEBROW = "The candid analysis"


def s_candid():
    """The candid analysis, laid out as the content pack asks.

    Text comes from the pack's candid.py, the same module the Word report
    renders, so the blunt version in the deck and the blunt version in the
    document are the same sentences and cannot drift. Nothing is added here:
    this function only lays the blocks out, and DECK_FRAMES says how.
    """
    subs = {}
    subs.update({k: str(v) for k, v in COUNTS.items()})
    subs.update({k: str(v) for k, v in RCOUNTS.items()})
    blocks = candid.resolve(subs)
    laid = [i for frame in candid.DECK_FRAMES for i in frame["blocks"]]
    if sorted(laid) != list(range(len(blocks))):
        raise SystemExit(
            "candid.py has %d blocks; DECK_FRAMES lays out %r"
            % (len(blocks), sorted(laid)))

    def cards(pairs):
        out = []
        for i, (head, paras) in enumerate(pairs):
            body = "".join('<p class="small">%s</p>' % E(p) for p in paras)
            out.append('<div class="panel" style="--d:%.2fs"><h4>%s</h4>%s</div>'
                       % (0.06 * i, E(head), body))
        return '<div class="grid g2">%s</div>' % "".join(out)

    out = []
    for frame in candid.DECK_FRAMES:
        opts = {"eyebrow": CANDID_EYEBROW, "sub": frame["sub"]}
        # True means "use the shared candid lede, it is plain text so escape
        # it". A string means this frame has its own, authored as HTML so
        # that it can emphasise, and is used verbatim.
        if frame.get("lede") is True:
            opts["lede"] = E(candid.LEDE)
        elif frame.get("lede"):
            opts["lede"] = frame["lede"]
        out.append(("Candid", frame["title"],
                    cards([blocks[i] for i in frame["blocks"]]), opts))
    return out


def s_method():
    steps = []
    for i, (name, what, flag, note) in enumerate(METHOD, start=1):
        glyph = {"yes": "\u2713", "no": "\u2715", "part": "!"}[flag]
        steps.append(
            '<div class="mstep %s"><div class="mn">%s</div>'
            '<div><b>%d. %s</b><span class="tiny">%s</span></div>'
            '<div class="mnote">%s</div></div>'
            % (flag, glyph, i, E(name), E(what), E(note)))
    return ("Method", "How the assessment was run", (
        '<div class="panel tint"><p class="small">The instrument borrows rather '
        'than invents. The maturity ladder and the four-cluster structure come from '
        'The Harness Model. The control detail and the rule-versus-constraint test '
        'come from the Orchestration Design Canvas. The adversarial dimensions map '
        'to the OWASP Top 10 for Agentic Applications 2026 (ASI01\u2013ASI10). The '
        'report and triage mechanics come from the %s Factory Review '
        'method. '
        'Each dimension traces to a published source, which is what lets a client '
        'take the findings to their own risk committee.</p></div>'
        '<div style="margin-top:.8rem">%s</div>'
        '<p class="tiny">\u2713 performed &middot; ! partial or outstanding '
        '&middot; \u2715 not performed. Steps not performed are recorded as '
        'findings against the engagement rather than against the solution.</p>'
        % (E(VENDOR), "".join(steps))),
        {"eyebrow": "Nine steps", "sub": "And which of them this run could do",
         "lede":
             "A health check has a standard %s steps. This run could only "
             "fully perform some of them, and the honest thing is to publish "
             "which. <b>Each step below is marked for whether it actually "
             "happened</b> - a tick, an exclamation for partial, a cross for "
             "not performed - and where a step did not happen that is "
             "recorded as a finding against <em>this engagement</em>, not "
             "against %s. A step nobody ran is not evidence that there was "
             "nothing to find." % (w(len(METHOD)), E(SUBJECT_SHORT))})


def s_defs():
    sev = "".join(
        '<dt>%s %s</dt><dd>%s <em>When: %s</em></dd>'
        % (sev_pill(s), E(s), E(SEV_DEF[s][0]), E(SEV_DEF[s][1]))
        for s in SEV_ORDER)
    cplx = "".join('<dt>%s</dt><dd>%s</dd>' % (E(k), E(CPLX_DEF[k]))
                   for k in CPLX_ORDER)
    status_used = sorted(set(f["status"] for f in FINDINGS.values()))
    stat = "".join(
        '<dt>%s%s</dt><dd>%s</dd>'
        % (E(k), " \u2014 used by all %d findings in this run" % len(FINDINGS)
           if [k] == status_used else "", E(v))
        for k, v in STATUS_DEF.items())
    conf = "".join('<dt>%s</dt><dd>%s</dd>' % (E(k), E(v))
                   for k, v in CONF_DEF.items())
    return ("Method", "Glossary", (
        '<div class="grid g2">'
        '<div class="panel"><h4>Severity</h4><dl class="defs">%s</dl></div>'
        '<div class="panel"><h4>Complexity of corrective action</h4>'
        '<dl class="defs">%s</dl></div>'
        '<div class="panel"><h4>Status</h4><dl class="defs">%s</dl></div>'
        '<div class="panel"><h4>Confidence</h4><dl class="defs">%s</dl>'
        '<p class="tiny">Re-assessment: the same %d dimensions should be re-scored '
        'so the delta is the evidence of improvement, which is why the dimension '
        'list stays stable across engagements.</p></div></div>'
        % (sev, cplx, stat, conf, len(SCORES))),
        {"eyebrow": "Appendix", "sub": "The words used in this deck",
         "lede":
             "Four words in this deck carry narrow meanings, and reading "
             "them loosely changes the conclusion. <b>Severity</b> is about "
             "consequence, never about how hard the fix is - that is "
             "<b>complexity</b>, scored separately, so that nothing gets "
             "quietly downgraded for being expensive. <b>Status</b> is where "
             "a finding sits in its lifecycle. <b>Confidence</b> is how far "
             "the evidence actually stretched. Every finding in the register "
             "carries all four."})


# ----------------------------------------------------------------------- js ---
# The visual audit goes last so it can call into anything the main block set up,
# and it is inert unless the URL carries ?audit. See engine/deck_audit.py.
JS = deck_theme.JS + deck_audit.JS


# ------------------------------------------------------------------ assemble --
def wrap(section, title, body, opts, band=""):
    """Every hyperframe flows.

    Four frames used to pin - the stage stuck to the top for two-odd viewports
    while the reader scrolled past reserved but empty space. It was removed
    rather than tuned, for three measured reasons. It reserved 8.4 viewports of
    scroll across the deck in which nothing on screen changed, which reads as
    the page having frozen. It was not deterministic: the pinned stage cannot
    scroll, so a guard demoted any frame taller than the viewport back to
    flowing, and at 1512x830 three of the four demoted while at 1440x1000 they
    did not - the same deck behaved differently on two ordinary laptops. And a
    pinned stage clips, so on the viewports where the guard mis-fired the last
    row of a frame was cut off. A scroll story does not need the scroll held
    still; it needs each beat to be worth the distance.
    """
    sid = slug(title)
    head = band
    if not opts.get("plain"):
        if opts.get("eyebrow"):
            head += '<p class="eyebrow">%s</p>' % opts["eyebrow"]
        head += '<h2>%s</h2>' % E(title)
        if opts.get("sub"):
            head += '<p class="sub">%s</p>' % E(opts["sub"])
        if opts.get("lede"):
            head += '<p class="lede">%s</p>' % opts["lede"]
    return (sid, section, title,
            '<section class="hf%s" id="%s" data-section="%s" data-title="%s" '
            'aria-label="%s"><div class="hfin">%s%s</div></section>'
            % (" opens" if band else "", sid, E(section), E(title),
               E("%s: %s" % (section, title)), head, body))


# Each section gets a band above its first frame, answering the three questions
# a reader arriving at a new part of a long document actually has: what is this
# part, why is it here, and what should I do with it. The text is authored, so
# it lives in the content pack; only the placement is the engine's.
#
# A band, not a frame. One section-opener frame per section would have added
# roughly seven thousand pixels of scroll to say nine sentences, which is the
# padding problem a long scroll deck is always accused of. The band sits at the
# top of the section's first frame and costs about 90px.
SECTION_INTRO = deck_text.SECTION_INTRO


def section_band(name, n, total):
    what, why, use = SECTION_INTRO[name]
    return (
        '<div class="secband"><div class="secnum">Part %d<i>of %d</i></div>'
        '<div class="sectxt"><h3>%s <span>%s</span></h3>'
        '<p class="small">%s</p><p class="small use">%s</p></div></div>'
        % (n, total, E(name), E(what), why, use))


def build_slides():
    raw = [s_cover(), s_howto(), s_ladder(), s_chain(), s_exec(), s_flow(),
           s_gates(), s_radar(), s_scorecard(), s_clusters(), s_severity(), s_impact()]
    raw += s_candid()
    raw += [s_cluster(c) for c in CLUSTERS]
    raw += [s_register(), s_start(), s_plan(True), s_plan(False),
            s_assumptions(), s_dependencies(), s_corrections(), s_second(),
            s_sweep(), s_design(), s_platform(), s_sequence(),
            s_confidence(), s_method(), s_defs()]
    raw = [f for f in raw if f is not None]   # frames the pack does not carry

    order = []
    for section, _, _, _ in raw:
        if section not in order:
            order.append(section)
    missing = [s for s in order if s not in SECTION_INTRO]
    if missing:
        raise SystemExit("section with no introduction: %r" % missing)

    out = []
    seen = set()
    opened = set()
    for section, title, body, opts in raw:
        band = ""
        if section not in opened:
            opened.add(section)
            # The cover is the title card; a band above it would be explaining
            # the deck before the reader knows what the deck is.
            if section != order[0]:
                band = section_band(section, len(opened), len(order))
        sid, section, title, htmlstr = wrap(section, title, body, opts, band)
        if sid in seen:
            raise SystemExit("duplicate slide id %r" % sid)
        seen.add(sid)
        out.append((sid, section, title, htmlstr))
    return out


def build_page(slides):
    sections = []
    for _, section, _, _ in slides:
        if section not in sections:
            sections.append(section)
    rail = "".join(
        '<button data-section="%s" aria-current="false">%s</button>'
        % (E(s), E(s)) for s in sections)

    # The frame rail. One tick per hyperframe, gapped where the section changes,
    # so the shape of the argument is readable on the left edge without reading
    # a word. They are real anchors, so they still work with JavaScript off and
    # the browser, not a script, does the scrolling.
    ticks, last = [], None
    for sid, sec, title, _ in slides:
        if last is not None and sec != last:
            ticks.append('<span class="brk"></span>')
        last = sec
        ticks.append(
            '<a href="#%s" aria-current="false"><i></i><b>%s</b></a>'
            % (sid, E("%s \u00b7 %s" % (title, sec))))
    prog = '<nav id="prog" aria-label="Frames">%s</nav>' % "".join(ticks)

    palette = (
        '<div id="pal" role="dialog" aria-modal="true" aria-label="Find anything">'
        '<div id="palbox">'
        '<input id="palq" type="search" autocomplete="off" spellcheck="false"'
        ' placeholder="Find a frame, a dimension or a finding&hellip;"'
        ' aria-label="Find a frame, a dimension or a finding">'
        '<ul id="pallist"></ul>'
        '<div id="palfoot"><kbd>&uarr;</kbd><kbd>&darr;</kbd> move &middot; '
        '<kbd>Enter</kbd> open &middot; <kbd>Esc</kbd> close &middot; '
        'searches every frame title, all %d dimension names and all %d finding '
        'titles</div></div></div>' % (len(SCORES), len(FINDINGS)))

    # The only affordance in the shell that asks for anything. It retires the
    # moment the reader scrolls, because that is all it was ever asking for.
    cue = '<div id="cue" aria-hidden="true"><i></i>Scroll</div>'

    return (
        '<!DOCTYPE html>\n<html lang="en-AU">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        '<title>%s \u2014 %s \u2014 %s</title>\n'
        '<meta name="description" content="%s %s readout. %d dimensions, '
        '%d clusters, %d go-live gates, %d findings.">\n'
        '<meta name="theme-color" content="#040A14">\n'
        '<meta name="color-scheme" content="dark">\n'
        '<link rel="icon" href="%s">\n'
        '<style>\n%s</style>\n'
        '<noscript><style>'
        '.hfin>*{opacity:1!important;transform:none!important;'
        'animation:none!important;transition:none!important}'
        '#bar,#head,#foot,#prog,#find,#cue{position:static}#deck{padding-top:1rem}'
        '.filters,#pal{display:none}'
        '.track .fill{width:var(--now)}.track .gap{width:var(--gap)}'
        '.track .mark{opacity:1}.capline{opacity:1}.gt:before{transform:scaleX(1)}'
        '.cplot .cb .bar{height:var(--h)}.sevplot .sb i{height:var(--h)}'
        '.rung i.wash{width:var(--w)}.chain .col,.pitem{opacity:1;transform:none}'
        '</style></noscript>\n'
        '</head>\n<body>\n'
        '%s\n'
        '<div id="bar"><i></i></div>\n'
        '<header id="head">'
        '<span class="mark">%s</span>'
        '<span class="where"><b id="wtitle">%s</b><span id="wsec">%s</span>'
        '</span>'
        '<nav id="rail" aria-label="Sections">%s</nav>'
        '</header>\n'
        '%s\n'
        '<main id="deck">\n%s\n</main>\n'
        '%s\n'
        '<button id="find" title="Find any frame, dimension or finding">'
        'Find <kbd>/</kbd></button>\n'
        '%s\n'
        '<div id="foot">%s</div>\n'
        '<script>%s</script>\n</body>\n</html>\n'
        % (E(TITLE), E(SUBJECT), E(CLIENT), E(VENDOR), E(TITLE),
           len(SCORES), len(CLUSTERS),
           len(GATE_DIMS), len(FINDINGS), deck_theme.FAVICON, CSS,
           deck_theme.AMBIENT, E(KICKER),
           E(slides[0][2]), E(slides[0][1]), rail, prog,
           "\n".join(s[3] for s in slides), palette, cue, E(FOOTMARK), JS))


def main():
    slides = build_slides()
    page = build_page(slides)

    # Self-check before writing: every dimension and every finding must be present.
    missing = [d for d in SCORES if 'id="d%02d"' % d not in page]
    if missing:
        raise SystemExit("dimensions missing from output: %r" % missing)
    missing = [k for k in FINDINGS if 'id="f%s"' % k not in page]
    if missing:
        raise SystemExit("findings missing from output: %r" % missing)
    for k, f in FINDINGS.items():
        for field in ("description", "note", "recommendation"):
            if E(f[field]) not in page:
                raise SystemExit(
                    "finding %s %s text is not verbatim in output" % (k, field))
    if page.count(VERDICT) != 1:
        raise SystemExit(
            "the verdict appears %d times; it must appear exactly once"
            % page.count(VERDICT))

    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(page)
    print("%s  %d chars" % (OUT, len(page)))
    print("hyperframes %d  dimensions %d  findings %d  gates %d  before go-live %d  "
          "next engagement %d" % (len(slides), len(SCORES), len(FINDINGS),
                                  len(GATE_DIMS), len(BEFORE), len(NEXT)))
    print("cluster averages: " + "  ".join(
        "%s %s" % (CLUSTER_FULL[c], COUNTS["AVG_" + c.upper()]) for c in CLUSTERS)
        + "  |  bottleneck %s" % CLUSTER_FULL[BOTTLENECK])


if __name__ == "__main__":
    main()
