"""Render a design record as a single-file HTML walkthrough of the pipeline.

`PIPELINE-SPEC.md` is written for a machine: a fresh Claude session that did not
sit through the design conversation and will build exactly what the page says.
It is deliberately flat, complete and dull, and it is the wrong artefact to hand
a person who wants to *understand* what they just designed -- twenty-three
dimensions of derived acceptance criteria read as a wall.

This is the same record for the other reader. Nothing here is a second source of
truth: every fact is read from the design record or computed by the same
functions `gen_spec.py` uses, and the prose sections are the user's own words,
quoted rather than summarised. What this adds is shape -- where the design sits
on the autonomy ladder, how far a wrong answer travels, which of the six
capability switches are on, and which dimensions this particular profile makes
load-bearing. Those are all already true of the spec; they are just invisible in
it.

Two rules it keeps from the spec, because they are the reason the spec is worth
anything:

**A gap is drawn as loudly as a decision.** An unfilled required section renders
as a hole with a red dashed border, not as a quiet omission. A deck that made an
unfinished design look finished would be worse than no deck.

**Nothing is averaged, nothing is scored.** A design has no levels in it. The
bar it sets is drawn; how close the built thing gets is `/harness-eval`'s
question, and answering it here with a confident-looking chart would be
inventing a measurement.

    python engine/gen_pipeline.py --design <design.json> --out <dir>
"""
import datetime
import html
import json
import os
import re
import sys

import canvas
import deck_shell
import deck_theme
import designspec
import gen_spec
import refdata

E = html.escape
OUT_NAME = "PIPELINE.html"

TITLE = "Agentic Pipeline Design"
VENDOR = "PhoenixDX"
KICKER = "PhoenixDX \u00b7 Expert Services"
FOOTMARK = ("PhoenixDX \u00b7 Agentic Solution Health Check \u00b7 "
            "a design, not an assessment")

_AUTONOMY = refdata.load("autonomy_classes")
CLASS_ORDER = tuple(canvas.AUTONOMY_CLASSES)
SCOPE_ORDER = ("S1", "S2", "S3", "S4")
TIER_ORDER = ("low", "moderate", "high", "severe")

# The six questions `set_design_profile` asks beyond the three classifications,
# and what each one actually switches on. The second string is why it matters
# when true; the third is what is true instead when it is false. Both are
# written, because "no personal data" is a design decision and a board that only
# lit the yes answers would read as a feature list with gaps in it.
SWITCHES = (
    ("uses_tools", "Calls tools",
     "Every tool is a hole in the boundary. The contract, the write scope and "
     "the bill of materials become load-bearing (d12).",
     "No tool surface. The system can only be wrong in what it says, never in "
     "what it does."),
    ("agents_delegate", "Delegates to other agents",
     "One agent hands work to another, so trust between them has to be "
     "designed rather than assumed (d13).",
     "A single agent. d13 is still a gate, and is met by saying so plainly."),
    ("handles_personal_data", "Handles personal data",
     "Collection, retention, residency and the right to erase all become "
     "design decisions with legal weight (d9).",
     "No personal data. d9 is met by keeping it that way, and by being able "
     "to show that."),
    ("uses_knowledge_base", "Retrieves from a knowledge base",
     "Retrieval quality, chunking, freshness and provenance decide what the "
     "system believes (d2, d21).",
     "Nothing is retrieved, so everything the system knows is in its context "
     "window or its weights."),
    ("scale_matters", "Volume changes the design",
     "Concurrency, queueing and back-pressure are architecture here, not "
     "tuning (d17).",
     "Low enough volume that the design would not change. Worth revisiting "
     "the day that stops being true."),
    ("cost_matters", "Unit cost is material",
     "Model spend per unit of work is a design constraint, so context budget "
     "and model choice are costed (d23).",
     "Spend is not yet material. The context budget still has to be stated "
     "-- a pipeline that cannot state one finds it at runtime."),
)

SECTION_INTRO = {
    "The system": (
        "what you said you are building",
        "Four facts decide most of this design, and all four came from you. "
        "They are drawn first because every bar, every emphasis and every "
        "acceptance criterion further down is computed from them -- so if one "
        "of them is wrong, stop here rather than reading on.",
        "checking that the profile matches the thing in your head."),
    "The bar": (
        "what this design has to reach",
        "The bar is not chosen for this project. It is the PhoenixDX Agentic "
        "Solution Health Check canvas read at the autonomy class above, which "
        "is the same instrument that will score the built system. Design and "
        "assessment disagreeing about what good means is the failure this "
        "whole loop exists to prevent.",
        "knowing what finished means before starting."),
    "The design": (
        "the decisions, in your words",
        "One frame per section of the spec. The prose is quoted, not "
        "summarised -- a paraphrase of a decision is a second version of it. "
        "Sections nobody reached are drawn as holes rather than left blank.",
        "reviewing what was actually decided, and spotting what was not."),
    "Acceptance": (
        "how the builder checks its own work",
        "Derived from the canvas at the bar this design sets, never written "
        "by hand. A hand-written list would be a second copy of 115 level "
        "definitions, and the copy is always the one that drifts.",
        "handing a builder something it can check itself against."),
    "What next": (
        "the open questions, and the other half of the loop",
        "A long design session produces a confident-looking document, and the "
        "risk is that half of it is this tool's suggestions that you nodded "
        "at. Anything genuinely undecided has to survive into the output as "
        "undecided.",
        "closing the gaps before a builder infers them for you."),
}


# ------------------------------------------------------------------ helpers --
def num(value, label, cls=""):
    return ('<div class="stat %s"><b class="fig" data-to="%s">%s</b>'
            '<span>%s</span></div>'
            % (cls, E(str(value)), E(str(value)), E(label)))


def class_label(class_id):
    return (_AUTONOMY["classes"].get(class_id) or {}).get("label") or class_id


def class_blast(class_id):
    return (_AUTONOMY["classes"].get(class_id) or {}).get("blast_radius") or ""


def class_definition(class_id):
    return (_AUTONOMY["classes"].get(class_id) or {}).get("definition") or ""


# A deliberately small Markdown subset: paragraphs, the two kinds of list,
# sub-headings, fenced code, and four inline forms.
#
# Not a Markdown library, and not an accident. The text here is whatever the
# user said during a design walkthrough, which is to say arbitrary input being
# turned into markup -- so it is escaped first and decorated afterwards, and the
# only tags that can reach the page are the ones named below. A full parser
# would be a larger attack surface for a document whose entire value is that it
# opens from a file:// URL on somebody's laptop with no network behind it.
_INLINE = (
    (re.compile(r"`([^`]+)`"), r"<code>\1</code>"),
    (re.compile(r"\*\*([^*]+)\*\*"), r"<b>\1</b>"),
    (re.compile(r"(?<![\w*])\*([^*\n]+)\*(?![\w*])"), r"<em>\1</em>"),
)
_LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")


def _inline(text):
    out = E(text)
    for pattern, repl in _INLINE:
        out = pattern.sub(repl, out)
    # Escaping already neutered anything hostile in the href; this only has to
    # keep a quote from closing the attribute early.
    return _LINK.sub(
        lambda m: '<a href="%s" rel="noreferrer noopener">%s</a>'
                  % (m.group(2).replace('"', "%22"), m.group(1)), out)


def md(text):
    """Markdown in, markup out. Unrecognised syntax survives as literal text."""
    lines = (text or "").replace("\r\n", "\n").split("\n")
    out, buf, items, ordered, fence = [], [], [], False, None

    def flush_para():
        if buf:
            out.append("<p>%s</p>" % _inline(" ".join(buf).strip()))
            del buf[:]

    def flush_list():
        if items:
            tag = "ol" if ordered else "ul"
            out.append("<%s>%s</%s>"
                       % (tag, "".join("<li>%s</li>" % _inline(i)
                                       for i in items), tag))
            del items[:]

    for line in lines:
        if line.strip().startswith("```"):
            if fence is None:
                flush_para()
                flush_list()
                fence = []
            else:
                out.append("<pre><code>%s</code></pre>"
                           % E("\n".join(fence)))
                fence = None
            continue
        if fence is not None:
            fence.append(line)
            continue
        stripped = line.strip()
        if not stripped:
            flush_para()
            flush_list()
            continue
        heading = re.match(r"^(#{2,5})\s+(.*)$", stripped)
        if heading:
            flush_para()
            flush_list()
            out.append("<h4>%s</h4>" % _inline(heading.group(2)))
            continue
        bullet = re.match(r"^[-*+]\s+(.*)$", stripped)
        number = re.match(r"^\d+[.)]\s+(.*)$", stripped)
        if bullet or number:
            flush_para()
            want_ordered = bool(number)
            if items and want_ordered != ordered:
                flush_list()
            ordered = want_ordered
            items.append((bullet or number).group(1))
            continue
        flush_list()
        buf.append(re.sub(r"^>\s?", "", stripped))
    if fence is not None:                       # an unclosed fence is still text
        out.append("<pre><code>%s</code></pre>" % E("\n".join(fence)))
    flush_para()
    flush_list()
    return "".join(out)


# ------------------------------------------------------------------ plates ---
def plate(svg, caption, label):
    return ('<figure class="plate" role="img" aria-label="%s">%s'
            '<figcaption>%s</figcaption></figure>'
            % (E(label), svg, caption))


def ladder_svg(here):
    """Four rising steps, one of them lit. The oldest diagram in the method and
    still the one that catches the most misunderstandings: people reliably
    describe an A3 system in A2 language, and seeing the step they are standing
    on next to the one above it is what makes them correct it."""
    w, base, step = 1000.0, 282.0, 240.0
    heights = (78, 126, 180, 238)
    parts = ['<svg viewBox="0 0 1000 330" xmlns="http://www.w3.org/2000/svg">']
    parts.append('<line x1="18" y1="282.5" x2="982" y2="282.5" '
                 'stroke="rgba(255,255,255,.18)" stroke-width="1"/>')
    for i, class_id in enumerate(CLASS_ORDER):
        x = 26 + i * step
        height = heights[i]
        y = base - height
        lit = class_id == here
        parts.append(
            '<rect x="%.1f" y="%.1f" width="212" height="%.1f" rx="12" '
            'fill="%s" stroke="%s" stroke-width="%s"/>'
            % (x, y, height,
               "rgba(140,198,237,.22)" if lit else "rgba(255,255,255,.055)",
               "#8CC6ED" if lit else "rgba(255,255,255,.13)",
               "2" if lit else "1"))
        parts.append(
            '<text x="%.1f" y="%.1f" fill="%s" font-size="15" '
            'font-weight="700" font-family="system-ui,sans-serif">%s</text>'
            % (x + 18, y + 30, "#FFFFFF" if lit else "#93A6C0",
               E(class_label(class_id))))
        parts.append(
            '<text x="%.1f" y="%.1f" fill="%s" font-size="11.5" '
            'font-family="Consolas,monospace">%s</text>'
            % (x + 18, y + 51, "#8CC6ED" if lit else "#6B7F9C", E(class_id)))
        parts.append(
            '<text x="%.1f" y="302" fill="%s" font-size="11.5" '
            'font-family="system-ui,sans-serif">%s</text>'
            % (x + 18, "#8CC6ED" if lit else "#6B7F9C",
               "bar L%d" % _AUTONOMY["required_level_by_class"].get(class_id, 3)))
        if lit:
            parts.append(
                '<path d="M%.1f %.1f l10 -16 l10 16 z" fill="#D81F26"/>'
                % (x + 86, y - 10))
            parts.append(
                '<text x="%.1f" y="%.1f" fill="#FFFFFF" font-size="12.5" '
                'font-weight="800" letter-spacing="2.2" text-anchor="middle" '
                'font-family="system-ui,sans-serif">YOU ARE HERE</text>'
                % (x + 106, y - 24))
    parts.append("</svg>")
    del w
    return "".join(parts)


def blast_svg(scope, tier):
    """Agency scope across, consequence tier up, one cell marked.

    Two axes rather than one number, because they fail differently. Scope is how
    far the system runs before a human sees it again; tier is what it costs when
    that run was wrong. A system can be extreme on one and trivial on the other,
    and a single risk score hides exactly that."""
    x0, y0, cw, ch = 196.0, 34.0, 186.0, 76.0
    parts = ['<svg viewBox="0 0 1000 420" xmlns="http://www.w3.org/2000/svg">']
    for row, tier_name in enumerate(reversed(TIER_ORDER)):
        y = y0 + row * ch
        parts.append(
            '<text x="180" y="%.1f" text-anchor="end" fill="%s" font-size="12.5" '
            'font-weight="%s" font-family="system-ui,sans-serif">%s</text>'
            % (y + ch / 2 + 4, "#DDE6F2" if tier_name == tier else "#6B7F9C",
               "700" if tier_name == tier else "400", E(tier_name)))
        for col, scope_name in enumerate(SCOPE_ORDER):
            x = x0 + col * cw
            # Heat rises with both axes. It is drawn, not computed into a score:
            # the cell says where the design sits, nothing claims a number.
            heat = (col + (3 - row)) / 6.0
            marked = scope_name == scope and tier_name == tier
            parts.append(
                '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="9" '
                'fill="rgba(216,31,38,%.3f)" stroke="%s" stroke-width="%s"/>'
                % (x + 4, y + 4, cw - 8, ch - 8, 0.05 + heat * 0.30,
                   "#8CC6ED" if marked else "rgba(255,255,255,.09)",
                   "2.5" if marked else "1"))
            if marked:
                parts.append(
                    '<circle cx="%.1f" cy="%.1f" r="9" fill="none" '
                    'stroke="#8CC6ED" stroke-width="2.5"/>'
                    % (x + cw / 2, y + ch / 2))
                parts.append(
                    '<circle cx="%.1f" cy="%.1f" r="3.6" fill="#8CC6ED"/>'
                    % (x + cw / 2, y + ch / 2))
    for col, scope_name in enumerate(SCOPE_ORDER):
        x = x0 + col * cw
        lit = scope_name == scope
        parts.append(
            '<text x="%.1f" y="358" text-anchor="middle" fill="%s" '
            'font-size="13" font-weight="%s" font-family="Consolas,monospace">'
            '%s</text>'
            % (x + cw / 2, "#8CC6ED" if lit else "#6B7F9C",
               "700" if lit else "400", E(scope_name)))
        parts.append(
            '<text x="%.1f" y="378" text-anchor="middle" fill="%s" '
            'font-size="10.5" font-family="system-ui,sans-serif">%s</text>'
            % (x + cw / 2, "#DDE6F2" if lit else "#6B7F9C",
               E(_AUTONOMY["agency_scope"][scope_name].rstrip("."))))
    parts.append(
        '<text x="180" y="402" text-anchor="end" fill="#6B7F9C" font-size="10.5" '
        'letter-spacing="1.6" font-family="system-ui,sans-serif">'
        'COST OF BEING WRONG</text>')
    parts.append(
        '<text x="%.1f" y="402" text-anchor="middle" fill="#6B7F9C" '
        'font-size="10.5" letter-spacing="1.6" '
        'font-family="system-ui,sans-serif">HOW FAR IT RUNS UNWATCHED</text>'
        % (x0 + 2 * cw))
    parts.append("</svg>")
    return "".join(parts)


def loop_svg():
    """Design, build, assess, and back. Drawn because the single most common
    thing a client does with a maturity canvas is use it once, at the end, as a
    report card -- which is the one use that cannot change an outcome."""
    nodes = (
        ("1", "Design", "/design-my-pipeline", "this document"),
        ("2", "Build", "a fresh Claude session", "PIPELINE-SPEC.md"),
        ("3", "Assess", "/harness-eval", "the scored gap"),
    )
    parts = ['<svg viewBox="0 0 1000 340" xmlns="http://www.w3.org/2000/svg">']
    for i, (n, title, how, out) in enumerate(nodes):
        x = 26 + i * 330
        parts.append(
            '<rect x="%.1f" y="40" width="288" height="124" rx="16" '
            'fill="rgba(255,255,255,.055)" stroke="%s" stroke-width="%s"/>'
            % (x, "#8CC6ED" if i == 0 else "rgba(255,255,255,.13)",
               "2" if i == 0 else "1"))
        parts.append(
            '<text x="%.1f" y="72" fill="#6B7F9C" font-size="11.5" '
            'font-weight="800" letter-spacing="2.4" '
            'font-family="system-ui,sans-serif">STEP %s</text>' % (x + 20, n))
        parts.append(
            '<text x="%.1f" y="104" fill="#FFFFFF" font-size="21" '
            'font-weight="800" font-family="system-ui,sans-serif">%s</text>'
            % (x + 20, E(title)))
        parts.append(
            '<text x="%.1f" y="128" fill="#8CC6ED" font-size="12.5" '
            'font-family="Consolas,monospace">%s</text>' % (x + 20, E(how)))
        parts.append(
            '<text x="%.1f" y="150" fill="#93A6C0" font-size="12" '
            'font-family="system-ui,sans-serif">produces %s</text>'
            % (x + 20, E(out)))
        if i < len(nodes) - 1:
            ax = x + 294
            parts.append(
                '<path d="M%.1f 102 h26" stroke="rgba(255,255,255,.35)" '
                'stroke-width="2" fill="none"/>' % ax)
            parts.append('<path d="M%.1f 102 l-9 -6 v12 z" fill="#8CC6ED"/>'
                         % (ax + 30))
    parts.append(
        '<path d="M960 170 v58 q0 18 -18 18 H62 q-18 0 -18 -18 v-58" '
        'stroke="#D81F26" stroke-width="2" fill="none" stroke-dasharray="7 6"/>')
    parts.append('<path d="M44 176 l-6 10 h12 z" fill="#D81F26"/>')
    parts.append(
        '<text x="500" y="276" text-anchor="middle" fill="#FFFFFF" '
        'font-size="13.5" font-weight="700" font-family="system-ui,sans-serif">'
        'the gap between what was designed and what was delivered</text>')
    parts.append(
        '<text x="500" y="300" text-anchor="middle" fill="#93A6C0" '
        'font-size="12" font-family="system-ui,sans-serif">'
        'measurable, because both ends read the same %d-dimension canvas at the '
        'same bar</text>' % canvas.N_DIMENSIONS)
    parts.append("</svg>")
    return "".join(parts)


# ------------------------------------------------------------------ frames ---
def f_cover(design, bar, today, gaps):
    profile = design.get("profile") or {}
    name = design.get("name") or design.get("design_id") or "Unnamed pipeline"
    stats = "".join([
        num(bar["n_gates"], "gates at %s" % bar["gate_bar"], "on-dark"),
        num(canvas.N_DIMENSIONS, "dimensions designed against", "on-dark"),
        num(len(design.get("decisions") or {}), "sections captured", "on-dark"),
        num(len(design.get("open_decisions") or []), "decisions left open",
            "alarm" if design.get("open_decisions") else "on-dark"),
    ])
    warn = ""
    if gaps:
        warn = ('<div class="hole"><b>This design is not finished.</b>'
                '<p>%d required section%s unfilled: %s. Each is drawn in place '
                'below. Nothing that depends on them should be built yet -- a '
                'builder that infers them produces a system nobody chose.</p>'
                '</div>'
                % (len(gaps), "" if len(gaps) == 1 else "s are",
                   ", ".join("\u00a7%d" % n for n, _ in gaps)))
    body = (
        '<p class="kick">%s</p>'
        '<h1>%s</h1>'
        '<p class="who">%s</p>'
        '<p class="meta">Designed %s against the %s Agentic Solution Health '
        'Check: %d dimensions, %d clusters, %d go-live gates, reference data '
        '<code>%s</code>.</p>'
        '<p class="meta">Autonomy <code>%s</code> &middot; agency scope '
        '<code>%s</code> &middot; consequence <code>%s</code> &middot; bar '
        '<b>%s on every gate</b>, L%d floor elsewhere</p>'
        '%s'
        '<div class="stats">%s</div>'
        '<p class="hint">Scroll to read it in order &middot; <kbd>/</kbd> to '
        'find any frame or dimension by name &middot; <kbd>PgDn</kbd> / '
        '<kbd>PgUp</kbd> to step frame by frame &middot; every frame has its '
        'own link in the address bar, so one can be shared on its own.</p>'
        % (E(KICKER), E(name), E("a pipeline design, not an assessment"),
           E(today.isoformat()), E(VENDOR), canvas.N_DIMENSIONS,
           len(canvas.CLUSTER_KEYS), bar["n_gates"],
           E(str(bar["reference_data_version"])),
           E(str(profile.get("autonomy_class_observed") or "--")),
           E(str(profile.get("agency_scope") or "--")),
           E(str(profile.get("consequence_tier") or "--")),
           E(bar["gate_bar"]), bar["floor"], warn, stats))
    return ("The system", "Cover", body, {"plain": True})


def f_howto(design, gaps):
    rows = [
        ("This page", "Everything you decided, drawn. Read it, correct it, "
         "share it. It is one HTML file with nothing behind it -- no server, "
         "no network, no tracking -- so it works from a USB stick and it "
         "prints."),
        ("<code>PIPELINE-SPEC.md</code>", "The same record written for a "
         "machine. Hand it to a <b>fresh</b> Claude Code session in the "
         "project directory. Fresh is the point: the spec is written to be "
         "self-contained, and handing it to the session that produced it "
         "would hide any gap in it behind the conversation."),
        ("What is derived", "The bar, the emphasis and every acceptance "
         "criterion are computed from the canvas and your profile. They are "
         "not opinions and they are not editable here -- change the profile "
         "and they change."),
        ("What is yours", "Every section of prose is quoted exactly as it was "
         "recorded. Nothing has been summarised, because a paraphrase of a "
         "decision is a second version of it."),
    ]
    body = ('<p class="lede">Two artefacts came out of that conversation and '
            'they are for different readers.</p>'
            '<div class="grid g2">%s</div>'
            % "".join('<div class="panel"><h4>%s</h4><p class="small">%s</p>'
                      '</div>' % (what, why) for what, why in rows))
    if gaps:
        body += ('<div class="hole"><b>%d required section%s still unfilled.'
                 '</b><p>%s. They are drawn as holes further down rather than '
                 'quietly skipped, because a spec that fills a gap with a '
                 'sensible default produces a system built on an assumption '
                 'nobody saw.</p></div>'
                 % (len(gaps), "" if len(gaps) == 1 else "s are",
                    ", ".join("\u00a7%d %s" % (n, dict(gen_spec.SECTIONS)[n])
                              for n, _ in gaps)))
    else:
        body += ('<div class="panel good"><h4>Every required section is '
                 'filled.</h4><p class="small">That is necessary, not '
                 'sufficient. The open decisions near the end are the ones '
                 'worth re-reading before anybody builds.</p></div>')
    return ("The system", "How to read this", body,
            {"eyebrow": "Start here",
             "sub": "two artefacts, two readers"})


def f_ladder(design, bar):
    here = bar["autonomy_class"]
    caption = (
        '<b>%s.</b> %s %s'
        % (E(class_label(here)), E(class_definition(here)), E(class_blast(here))))
    body = (
        '<p class="lede">The class is not a label. It sets the bar on all %d '
        'gates, decides which of the %d dimensions are load-bearing for this '
        'build, and is the single fact the rest of this document is computed '
        'from.</p>'
        '%s'
        '<div class="panel tint"><h4>Why the bar moves with the class</h4>'
        '<p class="small">%s</p></div>'
        % (bar["n_gates"], canvas.N_DIMENSIONS,
           plate(ladder_svg(here), caption,
                 "Autonomy ladder, four classes, %s highlighted"
                 % class_label(here)),
           E(_AUTONOMY["required_level_by_class"]["why"])))
    return ("The system", "The autonomy ladder", body,
            {"eyebrow": "Fact one of four",
             "sub": "what this system is allowed to do"})


def f_blast(design, bar):
    profile = design.get("profile") or {}
    scope = profile.get("agency_scope")
    tier = profile.get("consequence_tier")
    uplift = _AUTONOMY["consequence_tier_uplift"].get(tier, 0)
    if scope and tier:
        caption = (
            'Scope <b>%s</b> \u2014 %s Consequence tier <b>%s</b>, which %s '
            'the gate bar%s.'
            % (E(scope), E(_AUTONOMY["agency_scope"][scope]), E(tier),
               "lifts" if uplift else "does not lift",
               " by %d" % uplift if uplift else ""))
    else:
        caption = ('<b>Not recorded.</b> The grid is drawn with nothing marked '
                   'on it, which is the honest rendering: nobody said where '
                   'this system sits.')
    body = (
        '<p class="lede">Two axes rather than one score. How far the system '
        'runs before a human sees it again is a different question from what '
        'it costs when that run was wrong, and a single risk number hides '
        'exactly the case where one is extreme and the other trivial.</p>'
        '%s'
        '<div class="panel tint"><h4>Why the tier can raise the bar on its '
        'own</h4><p class="small">%s</p></div>'
        % (plate(blast_svg(scope, tier), caption,
                 "Blast radius grid: agency scope against consequence tier"),
           E(_AUTONOMY["consequence_tier_uplift"]["why"])))
    return ("The system", "Blast radius", body,
            {"eyebrow": "Facts two and three",
             "sub": "how far a wrong answer travels"})


def f_shape(design):
    profile = design.get("profile") or {}
    tiles = []
    for key, label, when_on, when_off in SWITCHES:
        on = bool(profile.get(key))
        tiles.append(
            '<div class="sw %s"><p class="st"><i></i>%s</p><h4>%s</h4>'
            '<p>%s</p></div>'
            % ("on" if on else "off", "yes" if on else "no", E(label),
               E(when_on if on else when_off)))
    lit = sum(1 for key, _, _, _ in SWITCHES if profile.get(key))
    body = (
        '<p class="lede">Six switches. They are the whole of what makes one '
        'agentic pipeline a different design problem from another, which is '
        'why they are asked before anything else and why <b>%d of %d</b> '
        'being on is a more useful description of this system than any '
        'paragraph about it.</p>'
        '<div class="board">%s</div>'
        '<p class="tiny">The unlit tiles carry as much weight as the lit ones. '
        '"This system does not touch personal data" is a decision that has to '
        'stay true, and the dimension it satisfies is satisfied by evidence '
        'that it is still true \u2014 not by nobody having asked.</p>'
        % (lit, len(SWITCHES), "".join(tiles)))
    return ("The system", "The shape of it", body,
            {"eyebrow": "Fact four of four",
             "sub": "what this system actually touches"})


def f_gates(design, bar):
    tiles = []
    for i, dim_id in enumerate(canvas.GATE_IDS):
        dim = canvas.DIMENSIONS[dim_id]
        rung = canvas.LADDER[bar["gate_levels"][dim_id]]
        tiles.append(
            '<div class="gt" style="--d:%.2fs"><p class="gnum">D%d</p>'
            '<p class="gname">%s</p>'
            '<p class="glv"><b>L%d</b> %s</p>'
            '<p class="gres">%s</p></div>'
            % (0.05 * i, dim_id, E(dim["name"]),
               bar["gate_levels"][dim_id], E(rung["label"]),
               E(rung["enforcement"])))
    body = (
        '<p class="lede">A gate is a dimension where falling short is either '
        'unrecoverable or undetectable. All %d have to reach the bar before '
        'this goes live, whatever the other %d score \u2014 there is no '
        'averaging, and a strong cluster does not buy a weak gate.</p>'
        '<div class="gates">%s</div>'
        '<div class="panel warn"><h4>%s</h4><p class="small">%s</p></div>'
        '<p class="tiny">Every other dimension holds at the canvas floor, '
        'L%d. L5 is directional and is never a target: a design that aims at '
        'it is aiming past the bar at something the instrument does not score '
        'you against.</p>'
        % (bar["n_gates"], canvas.N_DIMENSIONS - bar["n_gates"],
           "".join(tiles),
           E("%s on every gate" % bar["gate_bar"]),
           E(canvas.LADDER[max(bar["gate_levels"].values())]["definition"]),
           bar["floor"]))
    return ("The bar", "The bar this sets", body,
            {"eyebrow": "The go-live condition",
             "sub": "%d gates, %s, no exceptions"
                    % (bar["n_gates"], bar["gate_bar"])})


def f_emphasis(design):
    emph = designspec.emphasis(design)
    columns = []
    for key in canvas.CLUSTER_KEYS:
        meta = [c for c in canvas.CANVAS["clusters"] if c["key"] == key][0]
        tiles = []
        for dim_id in canvas.CLUSTER_DIMS[key]:
            dim = canvas.DIMENSIONS[dim_id]
            level, why = emph[dim_id]
            tiles.append(
                '<div class="etile %s" title="%s"><span class="en">d%d</span>'
                '<span class="ex">%s</span>%s</div>'
                % (level, E(why), dim_id, E(dim["name"]),
                   '<span class="eg">GATE</span>' if dim["gate"] else ""))
        columns.append('<div class="ecol"><h4>%s</h4><p>%s</p>%s</div>'
                       % (E(meta["label"]), E(meta["note"]), "".join(tiles)))

    deep = [d for d, (lvl, _) in sorted(emph.items())
            if lvl == designspec.DEEP]
    confirm = [d for d, (lvl, _) in sorted(emph.items())
               if lvl == designspec.CONFIRM]
    detail = ""
    if deep:
        detail += ('<div class="panel"><h4>Go deep here \u2014 %d of %d</h4>'
                   '<p class="small">Derived from the four facts above, not '
                   'chosen by hand. Each line is the reason the profile made '
                   'this dimension load-bearing.</p><ul class="crits">%s</ul>'
                   '</div>'
                   % (len(deep), canvas.N_DIMENSIONS,
                      "".join('<li><span class="tag t-anchor">d%d</span>'
                              '<span><b>%s</b> \u2014 %s</span></li>'
                              % (d, E(canvas.DIMENSIONS[d]["name"]),
                                 E(emph[d][1])) for d in deep)))
    if confirm:
        detail += ('<div class="panel warn"><h4>Applicability unconfirmed '
                   '\u2014 %d</h4><p class="small">The profile suggests these '
                   'may not apply. They are listed rather than dropped, '
                   'because a design that silently omits a dimension reads as '
                   'complete when it is not.</p><ul class="crits">%s</ul>'
                   '</div>'
                   % (len(confirm),
                      "".join('<li><span class="tag t-level">d%d</span>'
                              '<span><b>%s</b> \u2014 %s</span></li>'
                              % (d, E(canvas.DIMENSIONS[d]["name"]),
                                 E(emph[d][1])) for d in confirm)))
    body = (
        '<p class="lede">Every pipeline is different, and this is where the '
        'difference is. All %d dimensions apply to every system; how hard this '
        'one has to go at each is computed from the profile, so no two designs '
        'produce the same board.</p>'
        '<div class="eboard">%s</div>'
        '<p class="ekey"><span><i class="k-deep"></i>deep \u2014 load-bearing '
        'for this build</span><span><i class="k-standard"></i>standard \u2014 '
        'a gate, in scope whatever else is true</span>'
        '<span><i class="k-light"></i>light \u2014 design it, do not dwell</span>'
        '<span><i class="k-confirm"></i>confirm \u2014 may not apply, nobody '
        'said</span></p>'
        '%s'
        % (canvas.N_DIMENSIONS, "".join(columns), detail))
    return ("The bar", "Where this has to be strongest", body,
            {"eyebrow": "The part that is yours alone",
             "sub": "%d of %d dimensions are load-bearing here"
                    % (len(deep), canvas.N_DIMENSIONS)})


_SECTION_EYEBROW = {
    1: "What and why", 2: "What and why", 4: "The work", 5: "The work",
    6: "What it touches", 7: "What it touches", 8: "How it is built",
    9: "How it is built", 10: "How it is built", 11: "Running it",
    12: "Running it",
}


def f_section(design, number):
    """One spec section, quoted. Sections 3 and 13 are drawn elsewhere."""
    title = dict(gen_spec.SECTIONS)[number]
    captured = (design.get("decisions") or {}).get(str(number)) or ""
    if captured.strip():
        body = '<div class="said">%s</div>' % md(captured)
    elif number in gen_spec.REQUIRED:
        body = ('<div class="hole"><b>Not captured \u2014 this design is '
                'incomplete.</b><p>This section must state: %s. The design '
                'session did not reach it. Do not infer it from the rest of '
                'the document: ask, then record it before building.</p></div>'
                % E(gen_spec.REQUIRED[number]))
    else:
        body = ('<div class="panel"><h4>Nothing recorded here.</h4>'
                '<p class="small">Treat it as an open question rather than as '
                '"nothing to say". It is not a required section, so the spec '
                'is still buildable \u2014 but a builder will make its own '
                'choice here, and you will not have seen it.</p></div>')
    return ("The design", "%d. %s" % (number, title), body,
            {"eyebrow": _SECTION_EYEBROW.get(number, "The design"),
             "lede": E(gen_spec._PURPOSE[number])})


def f_acceptance(design, key):
    """The acceptance criteria for one cluster.

    Split by cluster rather than shown as one list of 23. The whole set is
    roughly 150 criteria and reads as a wall; four frames of six-ish is the
    same content at a size somebody will actually check their work against.
    """
    meta = [c for c in canvas.CANVAS["clusters"] if c["key"] == key][0]
    emph = designspec.emphasis(design)
    blocks = []
    anchors = levels = 0
    for dim_id in canvas.CLUSTER_DIMS[key]:
        block = designspec.criteria(design, dim_id)
        level, why = emph[dim_id]
        pills = []
        if block["gate"]:
            pills.append('<span class="pill gate">GATE</span>')
        pills.append('<span class="pill lvl">L%d</span>' % block["bar"])
        if level == designspec.DEEP:
            pills.append('<span class="pill conf c-confirmed">load-bearing'
                         '</span>')
        if level == designspec.CONFIRM:
            pills.append('<span class="pill conf c-plausible">applicability '
                         'unconfirmed</span>')
        crits = []
        for crit in block["criteria"]:
            concrete = crit["concrete"]
            anchors += 1 if concrete else 0
            levels += 0 if concrete else 1
            crits.append(
                '<li><span class="tag %s">%s</span><span>%s</span></li>'
                % ("t-anchor" if concrete else "t-level",
                   "anchor" if concrete else "level", E(crit["text"])))
        blocks.append(
            '<details class="dim%s" id="d%02d"><summary>'
            '<span class="dnum">d%d</span>'
            '<span class="dcell"><span class="dname">%s</span>'
            '<span class="dmeta">%s</span></span>'
            '<span class="tiny">%s</span>'
            '<span class="delta"><b>L%d</b><em>the bar</em></span>'
            '</summary><div class="dimbody">'
            '<h5>Why it matters here</h5><p>%s</p>'
            '<h5>Built to the bar means</h5><ul class="crits">%s</ul>'
            '<h5>Evidence to produce</h5><p>%s</p></div></details>'
            % (" is-gate" if block["gate"] else "", dim_id, dim_id,
               E(block["name"]), "".join(pills), E(block["question"]),
               block["bar"], E(why), "".join(crits), E(block["evidence"])))
    body = (
        '<p class="lede">%s \u2014 %s. %d dimensions, %d criteria. Open one to '
        'see what the builder has to be able to show.</p>'
        '<div class="cgroup">%s</div>'
        '<p class="tiny"><b>anchor</b> criteria come from the canvas in build '
        'language and are directly checkable. <b>level</b> criteria are the '
        'maturity definition at the bar, written for an assessor \u2014 treat '
        'those as the standard to meet and work out the concrete test for this '
        'system. This cluster: %d anchor, %d level.</p>'
        % (E(meta["label"]), E(meta["note"].lower()),
           len(canvas.CLUSTER_DIMS[key]), anchors + levels,
           "".join(blocks), anchors, levels))
    return ("Acceptance", "Acceptance \u2014 %s" % meta["label"], body,
            {"eyebrow": "Derived from the canvas",
             "sub": "the builder checks itself against these"})


def f_open(design):
    open_items = list(design.get("open_decisions") or [])
    unconfirmed = designspec.unconfirmed(design)
    body = ['<p class="lede">%s</p>' % E(gen_spec._PURPOSE[gen_spec.OPEN_SECTION])]
    if not open_items and not unconfirmed:
        body.append(
            '<div class="panel warn"><h4>Nothing is recorded as open.</h4>'
            '<p class="small">That is unusual for a first pass. If the design '
            'session moved quickly it is worth asking what was assumed rather '
            'than decided \u2014 an assumption nobody wrote down is the thing '
            'the assessment at the other end of this loop most often '
            'finds.</p></div>')
    if open_items:
        rows = []
        for item in open_items:
            if isinstance(item, dict):
                rows.append('<li><span class="tag t-level">open</span>'
                            '<span><b>%s</b>%s</span></li>'
                            % (E(str(item.get("title", "Decision"))),
                               " \u2014 " + E(str(item.get("detail", "")))
                               if item.get("detail") else ""))
            else:
                rows.append('<li><span class="tag t-level">open</span>'
                            '<span>%s</span></li>' % E(str(item)))
        body.append('<div class="panel warn"><h4>Raised and left open '
                    '\u2014 %d</h4><p class="small">Each of these is a real '
                    'choice that was put to you and deliberately not settled. '
                    'An open decision carrying your name is worth more than an '
                    'assumption carrying ours.</p><ul class="crits">%s</ul>'
                    '</div>' % (len(open_items), "".join(rows)))
    if unconfirmed:
        body.append(
            '<div class="panel"><h4>Applicability not confirmed \u2014 %d'
            '</h4><p class="small">The profile suggests these may not apply, '
            'but nobody confirmed it.</p><ul class="crits">%s</ul></div>'
            % (len(unconfirmed),
               "".join('<li><span class="tag t-level">d%d</span>'
                       '<span><b>%s</b> \u2014 %s</span></li>'
                       % (i["dimension_id"], E(i["name"]), E(i["question"]))
                       for i in unconfirmed)))
    return ("What next", "Open decisions", "".join(body),
            {"eyebrow": "The most valuable page here",
             "sub": "what nobody has decided yet"})


def f_loop(design, gaps):
    steps = [
        ("Hand <code>PIPELINE-SPEC.md</code> to a <b>fresh</b> Claude Code "
         "session", "In the project directory, with nothing else in context. "
         "Fresh is the point: the spec is written to be self-contained, and "
         "the session that produced it would fill any gap from memory without "
         "telling you."),
        ("Close the open decisions as they come up",
         "The spec tells the builder to ask rather than assume wherever a "
         "decision is open. Those questions are the design continuing, not "
         "the spec failing."),
        ("Run <code>/harness-eval</code> on the built system",
         "It scores the same %d dimensions at the same bar this design was "
         "written against, so the gap between intended and delivered is "
         "measurable rather than arguable." % canvas.N_DIMENSIONS),
    ]
    body = ('<p class="lede">A maturity canvas used once, at the end, is a '
            'report card. Used at both ends it is a control loop \u2014 and '
            'it is only a loop because the bar in this document and the bar '
            'in the assessment are computed by the same function over the '
            'same canvas.</p>'
            + plate(loop_svg(),
                    'Design and assessment read one canvas. The dashed return '
                    'is the only part that makes it worth doing.',
                    "The design-build-assess loop")
            + '<div class="grid g3">%s</div>'
            % "".join('<div class="panel"><h4>%s</h4><p class="small">%s</p>'
                      '</div>' % (what, why) for what, why in steps))
    # The first message, written out rather than characterised. A reader who
    # has scrolled this far is about to close the tab and go and build
    # something, and "hand it to a fresh session" is vaguer than it sounds: a
    # capable model told only that will build everything at once from whichever
    # sections read most concretely, which is how the riskiest assumption ends
    # up tested last. Advice about what to say gets paraphrased. A block gets
    # pasted. The same text is in the spec's own "Start here".
    name = design.get("name") or design.get("design_id") or "this pipeline"
    body += (
        '<h3>The first thing to say to it</h3>'
        '<p class="small">Paste this into the fresh session. It is in the spec '
        'too, under <b>Start here</b>.</p>'
        '<pre class="paste">%s</pre>'
        % E("Read PIPELINE-SPEC.md. It is the build brief for %s.\n\n"
            "Build it in the order section %d gives, not all at once \u2014 "
            "that order exists so the riskiest assumption is tested first.\n\n"
            "Section %d lists decisions nobody has made. Ask me about each one "
            "when you reach it. Do not pick a default and carry on.\n\n"
            "Section %d is the acceptance criteria. Check your work against it "
            "before you hand anything back, and tell me which criteria you "
            "could not meet rather than which you could."
            % (name, gen_spec.BUILD_ORDER_SECTION, gen_spec.OPEN_SECTION,
               gen_spec.ACCEPTANCE_SECTION)))
    if gaps:
        body += ('<div class="hole"><b>Do this first.</b><p>%d required '
                 'section%s still unfilled. Run <code>/design-my-pipeline</code> '
                 'again to resume this design and close them before handing '
                 'anything to a builder.</p></div>'
                 % (len(gaps), " is" if len(gaps) == 1 else "s are"))
    return ("What next", "What happens now", body,
            {"eyebrow": "The other half of the loop",
             "sub": "design, build, assess, repeat"})


# ---------------------------------------------------------------- assembly ---
def frames(design, today=None):
    today = today or datetime.date.today()
    bar = designspec.bar_summary(design)
    gaps = gen_spec.missing(design)
    raw = [
        f_cover(design, bar, today, gaps),
        f_howto(design, gaps),
        f_ladder(design, bar),
        f_blast(design, bar),
        f_shape(design),
        f_gates(design, bar),
        f_emphasis(design),
    ]
    raw += [f_section(design, n) for n, _ in gen_spec.SECTIONS
            if n not in (gen_spec.BAR_SECTION, gen_spec.ACCEPTANCE_SECTION,
                         gen_spec.OPEN_SECTION)]
    raw += [f_acceptance(design, key) for key in canvas.CLUSTER_KEYS]
    raw += [f_open(design), f_loop(design, gaps)]
    return raw


def render(design, today=None):
    """The whole page, as one string."""
    if not design.get("profile"):
        raise SystemExit(
            "this design has no profile, so there is no bar and nothing to "
            "draw. Call set_design_profile first -- the autonomy class is the "
            "fact every other thing on the page is computed from.")
    slides = deck_shell.assemble(frames(design, today), SECTION_INTRO)
    name = design.get("name") or design.get("design_id") or "Unnamed pipeline"
    bar = designspec.bar_summary(design)
    return deck_shell.page(
        slides,
        title=TITLE, subject=name, client=VENDOR, kicker=KICKER,
        footmark=FOOTMARK,
        description="Agentic pipeline design for %s. Autonomy %s, %d gates at "
                    "%s, %d dimensions."
                    % (name, bar["autonomy_class"], bar["n_gates"],
                       bar["gate_bar"], canvas.N_DIMENSIONS),
        css=deck_theme.css(extra=deck_theme.PIPELINE),
        js=deck_theme.JS,
        palette_hint="Find a frame or a dimension",
        palette_foot="searches every frame title and all %d dimension names"
                     % canvas.N_DIMENSIONS)


def _flag(name, default=None):
    argv = sys.argv[1:]
    if name in argv:
        i = argv.index(name)
        if i + 1 < len(argv):
            return argv[i + 1]
    return default


def main():
    path = _flag("--design")
    if not path:
        raise SystemExit(
            "usage: python engine/gen_pipeline.py --design <design.json> "
            "[--out <dir>]\nThe design record is the JSON file the MCP server "
            "wrote; `export_spec` returns its absolute path as `design_file`.")
    with open(path, encoding="utf-8") as handle:
        design = json.load(handle)
    out_dir = _flag("--out", ".")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, OUT_NAME)
    page = render(design)

    # Written only after the page is whole. Every dimension has to be on it:
    # the one failure this generator could have that nobody would notice is
    # quietly dropping a dimension out of the acceptance criteria, which would
    # produce a shorter, better-looking, wrong document.
    absent = [d for d in canvas.DIMENSIONS if 'id="d%02d"' % d not in page]
    if absent:
        raise SystemExit("dimensions missing from the page: %r" % absent)

    with open(out, "w", encoding="utf-8") as handle:
        handle.write(page)
    print("%s  %d chars  %d frames  %d dimensions"
          % (out, len(page), len(deck_shell.assemble(frames(design),
                                                     SECTION_INTRO)),
             canvas.N_DIMENSIONS))
    return 0


if __name__ == "__main__":
    sys.exit(main())
