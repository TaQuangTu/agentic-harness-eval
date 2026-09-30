"""Inline SVG diagrams for the deck.

Three of them, all drawn from data rather than hand-placed, so a re-score
redraws the picture and the picture cannot disagree with the tables.

  radar(scores, display, gate_dims)  one spoke per dimension, measured
                                     against required
  flow(stages, feeds, gaps, aria)    the assessed pipeline, with the gaps on it
  sequence(seq, tone, aria)          the order things happened in

The radar reads the run record. The other two take their content from the
content pack's diagram_data.py; nothing about a particular engagement is
written here.

Everything is one <svg> with no script and no external asset, so it survives
being emailed as a single file and it prints. Animation is stroke-dashoffset
and opacity only - both composite, and both are driven by the .live class the
deck already sets when a hyperframe first meets the viewport, so nothing here
runs until it is on screen.
"""
import math
from html import escape as _esc


def _x(s):
    """Escape a string for an SVG text node or an attribute value.

    One function for both contexts, with quote=True, because the attribute
    case is the one that breaks out into executable markup and the cost of
    over-escaping a text node is nil - &quot; and &#x27; render as the bare
    character inside <text>.

    Not defensive padding. Everything drawn here comes from the content pack,
    which a consultant fills in per engagement, and the natural thing to paste
    into it is a module name, an error string or a quoted prompt fragment
    lifted from the subject system. The aria-labels were a live attribute
    break-out: a value containing a double quote closed the attribute and
    everything after it parsed as markup. Our own report is the last place
    that should be executing the subject's strings.
    """
    return _esc(str(s), quote=True)


# Geometry. Kept as constants because the label ring and the animation delays
# both need them and a magic number in three places is a bug waiting to happen.
CX, CY, R = 372.0, 320.0, 232.0
RINGS = 5


def _pt(i, n, level):
    """Cartesian point for spoke i of n at a level on the 1-5 ladder."""
    ang = -math.pi / 2 + (2 * math.pi * i / n)
    rad = R * (float(level) / RINGS)
    return (CX + rad * math.cos(ang), CY + rad * math.sin(ang))


def _poly(n, levels):
    return " ".join("%.1f,%.1f" % _pt(i, n, lv) for i, lv in enumerate(levels))


def radar(scores, display, gate_dims, targets, bar):
    """A 23-spoke maturity radar: what was measured against what is required.

    The shape is the argument. A solid form well inside a dashed one, all the
    way round, is what 'stated but not enforced' looks like when you draw it,
    and it makes the point faster than the scorecard does.

    `targets` and `bar` are passed in. They used to be `target_level or 4` and
    a literal `4` -- a second and third definition of the bar, hiding in a
    drawing routine where nobody would look for one, ready to disagree with the
    scorecard the moment an engagement profile moved it.
    """
    dims = sorted(scores)
    n = len(dims)
    now = [scores[d]["level"] for d in dims]
    need = [targets[d] for d in dims]

    # rings, with the bar ring drawn heavier because that is the one that
    # decides readiness
    rings = []
    for lv in range(1, RINGS + 1):
        cls = "rdr-ring" + (" bar" if lv == bar else "")
        rings.append('<polygon class="%s" points="%s"/>'
                     % (cls, _poly(n, [lv] * n)))
        rings.append('<text class="rdr-rlab" x="%.1f" y="%.1f">L%d</text>'
                     % (CX + 5, CY - R * lv / RINGS + 4, lv))

    # spokes and rim numbers
    spokes, labels, dots = [], [], []
    for i, d in enumerate(dims):
        ex, ey = _pt(i, n, RINGS)
        gate = d in gate_dims
        spokes.append('<line class="rdr-spoke%s" x1="%.1f" y1="%.1f" '
                      'x2="%.1f" y2="%.1f"/>'
                      % (" gate" if gate else "", CX, CY, ex, ey))
        lx, ly = _pt(i, n, RINGS + 0.62)
        labels.append('<text class="rdr-num%s" x="%.1f" y="%.1f">%d</text>'
                      % (" gate" if gate else "", lx, ly + 3.4, d))
        px, py = _pt(i, n, now[i])
        dots.append('<circle class="rdr-dot%s" cx="%.1f" cy="%.1f" r="3.6" '
                    'style="--i:%d"><title>%d %s - level %d, requires level '
                    '%d</title></circle>'
                    % (" gate" if gate else "", px, py, i, d,
                       _x(display[d].replace("&", "and")), now[i], need[i]))

    return (
        # viewBox cropped to the drawn extent, measured rather than guessed -
        # the label ring reaches level 5.62, so the picture is 540 square inside
        # a nominal 744x660 and the slack was making it render a third too small.
        '<svg class="radar" viewBox="98 43 548 548" role="img" '
        'aria-label="Maturity radar: %d dimensions, measured level against '
        'required level. Every measured level sits inside the required '
        'ring.">%s%s'
        '<polygon class="rdr-need" points="%s"/>'
        '<polygon class="rdr-fill" points="%s"/>'
        '<polygon class="rdr-line" pathLength="100" points="%s"/>'
        '%s%s</svg>'
        % (n, "".join(rings), "".join(spokes),
           _poly(n, need), _poly(n, now), _poly(n, now),
           "".join(dots), "".join(labels)))


# --------------------------------------------------------------------- flow ---
# Every box is something in the solution; every red marker is a numbered
# finding. Positions are laid out by hand because a five-stage pipeline is not
# worth a graph layout engine. Content comes from diagram_data.py.


def flow(stages, feeds, gaps, aria):
    """The pipeline, with the control gaps drawn where they actually sit."""
    # One marker definition, referenced by every solid stage-to-stage arrow.
    out = ['<defs><marker id="flarrow" viewBox="0 0 10 10" refX="8" refY="5" '
           'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
           '<path d="M0 0 L10 5 L0 10 z" fill="rgba(140,198,237,.75)"/>'
           '</marker></defs>']

    # feeds, entering the pipeline from above
    for i, (x, name, why) in enumerate(feeds):
        out.append(
            '<g class="fl-feed" style="--i:%d">'
            '<rect class="fl-fbox" x="%d" y="14" width="176" height="42" rx="9"/>'
            '<text class="fl-fname" x="%d" y="32">%s</text>'
            '<text class="fl-fwhy" x="%d" y="47">%s</text>'
            '<path class="fl-farrow" d="M%d 56 L%d 128"/></g>'
            % (i, x, x + 12, _x(name), x + 12, _x(why), x + 88, x + 88))

    # the five stages
    for i, (x, tag, title, boxes) in enumerate(stages):
        out.append('<g class="fl-stage" style="--i:%d">' % i)
        out.append('<text class="fl-tag" x="%d" y="122">%s</text>'
                   % (x, _x(tag.upper())))
        out.append('<rect class="fl-shell" x="%d" y="132" width="176" '
                   'height="176" rx="14"/>' % x)
        out.append('<text class="fl-title" x="%d" y="156">%s</text>'
                   % (x + 12, _x(title)))
        for j, (bt, bs) in enumerate(boxes):
            y = 172 + j * 62
            out.append('<rect class="fl-box" x="%d" y="%d" width="152" '
                       'height="50" rx="8"/>' % (x + 12, y))
            out.append('<text class="fl-bt" x="%d" y="%d">%s</text>'
                       % (x + 24, y + 20, _x(bt)))
            out.append('<text class="fl-bs" x="%d" y="%d">%s</text>'
                       % (x + 24, y + 36, _x(bs)))
        out.append('</g>')
        if i < len(stages) - 1:
            out.append('<path class="fl-arrow" style="--i:%d" '
                       'd="M%d 220 L%d 220"/>' % (i, x + 176, x + 216))

    # gaps, hanging below the stage they belong to
    for i, (x, name, why) in enumerate(gaps):
        out.append(
            '<g class="fl-gap" style="--i:%d">'
            '<path class="fl-garrow" d="M%d 308 L%d 344"/>'
            '<rect class="fl-gbox" x="%d" y="344" width="176" height="46" rx="9"/>'
            '<text class="fl-gname" x="%d" y="363">%s</text>'
            '<text class="fl-gwhy" x="%d" y="378">%s</text></g>'
            % (i, x + 88, x + 88, x, x + 12, _x(name), x + 12, _x(why)))

    return ('<svg class="flow" viewBox="0 0 1160 404" role="img" '
            'aria-label="%s">%s</svg>' % (_x(aria), "".join(out)))


# ------------------------------------------------------------------ sequence ---
# Steps drawn as a spine, because the order is the argument. Content comes from
# diagram_data.py; deliberately undated, since a date is a claim.


def _wrap(text, width):
    """Greedy word wrap. SVG text does not, so this has to."""
    line, lines = "", []
    for word in text.split():
        if line and len(line) + len(word) + 1 > width:
            lines.append(line)
            line = word
        else:
            line = (line + " " + word).strip()
    if line:
        lines.append(line)
    return lines


def sequence(seq, tone_labels, aria):
    """The steps, drawn as a spine, because the order is the argument."""
    w, gap, y0 = 168, 20, 74
    out = ['<line class="sq-spine" x1="14" y1="%d" x2="%d" y2="%d"/>'
           % (y0, 14 + len(seq) * (w + gap) - gap, y0)]
    for i, (title, tone, why, ref) in enumerate(seq):
        x = 14 + i * (w + gap)
        out.append('<g class="sq-step %s" style="--i:%d">' % (tone, i))
        out.append('<circle class="sq-node" cx="%d" cy="%d" r="9"/>'
                   % (x + 20, y0))
        out.append('<text class="sq-i" x="%d" y="%d">%d</text>'
                   % (x + 20, y0 + 3.6, i + 1))
        out.append('<text class="sq-tone" x="%d" y="%d">%s</text>'
                   % (x + 38, y0 + 4, _x(tone_labels[tone].upper())))
        out.append('<rect class="sq-box" x="%d" y="%d" width="%d" height="150" '
                   'rx="10"/>' % (x, y0 + 24, w))
        # 12px bold in a 154px column is about 22 characters; the reason is
        # 9.4px regular, which takes 27. Both wrap here, and the reason starts
        # below however many lines the title took.
        tl = _wrap(title, 22)
        for j, ln in enumerate(tl[:2]):
            out.append('<text class="sq-t" x="%d" y="%d">%s</text>'
                       % (x + 14, y0 + 47 + j * 15, _x(ln)))
        top = y0 + 47 + min(len(tl), 2) * 15 + 9
        for j, ln in enumerate(_wrap(why, 27)[:7]):
            out.append('<text class="sq-w" x="%d" y="%d">%s</text>'
                       % (x + 14, top + j * 13, _x(ln)))
        if ref:
            out.append('<text class="sq-ref" x="%d" y="%d">%s</text>'
                       % (x + 14, y0 + 164, _x(ref)))
        out.append('</g>')
    return ('<svg class="seq" viewBox="6 58 1136 196" role="img" '
            'aria-label="%s">%s</svg>' % (_x(aria), "".join(out)))
