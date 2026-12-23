(() => {
  "use strict";

  const root = document.documentElement;

  function $(selector, scope) {
    return (scope || document).querySelector(selector);
  }

  function $all(selector, scope) {
    return Array.from((scope || document).querySelectorAll(selector));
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
    let scenario, index, timer, submenu;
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

    function show(next) {
      window.clearTimeout(submenu);
      index = next;
      const step = scenario.steps[index];
      const last = index === scenario.steps.length - 1;
      const view = step?.view || "editor";
      viewport.dataset.view = view;
      if (step) {
        const [x, y] = step.pointer;
        cursor.style.transform = `translate(${x}px, ${y}px)`;
        if (view === "pdf" && playing && !reduced.matches) {
          viewport.dataset.view = "formats";
          submenu = window.setTimeout(() => { viewport.dataset.view = view; }, 720);
        }
      }
      $("#bench-command").textContent = step ? step.actions.map(a => a.command).join(" · ") : "Ready";
      $("#bench-counter").textContent = `Step ${index + 1} of ${scenario.steps.length}`;
      $("#bench-result").textContent = step?.result || "Press Play to start the walkthrough.";
      $("#bench-step").textContent = last ? "First step" : "Next step";
      $all("button", tape).forEach((button, i) => {
        button.setAttribute("aria-current", i === index ? "step" : "false");
      });
      const progress = (index + 1) / scenario.steps.length;
      viewport.style.setProperty("--progress", progress);
    }

    function schedule() {
      window.clearTimeout(timer);
      if (!playing || document.hidden || !visible) {
        window.clearTimeout(submenu);
        if (viewport.dataset.view === "formats") viewport.dataset.view = "pdf";
        return;
      }
      const last = index === scenario.steps.length - 1;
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
    $("#bench-step").addEventListener("click", () => {
      setPlaying(false);
      show((index + 1) % scenario.steps.length);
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
    const beats = $all(".story-beat", story);
    const viewport = $(".viewport", story);
    const cursor = $(".demo-cursor", viewport);
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
    /* The first beat is active in the markup. It must not slide in while the
       gauge measures where its depth tag stands. */
    let frame, current = beats[0];

    function draw() {
      frame = null;
      const bounds = story.getBoundingClientRect();
      if (bounds.top > innerHeight || bounds.bottom < 0) return;
      const narrow = matchMedia("(max-width: 799px)").matches;
      const line = innerHeight * (narrow ? .77 : .5);
      const beat = beats.find(item => item.getBoundingClientRect().bottom > line) || beats.at(-1);
      if (beat !== current) {
        current?.removeAttribute("data-active");
        current = beat;
        beat.setAttribute("data-active", "");
        viewport.dataset.view = beat.dataset.view;
        cursor.style.transform = `translate(${beat.dataset.x}px, ${beat.dataset.y}px)`;
      }
      const travel = Math.max(1, bounds.height - innerHeight);
      const progress = Math.max(0, Math.min(1, -bounds.top / travel));
      story.style.setProperty("--drift", reduced.matches ? "0px" : `${(progress - .5) * 110}px`);
    }

    function update() {
      if (!frame) frame = requestAnimationFrame(draw);
    }
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    reduced.addEventListener("change", update);
    document.fonts.ready.then(update);
    draw();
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
    const ata = $(".gauge-ata", gauge);
    const deepest = Math.max(...zones.map(z => Number(z.dataset.depth)));
    const sign = document.createElement("span");
    sign.className = "gauge-zone";
    gauge.append(sign);
    let frame, alarm, signTimer, anchors = [];
    let last = { depth: 0, time: performance.now() };
    let shown = null;

    function locate() {
      anchors = zones
        .map(zone => {
          const mark = $(".depth-tag", zone) || zone;
          return {
            zone,
            depth: Number(zone.dataset.depth),
            y: mark.getBoundingClientRect().top + window.scrollY,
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

    function draw() {
      frame = null;
      const { depth, at } = measure();
      const now = performance.now();
      const seconds = Math.max(0.016, (now - last.time) / 1000);
      const ascent = (last.depth - depth) / seconds;
      last = { depth, time: now };
      if (ascent > 30 && depth > 2) {
        gauge.classList.add("is-fast");
        window.clearTimeout(alarm);
        alarm = window.setTimeout(() => gauge.classList.remove("is-fast"), 1400);
      }
      gauge.style.setProperty("--dive", (depth / deepest).toFixed(4));
      readout.textContent = `${String(Math.round(depth)).padStart(2, "0")} m`;
      if (ata) ata.textContent = `${(1 + depth / 10).toFixed(1)} ata`;
      announce(at);
    }

    function update() {
      if (!frame) frame = requestAnimationFrame(draw);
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
    draw();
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

  /* Bubbles rise through the shallow and middle zones, fewer as the water
     gets deeper. Skipped when reduced motion is requested. */

  function initBubbles() {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const counts = { 0: 11, 5: 7, 10: 6, 18: 5, 25: 4, 32: 3, 40: 2 };
    const random = dice(7);
    $all("[data-depth]").forEach(zone => {
      const count = counts[zone.dataset.depth] ?? 3;
      const layer = document.createElement("div");
      layer.className = "bubbles";
      layer.setAttribute("aria-hidden", "true");
      for (let i = 0; i < count; i += 1) {
        const bubble = document.createElement("span");
        const size = 4 + random() * 12;
        bubble.style.setProperty("--x", `${(random() * 96 + 2).toFixed(1)}%`);
        bubble.style.setProperty("--s", `${size.toFixed(1)}px`);
        bubble.style.setProperty("--d", `${(9 + random() * 10 + (16 - size) * 0.4).toFixed(1)}s`);
        bubble.style.setProperty("--delay", `${(-random() * 18).toFixed(1)}s`);
        bubble.style.setProperty("--sway", `${(6 + random() * 14).toFixed(0)}px`);
        layer.append(bubble);
      }
      zone.prepend(layer);
    });
  }

  /* Sea life changes with depth: a school of small fish at the surface,
     reef fish in the shallows, a turtle and a mid-water school further down,
     then jellyfish, lanternfish and an anglerfish in the dark. Every sprite
     is drawn here as flat plates: a fill, an edge, a few inner lines and
     hatching on the shaded side. The style sheet gives them their colours.
     They face right. Each one keeps to open water, where no words run, so it is
     always whole, or behind a part that you can see. Skipped when reduced motion
     is requested; layers pause while out of view. */

  const SPRITES = {
    minnow: {
      box: "0 0 40 17",
      body: '<path class="plate tail" d="M10.5 8.5 1.5 2.2 4.4 8.5 1.5 14.8Z"/><path class="plate" d="M18 3.6 23 .8 27.5 3.2Z"/><path class="plate" d="M38.5 8.5C33 3 20 1.6 9.5 8.5 20 15.4 33 14 38.5 8.5Z"/><path class="edge" d="M13.5 8.2H29"/><circle class="white" cx="33" cy="7.4" r="1.2"/>',
    },
    reef: {
      box: "0 0 84 58",
      body: '<path class="fold tail" d="M17 29 2 13C5.5 23 5.5 35 2 45Z"/><path class="fold" d="M28 11C32 3 40 1 48 3L46 7.5 56 5 55 9 62 9.5 58 14Z"/><path class="fold" d="M34 48C38 55 45 57 52 54L50 46Z"/><path class="skin" d="M80 30C75 14 57 6 41 8 26 10 16 19 14 29 16 40 26 49 41 51 57 53 75 45 80 30Z"/><path class="band" d="M53 7.9C48 15 46.5 23 48 30.5 49 38 48 45 45.5 51.4L55.5 51C58.5 44 59.5 37 58 30.5 56.5 23 57.5 15.5 62 9.7Z"/><path class="band" d="M23 13.6C20 18 19 23.5 19.3 29 19.6 35 21 40 23.5 44.6L27.3 47C25 41 24 35 24 29 24 22.5 25 16.5 27.5 11.6Z"/><path class="fold" d="M42 31C36 33 31 38 30 44 36 43 42 40 45 35Z"/><path class="ink" d="M41 34 34 40.5M43.5 36 38 40.5"/><path class="ink" d="M79 33.5 71 34.5"/><circle class="hollow" cx="69" cy="24" r="4"/><circle class="white" cx="70" cy="23" r="1.4"/>',
    },
    tang: {
      box: "0 0 74 50",
      body: '<path class="white tail" d="M14 25 2 10 6.5 25 2 40Z"/><path class="shade" d="M19 14C27 3 48 1 62 13L58 17H20Z"/><path class="line" d="M27 13 25 8M34 11.5 32.5 5.5M41 11 40.5 4.5M48 11.5 49 5.5M54.5 13 57 9"/><path class="shade" d="M19 36C27 47 48 49 62 37L58 33H20Z"/><path class="line" d="M27 37 25 42M34 38.5 32.5 44.5M41 39 40.5 45.5M48 38.5 49 44.5M54.5 37 57 41"/><path class="plate" d="M71 26C65 11 41 6 23 15.5 16 19 12.5 22 12.5 25 12.5 28 16 31 23 34.5 41 44 65 40 71 26Z"/><path class="hollow" d="M61 17C50 10.5 32 11.5 19 22.5L30 24C38 17.5 48 17.5 55 21.5 50 22 44 24 41 28 49 27.5 57 25 61 17Z"/><path class="edge" d="M56 27C54.5 31 54.5 34 56 37.5"/><circle class="white" cx="62.5" cy="23" r="1.8"/>',
    },
    turtle: {
      box: "0 0 176 132",
      body: '<path class="shade" d="M52 43 36 28C27 22 16 20 6 23 11 32 20 41 31 47L42 54Z"/><path class="line" d="M41 37 32 44M32 28.5 23 38M22 23.5 15 32"/><path class="shade" d="M52 89 36 104C27 110 16 112 6 109 11 100 20 91 31 85L42 78Z"/><path class="line" d="M41 95 32 88M32 103.5 23 94M22 108.5 15 100"/><path class="shade" d="M34 60 17 66 34 72Z"/><g class="flipper"><path class="plate" d="M131 48C137 38 137 27 130 18 121 8 104 1.5 84 2 93 8 100 14 104 21 107 27 108 33 107 39Z"/><path class="edge" d="M131 48C137 38 137 27 130 18 121 8 104 1.5 84 2"/><path class="line" d="M109 34 134.5 31M106 25.5 129 17M100 14.5 117 8.5M121 33 118 21M113 23 108 11.5"/></g><g class="flipper back"><path class="plate" d="M131 84C137 94 137 105 130 114 121 124 104 130.5 84 130 93 124 100 118 104 111 107 105 108 99 107 93Z"/><path class="line" d="M109 98 134.5 101M106 106.5 129 115M100 117.5 117 123.5M121 99 118 111M113 109 108 120.5"/></g><path class="shade" d="M126 54 145 57V75L126 78Z"/><path class="plate" d="M139 54C146 49 157 49 164 55L172 61.5V70.5L164 77C157 83 146 83 139 78 137 70 137 62 139 54Z"/><path class="line" d="M146 51.5 149 60 158 62V70L149 72 146 80.5M158 62 164 55M158 70 164 77M158 66H172"/><circle class="white" cx="160.5" cy="56.8" r="2"/><circle class="white" cx="160.5" cy="75.2" r="2"/><path class="plate" d="M133.6 71.9 130.2 83.2 123.7 92.8 114.4 99.8 103.1 103.8 90.5 104.7 77.5 102.7 64.9 98.4 53.4 92.5 43.3 85.5 34.9 77.9 29.7 70V62L34.9 54.1 43.3 46.5 53.4 39.5 64.9 33.6 77.5 29.3 90.5 27.3 103.1 28.2 114.4 32.2 123.7 39.2 130.2 48.8 133.6 60.1Z"/><path class="hatch" d="M115.1 77L119.1 84.6M110.3 75.3L116.8 87.4M107.6 77.4L114 89.5M104.9 79.6L111.3 91.6M102.5 82.3L108.5 93.6M104.5 93.3L105.3 94.9M99.4 79.6L102.2 84.9M93.8 76.3L104 95.5M91 78.3L100.6 96.4M88.3 80.4L97 96.8M85.5 82.5L93.3 97.1M84.8 88.3L89.6 97.4M84.1 94.3L85.6 97.1M82 79.9L83.9 83.5M76 75.9L83.3 89.5M73.1 77.6L82.7 95.6M70.2 79.3L79 96M67.6 81.8L74.4 94.5M66 86L69.7 92.9M64.6 77.7L66.1 80.5M58.7 73.8L64.5 84.8M55.4 74.9L62.9 89M52.1 75.9L58.2 87.4M49.7 78.6L52.2 83.3"/><path class="line" d="M125.6 71 122.8 80.5 117.3 88.5 109.6 94.4 100.1 97.7 89.5 98.5 78.5 96.8 67.9 93.2 58.3 88.2 49.8 82.3 42.8 76 38.4 69.3V62.7L42.8 56 49.8 49.7 58.3 43.8 67.9 38.8 78.5 35.2 89.5 33.5 100.1 34.3 109.6 37.6 117.3 43.5 122.8 51.5 125.6 61ZM133.6 71.9 125.6 71M130.2 83.2 122.8 80.5M123.7 92.8 117.3 88.5M114.4 99.8 109.6 94.4M103.1 103.8 100.1 97.7M90.5 104.7 89.5 98.5M77.5 102.7 78.5 96.8M64.9 98.4 67.9 93.2M53.4 92.5 58.3 88.2M43.3 85.5 49.8 82.3M34.9 77.9 42.8 76M29.7 70 38.4 69.3M29.7 62 38.4 62.7M34.9 54.1 42.8 56M43.3 46.5 49.8 49.7M53.4 39.5 58.3 43.8M64.9 33.6 67.9 38.8M77.5 29.3 78.5 35.2M90.5 27.3 89.5 33.5M103.1 28.2 100.1 34.3M114.4 32.2 109.6 37.6M123.7 39.2 117.3 43.5M130.2 48.8 122.8 51.5M133.6 60.1 125.6 61"/><path class="line" d="M124 60.5 117 55 110 58 101.8 51.5 93.5 57 84.8 50.5 76 57.5 67.5 52.5 59 59.5 51 57 43 62.5M124 71.5 117 77 110 74 101.8 80.5 93.5 75 84.8 81.5 76 74.5 67.5 79.5 59 72.5 51 75 43 69.5M124 60.5V71.5M110 58V74M93.5 57V75M76 57.5V74.5M59 59.5V72.5M43 62.5V69.5M117 55 120.3 47.1M117 77 120.3 84.9M101.8 51.5 104.7 35.5M101.8 80.5 104.7 96.5M84.8 50.5 83.1 34.2M84.8 81.5 83.1 97.8M67.5 52.5 63.1 41M67.5 79.5 63.1 91M51 57 47.2 51.8M51 75 47.2 80.2"/><path class="edge" d="M29.7 66V62L34.9 54.1 43.3 46.5 53.4 39.5 64.9 33.6 77.5 29.3 90.5 27.3 103.1 28.2 114.4 32.2 123.7 39.2 130.2 48.8 133.6 60.1V66"/>',
    },
    ray: {
      box: "0 0 260 170",
      body: '<path class="edge tail" d="M96 85H2"/><path class="shade" d="M112 77 90 85 112 93Z"/><path class="plate" d="M234 70C224 58 206 50 188 41 163 29 140 13 104 2 120 19 130 36 129 52 127 66 117 75 98 80V90C117 95 127 104 129 118 130 134 120 151 104 168 140 157 163 141 188 129 206 120 224 112 234 100Z"/><path class="hatch" d="M131.5 120 124 153.5M137 119 134 149.5M142.5 118 143 146M148 117 151.5 141.5M153.5 116 159.5 137M159 115 167 133M164.5 113.5 174.5 129.5M170 112 182 126"/><path class="line" d="M226 85H112M198 66C176 57 150 41 126 19M186 71C166 64 146 53 130.5 37M172 75C156 71 141 65 128.5 56M198 104C176 113 150 129 126 151M186 99C166 106 146 117 130.5 133M172 95C156 99 141 105 128.5 114"/><path class="white" d="M221 70 184 50C191 58 195 66 196 75L210 79Z"/><path class="white" d="M221 100 184 120C191 112 195 104 196 95L210 91Z"/><path class="edge" d="M234 70C224 58 206 50 188 41 163 29 140 13 104 2"/><path class="plate" d="M228 65C238 58 250 57 259 63 252 65 246 69 243 76L232 77Z"/><path class="plate" d="M228 105C238 112 250 113 259 107 252 105 246 101 243 94L232 93Z"/><path class="plate" d="M222 68 236 71 242 79V91L236 99 222 102C227 91 227 79 222 68Z"/><path class="line" d="M236 71V99"/><circle class="white" cx="229.5" cy="74.5" r="1.8"/><circle class="white" cx="229.5" cy="95.5" r="1.8"/>',
    },
    jelly: {
      box: "0 0 80 132",
      body: '<g class="tentacles"><path class="line" d="M12 44C6 62 18 78 10 98 7 107 9 114 12 120M23 46C18 66 28 82 21 108M57 46C62 66 52 82 59 108M68 44C74 62 62 78 70 98 73 107 71 114 68 120"/><path class="plate" d="M31 42C26 54 35 62 29 74 25 82 33 90 30 102 38 92 34 84 38 74 42 64 35 56 39 44Z"/><path class="plate" d="M49 42C54 54 45 62 51 74 55 82 47 90 50 102 42 92 46 84 42 74 38 64 45 56 41 44Z"/></g><g class="bell"><path class="plate" d="M4 42C2 16 20 3 40 3 60 3 78 16 76 42L69 48 61.5 42 54.5 49 47.5 42.5 40 50 32.5 42.5 25.5 49 18.5 42 11 48Z"/><path class="line" d="M40 3V42M40 3C28 10 22 24 25.5 42M40 3C52 10 58 24 54.5 42M40 3C20 7 9 22 11 42M40 3C60 7 71 22 69 42M8 30C24 37 56 37 72 30"/><path class="edge" d="M4 42C2 16 20 3 40 3 60 3 78 16 76 42"/></g>',
    },
    lantern: {
      box: "0 0 48 20",
      body: '<path class="shade tail" d="M12 10 1.5 2.5 5 10 1.5 17.5Z"/><path class="shade" d="M21 4.2 27 .8 31 3.8Z"/><path class="shade" d="M46.5 10C41 3 24 1.5 11 10 24 18.5 41 17 46.5 10Z"/><path class="line" d="M15 9.8H33"/><g class="lights"><circle cx="17.5" cy="12.7" r="1.1"/><circle cx="22.5" cy="13.9" r="1.1"/><circle cx="27.5" cy="14.3" r="1.1"/><circle cx="32.5" cy="13.9" r="1.1"/><circle cx="37" cy="12.7" r="1.1"/><circle cx="39.5" cy="8" r="1.9"/></g>',
    },
    angler: {
      box: "0 0 236 172",
      body: '<g class="tail"><path class="shade" d="M44 92 8 62 14 80 4 92 14 106 8 124Z"/><path class="line" d="M40 90 16 76M40 92H8M40 94 16 108"/></g><path class="shade" d="M74 52 82 30 90 46 101 26 108 42 120 26 124 42Z"/><path class="shade" d="M70 134 78 156 92 142 102 160 112 146Z"/><path class="plate" d="M190 80C186 58 166 42 138 38 104 34 66 48 40 84V100C62 134 98 154 136 152 164 150 188 140 206 118L200 104 150 106 138 96 150 84Z"/><path class="hollow" d="M191 80 150 84 138 96 150 107 201 104C202 95 198 86 191 80Z"/><path class="white" d="M153 83.7 156 95.5 160.5 83ZM165 82.5 168.5 97.5 173 81.7ZM177.5 81.3 180.8 95 185 80.6Z"/><path class="white" d="M158.5 106.5 162.5 93.5 166.5 106ZM171 105.7 175 90 179.5 105.3ZM183.5 105 188.5 87.5 192.5 104.7ZM194.5 104.5 197.5 93.5 200.5 104Z"/><path class="shade" d="M138 96 150 107 201 104 207 118C190 140 166 150 138 152 152 142 152 120 138 96Z"/><path class="hatch" d="M160 112 150 146M170 111.5 160 145M180 111 170 141M190 110 180 135M199 110 190 127"/><path class="line" d="M62 74C72 66 84 60 96 57M58 86C66 80 74 76 82 74M60 108C70 118 82 126 96 130M58 98C66 104 74 109 82 111"/><path class="shade" d="M104 92C94 88 82 90 74 98 82 108 94 112 106 108Z"/><path class="line" d="M101 95 82 95M102 100H78M102 105 84 104"/><path class="edge" d="M190 80C186 58 166 42 138 38 104 34 66 48 40 84"/><path class="edge" d="M150 84 191 80M150 107 201 104"/><circle class="hollow" cx="152" cy="63" r="8"/><circle class="white" cx="154" cy="62" r="3"/><path class="edge" d="M140 38C146 12 176 2 204 26"/><g class="lure"><circle class="ring" cx="207" cy="30" r="12"/><circle class="ring" cx="207" cy="30" r="19"/><circle class="ring" cx="207" cy="30" r="27"/></g><circle class="flame" cx="207" cy="30" r="6.5"/>',
    },
  };

  /* Per zone: what lives there. school = fish swimming as one group. from =
     where a swimmer is when its zone first comes into view, as a share of the
     width of the window. up = how far a jellyfish has risen. The style sheet
     gives each swimmer its lane, in this order: --lane-1, --lane-2 and so on. */
  const SEA = {
    0: [
      { kind: "minnow", school: 12, size: 30, from: 0.05 },
      { kind: "minnow", school: 7, size: 25, from: 0.3, left: true },
      { kind: "minnow", school: 5, size: 19, from: 0.7, far: true },
    ],
    5: [
      { kind: "reef", size: 102, from: 0.2, tint: "flame" },
      { kind: "reef", size: 64, from: 0.66, left: true },
      { kind: "tang", size: 76, from: 0.08 },
      { kind: "tang", size: 42, from: 0.4, left: true, far: true },
      { kind: "minnow", school: 8, size: 25, from: 0.24 },
    ],
    10: [
      { kind: "turtle", size: 190, from: 0.16, slow: true },
      { kind: "minnow", school: 9, size: 27, from: 0.55, left: true, tint: "deep", far: true },
    ],
    18: [
      { kind: "minnow", school: 14, size: 38, from: 0.6, left: true, tint: "deep" },
      { kind: "ray", size: 260, from: 0.3, slow: true },
    ],
    25: [
      { kind: "jelly", size: 100, up: 0.8 },
      { kind: "jelly", size: 70, up: 0.62 },
      { kind: "jelly", size: 50, up: 0.42 },
      { kind: "lantern", school: 6, size: 38, from: 0.08 },
    ],
    32: [
      { kind: "lantern", school: 7, size: 40, from: 0.58, left: true },
      { kind: "lantern", school: 4, size: 28, from: 0.2, far: true },
      { kind: "jelly", size: 84, up: 0.6 },
    ],
    40: [
      { kind: "angler", size: 230, from: 0.24, slow: true },
      { kind: "lantern", school: 5, size: 36, from: 0.62, left: true },
      { kind: "lantern", school: 3, size: 26, from: 0.6, far: true },
    ],
  };

  /* Width and shape go into custom properties, so the style sheet can draw
     the same animals smaller on a phone. */
  function shape(kind, size) {
    const [, , w, h] = SPRITES[kind].box.split(" ").map(Number);
    return `--w:${size}px;--r:${(h / w).toFixed(3)}`;
  }

  function sprite(kind) {
    return `<svg class="critter ${kind}" viewBox="${SPRITES[kind].box}" aria-hidden="true" focusable="false">${SPRITES[kind].body}</svg>`;
  }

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
    const layers = [];
    $all("[data-depth]").forEach(zone => {
      const plan = SEA[zone.dataset.depth];
      if (!plan) return;
      const layer = document.createElement("div");
      layer.className = "sealife";
      layer.setAttribute("aria-hidden", "true");
      let lane = 0;
      plan.forEach(item => {
        const jelly = item.kind === "jelly";
        const pace = jelly ? 38 : (item.slow ? 70 : item.school ? 44 : 52) * (item.far ? 1.5 : 1);
        const time = pace + random() * 18;
        /* A swimmer comes from outside the window and leaves on the other side. */
        const off = Math.max(240, item.size + 20), way = innerWidth + off + 40;
        const done = jelly ? item.up : (item.left ? innerWidth + 40 - item.from * innerWidth : item.from * innerWidth + off) / way;
        const animal = document.createElement("span");
        animal.style.setProperty("--d", `${time.toFixed(1)}s`);
        animal.style.setProperty("--delay", `${(-done * time).toFixed(1)}s`);
        if (jelly) {
          animal.className = "drifter";
          animal.style.cssText += shape("jelly", item.size);
          animal.innerHTML = sprite("jelly");
        } else {
          animal.className = `swimmer${item.left ? " to-left" : ""}${item.far ? " far" : ""}${item.tint ? ` tint-${item.tint}` : ""}`;
          animal.style.setProperty("--y", `var(--lane-${lane += 1})`);
          animal.style.setProperty("--off", `${off}px`);
          /* A school bobs as one wave from its head to its tail, so neighbours
             keep their distance. */
          const bob = (2.4 + random() * 1.8).toFixed(2), phase = random() * 3;
          animal.innerHTML = (item.school ? stream(item.school, roll) : [[0, 0]]).map(([x, y]) => {
            const lag = (-phase - x * 0.24).toFixed(2);
            const size = item.school ? item.size * (0.85 + random() * 0.3) : item.size;
            return `<span class="fish" style="--dx:${(x * item.size).toFixed(0)}px;--dy:${(y * item.size).toFixed(0)}px;--bob:${bob}s;--lag:${lag}s;${shape(item.kind, size.toFixed(0))}">${sprite(item.kind)}</span>`;
          }).join("");
        }
        layer.append(animal);
      });
      zone.prepend(layer);
      layers.push(layer);
    });
    pauseOutOfView(layers);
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
            pieces.push({ from: tip + (from - tip) * slim, to: tip + (to - tip) * slim, tip, top: y, bottom: y + long, joined, dim: Math.round(at(zone.dim) * 10) / 10 });
          }
          y += long + at(zone.gap) * (0.4 + noise(id, band, i, n, 3) * 1.2);
        }
      }
    });
    return pieces;
  }

  function initRays() {
    const zones = $all("[data-depth]").filter(zone => Number(zone.dataset.depth) < 25);
    if (!zones.length) return;
    const layer = (name, parts) => zones.map(zone => {
      const el = document.createElement("div");
      el.className = name;
      el.setAttribute("aria-hidden", "true");
      el.innerHTML = parts;
      zone.prepend(el);
      return el;
    });
    const rays = layer("rays", Object.keys(FAN).map(set => `<i class="${set}"></i>`).join(""));
    const surface = document.createElement("div");
    surface.className = "undersurface";
    surface.setAttribute("aria-hidden", "true");
    surface.innerHTML = '<div class="plane"><i></i><i></i></div>';
    zones[0].prepend(surface);
    const guides = layer("guide-light", "<i></i>");
    const floor = $("#inside") || zones.at(-1).nextElementSibling;
    const token = name => getComputedStyle(root).getPropertyValue(name).trim();
    let drawn = "";

    /* A set is one picture that the browser only has to turn. */
    function paint(el, paths) {
      const w = el.offsetWidth, h = el.offsetHeight;
      const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">${paths}</svg>`;
      el.style.backgroundImage = paths ? `url("data:image/svg+xml,${encodeURIComponent(svg)}")` : "none";
    }

    function place() {
      const pageTop = zone => Math.round(zone.getBoundingClientRect().top + scrollY);
      const tops = zones.map(pageTop);
      const edges = [...tops.slice(1), floor ? pageTop(floor) : document.body.scrollHeight];
      const key = [innerWidth, innerHeight, ...tops, ...edges].join();
      if (key === drawn) return;
      drawn = key;
      const cline = ($(".thermocline")?.offsetHeight || 0) * 0.74;
      const sun = { x: Math.round(-innerWidth * 0.12), y: Math.round(-innerHeight * 0.5) };
      /* The Flame shaft is the main one that stays on the screen longest. */
      const guide = FAN.main.shafts.find(([angle]) => across(sun, angle, edges.at(-1)) < innerWidth * 0.96) || FAN.main.shafts.at(-1);
      const pieces = Object.entries(FAN).map(([set, { shafts, steep }], s) => {
        const fan = innerWidth < 700 ? [...shafts, ...steep] : shafts;
        return [set, fan.filter(shaft => shaft !== guide).flatMap(([angle, half], i) => breakShaft(s * 20 + i, angle, half, sun, edges, cline))];
      });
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
        const point = (x, y) => `${(x + 240).toFixed(1)} ${(y - top + 120).toFixed(1)}`;
        const seen = pieces => pieces.filter(q => q.bottom > top - 120 && q.top < bottom + 120 && across(sun, q.to, q.bottom) > -240 && across(sun, q.to, q.top) < innerWidth + 240);
        /* The outline of a piece. A whole shaft has square ends. A blade that
           joins it runs out in a point over half of its length, and a loose
           piece is a kite, widest at a third of the way down. */
        const outline = (q, left, right, middle) => {
          const at = share => q.top + (q.bottom - q.top) * share;
          const ends = q.whole ? [[left, 0], [right, 0], [right, 1], [left, 1]]
            : q.joined ? [[left, 0], [right, 0], [right, 0.5], [middle, 1], [left, 0.5]]
            : [[middle, 0], [right, 0.34], [middle, 1], [left, 0.34]];
          return `M${ends.map(([x, share]) => point(x(at(share)), at(share))).join("L")}Z`;
        };
        pieces.forEach(([set, parts]) => {
          const steps = new Map();
          seen(parts).forEach(q => steps.set(q.dim, (steps.get(q.dim) || "") + outline(q, ...[q.from, q.to, q.tip].map(angle => y => across(sun, angle, y)))));
          paint($(`.${set}`, rays[n]), [...steps].map(([dim, d]) => `<path fill="${white}" fill-opacity="${(FAN[set].tone * dim).toFixed(4)}" d="${d}"/>`).join(""));
        });
        const d = seen(flame).map(q => outline(q, ...[-1, 1, 0].map(side => y => across(sun, guide[0], y) + side * Math.min(thin(y), (q.bottom - q.top) / 30)))).join("");
        paint($("i", guides[n]), d && `<path fill="${accent}" d="${d}"/>`);
      });
    }
    let frame;
    const schedule = () => {
      if (!frame) frame = requestAnimationFrame(() => { frame = null; place(); });
    };
    place();
    window.addEventListener("resize", schedule);
    window.addEventListener("scubadive:layout", schedule);
    document.fonts?.ready.then(schedule);
    if ("ResizeObserver" in window) new ResizeObserver(schedule).observe(document.body);
    /* Not paused out of view: every slice must keep the same swing phase or
       the rays would break at section edges. Transforms are cheap. */
    requestAnimationFrame(lockToSwell);
  }

  /* Words keep a ground of canvas, so no bubble and no Flame crosses them while
     they are read. In the deep zones the style sheet sets it. Here one plate
     lies behind each block of words: above the bubbles and the Flame shaft, and
     below the pale shafts, which cross it as a thin film. */

  const WORDS = ".depth-tag, h1, h2, h3, p, .folio, .run-steps a, .outcomes li, .btn";

  function initGrounds() {
    const grounds = $all("[data-depth]").filter(zone => Number(zone.dataset.depth) < 18).map(zone => {
      const layer = document.createElement("div");
      layer.className = "grounds";
      layer.setAttribute("aria-hidden", "true");
      $(":scope > .guide-light", zone).after(layer);
      return { zone, layer };
    });

    /* The lines that the words of an element cover, inside the zone. A reveal
       moves the element, so its place comes from the layout. */
    function lines(el, zone) {
      let x = 0, y = 0;
      for (let node = el; node && node !== zone; node = node.offsetParent) { x += node.offsetLeft; y += node.offsetTop; }
      const range = document.createRange(), own = el.getBoundingClientRect();
      range.selectNodeContents(el);
      return [...range.getClientRects()].filter(r => r.width > 2).map(r => ({
        left: x + r.left - own.left, right: x + r.right - own.left, top: y + r.top - own.top, bottom: y + r.bottom - own.top,
      }));
    }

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
        const words = $all(WORDS, zone).filter(el => el.offsetParent && !el.closest(".bench, .story-stage, .visually-hidden"));
        /* The heading of a section drifts, and its plates go with it. A plate
           reaches down to a slab that follows, so no scrap of light is left
           between them. */
        layer.innerHTML = [["drifts", true], ["", false]].map(([name, drifts]) => blocks(words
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

  /* One clock for the water: start every surf, ray, ripple and thermocline
     animation at the same moment, so each ray set stays in step with the swell
     it follows and the ray slices stay aligned at section edges. When the page
     opens with motion paused, they all wait at their first frame together. */

  function lockToSwell() {
    if (!document.getAnimations || resting()) return;
    document.getAnimations().forEach(animation => {
      const target = animation.effect && animation.effect.target;
      if (target && target.closest && target.closest(".surf, .rays, .guide-light, .undersurface, .thermocline")) animation.startTime = 0;
    });
  }

  function pauseOutOfView(layers) {
    if (!("IntersectionObserver" in window)) return;
    const watcher = new IntersectionObserver(entries => {
      entries.forEach(entry => entry.target.classList.toggle("is-resting", !entry.isIntersecting));
    }, { rootMargin: "240px 0px" });
    layers.forEach(layer => watcher.observe(layer));
  }

  /* Holds: the deeper the dive, the longer each section stays on screen.
     A held part pins in the middle of the screen while you keep scrolling,
     and the scroll position plays its content: the command groups page
     through, the loop stages light one by one, the ledger rows light up and
     the figures count, the wiki groups arrive. Hold length grows with
     depth. Scrolling back up plays it backwards. A part is held only when it
     fits on the screen, so tall content and phones scroll normally. */

  const HOLDS = [
    { zone: "#language", parts: [".section-head", ".lang-grid"], extra: 1.1, play: playLanguage },
    { zone: "#inside", parts: [".section-head", ".loop-figure"], extra: 1.3, play: playLoop },
    { zone: "#evidence", parts: [".section-head", ".evidence-grid"], extra: 1.5, play: playEvidence },
    { zone: "#wiki", parts: [".section-head", ".wiki-grid"], extra: 1.0, play: playWiki },
  ];

  function playLanguage(stage, p) {
    const tabs = $all('[role="tab"]', stage);
    if (!tabs.length) return;
    const i = Math.min(tabs.length - 1, Math.floor(p * tabs.length));
    if (stage.dataset.step !== String(i)) {
      stage.dataset.step = String(i);
      if (tabs[i].getAttribute("aria-selected") !== "true") tabs[i].click();
    }
  }

  function playLoop(stage, p) {
    const loop = $(".loop-figure", stage);
    const items = $all("li", stage);
    loop.style.setProperty("--draw", Math.min(1, p * 1.15).toFixed(3));
    const active = Math.min(items.length - 1, Math.floor(p * items.length));
    items.forEach((li, i) => {
      li.classList.toggle("is-lit", i <= active);
      li.classList.toggle("is-active", i === active);
    });
  }

  function playEvidence(stage, p) {
    const rows = $all(".identity-ledger > div", stage);
    const lit = Math.ceil(Math.min(1, p * 1.4) * rows.length);
    rows.forEach((row, i) => {
      row.classList.toggle("is-on", i < lit);
      row.classList.toggle("is-now", i === lit - 1 && p < 0.9);
    });
    $all(".figure", stage).forEach((figure, i) => {
      const value = $(".value", figure);
      const text = value.dataset.final || value.textContent.trim();
      value.dataset.final = text;
      const target = Number(text.replace(/,/g, ""));
      if (!Number.isFinite(target)) return;
      const t = Math.max(0, Math.min(1, (p - 0.15 - i * 0.12) / 0.45));
      const n = Math.round(target * (1 - Math.pow(1 - t, 3)));
      value.textContent = t >= 1 ? text : text.includes(",") ? n.toLocaleString("en-US") : String(n);
      figure.classList.toggle("is-on", t > 0);
      figure.classList.toggle("is-now", t > 0 && t < 1);
    });
  }

  function playWiki(stage, p) {
    const groups = $all(".wiki-group", stage);
    /* A fraction of a pixel is not a step yet. */
    const lit = Math.ceil(Math.min(1, p * 1.25) * groups.length - 0.01);
    groups.forEach((group, i) => {
      group.classList.toggle("is-on", i < lit);
      group.classList.toggle("is-now", i === lit - 1 && p < 0.9);
    });
  }

  function initHolds() {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const holds = [];
    HOLDS.forEach(spec => {
      const zone = $(spec.zone);
      const container = zone && $(":scope > .container", zone);
      const parts = container ? spec.parts.map(sel => $(`:scope > ${sel}`, container)) : [];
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
      holds.push({ ...spec, zone, track, stage, head: parts[0], on: false });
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
      const h = window.innerHeight;
      const wide = window.innerWidth >= 700;
      holds.forEach(hold => {
        /* Hold heading and content together when they fit; otherwise hold
           the content alone and let the heading scroll past first. */
        const head = hold.head;
        if (head.parentElement !== hold.stage) hold.stage.prepend(head);
        hold.track.style.height = "";
        let height = hold.stage.offsetHeight;
        if (height > h - 48) {
          hold.track.before(head);
          height = hold.stage.offsetHeight;
        }
        hold.on = wide && height <= h - 48;
        hold.zone.classList.toggle("is-held", hold.on);
        if (!hold.on) {
          if (head.parentElement !== hold.stage) hold.stage.prepend(head);
          hold.stage.style.top = "";
          return;
        }
        hold.span = Math.round(h * hold.extra);
        hold.top = Math.max(24, Math.round((h - height) / 2));
        hold.track.style.height = `${height + hold.span}px`;
        hold.stage.style.top = `${hold.top}px`;
      });
      window.dispatchEvent(new Event("scubadive:layout"));
    }

    let frame = null;
    function update() {
      frame = null;
      holds.forEach(hold => {
        if (!hold.on) return;
        const r = hold.track.getBoundingClientRect();
        const p = Math.max(0, Math.min(1, (hold.top - r.top) / hold.span));
        hold.stage.style.setProperty("--hold", p.toFixed(3));
        hold.play(hold.stage, p);
      });
    }
    const schedule = () => {
      if (!frame) frame = requestAnimationFrame(update);
    };

    const settle = () => { reserve(); layout(); update(); };
    settle();
    let resizeFrame = null;
    window.addEventListener("resize", () => {
      if (!resizeFrame) resizeFrame = requestAnimationFrame(() => { resizeFrame = null; settle(); });
    });
    document.fonts?.ready.then(settle);
    window.addEventListener("scroll", schedule, { passive: true });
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
    [".loop-figure figcaption", "up"],
    [".fixture-note", "up"],
    [".module-table tbody tr", "row"],
    [".identity-ledger > div", "left"],
    [".evidence-link", "left"],
    [".figure", "right"],
    [".evidence-meta", "right"],
    [".wiki-group h3", "up"],
    [".wiki-group li", "up"],
  ];

  function countFigure(figure) {
    if (figure.closest(".is-held")) return;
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
      const found = $all(selector).filter(el => !el.closest("[hidden]"));
      const counts = new Map();
      found.forEach(el => {
        const group = el.parentElement;
        const i = counts.get(group) || 0;
        counts.set(group, i + 1);
        el.style.setProperty("--i", String(Math.min(i, 12)));
        el.dataset.from = side;
        el.classList.add("reveal");
        items.push(el);
      });
    });
    if (!items.length) return;
    root.classList.add("has-reveal");
    const observer = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        const el = entry.target;
        if (entry.isIntersecting) {
          el.classList.add("is-in");
          if (el.classList.contains("figure")) countFigure(el);
        } else if (entry.boundingClientRect.top > 0) {
          /* Left through the bottom edge: the reader scrolled back up past
             it, so it slides back out and plays again on the way down.
             Items that leave through the top stay in place. */
          el.classList.remove("is-in");
        }
      });
    }, { rootMargin: "0px 0px -8% 0px" });
    items.forEach(el => observer.observe(el));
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
    let frame = null;

    function update() {
      frame = null;
      const h = vh();
      if (loop && !loop.closest(".is-held")) {
        const r = loop.getBoundingClientRect();
        const p = clamp((h * 0.85 - r.top) / (h * 0.5));
        loop.style.setProperty("--draw", p.toFixed(3));
        loopItems.forEach((li, i) => li.classList.toggle("is-lit", p >= (i + 0.5) / loopItems.length));
      }
      if (index && runSteps) {
        let current = -1;
        steps.forEach((step, i) => {
          if (step.getBoundingClientRect().top < h * 0.5) current = i;
        });
        indexItems.forEach((li, i) => li.classList.toggle("is-current", i === current));
        /* The rail fills down to the marker of the step you are reading. */
        const li = indexItems[current];
        const fill = li ? (li.offsetTop + li.offsetHeight / 2) / Math.max(1, index.clientHeight) : 0;
        index.style.setProperty("--progress", clamp(fill).toFixed(3));
      }
      heads.forEach(head => {
        if (head.closest(".is-held")) {
          head.style.removeProperty("--drift-y");
          return;
        }
        const r = head.getBoundingClientRect();
        if (r.bottom < -100 || r.top > h + 100) return;
        const drift = `${((r.top + r.height / 2 - h / 2) * -0.08).toFixed(1)}px`;
        head.style.setProperty("--drift-y", drift);
        /* Not on the section: every part of it would get a new style. */
        $(":scope > .grounds", head.closest(".section"))?.style.setProperty("--drift-y", drift);
      });
      if (cline) {
        const p = clamp((h * 0.98 - cline.getBoundingClientRect().top) / (h * 0.62));
        cline.style.setProperty("--open", ((1 - p) ** 2).toFixed(3));
      }
      if (rocks) {
        const below = rocks.getBoundingClientRect().top - h;
        if (below < h) rocks.style.setProperty("--below", clamp((below + 100) / (h * 0.5)).toFixed(3));
      }
    }

    const schedule = () => {
      if (!frame) frame = requestAnimationFrame(update);
    };
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    root.classList.add("has-scrub");
    update();
  }

  function init() {
    initMotion();
    initDepthGauge();
    initSonar();
    initRays();
    initGrounds();
    initSeaLife();
    initBubbles();
    initHolds();
    initReveal();
    initCopyButtons();
    initBench();
    initWalkthrough();
    wireTabs(".grammar-tabs", ".grammar-panel");
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
