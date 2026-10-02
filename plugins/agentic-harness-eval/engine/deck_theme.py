"""Every visual decision in the deck, and nothing else.
gen_deck.py owns the numbers. This module owns nothing but appearance and
behaviour, so the two can be worked on independently and a restyle can never
change a measurement. It exports:

    css(brand, sev_ink, stagger)  -> the whole stylesheet as one string
    JS                            -> the whole interaction layer as one string
    AMBIENT                       -> the background stage markup
    FAVICON                       -> an inlined SVG data URI, so the finished
                                     file makes zero network requests

Design intent, so a later change can be judged against it rather than taste:

  * The deck is dark. A risk readout that opens on a lit navy stage
    reads as an instrument, not as a document, and every red in it lands
    harder against dark than against white.
  * One accent, used sparingly. Red is reserved for gates, Critical findings
    and the bottleneck. Nothing decorative is ever red.
  * Motion carries meaning or it is removed. Slide entry is directional so the
    audience knows which way through the argument they just moved; bars grow
    from zero so the eye reads the size of the gap; figures count up so the
    number is the thing that arrives last. There is no motion that only
    decorates.
  * Every animation is transform or opacity only, so it composites on the GPU
    and a 49-finding register still scrolls at frame rate.
  * prefers-reduced-motion removes all of it, and the print path renders every
    animated end-state statically, because the deck has to survive being
    handed over as a PDF.
"""

# The severity ramp keys arrive as brand tokens; nothing here invents a colour.
# Dark-canvas tokens are derived from the brand navy by lightening in HSL, so
# the palette stays the approved one.
DARK = [
    ("--bg", "#040A14"),            # stage, darker than the brand navy
    ("--bg2", "#081326"),           # panel base
    ("--ink0", "#FFFFFF"),          # display headings
    ("--ink1", "#DDE6F2"),          # body on dark
    ("--ink2", "#93A6C0"),          # secondary
    ("--ink3", "#6B7F9C"),          # tertiary / eyebrow
    ("--glass", "rgba(255,255,255,.045)"),
    ("--glass2", "rgba(255,255,255,.075)"),
    ("--edge", "rgba(255,255,255,.10)"),
    ("--edge2", "rgba(255,255,255,.18)"),
    ("--lift", "0 18px 44px -18px rgba(0,0,0,.7)"),
    ("--ease", "cubic-bezier(.16,1,.3,1)"),
]

FAVICON = (
    "data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20"
    "viewBox='0%200%2064%2064'%3E%3Crect%20width='64'%20height='64'%20rx='14'%20"
    "fill='%23040A14'/%3E%3Cpath%20d='M20%2046V18h12a9%209%200%200%201%200%2018h-6'"
    "%20fill='none'%20stroke='%23FFFFFF'%20stroke-width='6'%20"
    "stroke-linecap='square'/%3E%3Ccircle%20cx='45'%20cy='45'%20r='5'%20"
    "fill='%23D81F26'/%3E%3C/svg%3E")

# Three drifting orbs and a grain plate. The grain is an inlined SVG turbulence
# filter, not an image, so it costs no request and scales to any viewport.
AMBIENT = (
    '<div id="amb" aria-hidden="true">'
    '<i class="orb o1"></i><i class="orb o2"></i><i class="orb o3"></i>'
    '<b class="grid"></b><b class="grain"></b><b class="vig"></b>'
    '</div>')


# The palette with no engagement behind it.
#
# An assessment deck is branded for the engagement, so its colours come out of
# the content pack. A pipeline design has no engagement and no content pack --
# somebody ran `/design-my-pipeline` on their own machine about their own
# system -- and it still has to render. These are the instrument's own colours,
# used when nobody has supplied any. `content-template/brand.py` holds the same
# eleven keys and exists to be overwritten; the keys are the contract, which is
# what `verify.py` checks.
DEFAULT_BRAND = [
    ("--navy", "#051327"),
    ("--red", "#D81F26"),
    ("--slate", "#3F4F67"),
    ("--grey", "#F3F3F3"),
    ("--foot", "#9E9E9E"),
    ("--line", "#D9DFE6"),
    ("--link", "#3574E3"),
    ("--lblue", "#8CC6ED"),
    ("--bluefill", "#EEF8FF"),
    ("--redfill", "#FFF0F1"),
    ("--green", "#2C8C6A"),
]
DEFAULT_SEV_INK = {
    "Critical": "rgba(216,31,38,1)",
    "High": "rgba(216,31,38,.62)",
    "Medium": "rgba(63,79,103,.58)",
    "Low": "rgba(63,79,103,.28)",
}


def css(brand=None, sev_ink=None, stagger=22, extra=""):
    """Return the full stylesheet. brand and sev_ink come from gen_deck.BRAND,
    or from the defaults above when there is no content pack to ask.

    `extra` is appended last, which is how the pipeline deck adds the handful of
    rules only it uses without putting them in front of a reader of the
    assessment deck who will never see them applied.
    """
    brand = DEFAULT_BRAND if brand is None else brand
    sev_ink = DEFAULT_SEV_INK if sev_ink is None else sev_ink
    root = ":root{\n"
    root += "".join("  %s:%s;\n" % (k, v) for k, v in brand)
    root += "".join("  --sev-%s:%s;\n" % (k.lower(), v)
                    for k, v in sev_ink.items())
    root += "".join("  %s:%s;\n" % (k, v) for k, v in DARK)
    root += """  --amber:#E0A32E;
  --sans:system-ui,-apple-system,"Segoe UI Variable Display","Segoe UI",
    "Inter","Helvetica Neue",Arial,sans-serif;
  --mono:"Cascadia Code",Consolas,"SF Mono",Menlo,monospace;
  --pad:clamp(1.1rem,3.4vw,3.4rem);
  --col:1280px;
}
"""
    # Two staggers, generated rather than hand-written so the cap is explicit.
    #
    # The reveal is a one-shot IntersectionObserver class toggle and the delay
    # ladder is what turns one class into a sequence. This used to be a
    # scroll-driven animation choreographed against each frame's own view
    # timeline, which read beautifully and was wrong on two counts: an
    # animation-range reveal with fill:both is bidirectional, so 174 of 180
    # elements sat at opacity 0 at any given scroll position and a nav jump
    # could land the reader on an invisible frame; and it kept 176 timelines
    # live for the whole document, which is what made the scroll heavy. A
    # reveal should happen once and stay happened.
    rise = "".join(
        ".hf.in .hfin>*:nth-child(%d){transition-delay:%dms}\n" % (n, 24 + n * 38)
        for n in range(1, stagger + 1))

    return root + BODY + rise + TAIL + extra


BODY = r"""
*{box-sizing:border-box}
/* The deck is one continuous scroll. scroll-padding-top keeps a deep link from
   landing underneath the fixed header, and smooth behaviour is what the
   keyboard frame-jump uses - there is no scripted scroll animation anywhere. */
html{scroll-behavior:smooth;scroll-padding-top:74px;-webkit-text-size-adjust:100%}
body{margin:0;font-family:var(--sans);background:var(--bg);color:var(--ink1);
  font-size:15.5px;line-height:1.62;-webkit-font-smoothing:antialiased;
  text-rendering:optimizeLegibility;overflow-x:hidden}
h1,h2,h3,h4,h5{color:var(--ink0);margin:0;font-weight:800;
  letter-spacing:-.022em;line-height:1.08}
b,strong{color:var(--ink0);font-weight:700}
em{font-style:normal;color:var(--ink2)}
a{color:var(--lblue);text-decoration-color:rgba(140,198,237,.4);
  text-underline-offset:.18em}
a:hover{color:#fff}
::selection{background:rgba(216,31,38,.42);color:#fff}
:focus-visible{outline:2px solid var(--lblue);outline-offset:3px;border-radius:4px}
code,kbd,.mono{font-family:var(--mono)}

/* ============================================================== ambient === */
#amb{position:fixed;inset:0;z-index:0;pointer-events:none;overflow:hidden;
  background:
    radial-gradient(1100px 720px at 12% -8%,rgba(53,116,227,.20),transparent 60%),
    radial-gradient(900px 620px at 92% 6%,rgba(216,31,38,.14),transparent 62%),
    radial-gradient(1200px 900px at 50% 110%,rgba(140,198,237,.10),transparent 65%),
    linear-gradient(180deg,#040A14 0%,#061024 45%,#040A14 100%)}
/* The orbs are static. They used to drift on 34-47 second infinite loops, which
   meant three blurred layers of up to 749px were being composited forever, on
   every frame, whether or not anyone was scrolling - so the browser never got
   to idle for the whole time the deck was open. The drift was invisible at that
   speed anyway: nobody watches a background move 9vw over half a minute. The
   blur is kept because it is now rasterised exactly once.
   No filter here either - the gradients are already soft, and a blur on a layer
   that never moves is a one-off cost, so it stays. */
#amb .orb{position:absolute;border-radius:50%;filter:blur(46px);opacity:.5}
#amb .o1{width:46vw;height:46vw;left:-6vw;top:-10vw;
  background:radial-gradient(circle,rgba(53,116,227,.55),transparent 68%)}
#amb .o2{width:38vw;height:38vw;right:-6vw;top:6vw;
  background:radial-gradient(circle,rgba(216,31,38,.42),transparent 68%)}
#amb .o3{width:52vw;height:52vw;left:28vw;bottom:-32vw;
  background:radial-gradient(circle,rgba(140,198,237,.34),transparent 70%)}
#amb b{position:absolute;inset:0;display:block}
#amb .grid{opacity:.5;
  background-image:
    linear-gradient(rgba(140,198,237,.055) 1px,transparent 1px),
    linear-gradient(90deg,rgba(140,198,237,.055) 1px,transparent 1px);
  background-size:72px 72px;
  mask-image:radial-gradient(1400px 900px at 50% 30%,#000 20%,transparent 78%);
  -webkit-mask-image:radial-gradient(1400px 900px at 50% 30%,#000 20%,transparent 78%)}
/* Plain alpha, not overlay. A full-viewport mix-blend-mode forces every layer
   above it to be flattened together before it can be blended, which defeats
   caching for the whole page. At this opacity the difference is not visible. */
#amb .grain{opacity:.038;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='180' height='180'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.85' numOctaves='3'/%3E%3C/filter%3E%3Crect width='180' height='180' filter='url(%23n)'/%3E%3C/svg%3E")}
#amb .vig{background:radial-gradient(120% 90% at 50% 40%,transparent 52%,rgba(0,0,0,.55) 100%)}

/* ============================================================ page frame === */
/* The progress bar is driven by the document scroll timeline, so it is exact by
   construction and costs no scroll handler. The JS fallback sets width instead,
   and only on browsers that have no scroll-driven animations. */
#bar{position:fixed;top:0;left:0;right:0;height:2px;z-index:70;
  background:rgba(255,255,255,.07)}
#bar i{display:block;height:100%;width:0;transform-origin:0 50%;
  background:linear-gradient(90deg,var(--red),#F4646A 42%,var(--lblue));
  box-shadow:0 0 14px rgba(216,31,38,.6)}
@supports (animation-timeline:scroll()){
  #bar i{width:100%;transform:scaleX(0);
    animation:barfill linear both;animation-timeline:scroll(root block)}
  @keyframes barfill{from{transform:scaleX(0)}to{transform:scaleX(1)}}
}
/* No backdrop-filter on the header. It is fixed, and the whole deck scrolls
   underneath it, so its backdrop is different on every single frame of every
   scroll - the one case the compositor can never cache. A full-width blur
   re-sampled 60 times a second for the entire length of a 40,000px document is
   the most expensive thing on the page, and over an almost-black shell an
   opaque tint is visually indistinguishable. */
#head{position:fixed;top:2px;left:0;right:0;height:60px;z-index:65;
  display:flex;align-items:center;gap:1.1rem;padding:0 clamp(.9rem,2.4vw,1.8rem);
  background:linear-gradient(180deg,#070E1C 0%,#060C18 100%);
  border-bottom:1px solid rgba(255,255,255,.07)}
#head .mark{display:flex;align-items:center;gap:.55rem;font-size:.7rem;
  letter-spacing:.2em;font-weight:800;color:var(--ink0);white-space:nowrap;
  text-transform:uppercase}
#head .mark:before{content:"";width:9px;height:9px;border-radius:50%;
  background:var(--red);box-shadow:0 0 0 4px rgba(216,31,38,.18);
  animation:pulse 3.4s ease-in-out infinite}
@keyframes pulse{50%{box-shadow:0 0 0 9px rgba(216,31,38,0)}}
#head .where{font-size:.8rem;color:var(--ink2);white-space:nowrap;
  border-left:1px solid rgba(255,255,255,.12);padding-left:1.1rem;
  overflow:hidden;text-overflow:ellipsis;max-width:34ch}
#head .where b{color:var(--ink0);font-weight:700}
#head .where span{color:var(--lblue);font-size:.68rem;letter-spacing:.14em;
  text-transform:uppercase;margin-left:.5rem}
#rail{display:flex;gap:.1rem;margin-left:auto;flex-wrap:nowrap;overflow:hidden}
#rail button{position:relative;font:inherit;font-size:.66rem;letter-spacing:.14em;
  text-transform:uppercase;font-weight:800;background:transparent;
  color:var(--ink3);border:0;padding:.55rem .68rem;cursor:pointer;
  transition:color .25s ease}
#rail button:after{content:"";position:absolute;left:.68rem;right:.68rem;bottom:.28rem;
  height:2px;border-radius:2px;background:var(--red);transform:scaleX(0);
  transform-origin:0 50%;transition:transform .34s var(--ease)}
#rail button:hover{color:var(--ink1)}
#rail button[aria-current="true"]{color:var(--ink0)}
#rail button[aria-current="true"]:after{transform:scaleX(1)}

/* =========================================================== frame rail === */
/* One tick per hyperframe on the left edge, gapped by section, labelled on
   hover. This is the whole of the persistent navigation: there are no next and
   previous controls, because in a scroll story the scroll IS the control. */
/* The rail is fixed, full height, and one tick per frame, so its height is
   set by the frame count and it has to fit the shortest viewport it is shown
   on. At 32 frames the fixed 9px/6px metrics came to 618px, which overflows a
   583px viewport - the first and last few ticks ran off the top and bottom
   and could not be clicked. Sizing the tick, the gap and the section break in
   vh makes the rail fit any height, and the clamp ceilings keep it identical
   to the old rail on a tall screen. */
#prog{position:fixed;left:0;top:50%;transform:translateY(-50%);z-index:64;
  display:flex;flex-direction:column;gap:clamp(2px,.8vh,6px);
  align-items:flex-start;padding:.5rem .5rem .5rem .75rem;
  /* The container box is 60px wide and as tall as the viewport. Without this
     it swallows clicks and hovers over the left edge of the text column. Only
     the ticks themselves should be interactive. */
  pointer-events:none}
#prog a{position:relative;display:flex;align-items:center;
  height:clamp(6px,1.1vh,9px);pointer-events:auto;
  text-decoration:none;padding-right:.4rem}
#prog a i{display:block;width:14px;height:2px;border-radius:2px;
  background:rgba(255,255,255,.22);
  transition:width .38s var(--ease),background .3s ease,box-shadow .3s ease}
#prog a:hover i{width:26px;background:var(--lblue)}
#prog a[aria-current="true"] i{width:34px;
  background:linear-gradient(90deg,var(--red),#F4646A);
  box-shadow:0 0 12px rgba(216,31,38,.75)}
#prog a b{position:absolute;left:40px;top:50%;transform:translate(-8px,-50%);
  white-space:nowrap;font-size:.68rem;font-weight:700;color:var(--ink0);
  background:rgba(8,19,38,.94);border:1px solid var(--edge);border-radius:8px;
  padding:.24rem .55rem;opacity:0;pointer-events:none;
  transition:opacity .22s ease,transform .28s var(--ease)}
#prog a:hover b,#prog a:focus-visible b{opacity:1;transform:translate(0,-50%)}
#prog .brk{height:clamp(5px,1.4vh,10px)}

/* ============================================================ hyperframes === */
/* A hyperframe is one beat of the story: a heading, a claim, and the evidence
   for that claim, sized so a reader can take it in without scrolling back.
   Every frame flows. Nothing pins. See the note on wrap() in gen_deck.py for
   why the pinned variant was removed rather than tuned - in short it reserved
   viewports of scroll in which nothing moved, it behaved differently on two
   ordinary laptop sizes, and where it mis-fired it clipped its own last row.

   A frame is at least 78% of the viewport, not 100%. At 100% a frame holding
   four lines of text reserved a whole screen of empty space, which is what
   makes a long deck feel padded: the reader scrolls a full turn of the wheel
   to reach three sentences. 78% keeps each beat clearly separate while letting
   a short frame be short. */
/* 62px of top chrome, and the measured footer band at the bottom, so the
   very last line of the very last frame is not permanently parked behind
   the confidentiality bar. Mid-frame text still scrolls under it, which is
   what an edge band is for. */
#deck{position:relative;z-index:1;padding:62px 0 var(--botchrome,34px)}
.hf{position:relative;display:block}
.hf>.hfin{position:relative;max-width:var(--col);margin:0 auto;
  padding:clamp(2.4rem,6.5vh,4.2rem) var(--pad);
  min-height:calc(78svh - 62px);
  display:flex;flex-direction:column;justify-content:center}
/* A hairline between frames, so a continuous scroll still reads as beats. */
.hf+.hf>.hfin:before{content:"";position:absolute;top:0;left:var(--pad);
  right:var(--pad);height:1px;
  background:linear-gradient(90deg,transparent,rgba(255,255,255,.13) 22%,
    rgba(255,255,255,.13) 78%,transparent)}

/* Reveal. One shot, latched by IntersectionObserver, staggered by the
   generated transition-delay ladder. Once .in is set it is never removed, so
   content that has been read stays on screen and a deep link never lands on an
   invisible frame. Only opacity and transform move, so it composites. */
.hfin>*{opacity:0;transform:translate3d(0,26px,0);
  transition:opacity .62s var(--ease),transform .62s var(--ease)}
.hf.in .hfin>*{opacity:1;transform:none}
@media (prefers-reduced-motion:reduce){
  .hfin>*{opacity:1!important;transform:none!important;transition:none!important}
}

/* ========================================================= section band === */
/* The opener for each of the nine parts. A reader who has scrolled for five
   minutes needs to be told when the subject changes and what the new part is
   for; without that a long deck reads as one undifferentiated run of panels,
   which is exactly the complaint this answers.
   It is a band and not a frame of its own: nine extra frames would have cost
   about seven thousand pixels of scroll to deliver nine sentences. */
.secband{display:grid;grid-template-columns:auto 1fr;gap:1.4rem;
  align-items:start;margin:0 0 2.2rem;padding:0 0 1.5rem;
  border-bottom:1px solid var(--edge)}
.secband .secnum{font-size:.62rem;letter-spacing:.2em;text-transform:uppercase;
  font-weight:800;color:var(--red);white-space:nowrap;padding-top:.35rem;
  border-left:2px solid var(--red);padding-left:.8rem;line-height:1.5}
.secband .secnum i{display:block;font-style:normal;color:var(--ink3);
  letter-spacing:.16em}
.secband h3{font-size:1.12rem;margin:0 0 .5rem;letter-spacing:-.015em;
  display:flex;flex-wrap:wrap;align-items:baseline;gap:.6rem}
.secband h3 span{font-size:.9rem;font-weight:600;color:var(--lblue);
  letter-spacing:0}
.secband p{margin:0;max-width:80ch;color:var(--ink2)}
.secband p.use{margin-top:.5rem;color:var(--ink3)}
.secband p.use:before{content:"Use it for \2014\00a0";color:var(--ink0);
  font-weight:700}
@media (max-width:760px){
  .secband{grid-template-columns:1fr;gap:.8rem}
  .secband .secnum{border-left:0;border-top:2px solid var(--red);
    padding-left:0;padding-top:.5rem}
}

/* frame masthead */
.hfin>.eyebrow{display:flex;align-items:center;gap:.7rem;font-size:.67rem;
  letter-spacing:.26em;font-weight:800;color:var(--red);text-transform:uppercase;
  margin:0 0 .8rem}
.hfin>.eyebrow:before{content:"";width:26px;height:2px;border-radius:2px;
  background:var(--red);box-shadow:0 0 10px rgba(216,31,38,.7)}
.hfin>h2{font-size:clamp(1.75rem,3.5vw,2.9rem);margin:0 0 .5rem;max-width:30ch;
  background:linear-gradient(178deg,#fff 30%,#B9CBE4 100%);
  -webkit-background-clip:text;background-clip:text;color:transparent}
.hfin>.sub{color:var(--ink3);font-size:.72rem;letter-spacing:.2em;font-weight:800;
  text-transform:uppercase;margin:0 0 1.5rem}
.hfin p{max-width:88ch}
.lede{font-size:clamp(1rem,1.35vw,1.14rem);line-height:1.62;max-width:78ch;
  color:var(--ink1)}
.small{font-size:.86rem}
.tiny{font-size:.76rem;color:var(--ink3)}

/* ================================================================= glass === */
/* No backdrop-filter here, deliberately. There are 56 panels and they sit
   inside a sticky stage whose opacity is animated on the hand-off, which is the
   one case a compositor cannot cache: every panel re-samples and re-blurs a
   moving backdrop on every frame. Over an almost-black ambient the blur was
   doing nothing the flat tint below does not, so the glass reads the same and
   the scroll costs nothing. backdrop-filter is kept only on the handful of
   fixed elements - header, palette, search - where it is over live content. */
.panel{position:relative;border-radius:18px;padding:1.35rem 1.5rem;margin:1.1rem 0;
  background:linear-gradient(180deg,rgba(120,152,196,.085),rgba(96,126,168,.035)),
    rgba(7,15,30,.55);
  border:1px solid var(--edge);
  box-shadow:inset 0 1px 0 rgba(255,255,255,.08),var(--lift);
  contain:layout paint style}
.panel:before{content:"";position:absolute;inset:0;border-radius:inherit;
  padding:1px;pointer-events:none;
  background:linear-gradient(160deg,rgba(255,255,255,.24),transparent 42%);
  mask:linear-gradient(#000,#000) content-box,linear-gradient(#000,#000);
  -webkit-mask:linear-gradient(#000,#000) content-box,linear-gradient(#000,#000);
  mask-composite:exclude;-webkit-mask-composite:xor}
.panel.tint{background:linear-gradient(180deg,rgba(53,116,227,.20),
  rgba(53,116,227,.06));border-color:rgba(140,198,237,.28)}
.panel.warn{background:linear-gradient(180deg,rgba(216,31,38,.20),
  rgba(216,31,38,.05));border-color:rgba(216,31,38,.36)}
.panel h3,.panel h4{letter-spacing:-.015em}
.grid{display:grid;gap:1rem}
.g2{grid-template-columns:1fr 1fr}
.g3{grid-template-columns:repeat(3,1fr)}
.g4{grid-template-columns:repeat(4,1fr)}
.row{display:flex;gap:1rem;flex-wrap:wrap;align-items:center}
/* A row of headline figures is a grid, not a wrapping flex line.
   Flex-wrap broke four stats as 3 + 1: three across the top and a single
   orphan below, which read as a mistake rather than as a second row, and on
   the frames that clipped it was the orphan that got cut off. A grid with an
   explicit column count per row length can never orphan: the count is chosen
   so the row divides evenly, or is a single line. */
.row:has(>.stat){display:grid;align-items:start;
  grid-template-columns:repeat(var(--sn,4),minmax(0,1fr))}
.row:has(>.stat)>*{min-width:0}
/* Read as "has a fifth stat", i.e. five or more. Later rules win, so the
   longest matching row length is the one that applies. */
.row:has(>.stat:nth-child(5)){--sn:5}
.row:has(>.stat:nth-child(6)){--sn:3}
@media (max-width:1180px){
  .row:has(>.stat){--sn:3}
  .row:has(>.stat:nth-child(4)){--sn:2}
  .row:has(>.stat:nth-child(5)){--sn:3}
}
@media (max-width:640px){.row:has(>.stat){--sn:2!important}}

/* ================================================================= atoms === */
.pill{display:inline-flex;align-items:center;gap:.34rem;font-size:.64rem;
  font-weight:800;letter-spacing:.1em;text-transform:uppercase;border-radius:999px;
  padding:.24rem .58rem;border:1px solid var(--edge);color:var(--ink2);
  background:rgba(255,255,255,.05);line-height:1.3;
  /* A pill carries a dimension name, and real dimension names are long. With
     white-space:nowrap the pill grew past its tile and .gt's overflow:hidden
     sliced it off mid-word, silently: every one of the eight gate tiles lost
     the end of a label and nothing said so. normal + anywhere wraps only when
     the pill does not fit, so a pill that fits is unchanged and a pill that
     does not keeps all of its text. Never truncate here - a clipped dimension
     name is a lost fact, and an ellipsis is only a politer way to lose it. */
  white-space:normal;overflow-wrap:anywhere;max-width:100%}
.pill.gate{background:linear-gradient(180deg,var(--red),#B3161C);
  border-color:transparent;color:#fff;box-shadow:0 4px 14px -6px rgba(216,31,38,.9)}
.pill.conf{background:rgba(255,255,255,.05)}
.pill.conf:before{content:"";width:6px;height:6px;border-radius:50%;
  background:currentColor;box-shadow:0 0 8px currentColor}
.pill.c-confirmed{color:#5FD1A8;border-color:rgba(95,209,168,.35)}
.pill.c-plausible{color:var(--amber);border-color:rgba(224,163,46,.35)}
.pill.c-not-assessed{color:var(--ink3)}
.pill.sev{color:#fff;border-color:transparent}
.pill.s-critical{background:var(--red);
  box-shadow:0 4px 14px -6px rgba(216,31,38,.9)}
.pill.s-high{background:rgba(216,31,38,.62)}
.pill.s-medium{background:rgba(147,166,192,.34);color:var(--ink0)}
.pill.s-low{background:rgba(147,166,192,.18);color:var(--ink2)}
.pill.lvl{font-variant-numeric:tabular-nums;font-family:var(--mono);
  letter-spacing:.04em}
.stat{min-width:6rem}
.stat .fig{display:block;font-size:clamp(2.2rem,3.6vw,3.1rem);line-height:.95;
  font-weight:800;letter-spacing:-.045em;font-variant-numeric:tabular-nums;
  background:linear-gradient(178deg,#fff 24%,#9FB6D4 100%);
  -webkit-background-clip:text;background-clip:text;color:transparent}
.stat span{display:block;font-size:.68rem;color:var(--ink3);margin-top:.5rem;
  letter-spacing:.16em;text-transform:uppercase;font-weight:700}
.stat.on-dark .fig{background:linear-gradient(178deg,#fff 24%,#9FB6D4 100%);
  -webkit-background-clip:text;background-clip:text;color:transparent}
.stat.on-dark span{color:var(--lblue)}
.stat.alarm .fig{background:linear-gradient(178deg,#FF8A8F 10%,var(--red) 90%);
  -webkit-background-clip:text;background-clip:text;color:transparent;
  filter:drop-shadow(0 4px 18px rgba(216,31,38,.42))}
kbd{font-family:var(--mono);font-size:.7rem;background:rgba(255,255,255,.08);
  color:var(--ink0);border:1px solid var(--edge2);border-bottom-width:2px;
  border-radius:5px;padding:.08rem .38rem}
.hint{font-size:.8rem;color:var(--ink3);margin-top:1.2rem}

/* ================================================================= cover === */
/* The opening hyperframe. This is the only frame that gets a full viewport,
   because it is the one screen a reader is guaranteed to see before deciding
   whether to read the rest. */
#cover{overflow:hidden}
/* The bottom of the viewport is not empty: the scroll cue, the confidentiality
   line and the find button are all position:fixed and all sit in it. The cover
   was 733px of content in a 583px viewport, so scrolling the last 150px slid
   the four headline figures straight under the cue and the footer. Reserving
   the strip here is what stops that - the frame ends above the chrome instead
   of behind it.

   The reserve is not chosen, it is measured, and it is published from script
   as --botchrome. Guessing a rem value was tried and failed twice: the fixed
   chrome is sized in px and vh, the reserve was written in rem, and the two
   drift apart at every viewport the author did not personally open. --fh
   already does exactly this for the filter panel; this is the same fix for
   the same reason. The 96px fallback is the measured value at 1097x1018 and
   only applies with script off, where nothing is animated and nothing moves.

   Note also what this rule survived: a malformed comment above it once made
   the whole block fail to parse, so .hf>.hfin's padding SHORTHAND silently
   took over and reset padding-bottom to 6.5vh. Every substring gate still
   passed, because the text was in the file. That is why the gate below reads
   the parsed CSSOM and not the source.

   One more thing has to be in the reserve, and was not. The scroll cue is
   excluded from the --botchrome measurement on purpose - it is positioned by
   that variable, so measuring it would make the value chase itself - but
   excluding it from the MEASUREMENT is not a reason to exclude it from the
   RESERVE. It sits .9rem above the band and is --cueh tall, and at 360x640
   the cover's headline figure was found underneath it. Its height does not
   depend on --botchrome, so publishing that separately is not circular. */
#cover>.hfin{max-width:none;padding-left:0;padding-right:0;
  min-height:calc(100svh - 62px);justify-content:safe center;
  padding-bottom:calc(var(--botchrome,96px) + var(--cueh,34px) + 1.9rem)}
/* Every cover child is a direct child of the frame, so each one can be
   choreographed on its own; the column width is put back per child rather
   than by a wrapper. */
#cover>.hfin>*{position:relative;z-index:1;width:100%;
  max-width:var(--col);margin-left:auto;margin-right:auto;
  padding-left:var(--pad);padding-right:var(--pad)}
/* The ring turns once and stops. An infinite rotation on a 60vw blurred,
   masked conic gradient keeps the compositor awake for as long as the tab is
   open, for an effect nobody looks at after the first four seconds. */
#cover>.hfin:before{content:"";position:absolute;right:-14vw;top:-16vh;
  width:60vw;height:60vw;border-radius:50%;pointer-events:none;z-index:0;
  background:conic-gradient(from 200deg,rgba(216,31,38,.5),rgba(53,116,227,.42),
    rgba(140,198,237,.32),rgba(216,31,38,.5));
  mask:radial-gradient(circle,transparent 56%,#000 57%,#000 61%,transparent 62%);
  -webkit-mask:radial-gradient(circle,transparent 56%,#000 57%,#000 61%,transparent 62%);
  filter:blur(2px);opacity:.85;
  animation:spin 26s cubic-bezier(.16,.6,.2,1) 1 both}
@keyframes spin{to{transform:rotate(150deg)}}

/* The one affordance that tells a first-time reader this page scrolls. It is
   not a control and it is not clicked; it retires permanently the moment the
   reader scrolls, which is the only thing it was ever asking for. */
/* Sits ON TOP of the footer band, not under it. It is transparent, so if it
   is allowed into the band's strip its tail simply disappears behind the
   opaque bar. It is also deliberately NOT one of the elements --botchrome is
   measured from: it is positioned by that variable, and a thing cannot both
   define a reserve and be placed inside it. */
#cue{position:fixed;left:50%;bottom:calc(var(--botchrome,34px) + .9rem);
  transform:translateX(-50%);z-index:66;
  display:flex;flex-direction:column;align-items:center;gap:.55rem;
  font-size:.6rem;letter-spacing:.32em;text-transform:uppercase;font-weight:800;
  color:var(--ink3);pointer-events:none;
  transition:opacity .5s ease,transform .5s var(--ease)}
#cue i{display:block;width:1px;height:42px;overflow:hidden;position:relative;
  background:rgba(255,255,255,.14)}
#cue i:after{content:"";position:absolute;left:0;top:-42px;width:1px;height:42px;
  background:linear-gradient(180deg,transparent,var(--red));
  animation:cuerun 2.1s cubic-bezier(.7,0,.3,1) infinite}
@keyframes cuerun{to{transform:translateY(84px)}}
body.scrolled #cue{opacity:0;transform:translateX(-50%) translateY(14px)}
#cover .kick{display:flex;align-items:center;gap:.7rem;font-size:.7rem;
  letter-spacing:.3em;font-weight:800;color:var(--lblue);margin:0 0 1.6rem;
  text-transform:uppercase}
#cover .kick:before{content:"";width:34px;height:2px;background:var(--red);
  box-shadow:0 0 12px rgba(216,31,38,.8)}
#cover h1{font-size:clamp(2.7rem,7.6vw,6rem);line-height:.94;
  letter-spacing:-.042em;margin:0 0 1.4rem;max-width:20ch;
  background:linear-gradient(174deg,#fff 22%,#8FA8C8 100%);
  -webkit-background-clip:text;background-clip:text;color:transparent}
#cover .who{font-size:clamp(1.05rem,1.9vw,1.5rem);font-weight:700;
  color:var(--ink0);margin:0 0 .35rem;letter-spacing:-.015em}
#cover .who+.who{color:var(--lblue);font-weight:600}
#cover .meta{color:var(--ink2);font-size:.9rem;margin:.9rem 0 0;max-width:66ch}
#cover .meta code{color:var(--ink1);background:rgba(255,255,255,.07);
  padding:.05rem .3rem;border-radius:4px;font-size:.84rem}
#cover .stats{display:flex;gap:clamp(1.4rem,4vw,3.6rem);flex-wrap:wrap;
  margin-top:clamp(2rem,5vh,3.4rem);padding-top:1.8rem}
#cover .stats:before{content:"";position:absolute;top:0;left:var(--pad);
  right:var(--pad);height:1px;background:rgba(255,255,255,.12)}
#cover .hint{margin-top:1.9rem}
/* A 1920x1080 laptop at the Windows default 175% scaling reports 583 CSS px
   of height, and the cover is sized in vw alone, so on that machine it was
   733px of content in a 583px hole. Every vertical metric here is a
   proportion of a width; none of them knew the screen was short. */
/* Two tiers, and the boundaries are measured rather than round numbers.
   Available height on the cover is the viewport less the 62px header, less
   the top padding, less the --botchrome reserve. Full-size cover content is
   675px and the first tier brings it to 469px. So:
     at 800px viewport, available is 580 - full content overflows by 84
     at 860px viewport, available is 640 - full content just fits
   which is why tier one starts at 860 and not at the 760 it started at. A
   760 boundary left an 800px-tall window rendering the full-size cover in
   580px of space, overflowing 42px past each end of a centred flex box and
   putting the headline figures under the scroll cue. Tier two exists because
   469px still does not fit the 377px available at 583px, the height of this
   author's own screen at 175% Windows scaling.

   The width floor is 761 and not 1025. It was 1025, and a window exactly
   1024 wide then got neither tier: a full-size cover in 580px of space, with
   the four headline figures sitting under the confidentiality line. 761 is
   the top of the phone breakpoint, which has its own cover rules. */
@media (min-width:761px) and (max-height:860px){
  #cover h1{font-size:clamp(2.2rem,5.2vw,3.6rem);margin-bottom:1rem}
  #cover .kick{margin-bottom:1rem}
  #cover .who{font-size:clamp(1rem,1.5vw,1.2rem)}
  #cover .meta{margin-top:.6rem;font-size:.82rem}
  #cover .stats{margin-top:1.3rem;padding-top:1.1rem}
  #cover .hint{margin-top:1.1rem}
}
@media (min-width:761px) and (max-height:660px){
  #cover h1{font-size:clamp(1.7rem,4vw,2.5rem);margin-bottom:.6rem}
  #cover .kick{margin-bottom:.6rem;font-size:.62rem}
  #cover .who{font-size:1rem}
  #cover .meta{margin-top:.4rem;font-size:.74rem}
  #cover .stats{margin-top:.8rem;padding-top:.7rem}
  #cover .stat .fig{font-size:clamp(1.5rem,2.4vw,2rem)}
  #cover .hint{margin-top:.7rem}
}

/* The title is not scroll-choreographed. A reader arriving at a URL must see
   the title, so the first four children arrive on load and only the metadata
   and the four headline figures are handed to the scroll. */
@supports (animation-timeline:view()){
  #cover>.hfin>*:nth-child(-n+4){
    animation:hfrise .78s var(--ease) both;animation-timeline:auto}
  #cover>.hfin>*:nth-child(1){animation-delay:.05s}
  #cover>.hfin>*:nth-child(2){animation-delay:.16s}
  #cover>.hfin>*:nth-child(3){animation-delay:.30s}
  #cover>.hfin>*:nth-child(4){animation-delay:.38s}
}

/* ================================================================ ladder === */
/* The four columns used to carry no headings. A reader arrived at a row that
   said "L2 | Stated | Written into a prompt... | A rule, which is a hope" and
   had to work out for themselves what the last column was answering. The
   heading row below is the fix, and it is why --ladder-cols exists: the
   headings and the rows must share one column definition or they drift apart
   the first time either is edited. */
:root{--ladder-cols:56px minmax(140px,180px) 1fr minmax(170px,210px)}
/* --ink2, not the --ink3 used for every other eyebrow in the deck. An eyebrow
   is decoration and may recede; these are the questions the four columns
   answer, and a heading nobody can read is the same as no heading. At .6rem
   over the panel background --ink3 measured as barely visible in a screenshot
   at the reader's own 1097px viewport. */
.rungkey{display:grid;grid-template-columns:var(--ladder-cols);
  gap:1.1rem;padding:.2rem 1.15rem .45rem;
  border:1px solid transparent;
  font-size:.6rem;letter-spacing:.15em;text-transform:uppercase;
  font-weight:800;color:var(--ink2)}
.rung{position:relative;display:grid;
  grid-template-columns:var(--ladder-cols);
  gap:1.1rem;align-items:start;padding:.95rem 1.15rem;border-radius:14px;
  margin-bottom:.45rem;overflow:hidden;
  background:linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,.018));
  border:1px solid var(--edge);
  transition:transform .3s var(--ease),border-color .3s ease}
.rung:hover{transform:translateX(5px);border-color:var(--edge2)}
.rung .lv{position:relative;font-weight:800;font-size:1.5rem;letter-spacing:-.04em;
  color:var(--ink0);font-variant-numeric:tabular-nums}
.rung .nm{position:relative;font-weight:800;color:var(--ink0);font-size:.94rem}
.rung .ds{position:relative;font-size:.89rem;color:var(--ink1)}
/* This column answers the heading printed above it, so it is content, not
   an aside. At --ink3 it read as a footnote nobody was meant to check. */
.rung .en{position:relative;font-size:.79rem;color:var(--ink2);
  font-weight:600}
.rung i.wash{position:absolute;left:0;top:0;bottom:0;width:0;
  background:linear-gradient(90deg,rgba(53,116,227,.34),rgba(53,116,227,.04));
  transition:width .85s var(--ease)}
.live .rung i.wash{width:var(--w)}
.rung.bar{border-color:rgba(216,31,38,.55);
  background:linear-gradient(180deg,rgba(216,31,38,.16),rgba(216,31,38,.04));
  box-shadow:0 0 0 1px rgba(216,31,38,.22),0 20px 50px -26px rgba(216,31,38,.8)}
.rung.bar .lv,.rung.bar .nm{color:#fff}
.rung.bar .ds{color:var(--ink1)}
.rung.bar .en{color:#FF9BA0;font-weight:700}
.rung.bar i.wash{background:linear-gradient(90deg,rgba(216,31,38,.34),transparent)}
.rung.dir{border-style:dashed;opacity:.72}
/* The flag was an absolutely positioned corner tab, and the fourth column ran
   underneath it - at .95rem of rung padding its bottom edge landed 5px into
   the enforcement label. That was patched by pushing the label down 1.15rem
   on exactly the two rungs that carry a flag.
   It is now a grid item on its own full-width row instead. It is emitted
   before the four cells, so it takes the first row and the cells flow to the
   second; a rung with no flag has no first row to collapse. Nothing overlaps,
   so nothing needs clearing, and the two class-specific margins are gone.
   The wording changed for the same reason as the column headings: "The bar"
   and "Directional only" are only meaningful to someone who already knows
   what they refer to. */
.rung .flag{grid-column:1/-1;justify-self:start;margin-bottom:.15rem;
  font-size:.6rem;font-weight:800;letter-spacing:.14em;text-transform:uppercase;
  background:var(--red);color:#fff;padding:.16rem .6rem;border-radius:999px}
.rung.dir .flag{background:rgba(255,255,255,.14);color:var(--ink2)}

/* The worked example. The ladder is abstract until it is run on a sentence
   the reader recognises, and the point it has to make - that the SAME control
   scores differently depending only on what enforces it - cannot be made by
   the rungs, because each rung describes a different control. */
.worked{margin:1.1rem 0 .2rem;padding:.9rem 1.1rem;border-radius:14px;
  border:1px dashed var(--edge2);background:rgba(255,255,255,.025)}
.worked .wh{margin:0 0 .6rem;font-size:.62rem;letter-spacing:.15em;
  text-transform:uppercase;font-weight:800;color:var(--lblue)}
.worked ul{list-style:none;margin:0;padding:0;display:grid;gap:.42rem}
.worked li{display:grid;grid-template-columns:2.6rem 1fr;gap:.9rem;
  align-items:baseline;font-size:.85rem;color:var(--ink1)}
.worked .wl{font-weight:800;font-size:.95rem;color:var(--ink0);
  font-variant-numeric:tabular-nums}

/* ================================================================== chain === */
.chain{display:grid;grid-template-columns:repeat(4,1fr);gap:.8rem;
  margin:1.6rem 0 .5rem}
.chain .col{position:relative;border-radius:16px;padding:1.15rem 1rem;
  background:linear-gradient(180deg,rgba(255,255,255,.055),rgba(255,255,255,.018));
  border:1px solid var(--edge);opacity:0;transform:translateY(16px) scale(.98);
  transition:opacity .6s var(--ease),transform .6s var(--ease),
    border-color .3s ease;transition-delay:var(--d,0s)}
.live .chain .col{opacity:1;transform:none}
.chain .col:hover{border-color:var(--edge2)}
.chain .col:nth-child(even){background:linear-gradient(180deg,
  rgba(53,116,227,.14),rgba(53,116,227,.03))}
.chain .col h4{font-size:1.02rem}
.chain .col .role{font-size:.63rem;font-weight:800;color:var(--lblue);
  text-transform:uppercase;letter-spacing:.18em;margin:.35rem 0 .9rem}
.chain ol{margin:0;padding:0;list-style:none}
.chain li{font-size:.81rem;padding:.36rem 0;
  border-top:1px solid rgba(255,255,255,.07);display:flex;gap:.55rem;
  align-items:flex-start;color:var(--ink1)}
.chain li:first-child{border-top:0}
.chain li .n{color:var(--ink3);font-size:.68rem;min-width:1.3rem;padding-top:.18rem;
  font-variant-numeric:tabular-nums;font-family:var(--mono)}
.chain li.gate{font-weight:700;color:var(--ink0)}
.chain li.gate .n{color:var(--red)}
.arrows{display:grid;grid-template-columns:repeat(4,1fr);gap:.8rem;
  color:var(--red);font-size:.68rem;font-weight:800;letter-spacing:.16em;
  margin-bottom:1.1rem;text-align:center;text-transform:uppercase}

/* ================================================================== gates === */
.gates{display:grid;grid-template-columns:repeat(4,1fr);gap:.85rem;margin:1.4rem 0}
.gt{position:relative;overflow:hidden;border-radius:16px;padding:1.05rem 1rem;
  background:linear-gradient(180deg,rgba(255,255,255,.055),rgba(255,255,255,.015));
  border:1px solid var(--edge);
  transition:transform .34s var(--ease),box-shadow .34s ease,border-color .3s}
.gt:hover{transform:translateY(-5px);border-color:var(--edge2);
  box-shadow:var(--lift)}
.gt:before{content:"";position:absolute;left:0;right:0;top:0;height:3px;
  transform:scaleX(0);transform-origin:0 50%;background:var(--edge);
  transition:transform .6s var(--ease),background .4s ease;
  transition-delay:var(--d,0s)}
.live .gt:before{transform:scaleX(1)}
.live .gt.fail:before{background:linear-gradient(90deg,var(--red),#F4646A)}
.live .gt.pass:before{background:linear-gradient(90deg,var(--green),#5FD1A8)}
.gt:after{content:"";position:absolute;inset:0;pointer-events:none;opacity:0;
  transition:opacity .6s ease;transition-delay:var(--d,0s)}
.live .gt.fail:after{opacity:1;
  background:radial-gradient(120% 80% at 50% -20%,rgba(216,31,38,.22),transparent 60%)}
.gt .gnum{font-size:.63rem;font-weight:800;color:var(--red);letter-spacing:.2em;
  text-transform:uppercase}
.gt .gname{position:relative;font-size:.92rem;font-weight:800;color:var(--ink0);
  margin:.3rem 0 .65rem;line-height:1.22;letter-spacing:-.012em}
.gt .glv{position:relative;font-size:.78rem;color:var(--ink2);
  font-variant-numeric:tabular-nums}
.gt .glv b{font-size:1.5rem;font-weight:800;letter-spacing:-.04em;color:#fff}
.gt .gres{position:relative;margin-top:.7rem;font-size:.63rem;font-weight:800;
  letter-spacing:.16em;text-transform:uppercase;padding:.26rem .6rem;
  border-radius:999px;display:inline-block;background:rgba(255,255,255,.06);
  color:var(--ink3);transition:all .45s ease;transition-delay:var(--d,0s)}
.live .gt.fail .gres{background:rgba(216,31,38,.18);color:#FF9BA0;
  box-shadow:inset 0 0 0 1px rgba(216,31,38,.4)}
.live .gt.pass .gres{background:rgba(44,140,106,.2);color:#5FD1A8}
.gt .gfoot{position:relative;margin-top:.75rem;display:flex;gap:.34rem;
  flex-wrap:wrap}

/* ============================================================== scorecard === */
.legend{display:flex;gap:1.4rem;flex-wrap:wrap;font-size:.74rem;color:var(--ink3);
  margin:.5rem 0 1.2rem;align-items:center}
.legend i{display:inline-block;width:15px;height:9px;margin-right:.4rem;
  vertical-align:-1px;border-radius:2px}
.legend i.k-now{background:linear-gradient(90deg,#3574E3,var(--lblue))}
.legend i.k-gap{background:repeating-linear-gradient(135deg,var(--red) 0 3px,
  rgba(216,31,38,.2) 3px 6px)}
.legend i.k-mark{width:3px;height:15px;background:var(--red);
  box-shadow:0 0 8px rgba(216,31,38,.9)}
.cgroup{margin:0 0 1.5rem}
.cgroup>h4{display:flex;align-items:baseline;gap:.6rem;font-size:.68rem;
  letter-spacing:.22em;text-transform:uppercase;color:var(--ink3);
  border-bottom:1px solid var(--edge);padding-bottom:.45rem;margin-bottom:.6rem}
.cgroup>h4 b{color:var(--ink0);letter-spacing:.22em}
.dim{border-bottom:1px solid rgba(255,255,255,.06);padding:.55rem 0;
  transition:background .25s ease}
.dim:hover{background:rgba(255,255,255,.022)}
.dim>summary{list-style:none;cursor:pointer;display:grid;
  grid-template-columns:2.3rem minmax(11rem,21rem) 1fr 9rem;gap:.9rem;
  align-items:center}
.dim>summary::-webkit-details-marker{display:none}
.dim .dnum{font-size:.82rem;font-weight:800;color:var(--ink3);
  font-variant-numeric:tabular-nums;font-family:var(--mono)}
.dim.is-gate .dnum{color:var(--red)}
.dim .dname{font-size:.9rem;color:var(--ink0);font-weight:700;line-height:1.24}
.dim .dmeta{display:flex;gap:.3rem;flex-wrap:wrap;margin-top:.3rem}
.dim .delta{font-size:.78rem;text-align:right;font-variant-numeric:tabular-nums;
  white-space:nowrap;color:var(--ink2)}
.dim .delta b{font-size:.98rem;color:var(--ink0)}
.dim .delta em{display:block;font-size:.68rem;color:var(--ink3)}
.track{position:relative;height:28px;border-radius:6px;overflow:hidden;
  background:rgba(255,255,255,.05);
  box-shadow:inset 0 0 0 1px rgba(255,255,255,.05)}
.track .ticks{position:absolute;inset:0;display:grid;
  grid-template-columns:repeat(5,1fr)}
.track .ticks i{border-right:1px solid rgba(4,10,20,.75)}
.track .ticks i:last-child{border-right:0}
.track .fill{position:absolute;left:0;top:0;bottom:0;width:0;border-radius:6px 0 0 6px;
  background:linear-gradient(90deg,#1F4FA8,#3574E3 60%,var(--lblue));
  box-shadow:0 0 18px -2px rgba(53,116,227,.7);
  transition:width .9s var(--ease)}
.live .track .fill{width:var(--now)}
.track .gap{position:absolute;top:0;bottom:0;left:var(--now);width:0;
  background:repeating-linear-gradient(135deg,rgba(216,31,38,.9) 0 4px,
    rgba(216,31,38,.18) 4px 8px);
  transition:width .9s var(--ease) .28s}
.live .track .gap{width:var(--gap)}
/* Flush with the track, not proud of it: .track sets overflow:hidden to round
   the fill's corners, so the 2px the mark used to claim above and below was
   clipped away every time. It changed no pixel and made every track report
   itself as clipping its own content. */
.track .mark{position:absolute;top:0;bottom:0;left:var(--tgt);width:2px;
  background:#fff;opacity:0;box-shadow:0 0 10px rgba(255,255,255,.9);
  transition:opacity .45s ease .6s}
.live .track .mark{opacity:1}
.track .lvtext{position:absolute;right:.5rem;top:0;line-height:28px;font-size:.66rem;
  color:var(--ink2);letter-spacing:.14em;font-weight:700;
  text-shadow:0 1px 6px rgba(0,0,0,.8)}
.dimbody{padding:.85rem 0 .5rem 3.2rem;font-size:.86rem;max-width:100ch;
  color:var(--ink1);animation:rise .45s var(--ease) both}
.dimbody h5{margin:.85rem 0 .2rem;font-size:.65rem;letter-spacing:.2em;
  text-transform:uppercase;color:var(--red)}
.dimbody p{margin:0}

/* ============================================================ cluster plot === */
.cplot{position:relative;display:grid;grid-template-columns:repeat(4,1fr);
  gap:1.2rem;height:clamp(190px,30vh,290px);align-items:end;margin:1.8rem 0 .5rem;
  border-bottom:1px solid var(--edge2)}
.cplot .cb{position:relative;height:100%;display:flex;flex-direction:column;
  justify-content:flex-end}
.cplot .cb .bar{position:relative;height:0;border-radius:10px 10px 0 0;
  background:linear-gradient(180deg,var(--lblue),#2B5FBF);
  box-shadow:0 -10px 40px -12px rgba(140,198,237,.7);
  transition:height 1s var(--ease);transition-delay:var(--d,0s)}
.live .cplot .cb .bar{height:var(--h)}
.cplot .cb.low .bar{background:linear-gradient(180deg,#FF8A8F,#B3161C);
  box-shadow:0 -10px 40px -10px rgba(216,31,38,.85)}
/* Both labels are positioned against the COLUMN, never against the bar, and
   this took two goes to get right. The bar animates from height 0 to var(--h)
   over a second. Anything positioned inside it travels for that second: the
   value label was pinned 2.3rem above the bar's top edge, so it began the
   animation at the FOOT of the column, exactly where the role label lives, and
   came down on top of it - 44x12px of overlapping text at every viewport width
   from 768 up. Moving the role label out of the bar fixed the wrong half; the
   number was still the thing doing the travelling.
   So the number is placed at its final height directly, --h up from the
   column's floor, and does not move at all. The bar grows up to meet it. That
   reads as deliberate rather than as a loss - it is the same idea as the target
   marker on the dimension tracks - and it means the one element on this chart
   carrying a value is legible from the first frame instead of the last. */
.cplot .cb>.val{position:absolute;bottom:calc(var(--h) + .55rem);left:0;right:0;
  text-align:center;font-size:1.4rem;font-weight:800;color:#fff;
  letter-spacing:-.04em;font-variant-numeric:tabular-nums}
.cplot .cb.low>.val{color:#FF9BA0}
.cplot .cb>.role{position:absolute;bottom:.7rem;left:0;right:0;text-align:center;
  font-size:.6rem;letter-spacing:.18em;text-transform:uppercase;color:#fff;
  opacity:.7;font-weight:800}
.capline{position:absolute;left:0;right:0;bottom:var(--cap);
  border-top:2px dashed rgba(216,31,38,.85);opacity:0;
  transition:opacity .5s ease 1s}
.live .capline{opacity:1}
.capline span{position:absolute;right:0;top:-1.5rem;font-size:.66rem;font-weight:800;
  color:#FF9BA0;letter-spacing:.14em;text-transform:uppercase;
  background:var(--bg);padding:0 .4rem}
.cnames{display:grid;grid-template-columns:repeat(4,1fr);gap:1.2rem;
  margin-bottom:1.2rem}
.cnames div{padding-top:.6rem}
.cnames h4{font-size:.98rem}
.cnames .tiny{margin-top:.25rem}

/* ================================================================ severity === */
.sevplot{display:grid;grid-template-columns:repeat(4,1fr);gap:1.4rem;
  height:clamp(170px,26vh,240px);align-items:end;margin:1.6rem 0 .7rem;
  border-bottom:1px solid var(--edge2)}
.sevplot .sb{height:100%;display:flex;flex-direction:column;
  justify-content:flex-end;position:relative}
.sevplot .sb i{display:block;height:0;border-radius:10px 10px 0 0;
  transition:height .9s var(--ease);transition-delay:var(--d,0s);
  box-shadow:0 -10px 34px -14px currentColor}
.live .sevplot .sb i{height:var(--h)}
.sevplot .sb .v{position:absolute;top:-2.4rem;left:0;right:0;text-align:center;
  font-size:1.6rem;font-weight:800;color:#fff;letter-spacing:-.04em;
  font-variant-numeric:tabular-nums}
.sevnames{display:grid;grid-template-columns:repeat(4,1fr);gap:1.4rem}
.sevnames div{padding-top:.6rem;font-size:.79rem;color:var(--ink2)}
.sevnames b{display:block;color:var(--ink0);letter-spacing:.02em}

/* ================================================================== tables === */
/* clip-path, NOT overflow:hidden, and the distinction is the whole bug.
   Both round off the cell backgrounds at the table's corners. But overflow
   other than visible makes the element a scrollport, and a sticky descendant
   sticks to its NEAREST scrollport - so with overflow:hidden the thead below
   pinned itself 62px down from the TABLE's own top rather than from the
   viewport's, permanently, at every scroll position. That put the header row
   underneath row 1 and painting over row 2 in all four cluster tables.
   clip-path clips descendants without creating a scrollport, so the thead
   resolves against the page (or against .scrollbox, which really does scroll)
   and the 62px means what it says: clear of the fixed header. */
table.matrix{border-collapse:separate;border-spacing:0;width:100%;font-size:.8rem;
  margin-top:1.2rem;border-radius:14px;clip-path:inset(0 round 14px);
  background:rgba(255,255,255,.03);
  box-shadow:inset 0 0 0 1px var(--edge)}
table.matrix th,table.matrix td{padding:.55rem .7rem;text-align:left;
  border-bottom:1px solid rgba(255,255,255,.06);vertical-align:top;
  color:var(--ink1)}
/* Opaque, not blurred. A sticky element with a backdrop-filter re-samples the
   whole strip behind it on every scroll frame, and there is one of these per
   column. At .94 alpha the blur was invisible anyway. */
table.matrix thead th{position:sticky;top:62px;z-index:5;
  background:#0A1526;color:var(--ink0);font-size:.63rem;
  letter-spacing:.18em;text-transform:uppercase;font-weight:800}
table.matrix tbody tr{transition:background .2s ease}
table.matrix tbody tr:hover{background:rgba(255,255,255,.045)}
table.matrix tbody tr:last-child td{border-bottom:0}
table.matrix td.n{text-align:right;font-variant-numeric:tabular-nums;
  font-family:var(--mono)}
table.matrix tr.hi td{background:rgba(216,31,38,.12)}
table.matrix td:first-child,table.matrix th:first-child{padding-left:1rem}
/* impact-against-effort grid: the high-severity, low-effort corner is the
   answer to "where do we start", so it is painted rather than left to be
   found. Green because it is the only cell on the grid that is good news. */
table.matrix td.n.win{background:rgba(46,160,106,.20);
  box-shadow:inset 0 0 0 1px rgba(46,160,106,.45);color:#9BE3BE}
/* horizontal bars for the discipline split. A bar chart rather than a table
   because the question is proportion - how much of this is dev work - and a
   column of numbers does not answer a proportion question at a glance. */
.dbar{display:grid;grid-template-columns:11.5rem 1fr 6.5rem;align-items:center;
  gap:.7rem;margin:.42rem 0}
.dbar .dl{font-size:.78rem;color:var(--dim)}
.dbar .dt{height:.62rem;border-radius:.31rem;background:rgba(255,255,255,.07);
  overflow:hidden}
.dbar .dt i{display:block;height:100%;border-radius:.31rem;
  background:linear-gradient(90deg,var(--lblue),var(--blue))}
.dbar .dn{font-family:var(--mono);font-size:.78rem;text-align:right}
@media print{.dbar .dt i{background:#7f7f7f}
  table.matrix td.n.win{background:#e8f5ee;color:#12503a}}
/* register tables carry an id column that should read as a key */
table.matrix td.key{font-family:var(--mono);font-size:.74rem;color:var(--lblue);
  font-weight:700;white-space:nowrap}
table.matrix tr.crit td.key{color:#FF9BA0}
table.matrix tr.crit{background:rgba(216,31,38,.08)}
table.matrix tr.crit:hover{background:rgba(216,31,38,.14)}
table.matrix .flagword{font-weight:800;color:#FF9BA0;letter-spacing:.06em;
  text-transform:uppercase;font-size:.68rem}

/* ================================================================ register === */
/* This panel is sticky, so every pixel of it is a pixel the list below can
   never use. It is measured into --fh by the shell and subtracted from the
   list height, so keeping it tight is not cosmetic - it is how many findings
   are readable at once. */
/* Opaque, not blurred - the same call already made for table.matrix thead,
   and for the same reason. At .82 alpha a card sliding under this panel
   showed through it: the sweep caught the filter label "Dimension" ghosting
   over a finding id, and "Collapse all" over a card's "full text" toggle.
   (This said a literal finding id until an 8-finding run failed verify.py's
   "every F-n in the deck is a real row" check on this comment: the CSS ships
   inside the deck, so an example id written here is indistinguishable from a
   citation. Do not put one back.)
   A sticky panel that half-hides the list it filters is read as a rendering
   fault, and blurring 18% of a card is not a design, it is a leak. */
.filters{position:sticky;top:62px;z-index:25;border-radius:14px;
  padding:.5rem .75rem;margin:.6rem 0 .55rem;
  background:#0A1526;
  border:1px solid var(--edge);box-shadow:var(--lift)}
.fgroup{display:flex;gap:.34rem;align-items:center;flex-wrap:wrap;margin:.22rem 0}
.fgroup>span.lab{font-size:.6rem;letter-spacing:.14em;text-transform:uppercase;
  color:var(--ink3);font-weight:800;min-width:4.4rem}
/* a hairline between two filter groups sharing a row */
.fsep{width:1px;align-self:stretch;margin:0 .45rem;
  background:var(--edge);flex:0 0 1px}
.chip{font:inherit;font-size:.73rem;background:rgba(255,255,255,.06);
  border:1px solid var(--edge);color:var(--ink2);border-radius:999px;
  padding:.22rem .68rem;cursor:pointer;
  transition:all .22s ease}
.chip:hover{color:var(--ink0);border-color:var(--edge2)}
.chip[aria-pressed="true"]{background:#fff;border-color:#fff;color:var(--bg);
  font-weight:700}
.chip.s-critical[aria-pressed="true"]{background:var(--red);border-color:var(--red);
  color:#fff;box-shadow:0 4px 16px -6px rgba(216,31,38,.9)}
.chip.s-high[aria-pressed="true"]{background:rgba(216,31,38,.66);
  border-color:transparent;color:#fff}
.filters select,.filters input[type=search]{font:inherit;font-size:.77rem;
  border:1px solid var(--edge);border-radius:8px;padding:.28rem .5rem;
  color:var(--ink0);background:rgba(255,255,255,.06)}
.filters select option{background:#0B1A33;color:#fff}
.filters input[type=search]{min-width:17rem}
.filters input[type=search]::placeholder{color:var(--ink3)}
#fcount{font-size:.73rem;color:var(--ink2);margin-left:auto;font-weight:800;
  letter-spacing:.1em;text-transform:uppercase;font-variant-numeric:tabular-nums}
.fcard{position:relative;border-radius:14px;margin:.45rem 0;overflow:hidden;
  background:linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,.018));
  border:1px solid var(--edge);
  transition:opacity .28s ease,transform .28s var(--ease),border-color .25s}
.fcard:before{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;
  background:var(--edge)}
.fcard.s-critical:before{background:linear-gradient(180deg,#F4646A,var(--red));
  box-shadow:0 0 16px rgba(216,31,38,.7)}
.fcard.s-high:before{background:rgba(216,31,38,.6)}
.fcard.s-medium:before{background:rgba(147,166,192,.45)}
.fcard.s-low:before{background:rgba(147,166,192,.2)}
.fcard:hover{border-color:var(--edge2);transform:translateX(4px)}
.fcard[open]{background:linear-gradient(180deg,rgba(255,255,255,.075),
  rgba(255,255,255,.025));border-color:var(--edge2)}
.fcard.out{opacity:0;transform:scale(.985);height:0;margin:0;padding:0;
  border-width:0;overflow:hidden}
.fcard>summary{list-style:none;cursor:pointer;padding:.78rem 1rem .78rem 1.1rem;
  display:grid;grid-template-columns:3.6rem 1fr auto;gap:.8rem;align-items:start}
.fcard>summary::-webkit-details-marker{display:none}
.fcard .fid{font-family:var(--mono);font-size:.73rem;color:var(--ink3);
  padding-top:.18rem;font-weight:700}
.fcard.s-critical .fid{color:#FF9BA0}
.fcard .ftitle{font-size:.91rem;color:var(--ink0);font-weight:700;line-height:1.32;
  letter-spacing:-.008em}
.fcard .fmeta{display:flex;gap:.32rem;flex-wrap:wrap;margin-top:.42rem}
/* The fix, on the closed card. A register that shows eighty problems and hides
   every answer behind a disclosure reads as a list of complaints; the reader has
   to open all eighty to learn that each one has a remedy. So the single-line
   imperative is promoted out of .fbody onto the summary. It stays clamped to two
   lines because the full recommendation is directly below it when opened, and an
   unclamped line here would cost more rows than the register can spare. */
.fcard .ffix{margin-top:.42rem;font-size:.78rem;line-height:1.34;color:var(--ink2);
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;
  overflow:hidden;padding-left:.6rem;
  border-left:2px solid rgba(140,198,237,.3)}
.fcard .ffix b{color:var(--lblue);font-weight:800;letter-spacing:.06em;
  text-transform:uppercase;font-size:.62rem}
.fcard[open] .ffix{display:none}
.fcard .fmore{font-size:.68rem;color:var(--lblue);white-space:nowrap;
  padding-top:.24rem;letter-spacing:.1em;text-transform:uppercase;font-weight:800}
.fcard[open] .fmore{color:var(--ink3)}
.fbody{padding:0 1rem 1.1rem 4.7rem;font-size:.87rem;max-width:104ch;
  color:var(--ink1);animation:rise .45s var(--ease) both}
.fbody h5{margin:.9rem 0 .2rem;font-size:.65rem;letter-spacing:.2em;
  text-transform:uppercase;color:var(--red)}
.fbody p{margin:0}
.fbody .act{margin-top:1rem;padding:.7rem .85rem;border-radius:10px;
  background:linear-gradient(180deg,rgba(53,116,227,.2),rgba(53,116,227,.05));
  border:1px solid rgba(140,198,237,.24);font-size:.83rem}

/* ==================================================================== plan === */
.plan{counter-reset:pl}
.pitem{display:grid;grid-template-columns:2.4rem 1fr 12.5rem;gap:.9rem;
  padding:.65rem 0;border-bottom:1px solid rgba(255,255,255,.06);
  align-items:start;opacity:0;transform:translateY(9px);
  transition:opacity .45s var(--ease),transform .45s var(--ease);
  transition-delay:var(--d,0s)}
.live .pitem{opacity:1;transform:none}
.pitem .pn{font-size:.78rem;font-weight:800;color:var(--ink3);
  font-variant-numeric:tabular-nums;font-family:var(--mono)}
.pitem .pa{font-size:.88rem;color:var(--ink0)}
.pitem .pd{font-size:.75rem;color:var(--ink3);margin-top:.25rem}
.pitem .pt{display:flex;gap:.32rem;flex-wrap:wrap;justify-content:flex-end}
.owner{font-size:.74rem;color:#FF9BA0;font-weight:800}

/* ================================================================== method === */
.mstep{display:grid;grid-template-columns:2.2rem 1fr 1fr;gap:.9rem;padding:.62rem 0;
  border-bottom:1px solid rgba(255,255,255,.06);font-size:.85rem}
.mstep .mn{width:1.75rem;height:1.75rem;border-radius:50%;display:flex;
  align-items:center;justify-content:center;font-size:.72rem;font-weight:800;
  color:#fff;background:rgba(255,255,255,.14)}
.mstep.yes .mn{background:linear-gradient(180deg,#5FD1A8,var(--green));
  color:#04241A}
.mstep.no .mn{background:linear-gradient(180deg,#F4646A,var(--red))}
.mstep.part .mn{background:linear-gradient(180deg,#F0C069,var(--amber));
  color:#2A1D00}
.mstep b{display:block;color:var(--ink0)}
.mstep .mnote{color:var(--ink3);font-size:.79rem}
dl.defs{margin:0}
dl.defs dt{font-weight:800;color:var(--ink0);font-size:.86rem;margin-top:.9rem;
  letter-spacing:-.01em}
dl.defs dd{margin:.15rem 0 0;font-size:.85rem;color:var(--ink1)}

@keyframes fade{from{opacity:0}to{opacity:1}}

/* ================================================================ palette === */
#pal{display:none;position:fixed;inset:0;z-index:80;padding:12vh 1rem 1rem;
  background:rgba(4,10,20,.72);backdrop-filter:blur(10px);
  -webkit-backdrop-filter:blur(10px)}
body.pal #pal{display:block;animation:fade .2s ease both}
#palbox{max-width:640px;margin:0 auto;border-radius:18px;overflow:hidden;
  background:rgba(10,22,42,.96);border:1px solid var(--edge2);
  box-shadow:0 40px 90px -30px #000;animation:pop .3s var(--ease) both}
@keyframes pop{from{opacity:0;transform:translateY(-14px) scale(.97)}
  to{opacity:1;transform:none}}
#palq{width:100%;font:inherit;font-size:1rem;color:#fff;background:transparent;
  border:0;border-bottom:1px solid var(--edge);padding:1rem 1.2rem;outline:0}
#palq::placeholder{color:var(--ink3)}
#pallist{max-height:52vh;overflow:auto;margin:0;padding:.4rem;list-style:none}
#pallist li{border-radius:10px}
#pallist button{display:flex;width:100%;gap:.8rem;align-items:baseline;
  text-align:left;font:inherit;background:transparent;border:0;cursor:pointer;
  padding:.5rem .8rem;border-radius:10px;color:var(--ink1)}
#pallist li[aria-selected="true"] button,#pallist button:hover{
  background:rgba(255,255,255,.09);color:#fff}
#pallist .pk{font-size:.6rem;letter-spacing:.16em;text-transform:uppercase;
  color:var(--lblue);font-weight:800;min-width:5.6rem}
#pallist .pt2{font-size:.86rem;flex:1}
#palfoot{padding:.6rem 1.2rem;border-top:1px solid var(--edge);font-size:.7rem;
  color:var(--ink3)}

/* =============================================================== controls === */
/* There is exactly one button in the whole shell, and it opens the finder. No
   next, no previous, no index: the scroll is the navigation. */
/* Docked into the footer band rather than floating above it, for the reason
   given at #foot: one strip of bottom chrome to reserve instead of two
   free-floating objects at different heights. 26px inside a 34px band leaves
   4px of air top and bottom. No backdrop-filter - the band beneath it is
   opaque, so blurring is work with no visible result. */
#find{position:fixed;right:clamp(.9rem,2.4vw,1.8rem);bottom:4px;height:26px;
  z-index:67;
  font:inherit;font-size:.72rem;font-weight:700;cursor:pointer;
  display:flex;align-items:center;gap:.5rem;
  color:var(--ink2);border:1px solid var(--edge);border-radius:999px;
  padding:0 .8rem;background:rgba(255,255,255,.04);
  transition:color .22s ease,border-color .22s ease,background .22s ease}
#find:hover{color:#fff;border-color:var(--edge2);
  background:rgba(255,255,255,.09)}
#find kbd{font-size:.64rem}
/* The confidentiality line, and the previous version of this comment, were
   both wrong in the same way. It used to be a rounded pill floating at
   bottom-left, and the comment argued that a fixed element "will cross body
   text at some scroll position on every frame - there is no layout that
   avoids that", so it only needed a backdrop to read as chrome.

   The first half is true and the conclusion does not follow. A frame here can
   be 1049px tall in a 583px viewport, so the reader definitely scrolls text
   past this thing. But a translucent pill parked in the middle of a paragraph
   does not read as chrome; it reads as debris dropped on the page, and at
   scroll 1990 it landed squarely across the sentence that states the bar for
   level 4 - the single most important sentence in the instrument.

   #head already had the answer: an edge-to-edge opaque band is read as the
   window's own furniture, and text sliding under it is read as scrolling. So
   the footer is now the same object at the other edge. Not translucent -
   0.82 alpha still ghosts the words underneath, which is what made the
   collision visible in the first place. */
#foot{position:fixed;left:0;right:0;bottom:0;height:34px;z-index:66;
  display:flex;align-items:center;pointer-events:none;
  padding:0 clamp(.9rem,2.4vw,1.8rem);
  font-size:.64rem;color:var(--ink3);letter-spacing:.1em;
  background:linear-gradient(0deg,#070E1C 0%,#060C18 100%);
  border-top:1px solid rgba(255,255,255,.07)}

/* ============================================================ responsive === */
/* Measured at 1097x583 - which is what a 1920x1080 laptop reports at the
   Windows 11 default 175% scaling, so it is the common case, not an edge one.
   Two things were wrong in the header at that width.

   The section rail needed 719px and had 667, and because #rail is
   overflow:hidden it simply cut the last button off: "Method" was gone, and
   nothing on screen said a ninth section existed. A nav that silently drops
   a destination is worse than one that looks cramped.

   The frame label ellipsised mid-word - "The enforcement ladder INSTRU..." -
   which reads as a rendering fault rather than as information.

   The label is the redundant one of the two: the rail already marks the
   current section, and the frame's own h2 is on screen saying the same
   words. Dropping it frees 235px, against the 52px the rail was short by, so
   the rail then fits without shrinking the type to nothing. */
@media (max-width:1400px){
  #head .where{display:none}
  #rail button{padding:.55rem .5rem;letter-spacing:.1em}
}
/* The tick rail sits at left:0 and is 60px wide. The text column starts at
   var(--pad), which is 3.4vw, so it clears 60px only above ~1765px - meaning
   the rail overlapped the text on essentially every laptop. At 1097 the text
   started at x=37 with the rail reaching x=60, so ticks sat on top of every
   heading and paragraph.

   This was first scoped to 1025-1420 on the reasoning that a wider viewport
   centres the 1280px column clear of the rail anyway. That is true of the
   frames that use --col, and false of every frame that pads .hfin directly -
   the cover among them. At 1918 the clamp ceiling of 3.4rem gives a 54px
   gutter against a 60px rail, so the ticks sat on the cover's own subtitle.
   The gutter is now widened wherever the rail is drawn at all, which is
   everything above 1024, and the max() means it only ever grows. */
@media (min-width:1025px){
  :root{--pad:max(4.75rem,3.4vw)}
}
@media (max-width:1180px){
  .dim>summary{grid-template-columns:2rem 1fr;
    grid-template-areas:"n t" "k k" "d d"}
  .dim .dnum{grid-area:n}.dim .dcell{grid-area:t}.dim .track{grid-area:k}
  .dim .delta{grid-area:d;text-align:left}
  .dimbody,.fbody{padding-left:1.1rem}
}
@media (max-width:1024px){
  .g4,.gates,.chain,.arrows{grid-template-columns:repeat(2,1fr)}
  #prog{display:none}
}
@media (max-width:760px){
  body{font-size:15px}
  /* On a phone a frame is as tall as its content needs and no taller - a
     minimum height would put a screen of blank space under every short beat. */
  .hf>.hfin{min-height:0;padding:2.6rem var(--pad)}
  #cover>.hfin{min-height:calc(100svh - 62px)}
  /* The band used to be hidden here, which left the finder chip - a 26px
     bordered pill - floating on bare body text with nothing behind it. That
     is the same defect the desktop band was built to fix, reintroduced on
     the one screen size where there is least room to absorb it: the matrix
     found the chip crossing text 21 times at 360x640 and 10 times at
     390x844. The band stays; only its type shrinks so the confidentiality
     line still fits a 360px screen on one line. */
  #foot{font-size:.58rem;letter-spacing:.06em;padding:0 .9rem}
  .g2,.g3,.g4,.gates,.chain,.arrows,.cnames,.sevnames{grid-template-columns:1fr}
  .cplot,.sevplot{height:170px;gap:.6rem}
  /* Four columns share 360px, so each is 70px, and the role labels are set in
     uppercase with .18em of tracking: "Measurement" inked 94px and
     "Constraints" 88px. They are absolutely positioned with left:0;right:0 and
     centred, which does not clip - the overflow spills evenly out of both
     sides, so two adjacent labels met in the gap between their columns. Single
     words cannot wrap out of it either. The tracking is the expensive part of
     an uppercase label and the first thing to give up, so it goes first and the
     size follows only as far as it must; measured back at 55px for the longest,
     inside a 70px column. */
  /* Tracking all the way to zero, so the size does not have to go below 9px.
     .52rem is 8.32px, under the floor the visual audit holds prose and labels
     to, and it was buying room the tracking could have given up instead. At
     9px with no tracking the longest label, "Measurement", measures 70px in
     the 74px column a 360px viewport leaves - against 74px in 74px if the
     tracking is kept, which is the labels-touching failure this rule exists to
     prevent. */
  .cplot .cb>.role{font-size:9px;letter-spacing:0}
  /* The cover's own content measures 980px at 360x640, so it overflows the
     viewport by a third no matter how much the reserve grows - and a fixed cue
     then sits on whatever happens to be under it, which the matrix caught as
     the headline figure crossing the word "Scroll". A cue is an affordance for
     a page that does not LOOK scrollable; this one is visibly cut off, so the
     hint is telling the reader something the page has already told them. It
     goes, and --cueh reads 0 from offsetHeight, so the reserve follows. */
  #rail,#head .where,#cue{display:none}
  /* Two columns on a phone, so the heading row cannot align with anything
     and is replaced by a label on the one cell that needed it. */
  .rungkey{display:none}
  .rung{grid-template-columns:2.8rem 1fr}
  .rung .ds,.rung .en{grid-column:1/-1}
  .rung .en:before{content:"Who or what makes it happen";display:block;
    margin-bottom:.12rem;font-size:.58rem;letter-spacing:.14em;
    text-transform:uppercase;font-weight:800;color:var(--ink3)}
  .worked li{grid-template-columns:2.2rem 1fr;gap:.7rem}
  .pitem,.mstep{grid-template-columns:2rem 1fr}
  .pitem .pt,.mstep .mnote{grid-column:2}
  .pitem{grid-template-columns:2rem 1fr}
  .fcard>summary{grid-template-columns:3rem 1fr}
  .fcard .fmore{display:none}
  .filters input[type=search]{min-width:100%}
  /* display:block + overflow-x makes the table a scrollport again, which is
     the same trap the desktop rule above escapes. Here it is wanted - a wide
     table has to pan sideways on a phone - so neutralise the sticky offset
     instead of the overflow. */
  table.matrix{font-size:.74rem;display:block;overflow-x:auto}
  table.matrix thead th{top:0}
}

/* =============================================================== motion === */
@media (prefers-reduced-motion:reduce){
  html{scroll-behavior:auto}
  *,*:before,*:after{transition:none!important;animation:none!important}
  /* Nothing is scroll-choreographed: the whole deck becomes a plain document
     that happens to be laid out in frames. */
  .hfin>*{opacity:1!important;transform:none!important;filter:none!important}
  #bar i{width:var(--sp,0%);transform:none}
  #cue{display:none}
  .track .fill{width:var(--now)}.track .gap{width:var(--gap)}
  .track .mark{opacity:1}
  .cplot .cb .bar,.sevplot .sb i{height:var(--h)}
  .rung i.wash{width:var(--w)}
  .chain .col,.pitem{opacity:1;transform:none}
  .gt:before{transform:scaleX(1)}
  .capline{opacity:1}
  .fcard.out{display:none}
}

/* ================================================================= print === */
@media print{
  @page{size:A4 landscape;margin:11mm}
  html,body{background:#fff!important;color:#3F4F67!important;font-size:9.6pt}
  #amb,#bar,#head,#find,#foot,#prog,#pal,#cue,.filters,.hint{display:none!important}
  h1,h2,h3,h4,h5,b,strong{color:#051327!important}
  .hfin>h2,#cover h1,.stat .fig{background:none!important;
    -webkit-text-fill-color:#051327!important;color:#051327!important;
    filter:none!important}
  #deck{padding:0}
  /* Every hyperframe collapses to one page. Every scroll-driven end-state is
     rendered statically, because the deck has to survive being handed over as
     a PDF. */
  .hf{height:auto!important;display:block!important;
    page-break-after:always;break-after:page}
  .hf+.hf>.hfin:before{display:none!important}
  .hf .hfin{max-width:none!important;min-height:0!important;padding:0!important;
    display:block!important}
  .hfin>*{animation:none!important;transition:none!important;
    opacity:1!important;transform:none!important}
  .hf:last-child{page-break-after:auto;break-after:auto}
  .panel,.gt,.rung,.chain .col,.fcard,.filters,table.matrix{
    background:#fff!important;border:1px solid #D9DFE6!important;
    box-shadow:none!important;backdrop-filter:none!important}
  .panel:before,.fcard:before,.gt:after{display:none!important}
  .lede,.hfin p,.dimbody,.fbody,dl.defs dd,.mstep,.chain li,.rung .ds{
    color:#3F4F67!important}
  .tiny,.dim .delta em,.pitem .pd,.mstep .mnote{color:#7A8CA3!important}
  .track{background:#F3F3F3!important;box-shadow:none!important}
  .track .fill{width:var(--now)!important;background:#051327!important;
    box-shadow:none!important}
  .track .gap{width:var(--gap)!important}
  .track .mark{opacity:1!important;background:#D81F26!important;
    box-shadow:none!important}
  .track .lvtext{color:#3F4F67!important;text-shadow:none!important}
  .track .ticks i{border-right-color:#fff!important}
  .cplot .cb .bar{height:var(--h)!important;background:#051327!important;
    box-shadow:none!important}
  .cplot .cb.low .bar{background:#D81F26!important}
  .cplot .cb .val{color:#051327!important}
  .sevplot .sb i{height:var(--h)!important;box-shadow:none!important}
  .sevplot .sb .v{color:#051327!important}
  .rung i.wash{width:var(--w)!important;background:#EEF8FF!important}
  .rung.bar{border:2px solid #D81F26!important}
  .rung .lv,.rung .nm,.rung.bar .lv,.rung.bar .nm{color:#051327!important}
  .rung.bar .en{color:#D81F26!important}
  .chain .col,.pitem{opacity:1!important;transform:none!important}
  .gt:before{transform:scaleX(1)!important;background:#D9DFE6!important}
  .gt.fail:before{background:#D81F26!important}
  .gt.pass:before{background:#2C8C6A!important}
  .gt .glv b,.gt .gname{color:#051327!important}
  .gt.fail .gres{background:#FFF0F1!important;color:#D81F26!important;
    box-shadow:none!important}
  .gt.pass .gres{background:#E6F4EE!important;color:#2C8C6A!important}
  .capline{opacity:1!important}
  .capline span{color:#D81F26!important;background:#fff!important}
  .pill{border-color:#D9DFE6!important;color:#3F4F67!important;
    background:#fff!important;box-shadow:none!important}
  .pill.gate,.pill.s-critical{background:#D81F26!important;color:#fff!important}
  .pill.s-high{background:rgba(216,31,38,.62)!important;color:#fff!important}
  .fbody .act{background:#EEF8FF!important;border-color:#D5E9F8!important}
  table.matrix thead th{position:static;background:#F3F3F3!important;
    color:#051327!important;backdrop-filter:none!important}
  table.matrix th,table.matrix td{border:1px solid #D9DFE6!important;
    color:#3F4F67!important}
  table.matrix tr.crit{background:#FFF0F1!important}
  table.matrix td.key{color:#051327!important}
  table.matrix .flagword{color:#D81F26!important}
  .scrollbox{max-height:none!important;overflow:visible!important}
  .fcard.out{display:none}
  .fcard,.dim,.gt,.panel,.rung,.mstep,.pitem{break-inside:avoid}
  .fbody,.dimbody{display:block!important}
  .owner{color:#D81F26!important}
}

"""

# Appended after the generated stagger and hyperframe-range rules.
TAIL = r"""
/* .live is what turns a measurement into a drawn measurement - bars grow, level
   tracks fill, gates resolve. It is added once, when a hyperframe first meets
   the viewport, and never removed, so scrolling back up does not un-draw a
   number that has already been read. */
.hf.live{--dl-live:1}

/* ============================================================== diagrams === */
/* Both diagrams draw themselves when their frame first arrives. Only
   stroke-dashoffset and opacity are animated, so the whole thing composites
   and there is no transform-origin to get wrong inside an SVG. */
.radar,.flow{display:block;width:100%;height:auto;overflow:visible}
.radar{max-width:660px;margin:0 auto}

.rdr-ring{fill:none;stroke:rgba(140,198,237,.16);stroke-width:1}
.rdr-ring.bar{stroke:rgba(216,31,38,.5);stroke-width:1.6;
  stroke-dasharray:5 4}
.rdr-rlab{fill:rgba(140,198,237,.5);font:600 9px var(--sans);
  letter-spacing:.1em}
.rdr-spoke{stroke:rgba(140,198,237,.13);stroke-width:1}
.rdr-spoke.gate{stroke:rgba(216,31,38,.3)}
.rdr-num{fill:var(--ink2);font:700 11px var(--sans);text-anchor:middle}
.rdr-num.gate{fill:var(--red)}

/* required: the ring the eight gates have to reach */
.rdr-need{fill:none;stroke:rgba(255,255,255,.34);stroke-width:1.4;
  stroke-dasharray:6 5}
/* measured */
.rdr-fill{fill:rgba(53,116,227,.26);opacity:0;
  transition:opacity 1s var(--ease) .45s}
.rdr-line{fill:none;stroke:var(--lblue);stroke-width:2.4;
  stroke-linejoin:round;stroke-dasharray:100;stroke-dashoffset:100;
  transition:stroke-dashoffset 1.7s var(--ease)}
.rdr-dot{fill:var(--lblue);opacity:0;
  transition:opacity .34s ease calc(.5s + var(--i) * .035s)}
.rdr-dot.gate{fill:var(--red)}
.hf.live .rdr-fill,.hf.live .rdr-dot{opacity:1}
.hf.live .rdr-line{stroke-dashoffset:0}

/* the pipeline */
.fl-shell{fill:rgba(255,255,255,.028);stroke:var(--edge);stroke-width:1}
.fl-tag{fill:var(--red);font:800 9.5px var(--sans);letter-spacing:.22em}
.fl-title{fill:var(--ink0);font:800 12.5px var(--sans)}
.fl-box{fill:rgba(9,20,38,.66);stroke:rgba(140,198,237,.2);stroke-width:1}
.fl-bt{fill:var(--ink1);font:700 11px var(--sans)}
.fl-bs{fill:var(--ink2);font:400 9.5px var(--sans)}
.fl-arrow{stroke:rgba(140,198,237,.55);stroke-width:2;fill:none;
  marker-end:url(#flarrow)}
.fl-fbox{fill:rgba(53,116,227,.13);stroke:rgba(140,198,237,.3);stroke-width:1}
.fl-fname{fill:var(--lblue);font:700 10.5px var(--sans)}
.fl-fwhy{fill:var(--ink2);font:400 8.8px var(--sans)}
.fl-farrow,.fl-garrow{stroke-width:1.4;fill:none;stroke-dasharray:4 3}
.fl-farrow{stroke:rgba(140,198,237,.42)}
.fl-gbox{fill:rgba(216,31,38,.12);stroke:rgba(216,31,38,.42);stroke-width:1}
.fl-gname{fill:#FF8A90;font:700 10.5px var(--sans)}
.fl-gwhy{fill:var(--ink2);font:400 8.8px var(--sans)}
.fl-garrow{stroke:rgba(216,31,38,.4)}
/* staged arrival, left to right, so the eye follows the pipeline */
.fl-stage,.fl-arrow,.fl-feed,.fl-gap{opacity:0;
  transition:opacity .5s var(--ease) calc(var(--i) * .1s)}
.fl-gap{transition-delay:calc(.7s + var(--i) * .11s)}
.hf.live .fl-stage,.hf.live .fl-arrow,.hf.live .fl-feed,
.hf.live .fl-gap{opacity:1}

/* ============================================================ scrollbox === */
/* The registers - 73 finding cards, two action plans, assumptions,
   dependencies, corrections - are reference material. Read end to end they
   were 24 viewports, 40% of the document, and they are the reason the page
   scroll felt like it never arrived anywhere. Capped and scrolled internally
   they stay complete and the page traverses the argument instead.

   No overscroll-behavior here on purpose: reaching the bottom of a box should
   chain to the page, or a reader gets stuck inside a table. */
.scrollbox{max-height:62vh;overflow-y:auto;border-radius:12px;
  scrollbar-width:thin;
  scrollbar-color:rgba(140,198,237,.32) rgba(255,255,255,.05)}
.scrollbox::-webkit-scrollbar{width:10px}
.scrollbox::-webkit-scrollbar-track{background:rgba(255,255,255,.05);
  border-radius:6px}
.scrollbox::-webkit-scrollbar-thumb{background:rgba(140,198,237,.3);
  border-radius:6px;border:2px solid transparent;background-clip:content-box}
.scrollbox::-webkit-scrollbar-thumb:hover{background:rgba(140,198,237,.55);
  background-clip:content-box}
/* the table's own sticky header sticks to this box, which is what makes a
   capped register usable rather than merely shorter */
.scrollbox table.matrix thead th{top:0}

/* The findings list is the one scrollbox with a sticky panel above it, so a
   blunt 62vh cannot work: pinned filters occupy the top of the viewport and
   the list has to fit in what is left, not in a fraction of the whole. --fh
   is the measured filter height, written once on load and on resize by a
   ResizeObserver - never in the scroll hot path. The floor keeps it sane if
   the panel ever grows taller than the screen. */
#flist{max-height:max(220px,calc(100svh - 62px - var(--fh,190px) - 1.1rem))}

/* the sequence spine */
.seq{display:block;width:100%;height:auto;overflow:visible}
.sq-spine{stroke:rgba(140,198,237,.2);stroke-width:1.5;stroke-dasharray:3 4}
.sq-node{fill:#0A1526;stroke:rgba(140,198,237,.6);stroke-width:2}
.sq-i{fill:var(--ink1);font:800 10px var(--sans);text-anchor:middle}
.sq-tone{font:800 8px var(--sans);letter-spacing:.2em;fill:var(--ink2)}
.sq-box{fill:rgba(255,255,255,.028);stroke:var(--edge);stroke-width:1}
.sq-t{fill:var(--ink0);font:800 12px var(--sans)}
.sq-w{fill:var(--ink2);font:400 9.4px var(--sans)}
.sq-ref{fill:var(--red);font:800 9px var(--sans);letter-spacing:.08em}
.sq-step.ok .sq-node{stroke:var(--lblue)}
.sq-step.ok .sq-tone{fill:var(--lblue)}
.sq-step.own .sq-node{stroke:var(--red);fill:rgba(216,31,38,.16)}
.sq-step.own .sq-tone{fill:#FF8A90}
.sq-step.own .sq-box{stroke:rgba(216,31,38,.34)}
.sq-step.rev .sq-node{stroke:#E8B93F}
.sq-step.rev .sq-tone{fill:#E8B93F}
.sq-step.rev .sq-box{stroke:rgba(232,185,63,.3)}
.sq-step{opacity:0;transition:opacity .5s var(--ease) calc(var(--i) * .13s)}
.hf.live .sq-step{opacity:1}

/* radar layout: the picture on the left, the reading of it on the right, so
   the shape and the sentence explaining the shape are on screen together. */
.radarwrap{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);
  gap:2rem;align-items:center}
.radarside>p{margin:.7rem 0 0}
.rkey{display:grid;gap:.42rem}
.rkey>div{display:flex;align-items:center;gap:.55rem;
  font:400 .78rem/1.3 var(--sans);color:var(--ink2)}
.rkey i{flex:0 0 22px;height:0;border-top-width:2px;border-top-style:solid}
.rkey .k-need{border-top-color:rgba(255,255,255,.5);border-top-style:dashed}
.rkey .k-now{border-top-color:var(--lblue);border-top-width:3px}
.rkey .k-bar{border-top-color:rgba(216,31,38,.75);border-top-style:dashed}
.rkey .k-gate{border-top-color:var(--red);border-top-width:3px}

@media (prefers-reduced-motion:reduce){
  .rdr-fill,.rdr-dot,.fl-stage,.fl-arrow,.fl-feed,.fl-gap,
  .sq-step{opacity:1!important;transition:none!important}
  .rdr-line{stroke-dashoffset:0!important;transition:none!important}
}
@media (max-width:1000px){
  .radarwrap{grid-template-columns:1fr;gap:1.1rem}
  .radar{max-width:520px}
}
@media (max-width:860px){
  .flow{min-width:900px}
  .seq{min-width:880px}
  .flowscroll{overflow-x:auto;-webkit-overflow-scrolling:touch;
    padding-bottom:.6rem}
}
"""


JS = r"""
(function(){
  'use strict';
  /* ---------------------------------------------------------------------
     The interaction layer for a scroll story.

     There is no slide model here and no scripted navigation. The document is
     one continuous scroll; the browser moves it, and this file only observes
     where it got to. Three jobs, in order of importance:

       1. Observe.  An IntersectionObserver marks each hyperframe .in when it
          meets the viewport and .live the first time, which is what starts the
          drawn measurements. Nothing is ever un-drawn on the way back up.
       2. Guard.    A pinned hyperframe cannot scroll, so any pin whose content
          is taller than the stage is demoted to a flowing frame. Evidence is
          never allowed to be clipped by a presentation effect.
       3. Fall back. The progress bar is pure CSS where the browser has
          scroll-driven animations, and a width set here where it does not.
          The reveals are always driven from here, on purpose: a scroll-linked
          reveal is bidirectional, so it un-reveals content on the way back up
          and leaves most of the document invisible at any given moment.
     --------------------------------------------------------------------- */
  var deck=document.getElementById('deck');
  var frames=[].slice.call(deck.querySelectorAll('.hf'));
  var railBtns=[].slice.call(document.querySelectorAll('#rail button'));
  var progLinks=[].slice.call(document.querySelectorAll('#prog a'));
  var barFill=document.querySelector('#bar i');
  var wsec=document.getElementById('wsec');
  var wtitle=document.getElementById('wtitle');
  var reduce=false;
  try{reduce=window.matchMedia('(prefers-reduced-motion: reduce)').matches;}
  catch(e){}
  var sda=false;
  try{sda=(window.CSS&&CSS.supports&&CSS.supports('animation-timeline','view()'));}
  catch(e){}
  var HEAD=62;
  var cur=-1;
  /* A deep link scrolls smoothly across the whole document, and on the way it
     passes through every frame in between. Without this the band observer
     would rewrite the address bar as it went and the shared link would be lost
     before it arrived. The lock suppresses only the history write. */
  var navLock=0;
  function lock(ms){navLock=Date.now()+(ms||1400);}

  /* ------------------------------------------------------------- count up */
  /* Figures arrive last, so the number is the thing the eye lands on. Runs
     once per frame; a second entry must not restart it. */
  function countUp(scope){
    [].slice.call(scope.querySelectorAll('[data-to]')).forEach(function(el){
      if(el.getAttribute('data-done')==='1'){return;}
      el.setAttribute('data-done','1');
      var to=el.getAttribute('data-to');
      var m=/^([0-9]+)(?:\.([0-9]+))?$/.exec(to);
      if(reduce||!m){el.textContent=to;return;}
      var dec=m[2]?m[2].length:0,end=parseFloat(to),t0=null,dur=820;
      function step(ts){
        if(t0===null){t0=ts;}
        var p=Math.min(1,(ts-t0)/dur),e=1-Math.pow(1-p,4);
        el.textContent=(end*e).toFixed(dec);
        if(p<1){requestAnimationFrame(step);}else{el.textContent=to;}
      }
      el.textContent=(0).toFixed(dec);
      requestAnimationFrame(step);
    });
  }

  /* --------------------------------------------------- reflow invalidation */
  /* Anything that changes the height of the document invalidates the cached
     frame offsets: a late webfont, a details element opening, an image
     resolving. Observing the deck catches all of them without the scroll
     handler having to ask the layout engine a question on every frame. */
  var deckEl=document.getElementById('deck');
  if(window.ResizeObserver&&deckEl){
    var ro=new ResizeObserver(function(){offs=null;});
    ro.observe(deckEl);
  }

  /* ------------------------------------------------ sticky filter height */
  /* The filter panel pins to the top of the viewport, so the findings list
     below it can only use the height the panel leaves behind. That height is
     not a constant: the chip rows rewrap at every width. Publish the measured
     height as --fh and let CSS do the subtraction. A ResizeObserver fires on
     rewrap and on window resize and never during a scroll, so this reads
     layout only when layout has already changed. */
  var filtEl=document.querySelector('.filters');
  if(filtEl){
    var pubFh=function(h){
      document.documentElement.style.setProperty('--fh',Math.round(h)+'px');
    };
    /* Read the border box, not contentRect: the panel carries .5rem of
       padding and a 1px border, and undercounting by 17px is 17px the list
       claims and does not have. */
    var measFh=function(){pubFh(filtEl.getBoundingClientRect().height);};
    if(window.ResizeObserver){new ResizeObserver(measFh).observe(filtEl);}
    measFh();
  }

  /* How much of the bottom of the viewport the fixed chrome owns. The cover
     reserves this strip so its own content stops above it instead of being
     painted over. Measured, not guessed: #cue is sized in px, #foot in rem,
     and both move with the viewport, so any constant written into the CSS is
     right at one size and wrong everywhere else. Take the highest top edge of
     any fixed bottom-anchored element and report the distance from there to
     the bottom of the viewport. */
  /* #cue is excluded on purpose: it is POSITIONED by --botchrome, so
     letting it also define --botchrome makes the value chase itself. Its
     HEIGHT is published separately as --cueh and the cover adds that to its
     reserve, because being outside the measurement is not a reason to be
     outside the reserve - at 360x640 the cover's headline figure was found
     sitting under the cue. A height does not depend on a position, so there
     is no loop. */
  var cueEl=document.getElementById('cue');
  var botEls=[document.getElementById('foot'),
              document.getElementById('find')];
  var measBot=function(){
    var vh=window.innerHeight,worst=0;
    botEls.forEach(function(el){
      if(!el)return;
      var cs=getComputedStyle(el);
      if(cs.position!=='fixed'||cs.display==='none')return;
      var r=el.getBoundingClientRect();
      if(r.height<1)return;
      /* Bottom-anchored only: something fixed to the top of the viewport is
         the header's problem, not this one. */
      if(r.top<vh*0.55)return;
      if(vh-r.top>worst){worst=vh-r.top;}
    });
    document.documentElement.style.setProperty(
      '--botchrome',Math.round(worst)+'px');
    /* offsetHeight, not the rect: the cue is retired with a transform once
       the reader scrolls, and a rect would then report the scaled height. */
    document.documentElement.style.setProperty(
      '--cueh',(cueEl?cueEl.offsetHeight:0)+'px');
  };
  measBot();
  window.addEventListener('resize',measBot,{passive:true});
  if(window.ResizeObserver){
    /* The cue is observed for its height even though it is not measured for
       its position, so a font swap that makes it taller widens the reserve. */
    botEls.concat([cueEl]).forEach(function(el){
      if(el){new ResizeObserver(measBot).observe(el);}
    });
  }
  if(document.fonts&&document.fonts.ready){
    document.fonts.ready.then(function(){offs=null;onScroll();});
  }

  /* -------------------------------------------------------------- observe */
  function mark(i){
    if(i===cur){return;}
    cur=i;
    var f=frames[i];
    if(wtitle){wtitle.textContent=f.getAttribute('data-title')||'';}
    var sec=f.getAttribute('data-section')||'';
    if(wsec){wsec.textContent=sec;}
    railBtns.forEach(function(b){
      b.setAttribute('aria-current',
        b.getAttribute('data-section')===sec?'true':'false');
    });
    progLinks.forEach(function(a){
      a.setAttribute('aria-current',
        a.getAttribute('href')==='#'+f.id?'true':'false');
    });
    if(Date.now()>navLock){
      try{history.replaceState(null,'','#'+f.id);}catch(e){}
    }
  }

  if('IntersectionObserver' in window){
    /* Reveal and draw as soon as a frame is meaningfully on screen. */
    var enter=new IntersectionObserver(function(rows,obs){
      rows.forEach(function(r){
        if(!r.isIntersecting){return;}
        r.target.classList.add('in');
        if(!r.target.classList.contains('live')){
          r.target.classList.add('live');
          countUp(r.target);
        }
        /* One shot. The reveal has happened and cannot un-happen, so stop
           watching this frame rather than paying for it all the way down. */
        obs.unobserve(r.target);
      });
    },{rootMargin:'-8% 0px -8% 0px',threshold:0});
    frames.forEach(function(f){enter.observe(f);});

    /* Separately, decide which frame the reader is actually in. A band across
       the middle of the viewport is the only honest answer when frames differ
       in height by a factor of ten. */
    var band=new IntersectionObserver(function(rows){
      rows.forEach(function(r){
        if(r.isIntersecting){mark(frames.indexOf(r.target));}
      });
    },{rootMargin:'-45% 0px -45% 0px',threshold:0});
    frames.forEach(function(f){band.observe(f);});
  }else{
    frames.forEach(function(f){f.classList.add('in','live');countUp(f);});
  }

  /* A backstop for the reveal, and not an optional one. An
     IntersectionObserver reports what it saw at an observation tick, so a fast
     flick or a drag of the scrollbar can carry a frame past the viewport
     between two ticks and it is never told the frame was there. The frame then
     sits at opacity 0 until the reader scrolls back to it, which is precisely
     the blank-section glitch. So: anything whose top has passed the bottom of
     the viewport is latched unconditionally, because it has by definition been
     scrolled past and cannot still be waiting to animate in. Offsets are
     cached, so this is 26 number comparisons per frame and no layout. */
  var offs=null;
  function measureOffs(){
    offs=frames.map(function(f){
      var t=0,n=f;
      while(n){t+=n.offsetTop;n=n.offsetParent;}
      return t;
    });
  }
  function latchPassed(y){
    /* The loop below breaks on the first frame that is still below the fold,
       which is only sound while the cached offsets are current. Anything that
       reflows the document - a late font, a details element opening, a
       register box resolving its height - would otherwise silently stop the
       backstop at the wrong frame.

       This used to guard that by comparing document.scrollHeight on every
       scroll frame. Reading scrollHeight forces the browser to flush layout
       before it can answer, so on a 40,000px document with 6,000 nodes it was
       a full synchronous layout sixty times a second, every second, for the
       entire scroll. That was the single largest cause of the scroll feeling
       heavy. A ResizeObserver on the deck reports the same reflows for free,
       on the frames where they actually happen, so the hot path now reads
       nothing at all. */
    if(!offs){measureOffs();}
    var limit=y+window.innerHeight;
    for(var i=0;i<frames.length;i++){
      if(offs[i]>limit){break;}
      var f=frames[i];
      if(f.classList.contains('in')){continue;}
      f.classList.add('in');
      if(!f.classList.contains('live')){f.classList.add('live');countUp(f);}
    }
  }

  /* ------------------------------------------------ scroll-dependent shell */
  var ticking=false;
  function onScroll(){
    if(ticking){return;}
    ticking=true;
    requestAnimationFrame(function(){
      ticking=false;
      var y=window.pageYOffset||document.documentElement.scrollTop||0;
      document.body.classList.toggle('scrolled',y>24);
      latchPassed(y);
      if(!sda&&barFill){
        var h=document.documentElement.scrollHeight-window.innerHeight;
        var p=h>0?Math.min(100,(y/h)*100):0;
        barFill.style.width=p+'%';
        document.documentElement.style.setProperty('--sp',p+'%');
      }
    });
  }
  window.addEventListener('scroll',onScroll,{passive:true});

  var rt=null;
  window.addEventListener('resize',function(){
    if(rt){clearTimeout(rt);}
    rt=setTimeout(function(){offs=null;onScroll();},160);
  });

  /* -------------------------------------------------------- frame stepping */
  /* Keyboard only, for presenting. One stop per frame, because every frame is
     now one beat. */
  function stops(){
    var base=window.pageYOffset;
    return frames.map(function(f){
      return f.getBoundingClientRect().top+base-HEAD;
    });
  }
  function goTo(y){
    lock(reduce?200:1400);
    window.scrollTo({top:Math.max(0,y),behavior:reduce?'auto':'smooth'});
  }
  function stepFrame(dir){
    var y=window.pageYOffset,s=stops(),i;
    if(dir>0){
      for(i=0;i<s.length;i++){if(s[i]>y+8){goTo(s[i]);return;}}
      goTo(document.documentElement.scrollHeight);
    }else{
      for(i=s.length-1;i>=0;i--){if(s[i]<y-8){goTo(s[i]);return;}}
      goTo(0);
    }
  }

  /* ---------------------------------------------------------- deep linking */
  function reveal(id){
    var el=document.getElementById(id);
    if(!el){return false;}
    lock(1600);
    var d=el.closest?el.closest('details'):null;
    while(d){d.open=true;d=d.parentElement&&d.parentElement.closest?
      d.parentElement.closest('details'):null;}
    if(el.tagName==='DETAILS'){el.open=true;}
    var host=el.closest?el.closest('.hf'):null;
    if(host){host.classList.add('in','live');countUp(host);}
    setTimeout(function(){
      /* A hyperframe is taller than the viewport, so centring it would land the
         reader in its middle. Frames go to their own top, under the header;
         only a dimension or a finding inside one is centred. */
      if(el.classList.contains('hf')){
        goTo(el.getBoundingClientRect().top+window.pageYOffset-HEAD);
      }else{
        lock(reduce?200:1400);
        el.scrollIntoView({block:'center',behavior:reduce?'auto':'smooth'});
      }
    },60);
    return true;
  }

  /* ------------------------------------------------------ command palette */
  /* Built from the DOM, so it indexes whatever the generator emitted and can
     never drift from the deck's actual contents. With the index overlay gone
     this is the only way to jump, and it reaches further than the overlay did:
     every frame, every dimension and every finding by name. */
  var pal=document.getElementById('pal');
  var palq=document.getElementById('palq');
  var pallist=document.getElementById('pallist');
  var entries=[],matches=[],sel=0;

  function buildEntries(){
    frames.forEach(function(f){
      entries.push({k:f.getAttribute('data-section'),
        t:f.getAttribute('data-title'),id:f.id});
    });
    [].slice.call(document.querySelectorAll('.dim')).forEach(function(d){
      var nm=d.querySelector('.dname');
      if(!nm||!d.id){return;}
      entries.push({k:'Dimension',t:nm.textContent.trim(),id:d.id});
    });
    [].slice.call(document.querySelectorAll('.fcard')).forEach(function(f){
      var nm=f.querySelector('.ftitle');
      var id=f.querySelector('.fid');
      if(!nm||!f.id){return;}
      entries.push({k:(id?id.textContent.trim():'Finding'),
        t:nm.textContent.trim(),id:f.id});
    });
  }
  function esc(t){
    return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;')
      .replace(/>/g,'&gt;');
  }
  function render(){
    pallist.innerHTML=matches.map(function(m,n){
      return '<li aria-selected="'+(n===sel?'true':'false')+'">'
        +'<button data-n="'+n+'"><span class="pk">'+esc(m.k)+'</span>'
        +'<span class="pt2">'+esc(m.t)+'</span></button></li>';
    }).join('');
  }
  function search(q){
    q=q.toLowerCase().trim();
    if(!q){matches=entries.slice(0,40);}
    else{
      matches=entries.filter(function(e){
        return (e.k+' '+e.t).toLowerCase().indexOf(q)>=0;
      }).slice(0,40);
    }
    sel=0;render();
  }
  function fire(){
    var m=matches[sel];
    if(!m){return;}
    setPal(false);
    if(window.dlClearFilters){window.dlClearFilters();}
    reveal(m.id);
  }
  function setPal(on){
    document.body.classList.toggle('pal',!!on);
    if(on){palq.value='';search('');setTimeout(function(){palq.focus();},30);}
  }
  if(pal){
    buildEntries();
    palq.addEventListener('input',function(){search(palq.value);});
    pallist.addEventListener('click',function(ev){
      var b=ev.target.closest?ev.target.closest('button[data-n]'):null;
      if(!b){return;}
      sel=parseInt(b.getAttribute('data-n'),10);fire();
    });
    palq.addEventListener('keydown',function(ev){
      if(ev.key==='ArrowDown'){sel=Math.min(matches.length-1,sel+1);render();
        ev.preventDefault();}
      else if(ev.key==='ArrowUp'){sel=Math.max(0,sel-1);render();ev.preventDefault();}
      else if(ev.key==='Enter'){fire();ev.preventDefault();}
      else if(ev.key==='Escape'){setPal(false);ev.preventDefault();}
    });
    pal.addEventListener('click',function(ev){
      if(ev.target===pal){setPal(false);}
    });
  }

  /* ---------------------------------------------------------------- keys */
  /* Arrow keys are left to the browser: in a scroll story they scroll, and
     overriding them would take the reader's own instrument away. What is added
     is presenter stepping and the finder. */
  document.addEventListener('keydown',function(ev){
    var t=ev.target;
    if(t&&(t.tagName==='INPUT'||t.tagName==='SELECT'||t.tagName==='TEXTAREA')){
      if(ev.key==='Escape'&&t.id!=='palq'){t.blur();}
      return;
    }
    if(ev.metaKey||ev.altKey){return;}
    if(ev.ctrlKey){
      if(ev.key==='k'||ev.key==='K'){setPal(true);ev.preventDefault();}
      return;
    }
    var k=ev.key;
    if(k==='PageDown'||k==='n'||k==='j'){stepFrame(1);ev.preventDefault();}
    else if(k==='PageUp'||k==='p'||k==='k'){stepFrame(-1);ev.preventDefault();}
    else if(k==='/'){setPal(true);ev.preventDefault();}
    else if(k==='Escape'&&document.body.classList.contains('pal')){
      setPal(false);ev.preventDefault();}
  });

  /* ------------------------------------------------------------- controls */
  railBtns.forEach(function(b){
    b.addEventListener('click',function(){
      var sec=b.getAttribute('data-section');
      for(var i=0;i<frames.length;i++){
        if(frames[i].getAttribute('data-section')===sec){
          goTo(frames[i].getBoundingClientRect().top+window.pageYOffset-HEAD);
          return;
        }
      }
    });
  });
  var b;
  if((b=document.getElementById('find'))){
    b.addEventListener('click',function(){setPal(true);});}

  /* ---------------------------------------------------- findings register */
  var flist=document.getElementById('flist');
  if(flist){
    var cards=[].slice.call(flist.querySelectorAll('.fcard'));
    var fcount=document.getElementById('fcount');
    var fdim=document.getElementById('fdim');
    var fq=document.getElementById('fq');
    var state={sev:[],cluster:[],gate:[],dim:'',q:''};

    function apply(){
      var shown=0;
      cards.forEach(function(c){
        var ok=true;
        if(state.sev.length&&state.sev.indexOf(c.getAttribute('data-sev'))<0){
          ok=false;}
        if(ok&&state.cluster.length&&
           state.cluster.indexOf(c.getAttribute('data-cluster'))<0){ok=false;}
        if(ok&&state.gate.length&&
           state.gate.indexOf(c.getAttribute('data-gate'))<0){ok=false;}
        if(ok&&state.dim&&c.getAttribute('data-dim')!==state.dim){ok=false;}
        if(ok&&state.q&&c.textContent.toLowerCase().indexOf(state.q)<0){ok=false;}
        c.classList.toggle('out',!ok);
        c.setAttribute('aria-hidden',ok?'false':'true');
        if(ok){shown++;}
      });
      if(fcount){fcount.textContent=shown+' of '+cards.length+' shown';}
    }
    [].slice.call(document.querySelectorAll('.filters .chip[data-f]'))
      .forEach(function(ch){
        ch.addEventListener('click',function(){
          var f=ch.getAttribute('data-f'),v=ch.getAttribute('data-v');
          var on=ch.getAttribute('aria-pressed')==='true';
          ch.setAttribute('aria-pressed',on?'false':'true');
          var arr=state[f];
          if(on){arr.splice(arr.indexOf(v),1);}else{arr.push(v);}
          apply();
        });
      });
    if(fdim){fdim.addEventListener('change',function(){
      state.dim=fdim.value;apply();});}
    if(fq){fq.addEventListener('input',function(){
      state.q=fq.value.toLowerCase().trim();apply();});}
    if((b=document.getElementById('fclear'))){
      b.addEventListener('click',function(){
        state={sev:[],cluster:[],gate:[],dim:'',q:''};
        [].slice.call(document.querySelectorAll('.filters .chip[data-f]'))
          .forEach(function(ch){ch.setAttribute('aria-pressed','false');});
        if(fdim){fdim.value='';}
        if(fq){fq.value='';}
        apply();
      });
    }
    if((b=document.getElementById('fexpand'))){
      b.addEventListener('click',function(){
        cards.forEach(function(c){if(!c.classList.contains('out')){c.open=true;}});
      });
    }
    if((b=document.getElementById('fcollapse'))){
      b.addEventListener('click',function(){
        cards.forEach(function(c){c.open=false;});});
    }
    window.dlClearFilters=function(){
      var btn=document.getElementById('fclear');
      if(btn){btn.click();}
    };
  }

  /* A cross-reference to a finding has to survive an active filter, or it
     silently lands on a hidden card. Clear first, then reveal. */
  document.addEventListener('click',function(ev){
    var a=ev.target.closest?ev.target.closest('[data-jump]'):null;
    if(!a){return;}
    ev.preventDefault();
    if(window.dlClearFilters){window.dlClearFilters();}
    reveal('f'+a.getAttribute('data-jump'));
  });

  window.addEventListener('beforeprint',function(){
    frames.forEach(function(f){f.classList.add('in','live');});
    [].slice.call(document.querySelectorAll('[data-to]')).forEach(function(el){
      el.textContent=el.getAttribute('data-to');});
    [].slice.call(document.querySelectorAll('details')).forEach(function(d){
      d.setAttribute('data-was',d.open?'1':'0');d.open=true;});
  });
  window.addEventListener('afterprint',function(){
    [].slice.call(document.querySelectorAll('details')).forEach(function(d){
      if(d.getAttribute('data-was')==='0'){d.open=false;}});
  });
  window.addEventListener('hashchange',function(){
    var h=(location.hash||'').replace(/^#/,'');
    if(h){reveal(h);}
  });

  onScroll();
  var h0=(location.hash||'').replace(/^#/,'');
  if(h0){setTimeout(function(){reveal(h0);},40);}
  window.addEventListener('load',function(){offs=null;onScroll();});
})();
"""


# ============================================================== pipeline deck ==
# The handful of rules only the design deck uses, appended by `css(extra=...)`.
#
# They are here rather than in gen_pipeline.py for the reason the module
# docstring gives: the generator owns the facts, this file owns the appearance,
# and keeping that line means a restyle can never move a number. Everything the
# design deck can borrow from the assessment deck it does borrow -- .panel,
# .stat, .pill, .gates, .matrix, .dim -- so what is left is only the four things
# the assessment deck has no equivalent of: the autonomy ladder, the blast-radius
# plate, the capability board and the emphasis board.
PIPELINE = r"""
/* ------------------------------------------------------- drawn plates ---- */
/* The SVGs are emitted at a fixed viewBox and scaled to the column. Capping the
   height stops a wide plate from eating a whole viewport on a short laptop,
   which is the frame-worth-the-distance rule applied to a picture. */
.plate{margin:1.1rem 0 .2rem;border-radius:16px;border:1px solid var(--edge);
  background:linear-gradient(180deg,rgba(255,255,255,.05),rgba(255,255,255,.02));
  padding:1rem clamp(.6rem,1.6vw,1.3rem)}
.plate svg{display:block;width:100%;height:auto;max-height:54vh;margin:0 auto}
.plate figcaption{margin-top:.7rem;color:var(--ink2);font-size:.82rem;
  line-height:1.55}
.plate figcaption b{color:var(--ink0)}

/* -------------------------------------------------- the capability board -- */
/* Six switches, lit or not. The unlit ones carry as much meaning as the lit:
   "this system does not touch personal data" is a design decision, and a board
   that only showed what is on would read as a feature list. */
.board{display:grid;gap:.6rem;margin:1rem 0 .2rem;
  grid-template-columns:repeat(auto-fit,minmax(215px,1fr))}
.sw{position:relative;border-radius:13px;padding:.85rem .95rem .9rem;
  border:1px solid var(--edge);background:var(--glass);overflow:hidden}
.sw:before{content:"";position:absolute;left:0;top:0;bottom:0;width:3px;
  background:var(--ink3)}
.sw.on:before{background:var(--lblue);box-shadow:0 0 16px rgba(140,198,237,.55)}
.sw .st{display:flex;align-items:center;gap:.45rem;font-size:.63rem;
  letter-spacing:.17em;text-transform:uppercase;font-weight:800;
  color:var(--ink3)}
.sw .st i{width:7px;height:7px;border-radius:50%;background:var(--ink3);
  flex:0 0 auto}
.sw.on .st{color:var(--lblue)}
.sw.on .st i{background:var(--lblue);box-shadow:0 0 0 3px rgba(140,198,237,.16)}
.sw h4{margin:.4rem 0 .3rem;font-size:.97rem}
.sw p{margin:0;font-size:.79rem;line-height:1.5;color:var(--ink2)}
.sw.off h4{color:var(--ink2)}

/* ---------------------------------------------------- the emphasis board -- */
/* All 23 dimensions at once, grouped by cluster, shaded by how hard this
   particular design has to go at each. The whole point of the frame is that it
   is different for every pipeline -- so it is drawn from the profile, never
   from a list somebody keeps in step. */
.eboard{display:grid;gap:.75rem;margin:1rem 0 .3rem;
  grid-template-columns:repeat(auto-fit,minmax(230px,1fr))}
.ecol{border:1px solid var(--edge);border-radius:14px;background:var(--glass);
  padding:.7rem .7rem .8rem}
.ecol>h4{font-size:.68rem;letter-spacing:.16em;text-transform:uppercase;
  color:var(--ink2);margin:0 0 .1rem}
.ecol>p{margin:0 0 .6rem;font-size:.7rem;color:var(--ink3)}
.etile{display:flex;align-items:baseline;gap:.5rem;padding:.42rem .55rem;
  border-radius:9px;margin-bottom:.3rem;border:1px solid transparent;
  background:rgba(255,255,255,.035);line-height:1.3}
.etile .en{font-family:var(--mono);font-size:.7rem;color:var(--ink3);
  flex:0 0 auto;font-variant-numeric:tabular-nums}
.etile .ex{font-size:.79rem;color:var(--ink1);
  /* Two lines, then ellipsis. A dimension name sliced mid-word at a narrow
     column is the exact defect the deck audit was written to catch. */
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;
  overflow:hidden}
.etile .eg{margin-left:auto;font-size:.56rem;letter-spacing:.1em;font-weight:800;
  color:var(--red);flex:0 0 auto}
.etile.deep{background:rgba(140,198,237,.14);border-color:rgba(140,198,237,.4)}
.etile.deep .ex{color:var(--ink0);font-weight:700}
.etile.standard{background:rgba(255,255,255,.07);
  border-color:rgba(255,255,255,.14)}
.etile.confirm{background:rgba(224,163,46,.13);border-color:rgba(224,163,46,.4);
  border-style:dashed}
.etile.confirm .ex{color:var(--amber)}
.ekey{display:flex;flex-wrap:wrap;gap:.5rem .9rem;margin:.1rem 0 0;
  font-size:.74rem;color:var(--ink2)}
.ekey span{display:flex;align-items:center;gap:.38rem}
.ekey i{width:13px;height:13px;border-radius:4px;display:inline-block;
  border:1px solid var(--edge2)}
.ekey .k-deep{background:rgba(140,198,237,.45)}
.ekey .k-standard{background:rgba(255,255,255,.16)}
.ekey .k-light{background:rgba(255,255,255,.05)}
.ekey .k-confirm{background:rgba(224,163,46,.4);border-style:dashed}

/* -------------------------------------------------- captured spec prose --- */
/* What the user actually said, rendered. It is quoted rather than summarised,
   so it gets a quotation's treatment: a rule down the left edge and no
   editorial styling that could be mistaken for ours. */
.said{border-left:3px solid var(--lblue);padding:.15rem 0 .15rem 1.05rem;
  margin:.9rem 0 .2rem}
.said>*:first-child{margin-top:0}
.said>*:last-child{margin-bottom:0}
.said p{margin:.55rem 0;font-size:.93rem;line-height:1.68}
.said ul,.said ol{margin:.55rem 0;padding-left:1.35rem}
.said li{margin:.3rem 0;font-size:.93rem;line-height:1.6}
.said h3,.said h4{font-size:.95rem;margin:1.05rem 0 .35rem}
.said code{font-size:.86em;background:rgba(255,255,255,.08);
  padding:.08em .34em;border-radius:4px;color:var(--lblue)}
.said pre{margin:.6rem 0;padding:.7rem .85rem;border-radius:10px;overflow-x:auto;
  background:rgba(0,0,0,.35);border:1px solid var(--edge);font-size:.8rem;
  line-height:1.5}
.said pre code{background:none;padding:0;color:var(--ink1)}
/* A section nobody filled. Loud on purpose: the failure mode this whole
   document exists to prevent is a confident-looking spec with a hole in it. */
.hole{border:1px dashed rgba(216,31,38,.55);border-radius:13px;
  background:rgba(216,31,38,.07);padding:.85rem 1rem;margin:.9rem 0 .2rem}
.hole b{color:#FF8D92}
.hole p{margin:.4rem 0 0;font-size:.85rem;color:var(--ink2)}

/* --------------------------------------------------- acceptance criteria -- */
/* Real checkboxes, disabled. A printed tick-list somebody can tick is the whole
   affordance; making them live would imply the page remembers, and it does not
   -- it is one file on a disk with no server behind it. */
.crits{list-style:none;margin:.5rem 0 0;padding:0}
.crits li{display:flex;gap:.6rem;align-items:flex-start;margin:.42rem 0;
  font-size:.86rem;line-height:1.55}
.crits li:before{content:"";flex:0 0 auto;width:14px;height:14px;margin-top:.2rem;
  border-radius:4px;border:1.5px solid var(--edge2);background:rgba(0,0,0,.25)}
.crits .tag{flex:0 0 auto;font-size:.56rem;letter-spacing:.1em;font-weight:800;
  text-transform:uppercase;padding:.18rem .4rem;border-radius:4px;
  margin-top:.12rem}
.crits .t-anchor{background:rgba(44,140,106,.22);color:#7FD8B6}
.crits .t-level{background:rgba(255,255,255,.08);color:var(--ink3)}

/* --------------------------------------------------------- the paste block -- */
/* The one thing on the page meant to leave it. It reads as a terminal rather
   than as prose because that is what it is for -- a reader who cannot tell at a
   glance that a block is copy-paste will retype it in their own words, which is
   precisely the paraphrase the block exists to prevent. `user-select:all` makes
   one click take the whole thing, newlines included. */
pre.paste{margin:.7rem 0 0;padding:1rem 1.15rem;border-radius:12px;
  background:rgba(0,0,0,.42);border:1px solid var(--edge2);
  border-left:3px solid var(--lblue);
  font:500 .83rem/1.65 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  color:var(--ink1);white-space:pre-wrap;user-select:all;
  -webkit-user-select:all}
"""
