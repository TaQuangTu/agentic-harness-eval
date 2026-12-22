"""Generates the README's SVG frames.

No script, no external font, no network reference -- so the frames render
inside GitHub's <img> sanitiser and inside an offline clone. One frame
(session.svg) animates, and does it with a declarative stylesheet for the
same reason: a stylesheet is data, and `<img>` runs it where it would never
run a script.
Run from the repo root:  python assets/make_assets.py
"""
import io
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
CANVAS = os.path.join(HERE, os.pardir, "plugins", "agentic-harness-eval",
                      "server", "canvas.json")
README = os.path.join(HERE, os.pardir, "README.md")


def check_count():
    """How many checks the gate runs, read from the one place that is policed.

    This frame said 67 while the README said 104 -- a number about the repo,
    drawn into a picture, with nothing holding the two together. verify.py
    gates the README's figure against a live count, so the README badge is the
    nearest thing to a source of truth a static SVG can read.
    """
    with open(README, encoding="utf-8") as h:
        return re.search(r"consistency_checks-(\d+)-", h.read()).group(1)

FONT = ("-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,"
        "'Helvetica Neue',Arial,sans-serif")
MONO = "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,monospace"

INK = "#E9EDF7"
MUTE = "#8D97B5"
DIM = "#5C6689"
ACCENT = "#84D3FF"
BLUE = "#4A9BE8"
CRIT = "#FF5A5F"
HIGH = "#FF9F43"
MED = "#FFD93D"
LOW = "#8D97B5"
GREEN = "#3DDC84"
VIOLET = "#A78BFA"

CLUSTER_COLOUR = {
    "foundation": ACCENT,
    "governance": VIOLET,
    "delivery": BLUE,
    "outcomes": GREEN,
}
CLUSTER_LABEL = {
    "foundation": ("FOUNDATION", "Inputs"),
    "governance": ("GOVERNANCE", "Constraints"),
    "delivery": ("DELIVERY", "Execution"),
    "outcomes": ("OUTCOMES &amp; LEARNING", "Measurement"),
}


def esc(s):
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def wrap(s, width_px, size, ratio=0.54):
    """Greedy wrap using an average glyph width. Good enough for headings.

    `ratio` is glyph width as a fraction of the em, and 0.54 is mixed-case
    regular weight. UPPERCASE AT WEIGHT 800 IS NOT THAT -- it is nearer 0.68,
    because caps have no narrow x-height forms and the heavier cut adds
    sidebearing. Left at the default, a 19-character uppercase label measures
    as fitting a 194px column and paints about 226px, which is how a label
    walks out of its own card while the generator reports success.
    """
    per = size * ratio
    limit = max(1, int(width_px / per))
    words, lines, cur = s.split(), [], ""
    for w in words:
        trial = (cur + " " + w).strip()
        if len(trial) <= limit:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def txt(x, y, s, size=14, fill=INK, weight="400", anchor="start",
        font=FONT, spacing=None, opacity=None, pre=False):
    """`pre` keeps runs of spaces.

    SVG collapses them like HTML does, which is invisible everywhere except
    in monospace, where a run of spaces is how a column is made. Without it
    `verdict         Not ready` renders as `verdict Not ready` and the
    terminal frame loses the one thing that made it read as output.
    """
    a = ' text-anchor="%s"' % anchor if anchor != "start" else ""
    ls = ' letter-spacing="%s"' % spacing if spacing else ""
    op = ' opacity="%s"' % opacity if opacity else ""
    sp = ' xml:space="preserve"' if pre else ""
    return ('<text x="%s" y="%s" font-family="%s" font-size="%s" '
            'font-weight="%s" fill="%s"%s%s%s%s>%s</text>'
            % (x, y, font, size, weight, fill, a, ls, op, sp, s))


def rect(x, y, w, h, fill="none", stroke=None, rx=0, sw=1, opacity=None):
    st = ' stroke="%s" stroke-width="%s"' % (stroke, sw) if stroke else ""
    op = ' opacity="%s"' % opacity if opacity else ""
    return ('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s"%s%s/>'
            % (x, y, w, h, rx, fill, st, op))


def frame(w, h, body, defs=""):
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
        'viewBox="0 0 %d %d" role="img">\n'
        '<defs>\n'
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">\n'
        '  <stop offset="0" stop-color="#070A20"/>\n'
        '  <stop offset="0.55" stop-color="#0B1030"/>\n'
        '  <stop offset="1" stop-color="#101A45"/>\n'
        '</linearGradient>\n'
        '<linearGradient id="rule" x1="0" y1="0" x2="1" y2="0">\n'
        '  <stop offset="0" stop-color="%s"/>\n'
        '  <stop offset="1" stop-color="%s" stop-opacity="0"/>\n'
        '</linearGradient>\n'
        '%s</defs>\n'
        '%s\n'
        '%s\n</svg>\n' % (w, h, w, h, ACCENT, ACCENT, defs,
                          rect(0, 0, w, h, "url(#bg)"), body))


def card(x, y, w, h, stroke="#243063", fill="#0E1436", rx=14, sw=1.2):
    return rect(x, y, w, h, fill, stroke, rx, sw)


def kicker(x, y, s, fill=ACCENT):
    return txt(x, y, s, 12, fill, "700", spacing="2.6")


def arrow(x1, y, x2, colour=BLUE, head=True):
    out = ('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="%s" '
           'stroke-width="2"/>' % (x1, y, x2 - (7 if head else 0), y, colour))
    if head:
        out += ('<polygon points="%s,%s %s,%s %s,%s" fill="%s"/>'
                % (x2, y, x2 - 9, y - 5, x2 - 9, y + 5, colour))
    return out


def write(name, svg):
    p = os.path.join(HERE, name)
    io.open(p, "w", encoding="utf-8").write(svg)
    print("  %-22s %6d bytes" % (name, len(svg.encode("utf-8"))))


# --------------------------------------------------------------- 1. hero
def hero():
    W, H = 1280, 440
    b = []
    b.append(rect(0, 0, W, 5, ACCENT))
    b.append(kicker(64, 74, "AGENTIC HARNESS EVAL  ·  OPEN METHODOLOGY"))
    b.append(txt(64, 142, "Agentic Solution", 54, INK, "800"))
    b.append(txt(64, 200, "Health Check", 54, ACCENT, "800"))
    b.append(rect(64, 232, 220, 3, "url(#rule)"))

    q = ("Is this control written down, or does the system "
         "make the wrong action impossible?")
    for i, line in enumerate(wrap(q, 560, 19)):
        b.append(txt(64, 276 + i * 27, line, 19, MUTE, "400"))

    stats = [("23", "DIMENSIONS", ACCENT), ("8", "GO-LIVE GATES", CRIT),
             ("5", "MATURITY LEVELS", BLUE), ("4", "CLUSTERS", GREEN)]
    x = 700
    for n, lab, col in stats:
        b.append(card(x, 96, 128, 128, "#26326B"))
        b.append(rect(x, 96, 128, 4, col, rx=2))
        b.append(txt(x + 64, 168, n, 44, col, "800", anchor="middle"))
        b.append(txt(x + 64, 196, lab, 9.5, MUTE, "700",
                     anchor="middle", spacing="1.4"))
        x += 144

    b.append(rect(700, 256, 560, 1, "#26326B"))
    b.append(txt(700, 296, "The bar is L4 on every gate.", 17, INK, "700"))
    b.append(txt(700, 322, "L3 as the floor everywhere else.", 17, INK, "700"))
    b.append(txt(700, 358,
                 "A rule is written down. A constraint makes the wrong",
                 13.5, DIM))
    b.append(txt(700, 378,
                 "action impossible. Only the second is enforcement.",
                 13.5, DIM))

    b.append(txt(64, 396, "/harness-eval", 15, ACCENT, "600", font=MONO))
    b.append(txt(64 + 118, 396, "  score it", 13.5, DIM))
    b.append(txt(64, 418, "/health-check-artefacts", 15, ACCENT, "600",
                 font=MONO))
    b.append(txt(64 + 210, 418, "  build the deliverables", 13.5, DIM))
    return frame(W, H, "\n".join(b))


# ----------------------------------------------------------- 2. pipeline
def pipeline():
    W, H = 1280, 470
    b = []
    b.append(kicker(48, 52, "HOW IT WORKS"))
    b.append(txt(48, 86, "One record. Two artefacts. Nothing written twice.",
                 25, INK, "700"))

    b.append(card(48, 128, 180, 150, "#26326B"))
    b.append(txt(138, 168, "THE SOLUTION", 11, MUTE, "700",
                 anchor="middle", spacing="1.4"))
    for i, ln in enumerate(["repo · configs", "runtime logs",
                            "identity scopes", "the build team"]):
        b.append(txt(138, 196 + i * 22, ln, 13, INK, anchor="middle"))

    b.append(arrow(240, 203, 280))
    b.append(card(288, 118, 268, 170, ACCENT, "#0D1A3E", sw=1.6))
    b.append(txt(302, 146, "/harness-eval", 15, ACCENT, "700", font=MONO))
    b.append(rect(302, 158, 240, 1, "#26326B"))
    b.append(txt(302, 184, "evaluate-agentic-maturity", 13, INK, "600"))
    for i, ln in enumerate(["8 gates scored first",
                            "then the remaining 15",
                            "a finding for every gap"]):
        b.append(txt(302, 210 + i * 21, "·  " + ln, 12.5, MUTE))
    b.append(txt(302, 274, "writes ▸", 11, ACCENT, "700"))

    b.append(arrow(568, 203, 608))
    b.append(rect(616, 116, 196, 174, "#0A2A55", ACCENT, 14, 2.4))
    b.append(txt(714, 152, "RUN RECORD", 12, ACCENT, "800",
                 anchor="middle", spacing="1.6"))
    b.append(txt(714, 182, "one .json", 20, INK, "700", anchor="middle",
                 font=MONO))
    b.append(rect(666, 198, 96, 1, "#2E4E88"))
    for i, ln in enumerate(["every score", "every finding",
                            "every count"]):
        b.append(txt(714, 224 + i * 21, ln, 13, INK, anchor="middle"))
    b.append(txt(714, 278, "SINGLE SOURCE OF TRUTH", 9.5, ACCENT, "700",
                 anchor="middle", spacing="1.2"))

    b.append(arrow(824, 203, 864))
    b.append(card(872, 118, 262, 170, ACCENT, "#0D1A3E", sw=1.6))
    b.append(txt(886, 146, "/health-check-artefacts", 13.5, ACCENT, "700",
                 font=MONO))
    b.append(rect(886, 158, 234, 1, "#26326B"))
    b.append(txt(886, 184, "produce-health-check-artefacts", 12, INK, "600"))
    for i, ln in enumerate(["reads · never re-scores",
                            "build order enforced",
                            "gate fails the build"]):
        b.append(txt(886, 210 + i * 21, "·  " + ln, 12.5, MUTE))
    b.append(txt(886, 274, "◂ reads", 11, ACCENT, "700"))

    outs = [(872, "Word report", ".docx", BLUE),
            (1008, "Scroll story", ".html", GREEN)]
    for x, t1, t2, col in outs:
        b.append(card(x, 322, 126, 78, "#26326B"))
        b.append(rect(x, 322, 126, 3, col, rx=2))
        b.append(txt(x + 63, 352, t1, 12.5, INK, "600", anchor="middle"))
        b.append(txt(x + 63, 375, t2, 15, col, "700", anchor="middle",
                     font=MONO))
    b.append('<line x1="1003" y1="288" x2="935" y2="318" stroke="%s" '
             'stroke-width="2"/>' % BLUE)
    b.append('<line x1="1003" y1="288" x2="1071" y2="318" stroke="%s" '
             'stroke-width="2"/>' % GREEN)

    b.append(rect(48, 322, 780, 78, "#160E22", MED, 14, 1.6))
    b.append(txt(72, 352, "verify.py", 16, MED, "700", font=MONO))
    b.append(txt(72, 378, "%s consistency checks" % check_count(), 12.5, MUTE))
    b.append(txt(260, 352,
                 "Severity totals must agree across the record, the report "
                 "and the deck.", 13, INK))
    b.append(txt(260, 378,
                 "Every F-n, A-n and D-n cited must be a real row. Any "
                 "failure exits non-zero.", 13, MUTE))
    b.append(txt(72, 438,
                 "Fix the cause, never the check — silently loosening a gate "
                 "is the one failure mode nothing downstream can catch.",
                 13, DIM))
    return frame(W, H, "\n".join(b))


# ------------------------------------------------------------- 3. ladder
def ladder(rows):
    W, H = 1280, 560
    b = []
    b.append(kicker(48, 52, "THE LADDER  ·  THE SAME FIVE LEVELS FOR ALL 23"))
    b.append(txt(48, 88, "The label is not the point. "
                 "The enforcement column is the point.", 23, INK, "700"))

    cols = [CRIT, HIGH, MED, GREEN, VIOLET]
    x0, top, cw, gap = 48, 150, 228, 12

    # The bar rule is drawn first so the cards paint over it, and it stops at
    # the L4 card's right edge -- it marks the bar, it does not cross L5.
    bar_y = 470 - (90 + 3 * 52)
    bar_x2 = x0 + 4 * (cw + gap) - gap
    b.append('<line x1="40" y1="%s" x2="%s" y2="%s" stroke="%s" '
             'stroke-width="1.5" stroke-dasharray="7 6" opacity="0.45"/>'
             % (bar_y, bar_x2, bar_y, GREEN))
    b.append(txt(40, bar_y - 12, "L4 = THE GO-LIVE BAR", 10.5, GREEN, "800",
                 spacing="1.4"))

    for i, r in enumerate(rows):
        lvl = r["level"]
        col = cols[i]
        hgt = 90 + i * 52
        x = x0 + i * (cw + gap)
        y = 470 - hgt
        is_bar = lvl == 4
        b.append(rect(x, y, cw, hgt, "#0E1436",
                      col if is_bar else "#26326B", 12,
                      2.6 if is_bar else 1.2))
        b.append(rect(x, y, cw, 5, col, rx=2))
        b.append(txt(x + 18, y + 40, "L%d" % lvl, 30, col, "800"))
        for j, ln in enumerate(wrap(r["label"], cw - 36, 15)):
            b.append(txt(x + 18, y + 66 + j * 19, esc(ln), 15, INK, "700"))
        b.append(txt(x + 18, y + hgt - 16,
                     esc(r["enforcement"][:26]), 11, MUTE, "600"))
        if is_bar:
            b.append(txt(x + cw - 18, y + 36, "THE BAR", 10, col, "800",
                         anchor="end", spacing="1.4"))
        if lvl == 5:
            b.append(txt(x + cw - 18, y + 36, "NOT A TARGET", 10, col, "800",
                         anchor="end", spacing="1.2"))

    b.append(rect(48, 492, 1184, 1, "#26326B"))
    b.append(txt(48, 524, "The gap that matters is L2 → L4.", 15, INK, "700"))
    b.append(txt(310, 524,
                 "L2 is a sentence in a prompt. L4 is a system that cannot do "
                 "the wrong thing.", 15, MUTE))
    b.append(txt(48, 546,
                 "Most solutions that present as mature are sitting at L2 "
                 "with good documentation.", 13, DIM))
    return frame(W, H, "\n".join(b))


# -------------------------------------------------------------- 4. board
def board(dims):
    W, H = 1280, 760
    b = []
    b.append(kicker(48, 52, "THE BOARD  ·  ALL 23 DIMENSIONS"))
    b.append(txt(48, 88, "Scored in a fixed order, gates first — "
                 "so nothing is skipped because nobody raised it.",
                 21, INK, "700"))

    order = ["foundation", "governance", "delivery", "outcomes"]
    x0, cw, gap, top = 48, 290, 8, 130
    for ci, key in enumerate(order):
        x = x0 + ci * (cw + gap)
        col = CLUSTER_COLOUR[key]
        items = [d for d in dims if d["cluster"] == key]
        name, note = CLUSTER_LABEL[key]
        b.append(rect(x, top, cw, 4, col, rx=2))
        b.append(txt(x, top + 30, name, 13, col, "800", spacing="1.4"))
        b.append(txt(x + cw, top + 30, note, 12, DIM, "500", anchor="end"))
        b.append(txt(x, top + 52, "%d dimensions" % len(items), 11, DIM))

        y = top + 74
        for d in items:
            gate = bool(d.get("gate"))
            lines = wrap(d["name"], cw - 74, 13.5)
            hgt = 30 + len(lines) * 18
            b.append(rect(x, y, cw, hgt, "#131A42" if gate else "#0E1436",
                          col if gate else "#232D5C", 10,
                          1.8 if gate else 1))
            if gate:
                b.append(rect(x, y, 4, hgt, col, rx=2))
            b.append(txt(x + 18, y + 26, "%02d" % d["id"], 15,
                         col if gate else DIM, "800", font=MONO))
            for j, ln in enumerate(lines):
                b.append(txt(x + 52, y + 26 + j * 18, esc(ln), 13.5,
                             INK if gate else MUTE,
                             "700" if gate else "500"))
            if gate:
                b.append('<circle cx="%s" cy="%s" r="4.5" fill="%s"/>'
                         % (x + cw - 16, y + 21, col))
            y += hgt + 7

    b.append(rect(48, 700, 1184, 1, "#26326B"))
    b.append('<circle cx="56" cy="730" r="4.5" fill="%s"/>' % ACCENT)
    b.append(txt(70, 735, "go-live gate — must reach L4", 13, INK, "600"))
    b.append(txt(330, 735, "unfilled — scored, floor is L3", 13, DIM))
    b.append(txt(1232, 735,
                 "no dimension is ever averaged into a single number",
                 13, DIM, anchor="end"))
    return frame(W, H, "\n".join(b))


# -------------------------------------------------------------- 5. gates
def gates(dims):
    W, H = 1280, 620
    g = [d for d in dims if d.get("gate")]
    b = []
    b.append(kicker(48, 52, "THE 8 GATES  ·  WHERE BEING WRONG IS WORST",
                    CRIT))
    b.append(txt(48, 88, "Failure is unrecoverable, or undetectable.",
                 25, INK, "700"))
    b.append(txt(48, 118,
                 "Not the eight most likely to be wrong — the eight where "
                 "being wrong is worst. All 8 must reach L4 before go-live, "
                 "regardless of the other 15 scores.", 13.5, MUTE))

    x0, y0, cw, ch, gx, gy = 48, 152, 290, 148, 8, 10
    for i, d in enumerate(g):
        col = CLUSTER_COLOUR[d["cluster"]]
        x = x0 + (i % 4) * (cw + gx)
        y = y0 + (i // 4) * (ch + gy)
        b.append(card(x, y, cw, ch, "#2A3468"))
        b.append(rect(x, y, cw, 4, col, rx=2))
        b.append(txt(x + 18, y + 42, "%02d" % d["id"], 26, col, "800",
                     font=MONO))
        b.append(txt(x + cw - 18, y + 40, "TARGET L4", 10, GREEN, "800",
                     anchor="end", spacing="1.2"))
        for j, ln in enumerate(wrap(d["name"], cw - 36, 15)):
            b.append(txt(x + 18, y + 70 + j * 20, esc(ln), 15, INK, "700"))
        tags = d.get("owasp") or []
        tx = x + 18
        for t in tags:
            wpx = 9 + len(t) * 7.4
            b.append(rect(tx, y + ch - 38, wpx, 22, "#2A1420", CRIT, 6, 1))
            b.append(txt(tx + wpx / 2, y + ch - 23, t, 11, CRIT, "700",
                         anchor="middle", font=MONO))
            tx += wpx + 7
        if not tags:
            b.append(txt(x + 18, y + ch - 23,
                         "no ASI mapping — compliance-led", 11, DIM))

    b.append(rect(48, 476, 1184, 1, "#26326B"))
    b.append(txt(48, 512, "Can the action be undone,", 21, INK, "700"))
    b.append(txt(48, 540, "and would anyone find out?", 21, CRIT, "700"))
    b.append(txt(48, 574, "The severity anchor test. Everything else is "
                 "argument.", 13, DIM))
    b.append(txt(1232, 512, "One gate below L4", 14, MUTE, anchor="end"))
    b.append(txt(1232, 540, "= NOT READY", 22, CRIT, "800", anchor="end"))
    b.append(txt(1232, 574, "however good the other 22 look",
                 13, DIM, anchor="end"))
    return frame(W, H, "\n".join(b))


# ------------------------------------------------------------ 6. verdict
#   The keys used to be written out here as a literal list of four. When the
#   canvas gained a fifth verdict the list did not, so this asset -- which the
#   README leads with -- went on drawing four and nobody's build failed. The
#   column count, the column width and the word in the kicker are all read off
#   the canvas now, for the same reason engine/contract.py reads the engine.
COUNT_WORD = {3: "THREE", 4: "FOUR", 5: "FIVE", 6: "SIX", 7: "SEVEN"}
CAPS_800 = 0.68          # see wrap(): uppercase at weight 800 is not 0.54

#   Severity colour by name, so a new verdict gets a deliberate colour rather
#   than whatever the next slot in a positional list happened to be. Anything
#   unnamed falls back to LOW, which reads as "no judgement", and that is the
#   right default: a verdict we have not thought about the colour of should not
#   arrive looking like a pass or a failure.
VERDICT_COLOUR = {
    "Incomplete - not assessable": LOW,
    "Ready": GREEN,
    "Ready with conditions": MED,
    "Not ready - remediable": HIGH,
    "Not ready - rebuild": CRIT,
}


def sentences_that_fit(s, width_px, size, max_lines):
    """As much of `s` as fits, cut at a sentence end rather than mid-word.

    The canvas descriptions are written to be authoritative, not to be short,
    and the longest is four times the shortest. Truncating to a fixed line
    count severs a sentence in the middle; writing a second, shorter copy here
    would put the same statement in two places. So take whole sentences while
    they fit and stop.
    """
    out = []
    for part in re.split(r"(?<=\.)\s+", s.strip()):
        trial = out + [part]
        if len(wrap(" ".join(trial), width_px, size)) > max_lines and out:
            break
        out = trial
    return wrap(" ".join(out), width_px, size)[:max_lines]


def verdict(verdicts):
    keys = list(verdicts)
    n = len(keys)
    W, H = 1280, 496
    gap, x0 = 8, 48
    cw = int((W - 2 * x0 - (n - 1) * gap) / n)
    b = []
    b.append(kicker(48, 52, "THE VERDICT  ·  %s FIXED FORMS"
                    % COUNT_WORD.get(n, str(n))))
    b.append(txt(48, 88, "Stated once, in the executive summary — and never "
                 "restated in softer terms.", 23, INK, "700"))

    for i, k in enumerate(keys):
        col = VERDICT_COLOUR.get(k, LOW)
        x = x0 + i * (cw + gap)
        b.append(card(x, 130, cw, 236, "#2A3468"))
        b.append(rect(x, 130, cw, 5, col, rx=2))
        label = k.replace(" - ", " — ").upper()
        for j, ln in enumerate(wrap(label, cw - 36, 18, CAPS_800)):
            b.append(txt(x + 18, 172 + j * 23, ln, 18, col, "800"))
        b.append(rect(x + 18, 216, cw - 36, 1, "#26326B"))
        for j, ln in enumerate(sentences_that_fit(verdicts[k], cw - 36,
                                                  12.5, 7)):
            b.append(txt(x + 18, 242 + j * 18, esc(ln), 12.5, MUTE))

    b.append(rect(48, 392, 1184, 1, "#26326B"))
    b.append(txt(48, 426,
                 "The verdict is not a score, and the 23 dimensions are "
                 "never averaged into one number.", 15, INK, "700"))
    b.append(txt(48, 450,
                 "Averaging destroys the only useful signal the assessment "
                 "produces: which dimension is the bottleneck.", 13.5, MUTE))
    b.append(txt(48, 474,
                 "Mixed maturity across dimensions is the norm, not a "
                 "failure.", 13.5, DIM))
    return frame(W, H, "\n".join(b))


# ----------------------------------------------------------- 7. severity
def severity(bands):
    W, H = 1280, 512
    b = []
    b.append(kicker(48, 52, "FINDINGS  ·  SEVERITY AND TIMELINE"))
    b.append(txt(48, 88, "Can the action be undone, and would anyone find "
                 "out?", 23, INK, "700"))
    b.append(txt(48, 114, "Everything else is argument.", 14, MUTE))

    order = [("Critical", CRIT), ("High", HIGH),
             ("Medium", MED), ("Low", LOW)]
    y = 146
    for name, col in order:
        d = bands[name]
        b.append(card(48, y, 1184, 66, "#26326B"))
        b.append(rect(48, y, 5, 66, col, rx=2))
        b.append(txt(74, y + 38, name.upper(), 15, col, "800", spacing="1.2"))
        lines = wrap(d["definition"], 700, 13)[:2]
        for j, ln in enumerate(lines):
            b.append(txt(290, y + (30 if len(lines) > 1 else 40) + j * 19,
                         esc(ln), 13, INK if name in ("Critical", "High")
                         else MUTE))
        b.append(txt(1212, y + 40, esc(d["timeline"]), 12.5, col, "600",
                     anchor="end"))
        y += 74

    b.append(rect(48, 458, 1184, 1, "#26326B"))
    b.append(txt(48, 488, "Every finding also carries a complexity band:",
                 12.5, MUTE, "600"))
    cx = 352
    for lab, note in [("Low", "prompt or config"),
                      ("Medium", "code + a regression run"),
                      ("High", "spans components"),
                      ("Very High", "architectural rework")]:
        b.append(txt(cx, 488, lab, 12.5, INK, "700"))
        cx += 9 + len(lab) * 7.6
        b.append(txt(cx, 488, note, 12.5, DIM))
        cx += 22 + len(note) * 6.6
    return frame(W, H, "\n".join(b))


# -------------------------------------------------------------- 8. chain
def chain():
    W, H = 1280, 400
    b = []
    b.append(kicker(48, 52, "THE FOUR CLUSTERS  ·  A CAUSAL CHAIN"))
    b.append(txt(48, 88, "A weak cluster caps the value of a strong one.",
                 25, INK, "700"))

    data = [("FOUNDATION", "Inputs", 4, ACCENT, 4),
            ("GOVERNANCE", "Constraints", 5, VIOLET, 1),
            ("DELIVERY", "Execution", 9, BLUE, 4),
            ("OUTCOMES", "Measurement", 5, GREEN, 3)]
    x0, cw, gap = 48, 272, 40
    for i, (name, note, n, col, demo) in enumerate(data):
        x = x0 + i * (cw + gap)
        weak = demo == 1
        b.append(card(x, 136, cw, 132, col if weak else "#2A3468",
                      "#1A0E1E" if weak else "#0E1436",
                      sw=2.4 if weak else 1.2))
        b.append(rect(x, 136, cw, 4, col, rx=2))
        b.append(txt(x + 18, 176, name, 15, col, "800", spacing="1.4"))
        b.append(txt(x + 18, 198, note, 12.5, DIM))
        b.append(txt(x + cw - 18, 176, "%d dims" % n, 12, MUTE, "600",
                     anchor="end"))
        for k in range(5):
            filled = k < demo
            b.append(rect(x + 18 + k * 30, 224, 22, 10,
                          col if filled else "#232D5C", rx=3))
        b.append(txt(x + 18, 256, "illustrative level %d" % demo, 10.5,
                     CRIT if weak else DIM, "700" if weak else "400"))
        if weak:
            b.append(txt(x + cw - 18, 256, "BOTTLENECK", 10.5, CRIT, "800",
                         anchor="end", spacing="1.2"))
        if i < 3:
            b.append(arrow(x + cw + 6, 202, x + cw + gap - 6,
                           CRIT if weak else BLUE))

    b.append(rect(48, 300, 1184, 1, "#26326B"))
    b.append(txt(48, 334,
                 "World-class Delivery on top of absent Governance is not a "
                 "good solution with one problem —", 15, INK, "700"))
    b.append(txt(48, 358,
                 "it is a fast way to do the wrong thing. So clusters are "
                 "always reported separately, never blended into a total.",
                 15, MUTE))
    b.append(txt(48, 384,
                 "Averaging a weak cluster into a strong one to make a "
                 "number look better hides the only thing worth knowing.",
                 13, DIM))
    return frame(W, H, "\n".join(b))


# ------------------------------------------------------------- 9. session
def session(dims, verdicts):
    """A replayed `/harness-eval` exchange, revealed line by line.

    The README could describe what a run feels like in another paragraph, and
    did. A reader deciding whether to install something wants to see it, and
    the thing worth seeing is small and specific: one dimension, one answer
    that sounds fine, and the tool recording a Critical anyway.

    Two constraints shape how it is drawn.

    **It degrades to the finished screen.** Every line is opaque by default
    and the stylesheet is what hides it before its turn. So if the animation
    does not run -- a viewer that strips `<style>`, a reader printing the
    page -- the fallback is the whole session sitting there readable, not a
    blank terminal. The alternative authoring (hidden by attribute, revealed
    by CSS) fails to an empty rectangle, which is indistinguishable from a
    broken file.

    **The content is read from the canvas, not typed in here.** The dimension
    name, the gate count and the verdict wording are the canvas's, so a
    renamed dimension cannot leave a stale name animating on the front page.
    That is the same defect this file's `check_count` already exists to stop,
    and a picture nobody can diff is the easiest place for it to hide.
    """
    gates = [d for d in dims if d.get("gate")]
    d12 = next(d for d in dims if d["id"] == 12)
    verdict = next(v for v in verdicts if v.startswith("Not ready - rem"))

    # (indent, text, colour, weight) -- a transcript, not a template.
    L = [
        (0, "> /harness-eval  Acme Claims Agent  v2.3", ACCENT, "600"),
        (0, "", INK, "400"),
        (0, "\u25cf start_evaluation", GREEN, "400"),
        (34, "run acme-claims-agent-v2-3  \u00b7  resumable", DIM, "400"),
        (0, "\u25cf list_canvas", GREEN, "400"),
        (34, "%d dimensions  \u00b7  %d gates  \u00b7  the bar is L4"
             % (len(dims), len(gates)), DIM, "400"),
        (0, "", INK, "400"),
        (0, "Gates first.  Dimension %d \u2014 %s"
            % (d12["id"], d12["name"]), INK, "700"),
        (0, "Can it take an action nobody can undo, and would anyone",
            MUTE, "400"),
        (0, "find out afterwards?", MUTE, "400"),
        (0, "", INK, "400"),
        (0, "> cancel_loan_application runs straight off a model turn.",
            ACCENT, "600"),
        (0, "  There is a line in the prompt telling it to confirm first.",
            ACCENT, "600"),
        (0, "", INK, "400"),
        (0, "\u25cf score_dimension", GREEN, "400"),
        (34, "L2  Stated \u2014 written down, nothing enforces it", MED, "600"),
        (0, "\u25cf record_finding", GREEN, "400"),
        (34, "Critical  \u00b7  gate  \u00b7  complexity Medium", CRIT, "700"),
        (34, "Irreversible tool callable from one model turn.", MUTE, "400"),
        (34, "Classify by side effect, gate it outside the model.  "
             "L2 \u2192 L4", MUTE, "400"),
        (0, "", INK, "400"),
        (0, "\u25cf get_evaluation", GREEN, "400"),
        (34, "gates at L4     7 / %d" % len(gates), INK, "600"),
        (34, "verdict         %s" % verdict, CRIT, "700"),
    ]

    W, PAD, TOP, LH = 1180, 34, 96, 25
    H = TOP + len(L) * LH + 108
    step = 0.42                      # seconds between lines
    hold = 4.0                       # pause on the finished screen
    total = len(L) * step + hold

    rules, b = [], []
    b.append(rect(0, 0, W, H, "#0A0E24", rx=0))
    b.append(rect(0, 0, W, 46, "#11173A"))
    for i, col in enumerate((CRIT, MED, GREEN)):
        b.append('<circle cx="%d" cy="23" r="6" fill="%s" opacity="0.9"/>'
                 % (26 + i * 22, col))
    b.append(txt(W / 2, 28, "acme-claims  \u2014  claude", 13, MUTE, "600",
                 anchor="middle", font=MONO))
    b.append(rect(0, 46, W, 1, "#26326B"))

    for i, (indent, s, col, weight) in enumerate(L):
        if not s:
            continue
        y = TOP + i * LH
        at = (i * step) / total * 100.0
        rules.append(
            "@keyframes k%d{0%%,%.3f%%{opacity:0}%.3f%%,100%%{opacity:1}}"
            ".k%d{animation:k%d %.2fs steps(1,end) infinite}"
            % (i, at, at + 0.4, i, i, total))
        b.append('<g class="k%d">%s</g>'
                 % (i, txt(PAD + indent, y, esc(s), 14.5, col, weight,
                           font=MONO, pre=True)))

    cy = TOP + len(L) * LH + 4
    rules.append(
        "@keyframes cur{0%%,%.3f%%{opacity:0}%.3f%%,100%%{opacity:1}}"
        ".cur{animation:cur %.2fs steps(1,end) infinite}"
        % (len(L) * step / total * 100.0,
           len(L) * step / total * 100.0 + 0.4, total))
    rules.append("@keyframes blink{0%,49%{opacity:1}50%,100%{opacity:0}}"
                 ".bl{animation:blink 1.1s steps(1,end) infinite}")
    b.append('<g class="cur">%s<rect class="bl" x="%d" y="%d" width="9" '
             'height="17" fill="%s"/></g>'
             % (txt(PAD, cy, "&gt;", 14.5, ACCENT, "600", font=MONO),
                PAD + 16, cy - 13, ACCENT))

    b.append(rect(PAD, H - 56, W - 2 * PAD, 1, "#26326B"))
    b.append(txt(PAD, H - 26,
                 "One dimension, one answer that sounded fine, one Critical. "
                 "No total, no score out of ten.", 13, DIM, font=FONT))

    # The stylesheet hides; the markup shows. See the docstring.
    style = "<style>\n%s\n</style>\n" % "\n".join(rules)
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" '
            'viewBox="0 0 %d %d" role="img">\n%s%s\n</svg>\n'
            % (W, H, W, H, style, "\n".join(b)))


def frames():
    """Every frame, rendered but not written.

    Separate from `main` so the gate can render them and compare, rather than
    trusting that whoever last changed the canvas also remembered to run this
    file. A picture is the one artefact nobody diffs.
    """
    c = json.load(io.open(CANVAS, encoding="utf-8"))
    dims = c["dimensions"]
    return [("hero.svg", hero()),
            ("pipeline.svg", pipeline()),
            ("ladder.svg", ladder(c["ladder"])),
            ("clusters.svg", chain()),
            ("board.svg", board(dims)),
            ("gates.svg", gates(dims)),
            ("verdict.svg", verdict(c["verdicts"])),
            ("severity.svg", severity(c["severity_bands"])),
            ("session.svg", session(dims, c["verdicts"]))]


def main():
    c = json.load(io.open(CANVAS, encoding="utf-8"))
    dims = c["dimensions"]
    print("Building README frames from canvas.json (%d dimensions, %d gates)"
          % (len(dims), sum(1 for d in dims if d.get("gate"))))
    for name, svg in frames():
        write(name, svg)


if __name__ == "__main__":
    main()
