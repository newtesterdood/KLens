from __future__ import annotations

import hashlib
import math
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from klens.monograph.schema import STORY_SCHEMA_VERSION, StoryBeat, StoryDocument

PAPER_ORDER: Tuple[str, ...] = (
    "2608.05956",
    "2610.28285",
    "2506.15589",
    "2602.03794",
    "2603.20324",
    "2612.03780",
    "2605.15343",
    "2606.00820",
    "2608.02827",
    "2602.12583",
    "2410.19685",
    "1009.2653",
    "guo2015_echo",
    "1112.3670",
)

PAPER_CATALOG_META: Dict[str, Dict[str, str]] = {
    "2608.05956": {
        "short": "Khan & Dey",
        "title": "Certifying Collective Reasoning via Koopman Spectral Analysis",
        "default_dataset": "samples/scotus_trump_v_us_2024.json",
        "epistemic_guard": (
            "Asymptotic contraction (|λ₂| < 1) does not imply monotone convergence when non-normal "
            "coupling lifts ||K_sub^k||₂ > 1. Always read T_cert jointly with Walk-Forward Fit Confidence "
            "(WF Fit Conf), and interpret top λ₂ mode loadings as bilateral bargaining poles rather than "
            "third-party saboteur labels."
        ),
    },
    "2610.28285": {
        "short": "Dey & Marchetti",
        "title": "Conformal Koopman Certificates",
        "default_dataset": "samples/scotus_trump_v_us_2024.json",
        "epistemic_guard": (
            "Distinguish exchangeable cross-session Split CP (solid Indigo border; 91.75% pooled empirical "
            "coverage) from single-trace rolling empirical envelopes (dashed Ochre diagnostic, non-exchangeable). "
            "Exact finite-sample quantiles become ∞ whenever n_cal < 1/δ - 1, and Theorem 2 certified decision "
            "margins require cross-session Split CP paired with calibrated NLI stances."
        ),
    },
    "2506.15589": {
        "short": "Bakker",
        "title": "Multi-Agent, Multi-Scale Systems with the Koopman Operator",
        "default_dataset": "samples/fomc_monetary_policy_aug2011.json",
        "epistemic_guard": (
            "Static mean-trajectory clustering erases mid-deliberation side-switchers inside blurred macro "
            "centroids. Always read macro faction contraction alongside micro residual spread, Hungarian "
            "cluster migration arcs, and multi-agent transient amplification ||K_sub^k||₂."
        ),
    },
    "2602.03794": {
        "short": "Yang et al.",
        "title": "Agent Scaling via Diversity",
        "default_dataset": "samples/real_llm_negotiation_gpt4_coop.json",
        "epistemic_guard": (
            "Never compare raw uncentered K* across different embedding backbones or cast sizes: narrow-cone "
            "encoders compress effective rank (e.g., BGE drops Plato K* from 6.59 to 2.38), and RANDOM_NULL "
            "achieves ρ = +0.996 from headcount alone. Pair K* with K*/N_active utilization, encoder provenance, "
            "and unified-sign leave-one-out ΔK*."
        ),
    },
    "2603.20324": {
        "short": "Maryanskyy et al.",
        "title": "When Agents Disagree: The Selection Bottleneck",
        "default_dataset": "samples/real_llm_werewolf_gpt5_vs_gemini.json",
        "epistemic_guard": (
            "Geometric 90° orthogonality is structural, not moral: institutional chairs (e.g., Roberts, Duke, "
            "Bonner, Hymes) register as Procedural Chairs (✧) rather than hostile saboteurs (✦). Fixed cosine "
            "cutoffs (-0.60) collapse at d=300 (0/25), bridge_score is hatched n/a whenever fewer than two "
            "multi-member factions exist, and consensus-mimicking wolves require behavioral cross-checks."
        ),
    },
    "2612.03780": {
        "short": "Kong et al.",
        "title": "DISSENT: Breaking False Consensus",
        "default_dataset": "samples/real_llm_debate_bitcoin.json",
        "epistemic_guard": (
            "Unsupervised False-Consensus Risk (FCR = 0.371 in benchmarks) cannot detect factual error on its "
            "own because truthful answers saturate evidence faster than falsehoods. Treat the Evidence Collapse "
            "Point (ECP) as an adaptive stopping and external-verifier trigger rather than a truth oracle."
        ),
    },
    "2605.15343": {
        "short": "Yang, Flechtner, Dailisan & Bakker",
        "title": "Belief Engine: Auditable Agent Stance",
        "default_dataset": "samples/fda_aducanumab_adcom.json",
        "epistemic_guard": (
            "Always inspect the Stance Source badge and within-session Bayesian R² (benchmark mean 0.11–0.16): "
            "bag-of-words fails post-debate correlation (r = 0.099), SVD projection is negation-blind, DeBERTa "
            "exhibits rewording polarity asymmetry, and low-R² (< 0.25) glyphs must be read with caution."
        ),
    },
    "2606.00820": {
        "short": "Hao et al.",
        "title": "Not All Flips Are Conformity",
        "default_dataset": "samples/real_llm_debate_boolean_logic.json",
        "epistemic_guard": (
            "Unsupervised echo_ratio (0.472) cannot separate genuine self-correction from sycophantic conformity "
            "because language models exhibit a 37% self-flip baseline even without peer persuasion. Pair "
            "low-novelty convergence counts with a domain verifier or self-reflection control."
        ),
    },
    "2608.02827": {
        "short": "Okawa",
        "title": "Emergence of Biased Consensus",
        "default_dataset": "samples/real_llm_negotiation_targeted_adv.json",
        "epistemic_guard": (
            "Fast spectral contraction is not inherently healthy: homogeneous low-temperature swarms converge "
            "fastest precisely when locking into shared bias. Read convergence on two axes — fast + diverse "
            "(Viridian Grounded) versus fast + collapsed K* and novelty (Warm Ochre Homogeneous Lock-In Risk)."
        ),
    },
    "2602.12583": {
        "short": "He et al.",
        "title": "Opinion Dynamics with LLM Agents",
        "default_dataset": "samples/debate_bush_clinton_perot_1992.json",
        "epistemic_guard": (
            "Asymmetric lead-lag transfer L_ij captures sequential topic alignment, not guaranteed causal "
            "persuasion. Ungated silent carry-forward historically fabricated Anchor = 1.0, so Anchor status "
            "strictly requires at least ceil(0.5 * T) observed spoken rounds."
        ),
    },
    "2410.19685": {
        "short": "Aranda, Díaz, Gaona & Valencia",
        "title": "The Sound of Silence in Social Networks",
        "default_dataset": "samples/scotus_bruen_oral_argument.json",
        "epistemic_guard": (
            "Silence is a first-class dynamical state (SOM- vs SOM+), never invisible preprocessing noise. "
            "KLens enforces SilencePolicy.GATED with read-only carry-forward Z_cf so 1-turn silent ghosts "
            "cannot impersonate stubborn Anchors, rendering silent holds as hollow dashed Warm-Stone glyphs."
        ),
    },
    "1009.2653": {
        "short": "Acemoglu, Como, Fagnani & Ozdaglar",
        "title": "Opinion Fluctuations and Disagreement in Social Networks",
        "default_dataset": "samples/fomc_monetary_policy_aug2011.json",
        "epistemic_guard": (
            "Persistent fluctuations with |λ₂| hovering near unity reflect the ergodic disagreement equilibrium "
            "of competing stubborn agents rather than EDMD solver failure. Stubborn anchoring rings are only "
            "credited after passing the >= ceil(0.5 * T) observed-speech gate."
        ),
    },
    "guo2015_echo": {
        "short": "Guo, Blundell, Wallach & Heller",
        "title": "The Bayesian Echo Chamber: Modeling Social Influence via Linguistic Accommodation",
        "default_dataset": "samples/scotus_trump_v_us_2024.json",
        "epistemic_guard": (
            "KLens's controlled LOTO placebo audit falsified universal dense Hawkes linguistic accommodation on "
            "SCOTUS and FOMC transcripts: pooled lag echoes were 100% Simpson's Paradox (Q7 implied α_95% <= "
            "0.5%). Always stratify by origin round and separate shared topical cohesion from directed echo."
        ),
    },
    "1112.3670": {
        "short": "Danescu-Niculescu-Mizil, Lee, Pang & Kleinberg",
        "title": "Echoes of Power: Language Effects and Power Differences in Social Interaction",
        "default_dataset": "samples/scotus_trump_v_us_2024.json",
        "epistemic_guard": (
            "Null same-topic Hawkes echo (α_95% <= 0.5%) does not imply absence of institutional power. "
            "KLens's agenda provenance audit establishes 'Power Sets Agenda': high-authority questioners steer "
            "which topics enter the manifold rather than forcing immediate same-topic word-mimicry."
        ),
    },
}


def list_paper_story_ids() -> List[str]:
    return list(PAPER_ORDER)


def _norm_paper_id(paper_id: str) -> str:
    raw = str(paper_id or "").strip()
    if raw.lower().startswith("arxiv:"):
        raw = raw.split(":", 1)[1].strip()
    for pid in PAPER_ORDER:
        if pid.lower() == raw.lower():
            return pid
    raise ValueError(
        f"Unknown paper_id {paper_id!r}. Expected one of: {', '.join(PAPER_ORDER)}"
    )


def _num(val: Any) -> Optional[float]:
    if val is None or isinstance(val, bool):
        return None
    try:
        f = float(val)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _fmt(val: Any, digits: int = 3, fallback: str = "n/a") -> str:
    f = _num(val)
    if f is None:
        return fallback
    return f"{f:.{digits}f}"


def _fmt_pct(val: Any, digits: int = 1, fallback: str = "n/a") -> str:
    f = _num(val)
    if f is None:
        return fallback
    return f"{f * 100.0:.{digits}f}%"


def _fmt_int(val: Any, fallback: str = "n/a") -> str:
    f = _num(val)
    if f is None:
        return fallback
    return str(int(round(f)))


def _fmt_rounds(val: Any, fallback: str = "unbounded") -> str:
    f = _num(val)
    if f is None:
        return fallback
    return f"{int(round(f))} rounds"


def _clip_clean(text: str, max_chars: int = 210) -> str:
    cleaned = re.sub(r"\s+", " ", str(text or "")).strip()
    if len(cleaned) <= max_chars:
        return cleaned
    clipped = cleaned[: max_chars - 1].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return (clipped or cleaned[: max_chars - 1]) + "…"


def _dict(obj: Any) -> Dict[str, Any]:
    return obj if isinstance(obj, dict) else {}


def _list(obj: Any) -> List[Any]:
    return obj if isinstance(obj, list) else []


def _speaker_lookup(bundle: Dict[str, Any]) -> Tuple[Dict[int, str], Dict[str, int]]:
    id_to_name: Dict[int, str] = {}
    name_to_id: Dict[str, int] = {}
    for spk in _list(bundle.get("speakers")):
        if not isinstance(spk, dict):
            continue
        sid = spk.get("id")
        if sid is None:
            continue
        name = str(spk.get("name") or spk.get("short_name") or f"Speaker {sid}").strip()
        short = str(spk.get("short_name") or name).strip()
        idx = int(sid)
        id_to_name[idx] = name
        name_to_id[name.lower()] = idx
        name_to_id[short.lower()] = idx
    return id_to_name, name_to_id


def _focus_ids(bundle: Dict[str, Any], names: Sequence[Optional[str]]) -> Optional[List[int]]:
    _, name_to_id = _speaker_lookup(bundle)
    out: List[int] = []
    for nm in names:
        if not nm:
            continue
        sid = name_to_id.get(str(nm).strip().lower())
        if sid is not None and sid not in out:
            out.append(sid)
    return out or None


def _pick_quote(
    bundle: Dict[str, Any],
    *,
    speaker_name: Optional[str] = None,
    round_idx: Optional[int] = None,
) -> Optional[Dict[str, Any]]:
    id_to_name, name_to_id = _speaker_lookup(bundle)
    target_sid = name_to_id.get(str(speaker_name).strip().lower()) if speaker_name else None
    rounds = _list(bundle.get("rounds"))

    candidates: List[Tuple[int, int, str, int, str]] = []
    for r_pos, r_obj in enumerate(rounds):
        if not isinstance(r_obj, dict):
            continue
        rid = int(r_obj.get("round_id") or (r_pos + 1))
        for st in _list(r_obj.get("speaker_states")):
            if not isinstance(st, dict):
                continue
            q = str(st.get("quote") or "").strip()
            if len(q) < 18:
                continue
            sid = st.get("speaker_id")
            if sid is None:
                continue
            sid_int = int(sid)
            sname = id_to_name.get(sid_int, f"Speaker {sid_int}")
            score = 0
            if target_sid is not None and sid_int == target_sid:
                score += 6
            if round_idx is not None and r_pos == round_idx:
                score += 4
            if st.get("spoken"):
                score += 2
            score += min(3, len(q) // 60)
            candidates.append((score, -r_pos, sname, rid, q))

    if candidates:
        candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
        _, _, sname, rid, q = candidates[0]
        return {"speaker": sname, "round_id": rid, "text": _clip_clean(q)}

    blocks = _list(_dict(bundle.get("context_track")).get("blocks"))
    for blk in blocks:
        if not isinstance(blk, dict):
            continue
        txt = str(blk.get("text") or "").strip()
        if len(txt) < 18:
            continue
        sname = str(blk.get("speaker") or "Speaker").strip()
        rid = int(blk.get("round_id") or 1)
        if speaker_name and sname.lower() != speaker_name.lower():
            continue
        return {"speaker": sname, "round_id": rid, "text": _clip_clean(txt)}

    for blk in blocks:
        if isinstance(blk, dict) and str(blk.get("text") or "").strip():
            return {
                "speaker": str(blk.get("speaker") or "Speaker").strip(),
                "round_id": int(blk.get("round_id") or 1),
                "text": _clip_clean(str(blk.get("text"))),
            }
    return None


def _summarize_receipt(receipt: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    if not isinstance(receipt, dict) or not receipt:
        return {"present": False, "clause": "", "status": "diagnostic", "sha256": ""}
    status = str(receipt.get("status") or receipt.get("verdict") or "verified").strip()
    pass_count = receipt.get("pass_count")
    total_checks = receipt.get("total_checks")
    checks = receipt.get("checks")
    if isinstance(checks, list) and total_checks is None:
        total_checks = len(checks)
        if pass_count is None:
            pass_count = sum(1 for c in checks if isinstance(c, dict) and c.get("passed"))
    sha = str(receipt.get("sha256") or receipt.get("receipt_hash") or receipt.get("hash") or "").strip()
    parts: List[str] = []
    if pass_count is not None and total_checks is not None:
        parts.append(f"Replication receipt confirms {int(pass_count)}/{int(total_checks)} checks ({status})")
    elif status:
        parts.append(f"Replication receipt status: {status}")
    if sha:
        parts.append(f"fingerprint {sha[:12]}")
    clause = " " + " with ".join(parts) + "." if parts else ""
    return {
        "present": True,
        "clause": clause,
        "status": status,
        "pass_count": pass_count,
        "total_checks": total_checks,
        "sha256": sha,
    }


def _extract_facts(bundle: Dict[str, Any], receipt: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    meta = _dict(bundle.get("meta"))
    summary = _dict(meta.get("summary"))
    lenses = _dict(bundle.get("lenses"))
    conformal = _dict(lenses.get("conformal"))
    spectrum = _dict(lenses.get("spectrum"))
    basins = _dict(lenses.get("basins"))
    triad = _dict(lenses.get("triad"))
    flow = _dict(lenses.get("flow"))
    geometry = _dict(lenses.get("geometry"))
    integrity = _dict(lenses.get("integrity"))
    leverage = _dict(lenses.get("leverage"))
    narrative = _dict(lenses.get("narrative"))
    rigor = _dict(lenses.get("rigor"))
    shortcut = _dict(lenses.get("shortcut"))
    diagnostic = _dict(lenses.get("diagnostic"))
    synthesis = _dict(lenses.get("synthesis"))
    envelopes = _dict(lenses.get("envelopes"))
    rounds = _list(bundle.get("rounds"))
    speakers = _list(bundle.get("speakers"))
    alerts = _list(bundle.get("alerts"))

    n_rounds = int(_num(summary.get("n_rounds")) or len(rounds) or 1)
    n_speakers = int(_num(summary.get("n_speakers")) or len(speakers) or 1)
    enc = meta.get("encoder")
    if isinstance(enc, dict):
        enc_mode = str(enc.get("mode") or enc.get("name") or "tfidf")
        backbone = str(enc.get("backbone") or "").strip()
        encoder_label = f"{enc_mode}/{backbone}" if backbone else enc_mode
    else:
        encoder_label = str(enc or "tfidf")

    lam2 = _num(summary.get("final_lambda2"))
    if lam2 is None:
        lam2 = _num(spectrum.get("terminal_lambda_2"))
    if lam2 is None:
        lam2 = _num(triad.get("lambda_2"))

    t_cert = _num(summary.get("final_t_cert_koopman"))
    if t_cert is None:
        t_cert = _num(spectrum.get("t_cert"))
    if t_cert is None:
        t_cert = _num(triad.get("t_cert"))
    t_cert_cp = _num(summary.get("final_t_cert_conformal"))

    wf_conf = _num(summary.get("final_walk_forward_confidence"))
    if wf_conf is None:
        wf_conf = _num(rigor.get("walk_forward_confidence"))
    wf_err = _num(rigor.get("walk_forward_error"))

    k_star = _num(synthesis.get("effective_channels_k_star"))
    if k_star is None:
        k_star = _num(leverage.get("k_star_full"))
    if k_star is None and rounds:
        k_star = _num(_dict(rounds[-1]).get("k_star"))
    init_k_star = _num(synthesis.get("initial_k_star"))
    if init_k_star is None and rounds:
        init_k_star = _num(_dict(rounds[0]).get("k_star"))
    k_star_util = (k_star / float(max(1, n_speakers))) if k_star is not None else None

    tg = _dict(spectrum.get("transient_growth"))
    peak_op_norm = _num(tg.get("peak_operator_norm"))
    peak_op_step = tg.get("peak_operator_step")
    non_norm = _num(tg.get("non_normality_index"))
    has_overshoot = bool(tg.get("has_transient_overshoot"))

    signed_loads = _dict(triad.get("signed_mode_loadings"))
    pos_leader = None
    neg_leader = None
    if signed_loads:
        sorted_pos = sorted(signed_loads.items(), key=lambda kv: _num(kv[1]) or -999.0, reverse=True)
        sorted_neg = sorted(signed_loads.items(), key=lambda kv: _num(kv[1]) or 999.0)
        if sorted_pos:
            pos_leader = (sorted_pos[0][0], _num(sorted_pos[0][1]))
        if sorted_neg:
            neg_leader = (sorted_neg[0][0], _num(sorted_neg[0][1]))

    pivots = [int(p) for p in _list(summary.get("pivot_rounds")) if _num(p) is not None]
    peak_pivot_idx = max(0, min(n_rounds - 1, (pivots[0] - 1) if pivots else max(0, n_rounds // 2)))

    silent_slots = 0
    spoken_slots = 0
    total_migrations = 0
    for r_obj in rounds:
        if not isinstance(r_obj, dict):
            continue
        total_migrations += len(_list(r_obj.get("agent_migrations")))
        for st in _list(r_obj.get("speaker_states")):
            if not isinstance(st, dict):
                continue
            if st.get("spoken"):
                spoken_slots += 1
            elif st.get("present"):
                silent_slots += 1
    total_slots = max(1, silent_slots + spoken_slots)

    keystone_speaker = None
    keystone_dk = None
    for spk in _list(leverage.get("speakers")):
        if not isinstance(spk, dict):
            continue
        dk = _num(spk.get("delta_k_star") if "delta_k_star" in spk else spk.get("leave_one_out_delta_k_star"))
        nm = str(spk.get("name") or spk.get("speaker") or "").strip()
        if nm and dk is not None and (keystone_dk is None or dk > keystone_dk):
            keystone_speaker = nm
            keystone_dk = dk
    if keystone_speaker is None:
        for spk in speakers:
            if not isinstance(spk, dict):
                continue
            dk = _num(spk.get("leave_one_out_delta_k_star"))
            nm = str(spk.get("name") or "").strip()
            if nm and dk is not None and (keystone_dk is None or dk > keystone_dk):
                keystone_speaker = nm
                keystone_dk = dk

    top_edges = _list(leverage.get("top_transfer_edges"))
    top_edge_desc = "no dominant asymmetric lead-lag edge"
    top_edge_src = None
    if top_edges and isinstance(top_edges[0], dict):
        e0 = top_edges[0]
        src = str(e0.get("source_name") or e0.get("source") or e0.get("from") or "Speaker A")
        dst = str(e0.get("target_name") or e0.get("target") or e0.get("to") or "Speaker B")
        val = _fmt(e0.get("score") if "score" in e0 else e0.get("weight"), 3)
        top_edge_desc = f"{src} -> {dst} (L_ij = {val})"
        top_edge_src = src

    agent_profiles = _list(integrity.get("agent_profiles"))
    top_anchor_name = None
    top_anchor_a = None
    top_updater_name = None
    top_updater_u = None
    r2_vals: List[float] = []
    for ap in agent_profiles:
        if not isinstance(ap, dict):
            continue
        nm = str(ap.get("name") or ap.get("speaker") or "").strip()
        a_val = _num(ap.get("a") if "a" in ap else ap.get("prior_anchoring"))
        u_val = _num(ap.get("u") if "u" in ap else ap.get("evidence_uptake"))
        r2_val = _num(ap.get("r2") if "r2" in ap else ap.get("fit_r2"))
        if r2_val is not None:
            r2_vals.append(r2_val)
        if nm and a_val is not None and (top_anchor_a is None or a_val > top_anchor_a):
            top_anchor_name = nm
            top_anchor_a = a_val
        if nm and u_val is not None and (top_updater_u is None or u_val > top_updater_u):
            top_updater_name = nm
            top_updater_u = u_val
    mean_r2 = (sum(r2_vals) / len(r2_vals)) if r2_vals else None

    narr_profiles = _list(narrative.get("speaker_profiles"))
    top_influencer = None
    top_inf_score = None
    top_conceder = None
    top_conc_score = None
    for np_item in narr_profiles:
        if not isinstance(np_item, dict):
            continue
        nm = str(np_item.get("name") or np_item.get("speaker") or "").strip()
        inf_v = _num(np_item.get("influence"))
        conc_v = _num(np_item.get("concession"))
        if nm and inf_v is not None and (top_inf_score is None or inf_v > top_inf_score):
            top_influencer = nm
            top_inf_score = inf_v
        if nm and conc_v is not None and (top_conc_score is None or conc_v > top_conc_score):
            top_conceder = nm
            top_conc_score = conc_v

    conic_angles = _list(diagnostic.get("conic_angles"))
    max_conic_speaker = None
    max_conic_deg = None
    for ca in conic_angles:
        if isinstance(ca, dict):
            nm = str(ca.get("speaker") or ca.get("name") or "").strip()
            deg = _num(ca.get("angle_deg") if "angle_deg" in ca else ca.get("sin_theta"))
            if nm and deg is not None and (max_conic_deg is None or deg > max_conic_deg):
                max_conic_speaker = nm
                max_conic_deg = deg

    totals = _dict(integrity.get("totals"))
    decision_margin = _dict(integrity.get("decision_margin"))
    polytope = _dict(geometry.get("polytope_topology"))
    shear = _dict(geometry.get("shear"))
    limit_cycle = _dict(geometry.get("limit_cycle"))
    disp_fid = _dict(basins.get("displacement_fidelity"))
    top_conv = _list(rigor.get("top_converged_pairs"))
    top_pol = _list(rigor.get("top_polarized_pairs"))

    def _pair_label(items: List[Any]) -> str:
        if not items or not isinstance(items[0], dict):
            return "no extreme pair"
        p = items[0]
        a = str(p.get("speaker_a") or p.get("a") or p.get("source") or "Speaker A")
        b = str(p.get("speaker_b") or p.get("b") or p.get("target") or "Speaker B")
        d = _fmt(p.get("delta") if "delta" in p else p.get("value"), 3)
        return f"{a} & {b} (ΔS = {d})"

    proc_chairs = [
        str(x.get("name") if isinstance(x, dict) else x)
        for x in _list(geometry.get("procedural_facilitators"))
        if x
    ]

    return {
        "title": str(meta.get("title") or "Untitled Deliberation"),
        "domain": str(meta.get("domain") or "dialogue"),
        "encoder_label": encoder_label,
        "cli_command": str(meta.get("cli_command") or "klens run <transcript.json>"),
        "center_of_disagreement": str(meta.get("center_of_disagreement") or "Primary Semantic Fault Line"),
        "centroid_concept": str(meta.get("centroid_concept") or "Shared Deliberation Core"),
        "terminal_topo_state": str(meta.get("terminal_topological_state") or "Dissent"),
        "n_rounds": n_rounds,
        "n_speakers": n_speakers,
        "initial_spread": _num(summary.get("initial_spread")),
        "final_spread": _num(summary.get("final_spread")),
        "spread_ratio": _num(summary.get("spread_ratio") or summary.get("spread_ratio_final_to_init")),
        "regime_label": str(summary.get("final_regime_label") or "Metastable"),
        "lambda_2": lam2,
        "t_cert": t_cert,
        "t_cert_conformal": t_cert_cp,
        "wf_conf": wf_conf,
        "wf_err": wf_err,
        "k_star": k_star,
        "init_k_star": init_k_star,
        "k_star_util": k_star_util,
        "pivots": pivots,
        "peak_pivot_idx": peak_pivot_idx,
        "peak_op_norm": peak_op_norm,
        "peak_op_step": peak_op_step,
        "non_norm": non_norm,
        "has_overshoot": has_overshoot,
        "bifurcation_count": len(_list(spectrum.get("bifurcation_warnings"))),
        "oscillatory_count": len(_list(spectrum.get("terminal_oscillatory_modes"))),
        "spectral_gap": _num(spectrum.get("terminal_spectral_gap")),
        "conformal_mode": str(conformal.get("calibration_mode") or "rolling_empirical"),
        "conformal_exchangeable": bool(conformal.get("exchangeable")),
        "conformal_q_primary": _num(conformal.get("q_primary_exact")),
        "conformal_q_secondary": _num(conformal.get("q_secondary_exact")),
        "conformal_q_median": _num(conformal.get("q_median")),
        "conformal_kappa_w": _num(conformal.get("kappa_w")),
        "conformal_n_cal": int(_num(conformal.get("n_calibration")) or 0),
        "conformal_cov_cp": _num(conformal.get("empirical_coverage_conformal")),
        "conformal_cov_uncal": _num(conformal.get("empirical_coverage_uncalibrated")),
        "conformal_cov_kappa": _num(conformal.get("empirical_coverage_kappa")),
        "conformal_spurious": bool(conformal.get("spurious_warning_any")),
        "conformal_rho_hat": _num(conformal.get("rho_hat")),
        "conformal_contractive": bool(conformal.get("is_contractive")),
        "basins_mean_div": _num(basins.get("mean_divergence")),
        "basins_contractive_frac": _num(basins.get("contractive_area_fraction")),
        "basins_disp_cos": _num(disp_fid.get("mean_cosine")),
        "triad_ortho_speaker": triad.get("orthogonal_agent_detected") or triad.get("orthogonal_agent"),
        "triad_ortho_z": _num(triad.get("orthogonal_z_score")),
        "triad_is_stat_ortho": bool(triad.get("is_statistically_orthogonal")),
        "triad_contrarian": triad.get("contrarian_agent_detected") or triad.get("contrarian_agent"),
        "triad_angle_deg": _num(triad.get("contrarian_angle_deg")),
        "triad_pos_leader": pos_leader,
        "triad_neg_leader": neg_leader,
        "triad_pos_terms": _list(triad.get("mode_pos_terms"))[:3],
        "triad_neg_terms": _list(triad.get("mode_neg_terms"))[:3],
        "geom_reframer": geometry.get("reframer_detected"),
        "geom_wedge": geometry.get("wedge_splitter_detected"),
        "geom_bridge_status": str(geometry.get("bridge_status") or "not_applicable"),
        "geom_bridge_na_reason": str(geometry.get("bridge_na_reason") or "insufficient_multi_member_factions"),
        "geom_procedural_chairs": proc_chairs,
        "geom_max_rot_deg": _num(geometry.get("max_frame_rotation_deg")),
        "geom_polytope_label": str(polytope.get("label") or "Multi-Pole Manifold"),
        "geom_shear_detected": bool(shear.get("detected")),
        "geom_shear_migrations": int(_num(shear.get("migration_count")) or total_migrations),
        "geom_limit_cycle_detected": bool(limit_cycle.get("detected")),
        "geom_limit_cycle_period": _num(limit_cycle.get("period_rounds")),
        "geom_vortex_index": _num(geometry.get("vortex_circulation_index")),
        "geom_anchor": geometry.get("anchor_detected"),
        "silent_slots": silent_slots,
        "spoken_slots": spoken_slots,
        "silence_share": float(silent_slots) / float(total_slots),
        "flow_n_merges": int(_num(flow.get("n_merges")) or 0),
        "flow_n_splits": int(_num(flow.get("n_splits")) or 0),
        "flow_migrations": total_migrations,
        "keystone_speaker": keystone_speaker,
        "keystone_dk": keystone_dk,
        "top_edge_desc": top_edge_desc,
        "top_edge_src": top_edge_src,
        "integrity_verdict": str(integrity.get("integrity_verdict") or "Active Dissent Preserved"),
        "integrity_fcr": _num(integrity.get("false_consensus_risk")),
        "integrity_ecp_round": integrity.get("ecp_round"),
        "integrity_stance_source": str(integrity.get("stance_source") or "svd_projection"),
        "integrity_novelty_tau": _num(integrity.get("novelty_threshold")),
        "moves_total": int(_num(totals.get("moves")) or 0),
        "moves_evidence": int(_num(totals.get("evidence_shift")) or 0),
        "moves_echo": int(_num(totals.get("echo_assimilation")) or 0),
        "moves_isolation": int(_num(totals.get("isolation")) or 0),
        "echo_share": _num(totals.get("echo_share")),
        "dm_nominal": _num(decision_margin.get("nominal_margin")),
        "dm_cert": _num(decision_margin.get("certified_margin")),
        "dm_mode": str(decision_margin.get("calibration_mode") or "rolling_empirical"),
        "top_anchor_name": top_anchor_name,
        "top_anchor_a": top_anchor_a,
        "top_updater_name": top_updater_name,
        "top_updater_u": top_updater_u,
        "mean_r2": mean_r2,
        "top_influencer": top_influencer,
        "top_inf_score": top_inf_score,
        "top_conceder": top_conceder,
        "top_conc_score": top_conc_score,
        "transfer_count": len(_list(narrative.get("concept_transfers"))),
        "catalyst_count": len(_list(narrative.get("catalyst_events"))),
        "shortcut_round": shortcut.get("shortcut_round"),
        "shortcut_reduction_pct": _num(shortcut.get("terminal_reduction_pct")),
        "shortcut_base_t": _num(shortcut.get("base_t_cert")),
        "shortcut_short_t": _num(shortcut.get("short_t_cert")),
        "max_conic_speaker": max_conic_speaker,
        "max_conic_deg": max_conic_deg,
        "top_conv_pair": _pair_label(top_conv),
        "top_pol_pair": _pair_label(top_pol),
        "mean_overlap": _num(_list(envelopes.get("round_mean_overlap"))[-1]) if _list(envelopes.get("round_mean_overlap")) else None,
        "alert_count": len(alerts),
        "receipt": _summarize_receipt(receipt),
    }


def _slug(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", str(text or "").lower()).strip("_")
    return cleaned[:48] or "monograph"


def _build_beats_2608_05956(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    pos_txt = f"{f['triad_pos_leader'][0]} ({_fmt(f['triad_pos_leader'][1], 3)})" if f["triad_pos_leader"] else "primary pole"
    neg_txt = f"{f['triad_neg_leader'][0]} ({_fmt(f['triad_neg_leader'][1], 3)})" if f["triad_neg_leader"] else "counter pole"
    rcpt = f["receipt"]["clause"]
    return [
        StoryBeat(
            beat_id="opening_landscape",
            index=0,
            kicker="BEAT 01 · DELIBERATION MANIFOLD",
            heading="Mapping Collective Spread Before Spectral Lifting",
            prose=(
                f"On '{f['title']}' ({f['n_speakers']} voices across {f['n_rounds']} rounds, encoder {f['encoder_label']}), "
                f"disagreement opens at D₁ = {_fmt(f['initial_spread'], 3)} and finishes at D_T = {_fmt(f['final_spread'], 3)} "
                f"(ratio {_fmt(f['spread_ratio'], 2)}×) around '{f['center_of_disagreement']}'. "
                f"KLens lifts each round's speaker embeddings through Random Fourier Features into a finite-dimensional "
                f"Koopman operator whose subdominant eigenvalue governs whether collective tension decays or stalls.{rcpt}"
            ),
            insight_takeaway=(
                f"Terminal regime classifies as {f['regime_label']} with |λ₂| = {_fmt(f['lambda_2'], 4)} "
                f"and nominal Koopman horizon T_cert = {_fmt_rounds(f['t_cert'])}."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=0),
            style="paths",
            panel_id="manifold",
            density="dossier",
            theme="paper",
            round_idx=0,
            duration_sec=5.0,
            metrics=[
                {"label": "D₁ → D_T", "value": f"{_fmt(f['initial_spread'], 2)} → {_fmt(f['final_spread'], 2)}", "tone": "indigo"},
                {"label": "|λ₂|", "value": _fmt(f["lambda_2"], 4), "tone": "ochre"},
                {"label": "REGIME", "value": f["regime_label"], "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="walk_forward_rigor",
            index=1,
            kicker="BEAT 02 · WALK-FORWARD CERTIFICATION",
            heading="Pairing T_cert With Out-of-Sample Operator Fit",
            prose=(
                f"Across KLens's 272-trace benchmark, causal walk-forward EDMD beats naive persistence on 93.8–97.1% of traces. "
                f"Here, causal one-step walk-forward error measures {_fmt(f['wf_err'], 3)}, yielding Walk-Forward Fit Confidence "
                f"(WF Fit Conf) = {_fmt_pct(f['wf_conf'], 1)}. Because an ill-conditioned operator can print an optimistic T_cert "
                f"even when one-step dynamics drift, Khan & Dey's Archival plate pairs T_cert ({_fmt_rounds(f['t_cert'])}) directly "
                f"with out-of-sample residual fidelity."
            ),
            insight_takeaway=(
                f"WF Fit Conf = {_fmt_pct(f['wf_conf'], 1)} gates how strongly T_cert = {_fmt_rounds(f['t_cert'])} "
                f"should be trusted as a forecasting certificate."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="rigor",
            panel_id="oos",
            density="dossier",
            theme="paper",
            round_idx=f["peak_pivot_idx"],
            duration_sec=4.8,
            metrics=[
                {"label": "WF FIT CONF", "value": _fmt_pct(f["wf_conf"], 1), "tone": "indigo"},
                {"label": "WF ERR", "value": _fmt(f["wf_err"], 3), "tone": "ochre"},
                {"label": "T_CERT", "value": _fmt_rounds(f["t_cert"], "∞"), "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="transient_overshoot",
            index=2,
            kicker="BEAT 03 · NON-NORMAL TRANSIENT GROWTH",
            heading="Why |λ₂| < 1 Still Permits Mid-Debate Surge",
            prose=(
                f"Even when |λ₂| = {_fmt(f['lambda_2'], 4)} lies strictly inside the unit circle, non-normal coupling "
                f"(Henrici index ν_F = {_fmt(f['non_norm'], 3)}) lets the finite-horizon operator norm ||K_sub^k||₂ bulge "
                f"above the asymptotic dashed |λ₂|^k envelope. On this transcript, ||K_sub^k||₂ peaks at {_fmt(f['peak_op_norm'], 3)} "
                f"(step k = {_fmt_int(f['peak_op_step'])}), visibly illustrating {'active transient overshoot' if f['has_overshoot'] else 'bounded modal evolution'}."
            ),
            insight_takeaway=(
                f"Overlaying Aubergine ||K_sub^k||₂ (peak {_fmt(f['peak_op_norm'], 3)}) above dashed Indigo |λ₂|^k "
                f"prevents false monotone-decay assumptions."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=min(f["n_rounds"] - 1, max(1, f["n_rounds"] // 2))),
            style="spectrum",
            panel_id="seismograph",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "PEAK ||K^k||₂", "value": _fmt(f["peak_op_norm"], 3), "tone": "aubergine"},
                {"label": "HENRICI ν_F", "value": _fmt(f["non_norm"], 3), "tone": "ochre"},
                {"label": "OVERSHOOT", "value": "YES" if f["has_overshoot"] else "NO", "tone": "terracotta" if f["has_overshoot"] else "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="bilateral_tug_of_war",
            index=3,
            kicker="BEAT 04 · BILATERAL MODE LOADINGS",
            heading="Reading λ₂ Loadings as a Bilateral Tug-of-War",
            prose=(
                f"Real-corpus replication shows λ₂ eigenvector loadings rank bilateral bargaining poles (mean ground-truth rank 3.53), "
                f"not hidden third-party saboteurs. In this session, the dominant subdominant axis stretches between {pos_txt} "
                f"and {neg_txt}, separating the competing institutional framings without moralizing either pole as an adversary."
            ),
            insight_takeaway=(
                f"The subdominant Koopman mode isolates the bilateral fault line between {pos_txt} and {neg_txt}."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["triad_pos_leader"][0] if f["triad_pos_leader"] else None),
            style="triad",
            panel_id="tug_of_war",
            density="dossier",
            theme="paper",
            focus_speakers=_focus_ids(
                bundle,
                [
                    f["triad_pos_leader"][0] if f["triad_pos_leader"] else None,
                    f["triad_neg_leader"][0] if f["triad_neg_leader"] else None,
                ],
            ),
            duration_sec=4.6,
            metrics=[
                {"label": "+λ₂ POLE", "value": f["triad_pos_leader"][0].split()[-1] if f["triad_pos_leader"] else "n/a", "tone": "indigo"},
                {"label": "-λ₂ POLE", "value": f["triad_neg_leader"][0].split()[-1] if f["triad_neg_leader"] else "n/a", "tone": "terracotta"},
                {"label": "MODES OSC", "value": str(f["oscillatory_count"]), "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="koopman_vector_basins",
            index=4,
            kicker="BEAT 05 · LEARNED VELOCITY FIELD",
            heading="Flow Contraction and Divergence Across Semantic Basins",
            prose=(
                f"Projecting the learned Koopman generator onto the dominant deliberation plane reveals a continuous velocity field "
                f"v(x,y) with mean divergence ∇·v = {_fmt(f['basins_mean_div'], 3)} across {_fmt_pct(f['basins_contractive_frac'], 1)} "
                f"contractive area and one-step causal displacement cosine {_fmt(f['basins_disp_cos'], 3)}. "
                f"Basins where streamlines converge toward a saddle rather than a sink explain why local contraction coexists with enduring deadlock."
            ),
            insight_takeaway=(
                f"Contractive basin area ({_fmt_pct(f['basins_contractive_frac'], 1)}) and ∇·v = {_fmt(f['basins_mean_div'], 3)} "
                f"anchor spectral eigenvalues directly in geometric flow."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="basins",
            panel_id="phase_portrait",
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=4.8,
            metrics=[
                {"label": "MEAN ∇·v", "value": _fmt(f["basins_mean_div"], 3), "tone": "indigo"},
                {"label": "CONTRACTIVE", "value": _fmt_pct(f["basins_contractive_frac"], 1), "tone": "viridian"},
                {"label": "DISP COS", "value": _fmt(f["basins_disp_cos"], 3), "tone": "ochre"},
            ],
        ),
    ]


def _build_beats_2610_28285(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    mode_badge = "SPLIT CP (EXCHANGEABLE)" if f["conformal_exchangeable"] else "SINGLE-TRACE ROLLING EMPIRICAL"
    q_sec_txt = _fmt(f["conformal_q_secondary"], 3) if f["conformal_q_secondary"] is not None else "∞ (n_cal < 19)"
    rcpt = f["receipt"]["clause"]
    return [
        StoryBeat(
            beat_id="theorem1_envelope",
            index=0,
            kicker="BEAT 01 · THEOREM 1 DECAY ENVELOPE",
            heading="Replacing Fragile C=1 Decay With Conformal Envelopes",
            prose=(
                f"On '{f['title']}' ({f['n_rounds']} rounds, n_cal = {f['conformal_n_cal']}), the uncalibrated C = 1 spectral bound "
                f"achieves only {_fmt_pct(f['conformal_cov_uncal'], 1)} empirical coverage (matching the 7.0% pooled benchmark collapse), "
                f"whereas conformal calibration lifts coverage to {_fmt_pct(f['conformal_cov_cp'], 1)} with q_90 = {_fmt(f['conformal_q_primary'], 3)} "
                f"and median q_50 = {_fmt(f['conformal_q_median'], 3)}. The plate explicitly stamps {mode_badge} — solid Indigo for "
                f"exchangeable Split CP versus dashed Ochre for single-trace rolling diagnostics — and flags q_95 = {q_sec_txt}.{rcpt}"
            ),
            insight_takeaway=(
                f"Calibration mode is {mode_badge}; conformal coverage reaches {_fmt_pct(f['conformal_cov_cp'], 1)} "
                f"versus {_fmt_pct(f['conformal_cov_uncal'], 1)} uncalibrated, with q_95 = {q_sec_txt}."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=0),
            style="conformal",
            panel_id="envelope",
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.2,
            metrics=[
                {"label": "MODE", "value": "SPLIT CP" if f["conformal_exchangeable"] else "ROLLING EMP.", "tone": "indigo" if f["conformal_exchangeable"] else "ochre"},
                {"label": "q_90 / q_95", "value": f"{_fmt(f['conformal_q_primary'], 2)} / {q_sec_txt.split()[0]}", "tone": "aubergine"},
                {"label": "COV CP vs C=1", "value": f"{_fmt_pct(f['conformal_cov_cp'], 0)} vs {_fmt_pct(f['conformal_cov_uncal'], 0)}", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="corollary1_deadlines",
            index=1,
            kicker="BEAT 02 · COROLLARY 1 CERTIFIED HORIZON",
            heading="Convergence Deadlines and Counterfactual ρ-Sensitivity",
            prose=(
                f"Corollary 1 converts the conformal decay bound into a finite-sample stopping horizon T_CK(ε) = "
                f"{_fmt_rounds(f['t_cert_conformal'], 'unbounded')} against nominal Koopman T_cert = {_fmt_rounds(f['t_cert'], 'unbounded')} "
                f"at empirical contraction rate ρ_hat = {_fmt(f['conformal_rho_hat'], 4)}. When ρ_hat approaches or exceeds unity, "
                f"the counterfactual ρ-sensitivity family reveals exactly how much spectral damping an intervention would need to restore a finite deadline."
            ),
            insight_takeaway=(
                f"Conformal certification widens the nominal {_fmt_rounds(f['t_cert'])} horizon to {_fmt_rounds(f['t_cert_conformal'])} "
                f"at ρ_hat = {_fmt(f['conformal_rho_hat'], 4)}."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="conformal",
            panel_id="corollary1",
            density="dossier",
            theme="paper",
            round_idx=f["peak_pivot_idx"],
            duration_sec=4.8,
            metrics=[
                {"label": "T_CK(ε)", "value": _fmt_rounds(f["t_cert_conformal"], "∞"), "tone": "indigo"},
                {"label": "ρ_hat", "value": _fmt(f["conformal_rho_hat"], 4), "tone": "ochre"},
                {"label": "CONTRACTIVE", "value": "YES" if f["conformal_contractive"] else "NO", "tone": "viridian" if f["conformal_contractive"] else "terracotta"},
            ],
        ),
        StoryBeat(
            beat_id="nonconformity_loo",
            index=2,
            kicker="BEAT 03 · EQ. 4–5 NONCONFORMITY & LOO",
            heading="Auditing Worst-Case Residuals and Leave-One-Out Perturbations",
            prose=(
                f"Equations 4–5 score each calibration step by its maximum normalized departure from exponential decay. "
                f"Combining calibration residuals across {f['conformal_n_cal']} steps with leave-one-out speaker perturbations exposes "
                f"whether extreme nonconformity comes from global shocks or a single voice pulling off the subspace."
            ),
            insight_takeaway=(
                f"Leave-one-out residual sensitivity pinpoints which speaker's removal tightens or destabilizes q_90 = {_fmt(f['conformal_q_primary'], 3)}."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["triad_ortho_speaker"]),
            style="conformal",
            panel_id="nonconformity",
            density="dossier",
            theme="paper",
            focus_speakers=_focus_ids(bundle, [f["triad_ortho_speaker"]]),
            duration_sec=4.8,
            metrics=[
                {"label": "n_CAL", "value": str(f["conformal_n_cal"]), "tone": "indigo"},
                {"label": "q_50 MEDIAN", "value": _fmt(f["conformal_q_median"], 3), "tone": "viridian"},
                {"label": "TOP OUTLIER", "value": (str(f["triad_ortho_speaker"]).split()[-1] if f["triad_ortho_speaker"] else "n/a"), "tone": "aubergine"},
            ],
        ),
        StoryBeat(
            beat_id="conditioning_sweep",
            index=3,
            kicker="BEAT 04 · §IV-4 CONDITIONING SWEEP",
            heading="Outperforming κ(W) Without Spurious Over-Lifting",
            prose=(
                f"Classical spectral bounds scale with eigenvector conditioning κ(W) = {_fmt(f['conformal_kappa_w'], 2)} "
                f"(empirical coverage {_fmt_pct(f['conformal_cov_kappa'], 1)} here), yet across MALLM and human corpora Split CP stays "
                f"1.16–1.56× tighter than κ(W) without under-covering. Sweeping RFF dictionary widths monitors whether expanding feature "
                f"dimension triggers spurious conditioning inflation (spurious flag: {'ALERT' if f['conformal_spurious'] else 'CLEAR'})."
            ),
            insight_takeaway=(
                f"Eigenvector condition number κ(W) = {_fmt(f['conformal_kappa_w'], 2)} stays audited across 6 RFF dictionary widths "
                f"with spurious-conditioning status {'ALERT' if f['conformal_spurious'] else 'CLEAR'}."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=max(0, f["n_rounds"] - 2)),
            style="conformal",
            panel_id="conditioning",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "κ(W)", "value": _fmt(f["conformal_kappa_w"], 2), "tone": "ochre"},
                {"label": "COV κ(W)", "value": _fmt_pct(f["conformal_cov_kappa"], 0), "tone": "indigo"},
                {"label": "§IV-4 FLAG", "value": "ALERT" if f["conformal_spurious"] else "CLEAR", "tone": "terracotta" if f["conformal_spurious"] else "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="theorem2_decision_margin",
            index=4,
            kicker="BEAT 05 · THEOREM 2 DECISION MARGIN",
            heading="Certifying Collective Decision Margins Under Honest Calibration",
            prose=(
                f"Theorem 2 subtracts a calibrated decision-margin quantile from the nominal stance separation "
                f"(nominal = {_fmt(f['dm_nominal'], 3)}, certified ρ_CP = {_fmt(f['dm_cert'], 3)}, mode = {f['dm_mode']}). "
                f"KLens replications prove certified margins rise from 0% to 28.8% strictly when cross-session split_cp_sessions "
                f"is paired with calibrated NLI stances rather than single-trace SVD projections ({f['integrity_stance_source']})."
            ),
            insight_takeaway=(
                f"Nominal margin {_fmt(f['dm_nominal'], 3)} contracts to certified ρ_CP = {_fmt(f['dm_cert'], 3)} "
                f"under {f['dm_mode']} calibration and {f['integrity_stance_source']} stances."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="integrity",
            panel_id="margin",
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.0,
            metrics=[
                {"label": "NOMINAL", "value": _fmt(f["dm_nominal"], 3), "tone": "indigo"},
                {"label": "CERT ρ_CP", "value": _fmt(f["dm_cert"], 3), "tone": "viridian" if (f["dm_cert"] or 0) > 0 else "ochre"},
                {"label": "STANCES", "value": f["integrity_stance_source"], "tone": "stone"},
            ],
        ),
    ]


def _build_beats_2506_15589(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    rcpt = f["receipt"]["clause"]
    return [
        StoryBeat(
            beat_id="macro_alluvial_flow",
            index=0,
            kicker="BEAT 01 · MACRO FACTION LINEAGES",
            heading="Tracking Coalitions and Hungarian Migrations Across Rounds",
            prose=(
                f"Multi-scale deliberation in '{f['title']}' ({f['n_speakers']} agents, {f['n_rounds']} rounds) cannot be reduced "
                f"to a single group average. Alluvial flow records {f['flow_n_merges']} coalition merges, {f['flow_n_splits']} splits, "
                f"and {f['flow_migrations']} Hungarian cluster migration events terminating in topological state '{f['terminal_topo_state']}'.{rcpt}"
            ),
            insight_takeaway=(
                f"Macro lineages log {f['flow_n_merges']} merges, {f['flow_n_splits']} splits, and {f['flow_migrations']} "
                f"Hungarian migrations without blurring side-switchers."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=0),
            style="flow",
            panel_id="alluvial",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "MERGES / SPLITS", "value": f"{f['flow_n_merges']} / {f['flow_n_splits']}", "tone": "indigo"},
                {"label": "MIGRATIONS", "value": str(f["flow_migrations"]), "tone": "ochre"},
                {"label": "TOPO STATE", "value": f["terminal_topo_state"], "tone": "aubergine"},
            ],
        ),
        StoryBeat(
            beat_id="multiscale_contraction",
            index=1,
            kicker="BEAT 02 · DUAL-SCALE CONTRACTION",
            heading="Separating Macro Centroid Convergence From Micro Residuals",
            prose=(
                f"Following Bakker's multi-scale Koopman decomposition, global spread shifts from {_fmt(f['initial_spread'], 3)} "
                f"to {_fmt(f['final_spread'], 3)} while effective reasoning channels evolve from K*_1 = {_fmt(f['init_k_star'], 2)} "
                f"to K*_T = {_fmt(f['k_star'], 2)}. Reading contraction alongside K*(t) exposes when faction centroids coalesce even "
                f"as internal dissent remains active."
            ),
            insight_takeaway=(
                f"Effective channels settle at K* = {_fmt(f['k_star'], 2)} ({_fmt_pct(f['k_star_util'], 0)} cast utilization) "
                f"alongside spread ratio {_fmt(f['spread_ratio'], 2)}×."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="flow",
            panel_id="contraction",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "K* (INIT → END)", "value": f"{_fmt(f['init_k_star'], 2)} → {_fmt(f['k_star'], 2)}", "tone": "indigo"},
                {"label": "SPREAD RATIO", "value": f"{_fmt(f['spread_ratio'], 2)}×", "tone": "ochre"},
                {"label": "|λ₂|", "value": _fmt(f["lambda_2"], 4), "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="coupling_amplification",
            index=2,
            kicker="BEAT 03 · INTER-AGENT COUPLING",
            heading="How Multi-Agent Coupling Amplifies Transient Growth",
            prose=(
                f"When macro factions couple asymmetrically, linear Koopman dynamics become non-normal (ν_F = {_fmt(f['non_norm'], 3)}). "
                f"The transient operator norm peaks at ||K_sub^k||₂ = {_fmt(f['peak_op_norm'], 3)} at step k = {_fmt_int(f['peak_op_step'])}, "
                f"showing why multi-agent feedback loops can amplify temporary polarization before any asymptotic decay sets in."
            ),
            insight_takeaway=(
                f"Coupled multi-agent dynamics lift peak ||K_sub^k||₂ to {_fmt(f['peak_op_norm'], 3)} with ν_F = {_fmt(f['non_norm'], 3)}."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["geom_reframer"]),
            style="spectrum",
            panel_id="seismograph",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "PEAK ||K^k||₂", "value": _fmt(f["peak_op_norm"], 3), "tone": "aubergine"},
                {"label": "HENRICI ν_F", "value": _fmt(f["non_norm"], 3), "tone": "ochre"},
                {"label": "BIFURCATIONS", "value": str(f["bifurcation_count"]), "tone": "terracotta"},
            ],
        ),
        StoryBeat(
            beat_id="chronological_filmstrip",
            index=3,
            kicker="BEAT 04 · ROUND-BY-ROUND FILMSTRIP",
            heading="Unrolling Faction Hulls Across Time",
            prose=(
                f"Small-multiple spatial snapshots across R1..R{f['n_rounds']} preserve every speaker's micro position inside "
                f"its macro faction hull. Shear migration auditing records {f['geom_shear_migrations']} boundary crossings and "
                f"max Grassmannian frame rotation Δθ = {_fmt(f['geom_max_rot_deg'], 1)}°."
            ),
            insight_takeaway=(
                f"Chronological hull evolution exposes {f['geom_shear_migrations']} cross-faction shifts and Δθ = {_fmt(f['geom_max_rot_deg'], 1)}° reframing."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="evolution",
            panel_id="round_small_multiples",
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=4.8,
            metrics=[
                {"label": "MAX Δθ", "value": f"{_fmt(f['geom_max_rot_deg'], 1)}°", "tone": "ochre"},
                {"label": "SHEAR", "value": "ACTIVE" if f["geom_shear_detected"] else "LOW", "tone": "terracotta" if f["geom_shear_detected"] else "viridian"},
                {"label": "ROUNDS", "value": f"R1–R{f['n_rounds']}", "tone": "indigo"},
            ],
        ),
    ]


def _build_beats_2602_03794(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    ks_name = f["keystone_speaker"] or "leading voice"
    rcpt = f["receipt"]["clause"]
    return [
        StoryBeat(
            beat_id="effective_channels_gauge",
            index=0,
            kicker="BEAT 01 · EFFECTIVE CHANNELS K*",
            heading="Measuring True Reasoning Diversity Beyond Headcount",
            prose=(
                f"Yang et al. demonstrate that adding homogeneous agents inflates headcount without expanding reasoning rank: "
                f"human panels sustain K* = 3.58–5.85 versus LLM swarms at 1.28–3.16 (matched negotiation AUROC 0.858). "
                f"On '{f['title']}' ({f['encoder_label']}), {f['n_speakers']} speakers generate K* = {_fmt(f['k_star'], 2)} effective "
                f"channels — a channel utilization ratio K*/N_active = {_fmt_pct(f['k_star_util'], 1)}.{rcpt}"
            ),
            insight_takeaway=(
                f"Always pair raw K* = {_fmt(f['k_star'], 2)} with K*/N_active = {_fmt_pct(f['k_star_util'], 1)} "
                f"and encoder '{f['encoder_label']}' to prevent headcount or narrow-cone distortion."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=0),
            style="ribbons",
            panel_id="overlap_kstar",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "K* CHANNELS", "value": _fmt(f["k_star"], 2), "tone": "indigo"},
                {"label": "K* / N_ACTIVE", "value": _fmt_pct(f["k_star_util"], 1), "tone": "viridian"},
                {"label": "ENCODER", "value": f["encoder_label"], "tone": "stone"},
            ],
        ),
        StoryBeat(
            beat_id="keystone_quadrant",
            index=1,
            kicker="BEAT 02 · LEAVE-ONE-OUT KEYSTONES",
            heading="Identifying Who Expands Rank vs Who Merely Echoes",
            prose=(
                f"Leave-one-out ablation removes each speaker i and recomputes both Δ|λ₂|^(-i) and unified-sign "
                f"ΔK*^(-i) = K*_full - K*_drop (positive values denote a Diversity Keystone whose removal collapses collective rank). "
                f"Here, {ks_name} registers the highest diversity contribution at ΔK* = {_fmt(f['keystone_dk'], 3)}."
            ),
            insight_takeaway=(
                f"{ks_name} anchors dimensional diversity with leave-one-out ΔK* = {_fmt(f['keystone_dk'], 3)}."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["keystone_speaker"]),
            style="leverage",
            panel_id="keystone_quadrant",
            density="dossier",
            theme="paper",
            focus_speakers=_focus_ids(bundle, [f["keystone_speaker"]]),
            duration_sec=4.8,
            metrics=[
                {"label": "KEYSTONE", "value": ks_name.split()[-1], "tone": "viridian"},
                {"label": "ΔK* (LOO)", "value": _fmt(f["keystone_dk"], 3), "tone": "indigo"},
                {"label": "|λ₂|", "value": _fmt(f["lambda_2"], 4), "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="diversity_impact_bars",
            index=2,
            kicker="BEAT 03 · COUNTERFACTUAL IMPACT",
            heading="Separating Principled Holdouts From Redundant Echoes",
            prose=(
                f"Ranking every speaker's counterfactual ΔK* alongside Δ|λ₂| cleanly separates speakers who contribute "
                f"independent argumentative dimensions from redundant echoes who duplicate existing majority framing. "
                f"Removing a high-ΔK* speaker shrinks the active subspace far more than pruning a low-leverage echo."
            ),
            insight_takeaway=(
                f"Unified-sign LOO bars make redundant echoes visually distinct from high-leverage diversity keystones."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="leverage",
            panel_id="impact_bars",
            density="dossier",
            theme="paper",
            duration_sec=4.5,
            metrics=[
                {"label": "CAST SIZE", "value": str(f["n_speakers"]), "tone": "indigo"},
                {"label": "K* TERMINAL", "value": _fmt(f["k_star"], 2), "tone": "viridian"},
                {"label": "T_CERT", "value": _fmt_rounds(f["t_cert"], "∞"), "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="positional_overlap_matrix",
            index=3,
            kicker="BEAT 04 · POSITIONAL OVERLAP Ω",
            heading="Verifying Diversity Through Full-Space Basin Overlap",
            prose=(
                f"Pairwise positional overlap Ω (mean terminal overlap {_fmt(f['mean_overlap'], 3)}) cross-checks spectral K* "
                f"in full embedding space: near-1.0 off-diagonal blocks indicate speakers collapsing onto identical semantic turf, "
                f"whereas low-overlap off-diagonal entries confirm genuinely distinct reasoning channels."
            ),
            insight_takeaway=(
                f"Terminal overlap Ω = {_fmt(f['mean_overlap'], 3)} corroborates whether K* = {_fmt(f['k_star'], 2)} "
                f"reflects true multi-perspective separation."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="envelopes",
            panel_id="overlap_matrix",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "MEAN Ω", "value": _fmt(f["mean_overlap"], 3), "tone": "indigo"},
                {"label": "TOPO", "value": f["geom_polytope_label"], "tone": "aubergine"},
                {"label": "REGIME", "value": f["regime_label"], "tone": "viridian"},
            ],
        ),
    ]


def _build_beats_2603_20324(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    ortho = str(f["triad_ortho_speaker"] or "top residual speaker")
    contr = str(f["triad_contrarian"] or "leading opposing voice")
    chairs = ", ".join(f["geom_procedural_chairs"][:3]) if f["geom_procedural_chairs"] else "none flagged"
    rcpt = f["receipt"]["clause"]
    return [
        StoryBeat(
            beat_id="polar_triad_astrolabe",
            index=0,
            kicker="BEAT 01 · CELESTIAL TRIAD ASTROLABE",
            heading="Distinguishing 180° Contrarians From 90° Orthogonal Dissent",
            prose=(
                f"Maryanskyy et al. identify the selection bottleneck when agents disagree along orthogonal rather than purely "
                f"oppositional axes. In KLens benchmarks, orthogonal_z captures 100% (30/30) of adversarial saboteurs (AUROC 0.930) "
                f"while adaptive MAD thresholds replace fixed -0.60 cosine cutoffs that collapse to 0/25 at d = 300. "
                f"On '{f['title']}', the top orthogonal candidate is {ortho} (MAD Z = {_fmt(f['triad_ortho_z'], 2)}, "
                f"statistically significant: {'yes' if f['triad_is_stat_ortho'] else 'below 1.5σ cutoff'}), while {contr} marks "
                f"the leading angular opposition ({_fmt(f['triad_angle_deg'], 1)}°).{rcpt}"
            ),
            insight_takeaway=(
                f"Polar Astrolabe separates 180° Contrarian ({contr}) from 90° Orthogonal ({ortho}, Z = {_fmt(f['triad_ortho_z'], 2)}) "
                f"using adaptive dimension-safe MAD thresholds."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=ortho),
            style="triad",
            panel_id="astrolabe",
            density="dossier",
            theme="paper",
            focus_speakers=_focus_ids(bundle, [ortho, contr]),
            duration_sec=5.2,
            metrics=[
                {"label": "ORTHO Z", "value": _fmt(f["triad_ortho_z"], 2), "tone": "aubergine"},
                {"label": "CONTRARIAN °", "value": f"{_fmt(f['triad_angle_deg'], 1)}°", "tone": "terracotta"},
                {"label": "STAT SIG", "value": "YES" if f["triad_is_stat_ortho"] else "BELOW 1.5", "tone": "viridian" if f["triad_is_stat_ortho"] else "stone"},
            ],
        ),
        StoryBeat(
            beat_id="triad_evolution",
            index=1,
            kicker="BEAT 02 · ROLE CRYSTALLIZATION",
            heading="Watching Dissent Emerge Round by Round",
            prose=(
                f"Tracking local residuals and triad roles across R1..R{f['n_rounds']} shows whether off-axis separation is a "
                f"one-turn fluke or a sustained geometric posture. Early opening exploration frequently shifts once coalitions harden "
                f"around '{f['center_of_disagreement']}'."
            ),
            insight_takeaway=(
                f"Temporal role evolution separates persistent off-axis reasoning from transient single-round outliers."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="triad",
            panel_id="evolution",
            density="dossier",
            theme="paper",
            round_idx=f["peak_pivot_idx"],
            duration_sec=4.6,
            metrics=[
                {"label": "PIVOTS", "value": str(len(f["pivots"])), "tone": "ochre"},
                {"label": "REFRAMER", "value": (str(f["geom_reframer"]).split()[-1] if f["geom_reframer"] else "none"), "tone": "indigo"},
                {"label": "WEDGE", "value": (str(f["geom_wedge"]).split()[-1] if f["geom_wedge"] else "none"), "tone": "terracotta"},
            ],
        ),
        StoryBeat(
            beat_id="procedural_guard_matrix",
            index=2,
            kicker="BEAT 03 · PROCEDURAL VS SUBSTANTIVE GUARD",
            heading="Separating Procedural Chairs (✧) From Hostile Saboteurs (✦)",
            prose=(
                f"A naive reading of 90° orthogonality mistakes presiding moderators for saboteurs — in human transcripts, chairs "
                f"like Roberts, Duke, Bonner, or Hymes routinely sit off the partisan dispute axis because they ask procedural questions. "
                f"KLens splits orthogonal glyphs by procedural_score (detected procedural facilitators: {chairs}) and marks inapplicable "
                f"descriptors like bridge_score as hatched n/a (status: {f['geom_bridge_status']}, reason: {f['geom_bridge_na_reason']}) "
                f"rather than leaking synthetic zeros."
            ),
            insight_takeaway=(
                f"Procedural facilitators ({chairs}) receive outlined ✧ chairs, and bridge_score renders as hatched n/a ({f['geom_bridge_status']})."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["geom_procedural_chairs"][0] if f["geom_procedural_chairs"] else ortho),
            style="geometry",
            panel_id="role_matrix",
            density="dossier",
            theme="paper",
            duration_sec=5.2,
            metrics=[
                {"label": "CHAIRS (✧)", "value": str(len(f["geom_procedural_chairs"])), "tone": "stone"},
                {"label": "BRIDGE GATE", "value": f["geom_bridge_status"].upper(), "tone": "ochre"},
                {"label": "MAX Δθ", "value": f"{_fmt(f['geom_max_rot_deg'], 1)}°", "tone": "aubergine"},
            ],
        ),
        StoryBeat(
            beat_id="conic_orthogonality",
            index=3,
            kicker="BEAT 04 · NNLS CONIC ORTHOGONALITY",
            heading="Testing Whether Consensus-Mimicking Voices Hide Off-Axis Geometry",
            prose=(
                f"Non-negative least squares conic orthogonality sin(θ_k^+) tests whether a speaker lies outside the positive convex "
                f"hull of peers even while sharing surface vocabulary — vital for catching stealth consensus-mimicking agents "
                f"(such as Werewolf Game_203). Here, peak conic separation appears on {f['max_conic_speaker'] or ortho} "
                f"({_fmt(f['max_conic_deg'], 2)})."
            ),
            insight_takeaway=(
                f"NNLS conic angle complements lexical similarity by exposing off-hull speakers who mimic majority phrasing."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["max_conic_speaker"] or contr),
            style="diagnostic",
            panel_id="conic_orthogonality",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "PEAK CONIC", "value": _fmt(f["max_conic_deg"], 2), "tone": "aubergine"},
                {"label": "SPEAKER", "value": (str(f["max_conic_speaker"] or ortho).split()[-1]), "tone": "indigo"},
                {"label": "K*", "value": _fmt(f["k_star"], 2), "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="full_d_isolation",
            index=4,
            kicker="BEAT 05 · FULL-D RESIDUAL VERIFICATION",
            heading="Confirming Isolation in Ambient Embedding Space",
            prose=(
                f"Because 2D projections can visually distort peripheral points, the full-d isolation heatmap audits every speaker's "
                f"exact distance from the peer subspace across all rounds before emitting a final orthogonality verdict."
            ),
            insight_takeaway=(
                f"Full-d residual verification ensures that Astrolabe roles reflect genuine high-dimensional separation."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="rigor",
            panel_id="isolation",
            density="dossier",
            theme="paper",
            duration_sec=4.5,
            metrics=[
                {"label": "ORTHO Z", "value": _fmt(f["triad_ortho_z"], 2), "tone": "aubergine"},
                {"label": "WF CONF", "value": _fmt_pct(f["wf_conf"], 1), "tone": "indigo"},
                {"label": "ALERTS", "value": str(f["alert_count"]), "tone": "ochre"},
            ],
        ),
    ]


def _build_beats_2612_03780(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    ecp_txt = f"Round R{f['integrity_ecp_round']}" if f["integrity_ecp_round"] is not None else "Not triggered (novelty sustained)"
    rcpt = f["receipt"]["clause"]
    return [
        StoryBeat(
            beat_id="evidence_saturation_ecp",
            index=0,
            kicker="BEAT 01 · EVIDENCE SATURATION & ECP",
            heading="Detecting When New Arguments Stop Entering the Room",
            prose=(
                f"Kong et al.'s DISSENT framework tracks per-round evidence novelty against an adaptive threshold "
                f"(τ = {_fmt(f['integrity_novelty_tau'], 3)} here) to pinpoint the Evidence Collapse Point (ECP). "
                f"In KLens MALLM replications, adaptive ECP triggers on 78% of debates (median R5), saving 18.4% of tokens while "
                f"preserving 81.0% accuracy. On '{f['title']}', ECP status is: {ecp_txt}.{rcpt}"
            ),
            insight_takeaway=(
                f"Evidence saturation audit reports ECP = {ecp_txt} at adaptive threshold τ = {_fmt(f['integrity_novelty_tau'], 3)}."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=0),
            style="integrity",
            panel_id="novelty",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "ECP STATUS", "value": f"R{f['integrity_ecp_round']}" if f["integrity_ecp_round"] is not None else "NONE", "tone": "ochre"},
                {"label": "ADAPTIVE τ", "value": _fmt(f["integrity_novelty_tau"], 3), "tone": "indigo"},
                {"label": "VERDICT", "value": f["integrity_verdict"], "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="false_consensus_triage",
            index=1,
            kicker="BEAT 02 · EPISTEMIC BOUNDARY ON FCR",
            heading="Why Unsupervised False-Consensus Risk Is Not a Truth Oracle",
            prose=(
                f"False-Consensus Risk measures {_fmt(f['integrity_fcr'], 3)} alongside verdict '{f['integrity_verdict']}'. "
                f"Crucially, KLens's empirical audit proved unsupervised FCR (benchmark AUROC 0.371) cannot diagnose factual falsehood: "
                f"correct consensus saturates novel evidence faster than confused debates. Read low-novelty contraction strictly as a "
                f"prompt for external verification or adaptive stopping."
            ),
            insight_takeaway=(
                f"FCR = {_fmt(f['integrity_fcr'], 3)} flags low-novelty convergence for verifier review, never factual error directly."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="diagnostic",
            panel_id="disagreement_triage",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "FCR SCORE", "value": _fmt(f["integrity_fcr"], 3), "tone": "ochre"},
                {"label": "D_T / D_1", "value": f"{_fmt(f['spread_ratio'], 2)}×", "tone": "indigo"},
                {"label": "ECHO SHARE", "value": _fmt_pct(f["echo_share"], 1), "tone": "terracotta"},
            ],
        ),
        StoryBeat(
            beat_id="adaptive_shortcut",
            index=2,
            kicker="BEAT 03 · ADAPTIVE INTERVENTION",
            heading="Counterfactual Centroid-Blending and Controlled Steering",
            prose=(
                f"When deliberation either collapses prematurely or stalls in deadlock, KLens simulates a counterfactual intervention "
                f"at round R{_fmt_int(f['shortcut_round'], 'k')}, quantifying terminal spread reduction ({_fmt(f['shortcut_reduction_pct'], 1)}%) "
                f"and horizon shift ({_fmt_rounds(f['shortcut_base_t'])} -> {_fmt_rounds(f['shortcut_short_t'])})."
            ),
            insight_takeaway=(
                f"Counterfactual steering at R{_fmt_int(f['shortcut_round'])} shifts terminal spread by {_fmt(f['shortcut_reduction_pct'], 1)}%."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=min(f["n_rounds"] - 1, max(0, int(f["shortcut_round"] or 1) - 1))),
            style="shortcut",
            panel_id="trajectories",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "INJECT ROUND", "value": f"R{_fmt_int(f['shortcut_round'])}", "tone": "indigo"},
                {"label": "SPREAD Δ", "value": f"{_fmt(f['shortcut_reduction_pct'], 1)}%", "tone": "viridian"},
                {"label": "T_CERT Δ", "value": f"{_fmt_int(f['shortcut_base_t'])} → {_fmt_int(f['shortcut_short_t'])}", "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="integrity_synthesis",
            index=3,
            kicker="BEAT 04 · COMPLETE INTEGRITY DOSSIER",
            heading="Reading Novelty, Moves, Stances, and Margins Together",
            prose=(
                f"The complete Archival Integrity broadsheet integrates evidence novelty, 4-way move counts "
                f"({f['moves_evidence']} evidence shifts vs {f['moves_echo']} low-novelty echoes across {f['moves_total']} moves), "
                f"Belief Engine stances, and Theorem 2 margins into one auditable verification surface."
            ),
            insight_takeaway=(
                f"Combined dossier preserves {f['moves_evidence']} evidence-grounded shifts alongside '{f['integrity_verdict']}'."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="integrity",
            panel_id=None,
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "EVIDENCE SHIFTS", "value": str(f["moves_evidence"]), "tone": "viridian"},
                {"label": "LOW-NOV ECHO", "value": str(f["moves_echo"]), "tone": "ochre"},
                {"label": "TOTAL MOVES", "value": str(f["moves_total"]), "tone": "indigo"},
            ],
        ),
    ]


def _build_beats_2605_15343(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    anc = f["top_anchor_name"] or "leading holdout"
    upd = f["top_updater_name"] or "leading updater"
    rcpt = f["receipt"]["clause"]
    return [
        StoryBeat(
            beat_id="belief_engine_atlas",
            index=0,
            kicker="BEAT 01 · BAYESIAN BELIEF ATLAS",
            heading="Mapping Prior Anchoring (a) Against Evidence Uptake (u)",
            prose=(
                f"Yang, Flechtner, Dailisan & Bakker fit each speaker's trajectory with a two-parameter Bayesian Belief Engine "
                f"(prior anchoring a, evidence uptake u, fit R²). On '{f['title']}', {anc} exhibits peak anchoring "
                f"(a = {_fmt(f['top_anchor_a'], 2)}) while {upd} shows highest uptake (u = {_fmt(f['top_updater_u'], 2)}), "
                f"with session mean R² = {_fmt(f['mean_r2'], 2)}.{rcpt}"
            ),
            insight_takeaway=(
                f"Outer Voice-Glyph rings encode prior anchoring a (peak {anc}: {_fmt(f['top_anchor_a'], 2)}) "
                f"while radial aura encodes uptake u (peak {upd}: {_fmt(f['top_updater_u'], 2)})."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["top_anchor_name"]),
            style="integrity",
            panel_id="belief_atlas",
            density="dossier",
            theme="paper",
            focus_speakers=_focus_ids(bundle, [f["top_anchor_name"], f["top_updater_name"]]),
            duration_sec=5.0,
            metrics=[
                {"label": "TOP ANCHOR a", "value": f"{anc.split()[-1]} ({_fmt(f['top_anchor_a'], 2)})", "tone": "aubergine"},
                {"label": "TOP UPDATER u", "value": f"{upd.split()[-1]} ({_fmt(f['top_updater_u'], 2)})", "tone": "viridian"},
                {"label": "MEAN R²", "value": _fmt(f["mean_r2"], 2), "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="stance_trajectories",
            index=1,
            kicker="BEAT 02 · STANCE CALIBRATION GUARD",
            heading="Auditing Observed vs Predicted Stance Curves and Encoder Source",
            prose=(
                f"Replications establish that bag-of-words fails post-debate stance correlation (r = 0.099), whereas KLens's "
                f"hybrid_onnx NLI encoder passes with pre r = +0.567, post r = +0.491, and RMSE = 0.425 (zero oracle). "
                f"This trace currently runs stance_source = '{f['integrity_stance_source']}' with mean within-session R² = "
                f"{_fmt(f['mean_r2'], 2)}; low-R² (< 0.25) glyphs must be interpreted conservatively."
            ),
            insight_takeaway=(
                f"Stance Source '{f['integrity_stance_source']}' and mean R² = {_fmt(f['mean_r2'], 2)} govern whether "
                f"individual Bayesian fits carry directional polarity fidelity."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["top_updater_name"]),
            style="integrity",
            panel_id="stances",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "STANCE SOURCE", "value": f["integrity_stance_source"], "tone": "indigo"},
                {"label": "MEAN R²", "value": _fmt(f["mean_r2"], 2), "tone": "ochre"},
                {"label": "ROUNDS", "value": str(f["n_rounds"]), "tone": "stone"},
            ],
        ),
        StoryBeat(
            beat_id="commitment_spines",
            index=2,
            kicker="BEAT 03 · POSITIONAL COMMITMENT SPINES",
            heading="Comparing Steadfast Holdouts Against Mobile Updaters",
            prose=(
                f"PC3-ordered vertical commitment spines visualize each speaker's directional tenacity over R1..R{f['n_rounds']}. "
                f"Anchored speakers trace tight vertical spines; fluid updaters carve cross-strata ramps as evidence accumulates."
            ),
            insight_takeaway=(
                f"Vertical commitment spines pair spatial trajectory width with Belief Engine (a, u) archetypes."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="ribbons",
            panel_id="spines",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "K*", "value": _fmt(f["k_star"], 2), "tone": "indigo"},
                {"label": "SPREAD RATIO", "value": f"{_fmt(f['spread_ratio'], 2)}×", "tone": "ochre"},
                {"label": "VERDICT", "value": f["integrity_verdict"], "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="semantic_topography",
            index=3,
            kicker="BEAT 04 · COMMITMENT FIELD TOPOGRAPHY",
            heading="Locating Belief Anchors on the Semantic Terrain",
            prose=(
                f"Topographic density contours across PC1×PC2 show where stubborn belief priors carve isolated peaks while "
                f"shared evidentiary arguments bridge opposing positions around '{f['centroid_concept']}'."
            ),
            insight_takeaway=(
                f"Semantic terrain contours ground abstract Bayesian parameters in concrete debate vocabulary."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="fields",
            panel_id="topography",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "CAST", "value": str(f["n_speakers"]), "tone": "indigo"},
                {"label": "CORE", "value": f["centroid_concept"][:22], "tone": "viridian"},
                {"label": "MEAN Ω", "value": _fmt(f["mean_overlap"], 3), "tone": "aubergine"},
            ],
        ),
    ]


def _build_beats_2606_00820(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    rcpt = f["receipt"]["clause"]
    return [
        StoryBeat(
            beat_id="four_way_moves",
            index=0,
            kicker="BEAT 01 · FOUR-WAY FLIP TAXONOMY",
            heading="Separating Novel-Evidence Shifts From Low-Novelty Convergence",
            prose=(
                f"Hao et al. warn that not every stance flip reflects sycophantic conformity. Across {f['moves_total']} speaker "
                f"transitions in '{f['title']}', KLens logs {f['moves_evidence']} novel-evidence shifts, {f['moves_echo']} "
                f"low-novelty convergences (echo share {_fmt_pct(f['echo_share'], 1)}), and {f['moves_isolation']} isolated holds. "
                f"Because LLMs self-flip ~37% of the time without peer influence, low-novelty share alone cannot certify conformity.{rcpt}"
            ),
            insight_takeaway=(
                f"{f['moves_evidence']} novel-evidence shifts vs {f['moves_echo']} low-novelty convergences "
                f"(share {_fmt_pct(f['echo_share'], 1)}), explicitly guarded by Hao's 37% self-flip baseline."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=0),
            style="integrity",
            panel_id="moves",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "EVIDENCE SHIFT", "value": str(f["moves_evidence"]), "tone": "viridian"},
                {"label": "LOW-NOV CONV", "value": str(f["moves_echo"]), "tone": "ochre"},
                {"label": "ECHO SHARE", "value": _fmt_pct(f["echo_share"], 1), "tone": "terracotta"},
            ],
        ),
        StoryBeat(
            beat_id="influence_vs_concession",
            index=1,
            kicker="BEAT 02 · ASYMMETRIC INFLUENCE QUADRANT",
            heading="Distinguishing Persuaders From Conceders",
            prose=(
                f"Comparing each speaker's net pull on peers against their own movement toward others separates drivers from "
                f"followers: {f['top_influencer'] or 'the top influencer'} leads outward influence "
                f"({_fmt(f['top_inf_score'], 2)}), whereas {f['top_conceder'] or 'the most mobile speaker'} exhibits peak "
                f"concession ({_fmt(f['top_conc_score'], 2)})."
            ),
            insight_takeaway=(
                f"Asymmetric quadrant locates {f['top_influencer'] or 'primary driver'} as top influencer and "
                f"{f['top_conceder'] or 'mobile agent'} as primary conceder."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["top_influencer"]),
            style="narrative",
            panel_id="influence_quadrant",
            density="dossier",
            theme="paper",
            focus_speakers=_focus_ids(bundle, [f["top_influencer"], f["top_conceder"]]),
            duration_sec=4.8,
            metrics=[
                {"label": "INFLUENCER", "value": (str(f["top_influencer"] or "n/a").split()[-1]), "tone": "indigo"},
                {"label": "CONCEDER", "value": (str(f["top_conceder"] or "n/a").split()[-1]), "tone": "ochre"},
                {"label": "ISOLATION", "value": str(f["moves_isolation"]), "tone": "stone"},
            ],
        ),
        StoryBeat(
            beat_id="concept_transfer_catalysts",
            index=2,
            kicker="BEAT 03 · CONCEPT TRANSFER CHAINS",
            heading="Tracing Whether Stance Flips Carry Concrete New Concepts",
            prose=(
                f"KLens extracts {f['transfer_count']} directional concept-transfer pathways and {f['catalyst_count']} catalyst "
                f"events across the transcript. Genuine evidentiary updating leaves lexical and conceptual footprints across "
                f"subsequent turns, whereas pure social capitulation repeats existing frames."
            ),
            insight_takeaway=(
                f"{f['transfer_count']} concept transfers and {f['catalyst_count']} catalysts provide textual evidence "
                f"behind numerical flip categories."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="narrative",
            panel_id="concept_transfers",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "TRANSFERS", "value": str(f["transfer_count"]), "tone": "viridian"},
                {"label": "CATALYSTS", "value": str(f["catalyst_count"]), "tone": "indigo"},
                {"label": "VERDICT", "value": f["integrity_verdict"], "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="pairwise_shift_matrix",
            index=3,
            kicker="BEAT 04 · PAIRWISE ΔS_ij MATRIX",
            heading="Auditing Exact Start-to-Finish Pairwise Alignment Shifts",
            prose=(
                f"The exact N×N terminal cosine shift matrix ΔS_ij highlights the strongest convergent pair ({f['top_conv_pair']}) "
                f"alongside the strongest polarizing pair ({f['top_pol_pair']}), ensuring aggregate flip rates never mask "
                f"simultaneous bilateral divergence."
            ),
            insight_takeaway=(
                f"Peak convergence ({f['top_conv_pair']}) coexists with peak divergence ({f['top_pol_pair']})."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="rigor",
            panel_id="delta_matrix",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "TOP CONV", "value": f["top_conv_pair"][:24], "tone": "viridian"},
                {"label": "TOP POL", "value": f["top_pol_pair"][:24], "tone": "terracotta"},
                {"label": "FCR", "value": _fmt(f["integrity_fcr"], 3), "tone": "ochre"},
            ],
        ),
    ]


def _build_beats_2608_02827(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    fast_contr = (f["lambda_2"] is not None and f["lambda_2"] < 0.85)
    low_div = (f["k_star_util"] is not None and f["k_star_util"] < 0.30)
    lockin_label = "Homogeneous Lock-In Risk" if (fast_contr and low_div) else ("Grounded Contraction" if fast_contr else f["regime_label"])
    rcpt = f["receipt"]["clause"]
    return [
        StoryBeat(
            beat_id="mode_waterfall_bifurcations",
            index=0,
            kicker="BEAT 01 · SECONDARY BIFURCATION WATERFALL",
            heading="Watching Secondary Eigenvalues Signal Biased Lock-In",
            prose=(
                f"Okawa shows that homogeneous low-temperature agent collectives can converge rapidly into biased consensus "
                f"when secondary spectral modes collapse or bifurcate. On '{f['title']}', |λ₂| settles at {_fmt(f['lambda_2'], 4)} "
                f"with spectral gap {_fmt(f['spectral_gap'], 3)} and {f['bifurcation_count']} secondary bifurcation warning(s).{rcpt}"
            ),
            insight_takeaway=(
                f"Multi-mode waterfall tracks |λ₂..λ₅| with spectral gap {_fmt(f['spectral_gap'], 3)} and "
                f"{f['bifurcation_count']} Okawa bifurcation alert(s)."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=0),
            style="spectrum",
            panel_id="waterfall",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "|λ₂|", "value": _fmt(f["lambda_2"], 4), "tone": "indigo"},
                {"label": "SPECTRAL GAP", "value": _fmt(f["spectral_gap"], 3), "tone": "ochre"},
                {"label": "BIFURCATIONS", "value": str(f["bifurcation_count"]), "tone": "terracotta" if f["bifurcation_count"] else "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="complex_unit_disk",
            index=1,
            kicker="BEAT 02 · COMPLEX UNIT DISK",
            heading="Distinguishing Monotone Collapse From Oscillatory Tension",
            prose=(
                f"Plotting all retained eigenvalues inside the complex unit disk separates real monotonic contraction modes "
                f"from complex conjugate oscillatory pairs ({f['oscillatory_count']} oscillatory terminal modes detected). "
                f"Pure real collapse without residual oscillatory tension is a hallmark of premature unanimous lock-in."
            ),
            insight_takeaway=(
                f"Unit disk resolves {f['oscillatory_count']} complex oscillatory modes alongside real contraction poles."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="spectrum",
            panel_id="unit_disk",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "OSC MODES", "value": str(f["oscillatory_count"]), "tone": "aubergine"},
                {"label": "HENRICI ν_F", "value": _fmt(f["non_norm"], 3), "tone": "ochre"},
                {"label": "T_CERT", "value": _fmt_rounds(f["t_cert"], "∞"), "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="two_axis_lockin_verdict",
            index=2,
            kicker="BEAT 03 · 2D CONVERGENCE VERDICT",
            heading="Never Coloring Fast Low-Diversity Collapse Viridian Green",
            prose=(
                f"Because homogeneous swarms converge fastest precisely when locking into shared bias, KLens evaluates convergence "
                f"jointly on contraction speed and preserved diversity: here K* = {_fmt(f['k_star'], 2)} "
                f"(K*/N_active = {_fmt_pct(f['k_star_util'], 1)}) and FCR = {_fmt(f['integrity_fcr'], 3)}, yielding 2D verdict "
                f"'{lockin_label}'."
            ),
            insight_takeaway=(
                f"2D Convergence Guard reads K*/N_active = {_fmt_pct(f['k_star_util'], 1)} and |λ₂| = {_fmt(f['lambda_2'], 4)} "
                f"together as '{lockin_label}'."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["triad_ortho_speaker"]),
            style="flow",
            panel_id="contraction",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "2D VERDICT", "value": lockin_label, "tone": "ochre" if "Lock-In" in lockin_label else "viridian"},
                {"label": "K* / N", "value": _fmt_pct(f["k_star_util"], 1), "tone": "indigo"},
                {"label": "FCR", "value": _fmt(f["integrity_fcr"], 3), "tone": "terracotta"},
            ],
        ),
        StoryBeat(
            beat_id="radial_basin_pull",
            index=3,
            kicker="BEAT 04 · RADIAL CONTRACTION PROFILE",
            heading="Auditing Whether Peripheral Voices Get Pulled Into One Well",
            prose=(
                f"The radial velocity profile v_rad(r) tests whether agents at increasing distance from the group centroid "
                f"experience uniform inward pull (mean ∇·v = {_fmt(f['basins_mean_div'], 3)}, contractive area "
                f"{_fmt_pct(f['basins_contractive_frac'], 1)}) or retain peripheral stability against biased attraction."
            ),
            insight_takeaway=(
                f"Radial profile v_rad(r) across {_fmt_pct(f['basins_contractive_frac'], 1)} contractive area distinguishes "
                f"monolithic capture from balanced multi-well geometry."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="basins",
            panel_id="radial_profile",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "MEAN ∇·v", "value": _fmt(f["basins_mean_div"], 3), "tone": "indigo"},
                {"label": "CONTRACTIVE", "value": _fmt_pct(f["basins_contractive_frac"], 1), "tone": "viridian"},
                {"label": "SPREAD RATIO", "value": f"{_fmt(f['spread_ratio'], 2)}×", "tone": "ochre"},
            ],
        ),
    ]


def _build_beats_2602_12583(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    rcpt = f["receipt"]["clause"]
    return [
        StoryBeat(
            beat_id="lead_lag_transfer",
            index=0,
            kicker="BEAT 01 · ASYMMETRIC LEAD-LAG TRANSFER",
            heading="Measuring Who Leads Opinion Drift and Who Follows",
            prose=(
                f"He et al. study multi-round opinion dynamics in LLM and human debates through directional influence and "
                f"stubbornness. On '{f['title']}', KLens's asymmetric lead-lag matrix L_ij surfaces the strongest directed "
                f"transfer edge {f['top_edge_desc']}, exposing temporal leadership without assuming symmetric consensus averaging.{rcpt}"
            ),
            insight_takeaway=(
                f"Top directional lead-lag pathway is {f['top_edge_desc']}."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["top_edge_src"]),
            style="leverage",
            panel_id="lead_lag_matrix",
            density="dossier",
            theme="paper",
            focus_speakers=_focus_ids(bundle, [f["top_edge_src"]]),
            duration_sec=4.8,
            metrics=[
                {"label": "TOP EDGE", "value": f["top_edge_desc"][:28], "tone": "indigo"},
                {"label": "K*", "value": _fmt(f["k_star"], 2), "tone": "viridian"},
                {"label": "ROUNDS", "value": str(f["n_rounds"]), "tone": "stone"},
            ],
        ),
        StoryBeat(
            beat_id="kinematic_velocity_plane",
            index=1,
            kicker="BEAT 02 · KINEMATICS & FRAME ROTATION",
            heading="Capturing Opinion Inertia, Spiral Drift, and Reframing Shocks",
            prose=(
                f"Layer-2 kinematics tracks every speaker's velocity, radial pull, and subspace rotation across rounds. "
                f"Peak Grassmannian frame rotation reaches Δθ = {_fmt(f['geom_max_rot_deg'], 1)}° "
                f"(reframer: {f['geom_reframer'] or 'distributed across cast'}), revealing moments where the entire debate axis pivots."
            ),
            insight_takeaway=(
                f"Kinematic velocity and Grassmannian Δθ = {_fmt(f['geom_max_rot_deg'], 1)}° separate smooth opinion drift from sudden reframing."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["geom_reframer"]),
            style="geometry",
            panel_id="kinematics",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "MAX Δθ", "value": f"{_fmt(f['geom_max_rot_deg'], 1)}°", "tone": "ochre"},
                {"label": "REFRAMER", "value": (str(f["geom_reframer"] or "none").split()[-1]), "tone": "indigo"},
                {"label": "VORTEX IDX", "value": _fmt(f["geom_vortex_index"], 3), "tone": "aubergine"},
            ],
        ),
        StoryBeat(
            beat_id="sharpness_vs_shift",
            index=2,
            kicker="BEAT 03 · SHARPNESS VS SHIFT",
            heading="Gating Anchor Status Against Ungated Silence Artifacts",
            prose=(
                f"Plotting positional sharpness against net trajectory shift separates steadfast opinion anchors from mobile "
                f"persuadables. Because ungated carry-forward previously fabricated Anchor = 1.0 for rare speakers, KLens enforces "
                f"a strict >= ceil(0.5 * T) observed-speech gate (detected anchor: {f['geom_anchor'] or 'none clearing speech gate'})."
            ),
            insight_takeaway=(
                f"Anchor status ({f['geom_anchor'] or 'none clearing >= 0.5T gate'}) is verified strictly on observed spoken turns."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["geom_anchor"] or f["top_anchor_name"]),
            style="envelopes",
            panel_id="sharpness_shift",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "GATED ANCHOR", "value": (str(f["geom_anchor"] or "NONE").split()[-1]), "tone": "aubergine"},
                {"label": "MEAN Ω", "value": _fmt(f["mean_overlap"], 3), "tone": "indigo"},
                {"label": "SILENCE SHARE", "value": _fmt_pct(f["silence_share"], 1), "tone": "stone"},
            ],
        ),
        StoryBeat(
            beat_id="forward_opinion_forecast",
            index=3,
            kicker="BEAT 04 · FORWARD OPINION PROJECTION",
            heading="Forecasting Multi-Round Opinion Evolution via Koopman Telemetry",
            prose=(
                f"Three-step forward projection extrapolates the learned operator state beyond R{f['n_rounds']} "
                f"(|λ₂| = {_fmt(f['lambda_2'], 4)}, WF Fit Conf = {_fmt_pct(f['wf_conf'], 1)}), summarizing whether the current "
                f"opinion geometry trends toward convergence or entrenched polarization."
            ),
            insight_takeaway=(
                f"Forward Koopman projection reports '{f['regime_label']}' at WF Fit Conf = {_fmt_pct(f['wf_conf'], 1)}."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="telemetry",
            panel_id="forward_forecast",
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=4.6,
            metrics=[
                {"label": "REGIME", "value": f["regime_label"], "tone": "viridian"},
                {"label": "|λ₂|", "value": _fmt(f["lambda_2"], 4), "tone": "indigo"},
                {"label": "WF CONF", "value": _fmt_pct(f["wf_conf"], 1), "tone": "ochre"},
            ],
        ),
    ]


def _build_beats_2410_19685(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    rcpt = f["receipt"]["clause"]
    return [
        StoryBeat(
            beat_id="silence_gated_manifold",
            index=0,
            kicker="BEAT 01 · SILENCE EQUILIBRIA (SOM- / SOM+)",
            heading="Making Silence Visible Without Fabricating Speech",
            prose=(
                f"Aranda, Díaz, Gaona & Valencia formalize how silence produces distinct social-network equilibria (SOM- and SOM+). "
                f"In '{f['title']}', {f['silent_slots']} of {f['silent_slots'] + f['spoken_slots']} active speaker-round slots "
                f"({_fmt_pct(f['silence_share'], 1)}) are silent carry-forward holds. KLens enforces SilencePolicy.GATED with "
                f"read-only Z_cf, distinguishing solid spoken Voice Glyphs from hollow dashed Warm-Stone silence holds.{rcpt}"
            ),
            insight_takeaway=(
                f"{_fmt_pct(f['silence_share'], 1)} of active slots are silent carry-forwards rendered explicitly via "
                f"SilencePolicy.GATED rather than invisible imputation."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=0),
            style="paths",
            panel_id="manifold",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "SILENT SLOTS", "value": str(f["silent_slots"]), "tone": "stone"},
                {"label": "SILENCE SHARE", "value": _fmt_pct(f["silence_share"], 1), "tone": "ochre"},
                {"label": "POLICY", "value": "GATED Z_cf", "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="participation_drift",
            index=1,
            kicker="BEAT 02 · PARTICIPATION & DRIFT RHYTHM",
            heading="Separating Silent Gaps From Substantive Interventions",
            prose=(
                f"The per-round drift profile pairs active movement against silent plateaus across R1..R{f['n_rounds']}. "
                f"Because read-only Z_cf never injects synthetic novelty during silent turns, genuine re-entry bursts register "
                f"cleanly as sharp drift spikes."
            ),
            insight_takeaway=(
                f"Read-only carry-forward keeps silent turns flat so true re-entry interventions stand out unambiguously."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="paths",
            panel_id="drift",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "SPOKEN SLOTS", "value": str(f["spoken_slots"]), "tone": "viridian"},
                {"label": "PIVOTS", "value": str(len(f["pivots"])), "tone": "ochre"},
                {"label": "SPREAD RATIO", "value": f"{_fmt(f['spread_ratio'], 2)}×", "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="observed_speech_role_gating",
            index=2,
            kicker="BEAT 03 · OBSERVED-SPEECH ROLE GATING",
            heading="Stopping 1-Turn Silent Ghosts From Spoofing Anchor = 1.0",
            prose=(
                f"Before silence decoupling, a speaker who spoke once and remained silent for the remaining rounds held a "
                f"zero-velocity carry-forward vector and falsely scored Anchor = 1.0. KLens gates Anchor on >= ceil(0.5 * T) "
                f"observed spoken turns (detected anchor: {f['geom_anchor'] or 'none clearing gate'}) and renders inapplicable "
                f"relational roles (bridge_status = {f['geom_bridge_status']}) as hatched n/a."
            ),
            insight_takeaway=(
                f"Strict >= 0.5T speech gating eliminates silent-ghost Anchor artifacts while keeping bridge_status = {f['geom_bridge_status']} honest."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["geom_anchor"] or f["triad_ortho_speaker"]),
            style="geometry",
            panel_id="role_matrix",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "ANCHOR GATE", "value": ">= 0.5T SPOKEN", "tone": "viridian"},
                {"label": "ANCHOR", "value": (str(f["geom_anchor"] or "NONE").split()[-1]), "tone": "aubergine"},
                {"label": "BRIDGE", "value": f["geom_bridge_status"].upper(), "tone": "stone"},
            ],
        ),
        StoryBeat(
            beat_id="footprints_dignity",
            index=3,
            kicker="BEAT 04 · VOICE FOOTPRINTS",
            heading="Giving Hesitation and Silence Visual Dignity",
            prose=(
                f"Following Giorgia Lupi's Data Humanism principle, polar voice footprints preserve every participant's "
                f"positional imprint without collapsing sparse or hesitant voices into anonymous scatter dots."
            ),
            insight_takeaway=(
                f"Voice footprints document both active vocal range and restrained silence across all {f['n_speakers']} speakers."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="footprints",
            panel_id="grid",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "VOICES", "value": str(f["n_speakers"]), "tone": "indigo"},
                {"label": "SILENCE SHARE", "value": _fmt_pct(f["silence_share"], 1), "tone": "stone"},
                {"label": "K*", "value": _fmt(f["k_star"], 2), "tone": "viridian"},
            ],
        ),
    ]


def _build_beats_1009_2653(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    anc = f["geom_anchor"] or f["top_anchor_name"] or "leading stubborn voice"
    rcpt = f["receipt"]["clause"]
    return [
        StoryBeat(
            beat_id="ergodic_topology",
            index=0,
            kicker="BEAT 01 · ERGODIC DISAGREEMENT TOPOLOGY",
            heading="Why Competing Stubborn Agents Produce Persistent Fluctuations",
            prose=(
                f"Acemoglu, Como, Fagnani & Ozdaglar prove that networks containing multiple stubborn agents never converge to a "
                f"single point; instead, opinions oscillate ergodically inside the convex hull of stubborn anchors. "
                f"On '{f['title']}', polytope topology registers '{f['geom_polytope_label']}' with vortex circulation "
                f"{_fmt(f['geom_vortex_index'], 3)} and limit-cycle detection = "
                f"{'active (T = ' + _fmt(f['geom_limit_cycle_period'], 1) + 'r)' if f['geom_limit_cycle_detected'] else 'aperiodic'}.{rcpt}"
            ),
            insight_takeaway=(
                f"Topology '{f['geom_polytope_label']}' and vortex index {_fmt(f['geom_vortex_index'], 3)} capture "
                f"sustained disagreement without mistaking it for solver failure."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=0),
            style="geometry",
            panel_id="topology",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "TOPOLOGY", "value": f["geom_polytope_label"][:20], "tone": "aubergine"},
                {"label": "VORTEX IDX", "value": _fmt(f["geom_vortex_index"], 3), "tone": "ochre"},
                {"label": "LIMIT CYCLE", "value": "YES" if f["geom_limit_cycle_detected"] else "NO", "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="stubborn_anchoring_atlas",
            index=1,
            kicker="BEAT 02 · STUBBORN ANCHOR IDENTIFICATION",
            heading="Closing the Outer Lock-Ring Only on Active Stubborn Voices",
            prose=(
                f"In the Belief Engine Voice-Glyph Atlas, stubborn agents carry closed outer anchoring arcs (high prior a) "
                f"and low uptake u. Here, {anc} exhibits top anchoring persistence (a = {_fmt(f['top_anchor_a'], 2)}) while "
                f"observed-speech gating prevents silent carry-forward participants from falsely claiming stubborn status."
            ),
            insight_takeaway=(
                f"Stubbornness combines high Bayesian prior a ({_fmt(f['top_anchor_a'], 2)}) with strict >= 0.5T observed participation."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=anc),
            style="integrity",
            panel_id="belief_atlas",
            density="dossier",
            theme="paper",
            focus_speakers=_focus_ids(bundle, [anc]),
            duration_sec=4.8,
            metrics=[
                {"label": "STUBBORN LEAD", "value": anc.split()[-1], "tone": "aubergine"},
                {"label": "PRIOR a", "value": _fmt(f["top_anchor_a"], 2), "tone": "indigo"},
                {"label": "MEAN R²", "value": _fmt(f["mean_r2"], 2), "tone": "stone"},
            ],
        ),
        StoryBeat(
            beat_id="displacement_pull_quiver",
            index=2,
            kicker="BEAT 03 · ONE-STEP DISPLACEMENT AUDIT",
            heading="Measuring Competing Pulls Inside the Stubborn Hull",
            prose=(
                f"The causal displacement audit compares predicted one-step Koopman velocity vectors against observed speaker "
                f"moves (mean displacement cosine {_fmt(f['basins_disp_cos'], 3)}), showing where persuadable agents drift "
                f"back and forth between anchored poles."
            ),
            insight_takeaway=(
                f"One-step displacement cosine {_fmt(f['basins_disp_cos'], 3)} tracks oscillating forces inside the convex hull."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="basins",
            panel_id="displacement_audit",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "DISP COS", "value": _fmt(f["basins_disp_cos"], 3), "tone": "indigo"},
                {"label": "MEAN ∇·v", "value": _fmt(f["basins_mean_div"], 3), "tone": "viridian"},
                {"label": "MIGRATIONS", "value": str(f["flow_migrations"]), "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="unit_circle_persistence",
            index=3,
            kicker="BEAT 04 · NEAR-UNIT SPECTRAL PERSISTENCE",
            heading="Reading |λ₂| -> 1 as Structural Stubborn Equilibrium",
            prose=(
                f"Across R1..R{f['n_rounds']}, causal |λ₂(t)| finishes at {_fmt(f['lambda_2'], 4)} ({f['regime_label']}), "
                f"yielding horizon T_cert = {_fmt_rounds(f['t_cert'])}. Under Acemoglu et al., near-unit spectral persistence "
                f"is the exact signature of irreducible stubborn disagreement."
            ),
            insight_takeaway=(
                f"Causal |λ₂| = {_fmt(f['lambda_2'], 4)} quantifies the persistence floor sustained by competing stubborn anchors."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="rigor",
            panel_id="stability",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "|λ₂|", "value": _fmt(f["lambda_2"], 4), "tone": "terracotta"},
                {"label": "T_CERT", "value": _fmt_rounds(f["t_cert"], "∞"), "tone": "ochre"},
                {"label": "WF CONF", "value": _fmt_pct(f["wf_conf"], 1), "tone": "indigo"},
            ],
        ),
    ]


def _build_beats_guo2015_echo(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    rcpt = f["receipt"]["clause"]
    return [
        StoryBeat(
            beat_id="accommodation_cosine_matrix",
            index=0,
            kicker="BEAT 01 · SHARED TOPICAL COHESION",
            heading="Why High Cosine Similarity Is Not Causal Linguistic Echo",
            prose=(
                f"Guo, Blundell, Wallach & Heller modeled social influence via Hawkes linguistic accommodation on SCOTUS and "
                f"FOMC corpora. On '{f['title']}', terminal pairwise cosine similarity shows tight shared vocabulary around "
                f"'{f['centroid_concept']}' — yet KLens's LOTO placebo audit proved that pooled lag echoes were 100% Simpson's "
                f"Paradox (Q7 implied α_95% <= 0.5%).{rcpt}"
            ),
            insight_takeaway=(
                f"Static topical cohesion around '{f['centroid_concept']}' must never be conflated with causal lag-1 word mimicry."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=0),
            style="diagnostic",
            panel_id="cosine_heatmap",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "PLACEBO α_95%", "value": "<= 0.5%", "tone": "terracotta"},
                {"label": "K*", "value": _fmt(f["k_star"], 2), "tone": "indigo"},
                {"label": "SPREAD RATIO", "value": f"{_fmt(f['spread_ratio'], 2)}×", "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="delta_shift_stratification",
            index=1,
            kicker="BEAT 02 · CHANGE VS BASELINE COHESION",
            heading="Contrasting Turn-Over-Turn ΔS_ij Against Static Topic Overlap",
            prose=(
                f"Differencing terminal versus opening cosine alignment exposes genuine dyadic convergence ({f['top_conv_pair']}) "
                f"against polarization ({f['top_pol_pair']}). Origin-round stratification prevents late-round topical drift from "
                f"masquerading as Hawkes decay."
            ),
            insight_takeaway=(
                f"Pairwise ΔS_ij isolates actual movement ({f['top_conv_pair']}) from static shared-topic correlation."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="rigor",
            panel_id="delta_matrix",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "TOP CONV", "value": f["top_conv_pair"][:24], "tone": "viridian"},
                {"label": "TOP POL", "value": f["top_pol_pair"][:24], "tone": "terracotta"},
                {"label": "WF CONF", "value": _fmt_pct(f["wf_conf"], 1), "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="catalyst_vs_echo",
            index=2,
            kicker="BEAT 03 · CATALYST & CONCEPT AUDITING",
            heading="Testing Directional Concept Propagation Against Placebo Nulls",
            prose=(
                f"Rather than trusting pooled lag averages, KLens traces {f['catalyst_count']} discrete catalyst events and "
                f"{f['transfer_count']} concept transfer chains alongside time-reversed and cross-trace matched-topic placebos."
            ),
            insight_takeaway=(
                f"{f['catalyst_count']} catalysts and {f['transfer_count']} concept transfers distinguish real topical turns from Simpson's Paradox echoes."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["top_influencer"]),
            style="narrative",
            panel_id="catalysts",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "CATALYSTS", "value": str(f["catalyst_count"]), "tone": "indigo"},
                {"label": "TRANSFERS", "value": str(f["transfer_count"]), "tone": "viridian"},
                {"label": "ECHO SHARE", "value": _fmt_pct(f["echo_share"], 1), "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="verbatim_marginalia_grounding",
            index=3,
            kicker="BEAT 04 · VERBATIM MARGINALIA",
            heading="Returning From Statistical Echoes to Spoken Record",
            prose=(
                f"Archival marginalia anchors every alignment shift back in verbatim transcript language across "
                f"R1..R{f['n_rounds']}, letting institutional scholars inspect whether shared terminology reflects "
                f"genuine accommodation or statutory vocabulary shared by all participants from turn one."
            ),
            insight_takeaway=(
                f"Verbatim marginalia resolves statistical accommodation claims against the actual spoken record."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="paths",
            panel_id="marginalia",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "ROUNDS", "value": str(f["n_rounds"]), "tone": "indigo"},
                {"label": "VOICES", "value": str(f["n_speakers"]), "tone": "stone"},
                {"label": "REGIME", "value": f["regime_label"], "tone": "viridian"},
            ],
        ),
    ]


def _build_beats_1112_3670(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    chairs = ", ".join(f["geom_procedural_chairs"][:2]) if f["geom_procedural_chairs"] else "presiding questioners"
    rcpt = f["receipt"]["clause"]
    return [
        StoryBeat(
            beat_id="agenda_power_clustering",
            index=0,
            kicker="BEAT 01 · POWER SETS AGENDA",
            heading="How Institutional Authority Shapes the Topic Manifold",
            prose=(
                f"Danescu-Niculescu-Mizil, Lee, Pang & Kleinberg examined linguistic accommodation under institutional power "
                f"asymmetries in Supreme Court arguments. While KLens's LOTO placebo audit refuted universal same-topic Hawkes "
                f"echo (α_95% <= 0.5%), agenda provenance reveals 'Power Sets Agenda': on '{f['title']}', authority figures "
                f"({chairs}) structure which clusters open and close across R1..R{f['n_rounds']} (K* = {_fmt(f['k_star'], 2)}).{rcpt}"
            ),
            insight_takeaway=(
                f"Institutional power governs agenda framing (K* = {_fmt(f['k_star'], 2)}, {f['flow_n_splits']} splits) "
                f"even when same-topic lexical echo is statistically null."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["geom_procedural_chairs"][0] if f["geom_procedural_chairs"] else None),
            style="paths",
            panel_id="clustering",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "AGENDA K*", "value": _fmt(f["k_star"], 2), "tone": "indigo"},
                {"label": "CHAIRS", "value": str(len(f["geom_procedural_chairs"])), "tone": "aubergine"},
                {"label": "MAX Δθ", "value": f"{_fmt(f['geom_max_rot_deg'], 1)}°", "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="asymmetric_power_transfer",
            index=1,
            kicker="BEAT 02 · DIRECTIONAL LEAD-LAG ASYMMETRY",
            heading="Tracing Asymmetric Topic Steering From Questioners to Advocates",
            prose=(
                f"The directed lead-lag transfer matrix L_ij measures asymmetric temporal precedence across all {f['n_speakers']} "
                f"participants, highlighting {f['top_edge_desc']} as the sharpest directional steering channel."
            ),
            insight_takeaway=(
                f"Asymmetric transfer L_ij captures agenda leadership ({f['top_edge_desc']}) without relying on word-mimicry assumptions."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["top_edge_src"]),
            style="leverage",
            panel_id="lead_lag_matrix",
            density="dossier",
            theme="paper",
            focus_speakers=_focus_ids(bundle, [f["top_edge_src"]]),
            duration_sec=4.8,
            metrics=[
                {"label": "TOP STEERING", "value": f["top_edge_desc"][:26], "tone": "indigo"},
                {"label": "PIVOTS", "value": str(len(f["pivots"])), "tone": "ochre"},
                {"label": "MIGRATIONS", "value": str(f["flow_migrations"]), "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="power_influence_quadrant",
            index=2,
            kicker="BEAT 03 · AGENDA SETTERS VS RESPONDERS",
            heading="Separating High-Influence Setters From Reactive Conceders",
            prose=(
                f"Mapping influence against concession places agenda setters in the high-influence, low-concession quadrant "
                f"(led by {f['top_influencer'] or 'primary questioner'}, influence {_fmt(f['top_inf_score'], 2)}) while "
                f"litigants or respondents absorb larger directional shifts ({f['top_conceder'] or 'lead responder'}, "
                f"concession {_fmt(f['top_conc_score'], 2)})."
            ),
            insight_takeaway=(
                f"Power asymmetry manifests cleanly as high outward influence ({f['top_influencer'] or 'setter'}) "
                f"paired with asymmetric concession ({f['top_conceder'] or 'responder'})."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["top_influencer"]),
            style="narrative",
            panel_id="influence_quadrant",
            density="dossier",
            theme="paper",
            focus_speakers=_focus_ids(bundle, [f["top_influencer"], f["top_conceder"]]),
            duration_sec=4.8,
            metrics=[
                {"label": "AGENDA SETTER", "value": (str(f["top_influencer"] or "n/a").split()[-1]), "tone": "indigo"},
                {"label": "TOP RESPONDER", "value": (str(f["top_conceder"] or "n/a").split()[-1]), "tone": "ochre"},
                {"label": "TRANSFERS", "value": str(f["transfer_count"]), "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="elevation_hierarchy",
            index=3,
            kicker="BEAT 04 · ORTHOGRAPHIC ELEVATION",
            heading="Revealing Institutional Role Separation Along PC3",
            prose=(
                f"Projecting semantic fields onto PC1×PC3 elevation lifts institutional moderators and presiding benches out "
                f"of the primary bilateral plane, visualizing how procedural authority operates perpendicular to partisan dispute."
            ),
            insight_takeaway=(
                f"PC1×PC3 elevation visually isolates procedural agenda-setting from substantive partisan opposition."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="fields",
            panel_id="elevation",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "TOPO STATE", "value": f["terminal_topo_state"], "tone": "aubergine"},
                {"label": "MEAN Ω", "value": _fmt(f["mean_overlap"], 3), "tone": "indigo"},
                {"label": "REGIME", "value": f["regime_label"], "tone": "viridian"},
            ],
        ),
    ]


_PAPER_BEAT_BUILDERS = {
    "2608.05956": _build_beats_2608_05956,
    "2610.28285": _build_beats_2610_28285,
    "2506.15589": _build_beats_2506_15589,
    "2602.03794": _build_beats_2602_03794,
    "2603.20324": _build_beats_2603_20324,
    "2612.03780": _build_beats_2612_03780,
    "2605.15343": _build_beats_2605_15343,
    "2606.00820": _build_beats_2606_00820,
    "2608.02827": _build_beats_2608_02827,
    "2602.12583": _build_beats_2602_12583,
    "2410.19685": _build_beats_2410_19685,
    "1009.2653": _build_beats_1009_2653,
    "guo2015_echo": _build_beats_guo2015_echo,
    "1112.3670": _build_beats_1112_3670,
}


def build_paper_story(
    paper_id: str,
    bundle: Dict[str, Any],
    receipt: Optional[Dict[str, Any]] = None,
) -> StoryDocument:
    pid = _norm_paper_id(paper_id)
    meta = PAPER_CATALOG_META[pid]
    facts = _extract_facts(bundle, receipt=receipt)
    beats = _PAPER_BEAT_BUILDERS[pid](bundle, facts)
    rcpt_clause = facts["receipt"]["clause"]
    doc = StoryDocument(
        schema_version=STORY_SCHEMA_VERSION,
        story_id=f"paper_{_slug(pid)}",
        title=f"{meta['short']} ({pid}): {meta['title']}",
        subtitle=f"Living Archival Monograph on {facts['title']}",
        kicker=f"LIVING PAPER REPLICATION · {pid.upper()}",
        abstract=(
            f"An interactive Archival Observatory walkthrough of {meta['short']} ('{meta['title']}') "
            f"evaluated directly on '{facts['title']}' ({facts['n_speakers']} speakers, {facts['n_rounds']} rounds, "
            f"encoder {facts['encoder_label']}). Observed telemetry records |λ₂| = {_fmt(facts['lambda_2'], 4)}, "
            f"K* = {_fmt(facts['k_star'], 2)}, T_cert = {_fmt_rounds(facts['t_cert'])}, and regime '{facts['regime_label']}'.{rcpt_clause}"
        ),
        paper_ids=[pid],
        epistemic_caveat=meta["epistemic_guard"],
        default_dataset=meta["default_dataset"],
        beats=beats,
        supports_streaming=True,
    )
    doc.validate()
    return doc


def build_story_from_bundle(
    bundle: Dict[str, Any],
    *,
    title: Optional[str] = None,
    receipt: Optional[Dict[str, Any]] = None,
) -> StoryDocument:
    f = _extract_facts(bundle, receipt=receipt)
    resolved_title = str(title or f["title"] or "KLens Deliberation Monograph").strip()
    source_hash = hashlib.sha256(resolved_title.encode("utf-8")).hexdigest()[:8]
    ortho = str(f["triad_ortho_speaker"] or "leading off-axis voice")
    chairs = ", ".join(f["geom_procedural_chairs"][:2]) if f["geom_procedural_chairs"] else "none detected"
    mode_txt = "Split CP (exchangeable)" if f["conformal_exchangeable"] else "Single-Trace Rolling Empirical"
    ecp_txt = f"R{f['integrity_ecp_round']}" if f["integrity_ecp_round"] is not None else "none triggered"
    rcpt_clause = f["receipt"]["clause"]

    beats = [
        StoryBeat(
            beat_id="opening_landscape",
            index=0,
            kicker="ACT I · OPENING LANDSCAPE",
            heading="Initial Semantic Terrain and Primary Dispute Axis",
            prose=(
                f"'{resolved_title}' unfolds across {f['n_rounds']} rounds and {f['n_speakers']} distinct voices "
                f"(encoder {f['encoder_label']}), organized around '{f['center_of_disagreement']}' with shared core "
                f"'{f['centroid_concept']}'. Collective spread starts at D₁ = {_fmt(f['initial_spread'], 3)} and finishes at "
                f"D_T = {_fmt(f['final_spread'], 3)} ({_fmt(f['spread_ratio'], 2)}×), settling into the {f['regime_label']} regime.{rcpt_clause}"
            ),
            insight_takeaway=(
                f"{f['n_speakers']} voices trace a {_fmt(f['spread_ratio'], 2)}× spread evolution terminating in "
                f"{f['regime_label']} ({f['terminal_topo_state']})."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=0),
            style="paths",
            panel_id=None,
            density="dossier",
            theme="paper",
            round_idx=0,
            duration_sec=5.0,
            metrics=[
                {"label": "VOICES · ROUNDS", "value": f"{f['n_speakers']} · {f['n_rounds']}", "tone": "indigo"},
                {"label": "D₁ → D_T", "value": f"{_fmt(f['initial_spread'], 2)} → {_fmt(f['final_spread'], 2)}", "tone": "ochre"},
                {"label": "REGIME", "value": f["regime_label"], "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="spectral_trajectory_pivots",
            index=1,
            kicker="ACT II · SPECTRAL TRAJECTORY & PIVOTS",
            heading="Operator Decay, Non-Normal Overshoot, and Reframing Shocks",
            prose=(
                f"Causal Koopman lifting yields |λ₂| = {_fmt(f['lambda_2'], 4)} (T_cert = {_fmt_rounds(f['t_cert'])}, "
                f"WF Fit Conf = {_fmt_pct(f['wf_conf'], 1)}) with Henrici non-normality ν_F = {_fmt(f['non_norm'], 3)} and "
                f"peak transient norm ||K_sub^k||₂ = {_fmt(f['peak_op_norm'], 3)}. Across the trace, {len(f['pivots'])} "
                f"pivotal inflection round(s) rotate the active subspace by up to Δθ = {_fmt(f['geom_max_rot_deg'], 1)}°."
            ),
            insight_takeaway=(
                f"|λ₂| = {_fmt(f['lambda_2'], 4)} pairs with peak ||K_sub^k||₂ = {_fmt(f['peak_op_norm'], 3)} "
                f"and Δθ = {_fmt(f['geom_max_rot_deg'], 1)}° reframing."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="spectrum",
            panel_id="seismograph",
            density="dossier",
            theme="paper",
            round_idx=f["peak_pivot_idx"],
            duration_sec=4.8,
            metrics=[
                {"label": "|λ₂|", "value": _fmt(f["lambda_2"], 4), "tone": "indigo"},
                {"label": "PEAK ||K^k||₂", "value": _fmt(f["peak_op_norm"], 3), "tone": "aubergine"},
                {"label": "WF CONF", "value": _fmt_pct(f["wf_conf"], 1), "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="dissent_orthogonality",
            index=2,
            kicker="ACT III · DISSENT & ORTHOGONALITY",
            heading="Separating Bilateral Opposition From Off-Axis Voices",
            prose=(
                f"The Polar Triad Astrolabe flags {ortho} as the highest off-axis residual speaker "
                f"(MAD Z = {_fmt(f['triad_ortho_z'], 2)}, statistically orthogonal: "
                f"{'yes' if f['triad_is_stat_ortho'] else 'no'}), alongside procedural facilitators ({chairs}) "
                f"and bilateral contrarian angle {_fmt(f['triad_angle_deg'], 1)}°. Procedural chairs receive outlined ✧ badges "
                f"so facilitation is never mistaken for substantive sabotage."
            ),
            insight_takeaway=(
                f"Astrolabe separates {ortho} (Z = {_fmt(f['triad_ortho_z'], 2)}) from procedural chairs ({chairs}) "
                f"and bilateral pole tension."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=ortho),
            style="triad",
            panel_id="astrolabe",
            density="dossier",
            theme="paper",
            focus_speakers=_focus_ids(bundle, [ortho, f["triad_contrarian"]]),
            duration_sec=4.8,
            metrics=[
                {"label": "ORTHO Z", "value": _fmt(f["triad_ortho_z"], 2), "tone": "aubergine"},
                {"label": "ANGLE", "value": f"{_fmt(f['triad_angle_deg'], 1)}°", "tone": "terracotta"},
                {"label": "CHAIRS (✧)", "value": str(len(f["geom_procedural_chairs"])), "tone": "stone"},
            ],
        ),
        StoryBeat(
            beat_id="coalition_flow_utilization",
            index=3,
            kicker="ACT IV · COALITION FLOW & CHANNELS",
            heading="Tracking Faction Lineages and Channel Utilization K*/N",
            prose=(
                f"Coalition lineages log {f['flow_n_merges']} merges, {f['flow_n_splits']} splits, and {f['flow_migrations']} "
                f"Hungarian migrations ending in '{f['terminal_topo_state']}'. Effective reasoning channels measure "
                f"K* = {_fmt(f['k_star'], 2)} (utilization K*/N_active = {_fmt_pct(f['k_star_util'], 1)}), led by diversity "
                f"keystone {f['keystone_speaker'] or 'the cast collectively'} (ΔK* = {_fmt(f['keystone_dk'], 3)})."
            ),
            insight_takeaway=(
                f"K* = {_fmt(f['k_star'], 2)} ({_fmt_pct(f['k_star_util'], 1)} utilization) evolves through "
                f"{f['flow_n_merges']} merges and {f['flow_n_splits']} splits."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["keystone_speaker"]),
            style="flow",
            panel_id="alluvial",
            density="dossier",
            theme="paper",
            focus_speakers=_focus_ids(bundle, [f["keystone_speaker"]]),
            duration_sec=4.8,
            metrics=[
                {"label": "K* / N", "value": f"{_fmt(f['k_star'], 2)} ({_fmt_pct(f['k_star_util'], 0)})", "tone": "indigo"},
                {"label": "MERGES/SPLITS", "value": f"{f['flow_n_merges']} / {f['flow_n_splits']}", "tone": "viridian"},
                {"label": "TOPO STATE", "value": f["terminal_topo_state"], "tone": "aubergine"},
            ],
        ),
        StoryBeat(
            beat_id="epistemic_certification_integrity",
            index=4,
            kicker="ACT V · EPISTEMIC CERTIFICATION & INTEGRITY",
            heading="Conformal Bounds, Evidence Saturation, and Honest Limits",
            prose=(
                f"Under {mode_txt} calibration (n_cal = {f['conformal_n_cal']}, q_90 = {_fmt(f['conformal_q_primary'], 3)}), "
                f"conformal empirical coverage reaches {_fmt_pct(f['conformal_cov_cp'], 1)} versus "
                f"{_fmt_pct(f['conformal_cov_uncal'], 1)} uncalibrated, certifying horizon T_CK = "
                f"{_fmt_rounds(f['t_cert_conformal'])}. Deliberative integrity reports '{f['integrity_verdict']}' "
                f"(ECP: {ecp_txt}, FCR = {_fmt(f['integrity_fcr'], 3)}, stance source: {f['integrity_stance_source']})."
            ),
            insight_takeaway=(
                f"{mode_txt} achieves {_fmt_pct(f['conformal_cov_cp'], 1)} coverage alongside integrity verdict "
                f"'{f['integrity_verdict']}' (ECP: {ecp_txt})."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="conformal",
            panel_id="envelope",
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.0,
            metrics=[
                {"label": "CONFORMAL", "value": "SPLIT CP" if f["conformal_exchangeable"] else "ROLLING EMP.", "tone": "indigo" if f["conformal_exchangeable"] else "ochre"},
                {"label": "INTEGRITY", "value": f["integrity_verdict"][:22], "tone": "viridian"},
                {"label": "FCR / ECP", "value": f"{_fmt(f['integrity_fcr'], 2)} / {ecp_txt.split()[0]}", "tone": "terracotta"},
            ],
        ),
    ]

    doc = StoryDocument(
        schema_version=STORY_SCHEMA_VERSION,
        story_id=f"custom_{_slug(resolved_title)}_{source_hash}",
        title=resolved_title,
        subtitle=f"Archival Observatory Monograph · {f['n_speakers']} Voices · {f['n_rounds']} Rounds",
        kicker="KLENS ARCHIVAL MONOGRAPH · AUTO-SYNTHESIZED ESSAY",
        abstract=(
            f"An interactive Archival Observatory monograph automatically synthesized from '{resolved_title}' "
            f"({f['n_speakers']} speakers across {f['n_rounds']} rounds, encoder {f['encoder_label']}). "
            f"Walks through semantic trajectories, Koopman spectral stability (|λ₂| = {_fmt(f['lambda_2'], 4)}), "
            f"dissent geometry, coalition lineages (K* = {_fmt(f['k_star'], 2)}), and conformal/integrity verification.{rcpt_clause}"
        ),
        paper_ids=["2608.05956", "2610.28285", "2602.03794", "2603.20324", "2612.03780"],
        epistemic_caveat=(
            "Single-trace conformal envelopes are non-exchangeable diagnostics unless calibrated across independent sessions; "
            "unsupervised FCR and echo_ratio measure novelty saturation rather than factual truth; orthogonal roles separate "
            "procedural chairs (✧) from substantive dissent (✦); and raw K* must always be read with K*/N_active and encoder metadata."
        ),
        default_dataset="",
        beats=beats,
        supports_streaming=True,
    )
    doc.validate()
    return doc


def build_origin_evolution_story(
    bundle: Dict[str, Any],
    *,
    receipt: Optional[Dict[str, Any]] = None,
) -> StoryDocument:
    f = _extract_facts(bundle, receipt=receipt)
    rcpt_clause = f["receipt"]["clause"]
    ortho_name = str(f.get("triad_ortho_speaker") or "the peak off-axis voice")
    thr_mode = str(_dict(bundle.get("meta")).get("threshold_mode") or "adaptive")
    mode_txt = "EXCHANGEABLE SPLIT CP" if f["conformal_exchangeable"] else "SINGLE-TRACE ROLLING EMPIRICAL"
    beats = [
        StoryBeat(
            beat_id="origin_01_research_roots",
            index=0,
            kicker="ACT I · STARTING POINT (14 PAPERS & 4 LINEAGES)",
            heading="Where KLens Began: Unifying Four Siloed Research Threads",
            prose=(
                "KLens started as a strict replication workbench uniting four classical lineages "
                "(Koopman 1931, DeGroot 1974, Kriegeskorte 2008, Furnas 1986) and 14 contemporary papers "
                "spanning Koopman spectral certification (2608.05956, 2610.28285, 2506.15589), disagreement "
                "geometry & effective diversity (2602.03794, 2603.20324, 2602.12583), deliberative integrity "
                "(2612.03780, 2605.15343, 2606.00820, 2608.02827), and silence, stubbornness & power "
                "(2410.19685, 1009.2653, guo2015_echo, 1112.3670). Every paper remains directly reproducible "
                f"with cryptographic receipts.{rcpt_clause}"
            ),
            insight_takeaway=(
                "14 primary papers and 4 classical lineages form KLens's verifiable foundation—never an opaque black box."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=0),
            style="provenance",
            panel_id=None,
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.5,
            metrics=[
                {"label": "PRIMARY PAPERS", "value": "14", "tone": "indigo"},
                {"label": "LINEAGES", "value": "4", "tone": "aubergine"},
                {"label": "ARCHIVAL PLATES", "value": "25", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="origin_02_mask_null_discovery",
            index=1,
            kicker="ACT II · EMPIRICAL DISCOVERY #1 (PLATE C3)",
            heading="Stress-Testing the Bedrock: Uncovering the Sparse Mask-Null Floor",
            prose=(
                "Replication across 975 multi-backbone traces revealed a critical trap hidden in raw correlations: "
                "random unit vectors placed on sparse speaking masks (RANDOM_NULL) achieve +0.831 raw Tier-1 "
                "congruence and +0.996 K* correlation purely from turn-taking sparsity. KLens therefore built the "
                "11-Point Congruence Contract—leading with mask-immune semantic metrics (Cell Cos, Step Cos, "
                "RDM Mantel) and mandating the crimson RANDOM_NULL ceiling on every backbone audit."
            ),
            insight_takeaway=(
                "Raw structural agreement can be an artifact of turn sparsity; mask-immune metrics isolate genuine semantic geometry."
            ),
            style="congruence",
            panel_id=None,
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.5,
            metrics=[
                {"label": "NULL T1 FLOOR", "value": "+0.831", "tone": "terracotta"},
                {"label": "NULL K* FLOOR", "value": "+0.996", "tone": "terracotta"},
                {"label": "MASK-IMMUNE", "value": "Cell/Step/RDM", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="origin_03_honest_absence",
            index=2,
            kicker="ACT II · EMPIRICAL DISCOVERY #2 (PLATE C1 · ADR-001)",
            heading="Honest Absence: Not Applicable Is Never Zero",
            prose=(
                "Auditing Layer-2 descriptors across 975 traces proved that structurally gated metrics like "
                "Convex Bridge are inapplicable on 56–69% of traces where fewer than two multi-member factions exist. "
                "Coercing absence to 0.00 silently biases corpora and triggers false alarms. KLens invented strict "
                "3-way applicability separation (Active vs. Computed Zero vs. Hatched Warm-Stone n/a) paired with "
                "Tier 1–3 calibration budgets."
            ),
            insight_takeaway=(
                "Structurally inapplicable metrics render as hatched Warm-Stone n/a cells so averages and alarms never conflate absence with zero."
            ),
            style="applicability",
            panel_id=None,
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.0,
            metrics=[
                {"label": "BRIDGE GATED", "value": "56–69% n/a", "tone": "ochre"},
                {"label": "3-WAY SPLIT", "value": "Act/0/n/a", "tone": "viridian"},
                {"label": "TIERS", "value": "T1 · T2 · T3", "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="origin_04_simpson_power",
            index=3,
            kicker="ACT II · EMPIRICAL DISCOVERY #3 (PLATE C2)",
            heading="Falsifying Pooled Echo Curves & Discovering 'Power Sets Agenda'",
            prose=(
                "When we tested pooled Bayesian echo curves across 286 long-horizon philosophical dialogues, the "
                "apparent rising lag curve collapsed completely under origin stratification (Simpson's Paradox; "
                "primary philosophy α_95% ≤ 0.5% via Q7 MDE). KLens moved beyond naive echo ratios to pair "
                "origin-stratified controls (t=1..4) with the (Cohesion, Directionality) phase plane and "
                "agenda-setter provenance separating R1 openers from SOM+ silent carry-forwards."
            ),
            insight_takeaway=(
                "Origin-stratified placebos eliminate Simpson's Paradox and separate true conversational echo from agenda-setting power."
            ),
            style="placebos",
            panel_id=None,
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.5,
            metrics=[
                {"label": "Q7 MDE BOUND", "value": "α ≤ 0.5%", "tone": "ochre"},
                {"label": "CONTROL", "value": "Origin t=1..4", "tone": "indigo"},
                {"label": "SILENCE", "value": "SOM+ Gated", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="origin_05_unified_guards",
            index=4,
            kicker="ACT III · SYNTHESIZING BEYOND ANY SINGLE PAPER",
            heading="Adaptive Thresholds, Procedural Chair Split & Conformal Epistemic Texture",
            prose=(
                f"Evaluating '{f['title']}' ({f['n_speakers']} voices, {f['n_rounds']} rounds) shows how KLens fuses "
                f"all 14 papers with original safeguards: adaptive within-trace null thresholds replace brittle static "
                f"cutoffs (--threshold-mode fixed retained for replication); Voice Glyphs split Substantive Orthogonal "
                f"dissent (✦) from Procedural Chairs (✧, e.g. {ortho_name}); WF Fit Conf ({_fmt_pct(f['wf_conf'], 0)}) "
                f"always accompanies T_cert ({_fmt_rounds(f['t_cert'])}); and Conformal borders encode {mode_txt} directly."
            ),
            insight_takeaway=(
                f"KLens combines adaptive null calibration, ✦/✧ chair separation, and WF-guarded conformal bounds on {f['n_speakers']} live voices."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f.get("triad_ortho_speaker")),
            style="triad",
            panel_id=None,
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.5,
            metrics=[
                {"label": "|λ₂| / WF", "value": f"{_fmt(f['lambda_2'], 3)} / {_fmt_pct(f['wf_conf'], 0)}", "tone": "indigo"},
                {"label": "CHANNELS K*", "value": _fmt(f["k_star"], 2), "tone": "viridian"},
                {"label": "THRESHOLDS", "value": thr_mode.upper(), "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="origin_06_causal_observatory",
            index=5,
            kicker="ACT IV · GENERALIZATION TO STREAMS, BOOKS & DUAL SURFACES",
            heading="From Offline Papers to <1ms Causal Streaming & 4-Track Narrative Observatory",
            prose=(
                "Finally, KLens redesigned its core from first principles for live streams and long-form narrative: "
                "a strictly causal 4-track ledger (setting, character, event, narrator), online Procrustes alignment "
                "with Grassmannian tectonic-shift detection, additive <1ms Potential Wells with Hungarian basin IDs, "
                "a 4-track local book diarizer, proactive DISSENT Intervention Cards over RFC-6455 WebSockets, and "
                "25 zero-Matplotlib Archival Observatory plates spanning Surface A (3D+2D Workbench) and Surface B Monographs."
            ),
            insight_takeaway=(
                "One domain-neutral causal engine now powers historical debates, legal hearings, diarized novels, and <1ms live agent streams."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="dynamics",
            panel_id=None,
            density="compact",
            theme="dark",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.5,
            metrics=[
                {"label": "WS DELTA", "value": "<1ms med.", "tone": "viridian"},
                {"label": "SURFACES", "value": "Act 0 · A · B", "tone": "indigo"},
                {"label": "TRACKS", "value": "4-Track Book", "tone": "ochre"},
            ],
        ),
    ]

    doc = StoryDocument(
        schema_version=STORY_SCHEMA_VERSION,
        story_id="origin_research_to_observatory",
        title="From 14 Research Papers to the KLens Archival Observatory",
        subtitle=f"Empirical Foundations, Falsifications & Original Extensions — Illustrated on {f['title']}",
        kicker="KLENS ORIGIN & EVOLUTION MONOGRAPH",
        abstract=(
            "Traces how KLens started by replicating 14 papers across 4 classical lineages, uncovered 7 empirical "
            "failure modes across 975+ traces (mask-null inflation, Simpson's Paradox echo, structural n/a gating, "
            "procedural chairs, unsupervised novelty limits, exchangeability cliffs, and static-threshold fragility), "
            "and built a unified causal streaming core, 4-track book diarizer, and 25-plate dual-surface Observatory."
        ),
        paper_ids=[
            "2608.05956", "2610.28285", "2506.15589", "2602.03794", "2603.20324",
            "2612.03780", "2605.15343", "2606.00820", "2608.02827", "2602.12583",
            "2410.19685", "1009.2653", "guo2015_echo", "1112.3670",
        ],
        epistemic_caveat=(
            "KLens separates faithful research replication (--threshold-mode fixed, SHA-256 .replication.json receipts) "
            "from original methodological extensions (adaptive nulls, mask-immune congruence, hatched n/a gating, "
            "and strictly causal streaming) so every claim stays auditable."
        ),
        default_dataset="samples/scotus_trump_v_us_2024.json",
        beats=beats,
        supports_streaming=True,
    )
    doc.validate()
    return doc
