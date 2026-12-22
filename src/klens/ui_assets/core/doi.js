(function (global) {
  "use strict";

  const VIEW_GROUPS = [
    { id: "space", label: "Space" },
    { id: "participants", label: "Participants" },
    { id: "tensions", label: "Tensions" },
    { id: "certify", label: "Certify" },
  ];

  const ALL_20_VIEWS = [
    { key: "dynamics", group: "space", tier: "A", label: "3D Wells" },
    { key: "paths", group: "space", tier: "A", label: "Paths" },
    { key: "fields", group: "space", tier: "A", label: "Fields" },
    { key: "evolution", group: "space", tier: "A", label: "Evolution" },
    { key: "telemetry", group: "space", tier: "A", label: "Telemetry" },
    { key: "diagnostic", group: "space", tier: "A", label: "Diagnostic" },

    { key: "footprints", group: "participants", tier: "A", label: "Footprints" },
    { key: "ribbons", group: "participants", tier: "A", label: "Ribbons" },
    { key: "envelopes", group: "participants", tier: "A", label: "Envelopes" },
    { key: "geometry", group: "participants", tier: "A", label: "Geometry" },
    { key: "narrative", group: "participants", tier: "A", label: "Narrative" },

    { key: "triad", group: "tensions", tier: "A", label: "Triad" },
    { key: "flow", group: "tensions", tier: "A", label: "Flow" },
    { key: "leverage", group: "tensions", tier: "A", label: "Leverage" },
    { key: "channels", group: "tensions", tier: "A", label: "K-Channels" },
    { key: "shortcut", group: "tensions", tier: "A", label: "Shortcut" },

    { key: "conformal", group: "certify", tier: "A", label: "Conformal" },
    { key: "rigor", group: "certify", tier: "A", label: "Rigor" },
    { key: "integrity", group: "certify", tier: "A", label: "Integrity" },
    { key: "basins", group: "certify", tier: "A", label: "Basins" },
    { key: "spectrum", group: "certify", tier: "A", label: "Spectrum" },
  ];

  const TIER_A_KEYS = new Set(
    ALL_20_VIEWS.filter((v) => v.tier === "A").map((v) => v.key)
  );

  function getSpeakerId(spk, fallbackIdx) {
    if (spk && spk.id !== undefined && spk.id !== null) return spk.id;
    if (spk && spk.idx !== undefined && spk.idx !== null) return spk.idx;
    return fallbackIdx;
  }

  function findSpeaker(bundle, speakerId) {
    const speakers = (bundle && bundle.speakers) || [];
    for (let i = 0; i < speakers.length; i++) {
      if (getSpeakerId(speakers[i], i) === speakerId) {
        return { spk: speakers[i], idx: i };
      }
    }
    return null;
  }

  function findRoundSpeakerState(roundObj, speakerId) {
    if (!roundObj) return null;
    const states = roundObj.speaker_states || roundObj.speakers || [];
    for (let i = 0; i < states.length; i++) {
      const st = states[i];
      const sid = st.speaker_id !== undefined ? st.speaker_id : st.speaker_idx;
      if (sid === speakerId) return st;
    }
    return null;
  }

  function isSpokenState(st) {
    if (!st) return false;
    return Boolean(st.spoken !== undefined ? st.spoken : st.active);
  }

  function matrixCell(mat, i, j) {
    if (!Array.isArray(mat) || !Array.isArray(mat[i])) return null;
    const v = mat[i][j];
    return typeof v === "number" && Number.isFinite(v) ? v : null;
  }

  function speakerDistance(bundle, speakerId, focusId, roundIdx) {
    if (speakerId === focusId) return 0;

    const fEntry = findSpeaker(bundle, focusId);
    const sEntry = findSpeaker(bundle, speakerId);
    if (!fEntry || !sEntry) return 0.9;

    const fSpk = fEntry.spk;
    const fi = fEntry.idx;
    const si = sEntry.idx;
    const dspace = (bundle && bundle.dspace_summaries) || {};

    let dist = 0.78;
    if (fSpk.ally_id === speakerId || sEntry.spk.ally_id === focusId) {
      dist = Math.min(dist, 0.14);
    }
    if (fSpk.antipode_id === speakerId || sEntry.spk.antipode_id === focusId) {
      dist = Math.min(dist, 0.16);
    }

    const angle = matrixCell(dspace.pairwise_angle_deg, fi, si);
    const cosEnd = matrixCell(dspace.pairwise_cos_end, fi, si);
    const omega = matrixCell(dspace.basin_overlap_omega, fi, si);

    if (angle !== null) {
      if (angle >= 125) {
        dist = Math.min(dist, 0.18 + Math.max(0, 180 - angle) * 0.0018);
      } else if (angle <= 40) {
        dist = Math.min(dist, 0.18 + angle * 0.0025);
      }
    }
    if (cosEnd !== null) {
      const absC = Math.abs(cosEnd);
      if (absC >= 0.55) {
        dist = Math.min(dist, 0.34 - (absC - 0.55) * 0.35);
      }
    }
    if (omega !== null && omega >= 0.55) {
      dist = Math.min(dist, 0.42 - (omega - 0.55) * 0.3);
    }

    const rounds = (bundle && bundle.rounds) || [];
    const rIdx = Math.max(0, Math.min(rounds.length - 1, Math.round(roundIdx || 0)));
    const rObj = rounds[rIdx];
    if (rObj) {
      const fSt = findRoundSpeakerState(rObj, focusId);
      const sSt = findRoundSpeakerState(rObj, speakerId);
      if (isSpokenState(fSt) && isSpokenState(sSt)) {
        dist -= 0.18;
      } else if (isSpokenState(sSt)) {
        dist -= 0.08;
      }
    }

    return Math.max(0.12, Math.min(1.0, dist));
  }

  function computeSpeakerDoi(bundle, state) {
    const out = new Map();
    const speakers = (bundle && bundle.speakers) || [];
    const rounds = (bundle && bundle.rounds) || [];
    const rIdx = Math.max(
      0,
      Math.min(rounds.length - 1, Math.round((state && state.time && state.time.roundFloat) || 0))
    );
    const rObj = rounds[rIdx] || null;
    const focus = (state && Array.isArray(state.focus) ? state.focus : []).slice();
    const basinFocus = state && state.basinFocus !== undefined ? state.basinFocus : null;
    const primaryFocus = focus.length > 0 ? focus[0] : null;
    const primaryEntry = primaryFocus !== null ? findSpeaker(bundle, primaryFocus) : null;
    const primarySpk = primaryEntry ? primaryEntry.spk : null;

    const scored = [];
    for (let i = 0; i < speakers.length; i++) {
      const spk = speakers[i];
      const sid = getSpeakerId(spk, i);
      const api = typeof spk.api_score === "number" && Number.isFinite(spk.api_score)
        ? spk.api_score
        : 0.5;
      const st = findRoundSpeakerState(rObj, sid);
      const spoken = isSpokenState(st);

      let dist = 0;
      let doi = api;
      let relation = spoken ? "active" : "quiet";

      if (focus.length > 0) {
        let minD = 1.0;
        for (let k = 0; k < focus.length; k++) {
          const d = speakerDistance(bundle, sid, focus[k], rIdx);
          if (d < minD) minD = d;
        }
        dist = minD;
        doi = api - dist;

        if (focus[0] === sid) {
          relation = "focus";
          doi += 1.2;
        } else if (focus.length > 1 && focus[1] === sid) {
          relation = "compare";
          doi += 1.05;
        } else if (primarySpk && primarySpk.antipode_id === sid) {
          relation = "antipode";
        } else if (primarySpk && primarySpk.ally_id === sid) {
          relation = "ally";
        } else if (spoken) {
          relation = "active";
        } else {
          relation = "bystander";
        }
      } else if (basinFocus !== null) {
        const bw = st && Array.isArray(st.basin_weights) ? st.basin_weights[basinFocus] : null;
        const w = typeof bw === "number" && Number.isFinite(bw) ? bw : 0;
        dist = Math.max(0.05, Math.min(0.92, 1.0 - w));
        doi = api - dist + (spoken ? 0.1 : 0);
        relation = w >= 0.35 ? "in-basin" : spoken ? "active" : "bystander";
      } else {
        dist = spoken ? 0.1 : 0.42;
        doi = api + (spoken ? 0.16 : -0.14);
        relation = spoken ? "active" : "quiet";
      }

      scored.push({
        id: sid,
        doi,
        api,
        distance: dist,
        relation,
        spoken,
        inManifold: spk.in_manifold !== false,
      });
    }

    scored.sort((a, b) => b.doi - a.doi);
    const keepCount = speakers.length > 6 ? 6 : speakers.length;
    for (let i = 0; i < scored.length; i++) {
      const item = scored[i];
      const forceExpanded =
        item.relation === "focus" ||
        item.relation === "compare" ||
        item.relation === "ally" ||
        item.relation === "antipode";
      out.set(item.id, {
        doi: item.doi,
        api: item.api,
        distance: item.distance,
        relation: item.relation,
        spoken: item.spoken,
        expanded: forceExpanded || i < keepCount,
      });
    }

    return out;
  }

  function computeTemporalDoi(bundle, state) {
    const rounds = (bundle && bundle.rounds) || [];
    const T = rounds.length;
    if (T === 0) return [];

    const tNow = Math.max(
      0,
      Math.min(T - 1, Math.round((state && state.time && state.time.roundFloat) || 0))
    );
    const focus = (state && Array.isArray(state.focus) ? state.focus : []).slice();
    const basinFocus = state && state.basinFocus !== undefined ? state.basinFocus : null;
    const alpha = T > 40 ? 0.045 : T > 15 ? 0.08 : 0.12;
    const beta = 0.65;
    const sigma = Math.max(1.6, T * 0.045);

    const rows = [];
    let weightSum = 0;
    for (let t = 0; t < T; t++) {
      const r = rounds[t];
      const api = typeof r.api_score === "number" && Number.isFinite(r.api_score)
        ? r.api_score
        : r.is_pivot
          ? 0.9
          : 0.4;

      let focusActive = false;
      if (focus.length > 0) {
        for (let k = 0; k < focus.length; k++) {
          if (isSpokenState(findRoundSpeakerState(r, focus[k]))) {
            focusActive = true;
            break;
          }
        }
      } else if (basinFocus !== null && r.nearest_basin_id === basinFocus) {
        focusActive = true;
      }

      const hasAlerts = Array.isArray(r.alerts) && r.alerts.length > 0;
      const isPivot = Boolean(r.is_pivot);
      const pinned = t === tNow || isPivot || hasAlerts || focusActive || t === 0 || t === T - 1;

      const dist = Math.abs(t - tNow);
      const doi =
        api -
        alpha * dist +
        (focusActive ? beta : 0) +
        (isPivot ? 0.45 : 0) +
        (hasAlerts ? 0.35 : 0);

      const localBoost = 3.2 / (1 + (dist / sigma) * (dist / sigma));
      const pinBoost =
        (isPivot ? 1.55 : 0) +
        (focusActive ? 1.3 : 0) +
        (hasAlerts ? 1.0 : 0) +
        (t === tNow ? 0.85 : 0);
      const rawWeight = 0.52 + localBoost + pinBoost + Math.max(0, api) * 0.32;

      weightSum += rawWeight;
      rows.push({
        roundIndex: t,
        roundId: r.round_id !== undefined ? r.round_id : t + 1,
        doi,
        weight: rawWeight,
        pinned,
        focusActive,
        isPivot,
        hasAlerts,
      });
    }

    const invSum = weightSum > 1e-9 ? 1 / weightSum : 1 / T;
    for (let t = 0; t < T; t++) {
      rows[t].weight *= invSum;
    }
    return rows;
  }

  function computeLensDoi(bundle, state) {
    const salience = (bundle && bundle.lens_salience) || {};
    const rounds = (bundle && bundle.rounds) || [];
    const rIdx = Math.max(
      0,
      Math.min(rounds.length - 1, Math.round((state && state.time && state.time.roundFloat) || 0))
    );
    const rObj = rounds[rIdx] || null;
    const focus = (state && Array.isArray(state.focus) ? state.focus : []).slice();
    const basinFocus = state && state.basinFocus !== undefined ? state.basinFocus : null;
    const activeLens = (state && state.activeLens) || "dynamics";

    const lam2 = rObj ? (rObj.lambda_2 !== undefined ? rObj.lambda_2 : rObj.lambda2) : null;
    const hasAlerts = rObj && Array.isArray(rObj.alerts) && rObj.alerts.length > 0;
    const highCertify =
      (typeof lam2 === "number" && Math.abs(lam2) >= 0.95) ||
      hasAlerts ||
      (rObj && (rObj.regime === "DIVERGING" || rObj.regime === "DEADLOCK"));

    const groupBoost = {
      space: basinFocus !== null ? 0.28 : focus.length === 0 ? 0.14 : 0,
      participants: focus.length === 1 ? 0.36 : focus.length === 2 ? 0.16 : 0,
      tensions: focus.length === 2 ? 0.44 : focus.length === 1 ? 0.14 : 0,
      certify: highCertify ? 0.34 : basinFocus !== null ? 0.12 : 0,
    };

    const metaSummary = (bundle && bundle.meta && bundle.meta.summary) || {};
    const fallbackResidues = {
      dynamics:
        typeof metaSummary.spread_ratio === "number"
          ? `${metaSummary.spread_ratio.toFixed(2)}× spread`
          : `${rounds.length} rounds`,
      paths: `${((bundle && bundle.basins) || []).length} basins`,
      fields: "PC3 strata",
      evolution: `${rounds.length} rounds`,
      telemetry:
        typeof lam2 === "number" ? `|λ₂|=${Math.abs(lam2).toFixed(3)}` : "unit disk",
      diagnostic: "conic audit",
      footprints: `${((bundle && bundle.speakers) || []).length} profiles`,
      ribbons: "strata spines",
      envelopes: "membranes",
      geometry: "Layer 2 atlas",
      narrative: "catalysts",
      triad: "angle triad",
      flow: "transitions",
      leverage: "LOO impact",
      shortcut: "counterfactual",
      conformal:
        typeof lam2 === "number" ? `|λ₂|=${Math.abs(lam2).toFixed(3)}` : "certificate",
      rigor: "diagnostics",
      integrity: hasAlerts ? `${rObj.alerts.length} alert` : "audited",
      basins: "phase flow",
      spectrum: "waterfall",
    };

    return ALL_20_VIEWS.map((def) => {
      const entry = salience[def.key] || {};
      const baseApi =
        typeof entry.api === "number" && Number.isFinite(entry.api)
          ? entry.api
          : def.tier === "A"
            ? 0.65
            : 0.35;
      const doi = Math.max(0, Math.min(1.5, baseApi + (groupBoost[def.group] || 0)));
      const tier = entry.tier || def.tier;
      const residue =
        entry.residue !== undefined && entry.residue !== null && String(entry.residue).length > 0
          ? String(entry.residue)
          : fallbackResidues[def.key] || "";
      const label = entry.label || def.label;
      return {
        key: def.key,
        group: def.group,
        tier,
        label,
        residue,
        doi,
        emphasized: def.key === activeLens || doi >= 0.85,
      };
    });
  }

  global.KLensDoi = {
    VIEW_GROUPS,
    ALL_20_VIEWS,
    TIER_A_KEYS,
    speakerDistance,
    computeSpeakerDoi,
    computeTemporalDoi,
    computeLensDoi,
  };
})(window);
