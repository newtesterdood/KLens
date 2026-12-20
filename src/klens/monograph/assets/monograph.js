(function () {
  "use strict";

  const DATA = window.__KLENS_MONOGRAPH__ || {};
  const STORY = DATA.story || { beats: [] };
  const RECEIPT = DATA.receipt || {};
  let STREAM_ROUNDS = Array.isArray(DATA.stream_rounds) ? DATA.stream_rounds.slice() : [];
  let BEATS = Array.isArray(STORY.beats) ? STORY.beats.slice() : [];

  let activeIdx = 0;
  let streamMode = false;
  let streamPlaying = false;
  let streamTimer = null;
  let streamRoundCursor = STREAM_ROUNDS.length > 0 ? STREAM_ROUNDS.length : 1;
  let lightboxZoom = 1.0;
  let activeWs = null;
  let scrollLockUntil = 0;

  const beatEls = () => Array.from(document.querySelectorAll(".story-beat"));
  const plateEls = () => Array.from(document.querySelectorAll(".plate-frame"));
  const pipEls = () => Array.from(document.querySelectorAll(".scrubber-pip"));
  const railLinks = () => Array.from(document.querySelectorAll(".beat-rail a"));

  const stagePlateId = document.getElementById("stage-plate-id");
  const stagePlateHeading = document.getElementById("stage-plate-heading");
  const stageCaption = document.getElementById("stage-caption");
  const prevBtn = document.getElementById("btn-prev-beat");
  const nextBtn = document.getElementById("btn-next-beat");
  const expandBtn = document.getElementById("btn-expand-plate");
  const downloadBtn = document.getElementById("btn-download-svg");
  const streamToggleBtn = document.getElementById("btn-stream-toggle");
  const streamPanel = document.getElementById("stream-panel");
  const streamPlayBtn = document.getElementById("btn-stream-play");
  const streamBackBtn = document.getElementById("btn-stream-back");
  const streamStepBtn = document.getElementById("btn-stream-step");
  const streamLiveBtn = document.getElementById("btn-stream-live");
  const streamSpeedSel = document.getElementById("stream-speed");
  const streamBadge = document.getElementById("stream-cursor-badge");
  const streamFill = document.getElementById("stream-progress-fill");
  const streamFeed = document.getElementById("stream-feed");
  const liveAnnouncer = document.getElementById("live-announcer");

  const lightboxDialog = document.getElementById("lightbox-dialog");
  const lightboxTitle = document.getElementById("lightbox-title");
  const lightboxInner = document.getElementById("lightbox-inner");
  const intakeDialog = document.getElementById("intake-dialog");
  const receiptDialog = document.getElementById("receipt-dialog");

  function announce(msg) {
    if (!liveAnnouncer) return;
    liveAnnouncer.textContent = "";
    window.setTimeout(function () {
      liveAnnouncer.textContent = msg;
    }, 20);
  }

  function escapeHtml(text) {
    return String(text == null ? "" : text)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function beatUnlockRound(beat, index) {
    const totalR = Math.max(1, STREAM_ROUNDS.length);
    if (beat && Number.isFinite(Number(beat.round_idx))) {
      return Math.max(1, Math.min(totalR, Number(beat.round_idx) + 1));
    }
    const nBeats = Math.max(1, BEATS.length);
    return Math.max(1, Math.min(totalR, Math.ceil(((index + 1) * totalR) / nBeats)));
  }

  function isBeatUnlocked(index) {
    if (!streamMode) return true;
    return beatUnlockRound(BEATS[index], index) <= streamRoundCursor;
  }

  function setActiveBeat(index, opts) {
    const cfg = opts || {};
    const total = BEATS.length;
    if (!total) return;
    const clamped = Math.max(0, Math.min(total - 1, Number(index) || 0));
    if (streamMode && !isBeatUnlocked(clamped)) return;
    activeIdx = clamped;
    const beat = BEATS[activeIdx] || {};

    beatEls().forEach(function (el, idx) {
      el.classList.toggle("is-active", idx === activeIdx);
      el.setAttribute("aria-current", idx === activeIdx ? "step" : "false");
    });

    plateEls().forEach(function (el, idx) {
      el.classList.toggle("is-active", idx === activeIdx);
    });

    pipEls().forEach(function (btn, idx) {
      btn.classList.toggle("is-active", idx === activeIdx);
      btn.setAttribute("aria-current", idx === activeIdx ? "true" : "false");
    });

    railLinks().forEach(function (link, idx) {
      link.classList.toggle("is-active", idx === activeIdx);
      link.setAttribute("aria-current", idx === activeIdx ? "true" : "false");
    });

    const plateTag =
      "PLATE " +
      String(activeIdx + 1).padStart(2, "0") +
      " / " +
      String(total).padStart(2, "0") +
      " · " +
      String(beat.style || "plate").toUpperCase() +
      (beat.panel_id ? " · " + String(beat.panel_id).toUpperCase() : " · BROADSHEET");

    if (stagePlateId) stagePlateId.textContent = plateTag;
    if (stagePlateHeading) stagePlateHeading.textContent = beat.heading || "";
    if (stageCaption) stageCaption.textContent = beat.insight_takeaway || "";

    if (prevBtn) prevBtn.disabled = activeIdx <= 0;
    if (nextBtn) {
      const nextIdx = activeIdx + 1;
      nextBtn.disabled = nextIdx >= total || !isBeatUnlocked(nextIdx);
    }

    if (cfg.scroll) {
      const target = beatEls()[activeIdx];
      if (target) {
        scrollLockUntil = Date.now() + 550;
        const reduced =
          window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        target.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "center" });
      }
    }

    if (cfg.announce !== false) {
      announce("Active beat " + (activeIdx + 1) + " of " + total + ": " + (beat.heading || ""));
    }
  }

  function renderCausalStreamState() {
    const totalR = Math.max(1, STREAM_ROUNDS.length);
    streamRoundCursor = Math.max(1, Math.min(totalR, streamRoundCursor));

    if (streamBadge) {
      streamBadge.textContent =
        "CAUSAL CURTAIN · ROUND R" +
        streamRoundCursor +
        " / R" +
        totalR +
        (streamRoundCursor >= totalR ? " (SEALED)" : " (LIVE REPLAY)");
    }
    if (streamFill) {
      streamFill.style.inlineSize = String(Math.round((streamRoundCursor / totalR) * 100)) + "%";
    }

    let highestUnlocked = 0;
    beatEls().forEach(function (el, idx) {
      const unlockAt = beatUnlockRound(BEATS[idx], idx);
      const unlocked = !streamMode || unlockAt <= streamRoundCursor;
      el.classList.toggle("is-veiled", !unlocked);
      const banner = el.querySelector(".beat-veiled-banner");
      if (banner) {
        banner.textContent =
          "Causal Curtain · Unlocks at Round R" +
          unlockAt +
          " (future turns hidden to prevent spoilers)";
      }
      if (unlocked) highestUnlocked = idx;
    });

    pipEls().forEach(function (btn, idx) {
      btn.disabled = streamMode && !isBeatUnlocked(idx);
    });

    if (streamFeed) {
      const slice = STREAM_ROUNDS.slice(0, streamRoundCursor);
      const rows = [];
      for (let i = slice.length - 1; i >= 0; i--) {
        const rd = slice[i];
        const turns = Array.isArray(rd.turns) ? rd.turns : [];
        for (let j = turns.length - 1; j >= 0; j--) {
          const t = turns[j];
          rows.push(
            '<div class="stream-turn">' +
              '<div class="stream-turn-head"><span>' +
              escapeHtml(t.speaker || "Speaker") +
              '</span><span class="stream-turn-round">R' +
              escapeHtml(rd.round_id || i + 1) +
              "</span></div>" +
              "<div>" +
              escapeHtml(t.text || "") +
              "</div></div>"
          );
        }
      }
      streamFeed.innerHTML =
        rows.length > 0
          ? rows.join("")
          : '<div class="stream-turn">No spoken turns recorded in this causal slice yet.</div>';
    }

    if (streamMode) {
      if (!isBeatUnlocked(activeIdx)) {
        setActiveBeat(highestUnlocked, { announce: false });
      } else {
        setActiveBeat(highestUnlocked, { announce: false });
      }
    }
  }

  function stopStreamPlayback() {
    streamPlaying = false;
    if (streamTimer !== null) {
      window.clearInterval(streamTimer);
      streamTimer = null;
    }
    if (streamPlayBtn) streamPlayBtn.textContent = "Play";
  }

  function toggleStreamMode(force) {
    const nextState = typeof force === "boolean" ? force : !streamMode;
    streamMode = nextState;
    if (streamToggleBtn) streamToggleBtn.setAttribute("aria-pressed", streamMode ? "true" : "false");
    if (streamPanel) streamPanel.hidden = !streamMode;
    if (streamMode) {
      streamRoundCursor = 1;
      stopStreamPlayback();
      renderCausalStreamState();
      announce("Causal Stream Replay enabled at Round 1");
    } else {
      stopStreamPlayback();
      streamRoundCursor = Math.max(1, STREAM_ROUNDS.length);
      renderCausalStreamState();
      setActiveBeat(activeIdx, { announce: false });
      announce("Full monograph view restored");
    }
  }

  function startStreamPlayback() {
    if (!streamMode) toggleStreamMode(true);
    const totalR = Math.max(1, STREAM_ROUNDS.length);
    if (streamRoundCursor >= totalR) streamRoundCursor = 1;
    streamPlaying = true;
    if (streamPlayBtn) streamPlayBtn.textContent = "Pause";
    const speed = streamSpeedSel ? Number(streamSpeedSel.value) || 1 : 1;
    const ms = Math.max(450, Math.round(1450 / speed));
    if (streamTimer !== null) window.clearInterval(streamTimer);
    streamTimer = window.setInterval(function () {
      if (streamRoundCursor >= STREAM_ROUNDS.length) {
        stopStreamPlayback();
        return;
      }
      streamRoundCursor += 1;
      renderCausalStreamState();
    }, ms);
  }

  function setupLightDismissFallback() {
    if ("closedBy" in HTMLDialogElement.prototype) return;
    const outside = function (ev, dlg) {
      const r = dlg.getBoundingClientRect();
      return ev.clientX < r.left || ev.clientX > r.right || ev.clientY < r.top || ev.clientY > r.bottom;
    };
    document.querySelectorAll('dialog[closedby="any"]').forEach(function (dlg) {
      let downOut = false;
      dlg.addEventListener("pointerdown", function (ev) {
        downOut = outside(ev, dlg);
      });
      dlg.addEventListener("pointerup", function (ev) {
        if (downOut && outside(ev, dlg)) dlg.close();
      });
    });
  }

  function activeSvgElement() {
    const frame = plateEls()[activeIdx];
    return frame ? frame.querySelector("svg") : null;
  }

  function downloadActiveSvg() {
    const svg = activeSvgElement();
    if (!svg) return;
    const serializer = new XMLSerializer();
    const xml = serializer.serializeToString(svg);
    const blob = new Blob([xml], { type: "image/svg+xml;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const beat = BEATS[activeIdx] || {};
    const a = document.createElement("a");
    a.href = url;
    a.download = (STORY.story_id || "klens_monograph") + "_" + (beat.beat_id || "plate") + ".svg";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.setTimeout(function () {
      URL.revokeObjectURL(url);
    }, 800);
    announce("Downloaded SVG plate");
  }

  function openLightbox() {
    const svg = activeSvgElement();
    if (!svg || !lightboxDialog || !lightboxInner) return;
    const beat = BEATS[activeIdx] || {};
    lightboxZoom = 1.0;
    lightboxInner.innerHTML = "";
    lightboxInner.appendChild(svg.cloneNode(true));
    lightboxInner.style.transform = "scale(1)";
    if (lightboxTitle) {
      lightboxTitle.textContent =
        "Plate " + String(activeIdx + 1).padStart(2, "0") + " — " + (beat.heading || "");
    }
    lightboxDialog.showModal();
  }

  function adjustLightboxZoom(delta, reset) {
    if (!lightboxInner) return;
    lightboxZoom = reset ? 1.0 : Math.max(0.6, Math.min(2.2, lightboxZoom + delta));
    lightboxInner.style.transform = "scale(" + lightboxZoom.toFixed(2) + ")";
    const pctEl = document.getElementById("lightbox-zoom-label");
    if (pctEl) pctEl.textContent = Math.round(lightboxZoom * 100) + "%";
  }

  function parseTranscriptText(rawText) {
    const text = String(rawText || "").trim();
    if (!text) throw new Error("Paste or drop a transcript first.");
    let rawTurns = [];

    if (text.startsWith("{") || text.startsWith("[")) {
      try {
        const parsed = JSON.parse(text);
        if (Array.isArray(parsed)) {
          rawTurns = parsed;
        } else if (Array.isArray(parsed.turns)) {
          rawTurns = parsed.turns;
        } else if (Array.isArray(parsed.messages)) {
          rawTurns = parsed.messages;
        }
      } catch (_) {
        const lines = text.split(/\r?\n/).filter(Boolean);
        rawTurns = lines.map(function (ln) {
          return JSON.parse(ln);
        });
      }
    } else {
      const lines = text.split(/\r?\n/).filter(function (ln) {
        return ln.trim().length > 0;
      });
      lines.forEach(function (ln, idx) {
        const m = ln.match(/^([^:]{1,42}):\s*(.+)$/);
        if (m) {
          rawTurns.push({
            speaker: m[1].trim(),
            text: m[2].trim(),
            round_id: Math.floor(idx / 3) + 1,
          });
        } else {
          rawTurns.push({
            speaker: "Voice " + ((idx % 3) + 1),
            text: ln.trim(),
            round_id: Math.floor(idx / 3) + 1,
          });
        }
      });
    }

    const cleaned = [];
    rawTurns.forEach(function (item, idx) {
      if (!item || typeof item !== "object") return;
      const spk = String(item.speaker || item.author || item.role || "Speaker " + ((idx % 3) + 1)).trim();
      const body = String(item.text || item.content || item.utterance || "").trim();
      if (!body) return;
      const rid = Number.isFinite(Number(item.round_id || item.round))
        ? Math.max(1, Number(item.round_id || item.round))
        : Math.floor(idx / 3) + 1;
      cleaned.push({ speaker: spk, text: body, round_id: rid });
    });

    if (cleaned.length < 2) {
      throw new Error("Could not extract at least 2 valid dialogue turns.");
    }
    return cleaned;
  }

  function buildClientArchivalSvg(title, subtitle, rounds, speakers) {
    const w = 960;
    const h = 620;
    const palette = ["#2A5482", "#246B5A", "#B5761A", "#6B427D", "#BE3F32", "#1F6E75"];
    const maxTurns = Math.max(
      1,
      rounds.reduce(function (acc, r) {
        return Math.max(acc, r.turns.length);
      }, 1)
    );
    const padL = 72;
    const padR = 36;
    const padT = 112;
    const padB = 82;
    const plotW = w - padL - padR;
    const plotH = h - padT - padB;
    const bars = rounds
      .map(function (rd, i) {
        const x = padL + (i / Math.max(1, rounds.length)) * plotW + 6;
        const bw = Math.max(16, plotW / Math.max(1, rounds.length) - 12);
        const bh = Math.max(10, (rd.turns.length / maxTurns) * (plotH * 0.56));
        const y = padT + plotH - bh;
        const uniq = new Set(
          rd.turns.map(function (t) {
            return t.speaker;
          })
        ).size;
        return (
          '<rect x="' +
          x.toFixed(1) +
          '" y="' +
          y.toFixed(1) +
          '" width="' +
          bw.toFixed(1) +
          '" height="' +
          bh.toFixed(1) +
          '" fill="#E9F0F6" stroke="#2A5482" stroke-width="1.2"/>' +
          '<text x="' +
          (x + bw / 2).toFixed(1) +
          '" y="' +
          (y - 8).toFixed(1) +
          '" text-anchor="middle" font-family="JetBrainsMono NF, monospace" font-size="11" fill="#1C1B19">' +
          rd.turns.length +
          "t · " +
          uniq +
          "v</text>" +
          '<text x="' +
          (x + bw / 2).toFixed(1) +
          '" y="' +
          (padT + plotH + 22).toFixed(1) +
          '" text-anchor="middle" font-family="JetBrainsMono NF, monospace" font-size="11" fill="#736D63">R' +
          rd.round_id +
          "</text>"
        );
      })
      .join("");

    const legend = speakers
      .slice(0, 6)
      .map(function (spk, idx) {
        const lx = padL + (idx % 3) * 285;
        const ly = padT + 18 + Math.floor(idx / 3) * 24;
        const col = palette[idx % palette.length];
        return (
          '<circle cx="' +
          lx +
          '" cy="' +
          (ly - 4) +
          '" r="5" fill="' +
          col +
          '"/>' +
          '<text x="' +
          (lx + 12) +
          '" y="' +
          ly +
          '" font-family="Adwaita Sans, sans-serif" font-size="12" fill="#3B3833">' +
          escapeHtml(spk) +
          "</text>"
        );
      })
      .join("");

    return (
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ' +
      w +
      " " +
      h +
      '" width="' +
      w +
      '" height="' +
      h +
      '" role="img" aria-label="' +
      escapeHtml(title) +
      '">' +
      '<rect width="' +
      w +
      '" height="' +
      h +
      '" fill="#FBF9F5"/>' +
      '<line x1="36" y1="28" x2="' +
      (w - 36) +
      '" y2="28" stroke="#1C1B19" stroke-width="2"/>' +
      '<text x="36" y="54" font-family="Noto Serif, serif" font-size="22" font-weight="700" fill="#1C1B19">' +
      escapeHtml(title) +
      "</text>" +
      '<text x="36" y="78" font-family="Adwaita Sans, sans-serif" font-size="12" fill="#736D63">' +
      escapeHtml(subtitle) +
      "</text>" +
      '<rect x="36" y="96" width="' +
      (w - 72) +
      '" height="' +
      (h - 140) +
      '" fill="#FFFFFF" stroke="#D9D2C5" stroke-width="1"/>' +
      legend +
      '<line x1="' +
      padL +
      '" y1="' +
      (padT + plotH) +
      '" x2="' +
      (w - padR) +
      '" y2="' +
      (padT + plotH) +
      '" stroke="#D9D2C5" stroke-width="1"/>' +
      bars +
      '<text x="36" y="' +
      (h - 18) +
      '" font-family="JetBrainsMono NF, monospace" font-size="11" fill="#736D63">' +
      "CLIENT-SIDE ARCHIVAL PREVIEW · RUN `klens monograph` FOR FULL KOOPMAN EDMD LIFTING" +
      "</text></svg>"
    );
  }

  function applyCustomTranscript(turns, customTitle) {
    const byRound = new Map();
    const speakersSet = new Set();
    turns.forEach(function (t) {
      speakersSet.add(t.speaker);
      if (!byRound.has(t.round_id)) byRound.set(t.round_id, []);
      byRound.get(t.round_id).push(t);
    });
    const sortedRounds = Array.from(byRound.keys())
      .sort(function (a, b) {
        return a - b;
      })
      .map(function (rid) {
        return { round_id: rid, turns: byRound.get(rid) };
      });
    const speakers = Array.from(speakersSet);
    STREAM_ROUNDS = sortedRounds;

    const titleEl = document.querySelector(".mast-title");
    const subEl = document.querySelector(".mast-subtitle");
    const resolvedTitle = customTitle || "Live Loaded Transcript Monograph";
    if (titleEl) titleEl.textContent = resolvedTitle;
    if (subEl) {
      subEl.textContent =
        speakers.length +
        " voices · " +
        sortedRounds.length +
        " rounds · " +
        turns.length +
        " turns loaded in browser";
    }

    const svgXml = buildClientArchivalSvg(
      resolvedTitle,
      "Live turn-participation & causal round density across " +
        sortedRounds.length +
        " rounds (" +
        speakers.length +
        " speakers)",
      sortedRounds,
      speakers
    );
    const frame = plateEls()[0];
    if (frame) frame.innerHTML = svgXml;
    streamRoundCursor = sortedRounds.length;
    toggleStreamMode(true);
    setActiveBeat(0, { announce: false });
    announce("Loaded custom transcript with " + turns.length + " turns across " + sortedRounds.length + " rounds");
  }

  function connectLiveWebSocket(url) {
    const statusEl = document.getElementById("ws-status");
    const btn = document.getElementById("btn-ws-connect");
    if (activeWs) {
      activeWs.close();
      activeWs = null;
      if (statusEl) statusEl.textContent = "Disconnected from live stream.";
      if (btn) btn.textContent = "Connect Stream";
      return;
    }
    if (!url || !/^wss?:\/\//i.test(url)) {
      if (statusEl) statusEl.textContent = "Enter a valid ws:// or wss:// StreamDelta URL.";
      return;
    }
    try {
      const ws = new WebSocket(url);
      activeWs = ws;
      if (statusEl) statusEl.textContent = "Connecting to " + url + " ...";
      if (btn) btn.textContent = "Disconnect";

      ws.addEventListener("open", function () {
        if (statusEl) statusEl.textContent = "LIVE · Listening for StreamDelta frames on " + url;
        if (!streamMode) toggleStreamMode(true);
      });

      ws.addEventListener("message", function (ev) {
        try {
          const msg = JSON.parse(ev.data);
          const rid = Number(msg.round_id || STREAM_ROUNDS.length + 1);
          const spk = String(msg.speaker || "Agent").trim();
          const txt = String(msg.text || msg.utterance || "").trim();
          if (txt) {
            let bucket = STREAM_ROUNDS.find(function (r) {
              return Number(r.round_id) === rid;
            });
            if (!bucket) {
              bucket = { round_id: rid, turns: [] };
              STREAM_ROUNDS.push(bucket);
            }
            bucket.turns.push({ speaker: spk, text: txt, round_id: rid });
            streamRoundCursor = STREAM_ROUNDS.length;
            renderCausalStreamState();
          }
          if (msg.svg && typeof msg.svg === "string" && msg.svg.startsWith("<svg")) {
            const frame = plateEls()[activeIdx];
            if (frame) frame.innerHTML = msg.svg;
          }
        } catch (_) {}
      });

      ws.addEventListener("error", function () {
        if (statusEl) statusEl.textContent = "Stream connection failed (endpoint offline or unreachable).";
      });

      ws.addEventListener("close", function () {
        activeWs = null;
        if (btn) btn.textContent = "Connect Stream";
      });
    } catch (err) {
      if (statusEl) statusEl.textContent = "WebSocket error: " + String(err.message || err);
    }
  }

  function wireScrollObserver() {
    if (typeof IntersectionObserver !== "function") return;
    const obs = new IntersectionObserver(
      function (entries) {
        if (Date.now() < scrollLockUntil || streamMode) return;
        let best = null;
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            if (!best || entry.intersectionRatio > best.intersectionRatio) best = entry;
          }
        });
        if (best) {
          const idx = Number(best.target.getAttribute("data-beat-index"));
          if (Number.isFinite(idx) && idx !== activeIdx) {
            setActiveBeat(idx, { scroll: false, announce: false });
          }
        }
      },
      { rootMargin: "-22% 0px -48% 0px", threshold: [0.1, 0.35, 0.65] }
    );
    beatEls().forEach(function (el) {
      obs.observe(el);
    });
  }

  function wireControls() {
    beatEls().forEach(function (el, idx) {
      el.addEventListener("click", function () {
        setActiveBeat(idx, { scroll: false });
      });
    });

    pipEls().forEach(function (btn, idx) {
      btn.addEventListener("click", function () {
        setActiveBeat(idx, { scroll: true });
      });
    });

    railLinks().forEach(function (link, idx) {
      link.addEventListener("click", function (ev) {
        ev.preventDefault();
        setActiveBeat(idx, { scroll: true });
      });
    });

    if (prevBtn) {
      prevBtn.addEventListener("click", function () {
        setActiveBeat(activeIdx - 1, { scroll: true });
      });
    }
    if (nextBtn) {
      nextBtn.addEventListener("click", function () {
        setActiveBeat(activeIdx + 1, { scroll: true });
      });
    }
    if (expandBtn) expandBtn.addEventListener("click", openLightbox);
    if (downloadBtn) downloadBtn.addEventListener("click", downloadActiveSvg);

    const lbDown = document.getElementById("btn-lightbox-download");
    if (lbDown) lbDown.addEventListener("click", downloadActiveSvg);
    const lbZoomIn = document.getElementById("btn-zoom-in");
    if (lbZoomIn) lbZoomIn.addEventListener("click", function () { adjustLightboxZoom(0.2, false); });
    const lbZoomOut = document.getElementById("btn-zoom-out");
    if (lbZoomOut) lbZoomOut.addEventListener("click", function () { adjustLightboxZoom(-0.2, false); });
    const lbZoomReset = document.getElementById("btn-zoom-reset");
    if (lbZoomReset) lbZoomReset.addEventListener("click", function () { adjustLightboxZoom(0, true); });

    if (streamToggleBtn) {
      streamToggleBtn.addEventListener("click", function () {
        toggleStreamMode();
      });
    }
    if (streamPlayBtn) {
      streamPlayBtn.addEventListener("click", function () {
        if (streamPlaying) stopStreamPlayback();
        else startStreamPlayback();
      });
    }
    if (streamBackBtn) {
      streamBackBtn.addEventListener("click", function () {
        stopStreamPlayback();
        streamRoundCursor = Math.max(1, streamRoundCursor - 1);
        renderCausalStreamState();
      });
    }
    if (streamStepBtn) {
      streamStepBtn.addEventListener("click", function () {
        stopStreamPlayback();
        streamRoundCursor = Math.min(Math.max(1, STREAM_ROUNDS.length), streamRoundCursor + 1);
        renderCausalStreamState();
      });
    }
    if (streamLiveBtn) {
      streamLiveBtn.addEventListener("click", function () {
        stopStreamPlayback();
        streamRoundCursor = Math.max(1, STREAM_ROUNDS.length);
        renderCausalStreamState();
      });
    }

    const openIntakeBtn = document.getElementById("btn-open-intake");
    if (openIntakeBtn && intakeDialog) {
      openIntakeBtn.addEventListener("click", function () {
        intakeDialog.showModal();
      });
    }

    const openReceiptBtn = document.getElementById("btn-open-receipt");
    if (openReceiptBtn && receiptDialog) {
      openReceiptBtn.addEventListener("click", function () {
        receiptDialog.showModal();
      });
    }

    const tabPaste = document.getElementById("tab-paste");
    const tabWs = document.getElementById("tab-ws");
    const panelPaste = document.getElementById("panel-paste");
    const panelWs = document.getElementById("panel-ws");
    if (tabPaste && tabWs && panelPaste && panelWs) {
      tabPaste.addEventListener("click", function () {
        tabPaste.setAttribute("aria-pressed", "true");
        tabWs.setAttribute("aria-pressed", "false");
        panelPaste.hidden = false;
        panelWs.hidden = true;
      });
      tabWs.addEventListener("click", function () {
        tabPaste.setAttribute("aria-pressed", "false");
        tabWs.setAttribute("aria-pressed", "true");
        panelPaste.hidden = true;
        panelWs.hidden = false;
      });
    }

    const fileInput = document.getElementById("intake-file");
    const pasteArea = document.getElementById("intake-textarea");
    const titleInput = document.getElementById("intake-title");
    const intakeStatus = document.getElementById("intake-status");
    const dropZone = document.getElementById("intake-dropzone");

    function readSelectedFile(file) {
      if (!file) return;
      const reader = new FileReader();
      reader.onload = function () {
        if (pasteArea) pasteArea.value = String(reader.result || "");
        if (titleInput && !titleInput.value.trim()) {
          titleInput.value = file.name.replace(/\.(json|jsonl|txt)$/i, "");
        }
        if (intakeStatus) intakeStatus.textContent = "Loaded file '" + file.name + "'. Click Apply to inspect.";
      };
      reader.readAsText(file);
    }

    if (fileInput) {
      fileInput.addEventListener("change", function () {
        if (fileInput.files && fileInput.files[0]) readSelectedFile(fileInput.files[0]);
      });
    }
    if (dropZone) {
      dropZone.addEventListener("dragover", function (ev) {
        ev.preventDefault();
        dropZone.classList.add("is-dragover");
      });
      dropZone.addEventListener("dragleave", function () {
        dropZone.classList.remove("is-dragover");
      });
      dropZone.addEventListener("drop", function (ev) {
        ev.preventDefault();
        dropZone.classList.remove("is-dragover");
        if (ev.dataTransfer && ev.dataTransfer.files && ev.dataTransfer.files[0]) {
          readSelectedFile(ev.dataTransfer.files[0]);
        }
      });
    }

    const sampleBtn = document.getElementById("btn-load-sample-transcript");
    if (sampleBtn && pasteArea) {
      sampleBtn.addEventListener("click", function () {
        pasteArea.value = [
          "Chair: Let us open review of the safety verification protocol.",
          "Engineer: Empirical benchmarks show conformal coverage holds at 92 percent across sessions.",
          "Critic: Wait, single-trace quantiles lose exchangeability under temporal drift.",
          "Engineer: True, so we should display dashed Ochre rolling bounds unless cross-session calibration is loaded.",
          "Chair: Agreed — let us require an explicit mode badge on every certificate.",
          "Critic: That addresses my concern cleanly and preserves epistemic transparency."
        ].join("\n");
        if (titleInput) titleInput.value = "Safety Protocol Review";
        if (intakeStatus) intakeStatus.textContent = "Sample dialogue populated. Click Apply Transcript.";
      });
    }

    const applyBtn = document.getElementById("btn-apply-transcript");
    if (applyBtn && pasteArea) {
      applyBtn.addEventListener("click", function () {
        try {
          const parsed = parseTranscriptText(pasteArea.value);
          applyCustomTranscript(parsed, titleInput ? titleInput.value.trim() : "");
          if (intakeStatus) {
            intakeStatus.textContent = "Loaded " + parsed.length + " turns into Causal Replay.";
          }
          if (intakeDialog) intakeDialog.close();
        } catch (err) {
          if (intakeStatus) intakeStatus.textContent = String(err.message || err);
        }
      });
    }

    const wsBtn = document.getElementById("btn-ws-connect");
    const wsUrlInput = document.getElementById("ws-endpoint-url");
    if (wsBtn && wsUrlInput) {
      wsBtn.addEventListener("click", function () {
        connectLiveWebSocket(wsUrlInput.value.trim());
      });
    }

    const copyCliBtn = document.getElementById("btn-copy-cli");
    const copyFeedback = document.getElementById("copy-cli-feedback");
    if (copyCliBtn) {
      copyCliBtn.addEventListener("click", function () {
        const cmd = RECEIPT.cli_command || DATA.cli_command || "klens run <transcript.json>";
        const done = function () {
          if (copyFeedback) copyFeedback.textContent = "Copied CLI command to clipboard.";
          announce("Copied CLI command");
        };
        if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
          navigator.clipboard.writeText(cmd).then(done).catch(function () {
            if (copyFeedback) copyFeedback.textContent = cmd;
          });
        } else if (copyFeedback) {
          copyFeedback.textContent = cmd;
        }
      });
    }

    document.addEventListener("keydown", function (ev) {
      const openModal = document.querySelector("dialog[open]");
      if (openModal) return;
      const tag = ev.target && ev.target.tagName ? ev.target.tagName.toLowerCase() : "";
      if (tag === "input" || tag === "textarea" || tag === "select") return;
      if (ev.key === "ArrowRight" || ev.key === "j") {
        ev.preventDefault();
        setActiveBeat(activeIdx + 1, { scroll: true });
      } else if (ev.key === "ArrowLeft" || ev.key === "k") {
        ev.preventDefault();
        setActiveBeat(activeIdx - 1, { scroll: true });
      }
    });
  }

  setupLightDismissFallback();
  wireControls();
  wireScrollObserver();
  renderCausalStreamState();
  setActiveBeat(0, { scroll: false, announce: false });
})();
