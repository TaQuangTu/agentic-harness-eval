"""The scroll-story shell: everything about a deck that is not its content.

The engine builds two decks. `gen_deck.py` renders an assessment run -- scores,
gates, findings, a verdict. `gen_pipeline.py` renders a design record, which has
no scores in it at all. They share nothing about numbers and everything about
shape: the same fixed header, the same frame rail down the left edge, the same
command palette, the same one-shot reveal.

Sharing it is not tidiness. `deck_theme.JS` reads a precise set of ids and
attributes -- `#wtitle`, `#wsec`, `#prog a`, `data-section`, `data-title`,
`.hfin` -- and a page that spells one of them differently loses a feature
*silently*: the rail stops tracking, or the palette opens empty, and nothing
errors. Written twice, the second copy is the one that rots, because it is the
one nobody runs the consistency gate over. So the markup the interaction layer
depends on is emitted here, once, and the two decks are the same page with
different frames in it.

Nothing here knows a number, a level or a finding. It takes frames and returns
a page.
"""
import html

import deck_theme

E = html.escape


def slug(text):
    """A frame id from a frame title. Also the deep link, so it is stable."""
    keep = []
    for ch in text.lower():
        keep.append(ch if ch.isalnum() else "-")
    out = "".join(keep)
    while "--" in out:
        out = out.replace("--", "-")
    return out.strip("-")


def wrap(section, title, body, opts, band=""):
    """One hyperframe.

    Every frame flows. Four used to pin -- the stage stuck to the top for two-odd
    viewports while the reader scrolled past reserved but empty space. It was
    removed rather than tuned, for three measured reasons. It reserved 8.4
    viewports of scroll across the deck in which nothing on screen changed, which
    reads as the page having frozen. It was not deterministic: a pinned stage
    cannot scroll, so a guard demoted any frame taller than the viewport back to
    flowing, and at 1512x830 three of the four demoted while at 1440x1000 they
    did not -- the same deck behaved differently on two ordinary laptops. And a
    pinned stage clips, so on the viewports where the guard mis-fired the last
    row of a frame was cut off. A scroll story does not need the scroll held
    still; it needs each beat to be worth the distance.

    The reveal stagger in the stylesheet is a `nth-child` ladder over the direct
    children of `.hfin`, so `body` should be a flat sequence of block elements.
    A single wrapper div around the whole body makes the frame arrive as one
    thing on one delay, which is not wrong but throws away the beat.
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


def section_band(name, n, total, intro):
    """The header above a section's first frame.

    It answers the three questions a reader arriving at a new part of a long
    document actually has: what is this part, why is it here, and what should I
    do with it.

    A band, not a frame. One section-opener frame per section would have added
    roughly seven thousand pixels of scroll to say nine sentences, which is the
    padding problem a long scroll deck is always accused of. The band sits at
    the top of the section's first frame and costs about 90px.
    """
    what, why, use = intro[name]
    return (
        '<div class="secband"><div class="secnum">Part %d<i>of %d</i></div>'
        '<div class="sectxt"><h3>%s <span>%s</span></h3>'
        '<p class="small">%s</p><p class="small use">%s</p></div></div>'
        % (n, total, E(name), E(what), why, use))


def assemble(raw, intro):
    """Frames in, slides out: bands placed, ids checked for collision.

    `raw` is a list of `(section, title, body, opts)`. `None` entries are
    dropped, which is how a frame that the source does not carry removes itself
    rather than rendering empty.

    A duplicate id is fatal rather than tolerated. Two frames with the same slug
    produce two elements with the same `id`, and every deep link, every rail
    tick and every palette hit for the second one silently lands on the first.
    """
    raw = [f for f in raw if f is not None]
    order = []
    for section, _, _, _ in raw:
        if section not in order:
            order.append(section)
    absent = [s for s in order if s not in intro]
    if absent:
        raise SystemExit("section with no introduction: %r" % absent)

    out, seen, opened = [], set(), set()
    for section, title, body, opts in raw:
        band = ""
        if section not in opened:
            opened.add(section)
            # The cover is the title card; a band above it would be explaining
            # the deck before the reader knows what the deck is.
            if section != order[0]:
                band = section_band(section, len(opened), len(order), intro)
        sid, section, title, markup = wrap(section, title, body, opts, band)
        if sid in seen:
            raise SystemExit("duplicate frame id %r" % sid)
        seen.add(sid)
        out.append((sid, section, title, markup))
    return out


# What the page falls back to with JavaScript off. The reveal is a class the
# observer adds, so without it every frame would sit at opacity 0 and the
# document would read as blank -- which is the one failure mode a handed-over
# file must not have. Every animated end-state is forced here statically.
NOSCRIPT = (
    '<noscript><style>'
    '.hfin>*{opacity:1!important;transform:none!important;'
    'animation:none!important;transition:none!important}'
    '#bar,#head,#foot,#prog,#find,#cue{position:static}#deck{padding-top:1rem}'
    '.filters,#pal{display:none}'
    '.track .fill{width:var(--now)}.track .gap{width:var(--gap)}'
    '.track .mark{opacity:1}.capline{opacity:1}.gt:before{transform:scaleX(1)}'
    '.cplot .cb .bar{height:var(--h)}.sevplot .sb i{height:var(--h)}'
    '.rung i.wash{width:var(--w)}.chain .col,.pitem{opacity:1;transform:none}'
    '</style></noscript>')


def page(slides, title, subject, client, kicker, footmark, description,
         css, js, palette_hint, palette_foot):
    """The whole document: shell, frames, interaction layer, one file.

    `palette_hint` is the search box's placeholder and `palette_foot` the line
    under it naming what is searchable. They differ between the two decks
    because what is in them differs, and a palette that offers to find a
    finding in a document with no findings in it is a worse affordance than no
    palette at all.
    """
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
    for sid, sec, frame_title, _ in slides:
        if last is not None and sec != last:
            ticks.append('<span class="brk"></span>')
        last = sec
        ticks.append(
            '<a href="#%s" aria-current="false"><i></i><b>%s</b></a>'
            % (sid, E("%s \u00b7 %s" % (frame_title, sec))))
    prog = '<nav id="prog" aria-label="Frames">%s</nav>' % "".join(ticks)

    palette = (
        '<div id="pal" role="dialog" aria-modal="true" aria-label="Find anything">'
        '<div id="palbox">'
        '<input id="palq" type="search" autocomplete="off" spellcheck="false"'
        ' placeholder="%s&hellip;" aria-label="%s">'
        '<ul id="pallist"></ul>'
        '<div id="palfoot"><kbd>&uarr;</kbd><kbd>&darr;</kbd> move &middot; '
        '<kbd>Enter</kbd> open &middot; <kbd>Esc</kbd> close &middot; %s</div>'
        '</div></div>' % (E(palette_hint), E(palette_hint), E(palette_foot)))

    # The only affordance in the shell that asks for anything. It retires the
    # moment the reader scrolls, because that is all it was ever asking for.
    cue = '<div id="cue" aria-hidden="true"><i></i>Scroll</div>'

    return (
        '<!DOCTYPE html>\n<html lang="en-AU">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width,initial-scale=1">\n'
        '<title>%s \u2014 %s \u2014 %s</title>\n'
        '<meta name="description" content="%s">\n'
        '<meta name="theme-color" content="#040A14">\n'
        '<meta name="color-scheme" content="dark">\n'
        '<link rel="icon" href="%s">\n'
        '<style>\n%s</style>\n'
        '%s\n'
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
        '<button id="find" title="%s">Find <kbd>/</kbd></button>\n'
        '%s\n'
        '<div id="foot">%s</div>\n'
        '<script>%s</script>\n</body>\n</html>\n'
        % (E(title), E(subject), E(client), E(description),
           deck_theme.FAVICON, css, NOSCRIPT,
           deck_theme.AMBIENT, E(kicker),
           E(slides[0][2]), E(slides[0][1]), rail, prog,
           "\n".join(s[3] for s in slides), palette, E(palette_hint), cue,
           E(footmark), js))
