(function (global) {
  "use strict";

  function getSpeakerId(spk, idx) {
    if (spk && spk.id !== undefined && spk.id !== null) return spk.id;
    if (spk && spk.idx !== undefined && spk.idx !== null) return spk.idx;
    return idx;
  }

  function createStore(bundle, defaultLens) {
    const rounds = (bundle && Array.isArray(bundle.rounds) ? bundle.rounds : []);
    const speakers = (bundle && Array.isArray(bundle.speakers) ? bundle.speakers : []);
    const T = rounds.length;

    const speakerById = new Map();
    const speakerIndexById = new Map();
    const spokenRoundsBySpeaker = new Map();

    for (let i = 0; i < speakers.length; i++) {
      const sid = getSpeakerId(speakers[i], i);
      speakerById.set(sid, speakers[i]);
      speakerIndexById.set(sid, i);
      spokenRoundsBySpeaker.set(sid, []);
    }

    const roundStateBySpeaker = rounds.map((r, rIdx) => {
      const m = new Map();
      const arr = r.speaker_states || r.speakers || [];
      const resolvedIdx = r.round_index !== undefined ? r.round_index : rIdx;
      for (let i = 0; i < arr.length; i++) {
        const st = arr[i];
        const sid = st.speaker_id !== undefined ? st.speaker_id : st.speaker_idx;
        m.set(sid, st);
        const spoke = Boolean(st.spoken !== undefined ? st.spoken : st.active);
        if (spoke) {
          if (!spokenRoundsBySpeaker.has(sid)) spokenRoundsBySpeaker.set(sid, []);
          spokenRoundsBySpeaker.get(sid).push(resolvedIdx);
        }
      }
      return m;
    });

    const tierASet = (global.KLensDoi && global.KLensDoi.TIER_A_KEYS) ||
      new Set([
        "dynamics",
        "paths",
        "fields",
        "evolution",
        "telemetry",
        "diagnostic",
        "footprints",
        "ribbons",
        "envelopes",
        "geometry",
        "narrative",
        "triad",
        "flow",
        "leverage",
        "shortcut",
        "conformal",
        "rigor",
        "integrity",
        "basins",
        "spectrum",
      ]);

    const initialLens = tierASet.has(defaultLens) ? defaultLens : "dynamics";
    const lastIdx = Math.max(0, T - 1);

    const state = {
      focus: [],
      basinFocus: null,
      hoveredSpeaker: null,
      time: {
        now: lastIdx,
        roundFloat: lastIdx,
        range: null,
      },
      isPlaying: false,
      speedMult: 1.0,
      autoSpin: false,
      activeLens: initialLens,
      cameraMode: "room",
      cameraPreset: "iso",
      terrainMode: "wells",
      showTerrain: true,
      showTethers: true,
      showForecast: true,
      showTrails: true,
      railTab: "roster",
      mobileTab: "roster",
      contextMode: "full",
      quietExpanded: false,
    };

    const listeners = new Set();

    function notify(meta) {
      const info = meta || {};
      listeners.forEach((fn) => {
        try {
          fn(state, info);
        } catch (err) {
          if (typeof console !== "undefined" && console.error) {
            console.error(err);
          }
        }
      });
    }

    function clampRound(val) {
      if (T <= 0) return 0;
      const n = Number(val);
      if (!Number.isFinite(n)) return state.time.roundFloat;
      return Math.max(0, Math.min(T - 1, n));
    }

    function setRound(rFloat, stopPlay, metaExtra) {
      const clamped = clampRound(rFloat);
      const nextNow = Math.round(clamped);
      const shouldStop = stopPlay !== false;
      const changed =
        Math.abs(clamped - state.time.roundFloat) > 1e-6 ||
        nextNow !== state.time.now ||
        (shouldStop && state.isPlaying);
      if (!changed) return;
      state.time.roundFloat = clamped;
      state.time.now = nextNow;
      if (shouldStop) state.isPlaying = false;
      notify(Object.assign({ roundChanged: true }, metaExtra || {}));
    }

    function setRange(range) {
      if (!range || !Array.isArray(range) || range.length < 2 || T <= 1) {
        if (state.time.range === null) return;
        state.time.range = null;
        notify({ rangeChanged: true });
        return;
      }
      const a = Math.max(0, Math.min(T - 1, Math.round(range[0])));
      const b = Math.max(0, Math.min(T - 1, Math.round(range[1])));
      const lo = Math.min(a, b);
      const hi = Math.max(a, b);
      if (lo === hi) {
        if (state.time.range === null) return;
        state.time.range = null;
        notify({ rangeChanged: true });
        return;
      }
      if (state.time.range && state.time.range[0] === lo && state.time.range[1] === hi) return;
      state.time.range = [lo, hi];
      notify({ rangeChanged: true });
    }

    function setPlaying(flag) {
      const next = Boolean(flag);
      if (next && T > 1 && state.time.roundFloat >= T - 1.001) {
        state.time.roundFloat = 0;
        state.time.now = 0;
      }
      if (state.isPlaying === next) return;
      state.isPlaying = next;
      notify({ playChanged: true });
    }

    function togglePlay() {
      setPlaying(!state.isPlaying);
    }

    function setSpeed(mult) {
      const n = Number(mult);
      if (!Number.isFinite(n) || n <= 0) return;
      if (state.speedMult === n) return;
      state.speedMult = n;
      notify({ speedChanged: true });
    }

    function toggleAutoSpin() {
      state.autoSpin = !state.autoSpin;
      notify({ cameraChanged: true });
    }

    function commitSpeakerFocus(speakerId, shiftKey) {
      if (speakerId === null || speakerId === undefined) {
        if (state.focus.length === 0) return;
        state.focus = [];
        notify({ focusChanged: true });
        return;
      }
      if (!speakerById.has(speakerId)) return;

      if (shiftKey && state.focus.length >= 1) {
        if (state.focus[0] === speakerId) {
          state.focus = [speakerId];
        } else if (state.focus.length > 1 && state.focus[1] === speakerId) {
          state.focus = [state.focus[0]];
        } else {
          state.focus = [state.focus[0], speakerId];
        }
        state.basinFocus = null;
        notify({ focusChanged: true });
        return;
      }

      if (state.focus.length === 1 && state.focus[0] === speakerId) {
        state.focus = [];
      } else {
        state.focus = [speakerId];
        state.basinFocus = null;
      }
      notify({ focusChanged: true });
    }

    function setFocus(ids) {
      if (ids === null || ids === undefined) {
        state.focus = [];
        notify({ focusChanged: true });
        return;
      }
      const list = Array.isArray(ids) ? ids : [ids];
      const valid = [];
      for (let i = 0; i < list.length && valid.length < 2; i++) {
        if (speakerById.has(list[i]) && valid.indexOf(list[i]) === -1) {
          valid.push(list[i]);
        }
      }
      state.focus = valid;
      if (valid.length > 0) state.basinFocus = null;
      notify({ focusChanged: true });
    }

    function commitBasinFocus(basinId) {
      if (basinId === null || basinId === undefined || state.basinFocus === basinId) {
        if (state.basinFocus === null) return;
        state.basinFocus = null;
        notify({ focusChanged: true });
        return;
      }
      state.basinFocus = basinId;
      state.focus = [];
      notify({ focusChanged: true });
    }

    function clearFocus() {
      const had =
        state.focus.length > 0 ||
        state.basinFocus !== null ||
        state.time.range !== null;
      if (!had) return;
      state.focus = [];
      state.basinFocus = null;
      state.time.range = null;
      notify({ focusChanged: true, rangeChanged: true });
    }

    function setHoverSpeaker(speakerId) {
      const next = speakerId === undefined ? null : speakerId;
      if (state.hoveredSpeaker === next) return;
      state.hoveredSpeaker = next;
      notify({ hoverOnly: true });
    }

    function setActiveLens(lensKey) {
      const key = tierASet.has(lensKey) ? lensKey : "dynamics";
      if (state.activeLens === key) return;
      state.activeLens = key;
      notify({ lensChanged: true });
    }

    function setTerrainMode(mode) {
      const next = mode === "peaks" ? "peaks" : "wells";
      if (state.terrainMode === next) return;
      state.terrainMode = next;
      notify({ terrainModeChanged: true });
    }

    function setCameraMode(mode) {
      const next = mode === "track" ? "track" : "room";
      if (state.cameraMode === next) return;
      state.cameraMode = next;
      notify({ cameraChanged: true });
    }

    function setCameraPreset(preset) {
      const next = preset === "top" || preset === "side" ? preset : "iso";
      state.cameraPreset = next;
      notify({ cameraPresetChanged: true });
    }

    function setOption(key, val) {
      if (!(key in state)) return;
      const next = Boolean(val);
      if (state[key] === next) return;
      state[key] = next;
      notify({ optionChanged: key });
    }

    function setRailTab(tab) {
      const next = tab === "context" ? "context" : "roster";
      if (state.railTab === next && state.mobileTab === next) return;
      state.railTab = next;
      state.mobileTab = next;
      notify({ tabChanged: true });
    }

    function setMobileTab(tab) {
      const next = tab === "context" || tab === "lenses" ? tab : "roster";
      if (state.mobileTab === next) return;
      state.mobileTab = next;
      if (next === "roster" || next === "context") {
        state.railTab = next;
      }
      notify({ tabChanged: true });
    }

    function setContextMode(mode) {
      const next = mode === "fisheye" ? "fisheye" : "full";
      if (state.contextMode === next) return;
      state.contextMode = next;
      notify({ contextModeChanged: true });
    }

    function stepSpoken(dir) {
      if (T <= 0) return;
      const step = dir >= 0 ? 1 : -1;
      if (state.focus.length > 0) {
        const spokenList = spokenRoundsBySpeaker.get(state.focus[0]) || [];
        if (spokenList.length > 0) {
          const cur = state.time.now;
          if (step > 0) {
            for (let i = 0; i < spokenList.length; i++) {
              if (spokenList[i] > cur) {
                setRound(spokenList[i], true);
                return;
              }
            }
            setRound(spokenList[spokenList.length - 1], true);
            return;
          } else {
            for (let i = spokenList.length - 1; i >= 0; i--) {
              if (spokenList[i] < cur) {
                setRound(spokenList[i], true);
                return;
              }
            }
            setRound(spokenList[0], true);
            return;
          }
        }
      }
      setRound(Math.max(0, Math.min(T - 1, state.time.now + step)), true);
    }

    const VALID_CLI_STYLES = new Set([
      "telemetry",
      "diagnostic",
      "evolution",
      "shortcut",
      "paths",
      "flow",
      "narrative",
      "rigor",
      "fields",
      "envelopes",
      "footprints",
      "ribbons",
      "triad",
      "leverage",
      "basins",
      "spectrum",
      "conformal",
      "integrity",
      "geometry",
      "dynamics",
    ]);

    function quoteArg(str) {
      const s = String(str || "");
      return /[\s"']/.test(s) ? `"${s.replace(/"/g, '\\"')}"` : s;
    }

    function buildCliCommand(overrideStyle, options) {
      const base =
        (bundle && bundle.meta && bundle.meta.cli_command) ||
        "klens run transcript.json --style dynamics";
      const requestedStyle = overrideStyle || state.activeLens || "dynamics";
      const style = VALID_CLI_STYLES.has(requestedStyle) ? requestedStyle : "dynamics";
      let cmd = base
        .trim()
        .replace(/\s+--speaker\s+(?:"[^"]*"|'[^']*'|\S+)/g, "")
        .replace(/\s+--range\s+\S+/g, "");

      if (/--style\s+\S+/.test(cmd)) {
        cmd = cmd.replace(/--style\s+\S+/, `--style ${style}`);
      } else {
        cmd += ` --style ${style}`;
      }

      const meta = (bundle && bundle.meta) || {};
      const enc = meta.encoder || {};
      const encMode = enc.mode;
      if (encMode && encMode !== "tfidf" && !/(?:^|\s)--encoder(?:\s|=)/.test(cmd)) {
        cmd += ` --encoder ${encMode}`;
      }
      if (encMode === "dense" || encMode === "hybrid") {
        if (enc.backbone && !/(?:^|\s)--backbone(?:\s|=)/.test(cmd)) {
          cmd += ` --backbone ${enc.backbone}`;
        }
        if (enc.precision && enc.precision !== "int8" && !/(?:^|\s)--precision(?:\s|=)/.test(cmd)) {
          cmd += ` --precision ${enc.precision}`;
        }
        if (encMode === "hybrid" && enc.proposition && !/(?:^|\s)--proposition(?:\s|=)/.test(cmd)) {
          cmd += ` --proposition ${quoteArg(enc.proposition)}`;
        }
      }
      if (
        meta.threshold_mode &&
        meta.threshold_mode !== "adaptive" &&
        !/(?:^|\s)--threshold-mode(?:\s|=)/.test(cmd)
      ) {
        cmd += ` --threshold-mode ${meta.threshold_mode}`;
      }
      const maxSpk = meta.cast_filter && meta.cast_filter.max_manifold_speakers;
      if (
        typeof maxSpk === "number" &&
        Number.isFinite(maxSpk) &&
        maxSpk > 0 &&
        !/(?:^|\s)--max-speakers(?:\s|=)/.test(cmd)
      ) {
        cmd += ` --max-speakers ${Math.round(maxSpk)}`;
      }
      if (meta.narrator_mode === "manifold" && !/(?:^|\s)--narrator-mode(?:\s|=)/.test(cmd)) {
        cmd += " --narrator-mode manifold";
      }

      const themeOpt = options && options.theme;
      if (themeOpt === "paper" || themeOpt === "dark" || themeOpt === "auto") {
        if (/(?:^|\s)--theme\s+\S+/.test(cmd)) {
          cmd = cmd.replace(/--theme\s+\S+/, `--theme ${themeOpt}`);
        } else if (themeOpt !== "auto") {
          cmd += ` --theme ${themeOpt}`;
        }
      }

      if (/^klens\s+render\b/.test(cmd)) {
        if (state.focus.length > 0 && !/(?:^|\s)--focus(?:\s|=)/.test(cmd)) {
          cmd += ` --focus ${state.focus.join(",")}`;
        }
        if (Number.isFinite(state.time.now) && !/(?:^|\s)--round(?:\s|=)/.test(cmd)) {
          cmd += ` --round ${state.time.now}`;
        }
      }

      return cmd;
    }

    function getSpeakerStateAt(roundIndex, speakerId) {
      const idx = Math.max(0, Math.min(T - 1, Math.round(roundIndex)));
      const m = roundStateBySpeaker[idx];
      return m ? m.get(speakerId) || null : null;
    }

    function getLastSpokenRoundBefore(speakerId, roundIndex) {
      const list = spokenRoundsBySpeaker.get(speakerId) || [];
      let found = null;
      for (let i = 0; i < list.length; i++) {
        if (list[i] <= roundIndex) found = list[i];
        else break;
      }
      return found;
    }

    function subscribe(listener) {
      listeners.add(listener);
      return function unsubscribe() {
        listeners.delete(listener);
      };
    }

    return {
      bundle,
      speakerById,
      speakerIndexById,
      spokenRoundsBySpeaker,
      getState: () => state,
      getSpeakerStateAt,
      getLastSpokenRoundBefore,
      setRound,
      setRange,
      setPlaying,
      togglePlay,
      setSpeed,
      toggleAutoSpin,
      commitSpeakerFocus,
      setFocus,
      commitBasinFocus,
      clearFocus,
      setHoverSpeaker,
      setActiveLens,
      setTerrainMode,
      setCameraMode,
      setCameraPreset,
      setOption,
      setRailTab,
      setMobileTab,
      setContextMode,
      stepSpoken,
      buildCliCommand,
      subscribe,
    };
  }

  global.KLensState = {
    createStore,
  };
})(typeof window !== "undefined" ? window : globalThis);
