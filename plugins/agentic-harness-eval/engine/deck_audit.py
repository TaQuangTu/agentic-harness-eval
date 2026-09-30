"""The visual review step, carried inside the deck it reviews.

The build has eighty-five consistency checks and every one of them is about a
NUMBER. None of them can see that a label was sliced off at a tile edge, and
that is the class of defect the reader actually meets: the deck is arithmetically
perfect and visibly wrong. Layout is only real in a browser, at a width, with
this engagement's text in it -- so the check has to run there.

Adding a headless browser to the build was the obvious alternative and was
rejected. The whole plugin installs on `uv` alone; a browser download to lint a
single HTML file is a bigger dependency than the thing being linted, and it
would still only measure the widths someone remembered to list. The deck is
already a self-contained page with script in it. So the audit ships inside the
deck, runs in the browser the reviewer has open, and costs nothing until asked
for: it is inert unless the URL carries ?audit, and the client never sees it.

WHAT IT REFUSES TO GUESS

  Geometry lies. Every element inside a closed <details> still returns a full
  getBoundingClientRect(), so a naive overflow sweep of this deck reports
  twenty-three dimension panels spilling 167px over the cards beneath them, all
  of it invisible, none of it real. That false positive is the reason this file
  exists in the form it does: nothing is reported unless
  checkVisibility({checkOpacity, checkVisibilityCSS}) agrees it is on screen.

WHAT IT LOOKS FOR

  clipped    an ancestor with overflow:hidden is cutting content off. This is
             the silent one -- no scrollbar, no ellipsis, just a missing word.
  spill      a visible leaf painting outside its own frame's box.
  hairline   body text below 10px, which is decoration pretending to be prose.
  empty      a frame with a heading and nothing visible under it, which is what
             a failed reveal or an empty content-pack list looks like.
  collide    two visible text boxes overlapping by more than a rounding error.

The widths are not a guess. WIDTHS below is the set where this deck's grids
change count, plus the projector case, and the audit says which one it ran at
because a clean audit at one width proves nothing about the others.
"""

# Injected into the deck's own <script> after the main block, so it shares the
# page's scope and can be invoked from the console as __audit() at any width.
JS = r"""
/* ========================================================= visual audit === */
/* Inert without ?audit. See engine/deck_audit.py for why this ships in-page. */
(function(){
  var WIDTHS = [1920, 1440, 1280, 1024, 768, 390];

  function visible(el){
    /* The whole audit rests on this call. A rect is not evidence of being on
       screen: content inside a closed <details> has one and paints nothing. */
    try { return el.checkVisibility({checkOpacity:true, checkVisibilityCSS:true}); }
    catch(e){ var cs = getComputedStyle(el);
      return cs.display!=='none' && cs.visibility!=='hidden' && +cs.opacity>0.05; }
  }

  function label(el){
    var c = (el.className && el.className.toString().split(' ')[0]) || '';
    return el.tagName.toLowerCase() + (c ? '.' + c : '');
  }

  function text(el){ return (el.textContent||'').replace(/\s+/g,' ').trim(); }

  /* Content sitting outside its frame is only lost if the reader cannot get to
     it. The wide tables in this deck are deliberately put inside a scroller
     that overflows the frame on a phone, and calling those a defect buries the
     real ones: at 390px it was 107 reported spills, every one of them a table
     cell the reader can simply scroll to. */
  function reachable(el, stop){
    for(var p=el.parentElement; p && p!==stop; p=p.parentElement){
      var cs = getComputedStyle(p);
      if(/auto|scroll/.test(cs.overflowX) && p.scrollWidth  > p.clientWidth  + 1) return true;
      if(/auto|scroll/.test(cs.overflowY) && p.scrollHeight > p.clientHeight + 1) return true;
    }
    return false;
  }

  /* This deck reveals on intersection: until a frame has been scrolled to, its
     contents sit at opacity 0 and every one of them would be reported EMPTY.
     Scrolling each frame into view and reading it in the same synchronous pass
     does not help either -- the class is set but the transition has not run.

     So settle the whole deck first and measure nothing until it has. These are
     the rules the deck's own <noscript> block uses to show everything at once,
     which makes this the maintained way to say "final state, now" rather than
     a second guess at it. It does mean the audit cannot see a frame that never
     goes live; that is a behaviour bug, not a layout one, and the reveal is
     exercised by simply opening the deck. */
  function settle(){
    var css = document.getElementById('auditsettle');
    if(!css){
      css = document.createElement('style');
      css.id = 'auditsettle';
      css.textContent =
        '.hfin>*,.chain .col,.pitem{opacity:1!important;transform:none!important;'+
        'animation:none!important;transition:none!important}';
      document.head.appendChild(css);
    }
    [].forEach.call(document.querySelectorAll('section'), function(s){
      s.classList.add('live');
    });
  }

  function audit(){
    var out = [], sections = [].slice.call(document.querySelectorAll('section'));

    sections.forEach(function(s){
      var sb = s.getBoundingClientRect(), boxes = [], anyContent = false;

      [].slice.call(s.querySelectorAll('*')).forEach(function(el){
        if(!visible(el)) return;
        var r = el.getBoundingClientRect();
        if(!r.width || !r.height) return;
        var cs = getComputedStyle(el), leaf = !el.children.length;

        if(/hidden|clip/.test(cs.overflowX) && el.scrollWidth - el.clientWidth > 1)
          out.push({kind:'clipped', frame:s.id, el:label(el), axis:'x',
                    by:el.scrollWidth-el.clientWidth, text:text(el).slice(0,60)});
        if(/hidden|clip/.test(cs.overflowY) && el.scrollHeight - el.clientHeight > 1)
          out.push({kind:'clipped', frame:s.id, el:label(el), axis:'y',
                    by:el.scrollHeight-el.clientHeight, text:text(el).slice(0,60)});

        if(leaf && text(el)){
          anyContent = true;
          if((r.right > sb.right+1 || r.left < sb.left-1) && !reachable(el, s))
            out.push({kind:'spill', frame:s.id, el:label(el),
                      by:Math.round(Math.max(r.right-sb.right, sb.left-r.left)),
                      text:text(el).slice(0,60)});
          /* 9px, not 12. The deck uses 9-10px deliberately for eyebrows, axis
             ticks and the "of 9" counters, and a check that lists forty of
             those every run is a check nobody reads twice. Below 9px nothing
             here is intentional. */
          if(parseFloat(cs.fontSize) < 9)
            out.push({kind:'hairline', frame:s.id, el:label(el),
                      by:parseFloat(cs.fontSize), text:text(el).slice(0,60)});

          /* Line boxes, not the union box. An inline element that wraps has a
             getBoundingClientRect() spanning both lines and the full column
             width, so it encloses every neighbour on the first line and
             reports each as a collision. All six collisions in the first run
             of this audit were that, and none was real. */
          var rects = el.getClientRects();
          for(var k=0;k<rects.length;k++) boxes.push({r:rects[k], el:el});
        }
      });

      if(!anyContent)
        out.push({kind:'empty', frame:s.id, el:'section', by:0,
                  text:'frame has no visible text'});

      /* Overlap, near neighbours only: two text boxes on top of each other is
         a layout failure, and comparing every pair on a 2000px frame is not
         worth the time when a collision is always between things laid out
         next to each other. */
      boxes.sort(function(a,b){ return a.r.top - b.r.top; });
      for(var i=0;i<boxes.length;i++){
        for(var j=i+1;j<Math.min(i+12, boxes.length);j++){
          var a=boxes[i].r, b=boxes[j].r;
          if(boxes[i].el===boxes[j].el) continue;
          if(boxes[j].el.contains(boxes[i].el)||boxes[i].el.contains(boxes[j].el)) continue;
          var ox = Math.min(a.right,b.right) - Math.max(a.left,b.left);
          var oy = Math.min(a.bottom,b.bottom) - Math.max(a.top,b.top);
          if(ox > 2 && oy > 2)
            out.push({kind:'collide', frame:s.id,
                      el:label(boxes[i].el)+' over '+label(boxes[j].el),
                      by:Math.round(Math.min(ox,oy)),
                      text:text(boxes[i].el).slice(0,30)+' / '+text(boxes[j].el).slice(0,30)});
        }
      }
    });

    return {width:innerWidth, height:innerHeight, frames:sections.length,
            findings:out};
  }

  /* The only serious defect this audit has ever found was invisible until the
     deck held real text: with a short placeholder in it every gate tile was
     clean, and with an actual dimension name in it all eight sliced the label
     off at the tile edge. A pack whose prose happens to be short therefore
     proves nothing, and the next engagement's prose will not be short.

     So the audit can lengthen the deck's own labels to the worst case the
     canvas can produce and measure that instead. It edits the live DOM and
     nothing else -- reload to undo. Longest real dimension name, longest real
     discipline, longest plausible owner. */
  function stress(){
    var LONG = {
      name: 'Observability, Tracing and Run-Level Telemetry Retention',
      pill: 'Retrieval-Augmented Generation Grounding',
      owner:'Platform Engineering / Identity and Access Management'
    };
    var n = 0;
    function put(sel, s){
      [].forEach.call(document.querySelectorAll(sel), function(e){
        e.textContent = s; n++; });
    }
    put('.dim .dname', LONG.name);
    put('.gt .gname', LONG.name);
    put('.owner', LONG.owner);
    [].forEach.call(document.querySelectorAll('.pill'), function(e){
      if(!/^(L\d|Open|Closed|AT L\d)$/i.test(text(e))){ e.textContent = LONG.pill; n++; }
    });
    return n;
  }

  function report(){
    settle();
    if(/[?&]audit=stress\b/.test(location.search) || arguments[0] === 'stress') stress();
    var r = audit();
    r.stressed = /[?&]audit=stress\b/.test(location.search) || arguments[0] === 'stress';
    var panel = document.getElementById('auditpanel');
    if(panel) panel.remove();
    panel = document.createElement('div');
    panel.id = 'auditpanel';
    panel.setAttribute('style',
      'position:fixed;left:0;right:0;bottom:0;max-height:46vh;overflow:auto;'+
      'z-index:99999;background:#0B1220;color:#DCE6F5;border-top:3px solid '+
      (r.findings.length ? '#D81F26' : '#2C8C6A')+';padding:.8rem 1rem;'+
      'font:12px/1.45 ui-monospace,Menlo,Consolas,monospace');

    var head = 'VISUAL AUDIT  ' + r.width + 'x' + r.height + '  ' +
      r.frames + ' frames  ' + (r.stressed ? 'STRESSED  ' : '') +
      (r.findings.length ? r.findings.length + ' TO LOOK AT' : 'clean') +
      '\nRepeat at each of: ' + WIDTHS.join(', ') +
      '  -- a clean audit at one width proves nothing about the others.' +
      (r.stressed ? '' :
       '\nThen once more with ?audit=stress, which puts worst-case label ' +
       'lengths in\nand is the only run that would have caught the gate ' +
       'tiles slicing their names.');

    var body = r.findings.map(function(f){
      return f.kind.toUpperCase().padEnd(9) + ' ' + f.frame + '  ' + f.el +
             '  ' + (f.axis||'') + (f.by ? ' by ' + f.by : '') +
             '\n          "' + f.text + '"';
    }).join('\n');

    panel.textContent = head + (body ? '\n\n' + body : '');
    document.body.appendChild(panel);
    /* Also to the console, so it can be copied into the review note. */
    if(window.console) console.log(head + '\n' + body);
    return r;
  }

  window.__audit = report;
  if(/[?&]audit\b/.test(location.search)) addEventListener('load', function(){
    setTimeout(report, 400);   /* let the reveal animations settle */
  });
})();
"""
