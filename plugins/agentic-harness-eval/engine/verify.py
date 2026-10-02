"""Consistency gate over the generated artefacts.

Nothing here re-derives a number from the artefacts and then trusts it. Each
check counts the same thing twice, once from the run record and once from the
markdown and the HTML, and fails when the two disagree. One PASS or FAIL line
per check; a non-zero exit if anything failed.

Run it on its own after a build, or let build_all.py run it as the last step:

    python engine/verify.py --content content-x --run runs/x.json --out out
"""
import ast
import fnmatch
import json
import os
import re
import subprocess
import sys
import zipfile

import config
import contract
import gen_report as gen

import actions
import brand
import registers

SEV_SLUG = {"critical": "Critical", "high": "High", "medium": "Medium",
            "low": "Low"}

RESULTS = []


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    print("%-4s %s%s" % ("PASS" if ok else "FAIL", name,
                         "" if ok else "  --  " + detail))


def md_rows(md):
    """(finding id, severity) for every finding detail block in the report.

    The detail block, not the cluster summary table, is the report's per-finding
    register: gen_report.details() writes one for every finding in every
    cluster, whereas a cluster summary table only appears where the narrative
    asks for one. So this is the report-side counterpart of the deck's cards.
    """
    return [(int(i), sev) for i, sev in
            re.findall(u"^F-(\\d+)  \u00b7  (\\w+) Severity  \u00b7  ", md,
                       re.M)]


def md_table_rows(md):
    """(cluster number, row number, finding id) per findings-table row."""
    out = []
    for line in md.split("\n"):
        m = re.match(r"^\| (\d+)\.(\d+) \| F-(\d+) \|", line.strip())
        if m:
            out.append(tuple(int(g) for g in m.groups()))
    return out


def main():
    md_path = config.out_path(brand.REPORT_BASENAME + ".md")
    html_path = config.out_path(brand.DECK_BASENAME + ".html")
    md = open(md_path, encoding="utf-8").read()
    page = open(html_path, encoding="utf-8").read()

    ids = set(int(k) for k in gen.FINDINGS)

    # 1. Unresolved markers in either artefact.
    for label, text in (("report", md), ("deck", page)):
        left = re.findall(r"\{\{[A-Z0-9_]{2,}\}\}", text)
        check("no unresolved {{MARKER}} in the %s" % label, not left,
              "%d found, first %s" % (len(left), left[0] if left else ""))

    # 1b. Renderer source that leaked into the prose instead of being run.
    #     A broken edit once shipped the literal `" + BAR_LABEL + "` into the
    #     deck's gate section and every check above passed, because no check
    #     read that sentence. This one reads all of them.
    _leak = re.compile(r'"\s*\+\s*[A-Za-z_]\w*|[A-Za-z_]\w*\s*\+\s*"'
                       r'|%\([a-z_]+\)s|%s(?![a-z])')
    for label, text in (("report", md), ("deck", page)):
        left = _leak.findall(text)
        check("no unrendered renderer source in the %s" % label, not left,
              "%d found, first %r" % (len(left), left[0] if left else ""))

    # 2. Every F-n, D-n and A-n reference resolves to a register row.
    dep_ids = set(int(d[0][2:]) for d in registers.DEPENDENCIES)
    asm_ids = set(int(a[0][2:]) for a in registers.ASSUMPTIONS)
    for label, text in (("report", md), ("deck", page)):
        for prefix, known, what in (("F", ids, "findings"),
                                    ("D", dep_ids, "dependencies"),
                                    ("A", asm_ids, "assumptions")):
            cited = set(int(n) for n in
                        re.findall(r"\b%s-0*(\d+)\b" % prefix, text))
            stray = sorted(cited - known)
            check("every %s-n in the %s is a real row (%s)"
                  % (prefix, label, what), not stray, "out of range: %r" % stray)

    # 3. Every finding carries an action. (gen_report raises on import if not,
    #    so reaching here already proves it; stated as a check anyway.)
    missing = sorted(i for i in ids if i not in actions.ACTION)
    check("every finding has an ACTION in the content pack", not missing,
          "no action for %r" % missing)

    # 4. Finding count: run record against what each artefact actually carries.
    cited_md = set(i for i, _ in md_rows(md))
    check("the report carries a detail block for all %d findings" % len(ids),
          cited_md == ids, "report %d, run record %d, difference %r"
          % (len(cited_md), len(ids), sorted(ids ^ cited_md)))

    # 4b. A cluster the narrative does not tabulate is an editorial choice, so
    #     it is not checked. A cluster it tabulates half of is a bug.
    tabled = md_table_rows(md)
    for n, cluster in enumerate(gen.CLUSTERS, start=1):
        want = [int(f["finding_id"]) for f in gen.cluster_findings(cluster)]
        got = [fid for c, _, fid in tabled if c == n]
        if not got:
            continue
        check("the %s findings table carries all %d of its rows"
              % (cluster, len(want)), got == want,
              "table %r vs run record %r" % (got, want))

    cards = re.findall(r'<details class="fcard s-\w+" id="f(\d+)" '
                       r'data-sev="([a-z]+)"', page)
    cited_html = set(int(i) for i, _ in cards)
    check("the deck register carries all %d findings" % len(ids),
          cited_html == ids, "deck %d, run record %d, difference %r"
          % (len(cited_html), len(ids), sorted(ids ^ cited_html)))

    # 5. Severity totals, counted three independent ways.
    def tally(pairs):
        out = {}
        for _, sev in pairs:
            out[sev] = out.get(sev, 0) + 1
        return out

    from_run = tally((i, f["severity"]) for i, f in gen.FINDINGS.items())
    from_md = tally(md_rows(md))
    from_html = tally((i, SEV_SLUG.get(s, s)) for i, s in cards)
    check("severity totals agree: run record and report",
          from_run == from_md, "run %r vs report %r" % (from_run, from_md))
    check("severity totals agree: run record and deck",
          from_run == from_html, "run %r vs deck %r" % (from_run, from_html))

    counts = gen.counts()
    check("the report's own Critical count matches the run record",
          from_run.get("Critical", 0) == counts["N_CRITICAL"],
          "%r vs %r" % (from_run.get("Critical", 0), counts["N_CRITICAL"]))

    # ------------------------------------------------ 5b. assessment cover ---
    # One defect class, guarded from four sides: an artefact asserting that a
    # dimension was examined when it was not. gen_report wrote the literal
    # string "Assessed" into every Mode cell of the scoreboard and of all four
    # cluster tables, so an Advisory or Not assessed dimension printed as an
    # assessed one, and _compute_verdict returned a "Not ready" form when a
    # gating dimension had never been looked at. Both report a gap in the
    # ENGAGEMENT as a defect in the SOLUTION, which is the one reading the
    # canvas says the instrument must never produce.
    # Read the raw key. This used to be .get(..., "Assessed") -- the same
    # default gen_report applied -- so "every scoreboard Mode cell is the mode
    # that was recorded" compared a default against itself and passed on the
    # very defect it names. A check that cannot fail is worse than no check,
    # because it is counted in the total and read as cover.
    _modeless = sorted(d for d, s in gen.SCORES.items()
                       if "assessment_mode" not in s)
    check("every score in the run record records how it was assessed",
          not _modeless,
          "dimensions %s carry no assessment_mode. Nothing downstream may "
          "assume Assessed on their behalf: that is how a dimension nobody "
          "examined reaches the client as one that was."
          % ", ".join("d%d" % d for d in _modeless))
    modes = {d: s["assessment_mode"] for d, s in gen.SCORES.items()
             if "assessment_mode" in s}
    want_level = {d: ("L%d" % s["level"] if s["level"] is not None
                      else "NO SCORE")
                  for d, s in gen.SCORES.items()}

    def cells(line, n):
        """The n cells of a markdown table row, or None if it is not one."""
        parts = line.strip().split("|")
        if len(parts) != n + 2 or parts[0].strip() or parts[-1].strip():
            return None
        return [p.strip() for p in parts[1:-1]]

    # The scoreboard: # | Cluster | Dimension | Level | Target | Gate | Mode |
    # Confidence | Findings. Pinned by shape rather than by content, so a
    # findings row (1.1, F-n) and an action row cannot be mistaken for one.
    md_mode, md_level = {}, {}
    for line in md.split("\n"):
        c = cells(line, 9)
        if c and c[0].isdigit() and re.match(r"^L\d$", c[4]):
            md_mode[int(c[0])] = c[6]
            md_level[int(c[0])] = c[3]
    check("the scoreboard carries a row for every dimension (%d)" % len(modes),
          set(md_mode) == set(modes),
          "scoreboard %r vs run record %r"
          % (sorted(md_mode), sorted(modes)))
    wrong = sorted(d for d in md_mode if md_mode[d] != modes.get(d))
    check("every scoreboard Mode cell is the mode that was recorded",
          not wrong,
          "; ".join("d%d printed %r, run record says %r"
                    % (d, md_mode[d], modes.get(d)) for d in wrong[:6]))
    wrong = sorted(d for d in md_level if md_level[d] != want_level.get(d))
    check("no dimension is printed at a level it does not have",
          not wrong,
          "; ".join("d%d printed %r, run record says %r"
                    % (d, md_level[d], want_level.get(d)) for d in wrong[:6]))

    # The same two columns again in the four cluster tables, keyed by display
    # name. The scoreboard was fixed first and these were missed once already.
    by_name = {gen.DISPLAY[d]: d for d in gen.SCORES}
    bad_mode, bad_level, seen = [], [], set()
    for line in md.split("\n"):
        c = cells(line, 6)
        if not c or c[0] not in by_name or not re.match(r"^L\d$", c[2]):
            continue
        d = by_name[c[0]]
        seen.add(d)
        if c[4] != modes[d]:
            bad_mode.append("d%d printed %r, run record says %r"
                            % (d, c[4], modes[d]))
        if c[1] != want_level[d]:
            bad_level.append("d%d printed %r, run record says %r"
                             % (d, c[1], want_level[d]))
    check("the cluster tables between them cover every dimension (%d)"
          % len(modes), seen == set(modes),
          "missing %r" % sorted(set(modes) - seen))
    check("every cluster-table Mode cell is the mode that was recorded",
          not bad_mode, "; ".join(bad_mode[:6]))
    check("no cluster table prints a level the dimension does not have",
          not bad_level, "; ".join(bad_level[:6]))

    # A cluster average is a mean over what was assessed, so it is unreadable
    # without the denominator. counts() derives both from the same list; this
    # asserts the denominator is the one the run record supports, because the
    # failure mode is an average silently taken over fewer dimensions than the
    # sentence around it claims.
    for cluster in gen.CLUSTERS:
        key = cluster.upper()
        dims = gen.CLUSTER_DIMS[cluster]
        n_scored = sum(1 for d in dims if gen.SCORES[d]["level"] is not None)
        check("the %s average states how many dimensions it is over" % cluster,
              counts["COVERAGE_" + key] == "%d of %d" % (n_scored, len(dims)),
              "engine says %r, run record has %d of %d scored"
              % (counts["COVERAGE_" + key], n_scored, len(dims)))
        check("the %s average is not a number when nothing was scored"
              % cluster,
              n_scored > 0 or counts["AVG_" + key] == "no score",
              "no dimension in %s carries a level, yet an average of %r was "
              "printed" % (cluster, counts["AVG_" + key]))

    # 6. The verdict is a single human judgement and is stated once.
    import deck_text
    n = page.count(deck_text.VERDICT)
    check("the verdict is stated exactly once in the deck", n == 1,
          "found %d times" % n)

    # 6a. The verdict is prose the reviewer writes, so it is not gated against
    #     the canvas's fixed forms. What is gated is that it is not written
    #     over a hole: a gating dimension nobody assessed is not a gate that
    #     failed, and no verdict at all can be reached until either the
    #     evidence arrives or the artefact says out loud that it did not.
    blind = sorted(d for d, s in gen.SCORES.items()
                   if s["gate"] and s["level"] is None)
    check("no gating dimension reaches a verdict unassessed",
          not blind,
          "gating dimension(s) %s carry no level. The run is "
          "'Incomplete - not assessable' and the deck cannot state a verdict "
          "over it - a gap in the engagement is not a defect in the solution"
          % ", ".join("d%d" % d for d in blind))

    # 6b. The count of unassessed dimensions, taken from the run record and
    #     from the engine that prints it. gen_report used to have no such
    #     count at all, because every dimension was assumed assessed.
    check("the unassessed count agrees with the run record",
          counts["N_NOT_ASSESSED"] == sum(
              1 for s in gen.SCORES.values() if s["level"] is None),
          "engine says %r, run record has %d"
          % (counts["N_NOT_ASSESSED"],
             sum(1 for s in gen.SCORES.values() if s["level"] is None)))

    # 6c. The deck charts every dimension as a level, so a dimension with none
    #     draws as a low score - the exact misreading the instrument forbids.
    #     gen_deck refuses to build rather than draw it, and that refusal is
    #     the kind of thing removed by whoever next hits it at 6pm, so the
    #     guard itself is gated here.
    import gen_deck as _gd
    _src = open(_gd.__file__, encoding="utf-8").read()
    check("gen_deck still refuses to chart a dimension it has no level for",
          "UNASSESSED" in _src and "raise SystemExit" in _src,
          "the guard that stops an unassessed dimension being drawn as a low "
          "score has been removed from gen_deck.py")

    # 6d. The template is a content pack too, and it is the one nobody builds.
    #     A read added to the engine is satisfied by whichever pack is in front
    #     of you and rots silently out of content-template, so the next
    #     engagement copies the template and the build dies one AttributeError
    #     at a time. Nine names had rotted out that way. Check the template by
    #     parsing it rather than importing it: the pack in front of us is
    #     already on sys.path under the same module names.
    tmpl = os.path.join(os.path.dirname(config.ENGINE_DIR), "content-template")
    gaps = []
    for mod, names in sorted(contract.required().items()):
        path = os.path.join(tmpl, mod + ".py")
        if not os.path.isfile(path):
            gaps.append("%s.py (the whole module)" % mod)
            continue
        with open(path, encoding="utf-8") as handle:
            tree = ast.parse(handle.read(), path)
        bound = set()
        for node in tree.body:
            if isinstance(node, ast.Assign):
                bound |= {t.id for t in node.targets if isinstance(t, ast.Name)}
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                bound.add(node.target.id)
            elif isinstance(node, (ast.FunctionDef, ast.ClassDef)):
                bound.add(node.name)
        gaps += ["%s.%s" % (mod, n) for n in names if n not in bound]
    # 6e. Every other check in this file is about a number. None of them can
    #     see a label sliced off at a tile edge, which is the defect the reader
    #     actually meets -- the deck arithmetically perfect and visibly wrong.
    #     The visual audit is the only thing that looks, it ships inside the
    #     deck, and it is inert unless asked for, which makes it exactly the
    #     kind of thing that gets deleted as dead weight. So it is gated.
    check("the deck still carries the visual audit",
          "window.__audit" in page and "checkVisibility" in page,
          "the layout audit is no longer in the built deck, so nothing in this "
          "build looks at the deck -- 85 checks on the numbers and none on "
          "whether the numbers are legible")
    check("the visual audit still refuses to trust a rect on its own",
          "checkVisibility" in page and "getClientRects" in page,
          "the audit's two false-positive guards are gone. Without "
          "checkVisibility it reports the 23 closed dimension panels as "
          "spilling 167px of invisible text; without getClientRects it reports "
          "every wrapped inline element as colliding with its own neighbours. "
          "An audit that cries wolf is an audit nobody runs twice.")

    check("content-template still provides every name the engine reads",
          os.path.isdir(tmpl) and not gaps,
          "a fresh copy of content-template cannot build -- missing %s. Put a "
          "placeholder of the right shape in the template; do not rely on the "
          "pack in front of you happening to have it."
          % (", ".join(gaps) or "content-template itself"))

    # 7. The deck is explained. The first reviewer's note on this instrument
    #    was that it is not: you land on a grid of tiles or a table and are
    #    never told what you are looking at. Two rules fixed it and both are
    #    gated, because both are easy to forget on the next frame someone adds.
    #
    # Slice into whole frames first. Searching the document for id="<slug>"
    # finds the nav palette entry near the top of the body before it finds the
    # frame, then reads forward into a neighbouring frame - which reported two
    # explained frames as cold. Slice, then match.
    frames = []
    for b in re.split(r'(?=<section class="hf)', page):
        m = re.match(r'<section class="hf( opens)?" id="([^"]+)" '
                     r'data-section="([^"]+)"', b)
        if m:
            frames.append((bool(m.group(1)), m.group(2), m.group(3), b))
    check("frame slicing found hyperframes to check", len(frames) > 1,
          "sliced %d" % len(frames))

    # 7a. No frame opens cold. The cover is exempt: it is a title card and is
    #     built with plain=True, so it has no head block at all.
    cold = [fid for _, fid, _, blob in frames
            if fid != "cover" and '<p class="lede">' not in blob]
    check("no frame opens without a lede explaining it (%d frames)"
          % len(frames), not cold, "unexplained: %s" % ", ".join(cold))

    # 7b. Every part introduces itself. A reader five minutes into a long
    #     scroll needs to be told when the subject has changed and what the
    #     new part is for. The first section carries the cover, so it opens
    #     the deck rather than needing a band.
    sec_order = []
    for _, _, sec, _ in frames:
        if sec not in sec_order:
            sec_order.append(sec)
    bands = re.findall(r'<div class="secband">[\s\S]*?<h3>([^<]*?) <span>',
                       page)
    check("every section after the first opens with a band (%d of %d)"
          % (len(bands), len(sec_order) - 1), bands == sec_order[1:],
          "got %r, want %r" % (bands, sec_order[1:]))
    check("section bands say what the part is for",
          page.count('<p class="small use">') == len(sec_order) - 1)

    # 7c. A band must be the first thing in its frame, before the frame's own
    #     eyebrow, or it reads as a footnote to the previous subject.
    misplaced = [fid for opens, fid, _, blob in frames
                 if opens and not re.search(
                     r'<div class="hfin"><div class="secband">', blob)]
    check("section bands sit at the top of their frame", not misplaced,
          "misplaced: %s" % ", ".join(misplaced))

    # 8. Deck scroll cost. Three defects made this deck feel laggy on a
    #    reviewer's machine. Each was measured, each was removed, and each
    #    gets a check, because all three are the kind of thing reintroduced
    #    by someone adding one more nice touch.
    #
    # 8a. Pinned frames. Four frames stuck to the top for two-odd viewports
    #     each, reserving 8.4 viewports of scroll in which nothing moved, and
    #     a guard demoted any pinned frame taller than the viewport, so the
    #     deck laid out differently at 1440x1000 and at 1512x830.
    for token in ("hfstick", "hf pin", "--steps", "flowed"):
        check("no pinned-frame machinery left in the deck (%s)" % token,
              token not in page)

    # 8b. A forced synchronous layout on every scroll frame. The scroll
    #     handler read document.scrollHeight to decide whether its cached
    #     offsets were stale, which makes the browser flush layout for a
    #     40,000px document before it can answer - sixty times a second.
    #     Strip /* */ comments first, or this matches the comment that
    #     explains the fix and fails precisely because the bug was documented.
    code = re.sub(r"/\*[\s\S]*?\*/", "", page)
    hot = re.search(r"function latchPassed[\s\S]{0,600}?\n  \}", code)
    check("scroll handler never reads scrollHeight",
          hot and "scrollHeight" not in hot.group(0),
          "forced layout in the scroll hot path")
    check("reflow invalidation is observed, not polled",
          "ResizeObserver" in page)

    # 8c. Animations that never end. Three blurred orbs up to 749px and a
    #     60vw masked conic gradient looped forever, so the compositor never
    #     reached idle while the tab was open, scrolling or not. The two
    #     allowed survivors are a few px each: the header status dot and the
    #     scroll cue.
    inf = re.findall(r"animation:[^;}]*\binfinite\b[^;}]*", page)
    bad = [a for a in inf if not re.search(r"\b(pulse|cuerun)\b", a)]
    check("no infinite animation on a large or blurred layer", not bad,
          "; ".join(a[:70] for a in bad))

    # backdrop-filter is the expensive one. Count live declarations only:
    # raw occurrences include the -webkit- twin, the print resets that switch
    # it off, and the comments explaining why it is not used more widely.
    # Counting those scored 13 for 4 real elements.
    bf = [m for m in re.findall(r"(?<!-)\bbackdrop-filter:\s*([a-z(]+)", page)
          if m != "none"]
    check("live backdrop-filter rules kept under 10", len(bf) < 10,
          "found %d" % len(bf))

    # 9. Padding. A frame that reserves a whole viewport for four lines is
    #    what makes a deck feel padded, so the height floor stays under one.
    #    And the four-stat row used to wrap 3 + 1 and orphan its last figure,
    #    so stat rows are an explicit grid where no row length can orphan.
    # Both sides are space-stripped: calc() needs spaces around its operators
    # to be valid CSS, so the needle has to lose them too.
    tight = page.replace(" ", "")
    check("frame height floor is under a full viewport",
          "min-height:calc(78svh-62px)" in tight)
    check("stat rows are an explicit grid, not a wrapping flex line",
          ".row:has(>.stat){display:grid" in tight)

    # 10. Navigation. All measured at 1097x583, which is what a 1920x1080
    #     laptop reports at the Windows 11 default 175% scaling - the common
    #     case, not an edge one. These assert the mechanism is present, not
    #     that the arithmetic still holds, so re-measure when the frame count
    #     or the section names change.
    flat = tight.replace("\n", "")

    # 10a. The tick rail is one tick per frame, fixed and vertically centred,
    #      so the frame count sets its height. At 32 frames the old fixed
    #      9px/6px metrics came to 618px in a 583px viewport: the first and
    #      last ticks ran off screen and could not be clicked. vh metrics fit
    #      any height; the clamp ceilings leave a tall screen unchanged.
    check("tick rail is sized in vh so it fits a short viewport",
          "gap:clamp(2px,.8vh,6px)" in flat
          and "height:clamp(6px,1.1vh,9px)" in flat,
          "tick rail is back on fixed px metrics")

    # 10b. The rail's container box is 60px wide and full height, so without
    #      pointer-events:none it swallows hovers and clicks over the left
    #      edge of the text column.
    m = re.search(r"#prog\{[^}]*\}", page)
    check("tick rail container does not swallow pointer events over the text",
          m and "pointer-events:none" in m.group(0))

    # 10c. The text column has to clear the rail. --pad is 3.4vw, which only
    #      exceeds the rail's 60px above ~1765px, so the rail overlapped text
    #      on essentially every laptop: at 1097 text started at x=37 and the
    #      rail reached x=60.
    check("text column is given a gutter that clears the tick rail",
          "--pad:max(4.75rem,3.4vw)" in flat)

    # 10d. #rail is overflow:hidden, so when the header runs out of room it
    #      drops its last section silently - the ninth vanished at 1097 with
    #      nothing on screen saying it existed. Room is made by dropping the
    #      frame label, the redundant one: the rail already marks the current
    #      section and the frame's h2 is on screen saying the same words.
    check("header drops the redundant label before the section rail can clip",
          "@media(max-width:1400px){#head.where{display:none}" in flat)

    # 10e. The gutter widening was first scoped to 1025-1420, reasoning that a
    #      wider viewport centres the --col column clear of the rail. True of
    #      frames that use --col, false of every frame that pads .hfin
    #      directly - the cover among them. At 1918 the clamp ceiling gave a
    #      54px gutter against a 60px rail.
    check("the rail gutter holds at every width the rail is drawn at",
          "@media(min-width:1025px){:root{--pad:max(4.75rem,3.4vw)}" in flat,
          "the gutter is scoped to a width band again")

    # ------------------------------------------------- 11. nothing overlaps
    # Four mechanisms, one symptom. Each of these shipped, and each came back
    # from review as "overlapping sections", so each gets its own check.

    # 11z. THE CHECK THAT CATCHES THE OTHER CHECKS LYING. Read it first.
    #      A comment edit once left an unmatched */ above #cover>.hfin. The
    #      prose after it was not CSS, the parser discarded input until it
    #      could resynchronise, and the entire #cover>.hfin block was
    #      dropped - so .hf>.hfin's padding SHORTHAND silently reset
    #      padding-bottom and the cover's headline figures went back under
    #      the scroll cue.
    #
    #      Every substring gate in this section still passed, because the
    #      text was in the file. A text-matching verifier cannot see the
    #      difference between CSS that is present and CSS that is applied.
    #      Balanced delimiters is the cheapest thing that can: an odd count
    #      means at least one rule after the break is not being parsed.
    css = page.split("<style>", 1)[-1].split("</style>", 1)[0]
    n_open, n_close = css.count("/*"), css.count("*/")
    check("every CSS comment is closed exactly once",
          n_open == n_close,
          "%d opened, %d closed - rules after the mismatch will not parse"
          % (n_open, n_close))
    check("no comment prose escapes into the CSS between rules",
          not re.search(r"\*/\s*\n\s+[A-Za-z][a-z]+ [a-z]", css),
          "a line of prose sits outside a comment; the next rule is eaten")

    # 11a. THE STICKY SCROLLPORT TRAP, and the reason this section exists.
    #      overflow:hidden was on table.matrix for the 14px radius. Any
    #      overflow other than visible makes an element a scrollport, and a
    #      sticky descendant resolves against its NEAREST scrollport - so
    #      thead{top:62px} pinned itself 62px below the TABLE's own top,
    #      permanently, at every scroll position. Measured: thead top minus
    #      table top was a constant +62 while row 1 sat at +35, putting the
    #      header row under row 1 and over row 2 in every cluster table.
    #      clip-path rounds the corners without creating a scrollport.
    m = re.search(r"table\.matrix\{[^}]*\}", flat)
    check("the dimension table rounds its corners without becoming a "
          "scrollport",
          m and "clip-path:inset(0round14px)" in m.group(0)
          and "overflow:hidden" not in m.group(0),
          "table.matrix is back on overflow:hidden - its sticky header will "
          "detach from the viewport and paint over the rows")

    # 11b. The findings list is the one scrollbox with a sticky panel above
    #      it, so a fraction of the viewport cannot size it: pinned filters
    #      at 62px plus a 204px panel put the list top at 266, and a 62vh
    #      (361px) list then ended at 627 in a 583px viewport. It could not
    #      fit on screen at any scroll position - measured 0 cards visible.
    check("the findings list is sized against the space the filters leave",
          "#flist{max-height:max(220px,calc(100svh-62px-var(--fh,190px)"
          "-1.1rem))}" in flat,
          "the findings list is back on a blunt viewport fraction")
    check("the filter panel publishes its measured height for that "
          "subtraction",
          "--fh" in page and "ResizeObserver(measFh)" in flat)

    # 11b-ii. A register that lists every problem and hides every remedy
    #      behind a disclosure reads as a list of complaints - the reader
    #      must open all of them to learn that each one has an answer. The
    #      one-line imperative belongs on the closed card. And it must be the
    #      SAME string the opened card carries: two sources for one
    #      instruction is how the two of them drift apart.
    n_ffix = page.count('<div class="ffix">')
    n_card = page.count('<details class="fcard')
    check("every closed finding card states its fix without being opened",
          n_ffix == n_card == len(ids),
          "%d fix lines, %d cards, %d findings"
          % (n_ffix, n_card, len(ids)))
    pairs = re.findall(
        r'<div class="ffix"><b>Fix</b> (.*?)</div>.*?'
        r'<div class="act"><b>Action:</b> (.*?)\. <span class="tiny">',
        page, re.S)
    check("a card's fix line and its action line are one string, not two",
          len(pairs) == len(ids) and all(a == b for a, b in pairs),
          "%d pairs matched, %d differ"
          % (len(pairs), sum(1 for a, b in pairs if a != b)))

    # 11c. The bottom of the viewport is not empty: the scroll cue, the
    #      confidentiality line and the find button are all fixed and live in
    #      it. The cover was 733px of content in a 583px viewport, so the
    #      last 150px of scroll slid the headline figures underneath them.
    #
    #      The reserve must be MEASURED, not written as a constant. Two
    #      rem-valued guesses shipped and both were wrong, because the cue is
    #      sized in px and the footer in rem while the reserve was in rem:
    #      correct at the one viewport its author had open and wrong at every
    #      other. --botchrome is published from the live rects, exactly the
    #      way --fh already is for the filter panel.
    #      The scroll cue is in the reserve but not in the measurement. It
    #      is positioned by --botchrome, so measuring its position would make
    #      the value chase itself - but its HEIGHT does not depend on its
    #      position, so --cueh is published separately and added here.
    #      Leaving it out put the cover's headline figure under the cue at
    #      360x640.
    m = re.search(r"#cover>\.hfin\{[^}]*\}", flat)
    check("the cover reserves the strip the fixed bottom chrome occupies",
          m and "padding-bottom:calc(var(--botchrome,96px)"
                "+var(--cueh,34px)+1.9rem)" in m.group(0),
          "the reserve is back to a constant somebody chose")
    check("the reserve clears the scroll cue as well as the band",
          "--cueh" in page and "offsetHeight" in flat,
          "--cueh is not published, so the cue's strip is unreserved")
    #      The measured set is the footer band and the find button, and it
    #      must NOT include the scroll cue. The cue is POSITIONED by
    #      --botchrome, so letting it also define --botchrome makes the value
    #      chase itself: each measurement pushes the cue up, which raises the
    #      next measurement. Excluding it is the fix, so the exclusion is what
    #      gets gated. NB: flat has had every space removed, so the
    #      declaration reads "varbotEls".
    m_bot = re.search(r"varbotEls=\[(.*?)\];", flat, re.S)
    check("the reserve is measured from the fixed chrome, not written down",
          "--botchrome" in page and "measBot" in flat and m_bot
          and "getElementById('foot')" in m_bot.group(1)
          and "getElementById('find')" in m_bot.group(1),
          "nothing publishes --botchrome, so the fallback is the only value")
    check("the element positioned by the reserve does not also define it",
          m_bot and "getElementById('cue')" not in m_bot.group(1),
          "#cue is back in botEls, so --botchrome chases its own value")
    #      And the cover must FIT, or a centred flex box overflows both ends
    #      and no bottom reserve helps. Two tiers, because one had a cliff:
    #      below 760 the content was 469px and above it 675px, so an 800px
    #      window rendered the full-size cover into 580px of space. The
    #      boundaries are 860 and 660, and the width floor is 761 so that a
    #      window exactly 1024 wide is not left with neither tier.
    check("the cover is also sized for a short viewport, not width alone",
          "@media(min-width:761px)and(max-height:860px){#cover" in flat
          and "@media(min-width:761px)and(max-height:660px){#cover" in flat,
          "a cover height tier is missing or is gated above 1024px again")
    check("a centred cover cannot lose its own title off the top",
          m and "justify-content:safecenter" in m.group(0),
          "plain centring clips the kicker under the header on overflow")

    # 11d. #foot is fixed, so it crosses body text at some scroll position on
    #      every frame. The first version said "no layout avoids that" and
    #      shipped a rounded translucent pill floating in the text column,
    #      blurred behind so it would read as chrome. It did not: at 0.82
    #      alpha the paragraph showed through it, and a reader screenshotted
    #      exactly that as an overlap defect.
    #
    #      The comment was wrong. A layout DOES avoid it: dock the line to
    #      the viewport edge as a full-bleed opaque band, the same shape as
    #      the header at the top. An edge band reads as furniture rather than
    #      as content, and it can be reserved against, which a floating
    #      island cannot.
    #
    #      So the gate is geometric, not cosmetic. Full width, on the bottom
    #      edge, opaque, click-through. And NOT a pill: no border-radius, and
    #      no blur standing in for opacity.
    m = re.search(r"#foot\{[^}]*\}", flat)
    foot = m.group(0) if m else ""
    check("the fixed confidentiality line is a full-bleed edge band, "
          "not a pill",
          all(s in foot for s in ("position:fixed", "left:0", "right:0",
                                  "bottom:0", "background:linear-gradient("))
          and "border-radius" not in foot,
          "#foot floats in the text column again, so it crosses the "
          "paragraph it sits over instead of bounding it")
    check("the fixed confidentiality line is click-through and opaque",
          "pointer-events:none" in foot and "backdrop-filter" not in foot,
          "either it eats clicks on the text beneath it, or it is "
          "translucent and blurred - which is what a reader reported")
    #      The find button is docked into that same band rather than floating
    #      beside it, so the bottom chrome is one strip and not two objects.
    m = re.search(r"#find\{[^}]*\}", flat)
    check("the search affordance is docked into the bottom band",
          m and "position:fixed" in m.group(0) and "bottom:4px" in m.group(0),
          "#find has floated back out of the band")

    # 11e. The enforcement ladder is the one instrument every score is
    #      produced by, so a reader who cannot follow it cannot use any other
    #      frame. It shipped as five rows of unlabelled columns whose fourth
    #      column answered a question that was never printed.
    check("the ladder columns are labelled and share one column definition",
          "--ladder-cols:" in flat
          and flat.count("grid-template-columns:var(--ladder-cols)") >= 2
          and '<div class="rungkey">' in page,
          "the rungs have no heading row, or the headings set their own "
          "columns and will drift out of alignment")
    check("every rung answers the enforcement question in plain words",
          len(re.findall(r'class="rung[ "]', page)) == 5
          and page.count('<div class="en">') == 5,
          "%d rungs, %d enforcement cells"
          % (len(re.findall(r'class="rung[ "]', page)),
             page.count('<div class="en">')))
    #      And one control is walked up three levels, because the common
    #      misreading is that the levels are five different controls rather
    #      than five answers about one. That example is the content pack's,
    #      since it only works if the sentence is about their own solution.
    check("the deck works one control through three levels",
          '<div class="worked">' in page
          and len(re.findall(r'<li><span class="wl">', page)) == 3,
          "the worked example is missing or is not three levels")
    check("gating dimensions are defined where they are used",
          "gatingdimensionisoneofthe" in flat,
          "the frame counts the gates without saying why they stop a "
          "release")

    # Word divides a table equally between its columns unless told otherwise,
    # and equal is only ever right by accident: a column holding "L1" got the
    # same width as one holding a 150-character sentence. Word also discards
    # explicit widths unless the layout is declared fixed, so both halves are
    # checked - that the widths were set, and that they were not then ignored.
    with zipfile.ZipFile(config.out_path(brand.REPORT_BASENAME + ".docx")) as z:
        doc = z.read("word/document.xml").decode("utf-8")
    tbls = re.findall(r"<w:tbl>.*?</w:tbl>", doc, re.S)
    unfixed = [t for t in tbls if 'w:tblLayout w:type="fixed"' not in t]
    check("every docx table is laid out to widths we chose, not Word's",
          tbls and not unfixed,
          "%d of %d tables would be re-laid out by Word, discarding the widths"
          % (len(unfixed), len(tbls)))
    widest = max((max(int(w) for w in cols) / min(int(w) for w in cols)
                  for cols in (re.findall(r'<w:gridCol w:w="(\d+)"', t)
                               for t in tbls) if cols), default=0)
    check("at least one docx table is sized to its content, not evenly",
          widest > 1.5,
          "every table's columns are within 1.5x of each other, which is what "
          "equal widths look like - size_columns is not being called")

    # The gate above only asserts a lede EXISTS, which is easy to satisfy badly:
    # reading all 32 end to end found one lede pasted verbatim onto a second frame
    # and three cluster frames sharing a sentence. The fix was to derive each one
    # from the run record, and this is the gate that keeps it fixed - the same
    # sentence appearing twice means one of the two frames is not being explained,
    # it is being padded. The plugin engine reintroduced exactly this by reusing
    # CHAIN_LEDE on both the instrument frame and the cluster frame.
    _ledes = [re.sub(r"<[^>]+>", "", m).strip()
              for m in re.findall(r'<p class="lede">(.*?)</p>', page, re.S)]
    _dupes = sorted(set(l for l in _ledes if len(l) > 60 and _ledes.count(l) > 1))
    check("no two frames are explained by the same sentence",
          not _dupes,
          "; ".join("%dx %r" % (_ledes.count(d), d[:70]) for d in _dupes))

    # ------------------------------------------------ gates and evidence ---
    # Six checks on the half of the instrument that decides go-live. Each one
    # exists because the failure it catches is silent: the artefact still
    # builds, the numbers still add up, and the sentence the client reads is
    # stronger than the evidence behind it.
    import canvas
    import outcomes

    _gate_state = {d: gen.gate_state(d) for d in canvas.GATE_IDS}
    _findings_on = {}
    for _f in gen.FINDINGS.values():
        _findings_on.setdefault(_f["dimension_id"], []).append(_f)

    # VC-G1. GS-1. A gate nobody could assess must not be totalled with the
    # gates that were assessed and found wanting. The headline count is the
    # number most often quoted back at us in a steering meeting, so if it
    # folds four states into one the meeting is being misled by arithmetic.
    _hdr = gen.counts()
    _states = outcomes.summary(gen.SCORES, gen.at_bar)
    check("the gate count totals every gate exactly once",
          sum(_states.values()) == len(canvas.GATE_IDS)
          and _states["PASS"] == _hdr["N_GATES_AT_BAR"],
          "%d gates, states total %d, PASS=%d but the headline says %d at the bar"
          % (len(canvas.GATE_IDS), sum(_states.values()),
             _states["PASS"], _hdr["N_GATES_AT_BAR"]))

    # VC-G2. EG-5. "Fail -- confirmed" is the language of a claim about the
    # solution. Nothing may enter that state without someone having looked.
    _unearned = [d for d, s in _gate_state.items()
                 if s == "FAIL_CONFIRMED"
                 and outcomes.best_grade(gen.SCORES[d]) not in outcomes.CONFIRMING_GRADES]
    check("no gate is called a confirmed failure without confirming evidence",
          not _unearned,
          "dimension(s) %s are in FAIL_CONFIRMED on evidence below E3, which "
          "asserts a deficiency nobody observed"
          % ", ".join(str(d) for d in _unearned))

    # VC-G3. EG-1..EG-3. The level a score claims against the grade of evidence
    # under it. The server refuses this at write time; this catches a run record
    # hand-edited afterwards, which is the only way it can still happen.
    _overclaim = [(d, outcomes.grade_violation(gen.SCORES[d]))
                  for d in sorted(gen.SCORES)]
    _overclaim = [(d, why) for d, why in _overclaim if why]
    check("no level is recorded above the grade of evidence behind it",
          not _overclaim,
          "; ".join("dimension %d: %s" % (d, why.split(".")[0])
                    for d, why in _overclaim[:4]))

    # VC-G4. An ungraded gate is not a passing gate, it is an unasked question.
    # This reports rather than assumes, because the engine silently assuming the
    # best case is precisely the failure mode the grades were added to stop.
    _ungraded = [d for d in sorted(canvas.GATE_IDS)
                 if _gate_state[d] not in ("CNA", "NA")
                 and outcomes.best_grade(gen.SCORES[d]) is None]
    check("every scored gate records the grade of its evidence",
          not _ungraded,
          "dimension(s) %s carry a level with no evidence_grade, so nothing "
          "downstream can tell a tested control from a described one"
          % ", ".join(str(d) for d in _ungraded))

    # VC-G5. The wording rule, applied where the overclaim actually happens.
    _wording = []
    for d in sorted(canvas.GATE_IDS):
        for where, term in outcomes.wording_review(
                gen.SCORES[d], _gate_state[d], _findings_on.get(d, [])):
            _wording.append("dimension %d %s: %r" % (d, where, term))
    check("nothing not demonstrated is written in the language of failure",
          not _wording,
          "%s. Open with one of: %s"
          % ("; ".join(_wording[:4]),
             ", ".join(outcomes.PREFERRED_OPENERS[:2])))

    # VC-G6. GS-1 again, read off the artefacts rather than the run record.
    # The deck is allowed to say "Not demonstrated"; it is not allowed to print
    # the word FAILED on a tile whose state is not a failure. This is the check
    # that would have caught the original defect, where every gate below the bar
    # rendered "NOT AT L4" in the same red as a confirmed deficiency.
    _softfail = sum(1 for s in _gate_state.values() if not outcomes.is_failure(s)
                    and outcomes.blocks_ready(s))
    _hardfail = sum(1 for s in _gate_state.values() if outcomes.is_failure(s))
    check("the artefacts distinguish a failed gate from an unproven one",
          _softfail == 0 or outcomes.label("FAIL_NOT_DEMONSTRATED").lower() in page.lower(),
          "%d gate(s) are blocking without being failures and the deck never "
          "uses the words %r, so a reader has no way to tell them from the %d "
          "that were confirmed deficient"
          % (_softfail, outcomes.label("FAIL_NOT_DEMONSTRATED"), _hardfail))

    # VC-G7. A waiver has to be able to go stale. "Does not apply" and "could
    # not assess" are the two claims in the instrument that remove a dimension
    # from the verdict, which makes them the two worth re-reading -- and until
    # they were bound to the engagement facts they rest on, a basis was free
    # text tied to nothing and survived the change that falsified it. Bound
    # over what the system does (NA) or what access we had (CNA), so a profile
    # edit re-activates exactly the waivers it invalidates and no others.
    _profile = gen.RUN.get("engagement_profile")
    _stale_waivers = [w for w in
                      (outcomes.waiver_staleness(s, _profile)
                       for s in gen.SCORES.values()) if w]
    check("every waived dimension is bound to the engagement it was waived for",
          not _stale_waivers,
          "%d waiver(s) no longer hold. %s"
          % (len(_stale_waivers), " ".join(_stale_waivers[:3])))

    # -------------------------------------------------------- discipline ---
    # A backlog is unplannable until you know which skill set each item needs,
    # so full coverage is gated the same way ACTION is. The second check is
    # the one with teeth: if every finding routes to one discipline the field
    # is decoration, not routing, and someone has tagged on autopilot.
    _undisc = [k for k in gen.FINDINGS if int(k) not in gen.DISCIPLINE]
    check("every finding says which discipline does the work",
          not _undisc,
          "%d findings have no DISCIPLINE in actions.py: %s"
          % (len(_undisc), ", ".join("F-" + k for k in _undisc[:8])))
    _dset = set(gen.DISCIPLINE[int(k)] for k in gen.FINDINGS)
    check("the discipline split actually discriminates",
          len(_dset) >= 3,
          "all %d findings fall in %d discipline(s) (%s) - a field that does "
          "not split the backlog is not routing it"
          % (len(gen.FINDINGS), len(_dset), ", ".join(sorted(_dset))))
    import gen_deck
    _known = set(gen_deck.DISCIPLINE_LABEL)
    check("no finding is routed to a discipline the engine cannot label",
          _dset <= _known,
          "unknown discipline(s): %s" % ", ".join(sorted(_dset - _known)))

    # ---------------------------------------------------------- escaping ---
    # We quote the subject system's own strings at length: prompt text, site
    # property defaults, error messages, entity names. If any of that reaches
    # the artefact unescaped, then auditing a system that contains a hostile
    # string means executing it in the browser of whoever reads the report.
    #
    # These are active probes rather than pattern matches over the output,
    # because the defect is an absence and you cannot grep for an absence.
    # Each renders a component with a payload and asserts the payload came
    # back inert - negative controls in the same sense as the overlap probe.
    import diagrams
    BREAKOUT = '"><script>alert(1)</script>'
    _svgs = [
        diagrams.flow([(0, BREAKOUT, BREAKOUT, [(BREAKOUT, BREAKOUT)])],
                      [(0, BREAKOUT, BREAKOUT)], [(0, BREAKOUT, BREAKOUT)],
                      BREAKOUT),
        diagrams.sequence([(BREAKOUT, "ok", BREAKOUT, BREAKOUT)],
                          {"ok": BREAKOUT}, BREAKOUT),
    ]
    check("a hostile string in diagram data cannot break out of the SVG",
          not any("<script>" in s for s in _svgs),
          "an unescaped interpolation let a payload close its attribute and "
          "open a live script node - every text node and every aria-label in "
          "diagrams.py must go through _x()")

    # Assert the property on the built file too, not just the generator. The
    # deck ships exactly one inline script block and no element-level
    # handlers, so an on*= attribute anywhere else came from content.
    _body = re.sub(r"<(script|style)\b.*?</\1>", "", page, flags=re.S | re.I)
    _stray = re.findall(r"<\s*(?:script|img|svg|iframe|object|body)\b[^>]*?\s"
                        r"on[a-z]+\s*=", _body, re.I)
    check("no event handler reached the deck from content",
          not _stray,
          "%d inline event handlers in the deck body, outside the one script "
          "block we emit - these came from interpolated content" % len(_stray))

    # 12. The plugin's own README, held to the same rule as the repo's.
    #
    #     This one is not optional and not conditional: it ships *inside* the
    #     plugin, so it is the front page of the uploaded archive and the only
    #     document a desktop-app installer sees. It had gone stale in the worst
    #     available way -- it documented two of three commands, two of three
    #     skills and eight of sixteen tools, so the design half of the
    #     instrument was invisible to anyone who installed it and read what came
    #     with it. Nothing failed, because every README gate we had pointed at
    #     the repo root, which a client never receives.
    _plugin_dir = os.path.dirname(config.ENGINE_DIR)
    with open(os.path.join(_plugin_dir, "README.md"), encoding="utf-8") as _h:
        _prm = _h.read()
    with open(os.path.join(_plugin_dir, "server", "server.py"),
              encoding="utf-8") as _h:
        _psrc = _h.read()

    _ptools = set(re.findall(r"@mcp\.tool\(\)\s*\ndef\s+(\w+)", _psrc))
    _pdoc = set(re.findall(r"^\|\s*`(\w+)`\s*\|", _prm, re.M))
    _pmissing = sorted(_ptools - _pdoc)
    _pclaim = re.search(r"(\d+)\s+tools\b", _prm)
    _pn = int(_pclaim.group(1)) if _pclaim else -1
    check("the plugin README documents every MCP tool the server exposes",
          not _pmissing and _pn == len(_ptools),
          "the server exposes %d tools and the plugin README advertises %s%s. "
          "This README is the front page of the uploaded plugin, so a tool "
          "missing from it is a tool nobody who installs this knows exists."
          % (len(_ptools), _pn if _pn >= 0 else "no number",
             ", missing: " + ", ".join(_pmissing) if _pmissing else ""))

    # Commands and skills are directories on disk. A command the README does
    # not name is a command nobody runs, and /design-my-pipeline -- the entire
    # design half -- shipped undocumented for exactly this reason.
    _cmds = sorted(f[:-3] for f in os.listdir(
        os.path.join(_plugin_dir, "commands")) if f.endswith(".md"))
    _unnamed_cmds = [c for c in _cmds if "/%s" % c not in _prm]
    check("the plugin README names every command the plugin installs",
          not _unnamed_cmds,
          "commands/%s.md ships and the plugin README never mentions /%s, so "
          "it is installed and undiscoverable."
          % (".md, commands/".join(_unnamed_cmds), _unnamed_cmds[0]
             if _unnamed_cmds else ""))

    _skills = sorted(d for d in os.listdir(os.path.join(_plugin_dir, "skills"))
                     if os.path.isfile(os.path.join(
                         _plugin_dir, "skills", d, "SKILL.md")))
    _unnamed_skills = [s for s in _skills if s not in _prm]
    check("the plugin README names every skill the plugin installs",
          not _unnamed_skills,
          "skills/%s ships and the plugin README does not name it. A skill is "
          "standing instruction text that fires on a matching turn, so an "
          "undocumented one is behaviour the installer did not know they got."
          % ", skills/".join(_unnamed_skills))

    # The design half's generator, exercised rather than inspected.
    #
    # Every other check in this file reads the assessment artefacts, which are
    # built from a content pack and a run record. `gen_pipeline.py` is built
    # from neither, so nothing here would have touched it, and a generator
    # nothing runs is a generator that breaks on the day a client runs it.
    #
    # The probe is a minimal design -- a profile and nothing else. That is the
    # shape with the most ways to fail: no decisions, no open items, every
    # required section a hole. And it asserts the property that matters more
    # than "it produced output": every dimension is on the page. The one defect
    # this generator could have that nobody would notice is quietly dropping a
    # dimension from the acceptance criteria, producing a shorter,
    # better-looking, wrong document.
    import designspec
    import gen_pipeline
    import gen_spec
    _probe = designspec.new_design("verify-probe", "Verify Probe")
    _probe["profile"] = designspec.validate_profile({
        "autonomy_class_observed": "A4_act_autonomously",
        "agency_scope": "S4", "consequence_tier": "severe"})
    try:
        _ppage = gen_pipeline.render(_probe)
        _pgone = [d for d in canvas.DIMENSIONS
                  if 'id="d%02d"' % d not in _ppage]
        _perr = ("%d dimension(s) absent: %r" % (len(_pgone), _pgone)
                 if _pgone else "")
    except Exception as _e:                              # noqa: BLE001
        _perr = "%s: %s" % (type(_e).__name__, _e)
    check("the design visualiser renders every dimension from a bare profile",
          not _perr,
          "gen_pipeline.render() on a design with a profile and nothing else "
          "%s. A design with no sections filled is the shape a client hits "
          "first, and dropping a dimension from the acceptance criteria "
          "produces a shorter, better-looking, wrong document." % _perr)

    # The same escaping property the assessment deck is held to. This page
    # quotes the user's own prose verbatim -- that is the point of it -- and
    # renders a deliberately small Markdown subset over it, so the subset is
    # where a payload would get through. Escape first, decorate after; this
    # asserts that order actually holds.
    _hostile = dict(_probe)
    _hostile["name"] = BREAKOUT
    _hostile["decisions"] = {str(n): BREAKOUT for n, _ in gen_spec.SECTIONS
                             if n not in (gen_spec.BAR_SECTION,
                                          gen_spec.ACCEPTANCE_SECTION,
                                          gen_spec.OPEN_SECTION)}
    _hostile["open_decisions"] = [{"title": BREAKOUT, "detail": BREAKOUT}]
    _hpage = gen_pipeline.render(_hostile)
    _hbody = re.sub(r"<(script|style)\b.*?</\1>", "", _hpage,
                    flags=re.S | re.I)
    check("a hostile string in a design cannot execute in the visualiser",
          "<script>" not in _hbody,
          "a payload in the design record's prose survived into the page as a "
          "live script node. The Markdown subset must escape first and "
          "decorate after, never the other way round.")

    # 13. The repo's own README, held to the repo's own rule.
    #
    #     "A number exists in exactly one place" is the first of the two rules
    #     this instrument exists to protect, and the README was breaking it:
    #     it said 67 consistency checks while this file ran 87, and "four
    #     fixed forms" while the canvas defined five. Both had been wrong
    #     across more than one release. Nothing failed, because every gate we
    #     had pointed at the generated artefacts and none pointed at the
    #     document a reader meets first.
    #
    #     These run last because the check count is only known once the rest
    #     of the run is in RESULTS. Keep them last, and keep them counting
    #     themselves.
    #
    #     Skipped entirely outside a checkout: the plugin installs without the
    #     repo root, so the file genuinely is not there. That is inapplicable,
    #     not loosened -- the checks are unconditional whenever it exists.
    _repo = os.path.dirname(os.path.dirname(os.path.dirname(config.ENGINE_DIR)))
    _readme = os.path.join(_repo, "README.md")
    if os.path.isfile(_readme):
        with open(_readme, encoding="utf-8") as _h:
            _rm = _h.read()

        _engine_mods = sorted(f for f in os.listdir(config.ENGINE_DIR)
                              if f.endswith(".py") and not f.startswith("__"))
        _unnamed = [f for f in _engine_mods if f not in _rm]
        check("the README's repository layout names every engine module",
              not _unnamed,
              "engine/%s exists and the README's layout block does not mention "
              "it, so a reader is told the engine is smaller than it is. "
              "contract.py and deck_audit.py were both missing this way."
              % ", engine/".join(_unnamed))

        _canvas = os.path.join(os.path.dirname(config.ENGINE_DIR),
                               "server", "canvas.json")
        with open(_canvas, encoding="utf-8") as _h:
            _n_verdicts = len(json.load(_h)["verdicts"])
        _words = {3: "three", 4: "four", 5: "five", 6: "six", 7: "seven"}
        _want = _words.get(_n_verdicts, str(_n_verdicts))
        _wrong = sorted({w for w in re.findall(
            r"\b(three|four|five|six|seven|\d+)\s+(?:fixed\s+)?(?:verdict\s+)?"
            r"forms\b", _rm, re.I)} - {_want})
        check("the README states as many verdict forms as the canvas defines",
              not _wrong,
              "the canvas defines %d verdicts and the README says %s. The "
              "fifth form, 'Incomplete - not assessable', is the one that "
              "stops an unanswered question being reported as a failed "
              "control, so a README that omits it misdescribes the "
              "instrument's honesty guarantee."
              % (_n_verdicts, " and ".join(_wrong)))

        # The README's strongest safety claim is that the repo refuses a
        # client's material "rather than relying on anyone remembering". It was
        # not true. `content-*/` does not match `content/` -- the glob needs
        # the literal hyphen -- and `content/` is both the engine's default and
        # the path the artefacts skill and its command tell an operator to
        # type. Every documented route led to the one directory git would have
        # offered to commit.
        #
        # So take the content directories our own documentation names and hold
        # .gitignore to them. Placeholder forms like content-<engagement> are
        # resolved to a concrete example first, because the pattern that has to
        # match is the one the operator ends up with.
        _ignore = os.path.join(_repo, ".gitignore")
        _docs = [_readme, _ignore]
        for _base, _, _files in os.walk(os.path.dirname(config.ENGINE_DIR)):
            _docs += [os.path.join(_base, f) for f in _files
                      if f.endswith(".md")]
        _named = set()
        for _d in _docs:
            if not os.path.isfile(_d):
                continue
            with open(_d, encoding="utf-8") as _h:
                # Only tokens that actually look like a pack directory. These
                # files discuss the flag in prose as well as showing it in
                # commands ("--content is omitted", "every --content path"),
                # and a bare \S+ capture harvests "is" and "path" and reports
                # them as exposed directories. Packs are named content*; that
                # is the convention the ignore rule is built on.
                for _m in re.findall(r"--content\s+(content[^\s\\]*)",
                                     _h.read()):
                    _named.add(re.sub(r"<[^>]+>", "acme", _m.rstrip("/")))
        _pats = []
        with open(_ignore, encoding="utf-8") as _h:
            _pats = [ln.strip().rstrip("/") for ln in _h
                     if ln.strip() and not ln.startswith(("#", "!"))]
        _exposed = sorted(d for d in _named
                          if not any(fnmatch.fnmatch(d, p) for p in _pats))
        check("every content pack path the docs name is refused by .gitignore",
              not _exposed,
              "the documentation tells an operator to put a content pack in "
              "%s, and .gitignore does not cover it. A content pack holds the "
              "client's narrative and candid analysis. The README claims the "
              "repo refuses this rather than relying on anyone remembering, "
              "so either the ignore rule or the claim is wrong -- and it must "
              "not be the claim." % ", ".join(_exposed))

        # Same class as the check count: a figure about the code, kept by hand
        # in prose. The README argues for two skills rather than one on the
        # grounds that merged they would be N lines, and N was 924 against an
        # actual 1013. The argument is right and the number was evidence for
        # it, which is exactly the kind of number that must not be stale.
        _skills = os.path.join(os.path.dirname(config.ENGINE_DIR), "skills")
        _lines = 0
        for _base, _, _files in os.walk(_skills):
            for _f in _files:
                if _f == "SKILL.md":
                    with open(os.path.join(_base, _f), encoding="utf-8") as _h:
                        _lines += sum(1 for _ in _h)
        _claim = re.search(r"Merged,?\s+that\s+is\s+([\d,]+)\s+lines", _rm)
        check("the README's merged-skill line count matches the skills",
              bool(_claim) and int(_claim.group(1).replace(",", "")) == _lines,
              "the README says merged the two skills are %s lines and they are "
              "%d. It is the evidence for splitting them, so it has to be the "
              "real number."
              % (_claim.group(1) if _claim else "no number", _lines))

        # The generated extract of the canvas, held to the canvas. docs/vnext
        # asserts in its own README that this happens on every build, and it
        # did not: gen_canvas_docs.py grew a --check mode that nothing called.
        # A 367-line hand-checkable copy of 115 level definitions is exactly
        # the second source of truth the repo's first rule exists to stop, and
        # a gap map written against a stale extract is worse than no gap map
        # because it reads as though somebody checked.
        import gen_canvas_docs
        _stale = ""
        if os.path.isfile(gen_canvas_docs.DOC_PATH):
            with open(gen_canvas_docs.DOC_PATH, encoding="utf-8") as _h:
                _stale = "" if _h.read() == gen_canvas_docs.render() else "differs"
        else:
            _stale = "missing"
        check("the generated canvas extract matches the canvas",
              not _stale,
              "docs/vnext/current-canvas.md %s. Run: python "
              "engine/gen_canvas_docs.py" % _stale)

        # The README's pictures, held to the canvas the same way the prose is.
        # They are generated from canvas.json and then committed, which makes
        # them the one artefact in the repo that can go stale without anything
        # reading differently -- nobody diffs an SVG, and a renamed dimension
        # would sit there animating its old name on the front page. The
        # generator's own `check_count` docstring records the last time this
        # happened: a frame saying 67 beside a README saying 104.
        #
        # Rendered and compared, never written, so the gate reports the drift
        # rather than quietly repairing it. Newlines are normalised because a
        # Windows checkout stores LF and hands back CRLF, which is a
        # difference in the file and not in the picture.
        _assets = os.path.join(_repo, "assets", "make_assets.py")
        if os.path.isfile(_assets):
            import importlib.util
            _spec = importlib.util.spec_from_file_location("make_assets",
                                                           _assets)
            _mk = importlib.util.module_from_spec(_spec)
            _spec.loader.exec_module(_mk)
            _drifted = []
            for _name, _svg in _mk.frames():
                _p = os.path.join(_repo, "assets", _name)
                if not os.path.isfile(_p):
                    _drifted.append(_name + " (missing)")
                    continue
                with open(_p, encoding="utf-8") as _h:
                    if _h.read().replace("\r\n", "\n") != _svg:
                        _drifted.append(_name)
            check("the README's generated frames match the canvas",
                  not _drifted,
                  "%s differ(s) from what assets/make_assets.py renders now. "
                  "Run: python assets/make_assets.py -- and do not hand-edit "
                  "the SVG, which is how the last one went stale."
                  % ", ".join(_drifted))

        # Every relative link in our own markdown resolves. Found by hand:
        # docs/vnext/README.md linked criteria-classification.md, which was
        # never written. A repo whose selling point is that it cannot
        # contradict itself cannot ship a table of contents pointing at a file
        # that does not exist, and this is the cheapest class of defect there
        # is to gate.
        # tools/external/ holds pages that replace a repo page inside the
        # client pack, so their relative links resolve at the destination and
        # not here. They are checked where they land: make_packs.py runs this
        # same rule over the built pack, and verify.py runs inside it.
        _md = []
        for _base, _dirs, _files in os.walk(_repo):
            _dirs[:] = [d for d in _dirs
                        if d not in (".git", "__pycache__", "node_modules")]
            if os.path.relpath(_base, _repo).replace("\\", "/").startswith(
                    "tools/external"):
                continue
            _md += [os.path.join(_base, f) for f in _files if f.endswith(".md")]
        # Both syntaxes, because the README is mostly the other one. It uses
        # raw <img src="..."> throughout -- GitHub needs the tag to set a
        # width and to put two figures side by side in a table -- so matching
        # only `](target)` left every picture on the front page ungated,
        # including the seven generated SVGs. Renaming one asset would have
        # broken the images silently: a missing SVG renders as alt text, which
        # on a dark README looks close enough to deliberate that nobody files
        # it. The cheapest class of defect to gate, missed on the most-read
        # page in the repo.
        _broken = []
        for _path in _md:
            with open(_path, encoding="utf-8") as _h:
                _body = _h.read()
            _targets = (re.findall(r"\]\(([^)#:\s]+)[^)]*\)", _body)
                        + re.findall(r"<img\b[^>]*\bsrc=[\"']([^\"'#]+)",
                                     _body))
            for _target in _targets:
                if _target.startswith(("#", "/", "http", "data:")):
                    continue
                if not os.path.exists(
                        os.path.join(os.path.dirname(_path), _target)):
                    _broken.append("%s -> %s"
                                   % (os.path.relpath(_path, _repo), _target))
        check("every relative link and image in our own markdown resolves",
              not _broken,
              "%d broken reference(s): %s"
              % (len(_broken), "; ".join(_broken[:5])))

        # Third of the same class, and the one that proved the class is real:
        # the README advertised 8 tools while the server defined 9, because
        # set_engagement_profile was added and the prose was not. A reader
        # deciding whether to adopt this counts the tools in the table. The
        # table is also the only place each tool's purpose is written down, so
        # a tool missing from it is a tool nobody knows exists.
        _plugin = os.path.dirname(config.ENGINE_DIR)
        _server = os.path.join(_plugin, "server", "server.py")
        with open(_server, encoding="utf-8") as _h:
            _server_src = _h.read()
        _tools = set(re.findall(r"@mcp\.tool\(\)\s*\ndef\s+(\w+)",
                                _server_src))
        _documented = set(re.findall(r"^\|\s*`(\w+)`\s*\|", _rm, re.M))
        _undocumented = sorted(_tools - _documented)
        _claim = re.search(r"The MCP tools</b>\s*\W+\s*(\d+)\s+tools", _rm)
        _n = int(_claim.group(1)) if _claim else -1
        check("the README documents every MCP tool the server exposes",
              not _undocumented and _n == len(_tools),
              "the server exposes %d tools and the README advertises %s%s. "
              "The table is the only place a tool's purpose is written down."
              % (len(_tools), _n if _n >= 0 else "no number",
                 ", missing: " + ", ".join(_undocumented)
                 if _undocumented else ""))

        # Every store the server can be pointed at has to be pointed somewhere
        # durable, or it falls back to a path inside the installed plugin and
        # the next plugin update destroys it. AHE_DESIGN_DIR shipped unset for
        # exactly that reason: the server grew a second store, .mcp.json did
        # not follow, and the README went on claiming both survive updates.
        # Silent until a client loses a design they spent an afternoon on.
        with open(os.path.join(_plugin, ".mcp.json"), encoding="utf-8") as _h:
            _mcp = _h.read()
        _wanted = set(re.findall(r'environ\.get\(\s*"(AHE_\w*DIR)"',
                                 _server_src))
        _unset = sorted(v for v in _wanted if '"%s"' % v not in _mcp)
        check("every store the server keeps is placed where a plugin update "
              "cannot delete it",
              not _unset,
              "%s is read by server.py and not set in .mcp.json, so it falls "
              "back to a directory inside the plugin, which the next update "
              "replaces. Point it at ${CLAUDE_PLUGIN_DATA}."
              % ", ".join(_unset))

        # The command in .mcp.json is the one thing in this repo no amount of
        # reading can verify: it is handed to a different program, on someone
        # else's machine, in a shell we never see. It shipped naming `python3`,
        # which does not exist on Windows. The plugin installed, reported
        # success, and had no tools -- the failure surfaced as "the tools are
        # missing" with nothing pointing at the cause. So this check does not
        # inspect the command. It runs it, and requires the server to answer an
        # MCP initialize. Costs a few seconds; it is the only check here that
        # tests the claim the README actually makes to a new installer.
        _cfg = json.loads(_mcp)["mcpServers"]["agentic-harness-eval"]
        _cmd = [_cfg["command"]] + [
            a.replace("${CLAUDE_PLUGIN_ROOT}", _plugin) for a in _cfg["args"]]
        _hello = json.dumps({
            "jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                       "clientInfo": {"name": "verify", "version": "1"}}})
        try:
            _out = subprocess.run(_cmd, input=_hello + "\n", timeout=300,
                                  capture_output=True, text=True).stdout
            _spoke = '"serverInfo"' in _out
            _said = (_out.strip().splitlines() or [""])[0][:200]
        except Exception as _e:                      # noqa: BLE001
            _spoke, _said = False, "%s: %s" % (type(_e).__name__, _e)
        check("the MCP server command in .mcp.json actually starts a server",
              _spoke,
              "running `%s` did not answer an MCP initialize. It said: %s\n"
              "    This is the command Claude Code runs after a successful "
              "install, so a client would see a plugin that installed cleanly "
              "and exposed no tools." % (" ".join(_cmd), _said or "nothing"))

        # +1 for this check itself, which is the last one appended.
        _total = len(RESULTS) + 1
        _claimed = sorted({int(m) for m in re.findall(
            r"consistency_checks-(\d+)|(?:^|\s)(\d+)\s+(?:consistency\s+)?"
            r"checks\b|—\s*(\d+)\s+checks\b", _rm)
            for m in ([m] if isinstance(m, str) else m) if m})
        check("the README states the number of checks this file actually runs",
              _claimed == [_total],
              "this run performed %d checks and the README advertises %s. The "
              "count is quoted in the badge, the diagram alt text, the "
              "flowchart and the layout block -- all four are one number that "
              "lives in this file, so update every one of them."
              % (_total, ", ".join(str(c) for c in _claimed) or "no number"))

    failed = [name for name, ok, _ in RESULTS if not ok]
    print("%d checks, %d passed, %d failed"
          % (len(RESULTS), len(RESULTS) - len(failed), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
