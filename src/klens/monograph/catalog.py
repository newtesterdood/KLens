from __future__ import annotations

import hashlib
import math
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from klens.monograph.benchmark_evidence import get_benchmark_evidence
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
            "Strict credit boundary: Maryanskyy et al. (2603.20324) studied single-round generate-then-select "
            "pipelines and scalar crossover threshold s*. KLens invented the Geometric Triad (0°/90°/180°/Outlier), "
            "Procedural Chair (✧) vs. Substantive Orthogonal (✦) split, adaptive nulls (fixing 0/25 at d=300), "
            "and hatched n/a gating (0/2,288 bridge leaks)."
        ),
    },
    "2612.03780": {
        "short": "Kong et al.",
        "title": "DISSENT: Breaking False Consensus",
        "default_dataset": "samples/real_llm_debate_bitcoin.json",
        "epistemic_guard": (
            "Unsupervised False-Consensus Risk (AUROC 0.522 on debates, 0.335 on matched negotiation, 0.371 hybrid) "
            "cannot detect factual error because truthful consensus saturates evidence faster than falsehood. "
            "Treat ECP (69.5% trigger, 13.8% savings) as an adaptive stopping and external-verifier trigger."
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
            "Unsupervised echo_ratio (AUROC 0.476 at d=30, 0.361 at d=300 on 331 flips; 0.509/0.502 on 695 humans) "
            "cannot separate rational correction from sycophantic conformity because LLMs exhibit a 37% self-flip "
            "baseline. Pair Low-Novelty Convergence counts with an external verifier or self-reflection control."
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
            "Strict credit boundary: He et al. (2602.12583) simulated DeGroot/Friedkin-Johnsen scalar opinion "
            "updates. KLens invented Grassmannian reframing pivots, Path-Length Anchor (strictly gated on "
            ">= ceil(0.5 * T) spoken rounds), and the 5-state Topological Phase Machine."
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


def _make_replication_beat(
    paper_id: str,
    bundle: Dict[str, Any],
    f: Dict[str, Any],
    *,
    speaker_name: Optional[str] = None,
) -> StoryBeat:
    ev = get_benchmark_evidence(paper_id)
    rcpt = f["receipt"]["clause"]
    kpis = [
        {"label": k["label"], "value": k["value"], "tone": k.get("tone", "indigo")}
        for k in ev.get("kpis", [])[:4]
    ]
    return StoryBeat(
        beat_id=f"replication_{_slug(paper_id)}",
        index=0,
        kicker=f"ACT I–II · INCONTROVERTIBLE REPLICATION · {ev['verdict']}",
        heading=ev["title"],
        prose=(
            f"Paper Scope ({ev['paper_citation']}): {ev['paper_scope']} "
            f"Replication across {ev['corpora_summary']}: {ev['verdict_summary']} "
            f"Live bundle context: '{f['title']}' ({f['n_speakers']} voices, {f['n_rounds']} rounds, "
            f"encoder {f['encoder_label']}, |λ₂| = {_fmt(f['lambda_2'], 4)}).{rcpt}"
        ),
        insight_takeaway=f"Beyond the Paper: {ev['klens_beyond']}",
        verbatim_quote=_pick_quote(bundle, speaker_name=speaker_name, round_idx=0 if speaker_name is None else None),
        style="replication_evidence",
        panel_id=None,
        density="dossier",
        theme="paper",
        round_idx=f["n_rounds"] - 1,
        duration_sec=5.5,
        metrics=kpis,
    )


def _build_beats_2608_05956(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    pos_txt = f"{f['triad_pos_leader'][0]} ({_fmt(f['triad_pos_leader'][1], 3)})" if f["triad_pos_leader"] else "primary pole"
    neg_txt = f"{f['triad_neg_leader'][0]} ({_fmt(f['triad_neg_leader'][1], 3)})" if f["triad_neg_leader"] else "counter pole"
    return [
        _make_replication_beat("2608.05956", bundle, f),
        StoryBeat(
            beat_id="walk_forward_rigor",
            index=1,
            kicker="ACT III · DYNAMIC MICROSCOPY I (WF OOS + UNIT DISK)",
            heading="Tracking Trajectory Curvature Where Naive Persistence Fails",
            prose=(
                f"Across 272 public deliberations, causal walk-forward RFF-EDMD beats persistence in 93.8%–97.1% "
                f"of transcripts while λ₂ eigenvector loadings trace bilateral bargaining poles (mean rank 3.53). "
                f"On '{f['title']}', causal one-step walk-forward error measures {_fmt(f['wf_err'], 3)} "
                f"(WF Fit Conf = {_fmt_pct(f['wf_conf'], 1)}) between {pos_txt} and {neg_txt}."
            ),
            insight_takeaway=(
                f"Overlaying causal predicted ||Δ̂(t)|| against observed ||Δ(t)|| exposes why Koopman "
                f"captures curvature across {pos_txt} vs. {neg_txt} at WF Fit Conf = {_fmt_pct(f['wf_conf'], 1)}."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="rigor",
            panel_id="oos",
            density="dossier",
            theme="paper",
            round_idx=f["peak_pivot_idx"],
            duration_sec=5.0,
            metrics=[
                {"label": "WF FIT CONF", "value": _fmt_pct(f["wf_conf"], 1), "tone": "indigo"},
                {"label": "WF ERR", "value": _fmt(f["wf_err"], 3), "tone": "ochre"},
                {"label": "T_CERT", "value": _fmt_rounds(f["t_cert"], "∞"), "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="koopman_vector_basins",
            index=2,
            kicker="ACT III · DYNAMIC MICROSCOPY II (2D KOOPMAN FLOW)",
            heading="Seeing the Full Vector Field (Vx, Vy) & Divergence Behind Scalar |λ₂|",
            prose=(
                f"Khan & Dey report scalar |λ₂| and T_cert; KLens renders the full 2D Koopman velocity field "
                f"(Vx, Vy) and divergence ∇·v (mean ∇·v = {_fmt(f['basins_mean_div'], 3)}, contractive basin "
                f"area {_fmt_pct(f['basins_contractive_frac'], 1)}, displacement cosine {_fmt(f['basins_disp_cos'], 3)}), "
                f"pinpointing which voices obey the room's Viridian sink and which resist it."
            ),
            insight_takeaway=(
                f"2D phase portraits turn scalar |λ₂| = {_fmt(f['lambda_2'], 4)} into localized Viridian sinks "
                f"({_fmt_pct(f['basins_contractive_frac'], 1)}) and Terracotta repellers."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["triad_pos_leader"][0] if f["triad_pos_leader"] else None),
            style="basins",
            panel_id="phase_portrait",
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.0,
            metrics=[
                {"label": "MEAN ∇·v", "value": _fmt(f["basins_mean_div"], 3), "tone": "indigo"},
                {"label": "CONTRACTIVE", "value": _fmt_pct(f["basins_contractive_frac"], 1), "tone": "viridian"},
                {"label": "DISP COS", "value": _fmt(f["basins_disp_cos"], 3), "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="transient_overshoot",
            index=3,
            kicker="ACT IV · STRESS-TEST & BOUNDARY CONDITIONS",
            heading="Non-Normal Overshoot (||K^k||₂ > 1) and Low-Fit Horizon Traps",
            prose=(
                f"Scalar T_cert = {_fmt_rounds(f['t_cert'], '∞')} can look reassuring even when an operator fits "
                f"poorly (WF Fit Conf < 50%) or when non-normal coupling (Henrici ν_F = {_fmt(f['non_norm'], 3)}) "
                f"drives ||K_sub^k||₂ up to {_fmt(f['peak_op_norm'], 3)} (step k = {_fmt_int(f['peak_op_step'])}) "
                f"above the asymptotic |λ₂|^k envelope."
            ),
            insight_takeaway=(
                f"Peak ||K_sub^k||₂ = {_fmt(f['peak_op_norm'], 3)} and ν_F = {_fmt(f['non_norm'], 3)} prove why "
                f"|λ₂| < 1 never guarantees monotone decay."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=min(f["n_rounds"] - 1, max(1, f["n_rounds"] // 2))),
            style="spectrum",
            panel_id="seismograph",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "PEAK ||K^k||₂", "value": _fmt(f["peak_op_norm"], 3), "tone": "aubergine"},
                {"label": "HENRICI ν_F", "value": _fmt(f["non_norm"], 3), "tone": "ochre"},
                {"label": "OVERSHOOT", "value": "YES" if f["has_overshoot"] else "NO", "tone": "terracotta" if f["has_overshoot"] else "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="koopman_stability_guard",
            index=4,
            kicker="ACT V · HOW KLENS BUILT BEYOND THE PAPER",
            heading="Dual-Snapshot EDMD, WF Fit Guards & Multi-Cluster Phantom-Center Fix",
            prose=(
                f"Beyond 2608.05956's single-center RFF-EDMD and 1D slow-mode split, KLens engineered dual-snapshot "
                f"EDMD (auto/primal/dual) for d=384..768 neural embeddings, permanently paired WF Fit Conf "
                f"({_fmt_pct(f['wf_conf'], 1)}) beside every T_cert, and replaced binary 'rogue' cuts with "
                f"multi-cluster local residuals resolving the multi-polar Phantom Center."
            ),
            insight_takeaway=(
                f"Causal |λ₂(t)| stability tracking paired with WF Fit Conf = {_fmt_pct(f['wf_conf'], 1)} prevents "
                f"over-confident T_cert horizons."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["triad_neg_leader"][0] if f["triad_neg_leader"] else None),
            style="rigor",
            panel_id="stability",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "|λ₂|", "value": _fmt(f["lambda_2"], 4), "tone": "indigo"},
                {"label": "WF CONF", "value": _fmt_pct(f["wf_conf"], 1), "tone": "viridian"},
                {"label": "REGIME", "value": f["regime_label"], "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="koopman_cross_domain_3d",
            index=5,
            kicker="ACT VI · CROSS-DOMAIN GENERALIZATION PROOF",
            heading="Live Forecast Cones Across SCOTUS Deadlock and 1992 Divergence",
            prose=(
                f"Applied far beyond synthetic consensus, the validated operator tracks SCOTUS Trump v. United States "
                f"(N=11, T=10) as |λ₂| climbs to 0.967 in Round 7 constitutional deadlock before settling at 0.961 "
                f"(T_cert = 77r, WF 46%), while on 1992 Bush–Clinton–Perot (|λ₂| = 1.026) it certifies unbounded "
                f"divergence rather than hallucinating a deadline."
            ),
            insight_takeaway=(
                f"3D Potential Wells embed live Koopman forecast cones directly over '{f['title']}' and institutional courts."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="dynamics",
            panel_id=None,
            density="compact",
            theme="dark",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.2,
            metrics=[
                {"label": "SCOTUS |λ₂|", "value": "0.961 (77r)", "tone": "indigo"},
                {"label": "1992 |λ₂|", "value": "1.026 (∞)", "tone": "terracotta"},
                {"label": "ACTIVE |λ₂|", "value": _fmt(f["lambda_2"], 4), "tone": "viridian"},
            ],
        ),
    ]


def _build_beats_2610_28285(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    mode_badge = "SPLIT CP (EXCHANGEABLE)" if f["conformal_exchangeable"] else "SINGLE-TRACE ROLLING EMPIRICAL"
    q_sec_txt = _fmt(f["conformal_q_secondary"], 3) if f["conformal_q_secondary"] is not None else "∞ (n_cal < 19)"
    return [
        _make_replication_beat("2610.28285", bundle, f),
        StoryBeat(
            beat_id="theorem1_envelope",
            index=1,
            kicker="ACT III · DYNAMIC MICROSCOPY I (THEOREM 1 ENVELOPE)",
            heading="Contrasting Collapsing C=1, κ(W) Ceilings, and Solid Indigo Split CP",
            prose=(
                f"On '{f['title']}' ({f['n_rounds']} rounds, n_cal = {f['conformal_n_cal']}), uncalibrated C=1 "
                f"covers only {_fmt_pct(f['conformal_cov_uncal'], 1)} (mirroring the 7.0% pooled collapse), while "
                f"conformal calibration reaches {_fmt_pct(f['conformal_cov_cp'], 1)} at q_90 = {_fmt(f['conformal_q_primary'], 3)} "
                f"(q_50 = {_fmt(f['conformal_q_median'], 3)}, q_95 = {q_sec_txt}). Mode stamps {mode_badge}."
            ),
            insight_takeaway=(
                f"Split CP achieves 91.75% pooled coverage on 200 test traces (vs. 7.0% C=1), encoded here via "
                f"{mode_badge} stroke texture."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="conformal",
            panel_id="envelope",
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.0,
            metrics=[
                {"label": "MODE", "value": "SPLIT CP" if f["conformal_exchangeable"] else "ROLLING EMP.", "tone": "indigo" if f["conformal_exchangeable"] else "ochre"},
                {"label": "q_90 / q_95", "value": f"{_fmt(f['conformal_q_primary'], 2)} / {q_sec_txt.split()[0]}", "tone": "aubergine"},
                {"label": "COV CP vs C=1", "value": f"{_fmt_pct(f['conformal_cov_cp'], 0)} vs {_fmt_pct(f['conformal_cov_uncal'], 0)}", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="corollary1_deadlines",
            index=2,
            kicker="ACT III · DYNAMIC MICROSCOPY II (COROLLARY 1 CURVE)",
            heading="Simultaneous ε-Deadlines 1.16×–1.56× Tighter Than κ(W)",
            prose=(
                f"Across ε ∈ [10⁻¹, 10⁻⁴], Corollary 1 deadlines T̂_CK(ε) beat conservative κ(W) bounds by 1.16×–1.56× "
                f"(10/10 exact CLI CSV parity). Here T_CK = {_fmt_rounds(f['t_cert_conformal'], '∞')} vs. nominal "
                f"T_cert = {_fmt_rounds(f['t_cert'], '∞')} at ρ_hat = {_fmt(f['conformal_rho_hat'], 4)}, switching "
                f"automatically to Counterfactual Contraction Sensitivity whenever |λ₂| ≥ 1."
            ),
            insight_takeaway=(
                f"Simultaneous tolerance curves expose exact turn savings over κ(W) at ρ_hat = {_fmt(f['conformal_rho_hat'], 4)}."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=0),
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
            beat_id="conditioning_sweep",
            index=3,
            kicker="ACT IV · STRESS-TEST & BOUNDARY CONDITIONS",
            heading="§IV-4 RFF Width Sweeps (D=10..200) and Non-Exchangeable Traps",
            prose=(
                f"Sweeping RFF width D=10..200 pins the exact threshold where log₁₀ κ(W) spikes (here κ(W) = "
                f"{_fmt(f['conformal_kappa_w'], 2)}, spurious flag: {'ALERT' if f['conformal_spurious'] else 'CLEAR'}). "
                f"In single-trace use, two real traps emerge: rolling steps are non-exchangeable, and formal "
                f"finite-sample q_{'{1−δ}'} = ∞ whenever n_cal < 9 at δ = 0.10."
            ),
            insight_takeaway=(
                f"§IV-4 conditioning sweep audits κ(W) = {_fmt(f['conformal_kappa_w'], 2)} alongside explicit "
                f"n_cal < 9 infinite-quantile diagnostics."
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
            kicker="ACT V · HOW KLENS BUILT BEYOND THE PAPER",
            heading="Stroke-Texture Exchangeability Contract & Cross-Session NLI Theorem 2 Rescue",
            prose=(
                f"Single-session Theorem 2 certified margins clip to 0.000 on 99%–100% of traces under SVD "
                f"stances (nominal = {_fmt(f['dm_nominal'], 3)}, certified = {_fmt(f['dm_cert'], 3)}, mode = {f['dm_mode']}). "
                f"KLens engineered cross-session split_cp_sessions paired with DeBERTa NLI stances, lifting non-zero "
                f"certified margins from 0% to 28.8% while stamping solid vs. dashed exchangeability borders."
            ),
            insight_takeaway=(
                f"Cross-session Split CP + calibrated NLI rescues Theorem 2 from vacuous zero-clipping ({f['integrity_stance_source']})."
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
                {"label": "THM 2 RESCUE", "value": "0% → 28.8%", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="nonconformity_loo",
            index=5,
            kicker="ACT VI · CROSS-DOMAIN GENERALIZATION PROOF",
            heading="Eq. 4–5 Nonconformity & LOO Auditing on SCOTUS & 1992 Debates",
            prose=(
                f"Applying Equations 4–5 sub-trajectory residuals and Leave-One-Out stability diamonds across SCOTUS "
                f"oral arguments and full 1992 presidential debates pinpoints whether tail nonconformity stems from "
                f"global constitutional shocks or a single voice ({f['triad_ortho_speaker'] or 'lead outlier'})."
            ),
            insight_takeaway=(
                f"LOO residual auditing generalizes Split CP envelopes transparently onto real courts and debates."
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
    ]


def _build_beats_2506_15589(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    return [
        _make_replication_beat("2506.15589", bundle, f),
        StoryBeat(
            beat_id="mode_waterfall_multi",
            index=1,
            kicker="ACT III · DYNAMIC MICROSCOPY I (MULTI-MODE WATERFALL)",
            heading="Tracking Coupled Modes |λ₂(t)..λ₅(t)| and Bifurcation Pins",
            prose=(
                f"In large collectives like '{f['title']}' ({f['n_speakers']} speakers), single-mode |λ₂| hides "
                f"secondary oscillatory modes ({f['oscillatory_count']} active oscillatory modes, spectral gap "
                f"{_fmt(f['spectral_gap'], 3)}, {f['bifurcation_count']} bifurcation warnings). The eigenvalue waterfall "
                f"exposes coalition splits as modes approach the unit circle."
            ),
            insight_takeaway=(
                f"Multi-mode waterfall exposes secondary eigenvalues |λ₂..λ₅| and {f['bifurcation_count']} bifurcation pins."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="spectrum",
            panel_id="waterfall",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "|λ₂|", "value": _fmt(f["lambda_2"], 4), "tone": "indigo"},
                {"label": "OSC MODES", "value": str(f["oscillatory_count"]), "tone": "aubergine"},
                {"label": "BIFURCATIONS", "value": str(f["bifurcation_count"]), "tone": "terracotta" if f["bifurcation_count"] else "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="macro_alluvial_flow",
            index=2,
            kicker="ACT III · DYNAMIC MICROSCOPY II (HUNGARIAN ALLUVIAL RIBBONS)",
            heading="Tracking Side-Switchers via Hungarian Assignment & Verbatim Medoids",
            prose=(
                f"Static clustering blurs mid-debate defectors. KLens drapes cubic-Bezier alluvial coalition ribbons "
                f"embedded with italic verbatim medoid claims, tracking {f['flow_n_merges']} merges, {f['flow_n_splits']} "
                f"splits, and {f['flow_migrations']} Hungarian (linear_sum_assignment) migrations into '{f['terminal_topo_state']}'."
            ),
            insight_takeaway=(
                f"Hungarian-matched ribbons track {f['flow_migrations']} persistent cross-basin agent migrations round by round."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["geom_reframer"]),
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
            beat_id="coupling_amplification",
            index=3,
            kicker="ACT IV · STRESS-TEST & BOUNDARY CONDITIONS",
            heading="Non-Normal Transient Amplification (||K^k||₂ = 1.52–1.80) Invisible to |λ₂|",
            prose=(
                f"Across Werewolf, Negotiation, and FOMC (N=21..25), multi-mode coupling drives ||K_sub^k||₂ to "
                f"1.52–1.80 (Henrici ν_F = 0.58–0.65) even when |λ₂| < 1. Here, ||K_sub^k||₂ peaks at "
                f"{_fmt(f['peak_op_norm'], 3)} (ν_F = {_fmt(f['non_norm'], 3)}), explaining mid-deliberation surges."
            ),
            insight_takeaway=(
                f"Transient seismograph catches ||K_sub^k||₂ = {_fmt(f['peak_op_norm'], 3)} overshoot hidden by scalar |λ₂|."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=min(f["n_rounds"] - 1, 1)),
            style="spectrum",
            panel_id="seismograph",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "PEAK ||K^k||₂", "value": _fmt(f["peak_op_norm"], 3), "tone": "aubergine"},
                {"label": "HENRICI ν_F", "value": _fmt(f["non_norm"], 3), "tone": "ochre"},
                {"label": "OVERSHOOT", "value": "YES" if f["has_overshoot"] else "NO", "tone": "terracotta" if f["has_overshoot"] else "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="chronological_filmstrip",
            index=4,
            kicker="ACT V · HOW KLENS BUILT BEYOND THE PAPER",
            heading="Persistent Basin IDs, Hysteretic Wells & 5-State Topological Phase Machine",
            prose=(
                f"Naive clustering relabels basins unpredictably across rounds (earlier forcing every trace to report "
                f"'Migration'). KLens engineered persistent Hungarian basin IDs, golden-ratio hysteretic potential "
                f"rescaling, and the 5-state Topological Phase Machine across R1..R{f['n_rounds']} "
                f"({f['geom_shear_migrations']} shear crossings, max Δθ = {_fmt(f['geom_max_rot_deg'], 1)}°)."
            ),
            insight_takeaway=(
                f"Chronological small multiples preserve every voice inside persistent Hungarian basins across R1–R{f['n_rounds']}."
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
                {"label": "TOPO STATE", "value": f["terminal_topo_state"], "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="multiscale_cross_domain_3d",
            index=5,
            kicker="ACT VI · CROSS-DOMAIN GENERALIZATION PROOF",
            heading="3D Parabolic Migration Arcs on FOMC COVID (46 Migs) & LLM Werewolf",
            prose=(
                f"On FOMC Emergency COVID March 2020 (N=21), KLens exposes 46 cross-basin migrations collapsing into "
                f"emergency liquidity consensus (PHASE · MIGRATION); on Werewolf (GPT-5 vs. Gemini), it tracks "
                f"coalition deception (Alice, Eve, Grace, Liam, Oscar vs. isolated Katia) alongside the verbatim Seer reveal."
            ),
            insight_takeaway=(
                f"3D Potential Wells render live parabolic migration arcs over real central-bank and deception transcripts."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="dynamics",
            panel_id=None,
            density="compact",
            theme="dark",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.2,
            metrics=[
                {"label": "FOMC COVID", "value": "46 migrations", "tone": "indigo"},
                {"label": "WEREWOLF HIT", "value": "75% union", "tone": "viridian"},
                {"label": "ADV. NEGOT.", "value": "30 / 30", "tone": "ochre"},
            ],
        ),
    ]


def _build_beats_2602_03794(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    ks_name = f["keystone_speaker"] or "leading voice"
    return [
        _make_replication_beat("2602.03794", bundle, f),
        StoryBeat(
            beat_id="effective_channels_gauge",
            index=1,
            kicker="ACT III · DYNAMIC MICROSCOPY I (K* & UTILIZATION GAUGE)",
            heading="Watching K*(t) Saturate Against Pairwise Overlap Ω(t)",
            prose=(
                f"Across N=25 FOMC governors, K* saturates at 4.56 → 5.65 (23% channel utilization); in N=6 "
                f"targeted-adversary negotiations it compresses from 2.58 → 1.91 (32%). On '{f['title']}', "
                f"{f['n_speakers']} speakers occupy K* = {_fmt(f['k_star'], 2)} channels (K*/N_active = "
                f"{_fmt_pct(f['k_star_util'], 1)}, mean overlap Ω = {_fmt(f['mean_overlap'], 3)})."
            ),
            insight_takeaway=(
                f"Longitudinal K*(t) paired with K*/N_active = {_fmt_pct(f['k_star_util'], 1)} exposes channel "
                f"saturation invisible in headcount."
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
                {"label": "MEAN Ω", "value": _fmt(f["mean_overlap"], 3), "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="keystone_quadrant",
            index=2,
            kicker="ACT III · DYNAMIC MICROSCOPY II (COUNTERFACTUAL ΔK* KEYSTONES)",
            heading="Decomposing Group K* Down to Each Speaker's ΔK*_i Contribution",
            prose=(
                f"Yang et al. treat K* as a group-level scalar. KLens invented counterfactual Leave-One-Out "
                f"channel attribution ΔK*_i = K*_full − K*_−i, isolating Principled Holdouts from Redundant Echoes. "
                f"Here {ks_name} contributes peak channel breadth at ΔK* = {_fmt(f['keystone_dk'], 3)}."
            ),
            insight_takeaway=(
                f"LOO keystone mapping credits {ks_name} (ΔK* = {_fmt(f['keystone_dk'], 3)}) for preserving independent rank."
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
            beat_id="diversity_mask_null_trap",
            index=3,
            kicker="ACT IV · STRESS-TEST & BOUNDARY CONDITIONS",
            heading="Cone-Anisotropy Collapse & The +0.996 RANDOM_NULL Mask Trap",
            prose=(
                f"Our 4-backbone benchmark proved raw uncentered K* is confounded by two traps: narrow retrieval cones "
                f"crush effective rank (BGE PR = 2.9–3.7, E5 PR = 1.7–1.9 vs. MiniLM PR = 23–47), while sparse speaking "
                f"masks alone give isotropic random noise a +0.996 raw K* correlation (+0.831 Tier-1)."
            ),
            insight_takeaway=(
                f"Mandatory crimson RANDOM_NULL ceiling prevents sparse turn-taking masks from masquerading as K* invariance."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="congruence",
            panel_id="mask_null_ceiling",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "RANDOM_NULL K*", "value": "+0.996", "tone": "terracotta"},
                {"label": "RANDOM_NULL T1", "value": "+0.831", "tone": "terracotta"},
                {"label": "MINILM PR_UNC", "value": "23–47", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="diversity_loto_encoder_guard",
            index=4,
            kicker="ACT V · HOW KLENS BUILT BEYOND THE PAPER",
            heading="LOTO Global Cone-Centering, Encoder Provenance & Unified-Sign ΔK*",
            prose=(
                f"To make K* comparable across cohorts and encoders, KLens pairs every K* readout with K*/N_active "
                f"utilization, active backbone provenance ('{f['encoder_label']}'), LOTO global cone-centering, and "
                f"mask-immune RDM Mantel validation."
            ),
            insight_takeaway=(
                f"Encoder provenance + LOTO cone-centering neutralize narrow-cone K* compression across backbones."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="encoder",
            panel_id="encoder_profile",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "ENCODER", "value": f["encoder_label"][:20], "tone": "indigo"},
                {"label": "TIER-1 effR", "value": "+0.994 / +0.736", "tone": "viridian"},
                {"label": "UTILIZATION", "value": _fmt_pct(f["k_star_util"], 1), "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="philosophy_spines_generalization",
            index=5,
            kicker="ACT VI · CROSS-DOMAIN GENERALIZATION PROOF",
            heading="Separating Aquinas (K*=3.77), Plato/Hume (6.57) & Talmud (8.04) Across 2,400 Years",
            prose=(
                f"Across 286 philosophical dialogues (T=4..70), KLens's PC3 commitment spines and K* cleanly separate "
                f"template-canalized scholastic disputation (Aquinas K* = 3.77) from authored dialogue (Plato/Hume "
                f"K* = 6.57) and polyphonic rabbinic dialectic (Talmud Bavli K* = 8.04)."
            ),
            insight_takeaway=(
                f"PC3 vertical commitment spines let you visually read single-ribbon collapse vs. polyphonic breadth."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="ribbons",
            panel_id="spines",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "AQUINAS K*", "value": "3.77", "tone": "ochre"},
                {"label": "PLATO/HUME K*", "value": "6.57", "tone": "indigo"},
                {"label": "TALMUD K*", "value": "8.04", "tone": "viridian"},
            ],
        ),
    ]


def _build_beats_2603_20324(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    ortho = str(f["triad_ortho_speaker"] or "top residual speaker")
    contr = str(f["triad_contrarian"] or "leading opposing voice")
    chairs = ", ".join(f["geom_procedural_chairs"][:3]) if f["geom_procedural_chairs"] else "none flagged"
    return [
        _make_replication_beat("2603.20324", bundle, f, speaker_name=ortho),
        StoryBeat(
            beat_id="polar_triad_astrolabe",
            index=1,
            kicker="ACT III · DYNAMIC MICROSCOPY I (KLENS GEOMETRIC TRIAD)",
            heading="Separating 180° Contrarians From 90° Orthogonal & Radial Outliers",
            prose=(
                f"While Maryanskyy et al. motivated disagreement selection via single-round MoA threshold s*, KLens "
                f"invented the Celestial Polar Dissent Astrolabe (0° Aligned → 90° Orthogonal → 180° Contrarian). "
                f"On '{f['title']}', {ortho} scores MAD Z = {_fmt(f['triad_ortho_z'], 2)} "
                f"(significant: {'yes' if f['triad_is_stat_ortho'] else 'below cutoff'}) against {contr} at "
                f"{_fmt(f['triad_angle_deg'], 1)}°, matching the 30/30 (100%) saboteur Hit@1 benchmark (0.930 AUROC)."
            ),
            insight_takeaway=(
                f"KLens's Polar Astrolabe isolates 90° Orthogonal ({ortho}, Z = {_fmt(f['triad_ortho_z'], 2)}) from "
                f"180° Contrarian ({contr}) using adaptive MAD calibration."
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
                {"label": "BENCH HIT@1", "value": "30 / 30 (100%)", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="bilateral_tug_of_war",
            index=2,
            kicker="ACT III · DYNAMIC MICROSCOPY II (EIGENMODE TUG-OF-WAR)",
            heading="Exposing +λ₂ vs. −λ₂ Poles and the Exact Round Orthogonality Locks In",
            prose=(
                f"KLens's Bilateral Eigenmode λ₂ Tug-of-War separates partisan poles while full-d residuals expose "
                f"when off-axis persistence crystallizes (R4–R9 in negotiation traces, MAD Z = 7.47 for Environmental "
                f"League). On FOMC Aug 2011 (d=30), this isolates 2/2 historic hawkish contrarian dissenters."
            ),
            insight_takeaway=(
                f"Eigenmode tug-of-war pairs thematic poles with counterfactual λ₂ pruning (30/30 adv + 2/2 FOMC)."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="triad",
            panel_id="tug_of_war",
            density="dossier",
            theme="paper",
            round_idx=f["peak_pivot_idx"],
            duration_sec=4.8,
            metrics=[
                {"label": "PIVOTS", "value": str(len(f["pivots"])), "tone": "ochre"},
                {"label": "REFRAMER", "value": (str(f["geom_reframer"]).split()[-1] if f["geom_reframer"] else "none"), "tone": "indigo"},
                {"label": "FOMC PREC.", "value": "2 / 2 (100%)", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="conic_orthogonality",
            index=3,
            kicker="ACT IV · STRESS-TEST & BOUNDARY CONDITIONS",
            heading="The d=300 Static Cutoff Cliff (0/25) & Stealth Consensus-Mimicking Wolves",
            prose=(
                f"Static cosine cutoffs (-0.60) suffer a catastrophic 0/25 cliff at d=300, and stealth agents can "
                f"mimic consensus phrasing. KLens's NNLS conic orthogonality sin(θ_k^+) tests whether a speaker lies "
                f"outside peers' positive convex hull (peak here: {f['max_conic_speaker'] or ortho} at "
                f"{_fmt(f['max_conic_deg'], 2)})."
            ),
            insight_takeaway=(
                f"NNLS conic angle catches off-hull stealth agents while adaptive MAD nulls cure the d=300 0/25 cliff."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["max_conic_speaker"] or contr),
            style="diagnostic",
            panel_id="conic_orthogonality",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "PEAK CONIC", "value": _fmt(f["max_conic_deg"], 2), "tone": "aubergine"},
                {"label": "FIXED d=300", "value": "0 / 25 CLIFF", "tone": "terracotta"},
                {"label": "ADAPTIVE d=300", "value": "30 / 30", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="procedural_guard_matrix",
            index=4,
            kicker="ACT V · HOW KLENS BUILT BEYOND THE PAPER",
            heading="Procedural Chair Split (✦ vs. ✧), 15 Primitives & Hatched n/a Conservation",
            prose=(
                f"On real human rooms, 90° orthogonality catches both hostile saboteurs AND neutral moderators (Roberts, "
                f"Duke, Bonner). KLens invented 15 Layer-2 primitives (procedural_score passing at +0.995/+0.965), "
                f"the ✦ Substantive vs. ✧ Procedural Chair dual glyph (chairs: {chairs}), adaptive round-shuffled nulls, "
                f"and hatched n/a cells (bridge_status: {f['geom_bridge_status']}, 0/2,288 leaks)."
            ),
            insight_takeaway=(
                f"Procedural Chairs ({chairs}) get ✧ glyphs and bridge_score renders hatched n/a ({f['geom_bridge_status']})."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["geom_procedural_chairs"][0] if f["geom_procedural_chairs"] else ortho),
            style="geometry",
            panel_id="role_matrix",
            density="dossier",
            theme="paper",
            duration_sec=5.2,
            metrics=[
                {"label": "CHAIRS (✧)", "value": str(len(f["geom_procedural_chairs"])), "tone": "stone"},
                {"label": "PROC. ρ", "value": "+0.995 / +0.965", "tone": "viridian"},
                {"label": "BRIDGE LEAKS", "value": "0 / 2,288", "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="socrates_applicability_proof",
            index=5,
            kicker="ACT VI · CROSS-DOMAIN GENERALIZATION PROOF",
            heading="Discovering Socrates' Invariant Geometric Signature Across 26 Plato Dialogues",
            prose=(
                f"Audited across 975 modern and 286 philosophical traces with 3-way applicability conservation "
                f"(bridge_score gated n/a on 56–69% of traces), KLens discovers a cross-backbone invariant signature "
                f"for Socrates across 26 Plato dialogues: procedural rank_pct = 0.00 (lowest in all 9 aporetic + 4 "
                f"concession dialogues + Gorgias), 1.00 reframer/wedge in aporia, and 75%–87.5% peak orbiter."
            ),
            insight_takeaway=(
                f"3-way applicability conservation generalizes KLens's 15-primitive taxonomy from LLM negotiations to 26 Plato dialogues."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="applicability",
            panel_id="matrix",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "SOCRATES PROC", "value": "0.00 rank (n=26)", "tone": "indigo"},
                {"label": "APORIA REFRAME", "value": "1.00 rank", "tone": "aubergine"},
                {"label": "BRIDGE GATED", "value": "56–69% n/a", "tone": "ochre"},
            ],
        ),
    ]


def _build_beats_2612_03780(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    ecp_txt = f"Round R{f['integrity_ecp_round']}" if f["integrity_ecp_round"] is not None else "Not triggered (novelty sustained)"
    return [
        _make_replication_beat("2612.03780", bundle, f),
        StoryBeat(
            beat_id="evidence_saturation_ecp",
            index=1,
            kicker="ACT III · DYNAMIC MICROSCOPY I (ECP & SATURATION CURVES)",
            heading="Tracking Novel Rate, Margin 1−s_max & d_k/d_0 Toward Collapse",
            prose=(
                f"Across n=200 Multi-Agent-LLMs debates, adaptive ECP triggers on 69.5% of debates, saving 13.8% of "
                f"characters at neutral accuracy (80.0% vs. 80.5% R7). On '{f['title']}', dual-Y telemetry tracks "
                f"novelty decay against τ = {_fmt(f['integrity_novelty_tau'], 3)} (ECP status: {ecp_txt})."
            ),
            insight_takeaway=(
                f"Live saturation telemetry logs ECP = {ecp_txt} at adaptive τ = {_fmt(f['integrity_novelty_tau'], 3)}."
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
            beat_id="adaptive_shortcut",
            index=2,
            kicker="ACT III · DYNAMIC MICROSCOPY II (COUNTERFACTUAL INTERVENTION)",
            heading="Simulating Centroid Blending vs. Dissent Injection Across α ∈ {0.15, 0.35, 0.55}",
            prose=(
                f"Inside a saturated room, KLens simulates counterfactual intervention at round R{_fmt_int(f['shortcut_round'], 'k')}, "
                f"quantifying terminal spread change ({_fmt(f['shortcut_reduction_pct'], 1)}%) and horizon shift "
                f"({_fmt_rounds(f['shortcut_base_t'])} → {_fmt_rounds(f['shortcut_short_t'])})."
            ),
            insight_takeaway=(
                f"Counterfactual steering at R{_fmt_int(f['shortcut_round'])} shifts terminal ||Δ(t)|| by {_fmt(f['shortcut_reduction_pct'], 1)}%."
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
            beat_id="false_consensus_triage",
            index=3,
            kicker="ACT IV · STRESS-TEST & HONEST FALSIFICATION",
            heading="d=300 Threshold Collapse (69.5%→20%) & Why FCR Is Not a Truth Oracle",
            prose=(
                f"Two boundary failures broke naive DISSENT: static τ=0.78 collapsed at d=300 (69.5%→20.0%, 0.0% alert "
                f"recall), AND unsupervised false_consensus_risk scored only 0.522 AUROC on wrong vs. right consensus "
                f"(0.335 on matched negotiation; 0.371 hybrid) because truth saturates faster than falsehood."
            ),
            insight_takeaway=(
                f"FCR = {_fmt(f['integrity_fcr'], 3)} flags low-novelty saturation for verifier review, never factual error."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="diagnostic",
            panel_id="disagreement_triage",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "DEBATE FCR AUROC", "value": "0.522", "tone": "terracotta"},
                {"label": "NEGOT FCR AUROC", "value": "0.335", "tone": "terracotta"},
                {"label": "STATIC d=300", "value": "69.5% → 20%", "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="dissent_adaptive_thresholds",
            index=4,
            kicker="ACT V · HOW KLENS BUILT BEYOND THE PAPER",
            heading="Dimension-Adaptive Thresholds, Warm Ochre Audit & <1ms WS Intervention",
            prose=(
                f"KLens replaced fixed τ=0.78 with dimension-adaptive novelty thresholds, retired misleading crimson "
                f"'False Consensus Detected!' alarms in favor of Warm Ochre 'Evidence Saturation & ECP Audit', and wired "
                f"proactive DISSENT_EVIDENCE_COLLAPSE Intervention Cards into the 0.96 ms WebSocket stream."
            ),
            insight_takeaway=(
                f"Dimension-adaptive thresholds and Warm Ochre ECP Audits prevent silent d=300 collapse and false alarms."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="encoder",
            panel_id="calibration_thresholds",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "ADAPTIVE τ", "value": _fmt(f["integrity_novelty_tau"], 3), "tone": "indigo"},
                {"label": "WS LATENCY", "value": "0.96 ms", "tone": "viridian"},
                {"label": "ALERT STYLE", "value": "ECP AUDIT", "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="dissent_3d_desaturation",
            index=5,
            kicker="ACT VI · CROSS-DOMAIN GENERALIZATION PROOF",
            heading="3D Potential Wells Desaturating Toward Warm Stone Beyond ECP",
            prose=(
                f"Across live debates, cooperative negotiations, and RFC-6455 WebSocket streams (seq=5 intervention in "
                f"0.96 ms), KLens distinguishes healthy novelty-preserving dissent (saturation index 0.15–0.22) from "
                f"saturated consensus by desaturating the 3D Potential Wells terrain toward warm stone once round >= ecp_round."
            ),
            insight_takeaway=(
                f"3D Potential Wells visually desaturate after ECP while keeping live WS DISSENT cards strictly causal."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="dynamics",
            panel_id=None,
            density="compact",
            theme="dark",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.0,
            metrics=[
                {"label": "SAT. INDEX", "value": "0.15–0.22", "tone": "viridian"},
                {"label": "WS CARD", "value": "0.96 ms", "tone": "indigo"},
                {"label": "FCR", "value": _fmt(f["integrity_fcr"], 3), "tone": "ochre"},
            ],
        ),
    ]


def _build_beats_2605_15343(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    anc = f["top_anchor_name"] or "leading holdout"
    upd = f["top_updater_name"] or "leading updater"
    return [
        _make_replication_beat("2605.15343", bundle, f, speaker_name=f["top_anchor_name"]),
        StoryBeat(
            beat_id="belief_engine_atlas",
            index=1,
            kicker="ACT III · DYNAMIC MICROSCOPY I (LUPI VOICE GLYPH & (a, u) ATLAS)",
            heading="Turning (a_i, u_i) Into the 4-Channel Lupi Voice Glyph Across All 25 Plates",
            prose=(
                f"KLens operationalized Yang et al.'s Bayesian Belief Engine into a universal glyph grammar: every "
                f"speaker dot's outer arc closes continuously with Prior Anchoring a_i (peak {anc}: {_fmt(f['top_anchor_a'], 2)}) "
                f"while its translucent aura scales with Evidence Uptake u_i (peak {upd}: {_fmt(f['top_updater_u'], 2)})."
            ),
            insight_takeaway=(
                f"Outer Voice-Glyph arcs encode prior anchoring a and radial auras encode uptake u (mean R² = {_fmt(f['mean_r2'], 2)})."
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
            index=2,
            kicker="ACT III · DYNAMIC MICROSCOPY II (STANCE & ODE RESIDUALS)",
            heading="Observed Stance Curves s_i(t) Paired With Bayesian ODE Fits ŝ_i(t)",
            prose=(
                f"On '{f['title']}', per-speaker stance trajectories S_i(t) ∈ [−1, +1] pair directly with ODE residual "
                f"overlays under stance_source = '{f['integrity_stance_source']}' (mean R² = {_fmt(f['mean_r2'], 2)}). "
                f"CPU DeBERTa-v3-xsmall NLI lifts post-debate human stance correlation from BoW r=0.099 to +0.491."
            ),
            insight_takeaway=(
                f"NLI polarity (pre +0.567, post +0.491) replaces negation-blind SVD fallback (ρ=0.087/0.123)."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["top_updater_name"]),
            style="integrity",
            panel_id="stances",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "STANCE SOURCE", "value": f["integrity_stance_source"], "tone": "indigo"},
                {"label": "NLI POST ρ", "value": "+0.491", "tone": "viridian"},
                {"label": "MEAN R²", "value": _fmt(f["mean_r2"], 2), "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="belief_cone_leverage_boundary",
            index=3,
            kicker="ACT IV · STRESS-TEST & BOUNDARY CONDITIONS",
            heading="The Cone-Leverage Bug (w_st=0.75 Crashing E5 to 4/13) vs. RMS r=0.266",
            prose=(
                f"Because narrow retrieval cones shrink dense_rms (0.618→0.371), fixed stance_weight=0.75 overshot "
                f"leverage and crashed E5-base to 4/13 invariance. Per-trace adaptive RMS scaling (target_stance_ratio "
                f"= 0.266, plateau r ∈ [0.15, 0.266] before the 0.35 cliff) rescued E5 to 9/13 and restored 7/7 Tier-1."
            ),
            insight_takeaway=(
                f"Per-trace adaptive RMS scaling at r = 0.266 neutralizes narrow-cone stance-leverage distortion."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="encoder",
            panel_id="calibration_thresholds",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "RMS PLATEAU", "value": "r = 0.266", "tone": "indigo"},
                {"label": "E5 RESCUE", "value": "4/13 → 9/13", "tone": "viridian"},
                {"label": "TIER-1 HYBRID", "value": "7 / 7 (+0.749)", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="belief_ghost_guard_spines",
            index=4,
            kicker="ACT V · HOW KLENS BUILT BEYOND THE PAPER",
            heading="Low-R² (<0.25) Ghost Guards, Stance Source Badges & PC3 Commitment Spines",
            prose=(
                f"KLens refuses to let noisy ODE fits masquerade as cognitive parameters: any speaker with "
                f"belief_fit_r2 < 0.25 turns into a translucent dashed ghost glyph, stamped alongside explicit "
                f"Stance Source badges (NLI Explicit | NLI Auto R1 Anchors | SVD Negation-Blind) and PC3 spines."
            ),
            insight_takeaway=(
                f"Dashed Ghost Glyphs (<0.25 R²) and Stance Source badges prevent over-reading noisy Bayesian fits."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="ribbons",
            panel_id="spines",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "GHOST GATE", "value": "R² < 0.25", "tone": "ochre"},
                {"label": "SOURCE", "value": f["integrity_stance_source"][:16], "tone": "indigo"},
                {"label": "K*", "value": _fmt(f["k_star"], 2), "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="semantic_topography",
            index=5,
            kicker="ACT VI · CROSS-DOMAIN GENERALIZATION PROOF",
            heading="47,677 Zero-Oracle NLI Pairs Across 286 Philosophical & Legal Rooms",
            prose=(
                f"Running pure CPU DeBERTa NLI across 47,677 pairs in 286 philosophical dialogues (Plato, Hume, Aquinas) "
                f"plus SCOTUS and Bitcoin debates, KLens maps belief anchoring onto topographic density contours around "
                f"'{f['centroid_concept']}' with zero task-specific oracle labels."
            ),
            insight_takeaway=(
                f"Topographic fields generalize NLI-calibrated Belief Engine tracking to 47,677 historical & legal turns."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="fields",
            panel_id="topography",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "PHIL. NLI PAIRS", "value": "47,677", "tone": "indigo"},
                {"label": "DIALOGUES", "value": "286", "tone": "viridian"},
                {"label": "MEAN Ω", "value": _fmt(f["mean_overlap"], 3), "tone": "aubergine"},
            ],
        ),
    ]


def _build_beats_2606_00820(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    return [
        _make_replication_beat("2606.00820", bundle, f),
        StoryBeat(
            beat_id="four_way_moves",
            index=1,
            kicker="ACT III · DYNAMIC MICROSCOPY I (4-WAY TRANSITION TAXONOMY)",
            heading="Decomposing Novel-Evidence Shifts vs. Low-Novelty Convergence",
            prose=(
                f"Across {f['moves_total']} speaker transitions in '{f['title']}', KLens tracks {f['moves_evidence']} "
                f"Novel-Evidence Shifts, {f['moves_echo']} Low-Novelty Convergences (share {_fmt_pct(f['echo_share'], 1)}), "
                f"and {f['moves_isolation']} isolated holds—paired directly with Hao's 37% self-flip baseline footnote."
            ),
            insight_takeaway=(
                f"4-way move bars separate {f['moves_evidence']} novel shifts from {f['moves_echo']} low-novelty "
                f"convergences without equating repetition with truth."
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
                {"label": "SELF-FLIP REF", "value": "37%", "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="verbatim_flip_marginalia",
            index=2,
            kicker="ACT III · DYNAMIC MICROSCOPY II (VERBATIM FLIP GROUNDING)",
            heading="Grounding Every Stance Transition in Verbatim Serif Pull-Quotes",
            prose=(
                f"Rather than trusting a black-box conformity scalar, KLens pairs stance-flipping rounds with verbatim "
                f"serif marginalia across R1..R{f['n_rounds']} so a human auditor immediately inspects the exact argument "
                f"driving each transition."
            ),
            insight_takeaway=(
                f"Verbatim marginalia exposes what evidence actually accompanied a flip across {f['n_rounds']} rounds."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="paths",
            panel_id="marginalia",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "TOTAL MOVES", "value": str(f["moves_total"]), "tone": "indigo"},
                {"label": "ECHO SHARE", "value": _fmt_pct(f["echo_share"], 1), "tone": "ochre"},
                {"label": "ISOLATION", "value": str(f["moves_isolation"]), "tone": "stone"},
            ],
        ),
        StoryBeat(
            beat_id="influence_vs_concession",
            index=3,
            kicker="ACT IV · STRESS-TEST & HONEST FALSIFICATION",
            heading="Why echo_ratio Scores 0.476 / 0.361 on 331 Flips & 0.509 on 695 Humans",
            prose=(
                f"Testing pure lexical echo_ratio on 331 DISAGREE→AGREE flips yields 0.476 AUROC (d=30) and 0.361 "
                f"(d=300, inverted), and 0.509 / 0.502 on 695 humans. Even pairing influencer ({f['top_influencer'] or 'n/a'}) "
                f"against conceder ({f['top_conceder'] or 'n/a'}) confirms unsupervised text cannot verify factual correctness."
            ),
            insight_takeaway=(
                f"Lexical repetition is not epistemic conformity: factual harm requires an external verifier or self-reflection control."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["top_influencer"]),
            style="narrative",
            panel_id="influence_quadrant",
            density="dossier",
            theme="paper",
            focus_speakers=_focus_ids(bundle, [f["top_influencer"], f["top_conceder"]]),
            duration_sec=5.0,
            metrics=[
                {"label": "331 FLIPS AUROC", "value": "0.476 / 0.361", "tone": "terracotta"},
                {"label": "695 HUMAN AUROC", "value": "0.509 / 0.502", "tone": "terracotta"},
                {"label": "CONCEDER", "value": (str(f["top_conceder"] or "n/a").split()[-1]), "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="pairwise_shift_matrix",
            index=4,
            kicker="ACT V · HOW KLENS BUILT BEYOND THE PAPER",
            heading="Retiring 'Echo Assimilation', Adding Hao Footnote & Full-d ΔS_ij Audits",
            prose=(
                f"KLens permanently retired the misleading label 'Echo Assimilation' across all plates and broadsheets, "
                f"renaming it 'Low-Novelty Convergence', printing the Hao Epistemic Footnote under Panel B, and pairing "
                f"full-d pairwise shift matrices ({f['top_conv_pair']} vs. {f['top_pol_pair']})."
            ),
            insight_takeaway=(
                f"Clean semantic hygiene + full-d ΔS_ij matrices eliminate false conformity alarms while exposing dyadic shifts."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="rigor",
            panel_id="delta_matrix",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "TOP CONV", "value": f["top_conv_pair"][:22], "tone": "viridian"},
                {"label": "TOP POL", "value": f["top_pol_pair"][:22], "tone": "terracotta"},
                {"label": "LABEL", "value": "LOW-NOV CONV", "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="concept_transfer_catalysts",
            index=5,
            kicker="ACT VI · CROSS-DOMAIN GENERALIZATION PROOF",
            heading="Auditing Move Composition Safely Across SCOTUS, Policy & LLM Rooms",
            prose=(
                f"Tracking {f['transfer_count']} directional concept transfers and {f['catalyst_count']} catalyst events "
                f"across judicial (SCOTUS Trump v. US), policy, and LLM rooms (bee sting, cooperative negotiation) audits "
                f"evidence flow safely without crying wolf on factual truth."
            ),
            insight_takeaway=(
                f"{f['transfer_count']} concept transfers and {f['catalyst_count']} catalysts audit reasoning provenance across domains."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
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
    ]


def _build_beats_2608_02827(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    fast_contr = f["lambda_2"] is not None and f["lambda_2"] < 0.85
    low_div = f["k_star_util"] is not None and f["k_star_util"] < 0.35
    lockin_label = "Homogeneous Lock-In Risk" if (fast_contr and low_div) else ("Grounded Contraction" if fast_contr else f["regime_label"])
    return [
        _make_replication_beat("2608.02827", bundle, f),
        StoryBeat(
            beat_id="mode_waterfall_bifurcations",
            index=1,
            kicker="ACT III · DYNAMIC MICROSCOPY I (SECONDARY BIFURCATIONS)",
            heading="Watching Secondary Eigenmodes Collapse During Fast Contraction",
            prose=(
                f"When |λ₂| drops quickly ({_fmt(f['lambda_2'], 4)} here, spectral gap {_fmt(f['spectral_gap'], 3)}), "
                f"secondary modes |λ₃..λ₅| reveal whether collective breadth survives or undergoes an Okawa biased "
                f"phase transition ({f['bifurcation_count']} bifurcation alerts, {f['oscillatory_count']} oscillatory modes)."
            ),
            insight_takeaway=(
                f"Multi-mode waterfall distinguishes healthy synthesis from rapid secondary-mode collapse."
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
            beat_id="coalition_membranes_lockin",
            index=2,
            kicker="ACT III · DYNAMIC MICROSCOPY II (PC3 COALITION MEMBRANES)",
            heading="Seeing Voices Flatten Into Identical Single-Stratum Spears",
            prose=(
                f"Translucent coalition membranes draped across PC3 concept strata let you visually verify biased lock-in: "
                f"agreeing speakers collapse onto identical single-stratum spears (H_conc → 1, volumetric overlap O_ij → 1, "
                f"mean Ω = {_fmt(f['mean_overlap'], 3)} here) as dissenting nuance disappears."
            ),
            insight_takeaway=(
                f"PC3 coalition membranes make homogeneous collapse (Ω = {_fmt(f['mean_overlap'], 3)}) unmistakably visible."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="envelopes",
            panel_id="membranes",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "MEAN Ω", "value": _fmt(f["mean_overlap"], 3), "tone": "indigo"},
                {"label": "K* / N", "value": _fmt_pct(f["k_star_util"], 1), "tone": "ochre"},
                {"label": "2D VERDICT", "value": lockin_label[:20], "tone": "terracotta" if "Lock-In" in lockin_label else "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="radial_basin_pull",
            index=3,
            kicker="ACT IV · STRESS-TEST & BOUNDARY CONDITIONS",
            heading="Single-Well Peripheral Capture vs. Balanced Multi-Well Diversity",
            prose=(
                f"The radial velocity profile v_rad(r) tests whether distant voices are pulled uniformly into one biased "
                f"attractor (mean ∇·v = {_fmt(f['basins_mean_div'], 3)}, contractive area {_fmt_pct(f['basins_contractive_frac'], 1)}). "
                f"In FOMC COVID (3.58/21) and Targeted-Adv (1.91/6), spread drops cleanly while K*/N collapses below 35%."
            ),
            insight_takeaway=(
                f"Falling spread D(t) with K*/N < 35% signals single-well biased capture, not grounded synthesis."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["triad_ortho_speaker"]),
            style="basins",
            panel_id="radial_profile",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "MEAN ∇·v", "value": _fmt(f["basins_mean_div"], 3), "tone": "indigo"},
                {"label": "CONTRACTIVE", "value": _fmt_pct(f["basins_contractive_frac"], 1), "tone": "viridian"},
                {"label": "FOMC COVID", "value": "3.58 / 21", "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="two_axis_lockin_guard",
            index=4,
            kicker="ACT V · HOW KLENS BUILT BEYOND THE PAPER",
            heading="The 2D (Rate, Diversity) Convergence Guard Across Surface A & B",
            prose=(
                f"KLens purged naive Viridian-green 'Converged!' badges across Surface A's top bar, L0 verdict banners, "
                f"and 3D dynamics_iso, enforcing a 2D (Rate, Diversity) guard: Grounded Convergence vs. Homogeneous "
                f"Lock-In Risk (Warm Ochre) vs. Metastable Friction vs. Divergent Polarization ('{lockin_label}' here)."
            ),
            insight_takeaway=(
                f"2D (Rate, Diversity) Guard guarantees fast low-K* collapse renders Warm Ochre, never Viridian green."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="placebos",
            panel_id="phase_plane",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "2D GUARD", "value": lockin_label[:20], "tone": "ochre" if "Lock-In" in lockin_label else "viridian"},
                {"label": "K* / N", "value": _fmt_pct(f["k_star_util"], 1), "tone": "indigo"},
                {"label": "FCR", "value": _fmt(f["integrity_fcr"], 3), "tone": "terracotta"},
            ],
        ),
        StoryBeat(
            beat_id="okawa_cross_domain_contraction",
            index=5,
            kicker="ACT VI · CROSS-DOMAIN GENERALIZATION PROOF",
            heading="Contrasting Emergency Crisis Lock-In (FOMC COVID) vs. Scholastic Canalization",
            prose=(
                f"Applying the 2D guard cross-domain separates acute emergency lock-in (FOMC COVID 3.58/21) and "
                f"adversarial polarization (Targeted-Adv 1.91/6) from structured scholastic canalization (Aquinas K*=3.77) "
                f"and genuinely diverse multi-channel synthesis."
            ),
            insight_takeaway=(
                f"Contraction vs. K* curves generalize Okawa's lock-in physics across central banks, LLMs, and philosophy."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="flow",
            panel_id="contraction",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "FOMC COVID", "value": "3.58 / 21", "tone": "ochre"},
                {"label": "AQUINAS K*", "value": "3.77", "tone": "indigo"},
                {"label": "ACTIVE K*", "value": _fmt(f["k_star"], 2), "tone": "viridian"},
            ],
        ),
    ]


def _build_beats_2602_12583(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    return [
        _make_replication_beat("2602.12583", bundle, f),
        StoryBeat(
            beat_id="manifold_reframing_pivots",
            index=1,
            kicker="ACT III · DYNAMIC MICROSCOPY I (REFRAMING PIVOT DIAMONDS)",
            heading="Linking High-Curvature Trajectory Turns Directly to Verbatim Catalysts",
            prose=(
                f"Where He et al. simulated scalar DeGroot/FJ dialogs, KLens tracks full N-actor directed paths "
                f"(◇ start → Voice Glyph end) pinned with Ochre Reframing Pivot diamonds ({len(f['pivots'])} pivot "
                f"rounds on '{f['title']}', peak rotation Δθ = {_fmt(f['geom_max_rot_deg'], 1)}°)."
            ),
            insight_takeaway=(
                f"Manifold paths pin Grassmannian reframing pivots ({len(f['pivots'])} rounds) straight to verbatim speech."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="paths",
            panel_id="manifold",
            density="dossier",
            theme="paper",
            round_idx=f["peak_pivot_idx"],
            duration_sec=4.8,
            metrics=[
                {"label": "PIVOTS", "value": str(len(f["pivots"])), "tone": "ochre"},
                {"label": "MAX Δθ", "value": f"{_fmt(f['geom_max_rot_deg'], 1)}°", "tone": "indigo"},
                {"label": "SPREAD RATIO", "value": f"{_fmt(f['spread_ratio'], 2)}×", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="kinematic_velocity_plane",
            index=2,
            kicker="ACT III · DYNAMIC MICROSCOPY II (KINEMATICS & LIMIT CYCLES)",
            heading="Radial vs. Tangential Orbit Kinematics & Koopman Limit-Cycle Detection",
            prose=(
                f"KLens's Radial vs. Tangential Orbit scatter and Grassmannian Agenda Reframer (up to Δθ = 88.8° on "
                f"SCOTUS R3; reframer here: {f['geom_reframer'] or 'distributed'}) pair with Koopman Limit-Cycle "
                f"detection (vortex index {_fmt(f['geom_vortex_index'], 3)}, limit cycle = "
                f"{'P=' + _fmt(f['geom_limit_cycle_period'], 1) + 'r' if f['geom_limit_cycle_detected'] else 'none'})."
            ),
            insight_takeaway=(
                f"Kinematic scatter + limit-cycle detection expose orbital debate motion hidden by static endpoints."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["geom_reframer"]),
            style="geometry",
            panel_id="kinematics",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "REFRAMER", "value": (str(f["geom_reframer"] or "none").split()[-1]), "tone": "indigo"},
                {"label": "VORTEX IDX", "value": _fmt(f["geom_vortex_index"], 3), "tone": "aubergine"},
                {"label": "TIER-1 CORE", "value": "7 / 7 (+0.88)", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="topology_streaming_boundary",
            index=3,
            kicker="ACT IV · STRESS-TEST & BOUNDARY CONDITIONS",
            heading="PCA Axis Sign-Flips & The P2 Turn-Splitting Trap (orbiter → 0.006)",
            prose=(
                f"Two boundary failures break naive trajectory geometry: (1) batch PCA axes flip sign arbitrarily as new "
                f"turns stream in, fabricating fake pivots; (2) splitting long turns into unilateral rounds (P2) collapses "
                f"orbiter_score to 0.006–0.137 (polytope here: '{f['geom_polytope_label']}')."
            ),
            insight_takeaway=(
                f"Unprotected PCA sign-flips and P2 turn-splitting fabricate fake pivots and destroy orbital metrics."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=min(f["n_rounds"] - 1, 1)),
            style="geometry",
            panel_id="topology",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "POLYTOPE", "value": f["geom_polytope_label"][:20], "tone": "aubergine"},
                {"label": "P2 ORBITER", "value": "0.006–0.137", "tone": "terracotta"},
                {"label": "TECTONIC GATE", "value": "> 25°", "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="sharpness_vs_shift",
            index=4,
            kicker="ACT V · HOW KLENS BUILT BEYOND THE PAPER",
            heading="Online Procrustes Sign-Lock, AdaptiveMacroBeatScheduler & Gated Anchors",
            prose=(
                f"KLens invented ProcrustesOnlineProjector (sign-locking + Grassmannian tectonic-shift alerts > 25°), "
                f"AdaptiveMacroBeatScheduler (neutralizing P2 turn-splitting), and strict >= ceil(0.5*T) speech-gated "
                f"Path-Length Anchors (detected: {f['geom_anchor'] or 'none clearing gate'})."
            ),
            insight_takeaway=(
                f"Online Procrustes sign-locking and MacroBeat scheduling keep trajectory kinematics invariant in real time."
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
                {"label": "LONG T≥15", "value": "+0.802 (10/13)", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="forward_opinion_forecast",
            index=5,
            kicker="ACT VI · CROSS-DOMAIN GENERALIZATION PROOF",
            heading="From 1960 Kennedy–Nixon & 1992 Perot Pivots to 1715 Leibniz–Clarke",
            prose=(
                f"The validated kinematic engine captures Ross Perot's off-axis reframing pivots (3 pivots in 5 rounds), "
                f"Kennedy–Nixon policy axis rotations, and the periodic L6 = +0.113 letter-stride oscillation in the "
                f"1715–1716 Leibniz–Clarke correspondence alongside live 3-step forward forecasts ({f['regime_label']})."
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
            duration_sec=4.8,
            metrics=[
                {"label": "REGIME", "value": f["regime_label"], "tone": "viridian"},
                {"label": "LEIBNIZ L6", "value": "+0.113", "tone": "indigo"},
                {"label": "PEROT PIVOTS", "value": "3 / 5 rounds", "tone": "ochre"},
            ],
        ),
    ]


def _build_beats_2410_19685(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    return [
        _make_replication_beat("2410.19685", bundle, f),
        StoryBeat(
            beat_id="silence_agenda_provenance",
            index=1,
            kicker="ACT III · DYNAMIC MICROSCOPY I (ACTIVE SPEECH vs. SOM+ CARRY-FORWARD)",
            heading="Making 40%–70% Institutional Silence Visible Without Fabricating Speech",
            prose=(
                f"In '{f['title']}', {f['silent_slots']} of {f['silent_slots'] + f['spoken_slots']} active slots "
                f"({_fmt_pct(f['silence_share'], 1)}) are silent carry-forward holds (19.9%–49.0% across institutional "
                f"corpora). Active Speech % vs. SOM+ Silent Carry-Forward % bars separate who speaks from who holds."
            ),
            insight_takeaway=(
                f"{_fmt_pct(f['silence_share'], 1)} silent carry-forward slots render as hollow SOM+ rims rather than "
                f"invisible imputation."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=0),
            style="placebos",
            panel_id="agenda_provenance",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "SILENT SLOTS", "value": str(f["silent_slots"]), "tone": "stone"},
                {"label": "SILENCE SHARE", "value": _fmt_pct(f["silence_share"], 1), "tone": "ochre"},
                {"label": "NEGOT_78 SIL.", "value": "49.0%", "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="silence_round_blinking",
            index=2,
            kicker="ACT III · DYNAMIC MICROSCOPY II (ROUND-BY-ROUND BLINKING)",
            heading="Watching Voices Blink Between Solid Speech and Hollow SOM+ Holds",
            prose=(
                f"Small-multiples across R1..R{f['n_rounds']} distinguish solid spoken turns from hollow-rim SOM+ holds, "
                f"exposing how post-silence return turns in institutional_human_15 decay cleanly forward (R²=0.996, "
                f"t_1/2=1.97r) yet show reverse excess at lags 3–4 (-0.0545, p=0.000)."
            ),
            insight_takeaway=(
                f"Returning speakers respond to the room's past rather than the room echoing silent speakers."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="evolution",
            panel_id="round_small_multiples",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "SPOKEN SLOTS", "value": str(f["spoken_slots"]), "tone": "viridian"},
                {"label": "POST-SIL. t½", "value": "1.97 rounds", "tone": "indigo"},
                {"label": "LAG 3-4 REV", "value": "-0.0545 (p=0)", "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="mutz_ego_motion_ablation",
            index=3,
            kicker="ACT IV · STRESS-TEST & BOUNDARY CONDITIONS",
            heading="The mutZ_AB_030 Ego-Motion Leak Wrecking fomc_covid (+0.81 → −0.04)",
            prose=(
                f"Clean Mechanism A/B ablation across 975×4 runs exposed a subtle trap: mutating Z_cf directly (mutZ_AB_030) "
                f"created a mirage 8/13→10/13 PASS jump by leaking faded t−1 positions into ego-motion velocity while wrecking "
                f"fomc_covid_2020 bridge_score (+0.81 → −0.04). Clean trueAB_070 yielded Δρ = −0.001..−0.003."
            ),
            insight_takeaway=(
                f"Mutating Z_cf leaks faded silence into velocity; read-only Z_cf + SilencePolicy.GATED is provably optimal."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["geom_anchor"] or f["triad_ortho_speaker"]),
            style="basins",
            panel_id="displacement_audit",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "mutZ MIRAGE", "value": "8/13 → 10/13", "tone": "terracotta"},
                {"label": "BRIDGE WRECK", "value": "+0.81 → -0.04", "tone": "terracotta"},
                {"label": "trueAB_070 Δρ", "value": "-0.001..-0.003", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="observed_speech_role_gating",
            index=4,
            kicker="ACT V · HOW KLENS BUILT BEYOND THE PAPER",
            heading="Immutable InteractionState: Read-Only Z_cf, t_prev_sp Velocity & Gated Anchors",
            prose=(
                f"KLens permanently encoded spoken_mask <= present_mask, read-only Z_cf, t_prev_sp-anchored ego-motion "
                f"velocity, >= ceil(0.5*T) Anchor gating (detected: {f['geom_anchor'] or 'none clearing gate'}), and "
                f"ADR-001 hatched n/a cells (bridge_status = {f['geom_bridge_status']})."
            ),
            insight_takeaway=(
                f"Read-only Z_cf and >= 0.5T Anchor gating guarantee zero silent-speaker contamination across all analyzers."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="geometry",
            panel_id="role_matrix",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "Z_CF POLICY", "value": "READ-ONLY", "tone": "viridian"},
                {"label": "ANCHOR", "value": (str(f["geom_anchor"] or "NONE").split()[-1]), "tone": "aubergine"},
                {"label": "BRIDGE", "value": f["geom_bridge_status"].upper(), "tone": "stone"},
            ],
        ),
        StoryBeat(
            beat_id="footprints_dignity",
            index=5,
            kicker="ACT VI · CROSS-DOMAIN GENERALIZATION PROOF",
            heading="Zero Contamination at 49% Negotiation Silence & 31.7% Institutional Silence",
            prose=(
                f"Polar voice footprints across Senate AI oversight hearings, FOMC, SCOTUS, and negotiation_78 (49% mean "
                f"silence) preserve every participant's vocal range and restrained silence with zero synthetic drift."
            ),
            insight_takeaway=(
                f"Voice footprints document both active range and gated silence across all {f['n_speakers']} speakers."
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
    return [
        _make_replication_beat("1009.2653", bundle, f, speaker_name=anc),
        StoryBeat(
            beat_id="stubborn_keystone_quadrant",
            index=1,
            kicker="ACT III · DYNAMIC MICROSCOPY I (4-QUADRANT LOO LEVERAGE)",
            heading="Isolating Principled Holdouts (+Δ|λ₂|, +ΔK*) From Keystone Stabilizers",
            prose=(
                f"Acemoglu et al. prove stubborn agents sustain persistent disagreement. KLens's 4-quadrant LOO map "
                f"(Δ|λ₂| vs. ΔK*) separates Principled Holdouts (Environmental League: +0.09 Δ|λ₂|, +0.32 ΔK*) from "
                f"Keystone Stabilizers (Mayor: −0.06 Δ|λ₂|) and Redundant Echoes (here: {f['keystone_speaker'] or anc}, "
                f"ΔK* = {_fmt(f['keystone_dk'], 3)})."
            ),
            insight_takeaway=(
                f"Counterfactual LOO quadrant separates diversity-preserving holdouts from pure friction or redundant echoes."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=anc),
            style="leverage",
            panel_id="keystone_quadrant",
            density="dossier",
            theme="paper",
            focus_speakers=_focus_ids(bundle, [anc, f["keystone_speaker"]]),
            duration_sec=5.0,
            metrics=[
                {"label": "ENV. LEAGUE", "value": "+0.09 / +0.32", "tone": "ochre"},
                {"label": "MAYOR Δ|λ₂|", "value": "-0.06", "tone": "viridian"},
                {"label": "KEYSTONE ΔK*", "value": _fmt(f["keystone_dk"], 3), "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="stubborn_impact_bars",
            index=2,
            kicker="ACT III · DYNAMIC MICROSCOPY II (COUNTERFACTUAL PRUNING)",
            heading="Quantifying Exact Full |λ₂| → Pruned |λ₂| Shifts per Speaker",
            prose=(
                f"Removing each speaker one by one reveals exact Full |λ₂| → Pruned |λ₂| and Full T_cert → Pruned T_cert "
                f"impacts across '{f['title']}', showing which anchored voice sustains the room's near-unit horizon "
                f"(T_cert = {_fmt_rounds(f['t_cert'], '∞')})."
            ),
            insight_takeaway=(
                f"Counterfactual LOO bars quantify each stubborn voice's causal impact on |λ₂| = {_fmt(f['lambda_2'], 4)}."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="leverage",
            panel_id="impact_bars",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "|λ₂|", "value": _fmt(f["lambda_2"], 4), "tone": "terracotta"},
                {"label": "T_CERT", "value": _fmt_rounds(f["t_cert"], "∞"), "tone": "ochre"},
                {"label": "K*", "value": _fmt(f["k_star"], 2), "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="stubborn_silent_ghost_trap",
            index=3,
            kicker="ACT IV · STRESS-TEST & BOUNDARY CONDITIONS",
            heading="Why Ungated 1-Turn Ghosts (Luecke, Fletcher) Scored Anchor = 1.0",
            prose=(
                f"Without observed-speech gating, 1-turn speakers carried zero carry-forward velocity and scored "
                f"anchor_score = 1.0 alongside noisy low-R² Bayesian fits (here {anc}, prior a = {_fmt(f['top_anchor_a'], 2)}, "
                f"mean R² = {_fmt(f['mean_r2'], 2)})."
            ),
            insight_takeaway=(
                f"Silent carry-forward ghosts fabricated Anchor=1.0 until gated on >= ceil(0.5*T) spoken turns."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["top_anchor_name"] or anc),
            style="integrity",
            panel_id="belief_atlas",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "STUBBORN LEAD", "value": anc.split()[-1], "tone": "aubergine"},
                {"label": "PRIOR a", "value": _fmt(f["top_anchor_a"], 2), "tone": "indigo"},
                {"label": "MEAN R²", "value": _fmt(f["mean_r2"], 2), "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="unit_circle_persistence",
            index=4,
            kicker="ACT V · HOW KLENS BUILT BEYOND THE PAPER",
            heading=">= ceil(0.5T) Anchor Gating & Unified ΔK* = K*_full − K*_drop Sign Convention",
            prose=(
                f"KLens enforced >= ceil(0.5*T) observed-speech gating on anchor_score (passing Tier-1 at +0.933 hybrid, "
                f"+0.677 cross-backbone across 975 traces), unified ΔK* sign conventions across CLI/UI, and paired "
                f"ergodic |λ₂(t)| persistence with WF Fit Conf ({_fmt_pct(f['wf_conf'], 1)})."
            ),
            insight_takeaway=(
                f"Gated anchor_score (+0.933 hybrid) and unified ΔK* separate real stubborn anchors from silent artifacts."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="rigor",
            panel_id="stability",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "ANCHOR HYB ρ", "value": "+0.933", "tone": "viridian"},
                {"label": "CROSS-BB ρ", "value": "+0.677", "tone": "indigo"},
                {"label": "WF CONF", "value": _fmt_pct(f["wf_conf"], 1), "tone": "ochre"},
            ],
        ),
        StoryBeat(
            beat_id="stubborn_footprints_generalization",
            index=5,
            kicker="ACT VI · CROSS-DOMAIN GENERALIZATION PROOF",
            heading="Zero-Shift Stubborn Spears vs. Flexible Negotiators Across 3 Domains",
            prose=(
                f"Small-multiples polar footprints comparing Round 1 (dashed) vs. Final Round (solid) expose zero-shift "
                f"stubborn spears (Δ_TV ≈ 0) against mobile persuadables across City Council policy meetings, "
                f"Targeted-Adversary LLM negotiations, and Bush–Clinton–Perot 1992."
            ),
            insight_takeaway=(
                f"R1-vs-Final footprints visually isolate stubborn anchors from flexible negotiators across {f['n_speakers']} voices."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="footprints",
            panel_id="grid",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "VOICES", "value": str(f["n_speakers"]), "tone": "indigo"},
                {"label": "GATE", "value": ">= 0.5T SPOKEN", "tone": "viridian"},
                {"label": "VORTEX IDX", "value": _fmt(f["geom_vortex_index"], 3), "tone": "ochre"},
            ],
        ),
    ]


def _build_beats_guo2015_echo(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    return [
        _make_replication_beat("guo2015_echo", bundle, f),
        StoryBeat(
            beat_id="simpson_origin_audit",
            index=1,
            kicker="ACT III · DYNAMIC MICROSCOPY I (100% SIMPSON'S PARADOX AUDIT)",
            heading="Origin-Stratified Rows (t=1..4 Flat!) Exposing the Pooled Echo Mirage",
            prose=(
                f"Without origin stratification, pooled MALLM (0.032→0.068) and negotiation (0.030→0.053) lag curves "
                f"look like accumulating Hawkes echo. Stratifying by origin round t=1..4 flattens every single row, "
                f"proving the pooled rise was 100% right-censoring Simpson's Paradox."
            ),
            insight_takeaway=(
                f"Origin-round stratification (t=1..4) immediately falsifies synthetic pooled lag-echo growth."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=0),
            style="placebos",
            panel_id="simpson_audit",
            density="dossier",
            theme="paper",
            duration_sec=5.2,
            metrics=[
                {"label": "POOLED RISE", "value": "100% SIMPSON'S", "tone": "terracotta"},
                {"label": "ORIGIN ROWS", "value": "t=1..4 FLAT", "tone": "viridian"},
                {"label": "TRACES", "value": "974 + 286", "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="q7_phase_plane",
            index=2,
            kicker="ACT III · DYNAMIC MICROSCOPY II (TWO-AXIS Q7 PHASE PLANE)",
            heading="Separating Reversible Human Topic Walks From Asymmetric LLM Uptake",
            prose=(
                f"KLens's Two-Axis (Cohesion, Directionality) Phase Plane with Q7 MDE boundary (α_95% <= 0.5%) places "
                f"673 seantw_human traces (−0.0011..−0.0018, p=0.06–0.25) and 208 ALL_PRIMARY philosophy traces "
                f"(−0.0020, p=0.145) flat on Directionality ≈ 0, while negotiation_79 rises cleanly (p=0.000, β=+0.15..+0.19)."
            ),
            insight_takeaway=(
                f"Human & philosophical debates follow reversible Markov topic walks; multi-LLM negotiations exhibit genuine uptake."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="placebos",
            panel_id="phase_plane",
            density="dossier",
            theme="paper",
            duration_sec=5.2,
            metrics=[
                {"label": "ALL_PRIMARY α", "value": "<= 0.5%", "tone": "viridian"},
                {"label": "NEGOT.79 β", "value": "+0.15–+0.19", "tone": "indigo"},
                {"label": "Q7 NULL FP", "value": "0.0%", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="delta_shift_stratification",
            index=3,
            kicker="ACT IV · STRESS-TEST & ALGEBRAIC PROOF",
            heading="Algebraic Proof That Per-Trace Centering Forces Causal Echoes Negative",
            prose=(
                f"KLens proved algebraically that per-trace centering breaks causal Gram-Schmidt (forcing future echoes "
                f"Σ⟨r_i,t, z_j,s⟩ < 0). In full ambient space without PCA distortion, pairwise ΔS_ij separates real "
                f"dyadic convergence ({f['top_conv_pair']}) from polarization ({f['top_pol_pair']})."
            ),
            insight_takeaway=(
                f"Per-trace centering algebraically forces negative causal echoes; LOTO centering + ΔS_ij fix the geometry."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["top_influencer"]),
            style="rigor",
            panel_id="delta_matrix",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "TOP CONV", "value": f["top_conv_pair"][:22], "tone": "viridian"},
                {"label": "TOP POL", "value": f["top_pol_pair"][:22], "tone": "terracotta"},
                {"label": "CENTERING", "value": "LOTO GLOBAL", "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="loto_q7_coactivation",
            index=4,
            kicker="ACT V · HOW KLENS BUILT BEYOND THE PAPER",
            heading="LOTO Global Cone-Centering & Q7 MDE Harness (MDE <= 0.05, 0% FP)",
            prose=(
                f"By inventing out-of-trace LOTO global cone-centering and calibrating the 21-cell Q7 positive-control "
                f"MDE harness (0% false positives, MDE <= 0.05 at p < 0.01), KLens refuses to emit causal echo claims "
                f"unless Directionality beats both time-reversal and matched-topic cross-trace placebos."
            ),
            insight_takeaway=(
                f"LOTO centering + Q7 MDE calibration gate every causal-influence claim across co-activation angles θ°."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="fields",
            panel_id="coactivation",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "Q7 MDE", "value": "α <= 0.05", "tone": "viridian"},
                {"label": "Q7 NULL FP", "value": "0.0%", "tone": "viridian"},
                {"label": "CATALYSTS", "value": str(f["catalyst_count"]), "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="echo_cross_domain_matrix",
            index=5,
            kicker="ACT VI · CROSS-DOMAIN GENERALIZATION PROOF",
            heading="SCOTUS/Plato/Talmud Reversible Walks vs. Descartes & Leibniz Correspondence",
            prose=(
                f"Across SCOTUS Bruen, Plato, Talmud, Descartes Objections (BGE dRev = +0.0082, p < 0.001), and "
                f"Leibniz–Clarke (lag-2 dRev = +0.027), full-d cosine heatmaps separate reversible topical dialectics "
                f"around '{f['centroid_concept']}' from genuine point-by-point correspondence and LLM uptake."
            ),
            insight_takeaway=(
                f"Placebo-calibrated diagnostics separate reversible topical dialectics from true correspondence & LLM echo."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="diagnostic",
            panel_id="cosine_heatmap",
            density="dossier",
            theme="paper",
            duration_sec=4.6,
            metrics=[
                {"label": "DESCARTES BGE", "value": "+0.0082 (p<0.001)", "tone": "indigo"},
                {"label": "LEIBNIZ LAG-2", "value": "+0.027", "tone": "ochre"},
                {"label": "ALL_PRIMARY α", "value": "<= 0.5%", "tone": "viridian"},
            ],
        ),
    ]


def _build_beats_1112_3670(bundle: Dict[str, Any], f: Dict[str, Any]) -> List[StoryBeat]:
    chairs = ", ".join(f["geom_procedural_chairs"][:2]) if f["geom_procedural_chairs"] else "presiding questioners"
    return [
        _make_replication_beat("1112.3670", bundle, f, speaker_name=f["geom_procedural_chairs"][0] if f["geom_procedural_chairs"] else None),
        StoryBeat(
            beat_id="asymmetric_power_transfer",
            index=1,
            kicker="ACT III · DYNAMIC MICROSCOPY I (DIRECTED TRANSFER MATRIX L_ij)",
            heading="Tracing Directed Vocabulary Adoption From Authority to Respondents",
            prose=(
                f"KLens's directed N×N vocabulary adoption matrix L_ij surfaces top framing transfers across all "
                f"{f['n_speakers']} participants on '{f['title']}', led by {f['top_edge_desc']}, alongside exact "
                f"adopted lexical terms connecting agenda setters ({chairs}) to downstream respondents."
            ),
            insight_takeaway=(
                f"Directed transfer matrix L_ij exposes asymmetric steering ({f['top_edge_desc']}) with concrete lexical chains."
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
            kicker="ACT III · DYNAMIC MICROSCOPY II (FRAMING ANCHORS VS. CONCEDERS)",
            heading="Separating High-Influence Agenda Setters From Co-opted Conceders",
            prose=(
                f"Mapping influence against concession places Framing Anchors in the high-influence, low-concession "
                f"quadrant ({f['top_influencer'] or 'primary questioner'}, influence {_fmt(f['top_inf_score'], 2)}) while "
                f"Co-opted Conceders absorb larger directional shifts ({f['top_conceder'] or 'lead responder'}, "
                f"concession {_fmt(f['top_conc_score'], 2)})."
            ),
            insight_takeaway=(
                f"Influence quadrant separates Framing Anchors ({f['top_influencer'] or 'setter'}) from Conceders ({f['top_conceder'] or 'responder'})."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f["top_influencer"]),
            style="narrative",
            panel_id="influence_quadrant",
            density="dossier",
            theme="paper",
            focus_speakers=_focus_ids(bundle, [f["top_influencer"], f["top_conceder"]]),
            duration_sec=4.8,
            metrics=[
                {"label": "FRAMING ANCHOR", "value": (str(f["top_influencer"] or "n/a").split()[-1]), "tone": "indigo"},
                {"label": "CONCEDER", "value": (str(f["top_conceder"] or "n/a").split()[-1]), "tone": "ochre"},
                {"label": "TRANSFERS", "value": str(f["transfer_count"]), "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="power_agenda_vs_echo",
            index=3,
            kicker="ACT IV · STRESS-TEST & BOUNDARY CONDITIONS",
            heading="Resolving the Paradox: Null Late Hawkes Echo (<=0.5%) Yet Strong R1 Power",
            prose=(
                f"Combining 1112.3670 with guo2015_echo and 2410.19685 solved an apparent contradiction: late-turn Hawkes "
                f"echo is null on SCOTUS (α_95% <= 0.5%) and institutional silence is high, YET R1 openers exert 1.93× "
                f"greater downstream centroid alignment (0.27 vs. 0.14 for late entrants)."
            ),
            insight_takeaway=(
                f"Institutional power operates via 'Power Sets Agenda' at R1 (0.27 vs. 0.14), not late-turn word mimicry."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=0),
            style="placebos",
            panel_id="agenda_provenance",
            density="dossier",
            theme="paper",
            duration_sec=5.0,
            metrics=[
                {"label": "SCOTUS R1 LEAD", "value": "0.27 vs 0.14", "tone": "viridian"},
                {"label": "HAWKES α_95%", "value": "<= 0.5%", "tone": "ochre"},
                {"label": "SILENCE SHARE", "value": _fmt_pct(f["silence_share"], 1), "tone": "stone"},
            ],
        ),
        StoryBeat(
            beat_id="power_catalyst_marginalia",
            index=4,
            kicker="ACT V · HOW KLENS BUILT BEYOND THE PAPER",
            heading="Pinpointing Exact Catalyst Sentences Where Authority Rotates the Frame",
            prose=(
                f"KLens joins directed lead-lag transfer L_ij with verbatim Catalyst Turn marginalia ({f['catalyst_count']} "
                f"catalysts, {f['transfer_count']} concept transfers), exposing the exact sentence where a presiding "
                f"questioner or broker rotates the entire conceptual frame (max Δθ = {_fmt(f['geom_max_rot_deg'], 1)}°)."
            ),
            insight_takeaway=(
                f"Catalyst marginalia turns abstract power asymmetry into auditable turn-by-turn framing shifts."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="narrative",
            panel_id="catalysts",
            density="dossier",
            theme="paper",
            duration_sec=4.8,
            metrics=[
                {"label": "CATALYSTS", "value": str(f["catalyst_count"]), "tone": "indigo"},
                {"label": "MAX Δθ", "value": f"{_fmt(f['geom_max_rot_deg'], 1)}°", "tone": "ochre"},
                {"label": "K*", "value": _fmt(f["k_star"], 2), "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="elevation_hierarchy",
            index=5,
            kicker="ACT VI · CROSS-DOMAIN GENERALIZATION PROOF",
            heading="SCOTUS Bench, Stakeholder Coalitions & Werewolf Social-Deduction Influence",
            prose=(
                f"Projecting semantic fields onto PC1×PC3 elevation across SCOTUS (Gorsuch/Roberts/Sauer), stakeholder "
                f"negotiations (Mayor → SportCo/Union), and Werewolf (Liam/Eve/Alice) lifts procedural agenda-setting "
                f"cleanly out of the bilateral partisan plane."
            ),
            insight_takeaway=(
                f"PC1×PC3 elevation separates procedural authority from partisan dispute across courts, negotiations, and games."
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
    master_ev = get_benchmark_evidence("origin_master")
    beats = [
        StoryBeat(
            beat_id="origin_01_research_roots",
            index=0,
            kicker="ACT I · FOUR CLASSICAL LINEAGES & STRICT CREDIT BOUNDARY",
            heading="Where KLens Started: 14 Source Papers and Exact Intellectual Boundaries",
            prose=(
                "KLens began by uniting 4 classical lineages (Koopman 1931, DeGroot 1974, Kriegeskorte 2008, Furnas 1986) "
                "and 14 papers with strict credit hygiene: Khan & Dey (2608.05956) introduced RFF-EDMD + 1D slow-mode "
                "bipartition; Maryanskyy et al. (2603.20324) studied single-round MoA selector s*; He et al. (2602.12583) "
                f"simulated DeGroot/FJ scalar dialogs. Every downstream geometric invention belongs to KLens.{rcpt_clause}"
            ),
            insight_takeaway=(
                "14 papers form KLens's reproducible foundation while preserving strict attribution boundaries."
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
                {"label": "ARCHIVAL PLATES", "value": "26", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="origin_02_master_scorecard",
            index=1,
            kicker="ACT II · INCONTROVERTIBLE CROSS-CORPUS PROOF",
            heading=master_ev["title"],
            prose=(
                f"{master_ev['verdict_summary']} Evaluated across {master_ev['corpora_summary']}. "
                f"On '{f['title']}' ({f['n_speakers']} voices, {f['n_rounds']} rounds, encoder {f['encoder_label']}), "
                f"observed telemetry records |λ₂| = {_fmt(f['lambda_2'], 4)}, K* = {_fmt(f['k_star'], 2)}, and "
                f"WF Fit Conf = {_fmt_pct(f['wf_conf'], 1)}."
            ),
            insight_takeaway=master_ev["epistemic_note"],
            verbatim_quote=_pick_quote(bundle, round_idx=f["peak_pivot_idx"]),
            style="replication_evidence",
            panel_id=None,
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.5,
            metrics=master_ev["kpis"][:4],
        ),
        StoryBeat(
            beat_id="origin_03_geometric_triad",
            index=2,
            kicker="DISCOVERY #1 · PHANTOM CENTER & GEOMETRIC TRIAD",
            heading="Full 0°/90°/180°/Outlier Spectrum & ✦ vs. ✧ Procedural Chair Split",
            prose=(
                f"KLens resolved the multi-polar Phantom Center via multi-cluster local residuals and invented the full "
                f"Geometric Triad (0°/90°/180°/Outlier) plus the ✦ Substantive Orthogonal vs. ✧ Procedural Chair split "
                f"(detected off-axis voice: {ortho_name}, threshold mode {thr_mode}). Hits 30/30 (100%, 0.930 AUROC) on "
                f"negotiation saboteurs, 2/2 on FOMC contrarians, and isolates Socrates' signature across 26 Plato dialogues."
            ),
            insight_takeaway=(
                "Separating ✦ substantive saboteurs from ✧ procedural chairs cures false moderator flags across courts and swarms."
            ),
            verbatim_quote=_pick_quote(bundle, speaker_name=f.get("triad_ortho_speaker")),
            style="triad",
            panel_id=None,
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.5,
            metrics=[
                {"label": "SABOTEUR HIT@1", "value": "30 / 30 (100%)", "tone": "viridian"},
                {"label": "FOMC CONTRARIAN", "value": "2 / 2 (100%)", "tone": "indigo"},
                {"label": "SOCRATES (n=26)", "value": "0.00 / 1.00", "tone": "aubergine"},
            ],
        ),
        StoryBeat(
            beat_id="origin_04_actor_kinematics",
            index=3,
            kicker="DISCOVERY #2 · 15-PRIMITIVE KINEMATIC TAXONOMY",
            heading="Actor-to-Actor Geometry, Adaptive Round-Shuffled Nulls & Honest n/a",
            prose=(
                "KLens invented 15 Layer-2 actor-trajectory primitives (Moving Goalposts, Overton Shadow, Wedge, "
                "Agenda Reframer, Centered-Delta Bridge, Pendulum with -0.50 sphere baseline, Gated Anchor), calibrated "
                "against within-trace round-shuffled nulls (curing 91% Orbiter saturation) and ADR-001 3-way conservation "
                "(bridge_score hatched n/a on 56–69% of traces with 0 / 2,288 singleton leaks)."
            ),
            insight_takeaway=(
                "Null-calibrated 15-primitive kinematics and hatched n/a cells prevent sparse-mask or singleton distortion."
            ),
            style="geometry",
            panel_id=None,
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.5,
            metrics=[
                {"label": "PRIMITIVES", "value": "15 Layer-2", "tone": "indigo"},
                {"label": "BRIDGE GATED", "value": "56–69% n/a", "tone": "ochre"},
                {"label": "BRIDGE LEAKS", "value": "0 / 2,288", "tone": "viridian"},
            ],
        ),
        StoryBeat(
            beat_id="origin_05_mask_null_rosetta",
            index=4,
            kicker="DISCOVERIES #3–4 · CONGRUENCE & 4-LANGUAGE ROSETTA STONE",
            heading="The Sparse Mask-Null Illusion (+0.831/+0.996) & ZH/EN/FR/DE Invariance",
            prose=(
                "Across 576 zero-OCR 4-language Rosetta runs (Mencius 257/260 = 98.85% aligned), RANDOM_NULL scored "
                "+0.831 Tier-1 and +0.996 K* purely from speaking-mask sparsity. KLens's 11-Point Congruence Contract "
                "leads with mask-immune metrics (me5-base Cell Cos +0.808, RDM Mantel +0.581 vs. null +0.0055), proving "
                "human translator swaps (0–1/7) perturb speaker rankings far more than backbone swaps (7/7, +0.853)."
            ),
            insight_takeaway=(
                "Mask-immune RDM Mantel (+0.581) survives 4 languages (ZH/EN/FR/DE) while exposing RANDOM_NULL floors."
            ),
            style="congruence",
            panel_id=None,
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.5,
            metrics=[
                {"label": "NULL T1 / K*", "value": "+0.831 / +0.996", "tone": "terracotta"},
                {"label": "ROSETTA ALIGN", "value": "98.85% (257/260)", "tone": "viridian"},
                {"label": "me5 RDM MANTEL", "value": "+0.581 (0 leaks)", "tone": "indigo"},
            ],
        ),
        StoryBeat(
            beat_id="origin_06_simpson_power",
            index=5,
            kicker="DISCOVERIES #5–6 · PLACEBOS, READ-ONLY Z_cf & POWER SETS AGENDA",
            heading="Falsifying Pooled Echo, LOTO Algebraic Proof & Human vs. LLM Divergence",
            prose=(
                "Origin stratification proved pooled echo curves were 100% Simpson's Paradox. Proving per-trace "
                "centering forces future echoes negative, KLens invented LOTO centering and Q7 MDE (α_95% <= 0.5% on "
                "208 primary philosophy & 673 human traces vs. negotiation_79 p=0.000, β=+0.15..+0.19), proved "
                "mutZ_AB_030 wrecks fomc_covid (+0.81→−0.04), and established Power Sets Agenda (SCOTUS R1 0.27 vs 0.14)."
            ),
            insight_takeaway=(
                "Q7 MDE + read-only Z_cf separate reversible human topic walks from LLM uptake and R1 agenda power."
            ),
            style="placebos",
            panel_id=None,
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.5,
            metrics=[
                {"label": "Q7 MDE BOUND", "value": "α <= 0.5%", "tone": "viridian"},
                {"label": "NEGOT.79 β", "value": "+0.15–+0.19 (p=0)", "tone": "indigo"},
                {"label": "mutZ WRECK", "value": "+0.81 → -0.04", "tone": "terracotta"},
            ],
        ),
        StoryBeat(
            beat_id="origin_07_anisotropy_epistemic_limits",
            index=6,
            kicker="DISCOVERIES #7–8 · ANISOTROPY REVERSAL & EPISTEMIC BOUNDARIES",
            heading="MiniLM Isotropy, RMS r=0.266 NLI Rescue & Unsupervised Novelty Falsification",
            prose=(
                "KLens proved MiniLM (+0.08–0.14, PR=23–47) is far more isotropic and 5.3×–9.5× faster than BGE/E5/GTE "
                "(+0.51–0.90, PR=1.7–3.7), rescued E5 (4/13→9/13) and 7/7 Tier-1 via per-trace RMS NLI scaling (r=0.266), "
                "eliminated int8 ONNX batch-coupling (FP32 max_diff=0.0), and proved FCR (0.522/0.335) and echo_ratio "
                "(0.476/0.361) cannot certify factual truth without an external verifier."
            ),
            insight_takeaway=(
                "FP32 MiniLM + r=0.266 NLI calibration + honest FCR/echo AUROC guards anchor KLens's epistemic reliability."
            ),
            style="encoder",
            panel_id=None,
            density="dossier",
            theme="paper",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.5,
            metrics=[
                {"label": "RMS TARGET", "value": "r = 0.266 (7/7 T1)", "tone": "viridian"},
                {"label": "MINILM SPEED", "value": "5.3–9.5× faster", "tone": "indigo"},
                {"label": "FCR / ECHO", "value": "0.522 / 0.476", "tone": "terracotta"},
            ],
        ),
        StoryBeat(
            beat_id="origin_08_causal_observatory",
            index=7,
            kicker="DISCOVERIES #9–10 · CAUSAL STREAMING, 4-TRACK BOOKS & OBSERVATORY",
            heading="Strictly Causal <1ms Streaming Core, 4-Track Diarizer & Dual-Surface Observatory",
            prose=(
                "KLens rebuilt its core from first principles for live streams and narrative corpora: CausalStreamLedger, "
                "AdaptiveMacroBeatScheduler, ProcrustesOnlineProjector (sign-lock + >25° tectonic shifts), AdditivePotentialField "
                "(0.96 ms median StreamDelta over RFC-6455 WebSockets with Hungarian persistent IDs), 4-Track Book Diarizer "
                "(setting, character, event, narrator), and 26 zero-Matplotlib plates across Surface A and Surface B."
            ),
            insight_takeaway=(
                "One strictly causal <1ms engine now unifies live AI rooms, courts, 2,400-year philosophy, and 4-track books."
            ),
            verbatim_quote=_pick_quote(bundle, round_idx=f["n_rounds"] - 1),
            style="dynamics",
            panel_id=None,
            density="compact",
            theme="dark",
            round_idx=f["n_rounds"] - 1,
            duration_sec=5.5,
            metrics=[
                {"label": "WS DELTA", "value": "0.96 ms med.", "tone": "viridian"},
                {"label": "SURFACES", "value": "Act 0 · A · B", "tone": "indigo"},
                {"label": "TRACKS", "value": "4-Track Book", "tone": "ochre"},
            ],
        ),
    ]

    doc = StoryDocument(
        schema_version=STORY_SCHEMA_VERSION,
        story_id="origin_research_to_observatory",
        title="From Narrow Spectral Clustering to a Validated Geometry of Collective Reasoning",
        subtitle=f"14 Papers, 10 Original Scientific Discoveries & Dual-Surface Observatory — Illustrated on {f['title']}",
        kicker="KLENS FLAGSHIP SYNTHESIS · 10 DISCOVERIES · 1,261+ TRACES",
        abstract=(
            "Traces how KLens started by replicating 14 papers across 4 classical lineages with strict credit "
            "boundaries, uncovered 10 original measurement-theory and geometric discoveries across 975 modern + 286 "
            "philosophical + 576 4-language Rosetta Stone runs, and engineered a strictly causal <1ms streaming core, "
            "4-track book diarizer, and 26-plate dual-surface Archival Observatory."
        ),
        paper_ids=[
            "2608.05956", "2610.28285", "2506.15589", "2602.03794", "2603.20324",
            "2612.03780", "2605.15343", "2606.00820", "2608.02827", "2602.12583",
            "2410.19685", "1009.2653", "guo2015_echo", "1112.3670",
        ],
        epistemic_caveat=(
            "KLens separates faithful research replication (--threshold-mode fixed, SHA-256 .replication.json receipts) "
            "from original KLens inventions (Geometric Triad, 15 Layer-2 primitives, adaptive nulls, mask-immune "
            "congruence, hatched n/a gating, and strictly causal streaming) so every claim stays auditable."
        ),
        default_dataset="samples/scotus_trump_v_us_2024.json",
        beats=beats,
        supports_streaming=True,
    )
    doc.validate()
    return doc
