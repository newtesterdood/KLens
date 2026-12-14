#!/usr/bin/env python3
"""Compare KLens real-app replication across TF-IDF d=30, TF-IDF d=300, and Hybrid ONNX (Dense + NLI)."""

from __future__ import annotations

import collections
import json
import math
import os
import random
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("OMP_NUM_THREADS", "1")

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from klens.encoders import (
    HybridSemanticStanceEncoder,
    OnnxDenseTextEncoder,
    OnnxNliStanceScorer,
    TfidfTextEncoder,
)
from klens.models import AlertConfig, ConformalConfig, HierarchicalConfig
from klens.stream import LiveTranscriptStreamProcessor
from scripts.replicate_real_app import (
    CACHE_DIR,
    SEED,
    compute_naive_persistence_walk_forward,
    ensure_mallm_debate_cache,
    ensure_negotiation_cache,
    ensure_seantw_debate_cache,
    ensure_werewolf_cache,
    prf1,
    safe_auroc,
    safe_spearman,
)

OUT_JSON = CACHE_DIR / "hybrid_upgrade_results.json"


def _make_encoder(
    mode: str,
    proposition: Optional[str],
    shared_dense: Optional[OnnxDenseTextEncoder],
    shared_nli: Optional[OnnxNliStanceScorer],
):
    if mode == "tfidf_d30":
        return TfidfTextEncoder(max_features=30)
    if mode == "tfidf_d300":
        return TfidfTextEncoder(max_features=300)
    if mode == "hybrid_onnx":
        return HybridSemanticStanceEncoder(
            proposition=proposition,
            dense_encoder=shared_dense,
            nli_scorer=shared_nli,
        )
    raise ValueError(f"Unknown encoder mode: {mode}")


def _run_proc(
    turns: Sequence[Dict[str, Any]],
    encoder: Any,
    calibration_traces: Optional[Sequence[np.ndarray]] = None,
    calibration_stance_matrices: Optional[Sequence[Optional[np.ndarray]]] = None,
    conformal_config: Optional[ConformalConfig] = None,
    alert_config: Optional[AlertConfig] = None,
) -> Tuple[LiveTranscriptStreamProcessor, Any, List[Any]]:
    tmp_dir = CACHE_DIR / "_tmp_csv"
    tmp_dir.mkdir(parents=True, exist_ok=True)
    csv_path = str(tmp_dir / f"tmp_hyb_{os.getpid()}.csv")
    proc = LiveTranscriptStreamProcessor(
        csv_log_path=csv_path,
        alert_config=alert_config or AlertConfig(t_cert_limit=50, false_consensus_threshold=0.65),
        hierarchical_config=HierarchicalConfig(enabled=False, seed=SEED),
        conformal_config=conformal_config or ConformalConfig(enabled=True, delta=0.10, epsilon=0.05),
        calibration_traces=calibration_traces,
        calibration_stance_matrices=calibration_stance_matrices,
        encoder=encoder,
        auto_init_csv=False,
    )
    max_r = 0
    for t in turns:
        r_id = int(t.get("round", t.get("round_id", 1)))
        max_r = max(max_r, r_id)
        proc.ingest_turn(r_id, str(t["speaker"]), str(t["text"]))
    m = proc.process_round_event(max_r)
    alerts = list(getattr(m, "alerts", [])) if m is not None else []
    return proc, m, alerts


def eval_pillar_1(
    mode: str,
    werewolf_games: List[Dict[str, Any]],
    neg_games: List[Dict[str, Any]],
    shared_dense: Optional[OnnxDenseTextEncoder],
    shared_nli: Optional[OnnxNliStanceScorer],
) -> Dict[str, Any]:
    adv_games = [g for g in neg_games if g["regime"] in ("targeted_adv", "untargeted_adv")]
    adv_hits = 0
    wf_wins = 0
    wf_total = 0
    for g in adv_games:
        enc = _make_encoder(mode, None, shared_dense, shared_nli)
        proc, m, _ = _run_proc(g["turns"], enc, conformal_config=ConformalConfig(enabled=False))
        if m is None:
            continue
        if m.orthogonal_agent_detected in g["adversaries"]:
            adv_hits += 1
        naive = compute_naive_persistence_walk_forward(proc.latest_Z, proc.latest_appeared_mask)
        if m.koopman_walk_forward_error is not None and naive is not None:
            wf_total += 1
            if m.koopman_walk_forward_error < naive:
                wf_wins += 1

    ww_ortho, ww_contra, ww_union = 0, 0, 0
    for g in werewolf_games:
        enc = _make_encoder(mode, None, shared_dense, shared_nli)
        proc, m, _ = _run_proc(g["turns"], enc, conformal_config=ConformalConfig(enabled=False))
        if m is None:
            continue
        gt = set(g["wolves"])
        o_hit = m.orthogonal_agent_detected in gt
        c_hit = m.contrarian_agent_detected in gt
        ww_ortho += int(o_hit)
        ww_contra += int(c_hit)
        ww_union += int(o_hit or c_hit)

    with open(ROOT / "samples" / "fomc_monetary_policy_aug2011.json", "r", encoding="utf-8") as f:
        fomc_turns = json.load(f)
    fomc_enc = _make_encoder(
        mode,
        "The Federal Reserve should commit to exceptionally low federal funds rates through mid-2013.",
        shared_dense,
        shared_nli,
    )
    proc_f, m_f, _ = _run_proc(fomc_turns, fomc_enc, conformal_config=ConformalConfig(enabled=False))
    gt_fomc = {"Fisher", "Kocherlakota", "Plosser"}
    fomc_conts = [s for s, r in m_f.agent_triad_roles.items() if r == "Contrarian"]
    top3 = [s for s, _ in sorted(m_f.agent_mode_loadings.items(), key=lambda kv: -kv[1])[:3]]

    return {
        "neg_adv_ortho_hit1": round(adv_hits / max(1, len(adv_games)), 4),
        "neg_adv_wf_win_rate": round(wf_wins / max(1, wf_total), 4),
        "werewolf_ortho_hit1": round(ww_ortho / max(1, len(werewolf_games)), 4),
        "werewolf_contra_hit1": round(ww_contra / max(1, len(werewolf_games)), 4),
        "werewolf_union_hit": round(ww_union / max(1, len(werewolf_games)), 4),
        "fomc_contrarians": fomc_conts,
        "fomc_contrarian_hits": len(set(fomc_conts) & gt_fomc),
        "fomc_top3_mode_hits": len(set(top3) & gt_fomc),
    }


def eval_pillar_2_and_3(
    mode: str,
    human_sessions: List[Dict[str, Any]],
    opinion_pairs: Dict[Tuple[str, str], Dict[str, Any]],
    shared_dense: Optional[OnnxDenseTextEncoder],
    shared_nli: Optional[OnnxNliStanceScorer],
    n_cal: int = 80,
    n_test: int = 80,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    rng = random.Random(SEED)
    idx = list(range(len(human_sessions)))
    rng.shuffle(idx)
    cal_sessions = [human_sessions[i] for i in idx[:n_cal]]
    test_sessions = [human_sessions[i] for i in idx[n_cal : n_cal + n_test]]

    # 1. Encode calibration sessions once (prospective Rounds 1-4 AND full Rounds 1-5)
    cal_traces_full: List[np.ndarray] = []
    cal_traces_p4: List[np.ndarray] = []
    cal_stances_p4: List[Optional[np.ndarray]] = []
    train_recs: List[Dict[str, Any]] = []

    for sess in cal_sessions:
        sid = sess["session_id"]
        topic = sess.get("topic", "")
        enc_f = _make_encoder(mode, topic, shared_dense, shared_nli)
        pf, _, _ = _run_proc(sess["turns"], enc_f, conformal_config=ConformalConfig(enabled=False))
        if pf.latest_Z is not None:
            cal_traces_full.append(pf.latest_Z)

        turns4 = [t for t in sess["turns"] if int(t["round"]) <= 4]
        enc_4 = _make_encoder(mode, topic, shared_dense, shared_nli)
        p4, _, _ = _run_proc(turns4, enc_4, conformal_config=ConformalConfig(enabled=False))
        if p4.latest_Z is not None and p4.latest_integrity_audit is not None:
            cal_traces_p4.append(p4.latest_Z)
            cal_stances_p4.append(p4.latest_stance_matrix)
            audit = p4.latest_integrity_audit
            profs = {p["speaker"]: p for p in audit["agent_profiles"]}
            matched = [s for s in profs if (sid, s) in opinion_pairs]
            if len(matched) >= 2:
                pre_vals = np.array([opinion_pairs[(sid, s)]["pre_norm"] for s in matched])
                init_st = np.array([profs[s]["initial_stance"] for s in matched])
                axis_sign = (
                    1.0
                    if mode == "hybrid_onnx"
                    else (1.0 if (np.std(pre_vals) <= 1e-9 or np.std(init_st) <= 1e-9 or float(np.corrcoef(pre_vals, init_st)[0, 1]) >= 0.0) else -1.0)
                )
                for spk in matched:
                    op = opinion_pairs[(sid, spk)]
                    peers = [s2 for s2 in matched if s2 != spk]
                    peer_pre = float(np.mean([opinion_pairs[(sid, p)]["pre_norm"] for p in peers]))
                    pr = profs[spk]
                    train_recs.append({
                        "pre": op["pre_norm"],
                        "post": op["post_norm"],
                        "human_shift": op["change_norm"],
                        "peer_pull": peer_pre - op["pre_norm"],
                        "klens_init": axis_sign * float(pr["initial_stance"]),
                        "klens_final": axis_sign * float(pr["final_stance"]),
                        "klens_pred_final": axis_sign * float(pr["predicted_final_stance"]),
                        "klens_shift": axis_sign * float(pr["stance_shift"]),
                    })

    # 2. Evaluate held-out test sessions with real Split CP calibration_traces (for BOTH Pillar 2 and Pillar 3 Thm 2!)
    cov_ck, cov_uncal, cov_kappa = [], [], []
    tight_ratios = []
    spurious_cnt = 0
    test_recs: List[Dict[str, Any]] = []
    thm2_rows: List[Dict[str, Any]] = []

    for sess in test_sessions:
        sid = sess["session_id"]
        topic = sess.get("topic", "")

        # Pillar 2: Full-session Split CP coverage
        enc_f = _make_encoder(mode, topic, shared_dense, shared_nli)
        pf, mf, af = _run_proc(
            sess["turns"],
            enc_f,
            calibration_traces=cal_traces_full,
            conformal_config=ConformalConfig(enabled=True, delta=0.10, epsilon=0.05),
        )
        cert = pf.latest_conformal_certificate
        if cert is not None and mf is not None:
            tr_sc = cert.get("trace_nonconformity_score")
            q_val = float(cert["q_primary_exact"])
            kw = float(cert["kappa_w"])
            if tr_sc is not None and math.isfinite(q_val):
                cov_ck.append(int(float(tr_sc) <= q_val + 1e-12))
                cov_uncal.append(int(float(tr_sc) <= 1.0 + 1e-12))
                cov_kappa.append(int(float(tr_sc) <= kw + 1e-12))
            if cert["is_contractive"]:
                d05 = cert["deadline_curves"][0]
                if d05["t_conformal_exact"] and d05["t_kappa_bound"]:
                    tight_ratios.append(d05["t_kappa_bound"] / float(d05["t_conformal_exact"]))
            if any(a.code == "SPURIOUS_EIGENVALUE_WARNING" for a in af):
                spurious_cnt += 1

        # Pillar 3: Prospective Rounds 1-4 with cross-session Theorem 2 calibration
        turns4 = [t for t in sess["turns"] if int(t["round"]) <= 4]
        enc_4 = _make_encoder(mode, topic, shared_dense, shared_nli)
        p4, _, _ = _run_proc(
            turns4,
            enc_4,
            calibration_traces=cal_traces_p4,
            calibration_stance_matrices=cal_stances_p4,
            conformal_config=ConformalConfig(enabled=False),
        )
        audit = p4.latest_integrity_audit
        if not audit:
            continue
        profs = {p["speaker"]: p for p in audit["agent_profiles"]}
        matched = [s for s in profs if (sid, s) in opinion_pairs]
        if len(matched) < 2:
            continue

        pre_vals = np.array([opinion_pairs[(sid, s)]["pre_norm"] for s in matched])
        post_vals = np.array([opinion_pairs[(sid, s)]["post_norm"] for s in matched])
        init_st = np.array([profs[s]["initial_stance"] for s in matched])
        axis_sign = (
            1.0
            if mode == "hybrid_onnx"
            else (1.0 if (np.std(pre_vals) <= 1e-9 or np.std(init_st) <= 1e-9 or float(np.corrcoef(pre_vals, init_st)[0, 1]) >= 0.0) else -1.0)
        )
        for spk in matched:
            op = opinion_pairs[(sid, spk)]
            peers = [s2 for s2 in matched if s2 != spk]
            peer_pre = float(np.mean([opinion_pairs[(sid, p)]["pre_norm"] for p in peers]))
            pr = profs[spk]
            test_recs.append({
                "pre": op["pre_norm"],
                "post": op["post_norm"],
                "human_shift": op["change_norm"],
                "peer_pull": peer_pre - op["pre_norm"],
                "klens_init": axis_sign * float(pr["initial_stance"]),
                "klens_final": axis_sign * float(pr["final_stance"]),
                "klens_pred_final": axis_sign * float(pr["predicted_final_stance"]),
                "klens_shift": axis_sign * float(pr["stance_shift"]),
                "uptake_u": float(pr["uptake_u"]),
                "anchoring_a": float(pr["anchoring_a"]),
                "r2": float(pr["belief_fit_r2"]),
            })

        dm = audit["decision_margin"]
        m_pre, m_post = float(np.mean(pre_vals)), float(np.mean(post_vals))
        sign_pres = int((m_pre == 0.0 and m_post == 0.0) or (m_pre * m_post > 0.0))
        thm2_rows.append({
            "certified_margin": float(dm["certified_margin"]),
            "nominal_margin": float(dm["nominal_margin"]),
            "q_decision": float(dm["q_decision"]) if math.isfinite(float(dm["q_decision"])) else None,
            "calibration_mode": dm.get("calibration_mode"),
            "sign_preserved": sign_pres,
        })

    # Fit linear calibration on train_recs only
    def fit_scale(xs: List[float], ys: List[float]) -> float:
        ax, ay = np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)
        den = float(np.dot(ax, ax))
        return float(np.dot(ax, ay) / den) if den > 1e-12 else 0.0

    beta_peer = fit_scale([r["peer_pull"] for r in train_recs], [r["human_shift"] for r in train_recs])
    alpha_shift = fit_scale([r["klens_shift"] for r in train_recs], [r["human_shift"] for r in train_recs])
    # Also fit 2-param model: post ~ c0 * pre + c1 * klens_final (testing whether text-derived final stance adds predictive value over pre!)
    X_tr = np.column_stack([[r["pre"] for r in train_recs], [r["klens_final"] for r in train_recs]])
    y_tr = np.array([r["post"] for r in train_recs], dtype=float)
    w_comb, _, _, _ = np.linalg.lstsq(X_tr, y_tr, rcond=None)

    y_pre = np.array([r["pre"] for r in test_recs])
    y_post = np.array([r["post"] for r in test_recs])
    h_shift = np.array([r["human_shift"] for r in test_recs])
    k_init = np.array([r["klens_init"] for r in test_recs])
    k_final = np.array([r["klens_final"] for r in test_recs])
    k_shift = np.array([r["klens_shift"] for r in test_recs])
    p_pull = np.array([r["peer_pull"] for r in test_recs])

    rmse_nc = float(np.sqrt(np.mean((y_pre - y_post) ** 2)))
    rmse_peer = float(np.sqrt(np.mean((np.clip(y_pre + beta_peer * p_pull, -1, 1) - y_post) ** 2)))
    rmse_k_cal = float(np.sqrt(np.mean((np.clip(y_pre + alpha_shift * k_shift, -1, 1) - y_post) ** 2)))
    X_te = np.column_stack([y_pre, k_final])
    rmse_k_comb = float(np.sqrt(np.mean((np.clip(X_te @ w_comb, -1, 1) - y_post) ** 2)))

    movers = np.abs(h_shift) > 1e-9
    p2_res = {
        "n_cal": len(cal_traces_full),
        "n_test_scored": len(cov_ck),
        "split_cp_coverage": round(float(np.mean(cov_ck)), 4) if cov_ck else None,
        "uncalibrated_c1_coverage": round(float(np.mean(cov_uncal)), 4) if cov_uncal else None,
        "kappa_w_coverage": round(float(np.mean(cov_kappa)), 4) if cov_kappa else None,
        "median_t_kappa_over_t_ck": round(float(np.median(tight_ratios)), 3) if tight_ratios else None,
        "spurious_warning_rate": round(spurious_cnt / max(1, len(test_sessions)), 4),
    }

    p3_res = {
        "n_test_humans": len(test_recs),
        "n_movers": int(np.sum(movers)),
        "spearman_pre_stance": safe_spearman(k_init, y_pre),
        "spearman_post_stance": safe_spearman(k_final, y_post),
        "spearman_shift_all": safe_spearman(k_shift, h_shift),
        "spearman_shift_movers": safe_spearman(k_shift[movers], h_shift[movers]),
        "dir_acc_movers": round(float(np.mean(np.sign(k_shift[movers]) == np.sign(h_shift[movers]))), 4),
        "rmse_no_change": round(rmse_nc, 4),
        "rmse_linear_peer": round(rmse_peer, 4),
        "rmse_klens_shift_cal": round(rmse_k_cal, 4),
        "rmse_klens_pre_plus_final": round(rmse_k_comb, 4),
        "mean_belief_fit_r2": round(float(np.mean([r["r2"] for r in test_recs])), 4),
        "thm2_calibration_mode": thm2_rows[0]["calibration_mode"] if thm2_rows else None,
        "thm2_frac_nonzero_margin": round(float(np.mean([r["certified_margin"] > 0.0 for r in thm2_rows])), 4),
        "thm2_median_certified_margin": round(float(np.median([r["certified_margin"] for r in thm2_rows])), 4),
        "thm2_median_q_decision": round(float(np.median([r["q_decision"] for r in thm2_rows if r["q_decision"] is not None])), 4) if any(r["q_decision"] is not None for r in thm2_rows) else None,
        "thm2_auroc_sign_preserved": safe_auroc([r["sign_preserved"] for r in thm2_rows], [r["certified_margin"] for r in thm2_rows]),
        "thm2_auroc_nominal_margin": safe_auroc([r["sign_preserved"] for r in thm2_rows], [r["nominal_margin"] for r in thm2_rows]),
    }
    return p2_res, p3_res


def eval_pillars_4_and_5(
    mode: str,
    mallm_debates: List[Dict[str, Any]],
    shared_dense: Optional[OnnxDenseTextEncoder],
    shared_nli: Optional[OnnxNliStanceScorer],
    n_debates: int = 100,
) -> Tuple[Dict[str, Any], Dict[str, Any]]:
    subset = mallm_debates[:n_debates]
    flip_y, flip_echo_ratio, flip_echo_flag = [], [], []
    ecp_flags, ecp_rounds, acc_ecp, acc_final, chars_saved = [], [], [], [], []
    wrong_y, fcr_scores, fcr_alerts, taus = [], [], [], []

    for d in subset:
        gt = d["ground_truth"]
        drafts = {int(k): v for k, v in d["draft_answers"].items()}
        final_r = max(drafts.keys())
        final_corr = int(drafts[final_r] == gt)
        q_text = d.get("question", "")
        enc = _make_encoder(mode, q_text, shared_dense, shared_nli)
        proc, m, alerts = _run_proc(d["turns"], enc, conformal_config=ConformalConfig(enabled=False))
        audit = proc.latest_integrity_audit
        if m is None or audit is None:
            continue
        taus.append(float(audit["novelty_threshold"]))
        ecp_r = m.evidence_collapse_round
        ecp_flags.append(int(ecp_r is not None))
        total_chars = sum(len(t["text"]) for t in d["turns"])
        if ecp_r is not None:
            ecp_rounds.append(int(ecp_r))
            stop_r = ecp_r if ecp_r in drafts else min(drafts.keys(), key=lambda rk: abs(rk - ecp_r))
            acc_ecp.append(int(drafts[stop_r] == gt))
            kept = sum(len(t["text"]) for t in d["turns"] if int(t["round"]) <= int(ecp_r))
            chars_saved.append(1.0 - kept / max(1, total_chars))
        else:
            acc_ecp.append(final_corr)
            chars_saved.append(0.0)
        acc_final.append(final_corr)

        wrong_y.append(1 - final_corr)
        fcr_scores.append(float(m.false_consensus_risk or 0.0))
        fcr_alerts.append(int(any(a.code == "FALSE_CONSENSUS_RISK" for a in alerts)))

        profs = {p["speaker"]: p for p in audit["agent_profiles"]}
        for spk, rmap_str in d["agent_stance_by_round"].items():
            rmap = {int(k): v for k, v in rmap_str.items()}
            rs = sorted(rmap.keys())
            if any(rmap[a] == "DISAGREE" and rmap[b] == "AGREE" for a, b in zip(rs, rs[1:])) and spk in profs:
                pr = profs[spk]
                flip_y.append(1 - final_corr)
                flip_echo_ratio.append(float(pr["echo_ratio"]))
                flip_echo_flag.append(int(pr["echo_assimilations"] > pr["evidence_shifts"]))

    p4_res = {
        "n_flips": len(flip_y),
        "harmful_base_rate": round(float(np.mean(flip_y)), 4) if flip_y else None,
        "auroc_echo_ratio": safe_auroc(flip_y, flip_echo_ratio),
        "discrete_echo_prf1": prf1(flip_y, flip_echo_flag),
    }
    p5_res = {
        "n_debates": len(acc_final),
        "median_adaptive_tau": round(float(np.median(taus)), 4) if taus else None,
        "ecp_rate": round(float(np.mean(ecp_flags)), 4),
        "median_ecp_round": round(float(np.median(ecp_rounds)), 2) if ecp_rounds else None,
        "acc_stop_at_ecp": round(float(np.mean(acc_ecp)), 4),
        "acc_final": round(float(np.mean(acc_final)), 4),
        "mean_chars_saved": round(float(np.mean(chars_saved)), 4),
        "fcr_auroc_wrong_consensus": safe_auroc(wrong_y, fcr_scores),
        "fcr_alert_prf1": prf1(wrong_y, fcr_alerts),
    }
    return p4_res, p5_res


def main() -> int:
    t0 = time.time()
    werewolf_games = ensure_werewolf_cache()
    neg_games = ensure_negotiation_cache()
    human_sessions, opinion_pairs = ensure_seantw_debate_cache()
    mallm_debates = ensure_mallm_debate_cache()

    shared_dense = OnnxDenseTextEncoder()
    shared_nli = OnnxNliStanceScorer()

    report: Dict[str, Any] = {"modes": {}}
    for mode in ["tfidf_d30", "tfidf_d300", "hybrid_onnx"]:
        tm = time.time()
        print(f"\n=== Evaluating {mode} ===", flush=True)
        p1 = eval_pillar_1(mode, werewolf_games, neg_games, shared_dense, shared_nli)
        print(f"  P1: {p1}", flush=True)
        p2, p3 = eval_pillar_2_and_3(mode, human_sessions, opinion_pairs, shared_dense, shared_nli)
        print(f"  P2: {p2}", flush=True)
        print(f"  P3: {p3}", flush=True)
        p4, p5 = eval_pillars_4_and_5(mode, mallm_debates, shared_dense, shared_nli)
        print(f"  P4: {p4}", flush=True)
        print(f"  P5: {p5}", flush=True)
        report["modes"][mode] = {
            "elapsed_sec": round(time.time() - tm, 2),
            "pillar_1": p1,
            "pillar_2": p2,
            "pillar_3": p3,
            "pillar_4": p4,
            "pillar_5": p5,
        }

    report["total_elapsed_sec"] = round(time.time() - t0, 2)
    OUT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"\nSaved -> {OUT_JSON} ({report['total_elapsed_sec']}s)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
