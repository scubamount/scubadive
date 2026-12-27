(() => {
  "use strict";

  const root = document.documentElement;

  function $(selector, scope) {
    return (scope || document).querySelector(selector);
  }

  function $all(selector, scope) {
    return Array.from((scope || document).querySelectorAll(selector));
  }

  /* Where an element is on the page. Near both ends the page is held back while it
     comes to rest (see crew.css), and a scene stands still for a while. Neither counts. */
  const held = el => {
    const { translate, transform } = getComputedStyle(el.closest(".sc-start, .sc-stop") || root);
    return (parseFloat(translate.split(" ")[1]) || 0) + new DOMMatrix(transform).m42;
  };
  const topOf = el => el.getBoundingClientRect().top;
  function pageTop(el) {
    const pin = el.closest(".hold-stage, .stands .story-copy");
    return (pin && pin !== el ? topOf(pin.parentElement) + topOf(el) - topOf(pin) : topOf(el)) + window.scrollY - held(el);
  }

  /* The page sets the pace. In a low window and with less motion the scenes unpin. */
  const MOVES = window.matchMedia("(min-height: 620px) and (prefers-reduced-motion: no-preference)");
  const DEEP = window.matchMedia("(min-height: 581px) and (prefers-reduced-motion: no-preference)");
  const share = (v, from = 0, to = 1) => Math.min(1, Math.max(0, (v - from) / (to - from)));

  /* Where a scene is for a place v of the scroll. The scroll rested at from, the scene went
     on by itself to on, and the rest of the way plays the rest of it. */
  const onward = (v, from, on) => v > from ? on + (v - from) * (1 - on) / (1 - from) : v < from ? v * on / from : on;

  /* Ease the illustration, never the page. A file:// preview without the scene module
     follows the scroll directly. */
  const SPEED = 2600;
  let chase = (was, to) => to;
  function follower(moves = []) {
    let at = -1, goal = -1, last = 0, here = false, settled = null;
    /* v says how far the scroll is on its way. It is below 0 until the scene stands still. */
    const follow = (v, way, seen = true) => {
      const now = performance.now(), to = share(v);
      const jump = at < 0 || !seen || Math.abs(to - goal) * way > innerHeight * 0.9;
      here = v * way > innerHeight * -0.15;
      /* Finish only this move. Resting on the first word must not bring the next
         screen closer or move its boundary on the way back. */
      if (jump || !here || (settled && (to < settled[0] || to >= settled[1]))) settled = null;
      const end = settled ? settled[1] : to;
      const reversing = (to - goal) * (end - at) < 0;
      goal = to;
      at = jump || reversing || v >= 1 || !here ? end
        : chase(at, end, Math.min(0.15, last ? (now - last) / 1000 : 0.016), settled ? 0.24 : way / SPEED);
      follow.busy = at !== end;
      last = follow.busy ? now : 0;
      return at;
    };
    /* When the scroll rests in one of the moves of a scene, the scene ends that move, so
       nobody looks at half a number. A link leads to the start of a scene, or a little above
       it, and the first move begins there too. The page itself stays where it is. */
    follow.rest = () => {
      if (here) settled = moves.find(([begin, end]) => goal >= begin && goal < end);
    };
    return follow;
  }

  function onRest(rest) {
    let timer;
    window.addEventListener("scroll", () => { clearTimeout(timer); timer = setTimeout(rest, 150); }, { passive: true });
  }

  /* The height of the window while a phone shows the bars of its browser (100svh). It stays
     the same while they come and go. */
  const ruler = document.createElement("div");
  ruler.style.cssText = "position:absolute;top:0;height:100svh;visibility:hidden";
  document.body.append(ruler);
  const windowHeight = () => ruler.offsetHeight || innerHeight;

  /* What follows the scroll shares one frame: first everybody measures, then everybody
     changes something. Otherwise each change makes the browser lay out the page again for
     the next one that measures. */
  const due = new Map();
  let turn = 0;
  function inFrame(measure, change) {
    due.set(measure, change);
    turn ||= requestAnimationFrame(() => {
      turn = 0;
      const all = [...due];
      due.clear();
      const found = all.map(([measure]) => measure());
      all.forEach(([, change], i) => change(found[i]));
    });
  }

  /* A value that is there already is not written again. */
  const put = (el, name, value) => {
    if (el.style.getPropertyValue(name) !== value) el.style.setProperty(name, value);
  };
  const say = (el, text) => {
    if (el.textContent !== text) el.textContent = text;
  };

  /* The words of the walkthrough while they stand still: their labels, title and text, each as
     left, top, right and bottom. parts is the place in their box, and place() the one on the
     page, which changes with the scroll. */
  let standing = null;

  /* The marker runs over its words, from 0 to 1. */
  const ink = (mark, v) => mark && put(mark, "--sc-ink", `${(v * 100).toFixed(1)}%`);

  /* A cell of a print is a whole number of dots of the screen, or some columns come
     out thicker at 125% and 150%. The style sheet gets the two sizes too. */
  const cellOf = size => {
    const dpr = devicePixelRatio || 1;
    return Math.max(1, Math.round(size * dpr)) / dpr;
  };

  function initCells() {
    const set = () => [2, 3].forEach(size => root.style.setProperty(`--cell-${size}`, `${cellOf(size)}px`));
    set();
    window.addEventListener("resize", set);
  }

  /* Everything that loops can be stopped: surf, light, bubbles, animals,
     snow, thermocline and the bench. The choice is kept for the next visit, and
     a short script in the page head applies it before the first paint. What
     follows the scroll goes on. */

  const resting = () => root.dataset.motion === "paused";

  function rest(paused) {
    if (paused === resting()) return;
    if (paused) root.dataset.motion = "paused";
    else delete root.dataset.motion;
    window.dispatchEvent(new Event("scubadive:motion"));
  }

  function initMotion() {
    const toggle = $("#motion-toggle");
    if (!toggle) return;
    toggle.addEventListener("click", () => {
      rest(!resting());
      try {
        if (resting()) localStorage.setItem("scubadive-motion", "paused");
        else localStorage.removeItem("scubadive-motion");
      } catch {
        /* Storage can be unavailable on file:// or private mode. */
      }
    });
    /* A page that comes back from the history was not loaded again. */
    window.addEventListener("pageshow", event => {
      if (!event.persisted) return;
      try {
        rest(localStorage.getItem("scubadive-motion") === "paused");
      } catch {
        /* See above. */
      }
    });
  }

  /* Tabs */

  function wireTabs(listSelector, panelSelector, onChange) {
    const list = $(listSelector);
    if (!list) return;
    const tabs = $all('[role="tab"]', list);
    const panels = $all(panelSelector);

    let selectedIndex;
    function select(tab, focus, automatic = false) {
      selectedIndex = tabs.indexOf(tab);
      tabs.forEach((t) => {
        const selected = t === tab;
        t.setAttribute("aria-selected", selected ? "true" : "false");
        t.tabIndex = selected ? 0 : -1;
      });
      panels.forEach((p) => {
        p.hidden = p.id !== tab.getAttribute("aria-controls");
        if (!p.hidden) p.setAttribute("aria-labelledby", tab.id);
      });
      if (focus) tab.focus();
      if (onChange) onChange(tab, automatic);
    }

    tabs.forEach((tab, index) => {
      tab.addEventListener("click", () => select(tab, false));
      tab.addEventListener("keydown", (event) => {
        let nextIndex = null;
        if (event.key === "ArrowRight") nextIndex = (index + 1) % tabs.length;
        if (event.key === "ArrowLeft") nextIndex = (index - 1 + tabs.length) % tabs.length;
        if (event.key === "Home") nextIndex = 0;
        if (event.key === "End") nextIndex = tabs.length - 1;
        if (nextIndex !== null) {
          event.preventDefault();
          select(tabs[nextIndex], true);
        }
      });
    });

    const initiallySelected = tabs.find((t) => t.getAttribute("aria-selected") === "true") || tabs[0];
    if (initiallySelected) select(initiallySelected, false);
    return () => select(tabs[(selectedIndex + 1) % tabs.length], false, true);
  }

  /* Copy buttons */

  function initCopyButtons() {
    $all(".copy-btn").forEach((btn) => {
      const target = document.getElementById(btn.getAttribute("data-copy"));
      if (!target) return;
      const original = btn.textContent;
      let timer = null;

      async function copy(text) {
        if (navigator.clipboard && window.isSecureContext) {
          await navigator.clipboard.writeText(text);
          return;
        }
        const area = document.createElement("textarea");
        area.value = text;
        area.setAttribute("readonly", "");
        area.style.position = "fixed";
        area.style.opacity = "0";
        document.body.appendChild(area);
        area.select();
        try {
          if (!document.execCommand("copy")) throw new Error("Copy unavailable");
        } finally {
          area.remove();
        }
      }

      btn.addEventListener("click", async () => {
        try {
          await copy(target.textContent);
          btn.textContent = "Copied";
          btn.classList.add("is-copied");
        } catch {
          const range = document.createRange();
          range.selectNodeContents(target);
          const selection = window.getSelection();
          selection.removeAllRanges();
          selection.addRange(range);
          btn.textContent = "Copy manually";
        }
        window.clearTimeout(timer);
        timer = window.setTimeout(() => {
          btn.textContent = original;
          btn.classList.remove("is-copied");
        }, 1600);
      });
    });
  }

  function initBench() {
    const data = $("#bench-data");
    if (!data) return;
    const { scenarios } = JSON.parse(data.textContent);
    const tape = $("#bench-tape");
    const play = $("#bench-play");
    const viewport = $("#demo-viewport");
    const cursor = $(".demo-cursor", viewport);
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    const status = $(".step-info");
    const bench = $("#bench");
    const arrow = $("path", cursor);
    const advance = $("#bench-step");
    let scenario, index, timer, submenu, approach;
    let playing = false;
    let visible = true;
    /* Pause motion stopped the player, so Play motion starts it again. */
    let waiting = false;

    function setPlaying(value) {
      playing = value;
      waiting = false;
      play.textContent = value ? "Pause" : "Play";
      status.setAttribute("aria-live", value ? "off" : "polite");
      schedule();
    }

    function point([x, y]) {
      cursor.style.transform = `translate(${x}px, ${y}px)`;
    }

    function press() {
      arrow.animate(
        [{ transform: "scale(1)" }, { transform: "scale(.72)" }, { transform: "scale(1)" }],
        { duration: 210, easing: "ease-out" }
      );
    }

    function show(next) {
      window.clearTimeout(submenu);
      index = next;
      const step = scenario.steps[index];
      const last = index === scenario.steps.length - 1;
      const view = step?.view || "editor";
      viewport.dataset.view = view;
      if (step) {
        point(step.pointer);
        if (playing && !reduced.matches && !resting()) {
          if (step.actions[0].command.startsWith("click ")) press();
          if (view === "pdf") {
            viewport.dataset.view = "formats";
            submenu = window.setTimeout(() => {
              press();
              viewport.dataset.view = view;
            }, 720);
          }
        }
      }
      $("#bench-command").textContent = step ? step.actions.map(a => a.command).join(" · ") : "Ready";
      $("#bench-counter").textContent = `Step ${index + 1} of ${scenario.steps.length}`;
      $("#bench-result").textContent = step?.result || "Press Play to start the walkthrough.";
      status.classList.toggle("outcome", last);
      advance.textContent = last ? "Next demo" : "Next step";
      if (last) {
        const following = scenarios[(scenarios.indexOf(scenario) + 1) % scenarios.length];
        advance.setAttribute("aria-label", `Next demo: ${following.title}`);
      } else {
        advance.removeAttribute("aria-label");
      }
      $all("button", tape).forEach((button, i) => {
        button.classList.toggle("past", i < index);
        button.setAttribute("aria-current", i === index ? "step" : "false");
      });
      const progress = (index + 1) / scenario.steps.length;
      viewport.style.setProperty("--progress", progress);
    }

    function schedule() {
      window.clearTimeout(timer);
      window.clearTimeout(approach);
      if (!playing || document.hidden || !visible) {
        window.clearTimeout(submenu);
        if (scenario?.steps[index]) point(scenario.steps[index].pointer);
        if (viewport.dataset.view === "formats") viewport.dataset.view = "pdf";
        return;
      }
      const last = index === scenario.steps.length - 1;
      // Arrive while the target is still on screen. Export opens the PDF submenu.
      const nextAction = scenario.steps[index + 1]?.actions[0].command;
      if (nextAction?.startsWith("click ") && !reduced.matches && !resting()) {
        approach = window.setTimeout(() => point(nextAction.slice(6).split(",")), 1920);
      }
      timer = window.setTimeout(() => {
        if (last) nextScenario();
        else show(index + 1);
        schedule();
      }, last ? 3200 : 2400);
    }

    const nextScenario = wireTabs(".scenario-tabs", ".scenario-panel", (tab, automatic) => {
      if (!automatic) setPlaying(false);
      scenario = scenarios.find(s => s.id === tab.dataset.scenario);
      $("#request").textContent = scenario.prompt;
      tape.replaceChildren();
      scenario.steps.forEach((step, i) => {
        const li = document.createElement("li");
        const button = document.createElement("button");
        button.type = "button";
        button.textContent = i + 1;
        button.setAttribute("aria-label", `Step ${i + 1}: ${step.result}`);
        button.title = step.result;
        button.addEventListener("click", () => { setPlaying(false); show(i); });
        li.append(button);
        tape.append(li);
      });
      show(0);
    });
    advance.addEventListener("click", () => {
      setPlaying(false);
      if (index === scenario.steps.length - 1) nextScenario();
      else show(index + 1);
    });
    $("#bench-reset").addEventListener("click", () => { setPlaying(false); show(-1); });
    play.addEventListener("click", () => {
      if (!playing && (index < 0 || index === scenario.steps.length - 1)) show(0);
      setPlaying(!playing);
    });
    bench.addEventListener("focusin", event => {
      if (event.target.closest(".scenario-tabs, .tape")) setPlaying(false);
    });
    reduced.addEventListener("change", () => {
      if (reduced.matches) setPlaying(false);
    });
    document.addEventListener("visibilitychange", schedule);
    new IntersectionObserver(([entry]) => {
      if (visible === entry.isIntersecting) return;
      visible = entry.isIntersecting;
      schedule();
    }).observe(bench);
    window.addEventListener("scubadive:motion", () => {
      if (!resting()) {
        if (waiting) setPlaying(true);
      } else if (playing) {
        setPlaying(false);
        waiting = true;
      }
    });
    setPlaying(!reduced.matches && !resting());
    waiting = !reduced.matches && resting();
  }

  function initWalkthrough() {
    const story = $("#walkthrough");
    if (!story) return;
    /* A browser goes to where a target is drawn. The story is held back while the page
       is at its start, so its link counts that in. */
    $all('a[href="#walkthrough"]').forEach(link => link.addEventListener("click", event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      if (location.hash !== link.hash) history.pushState(null, "", link.hash);
      window.scrollTo({ top: pageTop(story) });
      story.focus({ preventScroll: true });
    }));
    /* The same for a page that is opened with this link. */
    if (location.hash === "#walkthrough" && performance.getEntriesByType("navigation")[0]?.type === "navigate") {
      window.addEventListener("load", () => document.fonts.ready.then(() => window.scrollTo({ top: pageTop(story), behavior: "instant" })));
    }
    const beats = $all(".story-beat", story), grid = $(".story-grid", story), copy = $(".story-copy", story);
    const viewport = $(".viewport", story), rings = $(".stage-art", story);
    const cursor = $(".demo-cursor", viewport);
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    /* Where each step begins on the way. The last one shows the result for the rest of it. */
    const STARTS = [0, 0.22, 0.44, 0.66], follow = follower(STARTS.map(start => [start, start + 0.09]));
    const desktop = $(".desktop", viewport), arrow = $("path", cursor);
    /* Pan in percentages of the desktop; pointer positions are in its SVG coordinates.
       Share one clock, so a reversal never leaves the cursor chasing a departed dialog. */
    const shots = [[0, 0, 1], [19, 6, 1.43], [2, 0, 1.22], [2, -5, 1.39], [-7, -4, 1.24]];
    const points = beats.map(({ dataset }) => [+dataset.x, +dataset.y]);
    function frame(step, progress) {
      const t = progress * progress * (3 - 2 * progress);
      const mix = (a, b) => a + (b - a) * t;
      const a = shots[step], b = shots[step + 1];
      put(desktop, "transform", `translate(${mix(a[0], b[0])}%, ${mix(a[1], b[1])}%) scale(${mix(a[2], b[2])})`);
      const start = points[Math.max(0, step - 1)], end = points[step];
      put(cursor, "transform", `translate(${mix(start[0], end[0])}px, ${mix(start[1], end[1])}px)`);
    }
    /* The first beat is active in the markup. It must not slide in while the
       gauge measures where its depth tag stands. */
    let current = beats[0], stands = false;

    function show(beat) {
      if (beat === current) return;
      current.removeAttribute("data-active");
      current = beat;
      beat.setAttribute("data-active", "");
      viewport.dataset.view = beat.dataset.view;
    }

    /* The words stand still beside the editor and change in place, and at the end First
       dive comes up over them. In a low window and with less motion they scroll past it. */
    function stand() {
      stands = MOVES.matches;
      story.classList.toggle("stands", stands);
      if (!stands) {
        desktop.style.removeProperty("transform");
        arrow.style.removeProperty("transform");
      }
      beats.forEach(beat => ink($(".sc-mark", beat), 1));
      standing = null;
      if (stands) {
        /* What the words and the editor cover: the light goes out there, and the animals
           swim above and below. */
        const box = els => els.flatMap(el => lines(el, copy)).reduce((a, r) => [Math.min(a[0], r.left), Math.min(a[1], r.top), Math.max(a[2], r.right), Math.max(a[3], r.bottom)], [Infinity, Infinity, 0, 0]);
        const parts = [".depth-tag, .folio", "h3", "p:not(.depth-tag)"].map(part => box(beats.flatMap(beat => $all(part, beat))));
        const figure = $(".story-stage", story), wide = getComputedStyle($(".story-pin", story)).display === "contents";
        const top = wide ? parseFloat(getComputedStyle(figure).top) : 0;
        story.style.setProperty("--above", `${Math.round(Math.min(parts[0][1], wide ? top : Infinity))}px`);
        story.style.setProperty("--below", `${Math.round(Math.max(parts[2][3], wide ? top + figure.offsetHeight : 0))}px`);
        standing = {
          parts,
          seen: () => topOf(grid) < innerHeight && grid.getBoundingClientRect().bottom > 0,
          place() {
            const at = copy.getBoundingClientRect(), y = at.top + scrollY - held(story);
            return parts.map(([left, top, right, bottom]) => [at.left + left, y + top, at.left + right, y + bottom]);
          },
        };
      }
      window.dispatchEvent(new Event("scubadive:layout"));
    }

    function measure() {
      const bounds = story.getBoundingClientRect();
      if (bounds.top > innerHeight || bounds.bottom < 0) return null;
      const line = innerHeight * (matchMedia("(max-width: 799px)").matches ? 0.77 : 0.5);
      return {
        bounds, high: copy.offsetHeight, long: grid.offsetHeight,
        beat: stands ? null : beats.find(item => item.getBoundingClientRect().bottom > line) || beats.at(-1),
      };
    }

    function draw(found) {
      if (!found) return;
      const { bounds, high, long, beat } = found;
      if (stands) {
        const way = long - high * 2, p = follow(-bounds.top / way, way);
        const step = STARTS.findLastIndex(start => start <= p);
        const progress = step ? share(p - STARTS[step], 0, 0.09) : share(bounds.top, high * 0.42, 0);
        /* Keep Save under the pointer until the press lands, then open Documents. */
        const folder = beats[step].dataset.view === "documents";
        const pressing = folder && progress < 0.2;
        const active = pressing ? step - 1 : step;
        show(beats[active]);
        frame(step, folder ? share(progress, 0.2, 1) : progress);
        put(arrow, "transform", pressing ? `scale(${1 - 0.28 * Math.sin(progress * Math.PI / 0.2)})` : "none");
        ink($(".sc-mark", current), share(p, STARTS[active] + 0.03, STARTS[active] + 0.09));
        if (follow.busy) update();
      } else {
        show(beat);
        put(cursor, "transform", `translate(${beat.dataset.x}px, ${beat.dataset.y}px)`);
      }
      const travel = Math.max(1, bounds.height - (stands ? 2 * high : innerHeight));
      const drift = reduced.matches ? 0 : (share(-bounds.top / travel) - 0.5) * 110;
      put(rings, "--drift", `${drift}px`);
      put(viewport, "--drift", `${drift * -0.16}px`);
    }

    function update() {
      inFrame(measure, draw);
    }
    function settle() {
      stand();
      update();
    }
    let resizeFrame = null;
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", () => { resizeFrame ||= requestAnimationFrame(() => { resizeFrame = null; settle(); }); });
    MOVES.addEventListener("change", settle);
    document.fonts.ready.then(settle);
    onRest(() => { follow.rest(); update(); });
    window.addEventListener("beforeprint", () => show(beats.at(-1)));
    window.addEventListener("afterprint", update);
    stand();
    draw(measure());
  }

  /* Depth gauge: reads the depth of the section at the middle of the viewport
     and interpolates toward the next one. Like a real dive computer, it shows
     pressure in atmospheres and warns when you ascend too fast (scroll up
     quickly). Purely decorative. */

  /* The gauge reads the same depths as the tags. Each zone's depth tag is an
     anchor; between two anchors the depth is interpolated, so the readout
     shows a tag's own depth as that tag passes the reading line. Crossing into
     a new zone shows its name beside the gauge for a moment. */

  function zoneName(zone) {
    const label = $(".depth-tag span:last-child", zone);
    if (!label) return "";
    return label.textContent.split("/")[0].trim();
  }

  function initDepthGauge() {
    const gauge = $(".depth-gauge");
    const zones = $all("[data-depth]");
    if (!gauge || !zones.length) return;
    const readout = $("output", gauge);
    const ata = $(".gauge-ata", gauge), marker = $(".marker", gauge);
    const deepest = Math.max(...zones.map(z => Number(z.dataset.depth)));
    const sign = document.createElement("span");
    sign.className = "gauge-zone";
    gauge.append(sign);
    let alarm, signTimer, anchors = [];
    let last = { depth: 0, time: performance.now() };
    let shown = null;

    function locate() {
      anchors = zones
        .map(zone => {
          const mark = $(".depth-tag", zone) || zone;
          return {
            zone,
            depth: Number(zone.dataset.depth),
            y: pageTop(mark),
          };
        })
        .sort((a, b) => a.y - b.y);
    }

    function measure() {
      const line = window.scrollY + innerHeight * 0.32;
      if (window.scrollY <= 1) return { depth: anchors[0].depth, at: anchors[0] };
      if (window.scrollY + innerHeight >= document.documentElement.scrollHeight - 2) {
        return { depth: deepest, at: anchors[anchors.length - 1] };
      }
      let at = anchors[0];
      let depth = at.depth;
      for (let i = 0; i < anchors.length; i += 1) {
        const here = anchors[i];
        if (line < here.y) break;
        at = here;
        const next = anchors[i + 1];
        depth = next
          ? here.depth + (next.depth - here.depth) * Math.min(1, (line - here.y) / Math.max(1, next.y - here.y))
          : here.depth;
      }
      return { depth, at };
    }

    function announce(at) {
      if (shown === at.zone) return;
      const first = shown === null;
      shown = at.zone;
      if (first) return;
      const name = zoneName(at.zone);
      sign.textContent = name ? `${String(at.depth).padStart(2, "0")} m · ${name}` : `${String(at.depth).padStart(2, "0")} m`;
      gauge.classList.remove("is-new-zone");
      void gauge.offsetWidth;
      gauge.classList.add("is-new-zone");
      window.clearTimeout(signTimer);
      signTimer = window.setTimeout(() => gauge.classList.remove("is-new-zone"), 2600);
    }

    function draw({ depth, at }) {
      const now = performance.now();
      const seconds = Math.max(0.016, (now - last.time) / 1000);
      const ascent = (last.depth - depth) / seconds;
      last = { depth, time: now };
      if (ascent > 30 && depth > 2) {
        gauge.classList.add("is-fast");
        window.clearTimeout(alarm);
        alarm = window.setTimeout(() => gauge.classList.remove("is-fast"), 1400);
      }
      put(marker, "--dive", (depth / deepest).toFixed(4));
      say(readout, `${String(Math.round(depth)).padStart(2, "0")} m`);
      if (ata) say(ata, `${(1 + depth / 10).toFixed(1)} ata`);
      announce(at);
    }

    function update() {
      inFrame(measure, draw);
    }
    function relocate() {
      locate();
      update();
    }
    locate();
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", relocate);
    window.addEventListener("load", relocate);
    window.addEventListener("scubadive:layout", relocate);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(relocate);
    draw(measure());
  }

  /* Sonar: when a section comes into view, its depth tag pings, its rule
     draws in and its depth counts up from the zone above. */

  function countUp(value, from, to) {
    const start = performance.now();
    const length = 700;
    function step(now) {
      const t = Math.min(1, (now - start) / length);
      const eased = 1 - Math.pow(1 - t, 3);
      value.textContent = `${String(Math.round(from + (to - from) * eased)).padStart(2, "0")} m`;
      if (t < 1) requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  }

  function initSonar() {
    const zones = $all("[data-depth]");
    if (!zones.length || !("IntersectionObserver" in window)) return;
    const still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const order = zones
      .map(zone => Number(zone.dataset.depth))
      .sort((a, b) => a - b);
    root.classList.add("has-sonar");
    const observer = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (!entry.isIntersecting) return;
        const zone = entry.target;
        zone.classList.add("is-sounded");
        observer.unobserve(zone);
        const value = $(".depth-tag .depth-value", zone);
        const depth = Number(zone.dataset.depth);
        const above = order.filter(d => d < depth).pop();
        if (value && !still && above !== undefined) countUp(value, above, depth);
      });
    }, { rootMargin: "0px 0px -30% 0px" });
    zones.forEach(zone => observer.observe(zone));
  }

  /* Bubbles rise through all zones, fewer as the water gets deeper. Each one is a
     printed ring that rises and sways by whole cells. Skipped when reduced motion is
     requested. */

  function initBubbles() {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const counts = { 0: 11, 5: 7, 10: 6, 18: 5, 25: 4, 32: 3, 40: 2 };
    const random = dice(7);
    const layers = $all("[data-depth]").map(zone => {
      const count = counts[zone.dataset.depth] ?? 3;
      const layer = document.createElement("div");
      layer.className = "bubbles";
      layer.setAttribute("aria-hidden", "true");
      for (let i = 0; i < count; i += 1) {
        const bubble = document.createElement("span");
        const size = 4 + random() * 12;
        bubble.style.setProperty("--x", `${(random() * 96 + 2).toFixed(1)}%`);
        /* The rings have 3 to 8 cells. */
        bubble.style.setProperty("--ring", Math.max(0, Math.round(size / 2) - 3));
        bubble.style.setProperty("--d", `${(9 + random() * 10 + (16 - size) * 0.4).toFixed(1)}s`);
        bubble.style.setProperty("--delay", `${(-random() * 18).toFixed(1)}s`);
        const sway = Math.round(3 + random() * 7);
        bubble.style.setProperty("--sway", sway);
        bubble.style.setProperty("--sways", 2 * sway + 1);
        layer.append(bubble);
      }
      zone.prepend(layer);
      return layer;
    });
    const measure = () => layers.forEach(layer => layer.style.setProperty("--steps", Math.ceil(layer.parentElement.offsetHeight / cellOf(2)) + 8));
    measure();
    ["resize", "load", "scubadive:layout"].forEach(event => window.addEventListener(event, measure));
    pauseOutOfView(layers);
  }

  /* Sea life changes with depth: a school of small fish at the surface, reef fish
     in the shallows, a turtle and a mid-water school further down, a manta, then
     jellyfish, lanternfish and an anglerfish in the dark. Each one is a print, a
     strip of pictures that shows one beat of its tail, its wings or its bell
     (tools/prints.js). It moves by whole cells, so its dots stay on the grid. Each
     one keeps to open water, where no words run, so it is always whole, or behind
     a part that you can see. Skipped when reduced motion is requested; layers
     pause while out of view. */

  /* Per zone: what lives there. school = fish swimming as one group, in the sizes
     that kind lists. from = where a swimmer is when its zone first comes into view,
     as a share of the width of the window. up = how far a jellyfish has risen. sun =
     this school crosses the sun, and there it prints ink. The style sheet gives each
     swimmer its lane, in this order: --lane-1, --lane-2 and so on. */
  const SEA = {
    0: [
      { kind: ["minnow-l", "minnow-l", "minnow-m"], school: 12, from: 0.05, sun: true },
      { kind: ["minnow-m"], school: 7, from: 0.3, left: true },
      { kind: ["minnow-s"], school: 5, from: 0.7, far: true },
    ],
    5: [
      { kind: ["clown"], from: 0.2 },
      { kind: ["reef"], from: 0.66, left: true },
      { kind: ["tang"], from: 0.08 },
      { kind: ["tang-s"], from: 0.4, left: true, far: true },
      { kind: ["minnow-m", "minnow-s"], school: 8, from: 0.24 },
    ],
    10: [
      { kind: ["turtle"], from: 0.16, slow: true },
      { kind: ["minnow-d"], school: 9, from: 0.55, left: true, far: true },
    ],
    18: [
      { kind: ["minnow-l", "minnow-m"], school: 14, from: 0.6, left: true },
      { kind: ["ray"], from: 0.3, slow: true },
    ],
    25: [
      { kind: ["jelly-l"], up: 0.8 },
      { kind: ["jelly"], up: 0.62 },
      { kind: ["jelly-s"], up: 0.42 },
      { kind: ["lantern"], school: 6, from: 0.08 },
    ],
    32: [
      { kind: ["lantern"], school: 7, from: 0.58, left: true },
      { kind: ["lantern"], school: 4, from: 0.2, far: true },
      { kind: ["jelly"], up: 0.6 },
    ],
    40: [
      { kind: ["angler"], from: 0.24, slow: true },
      { kind: ["lantern"], school: 5, from: 0.62, left: true },
      { kind: ["lantern"], school: 3, from: 0.6, far: true },
    ],
  };

  /* The same numbers on every visit. */
  function dice(seed) {
    return () => {
      seed = (seed * 16807) % 2147483647;
      return (seed - 1) / 2147483646;
    };
  }

  /* Where each fish of a school swims, in lengths of a fish: a long and flat
     stream. Two fish keep a good length between them, or half of one above, so
     their outlines never cross. A stream that is too full gets longer. */
  function stream(count, roll) {
    const high = Math.min(1.5, 0.5 + count * 0.085);
    for (let long = 1 + count * 0.4; ; long *= 1.05) {
      const places = [];
      for (let tries = 0; places.length < count && tries < 300; tries += 1) {
        const x = roll() * long, y = (roll() - 0.5) * high;
        const inside = ((x / long - 0.5) * 2) ** 2 + ((y / high) * 2) ** 2 < 1.3;
        if (inside && places.every(([a, b]) => Math.abs(a - x) > 1.24 || Math.abs(b - y) > 0.54)) places.push([x, y]);
      }
      if (places.length === count) return places;
    }
  }

  function initSeaLife() {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const random = dice(41), roll = dice(1291);
    const layers = [], movers = [];
    $all("[data-depth]").forEach(zone => {
      const plan = SEA[zone.dataset.depth];
      if (!plan) return;
      const layer = document.createElement("div");
      layer.className = "sealife";
      layer.setAttribute("aria-hidden", "true");
      let lane = 0;
      plan.forEach(item => {
        const jelly = item.up !== undefined;
        const pace = jelly ? 38 : (item.slow ? 70 : item.school ? 44 : 52) * (item.far ? 1.5 : 1);
        const time = pace + random() * 18;
        const animal = document.createElement("span");
        const picture = () => `<i class="critter ${item.kind[Math.floor(random() * item.kind.length)]}" style="--start:${(-random() * 4).toFixed(2)}s"></i>`;
        animal.style.setProperty("--d", `${time.toFixed(1)}s`);
        if (jelly) {
          animal.className = "drifter";
          animal.innerHTML = picture();
        } else {
          animal.className = `swimmer${item.left ? " to-left" : ""}${item.far ? " far" : ""}`;
          animal.style.setProperty("--y", `var(--lane-${lane += 1})`);
          /* A school bobs as one wave from its head to its tail, so neighbours
             keep their distance. */
          const bob = (2.4 + random() * 1.8).toFixed(2), phase = random() * 3;
          animal.innerHTML = (item.school ? stream(item.school, roll) : [[0, 0]])
            .map(([x, y]) => `<span class="fish" style="--dx:${x.toFixed(2)};--dy:${y.toFixed(2)};--bob:${bob}s;--lag:${(-phase - x * 0.24).toFixed(2)}s">${picture()}</span>`).join("");
        }
        layer.append(animal);
        const mover = { animal, item, time, zone, jelly };
        if (!jelly) {
          /* A zone is much higher than the window. This stands still in the lane of a swimmer,
             as high as its school, and says whether anybody can see the lane. */
          mover.lane = document.createElement("b");
          mover.lane.className = "lane";
          mover.lane.style.setProperty("--y", `var(--lane-${lane})`);
          layer.append(mover.lane);
        }
        movers.push(mover);
        /* The same school once more, in ink, in a window that has the outline of the
           sun (see initSun). Both copies start and rest together. */
        if (item.sun && $(".sun")) {
          mover.shade = animal.cloneNode(true);
          const shade = layer.cloneNode(false), outline = document.createElement("div");
          shade.classList.add("on-sun");
          outline.append(mover.shade);
          shade.append(outline);
          zone.append(shade);
          layers.push(shade);
        }
      });
      const print = $(":scope > .rays > canvas", zone);
      if (print) print.parentElement.after(layer);
      else zone.prepend(layer);
      layers.push(layer);
    });

    /* Each path has a whole number of steps of one cell. A swimmer comes from
       outside the window and leaves on the other side. */
    function tune() {
      /* A browser can run this before the style sheet is there. */
      if (!movers.length || !movers[0].animal.querySelector(".critter").offsetWidth) return false;
      movers.forEach(({ animal, shade, item, time, zone, jelly }) => {
        const pictures = $all(".critter", animal), cell = parseFloat(getComputedStyle(pictures[0]).getPropertyValue("--cell"));
        let done = item.up, way;
        if (jelly) {
          way = parseFloat(getComputedStyle(animal, "::before").height) || 1;
        } else {
          const whole = length => Math.ceil(length / cell) * cell, wide = zone.clientWidth;
          animal.style.setProperty("--fish", `${Math.max(...pictures.map(el => el.offsetWidth))}px`);
          const long = Math.max(...pictures.map(el => el.parentElement.offsetLeft + el.offsetWidth));
          const off = whole(Math.max(240, long + 20)), out = whole(wide + 40);
          way = off + out;
          animal.style.setProperty("--off", `${off}px`);
          animal.style.setProperty("--out", `${out}px`);
          done = (item.left ? out - item.from * wide : item.from * wide + off) / way;
        }
        animal.style.setProperty("--steps", Math.max(1, Math.round(way / cell)));
        if (!animal.style.getPropertyValue("--delay")) animal.style.setProperty("--delay", `${(-done * time).toFixed(1)}s`);
        if (shade) shade.style.cssText = animal.style.cssText;
      });
      /* They start when their way is known. */
      layers.forEach(layer => layer.classList.add("is-ready"));
      return true;
    }
    if (!tune()) window.addEventListener("load", tune);
    let frame = 0;
    window.addEventListener("resize", () => { frame ||= requestAnimationFrame(() => { frame = 0; tune(); }); });
    pauseOutOfView(layers);
    const lanes = movers.filter(mover => mover.lane);
    pauseOutOfView(lanes.map(mover => mover.lane), at => {
      const { animal, shade } = lanes.find(mover => mover.lane === at);
      return shade ? [animal, shade] : [animal];
    });
  }

  /* The light: one fan of shafts from a sun above the top-left corner, in
     page coordinates. Every zone above the inside section draws its own slice
     of the same fan, so the shafts line up across section edges. A shaft is a
     flat plate with hard edges. It is whole at the surface. On the way down it
     frays into long blades, then into needles, then into the last glints, and
     the pieces get dimmer in steps. One narrow shaft is Flame. The rays stay
     (still) when reduced motion is requested. */

  /* tone: how much white lies over the canvas. shafts: the direction in degrees
     from straight up, and half of the width in degrees. A narrow window sees
     only the steep end of the fan, so it gets the extra steep ones too. */
  const FAN = {
    soft: { tone: 0.044, shafts: [[112, 2.3], [127, 1.8], [141, 2.5], [156, 2], [170, 2.2]], steep: [[176.3, 1.2], [178.8, 0.7]] },
    main: { tone: 0.076, shafts: [[105.8, 0.8], [115, 0.5], [123, 1], [132.8, 0.4], [139.5, 0.8], [148, 0.5], [153.8, 0.85], [161.2, 0.4], [166.2, 0.65], [171.2, 0.4], [175.5, 0.5]], steep: [[173.4, 0.4], [177.2, 0.35]] },
    fine: { tone: 0.104, shafts: [[110, 0.22], [119.8, 0.18], [128.5, 0.3], [137.8, 0.15], [144.8, 0.26], [151.8, 0.15], [157.8, 0.26], [163.8, 0.15], [168.5, 0.22], [173.2, 0.15], [177.8, 0.15]], steep: [] },
  };

  /* What is left of the light between two depths: the width of a piece, then
     its length, the gap below it, the share of pieces that remain and their
     share of the tone, each from the top of the zone to its bottom. */
  const BREAKUP = [
    { wide: 58, long: [1300, 620], gap: [40, 200], left: [1, 0.8], dim: [1, 0.8] },
    { wide: 30, long: [420, 200], gap: [120, 260], left: [0.72, 0.42], dim: [0.8, 0.6] },
    { wide: 14, long: [120, 44], gap: [150, 360], left: [0.5, 0.14], dim: [0.6, 0.5] },
  ];

  function noise(...keys) {
    let h = 2166136261;
    keys.forEach(key => { h = Math.imul(h ^ (key + 131), 16777619); h ^= h >>> 13; });
    h = Math.imul(h ^ (h >>> 16), 2246822507);
    return ((h ^ (h >>> 13)) >>> 0) / 4294967296;
  }

  /* Where a shaft stands at a height of the page. */
  const across = (sun, angle, y) => sun.x + (y - sun.y) * Math.tan(((180 - angle) * Math.PI) / 180);

  /* One shaft as pieces, in page pixels: { from, to } are its edges as angles,
     { top, bottom } its ends, tip the angle of its points, joined says that it
     carries on from the shaft above, so its top is not a point. The
     thermocline covers the first part of its zone, so the light goes on below
     it. A narrow window sees few shafts, so they break into finer pieces. */
  function breakShaft(id, angle, half, sun, edges, cline) {
    const grain = Math.max(0.4, Math.min(1, innerWidth / 1280));
    const width = (from, to, y) => across(sun, from, y) - across(sun, to, y);
    const pieces = [{ from: angle - half, to: angle + half, top: sun.y + 40, bottom: edges[0], whole: true, dim: 1 }];
    BREAKUP.forEach((zone, band) => {
      const top = edges[band] + (band === 1 ? cline : 0), bottom = edges[band + 1];
      /* The needles of 10 m may reach into the next zone. The blades end at the
         thermocline, and the glints where the dark begins. */
      const end = band === 1 ? Infinity : bottom;
      const count = Math.max(1, Math.min(48, Math.round(width(angle - half, angle + half, (top + bottom) / 2) / (zone.wide * grain))));
      const edge = i => (i % count ? i + (noise(id, band, i, 5) - 0.5) * 0.8 : i) / count;
      for (let i = 0; i < count; i += 1) {
        const from = angle - half + 2 * half * edge(i), to = angle - half + 2 * half * edge(i + 1);
        let y = band ? top + noise(id, band, i, 0) * zone.long[0] : top;
        for (let n = 1; y < bottom - 20; n += 1) {
          const t = (y - top) / (bottom - top), at = ([a, b]) => a + (b - a) * t;
          const long = Math.min(at(zone.long) * (0.45 + noise(id, band, i, n) * 1.1), end - y);
          if (noise(id, band, i, n, 7) < at(zone.left)) {
            const joined = !band && n === 1, tip = from + (to - from) * (0.3 + noise(id, band, i, n, 9) * 0.4);
            /* A loose piece stays at least 15 times as long as it is wide. */
            const slim = joined ? 1 : Math.min(1, long / 15 / width(from, to, y + long / 3));
            pieces.push({ from: tip + (from - tip) * slim, to: tip + (to - tip) * slim, tip, top: y, bottom: y + long, joined, dim: Math.round(at(zone.dim) * 10) / 10, luck: noise(id, band, i, n, 13) });
          }
          y += long + at(zone.gap) * (0.4 + noise(id, band, i, n, 3) * 1.2);
        }
      }
    });
    return pieces;
  }

  /* The light as a print: ordered dots in cells of 3 px, or 2 px on a phone, that
     stand still while the shafts swing. First the shafts go into a picture of
     tones with one value for each cell. Then each cell compares its tone with its
     own threshold: white, or nothing. Behind words a dot is carbon. One hidden
     WebGL canvas draws it for all zones. */

  const SHAFTS = `#version 300 es
in vec2 spot, kind; uniform vec2 sun, view; uniform vec3 turn, level; uniform float top, cell; out vec2 tone;
void main(){
  // Sets 0 to 2 are pale. 3 is the Flame line that hangs straight down. Its first piece stands still, the loose ones sway by whole cells.
  int set=int(kind.y); vec2 p=spot;
  if(set==3){ tone=vec2(0,1); if(kind.x>0.) p.x+=cell*floor(.5+2.4*sin(kind.x+turn.y*75.)); }
  else { float c=cos(turn[set]), n=sin(turn[set]); p=sun+mat2(c,n,-n,c)*(spot-sun); tone=vec2(kind.x*level[set],0); }
  vec2 v=(p-vec2(0,top*cell))/(view*cell)*2.-1.; gl_Position=vec4(v.x,-v.y,0,1);
}`;
  const TONE = `#version 300 es
precision highp float; in vec2 tone; out vec4 o; void main(){ o=vec4(tone,0,0); }`;
  const WHOLE = `#version 300 es
void main(){ vec2 v=vec2((gl_VertexID<<1)&2,gl_VertexID&2); gl_Position=vec4(v*2.-1.,0,1); }`;
  const DOTS = `#version 300 es
precision highp float;
uniform sampler2D tones, words; uniform vec2 view, page; uniform vec4 label, title, text; uniform float top, cell, water, time; out vec4 o;
float near(vec2 p, vec4 r){ return 1.-smoothstep(6.,40.,length(max(max(r.xy-p,p-r.zw),0.))); }
float bayer(ivec2 p){ ivec2 q=p&7; int x=q.x^q.y, y=q.y, v=((x&1)<<5)|((y&1)<<4)|(((x>>1)&1)<<3)|(((y>>1)&1)<<2)|(((x>>2)&1)<<1)|((y>>2)&1); return (float(v)+.5)/64.; }
void main(){
  ivec2 c=ivec2(gl_FragCoord.xy), g=ivec2(c.x,int(top)+int(view.y)-1-c.y); vec2 p=(vec2(g)+.5)*cell, t=texelFetch(tones,c,0).rg; vec3 w=texture(words,p/page).rgb;
  // The words of the walkthrough stand still, so the page moves behind them.
  float small=max(near(p,label),near(p,text)); w.r=max(w.r,small); w.g=max(w.g,max(small,near(p,title)));
  if(t.g>.5&&w.b<.5){ o=vec4(1.,.4706,.2235,1.); return; }
  // The underside of the surface: lenses of light on a plane that recedes to the horizon.
  float d=p.y-water, k=1./(.5+d/110.), u=(p.x-page.x*.5)/150.*k, v=7.*k;
  float lens=sin(u*1.1+1.6*sin(v*.9+time*.5)+time*.3)*sin(v*1.7-time*.8+1.2*sin(u*.5));
  // Where shafts cross, their tones add up, but never to plain white.
  float l=min(t.r,.7)+.08*(1.-smoothstep(0.,420.,d))+.45*smoothstep(.4,.95,lens)*(1.-smoothstep(60.,170.,d));
  o=l*(1.-w.r)<=bayer(g)?vec4(0):vec4(w.g>.4?vec3(.2275,.2549,.2784):vec3(1),1);
}`;

  /* The printer of the light, if there is one. The sun and the crew ask it about the
     graphics card. */
  let light = null;

  /* Returns null where WebGL 2 is missing. The page never waits for the two programs: until
     they are built nothing is drawn, and then ready() is called. Where one cannot be built,
     failed() is. */
  function lightPrinter({ again, ready, failed }) {
    const canvas = document.createElement("canvas");
    const gl = canvas.getContext("webgl2", { alpha: true, premultipliedAlpha: false, antialias: false, preserveDrawingBuffer: true });
    if (!gl) return null;
    const shader = (type, source) => {
      const s = gl.createShader(type);
      gl.shaderSource(s, source);
      gl.compileShader(s);
      return s;
    };
    const program = (vertex, fragment) => {
      const p = gl.createProgram();
      gl.attachShader(p, shader(gl.VERTEX_SHADER, vertex));
      gl.attachShader(p, shader(gl.FRAGMENT_SHADER, fragment));
      gl.bindAttribLocation(p, 0, "spot");
      gl.bindAttribLocation(p, 1, "kind");
      gl.linkProgram(p);
      return { p };
    };
    const places = (program, names) => { program.u = Object.fromEntries(names.map(n => [n, gl.getUniformLocation(program.p, n)])); };
    const texture = filter => {
      const t = gl.createTexture();
      gl.bindTexture(gl.TEXTURE_2D, t);
      [[gl.TEXTURE_MIN_FILTER, filter], [gl.TEXTURE_MAG_FILTER, filter], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]
        .forEach(([k, v]) => gl.texParameteri(gl.TEXTURE_2D, k, v));
      return t;
    };
    let shafts, dots, tones, words, side, corners, count, built = false, timer = 0;
    /* A question about a program that is not built yet makes the page stand still. The
       extension says without waiting whether it is. */
    function ask() {
      if (gl.isContextLost()) return;
      const later = gl.getExtension("KHR_parallel_shader_compile");
      if (later && [shafts, dots].some(({ p }) => !gl.getProgramParameter(p, later.COMPLETION_STATUS_KHR))) {
        timer = setTimeout(ask, 16);
        return;
      }
      if ([shafts, dots].some(({ p }) => !gl.getProgramParameter(p, gl.LINK_STATUS))) {
        if (!gl.isContextLost()) failed();
        return;
      }
      places(shafts, ["sun", "view", "turn", "level", "top", "cell"]);
      places(dots, ["tones", "words", "view", "page", "label", "title", "text", "top", "cell", "water", "time"]);
      built = true;
      ready();
    }
    function make() {
      built = false;
      clearTimeout(timer);
      shafts = program(SHAFTS, TONE);
      dots = program(WHOLE, DOTS);
      tones = texture(gl.NEAREST);
      words = texture(gl.LINEAR);
      side = gl.createFramebuffer();
      corners = gl.createBuffer();
      gl.bindVertexArray(gl.createVertexArray());
      gl.bindBuffer(gl.ARRAY_BUFFER, corners);
      [0, 1].forEach(i => { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 2, gl.FLOAT, false, 16, i * 8); });
      gl.blendFunc(gl.ONE, gl.ONE);
      count = 0;
      canvas.width = canvas.height = 0;
      timer = setTimeout(ask);
    }
    const numbers = ({ u }, all) => Object.entries(all).forEach(([k, v]) => (Array.isArray(v) ? gl[`uniform${v.length}f`](u[k], ...v) : gl.uniform1f(u[k], v)));
    make();
    canvas.addEventListener("webglcontextlost", event => event.preventDefault());
    canvas.addEventListener("webglcontextrestored", () => { make(); again(); });
    /* Firefox gives the name of the graphics card at once, the others only through the extension. */
    const card = gl.getParameter(gl.RENDERER), more = card === "WebKit WebGL" && gl.getExtension("WEBGL_debug_renderer_info");
    return {
      lost: () => gl.isContextLost(),
      /* No graphics card: the processor draws. */
      soft: /swiftshader|llvmpipe|software|basic render/i.test(more ? gl.getParameter(more.UNMASKED_RENDERER_WEBGL) : card),
      /* triangles: for each corner its place on the page, its tone and its set. quiet: a small picture of the page that says where the words are. */
      load(triangles, quiet) {
        gl.bindBuffer(gl.ARRAY_BUFFER, corners);
        gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(triangles), gl.STATIC_DRAW);
        count = triangles.length / 4;
        gl.bindTexture(gl.TEXTURE_2D, words);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, quiet);
      },
      /* One slice of the page: width and height in cells, from the row top. */
      draw(to, { width, height, top, cell, sun, turn, level, page, water, time, still: [label, title, text] }) {
        /* The last print stays while the context is lost. */
        if (!built || gl.isContextLost()) return;
        gl.bindTexture(gl.TEXTURE_2D, tones);
        if (canvas.width < width || canvas.height < height) {
          canvas.width = Math.max(canvas.width, width);
          canvas.height = Math.max(canvas.height, height);
          gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, canvas.width, canvas.height, 0, gl.RGBA, gl.UNSIGNED_BYTE, null);
        }
        if (to.width !== width || to.height !== height) { to.width = width; to.height = height; }
        const view = [width, height];
        gl.viewport(0, 0, width, height);
        gl.bindFramebuffer(gl.FRAMEBUFFER, side);
        gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tones, 0);
        gl.clear(gl.COLOR_BUFFER_BIT);
        gl.enable(gl.BLEND);
        gl.useProgram(shafts.p);
        numbers(shafts, { sun, view, turn, level, top, cell });
        gl.drawArrays(gl.TRIANGLES, 0, count);
        gl.disable(gl.BLEND);
        gl.bindFramebuffer(gl.FRAMEBUFFER, null);
        gl.useProgram(dots.p);
        numbers(dots, { view, page, label, title, text, top, cell, water, time });
        gl.uniform1i(dots.u.words, 1);
        gl.activeTexture(gl.TEXTURE1);
        gl.bindTexture(gl.TEXTURE_2D, words);
        gl.activeTexture(gl.TEXTURE0);
        gl.drawArrays(gl.TRIANGLES, 0, 3);
        const x = to.getContext("2d");
        x.clearRect(0, 0, width, height);
        x.drawImage(canvas, 0, canvas.height - height, width, height, 0, 0, width, height);
      },
    };
  }

  /* The words of the zones where light falls. */
  const WORDS = ".depth-tag, h1, h2, h3, p, .folio, .run-steps a, .outcomes li, .btn";
  const words = zone => $all(WORDS, zone).filter(el => el.offsetParent && !el.closest(".bench, .story-stage, .stands .story-copy, .visually-hidden"));

  /* The lines that the words of an element cover, inside its zone. A reveal moves
     the element, so its place comes from the layout. */
  function lines(el, zone) {
    let x = 0, y = 0;
    for (let node = el; node && node !== zone; node = node.offsetParent) { x += node.offsetLeft; y += node.offsetTop; }
    const range = document.createRange(), own = el.getBoundingClientRect();
    range.selectNodeContents(el);
    return [...range.getClientRects()].filter(r => r.width > 2).map(r => ({
      left: x + r.left - own.left, right: x + r.right - own.left, top: y + r.top - own.top, bottom: y + r.bottom - own.top,
    }));
  }

  function initRays(able = true) {
    const zones = $all("[data-depth]").filter(zone => Number(zone.dataset.depth) < 25);
    if (!zones.length) return;
    const print = light = able ? lightPrinter({
      again() {
        drawn = "";
        place();
        window.dispatchEvent(new Event("scubadive:light"));
      },
      ready: () => show(),
      /* The drawn light takes the place of the print, and the grounds lie on it as always. */
      failed() {
        rays.forEach(el => el.remove());
        initRays(false);
        zones.forEach(zone => $(":scope > .guide-light", zone).after(...$all(":scope > .grounds", zone)));
      },
    }) : null;
    root.classList.toggle("has-print", Boolean(print));
    root.classList.toggle("sun-stands", Boolean(print) && location.protocol !== "file:");
    const layer = (name, parts) => zones.map(zone => {
      const el = document.createElement("div");
      el.className = name;
      el.setAttribute("aria-hidden", "true");
      el.innerHTML = parts;
      zone.prepend(el);
      return el;
    });
    const rays = layer("rays", print ? "<canvas></canvas>" : Object.keys(FAN).map(set => `<i class="${set}"></i>`).join(""));
    /* The drawn light has these two as layers of their own. In the print they are dots like the rest. */
    let guides = [];
    if (!print) {
      const surface = document.createElement("div");
      surface.className = "undersurface";
      surface.setAttribute("aria-hidden", "true");
      surface.innerHTML = '<div class="plane"><i></i><i></i></div>';
      zones[0].prepend(surface);
      guides = layer("guide-light", "<i></i>");
    }
    const floor = $("#inside");
    const token = name => getComputedStyle(root).getPropertyValue(name).trim();
    let drawn = "", plate = null;

    /* The corners of a piece: its side (0 left, 1 right, 2 the middle of its point)
       and a share of its length. A whole shaft has square ends. A blade that joins
       it runs out in a point over half of its length, and a loose piece is a kite,
       widest at a third of the way down. */
    const corners = q => (q.whole ? [[0, 0], [1, 0], [1, 1], [0, 1]]
      : q.joined ? [[0, 0], [1, 0], [1, 0.5], [2, 1], [0, 0.5]]
        : [[2, 0], [1, 0.34], [2, 1], [0, 0.34]]).map(([side, share]) => [side, q.top + (q.bottom - q.top) * share]);

    /* The line that you follow down. It hangs from the edge of the sun, on a wide
       screen in the middle between the words and the bench. Like the light it breaks
       up on its way: whole, then dashes, then needles, then the last points. On a
       phone the bar of the depth gauge is that line, so there is no second one. */
    function descent(edges) {
      const sun = $(".sun")?.getBoundingClientRect();
      if (!sun || innerWidth < 700) return [];
      const text = Math.max(...words(zones[0]).flatMap(el => lines(el, zones[0])).map(r => r.right));
      const x = Math.round(innerWidth > 980 ? (text + $("#bench").getBoundingClientRect().left) / 2 : sun.right - 4);
      const line = [{ x, top: pageTop(zones[0]), bottom: edges[0] }];
      [[[380, 190], [50, 110]], [[150, 60], [70, 150]], [[48, 12], [90, 260]]].forEach(([long, gap], n) => {
        const top = edges[n], bottom = edges[n + 1];
        for (let y = top + 40, i = 0; y < bottom; i += 1) {
          const t = (y - top) / (bottom - top), at = ([a, b]) => a + (b - a) * t;
          const end = Math.min(bottom, y + at(long) * (0.6 + noise(99, n, i) * 0.8));
          line.push({ x, top: y, bottom: end });
          y = end + at(gap) * (0.6 + noise(98, n, i) * 0.8);
        }
      });
      return line;
    }

    /* A small picture of the page. Red takes dots away, green makes them carbon, and
       where it is blue no Flame line runs. The change is soft, so the dots thin out
       towards the words. */
    function quiet([width, height], texel) {
      const map = document.createElement("canvas"), x = map.getContext("2d");
      map.width = Math.ceil(width / texel);
      map.height = Math.ceil(height / texel);
      x.scale(map.width / width, map.height / height);
      x.globalCompositeOperation = "lighter";
      const mark = (r, color, from, to = from, steps = 1) => {
        x.fillStyle = color;
        for (let i = 0; i < steps; i += 1) {
          const e = from + (to - from) * i / steps;
          x.fillRect(r.left - e, r.top - e, r.right - r.left + 2 * e, r.bottom - r.top + 2 * e);
        }
      };
      zones.forEach(zone => {
        const top = pageTop(zone);
        words(zone).forEach(el => lines(el, zone).forEach(r => {
          /* The heading of a section drifts (see initScrub). */
          const drift = el.closest(".section-head") ? innerHeight * 0.036 : 0;
          const q = { ...r, top: r.top + top - drift, bottom: r.bottom + top + drift };
          mark(q, el.matches("h1, h2, h3") ? "rgb(0 60 0)" : "rgb(44 60 0)", 6, 40, 6);
          mark(q, "rgb(0 0 255)", 9);
        }));
      });
      /* The table of results is read across, so nothing falls through it. */
      $all(".outcomes").forEach(el => { const r = el.getBoundingClientRect(); mark({ left: r.left, right: r.right, top: r.top + scrollY, bottom: r.bottom + scrollY }, "rgb(44 60 60)", 4, 20, 6); });
      /* The list of steps moves along its column, on a sheet of its own. */
      const list = $(".run-index"), grid = list?.parentElement.getBoundingClientRect();
      if (list?.offsetParent) mark({ left: list.offsetLeft + grid.left - list.parentElement.offsetLeft, right: list.getBoundingClientRect().right, top: grid.top + scrollY, bottom: grid.bottom + scrollY }, "rgb(44 60 60)", 10, 34, 6);
      return map;
    }

    /* How much of a cell each set prints. Two sets that cross add up. */
    const INK = [0.12, 0.25, 0.36];

    function engrave({ pieces, sun, edges }) {
      const triangles = [];
      const add = (list, set) => {
        for (let i = 1; i + 1 < list.length; i += 1) [list[0], list[i], list[i + 1]].forEach(([x, y, tone]) => triangles.push(x, y, tone, set));
      };
      const cell = cellOf(innerWidth < 700 ? 2 : 3);
      /* From 10 m down a dim piece would be a few loose dots. So the print keeps fewer
         of them, only long ones, and each one is full. */
      const deep = q => !q.whole && q.top > edges[1];
      const kept = q => !deep(q) || (q.bottom - q.top > 60 && q.luck < 0.42);
      pieces.forEach(([, parts], set) => parts.filter(kept).forEach(q => add(corners(q).map(([side, y]) => [across(sun, [q.from, q.to, q.tip][side], y), y, deep(q) ? 0.5 : INK[set] * q.dim]), set)));
      descent(edges).forEach(({ x, top, bottom }, i) => add([[x - cell, top], [x + cell, top], [x + cell, bottom], [x - cell, bottom]].map(([a, y]) => [a, y, i && top / 900]), 3));
      const page = [root.clientWidth, edges.at(-1)];
      print.load(triangles, quiet(page, cell * 4));
      plate = { cell, page, sun: [sun.x, sun.y], water: pageTop(zones[0]), tops: zones.map(pageTop), edges };
      rays.forEach(el => { delete el.firstChild.dataset.top; });
      show();
    }

    /* Everything swings with the swell: the clock is the one of the surf, so Pause motion
       stops it too. The surf gets a new one when less motion is switched on and off, and
       the old one has no time any more. */
    let clock;
    const swell = () => clock?.currentTime ?? (clock = $(".surf .back")?.getAnimations?.()[0])?.currentTime ?? 0;
    const wave = u => 0.5 - 0.5 * Math.cos(Math.PI * u), swing = (t, at) => (t < at ? wave(t / at) : 1 - wave((t - at) / (1 - at)));

    const NOWHERE = Array(3).fill([-999, -999, -999, -999]);

    /* Each zone on the screen shows its slice of the light. The slice reaches
       further than the window, and moves on when the scroll comes near its end. */
    const look = () => ({ at: scrollY - held(zones[0]), still: standing?.place() ?? NOWHERE, words: !print.soft && Boolean(standing?.seen()) });
    function show(force = true, { at, still, words } = look()) {
      if (!plate) return;
      /* While words stand still there is a new print in each frame, so the slice needs little
         beyond the window, and a smaller one costs less. */
      const { cell, page, tops, edges } = plate, view = Math.ceil(innerHeight / cell), more = Math.round(view * (words ? 0.12 : 0.4));
      let now;
      const tide = () => {
        const time = swell() / 1000, part = (length, at = 0.5) => swing((time % length) / length, at), degree = Math.PI / 180;
        return {
          ...plate, time, still,
          turn: [(2.8 * part(34) - 1.4) * degree, (1.2 - 2.4 * part(22)) * degree, (0.8 * part(7, 0.55) - 0.4) * degree],
          level: [1, 0.85 + 0.15 * part(22), 0.25 + 0.65 * part(7, 0.45)],
        };
      };
      const from = Math.round(at / cell), to = from + view, width = Math.ceil(page[0] / cell);
      rays.forEach(({ firstChild: el }, n) => {
        const first = Math.floor(tops[n] / cell), last = Math.ceil(edges[n] / cell);
        if (from > last || to < first) return;
        const height = Math.min(last - first, view + 2 * more), near = more / 3;
        let top = Number(el.dataset.top ?? NaN);
        const fits = height === el.height && top <= Math.max(first, from - near) && top + height >= Math.min(last, to + near);
        if (fits && !force) return;
        if (!fits) {
          top = Math.max(first, Math.min(last - height, from - more));
          el.dataset.top = top;
          Object.assign(el.style, { top: `${top * cell - tops[n]}px`, width: `${width * cell}px`, height: `${height * cell}px` });
        }
        print.draw(el, { ...(now ||= tide()), width, height, top });
      });
    }

    if (print) {
      /* The light moves slowly, so ten prints a second are enough. */
      const seen = new Set(), still = window.matchMedia("(prefers-reduced-motion: reduce)");
      let timer = 0;
      const again = () => { show(true); run(); };
      const run = () => {
        clearTimeout(timer);
        if (resting() || still.matches || document.hidden || !seen.size || !rays[0].offsetParent) return;
        timer = setTimeout(() => requestAnimationFrame(again), 83);
      };
      const watcher = new IntersectionObserver(entries => {
        entries.forEach(({ target, isIntersecting }) => { seen[isIntersecting ? "add" : "delete"](target); });
        run();
      });
      zones.forEach(zone => watcher.observe(zone));
      /* While words stand still, each step of the scroll needs a new print. Without a graphics
         card the ten prints a second do it. */
      const moved = found => show(found.words, found);
      window.addEventListener("scroll", () => inFrame(look, moved), { passive: true });
      document.addEventListener("visibilitychange", run);
      window.addEventListener("scubadive:motion", run);
      still.addEventListener("change", run);
    }

    /* The drawn light. A set is one picture that the browser only has to turn. */
    function paint(el, paths) {
      const w = el.offsetWidth, h = el.offsetHeight;
      const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${paths}</svg>`;
      el.style.backgroundImage = paths ? `url("data:image/svg+xml,${encodeURIComponent(svg)}")` : "none";
    }

    function draw({ pieces, guide, sun, tops, edges, cline }) {
      /* The command list lies on one sheet of canvas. A Flame piece ends above
         it or starts below it, so that its edge cuts none of them. */
      const list = $("#language > .container");
      const sheet = list ? [pageTop(list) - 40, pageTop(list) + list.offsetHeight + 40] : [Infinity, Infinity];
      const flame = breakShaft(99, guide[0], 0.001, sun, edges, cline)
        .flatMap(q => [{ ...q, bottom: Math.min(q.bottom, sheet[0]) }, { ...q, top: Math.max(q.top, sheet[1]) }])
        .filter(q => q.bottom - q.top > 40);
      /* The Flame shaft keeps a width in pixels and only doubles on its way
         down: 3 to 6 on a wide screen, 2 to 4 on a phone. */
      const thin = y => Math.min(1.5, 0.85 + innerWidth / 2000) * (1 + y / edges.at(-1));
      const white = token("--sc-text"), accent = token("--sc-accent");

      zones.forEach((zone, n) => {
        const top = tops[n], bottom = edges[n];
        [rays[n], guides[n]].forEach(el => {
          el.style.setProperty("--sun-x", `${sun.x}px`);
          el.style.setProperty("--sun-y", `${sun.y - top}px`);
        });
        /* Each set sits in a box that is 240 px wider and 120 px higher. */
        const seen = pieces => pieces.filter(q => q.bottom > top - 120 && q.top < bottom + 120 && across(sun, q.to, q.bottom) > -240 && across(sun, q.to, q.top) < innerWidth + 240);
        const outline = (q, sides) => `M${corners(q).map(([side, y]) => `${(sides[side](y) + 240).toFixed(1)} ${(y - top + 120).toFixed(1)}`).join("L")}Z`;
        pieces.forEach(([set, parts]) => {
          const steps = new Map();
          seen(parts).forEach(q => steps.set(q.dim, (steps.get(q.dim) || "") + outline(q, [q.from, q.to, q.tip].map(angle => y => across(sun, angle, y)))));
          paint($(`.${set}`, rays[n]), [...steps].map(([dim, d]) => `<path fill="${white}" fill-opacity="${(FAN[set].tone * dim).toFixed(4)}" d="${d}"/>`).join(""));
        });
        const d = seen(flame).map(q => outline(q, [-1, 1, 0].map(side => y => across(sun, guide[0], y) + side * Math.min(thin(y), (q.bottom - q.top) / 30)))).join("");
        paint($("i", guides[n]), d && `<path fill="${accent}" d="${d}"/>`);
      });
    }

    function place(event) {
      const tops = zones.map(zone => Math.round(pageTop(zone)));
      const edges = [...tops.slice(1), Math.round(floor ? pageTop(floor) : root.scrollHeight)];
      const key = [innerWidth, innerHeight, devicePixelRatio, ...tops, ...edges, print ? words(zones[0]).map(el => el.offsetHeight) : ""].join();
      if (key === drawn && event !== "fonts") return;
      drawn = key;
      const cline = ($(".thermocline")?.offsetHeight || 0) * 0.74;
      const sun = { x: Math.round(-innerWidth * 0.12), y: Math.round(-innerHeight * 0.5) };
      /* The Flame shaft is the main one that stays on the screen longest. In the
         print it hangs from the sun instead, so this one stays pale. */
      const guide = !print && (FAN.main.shafts.find(([angle]) => across(sun, angle, edges.at(-1)) < innerWidth * 0.96) || FAN.main.shafts.at(-1));
      const pieces = Object.entries(FAN).map(([set, { shafts, steep }], s) => {
        const fan = innerWidth < 700 ? [...shafts, ...steep] : shafts;
        return [set, fan.filter(shaft => shaft !== guide).flatMap(([angle, half], i) => breakShaft(s * 20 + i, angle, half, sun, edges, cline))];
      });
      (print ? engrave : draw)({ pieces, guide, sun, tops, edges, cline });
    }
    let frame;
    const schedule = event => {
      if (!frame) frame = requestAnimationFrame(() => { frame = null; place(event); });
    };
    place();
    window.addEventListener("resize", schedule);
    window.addEventListener("load", schedule);
    window.addEventListener("scubadive:layout", schedule);
    document.fonts?.ready.then(() => schedule("fonts"));
    if ("ResizeObserver" in window) new ResizeObserver(schedule).observe(document.body);
    /* The drawn light is not paused out of view: every slice must keep the same
       swing phase or the rays would break at section edges. Transforms are cheap. */
    requestAnimationFrame(lockToSwell);
  }

  /* The sun stands half in the water, and from the waterline down it runs in
     lines (drip.js). At rest they hang over the first line of the headline and end
     where the second one starts. The scroll pulls them until they let go. Three
     canvases show it: the disc behind the surf, its lower half with lines behind
     the words, and lines over the words. Until then, and without WebGL, a still
     print stands there. */

  async function initSun() {
    const sun = $(".sun"), hero = $(".hero");
    if (!sun) return;
    /* In a narrow window the boat sails in front of the sun. What is red prints ink
       there: a flag, and the mask of the diver at the stern. */
    const boat = $(".boat");
    /* How much of the sun is there, as a share of its height. It melts from below, and what
       is in front of it prints ink only as long as it has the sun behind it. */
    let whole = 1;
    const flags = () => {
      const { left, top, width } = sun.getBoundingClientRect(), half = width / 2;
      const over = (x, y) => Math.hypot(x - left - half, y - top - half) < half && y - top < width * whole;
      const rig = $all(".rig i", boat), places = rig.map(flag => flag.firstChild.getBoundingClientRect()), b = boat.getBoundingClientRect();
      rig.forEach((flag, i) => {
        const q = places[i];
        flag.classList.toggle("on-sun", over((q.left + q.right) / 2, (q.top + q.bottom) / 2));
      });
      boat.classList.toggle("on-sun", over(b.left + b.width * 0.92, b.top + b.height * 0.65));
    };
    flags();
    window.addEventListener("resize", flags);
    window.addEventListener("load", flags);
    let pour, letters, begun = false;
    try {
      const lines = await import("./drip.js");
      letters = lines.letters;
      /* The lines can come later than the page, because a program has to be built for them.
         Until then the still print stands there. */
      const able = await new Promise(done => {
        pour = lines.drip(ok => {
          done(ok !== false);
          if (begun && ok !== false) wake(true);
        });
        if (pour?.ready !== false) done(true);
      });
      if (!able) pour = null;
    } catch {
      /* A page from file:// loads no modules. */
    }
    /* The first screen stands still for the sun, so only where it melts. */
    if (!pour) root.classList.remove("sun-stands");
    /* How far the disc reaches from its middle, in a row of cells. */
    const reach = (n, y) => Math.round(Math.sqrt((n / 2) ** 2 - (y + 0.5 - n / 2) ** 2));
    /* The sun lies over the light and over the white fish. The ink ones swim in a window
       that has its outline. */
    const water = $all(":scope > :is(.rays, .sealife:not(.on-sun))", hero).at(-1), shade = $(":scope > .on-sun > div", hero);
    const frameFish = (left, top, n, cell) => {
      const side = to => Array.from({ length: Math.max(1, Math.round(n * whole)) }, (_, y) => [y, y + 1].map(row => `${(left + (n / 2 + to * reach(n, y)) * cell).toFixed(2)}px ${(top + row * cell).toFixed(2)}px`)).flat();
      if (shade) shade.style.clipPath = `polygon(${[...side(1), ...side(-1).reverse()].join()})`;
    };
    if (!pour) {
      /* The lower half of the still print, over the light and the grounds. */
      const low = document.createElement("div"), place = () => {
        const r = sun.getBoundingClientRect(), h = hero.getBoundingClientRect();
        Object.assign(low.style, { left: `${r.left - h.left}px`, width: `${r.width}px`, height: `${r.width * 150 / 114 + r.top - h.top}px` });
        frameFish(r.left - h.left, r.top - h.top, 114, r.width / 114);
      };
      low.className = "sun-low sun-still";
      low.setAttribute("aria-hidden", "true");
      water.after(low);
      place();
      window.addEventListener("resize", place);
      return;
    }
    const still = window.matchMedia("(prefers-reduced-motion: reduce)");
    const smooth = v => share(v) ** 2 * (3 - 2 * share(v));
    const canvas = name => {
      const el = document.createElement("canvas");
      el.className = name;
      el.setAttribute("aria-hidden", "true");
      return el;
    };
    const disc = canvas("disc"), low = canvas("sun-low"), fall = canvas("sun-fall");
    const picture = document.createElement("canvas"), x = picture.getContext("2d");
    /* The streams of the layer behind the words lie between those in front, and the
       lines end on a ragged edge of this many cells. */
    const BETWEEN = 5, RAGGED = 20, PLACES = 300, HANG = { bleed: 1, rest: 0.15 };
    const now = { melt: 0, reach: 0, fall: 0, cover: 0, run: 0, hold: 1 };
    const trial = document.createElement("canvas"), read = trial.getContext("2d", { willReadFrequently: true });
    let size, end = 0, last = 0, frame = 0, stale = false, painted = null, version = 0, shown = "";
    /* Where the melt is (0 to 1, and from CLEAN on no line is left), where the scroll rested,
       and how far the melt went on by itself from there. */
    const CLEAN = 0.82;
    let y = 0, from = 0, on = 0, rests = true;

    /* The words rise a little when the page opens. Their place is the one at the end. */
    const rise = el => new DOMMatrix(getComputedStyle(el.closest(".hero-copy > *")).transform).m42;

    function measure() {
      const cell = cellOf(innerWidth < 700 ? 2 : 3), r = sun.getBoundingClientRect(), h = hero.getBoundingClientRect();
      const n = Math.max(2, Math.round(r.width / cell / 2) * 2), row = y => Math.round((y - h.top) / cell);
      const box = selector => {
        const el = $(selector, hero), q = el.getBoundingClientRect(), up = rise(el);
        return { top: q.top - up, bottom: q.bottom - up, height: q.height };
      };
      const second = box("h1 .mark");
      picture.width = picture.height = n;
      painted = null;
      shown = "";
      const full = row(h.bottom + innerHeight * 0.6);
      size = {
        cell, n, full, drop: full * 1.3, aside: 0, up: row(r.top + r.height / 2) - n / 2,
        rest: row(second.top + second.height * 0.12) + RAGGED, words: [row(box("h1").top), row(box(".hero-copy > :last-child").bottom)],
      };
      size.stands = parseFloat(getComputedStyle(document.body).getPropertyValue("--stand")) / 100 || 0;
      end = hero.offsetTop + hero.offsetHeight + innerHeight * 0.6;
      size.aside = choose(r.left, h.top);
      const place = (el, left, width) => Object.assign(el.style, { left: `${left}px`, width: `${width * cell}px` });
      place(disc, 0, n);
      disc.style.height = `${n * cell}px`;
      place(fall, r.left - h.left, n);
      place(low, r.left - h.left - BETWEEN * cell, n + 2 * BETWEEN);
      size.fish = [r.left - h.left, size.up * cell, n, cell];
      frameFish(...size.fish);
    }

    /* Chance decides which lines hang, and how far. One draw under a straight edge
       tells the length of each. Then take the place for the pattern where the lines
       cover much of the first line of the headline, but leave more than half of each
       letter clear, and where few hang from the sides of the disc, so that it stays
       round. */
    function choose(left, top) {
      const { cell, n, up, rest, drop } = size, title = $("h1", hero), risen = rise(title), range = document.createRange(), marks = [];
      const walk = document.createTreeWalker(title, NodeFilter.SHOW_TEXT), print = letters(title, hero, cell), ink = print.getContext("2d").getImageData(0, 0, print.width, print.height).data;
      const side = Math.round((left - hero.getBoundingClientRect().left) / cell), low = Math.round(risen / cell);
      for (let node = walk.nextNode(); node; node = walk.nextNode()) {
        if (node.parentElement.closest(".mark")) continue;
        for (let i = 0; i < node.length; i += 1) {
          if (!node.data[i].trim()) continue;
          range.setStart(node, i);
          range.setEnd(node, i + 1);
          const q = range.getBoundingClientRect(), from = Math.round((q.top - top) / cell), columns = [];
          /* The rows of the letter that are printed, for each column of the disc. The
             box reaches into the second line, but that one is Flame and has no blue. */
          for (let x = Math.round((q.left - left) / cell); x < Math.round((q.right - left) / cell); x += 1) {
            const rows = [];
            for (let y = from; y < from + q.height / cell; y += 1) if (ink[(y * print.width + x + side) * 4 + 2] > 127) rows.push(y - low);
            columns.push([x, rows]);
          }
          marks.push({ columns, all: Math.max(1, columns.reduce((sum, [, rows]) => sum + rows.length, 0)) });
        }
      }
      const wide = n + PLACES, high = Math.ceil(HANG.rest * drop) + 4, edge = document.createElement("canvas");
      edge.width = wide;
      edge.height = 2;
      edge.getContext("2d").fillStyle = "#FF7839";
      edge.getContext("2d").fillRect(0, 0, wide, 2);
      pour.draw(trial, edge, { width: wide, height: high, ...HANG, drop, only: 2, once: true });
      const cells = read.getImageData(0, 0, wide, high).data, long = Array.from({ length: wide }, (_, x) => {
        let y = 0;
        while (y < high && (y < 2 || cells[(y * wide + x) * 4 + 3])) y += 1;
        return y > 3 ? y : 0;
      });
      let best = { aside: 0, score: -Infinity };
      for (let aside = 0; aside < PLACES; aside += 2) {
        const cover = marks.map(({ columns, all }) => {
          let on = 0;
          columns.forEach(([x, rows]) => {
            const line = x >= 0 && x < n && long[x + aside], start = up + n / 2 + Math.sqrt(Math.max(0, (n / 2) ** 2 - (x + 0.5 - n / 2) ** 2));
            if (line) on += rows.filter(y => y >= start && y < Math.min(rest - RAGGED, start + line)).length;
          });
          return on / all;
        });
        const sides = long.slice(aside, aside + n).filter((line, x) => line && Math.abs(x + 0.5 - n / 2) > n * 0.38).length;
        const worst = Math.max(...cover), score = cover.reduce((sum, v) => sum + v, 0) - 0.15 * sides - 3 * Math.max(0, worst - 0.38) - (worst > 0.44 ? 10 : 0);
        if (score > best.score) best = { aside, score };
      }
      return best.aside;
    }

    /* The disc, one row after another. While it melts, each stream eats into it from below. */
    function paint(melt) {
      const { n } = size, half = n / 2;
      x.clearRect(0, 0, n, n);
      x.fillStyle = getComputedStyle(root).getPropertyValue("--sc-accent");
      for (let y = 0; y < n; y += 1) x.fillRect(half - reach(n, y), y, 2 * reach(n, y), 1);
      if (melt > 0) for (let i = 0; i < half; i += 1) {
        const grain = 0.2 * noise(i, 3) + 0.8 * noise(Math.floor(i / 5), 4), deep = Math.sqrt(Math.max(0, half ** 2 - (2 * i + 1 - half) ** 2)), gone = smooth(melt * 1.5 - 0.5 * grain);
        x.clearRect(2 * i, gone < 1 ? Math.round(half + deep - 2 * deep * gone) : 0, 2, n);
      }
    }

    /* The pattern belongs to the columns of a canvas. So each print is made on a sheet
       of its own that is wider by size.aside, with the disc in column shift. The part
       from column from on goes to the page. All sheets have the width of the widest one:
       drip.js keeps the lines of one width, and another one makes the page wait for the
       graphics card. */
    const sheets = {}, drawn = {};
    function print(name, to, { width = size.n, height, shift = 0, from = 0, top = size.up, ...options }) {
      const sheet = (sheets[name] ||= document.createElement("canvas")), c = to.getContext("2d"), left = size.aside;
      /* The graphics card gets the disc again only when it has changed since the last print
         on this sheet. */
      const live = drawn[name] !== version;
      drawn[name] = version;
      pour.draw(sheet, picture, { ...HANG, live, drop: size.drop, ...options, width: left + size.n + 2 * BETWEEN, height, at: [left + shift, top] });
      if (to.width !== width || to.height !== height) Object.assign(to, { width, height });
      else if (name !== "more") c.clearRect(0, 0, width, height);
      c.drawImage(sheet, left + from, 0, width, height, 0, 0, width, height);
    }

    function draw() {
      /* All contexts of a page are lost together. The last print stays until they are back. */
      if (light?.lost() || pour.ready === false) return;
      /* Past the first moves the scroll goes on, and here nothing changes any more. */
      const state = Object.values(now).join();
      if (state === shown) return;
      shown = state;
      const { cell, n, up, full, rest, words: [top, bottom] } = size, { melt, hold, ...pull } = now, height = Math.round(full + (rest - full) * hold);
      if (melt !== painted) {
        paint(painted = melt);
        version += 1;
      }
      print("disc", disc, { ...pull, height: n, top: 0, cover: 1 });
      low.style.height = fall.style.height = `${height * cell}px`;
      print("low", low, { ...pull, width: n + 2 * BETWEEN, height, shift: BETWEEN, cover: 1, only: hold > 0.99 ? 1 : 0, hush: [height - bottom, height - top] });
      /* The lowest cells of the disc belong to its lines, also where no line hangs. Put them back. */
      const under = low.getContext("2d"), rows = Math.min(n, top - up);
      under.globalCompositeOperation = "destination-over";
      if (rows > 0) under.drawImage(picture, 0, 0, n, rows, BETWEEN, up, n, rows);
      under.globalCompositeOperation = "source-over";
      print("fall", fall, { ...pull, height, only: 2, stop: RAGGED * hold });
      /* More streams join between them while the scroll pulls. */
      if (pull.cover > 0) print("more", fall, { ...pull, height, shift: BETWEEN, from: BETWEEN, only: 2, bleed: 0, cover: pull.cover * 1.2 });
    }

    function tick(time) {
      frame = 0;
      const ms = Math.min(50, time - (last || time)), e = still.matches ? 1 : 1 - Math.exp(-ms / 130);
      /* While the first screen stands still (--stand in the style sheet), the lines are gone
         after about two thirds of that way, and then the words stand there clean. Elsewhere
         the screen goes away at the same time. On a phone the bench follows the words, so
         there they are gone sooner. Past the first screen nothing changes any more. */
      const phone = innerWidth < 700, pace = size.stands ? (phone ? 0.74 : 0.92) / size.stands : phone ? 1.5 : 1;
      const at = still.matches ? 0 : share(scrollY * pace, 0, innerHeight);
      /* Nobody reads through half a melt: when the scroll rests in it, the rest runs down by
         itself, as fast as a calm scroll does it. The way back up starts from there. */
      const starts = at < 0.03 || at === 1, runs = rests && !starts && y < CLEAN;
      if (starts) from = on = 0;
      if (runs) [from, on] = [at, Math.min(CLEAN, Math.max(y, at) + ms / 1500)];
      y = onward(at, from, on);
      const goal = { melt: share(y * 2), reach: share(y * 2.6), fall: share((y - 0.36) / 0.46), cover: share(y * 5), run: y * 260, hold: 1 - share(y * 6) };
      let far = 0;
      for (const k in goal) { now[k] += (goal[k] - now[k]) * e; far += Math.abs(goal[k] - now[k]); }
      last = time;
      if (far <= 0.003) Object.assign(now, goal);
      const there = 1 - smooth(now.melt * 1.5 - 0.25);
      if (Math.abs(there - whole) > 0.01 || (there !== whole && (there === 1 || !there))) {
        whole = there;
        frameFish(...size.fish);
        flags();
      }
      draw();
      if (far > 0.003 || runs) wake(); else last = 0;
    }
    function wake(anew = false) {
      if (anew) {
        shown = "";
        painted = null;
      }
      frame ||= requestAnimationFrame(tick);
    }
    /* Far below, the sun waits with a new size until it comes back. */
    function settle() {
      stale = scrollY >= end;
      if (stale) return;
      measure();
      wake();
    }
    measure();
    draw();
    sun.append(disc);
    water.after(low);
    hero.append(fall);
    root.classList.add("has-sun");
    begun = true;
    wake();
    window.addEventListener("scroll", () => {
      rests = false;
      if (scrollY >= end) return;
      if (stale) settle();
      else if (!still.matches) wake();
    }, { passive: true });
    onRest(() => {
      rests = true;
      if (scrollY < end) wake();
    });
    window.addEventListener("resize", settle);
    window.addEventListener("load", settle);
    window.addEventListener("scubadive:light", () => setTimeout(() => { if (scrollY < end) wake(true); }, 250));
    still.addEventListener("change", settle);
    document.fonts?.ready.then(settle);
  }

  /* The page is shorter on paper, and Chrome would come back from there at another place. */
  function initPaper() {
    let at = 0;
    window.addEventListener("beforeprint", () => { at = scrollY; });
    window.addEventListener("afterprint", () => window.scrollTo({ top: at, behavior: "instant" }));
  }

  /* The keyboard also goes through the first screen while it stands still. The browser
     scrolls to what gets the focus, and there that brings nothing in, so the page goes on to
     its place. On the way up, First dive may lie over the link below the editor, and then
     the page goes back to where the walkthrough is clear. The browser does its part first:
     two frames later it is done. */
  function initFocus() {
    const run = $("#run");
    document.addEventListener("focusin", ({ target }) => {
      if (!target.matches(".sc-start :is(a, button):focus-visible")) return;
      requestAnimationFrame(() => requestAnimationFrame(() => {
        const { top, bottom } = target.getBoundingClientRect(), over = topOf(run);
        if (target.closest(".stands") && over < bottom) window.scrollBy({ top: over - innerHeight, behavior: "instant" });
        else if (held(target) && (bottom > innerHeight || top < 0)) window.scrollTo({ top: pageTop(target) - innerHeight / 2, behavior: "instant" });
      }));
    });
  }

  /* The last screen belongs to crew.js, which runs after this file. Two things are
     settled for it here. Without a graphics card its first print of the divers would
     hold the page for two seconds, so they stay a still print: a canvas that has a 2D
     context gets no other one. With less motion the lines under the name have their
     full length from the start, so crew.js always finds the last screen at its end. */

  function initCrew() {
    const canvas = $(".sc-crew canvas"), end = $(".sc-end");
    if (!canvas) return;
    if (light?.soft) canvas.getContext("2d");
    const still = window.matchMedia("(prefers-reduced-motion: reduce)");
    end.getBoundingClientRect = () => {
      const r = Element.prototype.getBoundingClientRect.call(end);
      return still.matches ? new DOMRect(r.left, innerHeight - Math.min(r.height, innerHeight), r.width, r.height) : r;
    };
    still.addEventListener("change", () => window.dispatchEvent(new Event("scroll")));
  }

  /* Words keep a ground of canvas, so no bubble crosses them while they are read. In
     the deep zones the style sheet sets it. Here one plate lies behind each block
     of words: above the bubbles, and below the light, which crosses it in carbon. */

  function initGrounds() {
    const grounds = $all("[data-depth]").filter(zone => Number(zone.dataset.depth) < 18).map(zone => {
      const layer = document.createElement("div");
      layer.className = "grounds";
      layer.setAttribute("aria-hidden", "true");
      const guide = $(":scope > .guide-light", zone);
      if (guide) guide.after(layer);
      else $(":scope > .rays", zone).before(layer);
      return { zone, layer };
    });

    /* Lines that stand close together make one plate, two columns do not. */
    function blocks(list) {
      const near = (a, b) => a.top < b.bottom + 40 && a.bottom > b.top - 40 && a.left < b.right + 40 && a.right > b.left - 40;
      const plates = [];
      list.forEach(line => {
        let plate = line;
        for (let i = plates.length - 1; i >= 0; i -= 1) {
          if (!near(plate, plates[i])) continue;
          const [other] = plates.splice(i, 1);
          plate = { left: Math.min(plate.left, other.left), right: Math.max(plate.right, other.right), top: Math.min(plate.top, other.top), bottom: Math.max(plate.bottom, other.bottom) };
          i = plates.length;
        }
        plates.push(plate);
      });
      return plates;
    }

    function lay() {
      grounds.forEach(({ zone, layer }) => {
        /* Words that stand still have a plate that stands behind them. */
        if (standing && zone.matches(".stands")) {
          const [label, title, text] = standing.parts, left = label[0] - 10, top = label[1] - 12;
          const at = $(".story-copy", zone).offsetLeft + left;
          layer.innerHTML = `<b class="stays" style="top:${top.toFixed(0)}px;margin:${top.toFixed(0)}px 0 0 ${at.toFixed(0)}px;width:${(Math.max(title[2], text[2]) - left + 10).toFixed(0)}px;height:${(text[3] - top + 20).toFixed(0)}px"></b>`;
          return;
        }
        /* The heading of a section drifts, and its plates go with it. A plate
           reaches down to a slab that follows, so no scrap of light is left
           between them. */
        layer.innerHTML = [["drifts", true], ["", false]].map(([name, drifts]) => blocks(words(zone)
          .filter(el => Boolean(el.closest(".section-head")) === drifts)
          .flatMap(el => lines(el, zone)))
          .map(q => `<b${name && ` class="${name}"`} style="left:${(q.left - 10).toFixed(0)}px;top:${(q.top - 12).toFixed(0)}px;width:${(q.right - q.left + 20).toFixed(0)}px;height:${(q.bottom - q.top + 32).toFixed(0)}px"></b>`).join("")).join("");
      });
    }
    let frame;
    const schedule = () => {
      if (!frame) frame = requestAnimationFrame(() => { frame = null; lay(); });
    };
    schedule();
    window.addEventListener("resize", schedule);
    window.addEventListener("scubadive:layout", schedule);
    document.fonts?.ready.then(schedule);
  }

  /* One clock for the water: start every surf, boat, ray, ripple and thermocline
     animation at the same moment, so each ray set stays in step with the swell
     it follows and the ray slices stay aligned at section edges. When the page
     opens with motion paused, they all wait at their first frame together. */

  function lockToSwell() {
    if (!document.getAnimations || resting()) return;
    document.getAnimations().forEach(animation => {
      const target = animation.effect && animation.effect.target;
      if (target && target.closest && target.closest(".surf, .boat, .rays, .guide-light, .undersurface, .thermocline")) animation.startTime = 0;
    });
  }

  /* Each of these rests while its place, or that of its layer, is far from the window. */
  function pauseOutOfView(layers, whom = layer => [layer]) {
    if (!("IntersectionObserver" in window)) return;
    const watcher = new IntersectionObserver(entries => {
      entries.forEach(entry => whom(entry.target).forEach(el => el.classList.toggle("is-resting", !entry.isIntersecting)));
    }, { rootMargin: "240px 0px" });
    layers.forEach(layer => watcher.observe(layer));
  }

  /* Holds: each section of the deep stays on screen until it has been read.
     A held part pins in the middle of the screen while you keep scrolling,
     and the scroll position plays its content: the command groups page
     through, the loop stages light one by one, the ledger rows light up and
     the figures count, the wiki groups arrive. Scrolling back up plays it
     backwards. A part is held only when it fits on the screen, so tall
     content scrolls normally. On a phone that leaves the loop and the
     figures. `extra` is the length in windows. `moves` are the parts of it
     in which something is on its way, see follower. */

  const HOLDS = [
    { zone: "#language", parts: [".section-head", ".lang-grid"], extra: 1.65, play: playLanguage, moves: [[0, 0.1]] },
    { zone: "#inside", parts: [".section-head", ".loop-figure"], extra: 1.45, play: playLoop, moves: [0, 0.2, 0.4, 0.6].map(at => [at, at + 0.08]), phone: true },
    { zone: "#evidence", parts: [".section-head", ".evidence-grid"], extra: 1.15, play: playEvidence, moves: [[0, 0.66]] },
    { zone: "#evidence", parts: [".evidence-figures"], extra: 0.85, play: playFigures, moves: [[0, 0.56]], phone: true, wide: false },
    { zone: "#wiki", parts: [".section-head", ".wiki-grid"], extra: 0.65, play: playWiki, moves: [[0, 0.6]] },
  ];

  /* When each of n parts begins, if the last one begins at `last`. */
  const step = (p, n, last) => Math.min(n - 1, Math.floor(share(p, 0, last) * (n - 1) + 0.0001));

  function playLanguage(stage, p) {
    ink($(".section-head .sc-mark", stage), share(p, 0.02, 0.1));
    const tabs = $all('[role="tab"]', stage);
    if (!tabs.length) return;
    const i = step(p, tabs.length, 0.64);
    if (stage.dataset.step !== String(i)) {
      stage.dataset.step = String(i);
      if (tabs[i].getAttribute("aria-selected") !== "true") tabs[i].click();
    }
  }

  /* One marker goes from stage to stage, and the one before goes out. */
  function playLoop(stage, p) {
    const loop = $(".loop-figure", stage);
    const items = $all("li", stage);
    put($("ol", loop), "--draw", share(p, 0, 0.8).toFixed(3));
    const active = step(p, items.length, 0.6);
    items.forEach((li, i) => {
      li.classList.toggle("is-lit", i <= active);
      li.classList.toggle("is-active", i === active);
      ink($(".sc-mark", li), i === active ? share(p, i * 0.2 + 0.03, i * 0.2 + 0.08) : 0);
    });
  }

  function playEvidence(stage, p) {
    ink($(".section-head .sc-mark", stage), share(p, 0.02, 0.1));
    const rows = $all(".identity-ledger > div", stage);
    const lit = Math.ceil(share(p, 0, 0.5) * rows.length);
    rows.forEach((row, i) => {
      row.classList.toggle("is-on", i < lit);
      row.classList.toggle("is-now", i === lit - 1 && p < 0.6);
    });
    playFigures(stage, p, 0.1);
  }

  function playFigures(stage, p, from = 0) {
    $all(".figure", stage).forEach((figure, i) => {
      const value = $(".value", figure);
      const text = value.dataset.final || value.textContent.trim();
      value.dataset.final = text;
      const target = Number(text.replace(/,/g, ""));
      if (!Number.isFinite(target)) return;
      const t = share(p, from + i * 0.1, from + i * 0.1 + 0.26);
      const n = Math.round(target * (1 - Math.pow(1 - t, 3)));
      say(value, t >= 1 ? text : text.includes(",") ? n.toLocaleString("en-US") : String(n));
      figure.classList.toggle("is-on", t > 0);
      figure.classList.toggle("is-now", t > 0 && t < 1);
    });
  }

  function playWiki(stage, p) {
    const groups = $all(".wiki-group", stage);
    /* A fraction of a pixel is not a step yet. */
    const lit = Math.ceil(share(p, 0, 0.6) * groups.length - 0.01);
    groups.forEach((group, i) => {
      group.classList.toggle("is-on", i < lit);
      group.classList.toggle("is-now", i === lit - 1 && p < 0.75);
    });
  }

  function initHolds() {
    const holds = [];
    HOLDS.forEach(spec => {
      const zone = $(spec.zone);
      const parts = zone ? spec.parts.map(sel => $(sel, zone)) : [];
      if (!parts.length || parts.some(part => !part)) return;
      const track = document.createElement("div");
      track.className = "hold-track";
      const stage = document.createElement("div");
      stage.className = "hold-stage";
      const meter = document.createElement("span");
      meter.className = "hold-meter";
      meter.setAttribute("aria-hidden", "true");
      parts[0].before(track);
      track.append(stage);
      parts.forEach(part => stage.append(part));
      stage.append(meter);
      holds.push({ phone: false, wide: true, ...spec, track, stage, meter, head: parts.length > 1 ? parts[0] : null, on: false, follow: follower(spec.moves) });
    });
    if (!holds.length) return;

    /* Command groups differ in length; reserve the tallest so the stage
       does not jump while the groups page through. */
    function reserve() {
      const panels = $all(".grammar-panel");
      if (!panels.length) return;
      const box = panels[0].parentElement, hidden = panels.map(panel => panel.hidden);
      box.classList.remove("has-panel-min");
      panels.forEach(panel => { panel.hidden = false; });
      box.style.setProperty("--panel-min", `${Math.max(...panels.map(panel => panel.offsetHeight))}px`);
      panels.forEach((panel, i) => { panel.hidden = hidden[i]; });
      box.classList.add("has-panel-min");
    }

    function layout() {
      const h = windowHeight(), wide = window.innerWidth >= 700;
      /* Hold heading and content together when they fit, if need be with less space between
         their lines. Only when that is still too high, hold the content alone and let the
         heading scroll past first. */
      const inside = ({ head, stage, track }, yes) => {
        if (head && (head.parentElement === stage) !== yes) yes ? stage.prepend(head) : track.before(head);
        return stage.offsetHeight;
      };
      holds.forEach(hold => {
        const { track, stage } = hold;
        let height;
        for (const [head, tight] of [[true, false], [true, true], [false, false], [false, true]]) {
          stage.classList.toggle("is-tight", tight);
          if ($(".grammar-panel", stage)) reserve();
          height = inside(hold, head || !hold.head);
          if (height <= h - 48) break;
        }
        const on = DEEP.matches && (wide ? hold.wide : hold.phone) && height <= h - 48;
        /* A scene that stops in the middle shows its end. */
        if (hold.on && !on) hold.play(stage, 1);
        hold.shown = null;
        hold.on = on;
        track.classList.toggle("holds", on);
        if (!hold.on) {
          inside(hold, true);
          if (stage.classList.contains("is-tight")) {
            stage.classList.remove("is-tight");
            if ($(".grammar-panel", stage)) reserve();
          }
          $all(".sc-mark", stage).forEach(mark => ink(mark, 1));
          return;
        }
        track.style.setProperty("--tall", `${height}px`);
        track.style.setProperty("--extra", hold.extra);
        hold.span = Math.max(1, track.offsetHeight - height);
        hold.top = parseFloat(getComputedStyle(stage).top) || 0;
      });
      window.dispatchEvent(new Event("scubadive:layout"));
    }

    const measure = () => holds.map(hold => hold.on && hold.track.getBoundingClientRect());
    function update(places) {
      let busy = false;
      holds.forEach((hold, i) => {
        const r = places[i];
        if (!hold.on || !r) return;
        const p = hold.follow((hold.top - r.top) / hold.span, hold.span, r.top < innerHeight && r.bottom > 0);
        /* A scene that shows the same place again has nothing to change. */
        if (p !== hold.shown) {
          hold.shown = p;
          put(hold.meter, "--hold", p.toFixed(3));
          hold.play(hold.stage, p);
        }
        busy ||= hold.follow.busy;
      });
      if (busy) schedule();
    }
    const schedule = () => inFrame(measure, update);

    /* The page keeps its height meanwhile. Near its end, Firefox and Safari would move the
       scroll as soon as it gets shorter. */
    function settle() {
      document.body.style.minHeight = `${document.body.offsetHeight}px`;
      layout();
      document.body.style.minHeight = "";
      update(measure());
    }
    settle();
    let resizeFrame = null;
    const later = () => {
      if (!resizeFrame) resizeFrame = requestAnimationFrame(() => { resizeFrame = null; settle(); });
    };
    window.addEventListener("resize", later);
    DEEP.addEventListener("change", later);
    document.fonts?.ready.then(settle);
    window.addEventListener("scroll", schedule, { passive: true });
    onRest(() => { holds.forEach(hold => hold.follow.rest()); schedule(); });
    window.addEventListener("beforeprint", () => holds.forEach(hold => {
      if (!hold.on) return;
      hold.play(hold.stage, 1);
      hold.shown = null;
    }));
    window.addEventListener("afterprint", schedule);
  }

  /* Scroll reveal: below the top of the page, each section comes in as you
     reach it, and goes back as you scroll up past it, so the page reads the
     same in both directions. Two-column parts slide in from their own side:
     the left column from the left, the right column from the right. Lists
     arrive one item after another, the module bars fill and the evidence
     figures count up each time they come in. Nothing is hidden without the
     script or when reduced motion is requested. */

  const REVEAL = [
    [".section .section-head > div > *", "left"],
    [".section .section-head > p", "right"],
    [".run-index li", "left"],
    [".run-step", "right"],
    [".outcomes li", "right"],
    [".limits > div", "left"],
    [".grammar-note", "left"],
    [".grammar-tabs", "right"],
    [".grammar-panel:not([hidden])", "right"],
    [".loop-figure li", "up"],
    [".loop-notes p", "up"],
    [".module-table tbody tr", "row"],
    [".identity-ledger > div", "left"],
    [".evidence-link", "left"],
    [".figure", "right"],
    [".evidence-meta", "right"],
    [".wiki-group h3", "up"],
    [".wiki-group li", "up"],
  ];

  function countFigure(figure) {
    if (figure.closest(".holds")) return;
    const value = $(".value", figure);
    if (!value || value.dataset.counting) return;
    const text = value.dataset.final || value.textContent.trim();
    value.dataset.final = text;
    const target = Number(text.replace(/,/g, ""));
    if (!Number.isFinite(target) || target === 0) return;
    value.dataset.counting = "1";
    figure.classList.add("is-now");
    const grouped = text.includes(",");
    const start = performance.now();
    const length = Math.min(1400, 500 + target / 6);
    function step(now) {
      if (!figure.classList.contains("is-in")) {
        delete value.dataset.counting;
        value.textContent = text;
        figure.classList.remove("is-now");
        return;
      }
      const t = Math.min(1, (now - start) / length);
      const n = Math.round(target * (1 - Math.pow(1 - t, 3)));
      value.textContent = grouped ? n.toLocaleString("en-US") : String(n);
      if (t < 1) requestAnimationFrame(step);
      else {
        value.textContent = text;
        delete value.dataset.counting;
        figure.classList.remove("is-now");
      }
    }
    requestAnimationFrame(step);
  }

  function initReveal() {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    if (!("IntersectionObserver" in window)) return;
    const items = [];
    REVEAL.forEach(([selector, side]) => {
      $all(selector).filter(el => !el.closest("[hidden]")).forEach(el => {
        el.dataset.from = side;
        el.classList.add("reveal");
        items.push(el);
      });
    });
    if (!items.length) return;
    root.classList.add("has-reveal");
    /* How fast the page goes, in pixels a millisecond. Somebody who scrolls fast, or jumps,
       waits for nothing: what is about to come up is there already. */
    let speed = 0, was = window.scrollY, at = performance.now();
    window.addEventListener("scroll", () => {
      const now = performance.now();
      speed = Math.abs(window.scrollY - was) / Math.max(1, now - at);
      was = window.scrollY;
      at = now;
    }, { passive: true });
    const observer = new IntersectionObserver(entries => {
      const counts = new Map();
      entries.forEach(entry => {
        const el = entry.target;
        if (entry.isIntersecting) {
          /* What comes up together comes in one after the other. */
          const group = el.parentElement;
          const i = counts.get(group) || 0;
          counts.set(group, i + 1);
          el.style.setProperty("--i", String(Math.min(i, 12)));
          el.classList.toggle("is-quick", speed > 1 || entry.boundingClientRect.top < innerHeight * 0.7);
          el.classList.add("is-in");
          if (el.classList.contains("figure")) countFigure(el);
        } else if (entry.boundingClientRect.top > 0) {
          /* Left through the bottom edge: the reader scrolled back up past
             it, so it slides back out and plays again on the way down.
             Items that leave through the top stay in place. */
          el.classList.remove("is-in");
        }
      });
    }, { rootMargin: "0px 0px -2% 0px" });
    const ahead = new IntersectionObserver(entries => {
      if (speed > 1) entries.forEach(entry => entry.isIntersecting && entry.target.classList.add("is-quick", "is-in"));
    }, { rootMargin: "0px 0px 80% 0px" });
    items.forEach(el => {
      observer.observe(el);
      if (!el.classList.contains("figure")) ahead.observe(el);
    });
    initScrub();
  }

  /* Scroll-linked parts: they follow the scroll position itself, in both
     directions, instead of playing once.
     - The loop figure draws its dashed track and lights each stage as the
       figure crosses the screen.
     - The list of steps marks the step you are reading and fills its
       rail as you go through the steps.
     - Each section heading drifts a little slower than the page, so the
       depth tags read as a layer above the text.
     - The swells of the thermocline close up as they cross the screen.
     - The far rocks of the sea floor rise behind the near ones.
     One passive scroll listener, at most one update per frame, and only
     custom properties and classes change. */

  function initScrub() {
    const vh = () => window.innerHeight || 1;
    const clamp = n => Math.max(0, Math.min(1, n));
    const loop = $(".loop-figure");
    const loopItems = loop ? $all("li", loop) : [];
    const index = $(".run-index");
    const indexItems = index ? $all("li", index) : [];
    const steps = $all(".run-step");
    const runSteps = $(".run-steps");
    const heads = $all(".section .section-head");
    const cline = $(".thermocline");
    const rocks = $(".sea-floor");
    const track = loop && $("ol", loop);
    /* Each heading with the plates behind it, which drift with it. */
    const drifting = heads.map(head => ({ head, grounds: $(":scope > .grounds", head.closest(".section")), by: 0 }));

    function measure() {
      const h = vh(), box = el => el.getBoundingClientRect();
      const found = { h };
      if (loop && !loop.closest(".holds")) found.loop = box(loop);
      if (index && runSteps) {
        /* The first step lights up as it comes in, and each other one when it gets to the
           top, where its link leads. */
        found.current = steps.findLastIndex((step, i) => topOf(step) < (i ? Math.min(200, h * 0.3) : h * 0.5));
        /* The rail fills down to the marker of the step you are reading. */
        const li = indexItems[found.current];
        found.fill = li ? (li.offsetTop + li.offsetHeight / 2) / Math.max(1, index.clientHeight) : 0;
      }
      found.heads = heads.map(head => (head.closest(".holds") ? null : box(head)));
      if (cline) found.cline = topOf(cline);
      if (rocks) found.rocks = topOf(rocks);
      return found;
    }

    function update({ h, loop: r, current, fill, heads: places, cline: water, rocks: floor }) {
      if (r) {
        const p = clamp((h * 0.85 - r.top) / (h * 0.5));
        put(track, "--draw", p.toFixed(3));
        loopItems.forEach((li, i) => li.classList.toggle("is-lit", p >= (i + 0.5) / loopItems.length));
      }
      if (index && runSteps) {
        indexItems.forEach((li, i) => li.classList.toggle("is-current", i === current));
        put(index, "--progress", clamp(fill).toFixed(3));
      }
      drifting.forEach((part, i) => {
        const { head, grounds } = part, r = places[i];
        if (!r) {
          part.by = 0;
          head.style.removeProperty("--drift-y");
          return;
        }
        if (r.bottom < -100 || r.top > h + 100) return;
        /* The place of the heading has its last drift in it. Without that, one step finds the
           drift where the heading comes to rest. */
        part.by = Number(((r.top - part.by + r.height / 2 - h / 2) * -0.08 / 1.08).toFixed(1)) || 0;
        put(head, "--drift-y", `${part.by}px`);
        /* Not on the section: every part of it would get a new style. */
        if (grounds) put(grounds, "--drift-y", `${part.by}px`);
      });
      if (cline) put(cline, "--open", ((1 - clamp((h * 0.98 - water) / (h * 0.62))) ** 2).toFixed(3));
      if (rocks && floor - h < h) put(rocks, "--below", clamp((floor - h + 100) / (h * 0.5)).toFixed(3));
    }

    const schedule = () => inFrame(measure, update);
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    root.classList.add("has-scrub");
    update(measure());
  }

  /* The first swell of the thermocline is the edge of what comes up over the walkthrough,
     and dots of Flame glow above it. scene.js draws them. It also keeps the reader at the
     same place when a phone is turned or the window gets another size. */
  function initEdge() {
    const edge = document.createElement("div");
    edge.className = "run-edge";
    $("#run")?.prepend(edge);
    import("./scene.js").then(scene => {
      chase = scene.chase;
      scene.glow(edge);
      scene.stay($all(".site-header, .hero, .section, .story-grid, .hold-track, .site-footer"));
    }).catch(() => { /* A page from file:// loads no modules. */ });
  }

  function init() {
    initCells();
    initMotion();
    initWalkthrough();
    initDepthGauge();
    initSonar();
    initRays();
    initSun();
    initCrew();
    initGrounds();
    initSeaLife();
    initBubbles();
    /* The scroll picks the tabs, so they work before the scenes do. */
    wireTabs(".grammar-tabs", ".grammar-panel");
    initHolds();
    initReveal();
    initCopyButtons();
    initBench();
    initFocus();
    initPaper();
    initEdge();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
