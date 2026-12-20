(function (global) {
  "use strict";

  function mount(hostEl, bundle, store) {
    const ROUNDS = (bundle && bundle.rounds) || [];
    const T = ROUNDS.length;
    const lastId = T > 0 && ROUNDS[T - 1].round_id !== undefined ? ROUNDS[T - 1].round_id : Math.max(1, T);

    hostEl.innerHTML = `
      <div class="tl-controls">
        <div class="tl-btn-group">
          <button type="button" class="tl-btn tl-play" id="klens-btn-play" aria-label="Play or pause">▶</button>
          <button type="button" class="tl-btn" id="klens-btn-prev" aria-label="Previous round">◀</button>
          <button type="button" class="tl-btn" id="klens-btn-next" aria-label="Next round">▶</button>
          <button type="button" class="tl-btn tl-spoken" id="klens-btn-prev-spoken" hidden title="Previous spoken turn"><span class="lbl-full">◀ Spoken</span><span class="lbl-short">◀ Spk</span></button>
          <button type="button" class="tl-btn tl-spoken" id="klens-btn-next-spoken" hidden title="Next spoken turn"><span class="lbl-full">Spoken ▶</span><span class="lbl-short">Spk ▶</span></button>
        </div>
        <div class="tl-meta-group">
          <span class="tl-round-readout" id="klens-tl-round">R1 / R${lastId}</span>
          <span class="tl-pivot-chip" id="klens-tl-pivot" hidden>PIVOT</span>
          <span class="tl-range-chip" id="klens-tl-range" hidden></span>
          <button type="button" class="tl-clear-range" id="klens-tl-clear-range" hidden>Clear Range</button>
        </div>
        <button type="button" class="tl-btn tl-speed" id="klens-btn-speed" title="Playback speed">1.0×</button>
      </div>
      <div class="tl-track-wrap">
        <svg class="tl-fisheye-svg" aria-hidden="true"></svg>
        <div class="tl-hover-pill" hidden></div>
        <input
          type="range"
          class="klens-range-scrubber"
          id="klens-round-slider"
          min="0"
          max="${Math.max(0, T - 1)}"
          step="1"
          value="${Math.max(0, T - 1)}"
          aria-label="Deliberation round timeline"
        />
      </div>
    `;

    const playBtn = hostEl.querySelector("#klens-btn-play");
    const prevBtn = hostEl.querySelector("#klens-btn-prev");
    const nextBtn = hostEl.querySelector("#klens-btn-next");
    const prevSpkBtn = hostEl.querySelector("#klens-btn-prev-spoken");
    const nextSpkBtn = hostEl.querySelector("#klens-btn-next-spoken");
    const roundReadout = hostEl.querySelector("#klens-tl-round");
    const pivotChip = hostEl.querySelector("#klens-tl-pivot");
    const rangeChip = hostEl.querySelector("#klens-tl-range");
    const clearRangeBtn = hostEl.querySelector("#klens-tl-clear-range");
    const speedBtn = hostEl.querySelector("#klens-btn-speed");
    const svgEl = hostEl.querySelector(".tl-fisheye-svg");
    const hoverPill = hostEl.querySelector(".tl-hover-pill");
    const sliderEl = hostEl.querySelector("#klens-round-slider");

    let colEdges = [];
    let dragAnchorIdx = null;
    let dragCurrentIdx = null;
    let dragStartedShift = false;
    let dragStartX = 0;

    function rateColor(rate) {
      if (rate >= 0.008) return "#10b981";
      if (rate <= -0.008) return "#f43f5e";
      return "#f59e0b";
    }

    function xToRoundIndex(normX) {
      if (T <= 1 || colEdges.length < 2) return 0;
      const x = Math.max(0, Math.min(0.999999, normX));
      let lo = 0;
      let hi = T - 1;
      while (lo <= hi) {
        const mid = (lo + hi) >> 1;
        if (x < colEdges[mid]) hi = mid - 1;
        else if (x >= colEdges[mid + 1]) lo = mid + 1;
        else return mid;
      }
      return Math.max(0, Math.min(T - 1, lo));
    }

    function render() {
      const st = store.getState();
      const idx = st.time.now;
      const rObj = ROUNDS[idx] || {};
      const rId = rObj.round_id !== undefined ? rObj.round_id : idx + 1;

      playBtn.textContent = st.isPlaying ? "❚❚" : "▶";
      playBtn.classList.toggle("active", st.isPlaying);
      speedBtn.textContent = `${st.speedMult.toFixed(1)}×`;

      const hasFocus = st.focus.length > 0;
      prevSpkBtn.hidden = !hasFocus;
      nextSpkBtn.hidden = !hasFocus;

      roundReadout.textContent = `R${rId} / R${lastId}`;
      pivotChip.hidden = !rObj.is_pivot;

      if (st.time.range) {
        const ra = ROUNDS[st.time.range[0]];
        const rb = ROUNDS[st.time.range[1]];
        const idA = ra && ra.round_id !== undefined ? ra.round_id : st.time.range[0] + 1;
        const idB = rb && rb.round_id !== undefined ? rb.round_id : st.time.range[1] + 1;
        rangeChip.hidden = false;
        rangeChip.textContent = `R${idA}–R${idB}`;
        clearRangeBtn.hidden = false;
      } else {
        rangeChip.hidden = true;
        clearRangeBtn.hidden = true;
      }

      sliderEl.max = String(Math.max(0, T - 1));
      sliderEl.value = String(idx);
      const pct = T > 1 ? (idx / (T - 1)) * 100 : 100;
      sliderEl.style.setProperty("--pct", `${pct.toFixed(1)}%`);
      sliderEl.setAttribute("aria-valuetext", `Round ${rId} of ${lastId}`);

      if (T === 0) {
        svgEl.innerHTML = "";
        return;
      }

      const w = Math.max(240, svgEl.clientWidth || 600);
      const h = Math.max(20, svgEl.clientHeight || 22);
      svgEl.setAttribute("viewBox", `0 0 ${w} ${h}`);

      const temporal = global.KLensDoi
        ? global.KLensDoi.computeTemporalDoi(bundle, st)
        : ROUNDS.map((r, i) => ({
            roundIndex: i,
            roundId: r.round_id || i + 1,
            weight: 1 / T,
            pinned: i === idx || Boolean(r.is_pivot),
            focusActive: false,
            isPivot: Boolean(r.is_pivot),
            hasAlerts: false,
          }));

      colEdges = new Array(T + 1);
      colEdges[0] = 0;
      let acc = 0;
      for (let t = 0; t < T; t++) {
        acc += temporal[t].weight;
        colEdges[t + 1] = t === T - 1 ? 1.0 : acc;
      }

      const rates = ROUNDS.map((r) => (r.rate_r !== undefined ? r.rate_r : r.rate || 0));
      const maxRate = Math.max(0.05, ...rates.map((v) => Math.abs(v)));
      const midY = h * 0.56;
      const focusColor =
        hasFocus && store.speakerById.get(st.focus[0])
          ? store.speakerById.get(st.focus[0]).color || "#38bdf8"
          : "#38bdf8";

      const parts = [];
      parts.push(
        `<line x1="0" y1="${midY.toFixed(1)}" x2="${w}" y2="${midY.toFixed(1)}" stroke="rgba(148,163,184,0.22)" stroke-width="1"/>`
      );

      const range =
        dragAnchorIdx !== null && dragCurrentIdx !== null && dragAnchorIdx !== dragCurrentIdx
          ? [Math.min(dragAnchorIdx, dragCurrentIdx), Math.max(dragAnchorIdx, dragCurrentIdx)]
          : st.time.range;

      if (range) {
        const rx0 = colEdges[range[0]] * w;
        const rx1 = colEdges[range[1] + 1] * w;
        parts.push(
          `<rect x="${rx0.toFixed(1)}" y="1" width="${Math.max(2, rx1 - rx0).toFixed(1)}" height="${(h - 2).toFixed(1)}" rx="3" fill="rgba(56,189,248,0.16)" stroke="#38bdf8" stroke-width="1"/>`
        );
      }

      for (let t = 0; t < T; t++) {
        const row = temporal[t];
        const x0 = colEdges[t] * w;
        const x1 = colEdges[t + 1] * w;
        const cw = Math.max(1.2, x1 - x0);
        const cx = (x0 + x1) * 0.5;
        const r = rates[t];
        const bh = Math.max(2.2, (Math.abs(r) / maxRate) * (h * 0.38));
        const by = r >= 0 ? midY - bh : midY;
        const col = t === 0 ? "#475569" : rateColor(r);
        const barW = Math.max(1.2, Math.min(cw * 0.72, 16));
        const op = t <= idx ? 0.92 : 0.34;

        parts.push(
          `<rect x="${(cx - barW * 0.5).toFixed(1)}" y="${by.toFixed(1)}" width="${barW.toFixed(1)}" height="${bh.toFixed(1)}" rx="${barW > 4 ? 1.5 : 0.6}" fill="${col}" opacity="${op}"/>`
        );

        if (row.focusActive) {
          parts.push(
            `<rect x="${(cx - Math.max(1.2, barW * 0.35)).toFixed(1)}" y="1.5" width="${Math.max(2.4, barW * 0.7).toFixed(1)}" height="3.2" rx="1" fill="${focusColor}"/>`
          );
        }

        if (row.isPivot) {
          parts.push(
            `<polygon points="${cx.toFixed(1)},1 ${(cx + 3.2).toFixed(1)},4.2 ${cx.toFixed(1)},7.4 ${(cx - 3.2).toFixed(1)},4.2" fill="#fbbf24" stroke="#0b1220" stroke-width="0.6"/>`
          );
        }

        if (row.hasAlerts) {
          parts.push(
            `<circle cx="${cx.toFixed(1)}" cy="${(h - 2.6).toFixed(1)}" r="2" fill="#f43f5e"/>`
          );
        }

        if (cw >= 16 && Math.abs(t - idx) <= 3) {
          const ac = ROUNDS[t].active_count || 0;
          const dots = Math.min(ac, 4);
          for (let d = 0; d < dots; d++) {
            const dx = cx - ((dots - 1) * 3.2) / 2 + d * 3.2;
            parts.push(`<circle cx="${dx.toFixed(1)}" cy="${(h - 3).toFixed(1)}" r="1.2" fill="#94a3b8" opacity="0.75"/>`);
          }
        }
      }

      const curX = ((colEdges[idx] + colEdges[idx + 1]) * 0.5) * w;
      parts.push(
        `<line x1="${curX.toFixed(1)}" y1="0" x2="${curX.toFixed(1)}" y2="${h}" stroke="#38bdf8" stroke-width="2"/>`
      );
      parts.push(
        `<circle cx="${curX.toFixed(1)}" cy="${midY.toFixed(1)}" r="3.4" fill="#f8fafc" stroke="#38bdf8" stroke-width="1.5"/>`
      );

      svgEl.innerHTML = parts.join("");
    }

    function clientToIndex(clientX) {
      const rect = svgEl.getBoundingClientRect();
      if (rect.width <= 0) return 0;
      const norm = (clientX - rect.left) / rect.width;
      return xToRoundIndex(norm);
    }

    svgEl.addEventListener("pointerdown", (e) => {
      if (T === 0) return;
      const idx = clientToIndex(e.clientX);
      dragAnchorIdx = idx;
      dragCurrentIdx = idx;
      dragStartedShift = e.shiftKey;
      dragStartX = e.clientX;
      try {
        svgEl.setPointerCapture(e.pointerId);
      } catch (_) {}
      if (!e.shiftKey) {
        store.setRound(idx, true);
      }
    });

    svgEl.addEventListener("pointermove", (e) => {
      if (T === 0) return;
      const idx = clientToIndex(e.clientX);
      const rObj = ROUNDS[idx];
      if (rObj) {
        const rId = rObj.round_id !== undefined ? rObj.round_id : idx + 1;
        const rate = rObj.rate_r !== undefined ? rObj.rate_r : rObj.rate || 0;
        const rect = svgEl.getBoundingClientRect();
        hoverPill.hidden = false;
        hoverPill.textContent = `R${rId} · ${(rate * 100 >= 0 ? "+" : "") + (rate * 100).toFixed(1)}%${rObj.is_pivot ? " · Pivot" : ""}`;
        const lx = Math.max(46, Math.min(rect.width - 46, e.clientX - rect.left));
        hoverPill.style.left = `${lx.toFixed(1)}px`;
      }

      if (dragAnchorIdx === null) return;
      dragCurrentIdx = idx;
      if (dragStartedShift || Math.abs(e.clientX - dragStartX) > 10) {
        render();
      } else {
        store.setRound(idx, true);
      }
    });

    svgEl.addEventListener("pointerup", (e) => {
      if (dragAnchorIdx === null) return;
      const idx = clientToIndex(e.clientX);
      const draggedEnough = dragStartedShift || Math.abs(e.clientX - dragStartX) > 10;
      if (draggedEnough && idx !== dragAnchorIdx) {
        store.setRange([dragAnchorIdx, idx]);
      } else {
        store.setRound(idx, true);
      }
      dragAnchorIdx = null;
      dragCurrentIdx = null;
      try {
        svgEl.releasePointerCapture(e.pointerId);
      } catch (_) {}
      render();
    });

    svgEl.addEventListener("pointerleave", () => {
      hoverPill.hidden = true;
    });

    sliderEl.addEventListener("input", () => {
      store.setRound(parseFloat(sliderEl.value), true);
    });

    playBtn.addEventListener("click", () => store.togglePlay());
    prevBtn.addEventListener("click", () => store.setRound(Math.max(0, store.getState().time.now - 1), true));
    nextBtn.addEventListener("click", () => store.setRound(Math.min(T - 1, store.getState().time.now + 1), true));
    prevSpkBtn.addEventListener("click", () => store.stepSpoken(-1));
    nextSpkBtn.addEventListener("click", () => store.stepSpoken(1));
    clearRangeBtn.addEventListener("click", () => store.setRange(null));
    speedBtn.addEventListener("click", () => {
      const cur = store.getState().speedMult;
      const next = cur === 1.0 ? 2.0 : cur === 2.0 ? 0.5 : 1.0;
      store.setSpeed(next);
    });

    store.subscribe((_st, meta) => {
      if (meta.hoverOnly) return;
      render();
    });

    const ro = new ResizeObserver(() => render());
    ro.observe(svgEl);

    render();

    return { render };
  }

  global.KLensTimeline = {
    mount,
  };
})(window);
