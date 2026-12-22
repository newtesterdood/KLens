(function (global) {
  "use strict";

  function escapeHtml(str) {
    return String(str == null ? "" : str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function installPopoverHintFallback() {
    if (typeof document === "undefined") return;
    const probe = document.createElement("div");
    if ("popover" in probe) {
      probe.popover = "hint";
      if (probe.popover !== "hint") {
        document.addEventListener(
          "beforetoggle",
          (e) => {
            const target = e.target;
            if (!target || !target.id) return;
            const isToggletip =
              target.getAttribute("popover") === "hint" &&
              document.querySelector(`[popovertarget="${CSS.escape(target.id)}"]`);
            if (e.newState === "open" && isToggletip) {
              target.popover = "auto";
            }
          },
          true
        );
      }
    }

    document.addEventListener(
      "toggle",
      (e) => {
        const target = e.target;
        if (!target || !target.id) return;
        const triggers = document.querySelectorAll(
          `[popovertarget="${CSS.escape(target.id)}"], [interestfor="${CSS.escape(target.id)}"]`
        );
        const expanded = e.newState === "open" ? "true" : "false";
        triggers.forEach((tr) => {
          if (tr.hasAttribute("popovertarget")) {
            tr.setAttribute("aria-expanded", expanded);
          }
        });
      },
      true
    );
  }

  function boot() {
    installPopoverHintFallback();

    const bundle = global.__KLENS_BUNDLE__;
    let root = document.getElementById("klens-app");
    if (!root) {
      root = document.createElement("div");
      root.id = "klens-app";
      document.body.appendChild(root);
    }
    root.className = "klens-shell";

    if (!bundle || !Array.isArray(bundle.rounds)) {
      root.innerHTML = `<div style="padding:24px;color:#94a3b8;">No KLens bundle found on <code>window.__KLENS_BUNDLE__</code>.</div>`;
      return;
    }

    const meta = bundle.meta || {};
    const summary = meta.summary || {};
    const defaultLens =
      global.__KLENS_DEFAULT_LENS__ || meta.default_lens || "dynamics";
    const store = global.KLensState.createStore(bundle, defaultLens);
    const initSt = store.getState();
    initSt.spoilerFree = false;
    initSt.liveFrontierIdx = null;

    const ROUNDS = bundle.rounds || [];
    const SPEAKERS = bundle.speakers || [];
    const BASINS = bundle.basins || [];
    const T = ROUNDS.length;
    const N = SPEAKERS.length;
    const MANIFOLD_N = Math.max(
      1,
      SPEAKERS.filter((s) => s && s.in_manifold !== false).length || N
    );
    const INTEGRITY = (bundle.lenses && bundle.lenses.integrity) || {};
    const TRIAD = (bundle.lenses && bundle.lenses.triad) || {};
    const GEOMETRY = (bundle.lenses && bundle.lenses.geometry) || {};
    const WARMUP = meta.warmup || null;
    const WARMUP_PHASE_INDEX =
      WARMUP && WARMUP.phase_index != null
        ? Number(WARMUP.phase_index)
        : T <= 2
          ? 1
          : T <= 4
            ? 2
            : T <= 7
              ? 3
              : 4;
    const SPEAKER_PROFILES =
      global.KLensGlyphs && typeof global.KLensGlyphs.buildSpeakerProfileMap === "function"
        ? global.KLensGlyphs.buildSpeakerProfileMap(bundle)
        : new Map();
    const roundIdToIndex = new Map();
    for (let i = 0; i < T; i++) {
      const rId = ROUNDS[i] && ROUNDS[i].round_id != null ? Number(ROUNDS[i].round_id) : i + 1;
      roundIdToIndex.set(rId, i);
    }
    const speakerIdByName = new Map();
    for (let i = 0; i < N; i++) {
      const sp = SPEAKERS[i];
      const sid = sp && sp.id != null ? sp.id : i;
      if (sp && sp.name) speakerIdByName.set(String(sp.name), sid);
      if (sp && sp.short_name && !speakerIdByName.has(String(sp.short_name))) {
        speakerIdByName.set(String(sp.short_name), sid);
      }
    }

    const TOPO_META = {
      Convergence: {
        tone: "viridian",
        color: "#34D399",
        lens: "paths",
        desc: "Trajectories converging into a shared basin (spectral.py).",
      },
      Factionalization: {
        tone: "indigo",
        color: "#60A5FA",
        lens: "flow",
        desc: "Persistent multi-faction coalitions with slow contraction (|λ₂| ≥ 0.85).",
      },
      Dissent: {
        tone: "aubergine",
        color: "#C084FC",
        lens: "triad",
        desc: "High-residual dissenting or orthogonal voice decoupled from factions.",
      },
      Migration: {
        tone: "ochre",
        color: "#FBBF24",
        lens: "flow",
        desc: "Hungarian cluster-aligned speaker migration across coalitions this round.",
      },
      Dissolution: {
        tone: "terracotta",
        color: "#F87171",
        lens: "conformal",
        desc: "Non-contractive spectral dynamics (|λ₂| ≥ 1.0) or diverging polarization.",
      },
    };

    const LENS_SHORT_LABEL = {
      dynamics: "3D Wells",
      paths: "Paths",
      fields: "Fields",
      evolution: "Evolution",
      telemetry: "Telemetry",
      diagnostic: "Diagnostic",
      footprints: "Footprints",
      ribbons: "Ribbons",
      envelopes: "Envelopes",
      geometry: "Geometry",
      narrative: "Narrative",
      triad: "Triad",
      flow: "Flow",
      leverage: "Leverage",
      channels: "K-Channels",
      shortcut: "Shortcut",
      conformal: "Conformal",
      rigor: "Rigor",
      integrity: "Integrity",
      basins: "Basins",
      spectrum: "Spectrum",
    };

    function alertTargetLens(code) {
      const c = String(code || "").toUpperCase();
      if (
        c === "CONFORMAL_DEADLINE_BREACH" ||
        c === "SPURIOUS_EIGENVALUE_WARNING" ||
        c === "DIVERGENT_DYNAMICS" ||
        c === "CRITICAL_SPECTRAL_RADIUS" ||
        c === "SLOW_CONVERGENCE" ||
        c === "T_CERT_EXCEEDED"
      ) {
        return "conformal";
      }
      if (c === "FALSE_CONSENSUS_RISK" || c === "EVIDENCE_COLLAPSE_POINT") {
        return "integrity";
      }
      if (c === "ORTHOGONAL_PERSISTENCE" || c === "PERSISTENT_ROGUE") {
        return "triad";
      }
      return "flow";
    }

    function collectStructuredAlerts() {
      const raw =
        Array.isArray(bundle.alerts) && bundle.alerts.length > 0
          ? bundle.alerts
          : ROUNDS.flatMap((r) => (Array.isArray(r.alert_details) ? r.alert_details : []));
      const seen = new Set();
      const out = [];
      for (let i = 0; i < raw.length; i++) {
        const a = raw[i];
        if (!a || !a.code) continue;
        const rId = a.round_id != null ? Number(a.round_id) : 1;
        const key = `${rId}:${a.code}`;
        if (seen.has(key)) continue;
        seen.add(key);
        const rIdx = roundIdToIndex.has(rId) ? roundIdToIndex.get(rId) : Math.max(0, Math.min(T - 1, rId - 1));
        out.push({
          round_id: rId,
          roundIndex: rIdx,
          code: String(a.code),
          level: String(a.level || "INFO").toUpperCase(),
          message: String(a.message || a.code),
          paper_id: a.paper_id ? String(a.paper_id) : null,
          lens: alertTargetLens(a.code),
        });
      }
      return out;
    }

    const ALL_ALERTS = collectStructuredAlerts();

    function isOkawaLockInWatch(rIdx, rObj) {
      const reg = String((rObj && rObj.regime) || summary.final_regime || "").toUpperCase();
      if (reg !== "CONVERGING") return false;
      const rId = rObj && rObj.round_id != null ? Number(rObj.round_id) : rIdx + 1;
      const ecpR = INTEGRITY.ecp_round != null ? Number(INTEGRITY.ecp_round) : null;
      if (ecpR !== null && rId >= ecpR) return true;
      const kStar =
        rObj && typeof rObj.k_star === "number" && Number.isFinite(rObj.k_star) ? rObj.k_star : null;
      const novArr = Array.isArray(INTEGRITY.round_novelty_rates)
        ? INTEGRITY.round_novelty_rates
        : null;
      const nov =
        novArr && typeof novArr[rIdx] === "number" && Number.isFinite(novArr[rIdx])
          ? novArr[rIdx]
          : null;
      return kStar !== null && kStar / MANIFOLD_N < 0.45 && nov !== null && nov < 0.3;
    }

    function sameRoundMigrations(rObj) {
      if (!rObj || !Array.isArray(rObj.agent_migrations)) return [];
      const rId = rObj.round_id != null ? Number(rObj.round_id) : null;
      const out = [];
      for (let i = 0; i < rObj.agent_migrations.length; i++) {
        const entry = rObj.agent_migrations[i];
        if (typeof entry === "string") {
          const m = entry.match(/at Round (\d+)\)\s*$/i);
          if (m && rId !== null && Number(m[1]) !== rId) continue;
          const spkName = entry.split(" (")[0].trim();
          out.push({ text: entry, speakerName: spkName, speakerId: speakerIdByName.get(spkName) });
        } else if (entry && typeof entry === "object") {
          if (entry.round_id != null && rId !== null && Number(entry.round_id) !== rId) continue;
          const spkName = String(entry.speaker || "");
          const sid = entry.speaker_id != null ? entry.speaker_id : speakerIdByName.get(spkName);
          out.push({ text: `${spkName} migrated`, speakerName: spkName, speakerId: sid });
        }
      }
      return out;
    }

    function synthesizeFieldNotes() {
      if (T === 0) return [];
      const candidates = [];
      const usedKeys = new Set();

      function pushBeat(beat) {
        const k = `${beat.kind}:${beat.roundIndex}`;
        if (usedKeys.has(k)) return;
        usedKeys.add(k);
        candidates.push(beat);
      }

      const pivotRounds = ROUNDS.map((r, idx) => ({ r, idx }))
        .filter((x) => Boolean(x.r && x.r.is_pivot))
        .sort((a, b) => Number(b.r.pivot_angle_deg || 0) - Number(a.r.pivot_angle_deg || 0));
      if (pivotRounds.length > 0) {
        const top = pivotRounds[0];
        const rId = top.r.round_id != null ? top.r.round_id : top.idx + 1;
        const drvId = top.r.driver_idx;
        const drvSpk = drvId != null ? store.speakerById.get(drvId) : null;
        const drvName = drvSpk ? drvSpk.short_name || drvSpk.name : null;
        const deg = Math.round(Number(top.r.pivot_angle_deg || 0));
        pushBeat({
          kind: "pivot",
          priority: 96,
          roundIndex: top.idx,
          roundId: rId,
          focusIds: drvId != null ? [drvId] : [],
          lens: "paths",
          kicker: `REFRAMING PIVOT · R${rId}`,
          note: drvName
            ? `Room trajectory pivots ${deg}° at R${rId}, pulled sharpest by ${drvName} toward ${top.r.nearest_basin_label || "a new basin"}.`
            : `Room trajectory turns sharply (${deg}°) at R${rId}, reframing the deliberation axis.`,
        });
      }

      const orthoName = TRIAD.orthogonal_agent_detected || TRIAD.orthogonal_agent || null;
      const contraName = TRIAD.contrarian_agent_detected || TRIAD.contrarian_agent || null;
      const triadTargetName = orthoName || contraName;
      if (triadTargetName && speakerIdByName.has(String(triadTargetName))) {
        const sid = speakerIdByName.get(String(triadTargetName));
        const prof = SPEAKER_PROFILES.get(sid) || {};
        let bestIdx = T - 1;
        let bestPull = -1;
        for (let t = 0; t < T; t++) {
          const spSt = store.getSpeakerStateAt(t, sid);
          if (spSt && (spSt.spoken || spSt.active) && Number(spSt.pull || 0) > bestPull) {
            bestPull = Number(spSt.pull || 0);
            bestIdx = t;
          }
        }
        const rId = ROUNDS[bestIdx] && ROUNDS[bestIdx].round_id != null ? ROUNDS[bestIdx].round_id : bestIdx + 1;
        const zStr =
          typeof TRIAD.orthogonal_z_score === "number" && Number.isFinite(TRIAD.orthogonal_z_score)
            ? ` (Z=${TRIAD.orthogonal_z_score.toFixed(1)})`
            : "";
        const rolePhrase = prof.isProcedural
          ? "procedural chair / moderator"
          : orthoName && triadTargetName === orthoName
            ? `substantive 90° orthogonal voice${zStr}`
            : "180° contrarian pole";
        pushBeat({
          kind: "triad",
          priority: 92,
          roundIndex: bestIdx,
          roundId: rId,
          focusIds: [sid],
          lens: "triad",
          kicker: `KEY VOICE · R${rId}`,
          note: `${triadTargetName} registers as a ${rolePhrase}, peaking in semantic pull during R${rId}.`,
        });
      }

      let bestMig = null;
      for (let t = 1; t < T; t++) {
        const migs = sameRoundMigrations(ROUNDS[t]);
        if (migs.length > 0 && (!bestMig || migs.length > bestMig.migs.length)) {
          bestMig = { idx: t, rId: ROUNDS[t].round_id != null ? ROUNDS[t].round_id : t + 1, migs };
        }
      }
      if (bestMig) {
        const lead = bestMig.migs[0];
        const count = bestMig.migs.length;
        pushBeat({
          kind: "migration",
          priority: 88,
          roundIndex: bestMig.idx,
          roundId: bestMig.rId,
          focusIds: lead && lead.speakerId != null ? [lead.speakerId] : [],
          lens: "flow",
          kicker: `COALITION MIGRATION · R${bestMig.rId}`,
          note:
            count === 1
              ? `${lead.speakerName} crosses coalition boundaries at R${bestMig.rId}, tracked via Hungarian alignment.`
              : `${count} speakers—led by ${lead.speakerName}—realign across factions during R${bestMig.rId}.`,
        });
      }

      const ecpRound = INTEGRITY.ecp_round != null ? Number(INTEGRITY.ecp_round) : null;
      if (ecpRound !== null && roundIdToIndex.has(ecpRound)) {
        const eIdx = roundIdToIndex.get(ecpRound);
        pushBeat({
          kind: "ecp",
          priority: 95,
          roundIndex: eIdx,
          roundId: ecpRound,
          focusIds: [],
          lens: "integrity",
          kicker: `EVIDENCE SATURATION · R${ecpRound}`,
          note: `DISSENT flags an Evidence Collapse Point at R${ecpRound}: basin glow fades as marginal novelty saturates.`,
        });
      } else {
        const critAlert = ALL_ALERTS.find((a) => a.code !== "REFRAMING_PIVOT");
        if (critAlert) {
          pushBeat({
            kind: "alert",
            priority: 90,
            roundIndex: critAlert.roundIndex,
            roundId: critAlert.round_id,
            focusIds: [],
            lens: critAlert.lens,
            kicker: `${critAlert.code.replace(/_/g, " ")} · R${critAlert.round_id}`,
            note: critAlert.message,
          });
        }
      }

      const lastIdx = T - 1;
      const lastR = ROUNDS[lastIdx] || {};
      const lastRId = lastR.round_id != null ? lastR.round_id : T;
      const okawaEnd = isOkawaLockInWatch(lastIdx, lastR);
      const lcDetected = Boolean(GEOMETRY.limit_cycle && GEOMETRY.limit_cycle.detected);
      const lamEnd = lastR.lambda_2 !== undefined ? lastR.lambda_2 : lastR.lambda2;
      const lamStr =
        typeof lamEnd === "number" && Number.isFinite(lamEnd) ? `|λ₂|=${Math.abs(lamEnd).toFixed(3)}` : "spectral mode";
      const kStarEnd =
        typeof lastR.k_star === "number" && Number.isFinite(lastR.k_star) ? `K*=${lastR.k_star.toFixed(2)}` : "";
      const termNote = okawaEnd
        ? `Okawa Lock-In Watch at R${lastRId}: fast convergence with collapsed channel diversity (${kStarEnd}) or saturated novelty.`
        : lcDetected
          ? `Terminal R${lastRId} exhibits a cyclic limit-cycle orbit (T≈${Number(GEOMETRY.limit_cycle.period_rounds || 0).toFixed(1)}r, ${lamStr}).`
          : `Terminal state at R${lastRId}: ${lastR.topological_state || "Convergence"} (${lamStr}${kStarEnd ? `, ${kStarEnd}` : ""}) — ${lastR.projected_turns_label || lastR.regime_label || "audited"}.`;
      pushBeat({
        kind: "terminal",
        priority: 82,
        roundIndex: lastIdx,
        roundId: lastRId,
        focusIds: [],
        lens: okawaEnd ? "integrity" : "conformal",
        kicker: `TERMINAL AUDIT · R${lastRId}`,
        note: termNote,
      });

      if (candidates.length < 3 && T >= 2) {
        const r0Id = ROUNDS[0].round_id != null ? ROUNDS[0].round_id : 1;
        pushBeat({
          kind: "opening",
          priority: 65,
          roundIndex: 0,
          roundId: r0Id,
          focusIds: [],
          lens: "dynamics",
          kicker: `OPENING POSITIONS · R${r0Id}`,
          note: `Opening dispersion D=${Number(ROUNDS[0].spread_D || 0).toFixed(2)} across ${BASINS.length} concept basins sets the dispute frame.`,
        });
      }

      candidates.sort((a, b) => b.priority - a.priority);
      const selected = candidates.slice(0, 5);
      selected.sort((a, b) => a.roundIndex - b.roundIndex || b.priority - a.priority);
      return selected;
    }

    const FIELD_NOTES = synthesizeFieldNotes();

    const titleText = meta.title || "KLens Concept Manifold & Furnas Explorer";
    const varSum = Array.isArray(meta.pc_variance_explained)
      ? Math.round(meta.pc_variance_explained.reduce((a, b) => a + Number(b || 0), 0) * 100)
      : null;
    const subText =
      meta.subtitle ||
      `${T} rounds · ${N} speakers${varSum !== null ? ` · PCA ${varSum}% var` : ""}`;

    root.innerHTML = `
      <header class="klens-topbar">
        <div class="tb-brand">
          <div class="tb-mark" aria-hidden="true">K</div>
          <div class="tb-titles">
            <h1 class="tb-title">${escapeHtml(titleText)}</h1>
            <span class="tb-sub">${escapeHtml(subText)}</span>
          </div>
        </div>
        <div class="tb-controls">
          <button type="button" class="tb-pill tb-pill-btn" id="klens-pill-regime" title="Click to open Conformal certification lens">
            <span class="tb-dot"></span>
            <span id="klens-regime-text">Analyzing</span>
          </button>
          <span class="tb-pill tb-pill-verdict" id="klens-pill-verdict" hidden></span>
          <button type="button" class="tb-pill tb-pill-btn tb-pill-topo" id="klens-pill-topo" title="Topological phase state">
            <span class="tb-dot"></span>
            <span id="klens-topo-text">Convergence</span>
          </button>
          <button type="button" class="tb-pill tb-pill-btn tb-pill-alerts" id="klens-pill-alerts" hidden aria-expanded="false" aria-controls="klens-alerts-popover" title="Inspect structured deliberation alerts">
            <span class="tb-alert-dot"></span>
            <span id="klens-alerts-text">0 Alerts</span>
          </button>
          <button type="button" class="tb-pill tb-pill-btn tb-pill-mono" id="klens-pill-lambda" title="Subdominant Koopman eigenvalue |λ₂|">|λ₂| = —</button>
          <span class="tb-pill tb-pill-mono" id="klens-pill-wf">WF = —</span>
          <button type="button" class="tb-pill tb-pill-btn" id="klens-btn-folio" title="Switch to the parallel KLens Folio Archival Cotton reading room"><span class="lbl-full">Folio ↗</span><span class="lbl-short">Folio</span></button>
          <button type="button" class="tb-pill tb-pill-btn" id="klens-btn-journey" title="Switch to the 3D Topological Journey Map"><span class="lbl-full">Journey ↗</span><span class="lbl-short">Journey</span></button>
          <button type="button" class="tb-pill tb-pill-btn" id="klens-btn-provenance" aria-haspopup="dialog"><span class="lbl-full">Provenance</span><span class="lbl-short">Prov</span></button>
          <button type="button" class="tb-pill tb-pill-btn" id="klens-btn-copy-cli"><span class="lbl-full">Copy CLI</span><span class="lbl-short">CLI</span></button>
          <button
            type="button"
            class="tb-help-btn"
            id="klens-btn-help"
            interestfor="klens-help-tip"
            popovertarget="klens-help-tip"
            popovertargetaction="show"
            aria-label="How to read and navigate KLens"
            aria-expanded="false"
          >?</button>
          <div id="klens-help-tip" popover="hint" role="tooltip" class="klens-help-popover">
            <strong>4-Fisheye Furnas Controls</strong>
            <ul>
              <li><strong>Click orb / row</strong>: commit Participant Follow Mode (full path, ally &amp; antipode tethers, ghost silence rings).</li>
              <li><strong>Shift + Click</strong>: Dual-Focus Contrast with live d-space semantic geodesic &amp; angle.</li>
              <li><strong>Timeline drag</strong>: brush a temporal range [t₀, t₁]; use <strong>◀ Spoken ▶</strong> to step through focused turns.</li>
              <li><strong>Keys</strong>: Space play/pause · ←/→ step · W Wells/Peaks · 1/2/3 camera · ⌘K all 20 views · F fullscreen.</li>
            </ul>
          </div>
          <button type="button" class="tb-pill tb-pill-btn" id="klens-btn-fullscreen" aria-label="Toggle fullscreen"><span class="lbl-full">⛶ Full</span><span class="lbl-short">⛶</span></button>
        </div>
      </header>
      <div class="klens-alerts-popover" id="klens-alerts-popover" hidden role="region" aria-label="Structured deliberation alerts">
        <div class="ap-hdr">
          <span class="ap-title">STRUCTURED DELIBERATION ALERTS</span>
          <button type="button" class="ap-close" id="klens-alerts-close" aria-label="Close alerts">✕</button>
        </div>
        <div class="ap-list scroll-thin" id="klens-alerts-list"></div>
      </div>

      <main class="klens-stage-col" id="klens-stage-col">
        <section class="klens-l2-stage" id="klens-l2-stage" data-theme="paper" hidden aria-label="Active 2D analytical lens">
          <div class="l2-hdr">
            <div class="l2-hdr-left">
              <span class="l2-title" id="klens-l2-title">Lens</span>
              <span class="l2-focus-chip" id="klens-l2-focus" hidden></span>
            </div>
            <div class="l2-hdr-actions">
              <button type="button" class="l2-btn active" id="klens-btn-export-theme" title="Toggle Archival Paper vs Dark Observatory theme">Theme: Paper</button>
              <button type="button" class="l2-btn" id="klens-btn-export-svg">Export SVG</button>
              <button type="button" class="l2-btn" id="klens-btn-export-dossier" title="Export full multi-panel publication dossier SVG">Dossier SVG</button>
              <button type="button" class="l2-btn l2-btn-primary" id="klens-btn-return-3d">Return to 3D</button>
            </div>
          </div>
          <div class="klens-l2-svg-host" id="klens-l2-svg-host"></div>
        </section>
        <div class="klens-stage3d-wrap" id="klens-stage3d-wrap"></div>
        <aside class="klens-field-notes" id="klens-field-notes" aria-label="Guided Field Notes">
          <div class="fn-toast" id="klens-field-note-card" hidden role="status">
            <div class="fn-toast-hdr">
              <span class="fn-toast-kicker" id="klens-fn-kicker"></span>
              <button type="button" class="fn-toast-close" id="klens-fn-dismiss" aria-label="Dismiss field note">✕</button>
            </div>
            <p class="fn-toast-body" id="klens-fn-body"></p>
            <div class="fn-toast-actions">
              <button type="button" class="fn-lens-btn" id="klens-fn-open-lens"></button>
            </div>
          </div>
          <div class="fn-strip" id="klens-fn-strip">
            <button type="button" class="fn-toggle-btn" id="klens-fn-toggle" title="Collapse or expand Field Notes" aria-label="Toggle Field Notes">✦</button>
            <button type="button" class="fn-label-btn" id="klens-fn-label">Field Notes</button>
            <button type="button" class="fn-next-btn" id="klens-fn-next">Next →</button>
          </div>
        </aside>
        <button type="button" class="klens-fs-exit-btn" id="klens-btn-fs-exit">✕ Exit Full</button>
      </main>

      <aside class="klens-rail" id="klens-rail" aria-label="Marginalia inspector"></aside>
      <section class="klens-timeline-bar" id="klens-timeline" aria-label="Fisheye timeline"></section>
      <nav class="klens-lens-dock" id="klens-lens-dock" aria-label="Lens switcher"></nav>
    `;

    const toastEl = document.createElement("div");
    toastEl.className = "klens-toast";
    toastEl.setAttribute("role", "status");
    toastEl.setAttribute("aria-live", "polite");
    document.body.appendChild(toastEl);

    let toastTimer = null;
    function showToast(msg) {
      toastEl.textContent = msg;
      toastEl.classList.add("is-visible");
      if (toastTimer) clearTimeout(toastTimer);
      toastTimer = setTimeout(() => toastEl.classList.remove("is-visible"), 2000);
    }

    function copyText(text, successMsg) {
      const done = () => showToast(successMsg || "Copied!");
      if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
        navigator.clipboard
          .writeText(text)
          .then(done)
          .catch(() => {
            fallbackCopy(text);
            done();
          });
      } else {
        fallbackCopy(text);
        done();
      }
    }

    function fallbackCopy(text) {
      const ta = document.createElement("textarea");
      ta.value = text;
      ta.style.position = "fixed";
      ta.style.opacity = "0";
      document.body.appendChild(ta);
      ta.select();
      try {
        document.execCommand("copy");
      } catch (_) {}
      ta.remove();
    }

    const regimePill = root.querySelector("#klens-pill-regime");
    const regimeText = root.querySelector("#klens-regime-text");
    const verdictPill = root.querySelector("#klens-pill-verdict");
    const topoPill = root.querySelector("#klens-pill-topo");
    const topoText = root.querySelector("#klens-topo-text");
    const alertsPill = root.querySelector("#klens-pill-alerts");
    const alertsText = root.querySelector("#klens-alerts-text");
    const alertsPopover = root.querySelector("#klens-alerts-popover");
    const alertsList = root.querySelector("#klens-alerts-list");
    const alertsCloseBtn = root.querySelector("#klens-alerts-close");
    const lambdaPill = root.querySelector("#klens-pill-lambda");
    const wfPill = root.querySelector("#klens-pill-wf");
    const folioBtn = root.querySelector("#klens-btn-folio");
    const journeyBtn = root.querySelector("#klens-btn-journey");
    const provBtn = root.querySelector("#klens-btn-provenance");
    const copyCliBtn = root.querySelector("#klens-btn-copy-cli");
    const fsBtn = root.querySelector("#klens-btn-fullscreen");
    const fsExitBtn = root.querySelector("#klens-btn-fs-exit");

    const stageCol = root.querySelector("#klens-stage-col");
    const l2Stage = root.querySelector("#klens-l2-stage");
    const l2Title = root.querySelector("#klens-l2-title");
    const l2FocusChip = root.querySelector("#klens-l2-focus");
    const l2SvgHost = root.querySelector("#klens-l2-svg-host");
    const exportThemeBtn = root.querySelector("#klens-btn-export-theme");
    const exportSvgBtn = root.querySelector("#klens-btn-export-svg");
    const exportDossierBtn = root.querySelector("#klens-btn-export-dossier");
    const return3dBtn = root.querySelector("#klens-btn-return-3d");
    const fieldNotesEl = root.querySelector("#klens-field-notes");
    const fnStrip = root.querySelector("#klens-fn-strip");
    const fnToggleBtn = root.querySelector("#klens-fn-toggle");
    const fnLabelBtn = root.querySelector("#klens-fn-label");
    const fnNextBtn = root.querySelector("#klens-fn-next");
    const fnCard = root.querySelector("#klens-field-note-card");
    const fnKicker = root.querySelector("#klens-fn-kicker");
    const fnBody = root.querySelector("#klens-fn-body");
    const fnDismissBtn = root.querySelector("#klens-fn-dismiss");
    const fnOpenLensBtn = root.querySelector("#klens-fn-open-lens");
    let exportTheme = "paper";
    let alertsOpen = false;
    let currentTopoLens = "paths";
    let fieldNoteIdx = -1;
    let fieldNotesCollapsed = false;
    let lastSpoilerUnlockedCount = 0;
    let activeFieldNoteLens = "dynamics";

    const stage3dWrap = root.querySelector("#klens-stage3d-wrap");
    const railHost = root.querySelector("#klens-rail");
    const timelineHost = root.querySelector("#klens-timeline");
    const lensDockHost = root.querySelector("#klens-lens-dock");

    const stage3d = global.KLensStage3D.mount(stage3dWrap, bundle, store);
    const timeline = global.KLensTimeline.mount(timelineHost, bundle, store);
    const marginalia = global.KLensMarginalia.mount(railHost, bundle, store);
    const lensStrip = global.KLensLensStrip.mount(lensDockHost, bundle, store, { copyText });

    function normalizeSurfaceName(name) {
      const low = String(name || "observatory").trim().toLowerCase();
      if (low === "folio") return "folio";
      if (low === "journey") return "journey";
      return "observatory";
    }

    let activeSurface = normalizeSurfaceName(global.__KLENS_DEFAULT_SURFACE__);
    let folioSurface = null;
    let journeySurface = null;

    const folioHost = document.createElement("div");
    folioHost.id = "klens-folio-root";
    folioHost.hidden = true;
    document.body.appendChild(folioHost);

    const journeyHost = document.createElement("div");
    journeyHost.id = "klens-journey-root";
    journeyHost.hidden = true;
    document.body.appendChild(journeyHost);

    function setSurface(nextSurface) {
      const target = normalizeSurfaceName(nextSurface);
      if (target === "folio" && folioSurface) {
        activeSurface = "folio";
        root.hidden = true;
        if (journeySurface) journeySurface.hide();
        folioSurface.show();
      } else if (target === "journey" && journeySurface) {
        activeSurface = "journey";
        root.hidden = true;
        if (folioSurface) folioSurface.hide();
        journeySurface.show();
      } else {
        activeSurface = "observatory";
        if (folioSurface) folioSurface.hide();
        if (journeySurface) journeySurface.hide();
        root.hidden = false;
        global.requestAnimationFrame(() => {
          stage3d.resize();
          renderActiveLensStage(false);
          timeline.render();
        });
      }
      return activeSurface;
    }

    if (global.KLensFolio && typeof global.KLensFolio.mount === "function") {
      folioSurface = global.KLensFolio.mount(folioHost, bundle, store, {
        onSwitchSurface: setSurface,
        onSwitchObservatory: () => setSurface("observatory"),
        onSwitchJourney: () => setSurface("journey"),
        copyText,
      });
    }
    if (global.KLensJourney && typeof global.KLensJourney.mount === "function") {
      journeySurface = global.KLensJourney.mount(journeyHost, bundle, store, {
        onSwitchSurface: setSurface,
        copyText,
      });
    }
    if (folioBtn) {
      folioBtn.hidden = !folioSurface;
      folioBtn.addEventListener("click", () => setSurface("folio"));
    }
    if (journeyBtn) {
      journeyBtn.hidden = !journeySurface;
      journeyBtn.addEventListener("click", () => setSurface("journey"));
    }

    let currentSvgEl = null;

    function buildLensState(st) {
      return {
        focus: st.focus.slice(),
        focusSpeakerId: st.focus.length > 0 ? st.focus[0] : null,
        compareSpeakerId: st.focus.length > 1 ? st.focus[1] : null,
        basinFocus: st.basinFocus,
        hoveredSpeaker: st.hoveredSpeaker,
        terrainMode: st.terrainMode,
        activeLens: st.activeLens,
        time: {
          now: st.time.now,
          roundFloat: st.time.roundFloat,
          range: st.time.range ? st.time.range.slice() : null,
        },
        roundIndex: st.time.now,
        onFocusSpeaker: (sid, shiftKey) => store.commitSpeakerFocus(sid, Boolean(shiftKey)),
        onFocusBasin: (bid) => store.commitBasinFocus(bid),
        onSeekRound: (rIdx) => store.setRound(rIdx, true),
      };
    }

    function renderActiveLensStage(triggerReveal) {
      const st = store.getState();
      const key = st.activeLens || "dynamics";
      const is3D = key === "dynamics";

      l2Stage.dataset.theme = exportTheme;
      l2Stage.hidden = is3D;
      stageCol.classList.toggle("is-l2-active", !is3D);
      stageCol.classList.toggle("is-l2-paper", !is3D && exportTheme === "paper");
      stage3d.setPipMode(!is3D);

      if (is3D) {
        l2Stage.classList.remove("is-revealing");
        currentSvgEl = null;
        return;
      }

      if (triggerReveal) {
        l2Stage.classList.remove("is-revealing");
        void l2Stage.offsetWidth;
        l2Stage.classList.add("is-revealing");
      }

      const viewMeta =
        (global.KLensDoi &&
          global.KLensDoi.ALL_20_VIEWS.find((v) => v.key === key)) || { label: key };
      l2Title.textContent = `${viewMeta.label} Lens`;
      exportDossierBtn.hidden = !Object.prototype.hasOwnProperty.call(DOSSIER_HEIGHTS, key);

      if (st.focus.length === 2) {
        const sA = store.speakerById.get(st.focus[0]);
        const sB = store.speakerById.get(st.focus[1]);
        l2FocusChip.hidden = false;
        l2FocusChip.textContent = `${(sA && sA.short_name) || st.focus[0]} vs ${(sB && sB.short_name) || st.focus[1]}`;
      } else if (st.focus.length === 1) {
        const sA = store.speakerById.get(st.focus[0]);
        l2FocusChip.hidden = false;
        l2FocusChip.textContent = `Focus: ${(sA && sA.short_name) || st.focus[0]}`;
      } else if (st.basinFocus !== null) {
        const bObj = BASINS.find((b, idx) => (b.id !== undefined ? b.id : idx) === st.basinFocus);
        l2FocusChip.hidden = false;
        l2FocusChip.textContent = `Basin: ${(bObj && bObj.label) || st.basinFocus}`;
      } else {
        l2FocusChip.hidden = true;
      }

      const lensesRegistry = global.KLensLenses || {};
      const renderer = lensesRegistry[key];
      const svgLib = global.KLensSvg;
      l2SvgHost.innerHTML = "";
      currentSvgEl = null;

      if (!renderer || typeof renderer.render !== "function") {
        l2SvgHost.innerHTML = `<div class="ctx-empty">Lens renderer "${escapeHtml(key)}" is not loaded.</div>`;
        return;
      }

      const w = Math.max(320, Math.round(l2SvgHost.clientWidth || 860));
      const h = Math.max(240, Math.round(l2SvgHost.clientHeight || 540));
      try {
        const renderFn = () =>
          renderer.render(bundle, buildLensState(st), { width: w, height: h, theme: exportTheme });
        const svgNode =
          svgLib && typeof svgLib.withTheme === "function"
            ? svgLib.withTheme(exportTheme, renderFn)
            : renderFn();
        if (svgNode && svgNode.nodeType) {
          svgNode.style.width = "100%";
          svgNode.style.height = "100%";
          l2SvgHost.appendChild(svgNode);
          currentSvgEl = svgNode;
        } else if (svgNode && typeof svgNode.toXml === "function") {
          l2SvgHost.innerHTML = svgNode.toXml();
          currentSvgEl = l2SvgHost.querySelector("svg");
        }
      } catch (err) {
        l2SvgHost.innerHTML = `<div class="ctx-empty">Unable to render ${escapeHtml(key)} lens.</div>`;
        if (typeof console !== "undefined" && console.error) console.error(err);
      }
    }

    function getVisibleAlerts() {
      const st = store.getState();
      if (!st.spoilerFree) return ALL_ALERTS;
      return ALL_ALERTS.filter((a) => a.roundIndex <= st.time.now);
    }

    function renderAlertsPopover() {
      const visible = getVisibleAlerts();
      if (visible.length === 0) {
        alertsList.innerHTML = `<div class="ap-empty">No alerts revealed up to the current round.</div>`;
        return;
      }
      alertsList.innerHTML = visible
        .map((a, idx) => {
          const lvlCls =
            a.level === "CRITICAL" || a.level === "ERROR"
              ? "crit"
              : a.level === "WARNING"
                ? "warn"
                : "info";
          const lensLbl = LENS_SHORT_LABEL[a.lens] || a.lens;
          const paperHtml = a.paper_id
            ? `<span class="ap-paper">arXiv:${escapeHtml(a.paper_id)}</span>`
            : "";
          return `
            <button type="button" class="ap-item" data-alert-idx="${idx}" data-round-idx="${a.roundIndex}" data-target-lens="${escapeHtml(a.lens)}">
              <div class="ap-item-top">
                <span class="ap-round">R${escapeHtml(a.round_id)}</span>
                <span class="ap-lvl tone-${lvlCls}">${escapeHtml(a.level)}</span>
                <span class="ap-code">${escapeHtml(a.code)}</span>
              </div>
              <div class="ap-msg">${escapeHtml(a.message)}</div>
              <div class="ap-item-foot">
                ${paperHtml}
                <span class="ap-lens">Open ${escapeHtml(lensLbl)} →</span>
              </div>
            </button>
          `;
        })
        .join("");
    }

    function setAlertsOpen(next) {
      alertsOpen = Boolean(next) && getVisibleAlerts().length > 0;
      alertsPopover.hidden = !alertsOpen;
      alertsPill.setAttribute("aria-expanded", alertsOpen ? "true" : "false");
      if (alertsOpen) renderAlertsPopover();
    }

    function getVisibleFieldNotes() {
      const st = store.getState();
      if (!st.spoilerFree) return FIELD_NOTES;
      return FIELD_NOTES.filter((b) => b.roundIndex <= st.time.now);
    }

    function updateFieldNotesUi(checkSpoilerUnlock) {
      if (FIELD_NOTES.length === 0) {
        fieldNotesEl.hidden = true;
        return;
      }
      fieldNotesEl.hidden = false;
      const st = store.getState();
      const visible = getVisibleFieldNotes();
      if (checkSpoilerUnlock && st.spoilerFree) {
        if (visible.length > lastSpoilerUnlockedCount && visible.length > 0) {
          const newest = visible[visible.length - 1];
          showToast(`Field Note unlocked · R${newest.roundId}`);
        }
      }
      lastSpoilerUnlockedCount = visible.length;

      fnStrip.classList.toggle("is-collapsed", fieldNotesCollapsed);
      if (visible.length === 0) {
        fnLabelBtn.textContent = "Field Notes · Advance";
        fnNextBtn.disabled = true;
        fnCard.hidden = true;
        return;
      }
      fnNextBtn.disabled = false;
      const shownNum = fieldNoteIdx >= 0 && fieldNoteIdx < visible.length ? fieldNoteIdx + 1 : 1;
      fnLabelBtn.textContent = `Field Notes ${shownNum}/${visible.length}`;
      if (fieldNoteIdx >= visible.length) {
        fieldNoteIdx = visible.length - 1;
        fnCard.hidden = true;
      }
    }

    function activateFieldNote(idx) {
      const visible = getVisibleFieldNotes();
      if (visible.length === 0) return null;
      const clamped = ((idx % visible.length) + visible.length) % visible.length;
      fieldNoteIdx = clamped;
      const beat = visible[clamped];
      store.setRound(beat.roundIndex, true);
      if (Array.isArray(beat.focusIds) && beat.focusIds.length > 0) {
        store.setFocus(beat.focusIds);
      } else {
        store.clearFocus();
      }
      if (stage3d && typeof stage3d.morphForLens === "function") {
        stage3d.morphForLens(beat.lens);
      }
      activeFieldNoteLens = beat.lens || "dynamics";
      fnKicker.textContent = `${beat.kicker}  ·  ${clamped + 1}/${visible.length}`;
      fnBody.textContent = beat.note;
      const lensLbl = LENS_SHORT_LABEL[activeFieldNoteLens] || activeFieldNoteLens;
      fnOpenLensBtn.textContent = `Inspect in ${lensLbl} →`;
      fnOpenLensBtn.hidden = activeFieldNoteLens === store.getState().activeLens;
      fnCard.hidden = false;
      fieldNotesCollapsed = false;
      updateFieldNotesUi(false);
      return beat;
    }

    function updateTopbarMetrics() {
      const st = store.getState();
      root.dataset.mobileTab = st.mobileTab;
      if (T === 0) return;
      const rIdx = st.time.now;
      const rObj = ROUNDS[rIdx] || ROUNDS[T - 1];
      const okawaGuard = isOkawaLockInWatch(rIdx, rObj);
      if (okawaGuard) {
        regimePill.dataset.okawaGuard = "lock-in";
        regimePill.style.color = "#FBBF24";
        regimePill.style.borderColor = "#B5761A";
        regimePill.title =
          "Okawa 2D Convergence Guard (arXiv:2608.02827): Fast convergence with collapsed channel diversity (K*/N < 0.45) and low evidence novelty (< 30%) or triggered ECP — inspect Integrity & Conformal lenses for lock-in risk.";
        regimeText.textContent = "Lock-In Watch";
      } else {
        delete regimePill.dataset.okawaGuard;
        const regCol = rObj.regime_color || summary.final_regime_color || "#38bdf8";
        const regLbl = rObj.regime_label || summary.final_regime_label || rObj.regime || "Active";
        regimePill.style.color = regCol;
        regimePill.style.borderColor = regCol;
        regimePill.title = "Click to open Conformal certification lens";
        regimeText.textContent = regLbl;
      }

      const projLbl = rObj.projected_turns_label || summary.final_projected_label || "";
      if (verdictPill) {
        verdictPill.hidden = !projLbl;
        verdictPill.textContent = projLbl;
      }

      const topoRaw = String(rObj.topological_state || meta.terminal_topological_state || "Convergence");
      const topoInfo = TOPO_META[topoRaw] || TOPO_META.Convergence;
      currentTopoLens = topoInfo.lens;
      topoPill.dataset.topo = topoRaw.toLowerCase();
      topoPill.style.color = topoInfo.color;
      topoPill.style.borderColor = `${topoInfo.color}66`;
      topoPill.title = `Topological Phase: ${topoRaw} — ${topoInfo.desc} Click to inspect ${LENS_SHORT_LABEL[topoInfo.lens] || topoInfo.lens}.`;
      topoText.textContent = topoRaw;

      const visAlerts = getVisibleAlerts();
      alertsPill.hidden = visAlerts.length === 0;
      if (visAlerts.length > 0) {
        const hasCrit = visAlerts.some((a) => a.level === "CRITICAL" || a.level === "ERROR");
        const hasWarn = visAlerts.some((a) => a.level === "WARNING");
        alertsPill.dataset.level = hasCrit ? "crit" : hasWarn ? "warn" : "info";
        alertsText.textContent = `${visAlerts.length} Alert${visAlerts.length === 1 ? "" : "s"}`;
        if (alertsOpen) renderAlertsPopover();
      } else if (alertsOpen) {
        setAlertsOpen(false);
      }

      const lam = rObj.lambda_2 !== undefined ? rObj.lambda_2 : rObj.lambda2;
      if (WARMUP_PHASE_INDEX <= 1) {
        lambdaPill.textContent = "Calibrating (Ph I)";
        lambdaPill.classList.add("is-calibrating");
      } else {
        lambdaPill.classList.remove("is-calibrating");
        lambdaPill.textContent =
          typeof lam === "number" && Number.isFinite(lam) ? `|λ₂| = ${Math.abs(lam).toFixed(3)}` : "|λ₂| = n/a";
      }

      const wf = rObj.walk_forward_conf !== undefined ? rObj.walk_forward_conf : summary.final_walk_forward_confidence;
      if (WARMUP_PHASE_INDEX <= 2 && !(typeof wf === "number" && Number.isFinite(wf) && wf > 0)) {
        wfPill.textContent = `Calibrating (Ph ${WARMUP_PHASE_INDEX === 1 ? "I" : "II"})`;
        wfPill.classList.add("is-calibrating");
      } else {
        wfPill.classList.remove("is-calibrating");
        wfPill.textContent =
          typeof wf === "number" && Number.isFinite(wf) ? `WF = ${Math.round(wf * 100)}%` : "WF = n/a";
      }
    }

    function setFullscreen(active) {
      const next = Boolean(active);
      document.body.classList.toggle("is-fullscreen", next);
      fsBtn.innerHTML = next
        ? '<span class="lbl-full">✕ Exit</span><span class="lbl-short">✕</span>'
        : '<span class="lbl-full">⛶ Full</span><span class="lbl-short">⛶</span>';
      fsBtn.classList.toggle("active", next);
      global.requestAnimationFrame(() => {
        stage3d.resize();
        renderActiveLensStage();
        timeline.render();
      });
    }

    function toggleFullscreen() {
      const next = !document.body.classList.contains("is-fullscreen");
      setFullscreen(next);
      try {
        if (next && document.documentElement.requestFullscreen && !document.fullscreenElement) {
          const p = document.documentElement.requestFullscreen();
          if (p && typeof p.catch === "function") p.catch(() => {});
        } else if (!next && document.fullscreenElement && document.exitFullscreen) {
          const p = document.exitFullscreen();
          if (p && typeof p.catch === "function") p.catch(() => {});
        }
      } catch (_) {}
    }

    document.addEventListener("fullscreenchange", () => {
      if (!document.fullscreenElement && document.body.classList.contains("is-fullscreen")) {
        setFullscreen(false);
      } else {
        global.requestAnimationFrame(() => {
          stage3d.resize();
          renderActiveLensStage();
        });
      }
    });

    regimePill.addEventListener("click", () => {
      store.setActiveLens(regimePill.dataset.okawaGuard === "lock-in" ? "integrity" : "conformal");
    });
    topoPill.addEventListener("click", () => store.setActiveLens(currentTopoLens));
    alertsPill.addEventListener("click", (e) => {
      e.stopPropagation();
      setAlertsOpen(!alertsOpen);
    });
    alertsCloseBtn.addEventListener("click", () => setAlertsOpen(false));
    alertsList.addEventListener("click", (e) => {
      const item = e.target.closest(".ap-item");
      if (!item) return;
      const rIdx = Number(item.dataset.roundIdx);
      const lens = item.dataset.targetLens;
      if (Number.isFinite(rIdx)) store.setRound(rIdx, true);
      if (lens) store.setActiveLens(lens);
      setAlertsOpen(false);
    });
    document.addEventListener("click", (e) => {
      if (!alertsOpen) return;
      if (alertsPopover.contains(e.target) || alertsPill.contains(e.target)) return;
      setAlertsOpen(false);
    });
    fnToggleBtn.addEventListener("click", () => {
      fieldNotesCollapsed = !fieldNotesCollapsed;
      if (fieldNotesCollapsed) fnCard.hidden = true;
      updateFieldNotesUi(false);
    });
    fnLabelBtn.addEventListener("click", () => {
      if (fieldNotesCollapsed) {
        fieldNotesCollapsed = false;
        updateFieldNotesUi(false);
      }
      activateFieldNote(fieldNoteIdx >= 0 ? fieldNoteIdx : 0);
    });
    fnNextBtn.addEventListener("click", () => {
      activateFieldNote(fieldNoteIdx + 1);
    });
    fnDismissBtn.addEventListener("click", () => {
      fnCard.hidden = true;
    });
    fnOpenLensBtn.addEventListener("click", () => {
      if (activeFieldNoteLens) store.setActiveLens(activeFieldNoteLens);
      fnCard.hidden = true;
    });
    lambdaPill.addEventListener("click", () => store.setActiveLens("conformal"));
    provBtn.addEventListener("click", () => lensStrip.openProvenanceDialog());
    copyCliBtn.addEventListener("click", () => copyText(store.buildCliCommand(), "Copied CLI command"));
    fsBtn.addEventListener("click", toggleFullscreen);
    fsExitBtn.addEventListener("click", () => toggleFullscreen());
    return3dBtn.addEventListener("click", () => store.setActiveLens("dynamics"));
    const DOSSIER_HEIGHTS = {
      triad: 1080,
      conformal: 1080,
      rigor: 1120,
      integrity: 1100,
      paths: 1080,
      flow: 1040,
      footprints: 960,
      spectrum: 1100,
      basins: 1100,
      geometry: 1120,
      leverage: 1080,
      channels: 1160,
      narrative: 1080,
      shortcut: 1000,
      fields: 1080,
      envelopes: 1080,
      ribbons: 1040,
      evolution: 1040,
      telemetry: 1040,
      diagnostic: 1060,
    };

    function downloadRenderedSvg(density) {
      const st = store.getState();
      const key = st.activeLens || "dynamics";
      const lensesRegistry = global.KLensLenses || {};
      const renderer = lensesRegistry[key];
      const svgLib = global.KLensSvg;
      if (!renderer || typeof renderer.render !== "function" || !svgLib) {
        if (currentSvgEl && lensStrip.exportSvgElement(currentSvgEl, `klens_${key}.svg`)) {
          showToast(`Exported klens_${key}.svg`);
        }
        return;
      }
      const isDossier = density === "dossier" && Object.prototype.hasOwnProperty.call(DOSSIER_HEIGHTS, key);
      const w = 1200;
      const h = isDossier ? DOSSIER_HEIGHTS[key] : 760;
      const xml = svgLib.withTheme(exportTheme, () => {
        const vnode = renderer.render(bundle, buildLensState(st), {
          width: w,
          height: h,
          density: isDossier ? "dossier" : "compact",
          theme: exportTheme,
          virtual: true,
        });
        return svgLib.serialize(vnode);
      });
      const suffix = (isDossier ? "_dossier" : "") + (exportTheme === "paper" ? "_paper" : "");
      const filename = `klens_${key}${suffix}.svg`;
      const blob = new Blob([xml], { type: "image/svg+xml;charset=utf-8" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      showToast(`Exported ${filename}`);
    }

    exportThemeBtn.addEventListener("click", () => {
      exportTheme = exportTheme === "dark" ? "paper" : "dark";
      exportThemeBtn.textContent = exportTheme === "paper" ? "Theme: Paper" : "Theme: Dark";
      exportThemeBtn.classList.toggle("active", exportTheme === "paper");
      renderActiveLensStage(false);
    });

    exportSvgBtn.addEventListener("click", () => downloadRenderedSvg("compact"));
    exportDossierBtn.addEventListener("click", () => downloadRenderedSvg("dossier"));

    l2SvgHost.addEventListener("click", (e) => {
      const spkNode = e.target.closest("[data-speaker-id]");
      if (spkNode) {
        const sid = Number(spkNode.dataset.speakerId);
        store.commitSpeakerFocus(Number.isNaN(sid) ? spkNode.dataset.speakerId : sid, e.shiftKey);
        return;
      }
      const bNode = e.target.closest("[data-basin-id]");
      if (bNode) {
        const bid = Number(bNode.dataset.basinId);
        store.commitBasinFocus(Number.isNaN(bid) ? bNode.dataset.basinId : bid);
        return;
      }
      const rNode = e.target.closest("[data-round-index]");
      if (rNode) {
        const rIdx = Number(rNode.dataset.roundIndex);
        if (!Number.isNaN(rIdx)) store.setRound(rIdx, true);
      }
    });

    const l2ResizeObs = new ResizeObserver(() => {
      if (!l2Stage.hidden) renderActiveLensStage();
    });
    l2ResizeObs.observe(l2SvgHost);

    global.addEventListener("keydown", (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        lensStrip.openViewsDialog();
        return;
      }
      if (lensStrip.hasOpenDialog()) return;
      const tag = e.target && e.target.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;

      if (e.code === "Space") {
        e.preventDefault();
        store.togglePlay();
      } else if (e.code === "ArrowRight") {
        e.preventDefault();
        store.setRound(Math.min(T - 1, store.getState().time.now + 1), true);
      } else if (e.code === "ArrowLeft") {
        e.preventDefault();
        store.setRound(Math.max(0, store.getState().time.now - 1), true);
      } else if (e.key === "1") {
        store.setCameraPreset("iso");
      } else if (e.key === "2") {
        store.setCameraPreset("top");
      } else if (e.key === "3") {
        store.setCameraPreset("side");
      } else if (e.key === "w" || e.key === "W") {
        store.setTerrainMode(store.getState().terrainMode === "wells" ? "peaks" : "wells");
      } else if (e.key === "f" || e.key === "F") {
        toggleFullscreen();
      } else if (e.key === "Escape") {
        if (alertsOpen) {
          setAlertsOpen(false);
        } else if (!fnCard.hidden) {
          fnCard.hidden = true;
        } else if (document.body.classList.contains("is-fullscreen")) {
          setFullscreen(false);
        } else {
          store.clearFocus();
        }
      }
    });

    let lastLensRound = -1;
    store.subscribe((st, meta) => {
      if (meta.hoverOnly) return;
      updateTopbarMetrics();
      if (meta.playingTick && st.time.now === lastLensRound) return;
      lastLensRound = st.time.now;
      if (meta.lensChanged && stage3d && typeof stage3d.morphForLens === "function") {
        stage3d.morphForLens(st.activeLens);
      }
      if (meta.roundChanged || meta.optionChanged === "spoilerFree") {
        updateFieldNotesUi(Boolean(meta.roundChanged && !meta.optionChanged));
      }
      if (
        meta.lensChanged ||
        meta.focusChanged ||
        meta.roundChanged ||
        meta.rangeChanged ||
        meta.terrainModeChanged
      ) {
        renderActiveLensStage(Boolean(meta.lensChanged));
      }
    });

    updateTopbarMetrics();
    updateFieldNotesUi(false);
    renderActiveLensStage(false);
    if (activeSurface === "folio" && folioSurface) {
      setSurface("folio");
    } else if (activeSurface === "journey" && journeySurface) {
      setSurface("journey");
    }

    function pushLiveFrontier(idx) {
      const st = store.getState();
      if (idx === null || idx === undefined) {
        st.liveFrontierIdx = null;
      } else {
        const n = Number(idx);
        if (!Number.isFinite(n)) return st.liveFrontierIdx;
        st.liveFrontierIdx = T > 0 ? Math.max(0, Math.min(T - 1, Math.round(n))) : 0;
      }
      timeline.render();
      marginalia.render();
      updateTopbarMetrics();
      updateFieldNotesUi(false);
      return st.liveFrontierIdx;
    }

    const api = {
      ready: true,
      setSurface,
      getSurface: () => activeSurface,
      setFolioPlate: (plate) => (folioSurface ? folioSurface.setPlate(plate) : null),
      setFolioTheme: (t) => (folioSurface ? folioSurface.setTheme(t) : null),
      setJourneyTheme: (t) => (journeySurface ? journeySurface.setTheme(t) : null),
      setJourneyPotential: (cfg) => (journeySurface ? journeySurface.setPotentialConfig(cfg) : null),
      getJourneyState: () => (journeySurface ? journeySurface.getState() : null),
      setRound: (rFloat) => store.setRound(Number(rFloat), true),
      setFocus: (ids) => store.setFocus(ids),
      clearFocus: () => store.clearFocus(),
      setBasinFocus: (bid) => store.commitBasinFocus(bid),
      setLens: (key) => store.setActiveLens(key),
      setTerrainMode: (mode) => store.setTerrainMode(mode),
      setCameraMode: (mode) => store.setCameraMode(mode),
      setCameraPreset: (preset) => store.setCameraPreset(preset),
      setOrbitAngles: (az, pol, dist) => stage3d.setOrbitAngles(az, pol, dist),
      morphForLens: (key) => stage3d.morphForLens(key),
      setRailTab: (tab) => store.setRailTab(tab),
      setMobileTab: (tab) => store.setMobileTab(tab),
      setContextMode: (mode) => store.setContextMode(mode),
      setRange: (range) => store.setRange(range),
      setSpoilerFree: (flag) => store.setOption("spoilerFree", Boolean(flag)),
      pushLiveFrontier,
      openAlerts: () => setAlertsOpen(true),
      closeAlerts: () => setAlertsOpen(false),
      getFieldNotes: () => getVisibleFieldNotes().slice(),
      goToFieldNote: (i) => activateFieldNote(Number(i) || 0),
      setOptions: (opts) => {
        const o = opts || {};
        if (typeof o.terrain === "boolean") store.setOption("showTerrain", o.terrain);
        if (typeof o.tethers === "boolean") store.setOption("showTethers", o.tethers);
        if (typeof o.forecast === "boolean") store.setOption("showForecast", o.forecast);
        if (typeof o.trails === "boolean") store.setOption("showTrails", o.trails);
        if (o.terrainMode === "wells" || o.terrainMode === "peaks") store.setTerrainMode(o.terrainMode);
      },
      toggleFullscreen,
      setFullscreen,
      openViews: () => lensStrip.openViewsDialog(),
      openProvenance: () => lensStrip.openProvenanceDialog(),
      copyCli: () => {
        const cmd = store.buildCliCommand();
        copyText(cmd, "Copied CLI command");
        return cmd;
      },
      getCliCommand: () => store.buildCliCommand(),
      renderNow: () => {
        stage3d.renderNow();
        renderActiveLensStage();
        timeline.render();
        marginalia.render();
        lensStrip.render();
      },
      getState: () => {
        const st = store.getState();
        return {
          focus: st.focus.slice(),
          basinFocus: st.basinFocus,
          activeLens: st.activeLens,
          terrainMode: st.terrainMode,
          cameraMode: st.cameraMode,
          cameraPreset: st.cameraPreset,
          railTab: st.railTab,
          mobileTab: st.mobileTab,
          contextMode: st.contextMode,
          spoilerFree: Boolean(st.spoilerFree),
          liveFrontierIdx: st.liveFrontierIdx,
          isPlaying: st.isPlaying,
          time: {
            now: st.time.now,
            roundFloat: st.time.roundFloat,
            range: st.time.range ? st.time.range.slice() : null,
          },
        };
      },
      getSummary: () => {
        const st = store.getState();
        return {
          ready: true,
          nRounds: T,
          nSpeakers: N,
          currentRound: st.time.roundFloat,
          terrainMode: st.terrainMode,
          activeLens: st.activeLens,
          focus: st.focus.slice(),
          basinFocus: st.basinFocus,
          finalRegime: summary.final_regime || (ROUNDS[T - 1] && ROUNDS[T - 1].regime) || null,
          finalLabel:
            summary.final_projected_label ||
            (ROUNDS[T - 1] && ROUNDS[T - 1].projected_turns_label) ||
            null,
          basins: BASINS.map((b) => b.label),
        };
      },
    };

    global.__KLENS_APP__ = api;
    global.KLENS_FURNAS = api;
    global.KLENS_DYNAMICS = api;
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", boot, { once: true });
  } else {
    boot();
  }
})(window);
