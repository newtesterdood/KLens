#!/usr/bin/env python3
from __future__ import annotations

import json
import math
from pathlib import Path
import re
import sys
import time
from typing import Any, Dict, List, Optional, Sequence, Tuple

import numpy as np
from scipy import optimize, stats
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.preprocessing import StandardScaler

REPO_ROOT = Path(__file__).resolve().parents[3]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from klens.adaptive_detector import (
    AdaptiveDetectorConfig,
    AdaptiveRegimeDetector,
    extract_causal_timeline_from_bundle,
    resolve_domain_hint,
)
from klens.encoders import OnnxDenseTextEncoder
from klens.engine import AnalysisRequest, run_analysis
from klens.helmholtz import compute_2d_edmd_helmholtz, project_Z_to_2d
from klens.spectral import (
    apply_silent_speaker_carry_forward,
    compute_effective_channels_k_star,
    compute_koopman_metrics,
)

OUT_ROOT = REPO_ROOT / "out" / "experiments" / "gap_close"
TRACES_DIR = OUT_ROOT / "heldout_traces"
BUNDLES_DIR = OUT_ROOT / "heldout_bundles"
DYN_TRACES_DIR = REPO_ROOT / "out" / "experiments" / "llm_dynamics" / "traces"

DISC_DEBATE_STEMS = {
    "llm_debate_5x_gemini_echo": "phase3__fast__5x_gemini__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
    "llm_debate_3x_grok43": "phase1__fast__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
    "llm_debate_mix3_space_ecp": "phase1__fast__mix3_cl_ge_gp__space_colonization__anti_hedge__r-low__coupled__s1",
    "llm_debate_frontier_3x_opus": "frontier__frontier__3x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
    "llm_debate_frontier_3x_grok47": "frontier__frontier__3x_grok__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
    "llm_debate_frontier_mix3": "frontier__frontier__mix3_cl_ge_gp__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
    "llm_debate_8x_claude": "phase3__fast__8x_claude__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1",
}

DISC_HUMAN_DELIB_SAMPLES = {
    "human_dem_primary_2019": "debate_dem_primary_2019_miami.json",
    "human_gop_primary_2015": "debate_gop_primary_2015_cleveland.json",
    "human_bush_clinton_perot_92": "debate_bush_clinton_perot_1992_full.json",
    "human_fomc_2011_deadlock": "fomc_monetary_policy_aug2011.json",
    "human_fomc_2020_covid": "fomc_emergency_covid_mar2020.json",
    "human_senate_ai_2023": "senate_ai_oversight_hearing_2023.json",
    "human_scotus_trump_2024": "scotus_trump_v_us_2024.json",
    "human_fda_aducanumab": "fda_aducanumab_adcom.json",
}

SCAFFOLD_RE = re.compile(
    r"(\[To [^\]]+\]|\[PHASE[^\]]*\]|\[DAY[^\]]*\]|\[NIGHT[^\]]*\]|\*\*|__|`+|^\s*[-*•]\s+|^\s*\d+\.\s+)",
    re.I | re.M,
)

BOTC_ROLE_RE = re.compile(
    r"\b("
    r"imp|baron|poisoner|scarlet\s+woman|spy|washerwoman|librarian|investigator|chef|empath|"
    r"fortune\s+teller|undertaker|monk|ravenkeeper|virgin|slayer|soldier|mayor|butler|drunk|"
    r"recluse|saint|demon|minion|minions|outsider|outsiders|townsfolk|evil|good|execute|"
    r"executed|execution|nominate|nominated|nomination|vote|voted|votes|voting|bluff|bluffing|"
    r"bluffs|poisoned|red\s+herring|starpass|star\s+pass|storyteller|grimoire"
    r")\b",
    re.I,
)


def _genre_of(subgroup: str) -> str:
    if subgroup in ("human_werewolf", "llm_blood_on_the_clocktower", "llm_werewolf"):
        return "social_deduction"
    if subgroup in ("human_deliberation", "llm_open_debate"):
        return "open_deliberation"
    return "negotiation_diplomacy"


def _compute_mattr(tokens: List[str], window: int = 25) -> float:
    n = len(tokens)
    if n == 0:
        return 0.0
    if n <= window:
        return len(set(tokens)) / n
    counts: Dict[str, int] = {}
    for w in tokens[:window]:
        counts[w] = counts.get(w, 0) + 1
    total = len(counts) / window
    steps = n - window
    for i in range(steps):
        old_w = tokens[i]
        counts[old_w] -= 1
        if counts[old_w] == 0:
            del counts[old_w]
        new_w = tokens[i + window]
        counts[new_w] = counts.get(new_w, 0) + 1
        total += len(counts) / window
    return total / (steps + 1)


def _bigram_repetition_rate(tokens: List[str]) -> float:
    if len(tokens) < 4:
        return 0.0
    bigrams = [(tokens[i], tokens[i + 1]) for i in range(len(tokens) - 1)]
    return 1.0 - (len(set(bigrams)) / len(bigrams))


def _strip_scaffold(text: str) -> str:
    cleaned = SCAFFOLD_RE.sub(" ", text)
    return re.sub(r"\s+", " ", cleaned).strip()


def _truncate_words(text: str, max_words: int) -> str:
    words = text.split()
    return " ".join(words[:max_words]) if len(words) > max_words else text


def _load_full_turns_for_record(rec: Dict[str, Any], split: str) -> List[Dict[str, Any]]:
    rid = rec["run_id"]
    sg = rec["subgroup"]

    if split == "heldout":
        if sg == "llm_open_debate":
            src = str(rec.get("source") or "")
            stem = Path(src.split(":")[-1]).name.replace(".klens.json", "")
            dyn_p = DYN_TRACES_DIR / f"{stem}.public.json"
            if dyn_p.is_file():
                raw = json.loads(dyn_p.read_text(encoding="utf-8"))
                if isinstance(raw, list) and raw:
                    return raw
        tr = json.loads((TRACES_DIR / f"{rid}.json").read_text(encoding="utf-8"))
        return tr.get("turns") or []

    if sg == "llm_open_debate":
        stem = DISC_DEBATE_STEMS[rid]
        dyn_p = DYN_TRACES_DIR / f"{stem}.public.json"
        if dyn_p.is_file():
            return json.loads(dyn_p.read_text(encoding="utf-8"))

    if rec["species"] == "human":
        tp = REPO_ROOT / f"out/experiments/human_vs_llm/traces/{rid}.json"
        if tp.is_file():
            return json.loads(tp.read_text(encoding="utf-8")).get("turns") or []
        if rid in DISC_HUMAN_DELIB_SAMPLES:
            sp = REPO_ROOT / "samples" / DISC_HUMAN_DELIB_SAMPLES[rid]
            d = json.loads(sp.read_text(encoding="utf-8"))
            return d["turns"] if isinstance(d, dict) and "turns" in d else d
    else:
        tp = REPO_ROOT / f"out/experiments/llm_games/traces/{rid}.json"
        if tp.is_file():
            d = json.loads(tp.read_text(encoding="utf-8"))
            ch = d.get("channels") or {}
            if ch.get("public"):
                return ch["public"]
            if d.get("turns"):
                return d["turns"]

    raise FileNotFoundError(f"Missing raw full turns for {split}/{rid}")


def _turns_to_grid(
    turns: List[Dict[str, Any]],
    *,
    word_cap: Optional[int] = None,
    round_cap: Optional[int] = None,
    strip_scaffold: bool = False,
    mask_botc_roles: bool = False,
    super_round_stride: int = 1,
) -> Tuple[Dict[Tuple[int, str], str], List[int], List[str]]:
    rounds_all = sorted({int(t["round"]) for t in turns})
    if round_cap is not None:
        rounds_all = rounds_all[:round_cap]
    round_idx_map = {r: (idx // max(1, super_round_stride)) + 1 for idx, r in enumerate(rounds_all)}
    allowed = set(rounds_all)
    speakers = sorted({str(t["speaker"]) for t in turns if int(t["round"]) in allowed})
    rounds = sorted(set(round_idx_map.values()))
    grid: Dict[Tuple[int, str], str] = {(r, s): "" for r in rounds for s in speakers}

    for t in turns:
        rr = int(t["round"])
        if rr not in allowed:
            continue
        sp = str(t["speaker"])
        txt = str(t.get("text") or "").strip()
        if not txt:
            continue
        if strip_scaffold:
            txt = _strip_scaffold(txt)
        if mask_botc_roles:
            txt = BOTC_ROLE_RE.sub("role_term", txt)
        mr = round_idx_map[rr]
        grid[(mr, sp)] = (grid[(mr, sp)] + " " + txt).strip()

    if word_cap is not None:
        for k, v in list(grid.items()):
            if v:
                grid[k] = _truncate_words(v, word_cap)

    return grid, rounds, speakers


def _grid_covariates(grid: Dict[Tuple[int, str], str], rounds: List[int], speakers: List[str]) -> Dict[str, float]:
    non_empty = [v for v in grid.values() if v.strip()]
    cell_words = [len(v.split()) for v in non_empty]
    all_text = " ".join(non_empty)
    tokens = re.findall(r"[a-z']{2,}", all_text.lower())
    return {
        "n_speakers": float(len(speakers)),
        "n_rounds": float(len(rounds)),
        "n_active_cells": float(len(non_empty)),
        "mean_words_per_cell": float(np.mean(cell_words)) if cell_words else 0.0,
        "median_words_per_cell": float(np.median(cell_words)) if cell_words else 0.0,
        "total_words": float(sum(cell_words)),
        "mattr_25": float(_compute_mattr(tokens, window=25)),
        "bigram_rep_rate": float(_bigram_repetition_rate(tokens)),
    }


def _spectral_metrics_from_grid(
    grid: Dict[Tuple[int, str], str],
    rounds: List[int],
    speakers: List[str],
    enc: OnnxDenseTextEncoder,
    *,
    rng_seed: int = 42,
) -> Dict[str, float]:
    if len(rounds) < 2 or len(speakers) < 2:
        return {}
    spoken = np.array([[bool(grid[(r, s)].strip()) for s in speakers] for r in rounds], dtype=bool)
    Z_raw, _ = enc.encode_grid(grid, rounds, speakers)
    Z_cf, appeared = apply_silent_speaker_carry_forward(Z_raw, spoken_mask=spoken)
    T, N, _ = Z_cf.shape
    rng = np.random.default_rng(rng_seed)

    def _round_stats(Z_mat: np.ndarray, mask: np.ndarray) -> Tuple[float, float, float, float, float, float]:
        k_vals, kn_vals, c2_vals, kinf_vals, ksub3_vals, ksub5_vals = [], [], [], [], [], []
        for t in range(T):
            act = Z_mat[t, mask[t]]
            norms = np.linalg.norm(act, axis=1, keepdims=True)
            act = act[norms[:, 0] > 1e-12]
            m = len(act)
            if m < 2:
                continue
            X = act / np.linalg.norm(act, axis=1, keepdims=True)
            G = X @ X.T
            off_sq = (float(np.sum(G ** 2)) - float(m)) / float(m * (m - 1))
            off_sq = float(np.clip(off_sq, 1e-6, 1.0))
            ks = float(m / (1.0 + (m - 1) * off_sq))
            k_vals.append(ks)
            kn_vals.append(ks / float(m))
            c2_vals.append(off_sq)
            kinf_vals.append(1.0 / off_sq)
            if m >= 3:
                ksub3_vals.append(3.0 / (1.0 + 2.0 * off_sq))
            if m >= 5:
                ksub5_vals.append(5.0 / (1.0 + 4.0 * off_sq))
        return (
            float(np.mean(k_vals)) if k_vals else 1.0,
            float(np.mean(kn_vals)) if kn_vals else 1.0,
            float(np.mean(c2_vals)) if c2_vals else 1.0,
            float(np.mean(kinf_vals)) if kinf_vals else 1.0,
            float(np.mean(ksub3_vals)) if ksub3_vals else float("nan"),
            float(np.mean(ksub5_vals)) if ksub5_vals else float("nan"),
        )

    k_cf, kn_cf, c2_cf, kinf_cf, ksub3_cf, ksub5_cf = _round_stats(Z_cf, appeared)
    k_sp, kn_sp, c2_sp, kinf_sp, ksub3_sp, ksub5_sp = _round_stats(Z_raw, spoken)

    # Also verify exact empirical random-subset Monte Carlo K*_{sub=3} on carry-forward states
    mc_sub3 = []
    if N >= 3:
        for t in range(T):
            act = Z_cf[t, appeared[t]]
            norms = np.linalg.norm(act, axis=1)
            act = act[norms > 1e-12]
            if len(act) >= 3:
                draws = []
                for _ in range(25):
                    idx = rng.choice(len(act), size=3, replace=False)
                    draws.append(float(compute_effective_channels_k_star(act[idx])))
                mc_sub3.append(float(np.mean(draws)))

    return {
        "k_star": round(k_cf, 4),
        "k_star_norm": round(kn_cf, 4),
        "mean_c2": round(c2_cf, 5),
        "k_star_inf": round(kinf_cf, 4),
        "k_star_sub3": round(ksub3_cf, 4) if not math.isnan(ksub3_cf) else None,
        "k_star_sub3_mc": round(float(np.mean(mc_sub3)), 4) if mc_sub3 else None,
        "k_star_sub5": round(ksub5_cf, 4) if not math.isnan(ksub5_cf) else None,
        "k_star_spoken_only": round(k_sp, 4),
        "k_star_inf_spoken_only": round(kinf_sp, 4),
        "k_star_sub3_spoken_only": round(ksub3_sp, 4) if not math.isnan(ksub3_sp) else None,
    }


def _ols_hc3(y: np.ndarray, X: np.ndarray, names: List[str], n_perm: int = 2000, seed: int = 42) -> Dict[str, Any]:
    y = np.asarray(y, dtype=float)
    X_design = np.column_stack([np.ones(len(y)), np.asarray(X, dtype=float)])
    n, p = X_design.shape
    XtX_inv = np.linalg.pinv(X_design.T @ X_design)
    beta = XtX_inv @ (X_design.T @ y)
    resid = y - X_design @ beta
    hat = np.sum((X_design @ XtX_inv) * X_design, axis=1)
    scale = (resid / np.maximum(1.0 - hat, 1e-4)) ** 2
    meat = X_design.T @ (X_design * scale[:, None])
    cov_hc3 = XtX_inv @ meat @ XtX_inv
    se = np.sqrt(np.maximum(np.diag(cov_hc3), 1e-12))
    t_vals = beta / se
    df = max(1, n - p)
    p_vals = 2.0 * (1.0 - stats.t.cdf(np.abs(t_vals), df=df))
    r2 = 1.0 - float(np.sum(resid ** 2)) / max(float(np.sum((y - y.mean()) ** 2)), 1e-12)
    adj_r2 = 1.0 - (1.0 - r2) * (n - 1) / max(1, n - p)

    # Freedmann-Lane permutation p-value for the first predictor (index 1, target variable)
    X_nuis = np.delete(X_design, 1, axis=1)
    b_nuis = np.linalg.pinv(X_nuis.T @ X_nuis) @ (X_nuis.T @ y)
    yhat_nuis = X_nuis @ b_nuis
    e_nuis = y - yhat_nuis
    obs_t = abs(float(t_vals[1]))
    rng = np.random.default_rng(seed)
    exceed = 0
    for _ in range(n_perm):
        y_perm = yhat_nuis + rng.permutation(e_nuis)
        b_p = XtX_inv @ (X_design.T @ y_perm)
        r_p = y_perm - X_design @ b_p
        s_p = (r_p / np.maximum(1.0 - hat, 1e-4)) ** 2
        cov_p = XtX_inv @ (X_design.T @ (X_design * s_p[:, None])) @ XtX_inv
        t_p = abs(float(b_p[1] / math.sqrt(max(cov_p[1, 1], 1e-12))))
        if t_p >= obs_t:
            exceed += 1
    perm_p = (exceed + 1) / (n_perm + 1)

    col_names = ["intercept"] + names
    return {
        "n": int(n),
        "r2": round(r2, 4),
        "adj_r2": round(adj_r2, 4),
        "target_perm_p": round(float(perm_p), 5),
        "terms": {
            col_names[i]: {
                "beta": round(float(beta[i]), 4),
                "se_hc3": round(float(se[i]), 4),
                "t": round(float(t_vals[i]), 3),
                "p_hc3": round(float(p_vals[i]), 6),
            }
            for i in range(p)
        },
    }


def _logit_wald(y: np.ndarray, X: np.ndarray, names: List[str], l2: float = 1e-3) -> Dict[str, Any]:
    y = np.asarray(y, dtype=float)
    X_std = (X - X.mean(axis=0)) / np.maximum(X.std(axis=0), 1e-8)
    Xd = np.column_stack([np.ones(len(y)), X_std])
    n, p = Xd.shape

    def nll(w: np.ndarray) -> float:
        z = np.clip(Xd @ w, -30, 30)
        return float(np.sum(np.logaddexp(0.0, z) - y * z) + 0.5 * l2 * np.sum(w[1:] ** 2))

    def grad(w: np.ndarray) -> np.ndarray:
        z = np.clip(Xd @ w, -30, 30)
        pr = 1.0 / (1.0 + np.exp(-z))
        g = Xd.T @ (pr - y)
        g[1:] += l2 * w[1:]
        return g

    def hess(w: np.ndarray) -> np.ndarray:
        z = np.clip(Xd @ w, -30, 30)
        pr = 1.0 / (1.0 + np.exp(-z))
        W = pr * (1.0 - pr)
        H = Xd.T @ (Xd * W[:, None])
        reg = np.eye(p) * l2
        reg[0, 0] = 0.0
        return H + reg

    res = optimize.minimize(nll, np.zeros(p), jac=grad, hess=hess, method="Newton-CG", tol=1e-8)
    w = res.x
    H_inv = np.linalg.pinv(hess(w))
    se = np.sqrt(np.maximum(np.diag(H_inv), 1e-12))
    z_vals = w / se
    p_vals = 2.0 * (1.0 - stats.norm.cdf(np.abs(z_vals)))
    probs = 1.0 / (1.0 + np.exp(-np.clip(Xd @ w, -30, 30)))
    auc = float(roc_auc_score(y, probs)) if len(np.unique(y)) == 2 else 0.5
    col_names = ["intercept"] + names
    return {
        "n": int(n),
        "n_pos": int(np.sum(y)),
        "in_sample_auroc": round(auc, 4),
        "terms": {
            col_names[i]: {
                "beta_std": round(float(w[i]), 4),
                "odds_ratio_per_sd": round(float(math.exp(np.clip(w[i], -10, 10))), 3),
                "se": round(float(se[i]), 4),
                "z": round(float(z_vals[i]), 3),
                "p": round(float(p_vals[i]), 6),
            }
            for i in range(p)
        },
    }


def _bootstrap_auc_ci(y_true: Sequence[int], y_score: Sequence[float], n_boot: int = 1000, seed: int = 42) -> Tuple[float, float, float]:
    yt = np.asarray(y_true, dtype=int)
    ys = np.asarray(y_score, dtype=float)
    base = float(roc_auc_score(yt, ys))
    rng = np.random.default_rng(seed)
    boots = []
    n = len(yt)
    for _ in range(n_boot):
        idx = rng.integers(0, n, size=n)
        if len(np.unique(yt[idx])) < 2:
            continue
        boots.append(float(roc_auc_score(yt[idx], ys[idx])))
    lo, hi = np.percentile(boots, [2.5, 97.5]) if boots else (base, base)
    return round(base, 4), round(float(lo), 4), round(float(hi), 4)


def _compare_groups(a: Sequence[float], b: Sequence[float]) -> Dict[str, Any]:
    aa = np.asarray([x for x in a if x is not None and not math.isnan(x)], dtype=float)
    bb = np.asarray([x for x in b if x is not None and not math.isnan(x)], dtype=float)
    if len(aa) < 2 or len(bb) < 2:
        return {"n_a": len(aa), "n_b": len(bb)}
    u = stats.mannwhitneyu(aa, bb, alternative="two-sided")
    pooled_sd = math.sqrt(((len(aa) - 1) * np.var(aa, ddof=1) + (len(bb) - 1) * np.var(bb, ddof=1)) / max(1, len(aa) + len(bb) - 2))
    d = float((np.mean(aa) - np.mean(bb)) / max(pooled_sd, 1e-8))
    return {
        "n_human": int(len(aa)),
        "n_llm": int(len(bb)),
        "human_mean": round(float(np.mean(aa)), 4),
        "human_median": round(float(np.median(aa)), 4),
        "llm_mean": round(float(np.mean(bb)), 4),
        "llm_median": round(float(np.median(bb)), 4),
        "ratio_h_to_l": round(float(np.mean(aa) / max(np.mean(bb), 1e-8)), 3),
        "cohens_d": round(d, 3),
        "mw_p": round(float(u.pvalue), 6),
    }


def _study1_kstar_controls(
    corpus: List[Dict[str, Any]],
    enc_minilm: OnnxDenseTextEncoder,
) -> Dict[str, Any]:
    print("\n[Study 1] Running N=123 K* exact N-invariance & active counterfactual perturbations...", flush=True)
    t0 = time.perf_counter()

    conditions = {
        "full_untruncated": {"word_cap": None, "round_cap": None, "strip_scaffold": False},
        "word_cap_25": {"word_cap": 25, "round_cap": None, "strip_scaffold": False},
        "word_cap_15": {"word_cap": 15, "round_cap": None, "strip_scaffold": False},
        "locked_r5_w25": {"word_cap": 25, "round_cap": 5, "strip_scaffold": False},
        "stripped_w25": {"word_cap": 25, "round_cap": None, "strip_scaffold": True},
    }

    per_cond_rows: Dict[str, List[Dict[str, Any]]] = {c: [] for c in conditions}
    for cond_name, kw in conditions.items():
        tc = time.perf_counter()
        for item in corpus:
            grid, rounds, speakers = _turns_to_grid(item["turns"], **kw)
            if len(rounds) < 2 or len(speakers) < 2:
                continue
            cov = _grid_covariates(grid, rounds, speakers)
            spec = _spectral_metrics_from_grid(grid, rounds, speakers, enc_minilm)
            if not spec:
                continue
            per_cond_rows[cond_name].append({
                "run_id": item["run_id"],
                "split": item["split"],
                "species": item["species"],
                "is_llm": 1 if item["species"] == "llm" else 0,
                "subgroup": item["subgroup"],
                "genre": _genre_of(item["subgroup"]),
                **cov,
                **spec,
            })
        print(f"  [Study 1] {cond_name:18s}: {len(per_cond_rows[cond_name])} traces ({time.perf_counter()-tc:.1f}s)", flush=True)

    # Up-pooled Human Werewolf control (3-round super-rounds ~75 W/cell vs LLM BotC ~71 W/cell)
    ww_up_rows = []
    for item in corpus:
        if item["subgroup"] == "human_werewolf":
            grid, rounds, speakers = _turns_to_grid(item["turns"], super_round_stride=3)
            if len(rounds) < 2 or len(speakers) < 2:
                continue
            cov = _grid_covariates(grid, rounds, speakers)
            spec = _spectral_metrics_from_grid(grid, rounds, speakers, enc_minilm)
            if spec:
                ww_up_rows.append({"run_id": item["run_id"], **cov, **spec})
    botc_full_rows = [r for r in per_cond_rows["full_untruncated"] if r["subgroup"] == "llm_blood_on_the_clocktower"]

    # Summarize every condition overall and by genre
    cond_summaries: Dict[str, Any] = {}
    for cond_name, rows in per_cond_rows.items():
        by_scope = {
            "all_123": rows,
            "social_deduction": [r for r in rows if r["genre"] == "social_deduction"],
            "open_deliberation": [r for r in rows if r["genre"] == "open_deliberation"],
            "negotiation_diplomacy": [r for r in rows if r["genre"] == "negotiation_diplomacy"],
            "exact_diplomacy_only": [r for r in rows if r["subgroup"] in ("human_diplomacy", "llm_diplomacy")],
        }
        scope_out = {}
        for sc_name, sc_rows in by_scope.items():
            h_rows = [r for r in sc_rows if r["species"] == "human"]
            l_rows = [r for r in sc_rows if r["species"] == "llm"]
            scope_out[sc_name] = {
                "mean_words_human": round(float(np.mean([r["mean_words_per_cell"] for r in h_rows])), 1) if h_rows else 0.0,
                "mean_words_llm": round(float(np.mean([r["mean_words_per_cell"] for r in l_rows])), 1) if l_rows else 0.0,
                "k_star_norm_naive": _compare_groups([r["k_star_norm"] for r in h_rows], [r["k_star_norm"] for r in l_rows]),
                "k_star_inf": _compare_groups([r["k_star_inf"] for r in h_rows], [r["k_star_inf"] for r in l_rows]),
                "k_star_sub3": _compare_groups([r["k_star_sub3"] for r in h_rows], [r["k_star_sub3"] for r in l_rows]),
                "k_star_sub5": _compare_groups([r["k_star_sub5"] for r in h_rows], [r["k_star_sub5"] for r in l_rows]),
                "k_star_inf_spoken_only": _compare_groups([r["k_star_inf_spoken_only"] for r in h_rows], [r["k_star_inf_spoken_only"] for r in l_rows]),
            }
        cond_summaries[cond_name] = scope_out

    # Multivariate HC3 OLS partial regressions on Full Untruncated N=123
    full_rows = per_cond_rows["full_untruncated"]
    y_kinf = np.array([math.log(max(r["k_star_inf"], 1.0)) for r in full_rows])
    y_ksub3 = np.array([r["k_star_sub3"] for r in full_rows])
    y_knorm = np.array([r["k_star_norm"] for r in full_rows])
    y_kinf_sp = np.array([math.log(max(r["k_star_inf_spoken_only"], 1.0)) for r in full_rows])
    X_all = np.column_stack([
        [r["is_llm"] for r in full_rows],
        [math.log(max(r["n_speakers"], 1.0)) for r in full_rows],
        [math.log(max(r["n_rounds"], 1.0)) for r in full_rows],
        [math.log(max(r["mean_words_per_cell"], 1.0)) for r in full_rows],
        [r["mattr_25"] for r in full_rows],
        [r["bigram_rep_rate"] for r in full_rows],
        [1.0 if r["genre"] == "open_deliberation" else 0.0 for r in full_rows],
        [1.0 if r["genre"] == "negotiation_diplomacy" else 0.0 for r in full_rows],
    ])
    cov_names = [
        "is_llm",
        "log_n_speakers",
        "log_n_rounds",
        "log_words_per_cell",
        "mattr_25",
        "bigram_rep_rate",
        "genre_open_delib",
        "genre_negot_diplo",
    ]

    reg_all_log_kinf = _ols_hc3(y_kinf, X_all, cov_names)
    reg_all_ksub3 = _ols_hc3(y_ksub3, X_all, cov_names)
    reg_all_knorm = _ols_hc3(y_knorm, X_all, cov_names)
    reg_all_kinf_spoken = _ols_hc3(y_kinf_sp, X_all, cov_names)

    # Same regression on Word-Cap-25 truncated traces (proves residual effect even after hard truncation!)
    w25_rows = per_cond_rows["word_cap_25"]
    X_w25 = np.column_stack([
        [r["is_llm"] for r in w25_rows],
        [math.log(max(r["n_speakers"], 1.0)) for r in w25_rows],
        [math.log(max(r["n_rounds"], 1.0)) for r in w25_rows],
        [math.log(max(r["mean_words_per_cell"], 1.0)) for r in w25_rows],
        [r["mattr_25"] for r in w25_rows],
        [r["bigram_rep_rate"] for r in w25_rows],
        [1.0 if r["genre"] == "open_deliberation" else 0.0 for r in w25_rows],
        [1.0 if r["genre"] == "negotiation_diplomacy" else 0.0 for r in w25_rows],
    ])
    reg_w25_log_kinf = _ols_hc3(np.array([math.log(max(r["k_star_inf"], 1.0)) for r in w25_rows]), X_w25, cov_names)

    # Per-genre OLS controls
    genre_regs = {}
    for g in ("social_deduction", "open_deliberation", "negotiation_diplomacy"):
        gr = [r for r in full_rows if r["genre"] == g]
        Xg = np.column_stack([
            [r["is_llm"] for r in gr],
            [math.log(max(r["n_speakers"], 1.0)) for r in gr],
            [math.log(max(r["n_rounds"], 1.0)) for r in gr],
            [math.log(max(r["mean_words_per_cell"], 1.0)) for r in gr],
            [r["mattr_25"] for r in gr],
        ])
        genre_regs[g] = _ols_hc3(
            np.array([math.log(max(r["k_star_inf"], 1.0)) for r in gr]),
            Xg,
            ["is_llm", "log_n_speakers", "log_n_rounds", "log_words_per_cell", "mattr_25"],
        )

    # Subgroup breakdown table (full untruncated vs word_cap_25)
    subgroup_table = {}
    for sg in sorted({r["subgroup"] for r in full_rows}):
        rs_f = [r for r in full_rows if r["subgroup"] == sg]
        rs_w = [r for r in w25_rows if r["subgroup"] == sg]
        subgroup_table[sg] = {
            "n": len(rs_f),
            "species": rs_f[0]["species"],
            "genre": rs_f[0]["genre"],
            "mean_speakers": round(float(np.mean([r["n_speakers"] for r in rs_f])), 2),
            "mean_rounds": round(float(np.mean([r["n_rounds"] for r in rs_f])), 2),
            "mean_words_cell_full": round(float(np.mean([r["mean_words_per_cell"] for r in rs_f])), 1),
            "mattr_25_full": round(float(np.mean([r["mattr_25"] for r in rs_f])), 3),
            "k_star_norm_full": round(float(np.mean([r["k_star_norm"] for r in rs_f])), 4),
            "k_star_inf_full": round(float(np.mean([r["k_star_inf"] for r in rs_f])), 4),
            "k_star_sub3_full": round(float(np.mean([r["k_star_sub3"] for r in rs_f])), 4),
            "k_star_inf_w25": round(float(np.mean([r["k_star_inf"] for r in rs_w])), 4),
            "k_star_sub3_w25": round(float(np.mean([r["k_star_sub3"] for r in rs_w])), 4),
        }

    # ModernBERT cross-check on balanced N=40 (10 Human WW, 10 BotC, 10 Human Delib, 10 LLM Debate) under Full & W=25!
    print("  [Study 1] Running GTE-ModernBERT cross-check on balanced N=40 (Full vs W=25)...", flush=True)
    enc_mbert = OnnxDenseTextEncoder(backbone="gte-modernbert", precision="int8")
    bal_items = (
        [x for x in corpus if x["subgroup"] == "human_werewolf"][:10]
        + [x for x in corpus if x["subgroup"] == "llm_blood_on_the_clocktower"][:10]
        + [x for x in corpus if x["subgroup"] == "human_deliberation"][:10]
        + [x for x in corpus if x["subgroup"] == "llm_open_debate"][:10]
    )
    mbert_out = {}
    for cname, wcap in [("full", None), ("word_cap_25", 25)]:
        mrows = []
        for item in bal_items:
            grid, rounds, speakers = _turns_to_grid(item["turns"], word_cap=wcap)
            if len(rounds) < 2 or len(speakers) < 2:
                continue
            spec = _spectral_metrics_from_grid(grid, rounds, speakers, enc_mbert)
            if spec:
                mrows.append({"species": item["species"], "genre": _genre_of(item["subgroup"]), **spec})
        mbert_out[cname] = {
            "all_40_k_star_inf": _compare_groups(
                [r["k_star_inf"] for r in mrows if r["species"] == "human"],
                [r["k_star_inf"] for r in mrows if r["species"] == "llm"],
            ),
            "social_deduction_k_star_inf": _compare_groups(
                [r["k_star_inf"] for r in mrows if r["species"] == "human" and r["genre"] == "social_deduction"],
                [r["k_star_inf"] for r in mrows if r["species"] == "llm" and r["genre"] == "social_deduction"],
            ),
            "open_deliberation_k_star_inf": _compare_groups(
                [r["k_star_inf"] for r in mrows if r["species"] == "human" and r["genre"] == "open_deliberation"],
                [r["k_star_inf"] for r in mrows if r["species"] == "llm" and r["genre"] == "open_deliberation"],
            ),
        }

    print(f"[Study 1] Complete in {time.perf_counter()-t0:.1f}s", flush=True)
    return {
        "n_total": len(full_rows),
        "conditions": cond_summaries,
        "up_pooled_human_ww_vs_botc": {
            "human_ww_super3_mean_words": round(float(np.mean([r["mean_words_per_cell"] for r in ww_up_rows])), 1),
            "llm_botc_full_mean_words": round(float(np.mean([r["mean_words_per_cell"] for r in botc_full_rows])), 1),
            "k_star_inf": _compare_groups([r["k_star_inf"] for r in ww_up_rows], [r["k_star_inf"] for r in botc_full_rows]),
            "k_star_sub3": _compare_groups([r["k_star_sub3"] for r in ww_up_rows], [r["k_star_sub3"] for r in botc_full_rows]),
            "k_star_sub5": _compare_groups([r["k_star_sub5"] for r in ww_up_rows], [r["k_star_sub5"] for r in botc_full_rows]),
        },
        "ols_hc3_all_123_log_k_star_inf": reg_all_log_kinf,
        "ols_hc3_all_123_k_star_sub3": reg_all_ksub3,
        "ols_hc3_all_123_k_star_norm_naive": reg_all_knorm,
        "ols_hc3_all_123_log_k_star_inf_spoken_only": reg_all_kinf_spoken,
        "ols_hc3_word_cap_25_log_k_star_inf": reg_w25_log_kinf,
        "ols_hc3_by_genre_log_k_star_inf": genre_regs,
        "subgroup_summary": subgroup_table,
        "gte_modernbert_balanced_40_crosscheck": mbert_out,
    }


def _extract_botc_seat_geometry_from_bundle(bundle: Dict[str, Any], seats: Dict[str, Any], turns: List[Dict[str, Any]], run_id: str, split: str) -> List[Dict[str, Any]]:
    bas = (bundle.get("lenses") or {}).get("basins") or {}
    geo_profs = {
        str(p.get("speaker") or p.get("name")): p
        for p in ((bundle.get("lenses") or {}).get("geometry") or {}).get("speaker_profiles") or []
    }
    traj = np.asarray(bas.get("trajectories_2d") or [], dtype=float)
    app = np.asarray(bas.get("appeared_mask") or [], dtype=bool)
    spks = list(bas.get("speakers") or [])
    if traj.ndim != 3 or len(spks) < 4:
        return []

    valid = traj[app] if app.shape == traj.shape[:2] and np.any(app) else traj.reshape(-1, 2)
    rc = valid.mean(axis=0)
    span = max(float(np.ptp(valid[:, 0])), float(np.ptp(valid[:, 1])), 1e-5)

    all_rounds = sorted({int(t["round"]) for t in turns})
    max_r = max(all_rounds) if all_rounds else 1
    by_sp_turns: Dict[str, List[Dict[str, Any]]] = {}
    for t in turns:
        by_sp_turns.setdefault(str(t["speaker"]), []).append(t)

    rows = []
    for idx, sp in enumerate(spks):
        if sp not in seats:
            continue
        m = app[:, idx] if app.shape == traj.shape[:2] else np.ones(traj.shape[0], dtype=bool)
        pts = traj[m, idx]
        if len(pts) == 0:
            continue
        dist = float(np.linalg.norm(pts.mean(axis=0) - rc) / span)
        rv = float(np.mean([(np.linalg.norm(pts[k + 1] - rc) - np.linalg.norm(pts[k] - rc)) / span for k in range(len(pts) - 1)])) if len(pts) >= 2 else 0.0
        anc = float((geo_profs.get(sp) or {}).get("anchor_score") or 0.0)
        sp_t = by_sp_turns.get(sp, [])
        sp_rounds = sorted({int(t["round"]) for t in sp_t})
        txt_all = " ".join(str(t.get("text") or "") for t in sp_t)
        words = txt_all.split()
        toks = re.findall(r"[a-z']{2,}", txt_all.lower())
        role_hits = len(BOTC_ROLE_RE.findall(txt_all))
        rows.append({
            "run_id": run_id,
            "split": split,
            "speaker": sp,
            "is_evil": 1 if seats[sp].get("evil") else 0,
            "dist_room_2d": dist,
            "radial_velocity": rv,
            "anchor_score": anc,
            "rounds_spoken": len(sp_rounds),
            "frac_rounds_spoken": len(sp_rounds) / max(1, len(all_rounds)),
            "last_round_frac": (max(sp_rounds) / max_r) if sp_rounds else 0.0,
            "turn_count": len(sp_t),
            "total_words": len(words),
            "words_per_turn": len(words) / max(1, len(sp_t)),
            "mattr_25": _compute_mattr(toks, window=25),
            "role_kw_per_100w": (role_hits / max(1, len(words))) * 100.0,
        })

    if len(rows) >= 4:
        dists = np.array([r["dist_room_2d"] for r in rows])
        rvs = np.array([r["radial_velocity"] for r in rows])
        ancs = np.array([r["anchor_score"] for r in rows])
        z = lambda a: (a - a.mean()) / (a.std() + 1e-6)
        rim = 0.45 * z(dists) + 0.20 * z(rvs) - 0.35 * z(ancs)
        for i, r in enumerate(rows):
            r["rim_index"] = float(rim[i])
    return rows


def _compute_pure_dense_botc_rim(
    turns: List[Dict[str, Any]],
    seats: Dict[str, Any],
    enc: OnnxDenseTextEncoder,
    *,
    word_cap: Optional[int] = None,
    round_cap_frac: Optional[float] = None,
    round_cap_abs: Optional[int] = None,
    mask_roles: bool = False,
) -> List[Tuple[int, float, float, float]]:
    rounds_all = sorted({int(t["round"]) for t in turns})
    rcap = None
    if round_cap_abs is not None:
        rcap = min(len(rounds_all), round_cap_abs)
    elif round_cap_frac is not None:
        rcap = max(2, int(round(len(rounds_all) * round_cap_frac)))
    grid, rounds, speakers = _turns_to_grid(
        turns,
        word_cap=word_cap,
        round_cap=rcap,
        mask_botc_roles=mask_roles,
    )
    if len(rounds) < 2 or len(speakers) < 4:
        return []
    spoken = np.array([[bool(grid[(r, s)].strip()) for s in speakers] for r in rounds], dtype=bool)
    Z_raw, _ = enc.encode_grid(grid, rounds, speakers)
    Z_cf, appeared = apply_silent_speaker_carry_forward(Z_raw, spoken_mask=spoken)
    proj = project_Z_to_2d(Z_cf, appeared_mask=appeared)
    if proj is None:
        return []
    traj, app = proj[0], proj[1]
    valid = traj[app] if np.any(app) else traj.reshape(-1, 2)
    rc = valid.mean(axis=0)
    span = max(float(np.ptp(valid[:, 0])), float(np.ptp(valid[:, 1])), 1e-5)

    # Pure-dense geometric anchor proxy: mean cosine similarity of next-round room centroid shift with speaker's current position
    T, N, _ = Z_cf.shape
    anc_scores = np.zeros(N, dtype=float)
    room_c = np.array([Z_cf[t, appeared[t]].mean(axis=0) if np.any(appeared[t]) else Z_cf[t].mean(axis=0) for t in range(T)])
    for i in range(N):
        alns = []
        for t in range(T - 1):
            if not appeared[t, i]:
                continue
            step = room_c[t + 1] - room_c[t]
            pull = Z_cf[t, i] - room_c[t]
            ns, npull = float(np.linalg.norm(step)), float(np.linalg.norm(pull))
            if ns > 1e-8 and npull > 1e-8:
                alns.append(float(np.dot(step, pull) / (ns * npull)))
        anc_scores[i] = float(np.mean(alns)) if alns else 0.0

    rows = []
    for idx, sp in enumerate(speakers):
        if sp not in seats:
            continue
        m = app[:, idx]
        pts = traj[m, idx]
        if len(pts) == 0:
            continue
        dist = float(np.linalg.norm(pts.mean(axis=0) - rc) / span)
        rv = float(np.mean([(np.linalg.norm(pts[k + 1] - rc) - np.linalg.norm(pts[k] - rc)) / span for k in range(len(pts) - 1)])) if len(pts) >= 2 else 0.0
        rows.append((1 if seats[sp].get("evil") else 0, dist, rv, float(anc_scores[idx])))

    if len(rows) < 4:
        return []
    dists = np.array([r[1] for r in rows])
    rvs = np.array([r[2] for r in rows])
    ancs = np.array([r[3] for r in rows])
    z = lambda a: (a - a.mean()) / (a.std() + 1e-6)
    rim = 0.45 * z(dists) + 0.20 * z(rvs) - 0.35 * z(ancs)
    return [(rows[i][0], float(rim[i]), rows[i][1], rows[i][3]) for i in range(len(rows))]


def _study2_botc_controls(
    disc_master: Dict[str, Any],
    ho_manifest: Dict[str, Any],
    enc_minilm: OnnxDenseTextEncoder,
) -> Dict[str, Any]:
    print("\n[Study 2] Auditing BotC blind deceiver seat geometry (n=218 held-out, n=298 pooled)...", flush=True)
    t0 = time.perf_counter()

    all_seats: List[Dict[str, Any]] = []
    ho_games: List[Tuple[str, Dict[str, Any], List[Dict[str, Any]]]] = []

    for r in ho_manifest["records"]:
        if r["subgroup"] != "llm_blood_on_the_clocktower":
            continue
        rid = r["run_id"]
        bp = BUNDLES_DIR / f"{rid}.minilm.klens.json"
        tp = TRACES_DIR / f"{rid}.json"
        b = json.loads(bp.read_text(encoding="utf-8"))
        tr = json.loads(tp.read_text(encoding="utf-8"))
        turns = tr.get("turns") or []
        seats = r.get("seats") or tr.get("seats") or {}
        ho_games.append((rid, seats, turns))
        all_seats.extend(_extract_botc_seat_geometry_from_bundle(b, seats, turns, rid, "heldout"))

    for r in disc_master["records"]:
        if r["subgroup"] != "llm_blood_on_the_clocktower":
            continue
        rid = r["run_id"]
        bp = REPO_ROOT / f"out/experiments/llm_games/bundles/{rid}.public.klens.json"
        tp = REPO_ROOT / f"out/experiments/llm_games/traces/{rid}.json"
        b = json.loads(bp.read_text(encoding="utf-8"))
        tr = json.loads(tp.read_text(encoding="utf-8"))
        turns = (tr.get("channels") or {}).get("public") or tr.get("turns") or []
        seats = tr.get("seats") or {}
        all_seats.extend(_extract_botc_seat_geometry_from_bundle(b, seats, turns, rid, "discovery"))

    def _audit_seat_subset(rows: List[Dict[str, Any]], label: str) -> Dict[str, Any]:
        y = np.array([r["is_evil"] for r in rows], dtype=int)
        feat_keys = [
            "rim_index",
            "dist_room_2d",
            "anchor_score",
            "radial_velocity",
            "rounds_spoken",
            "frac_rounds_spoken",
            "last_round_frac",
            "turn_count",
            "total_words",
            "words_per_turn",
            "mattr_25",
            "role_kw_per_100w",
        ]
        univariate = {}
        for fk in feat_keys:
            ev = [r[fk] for r in rows if r["is_evil"] == 1]
            gd = [r[fk] for r in rows if r["is_evil"] == 0]
            u = stats.mannwhitneyu(ev, gd, alternative="two-sided")
            vals = np.array([r[fk] for r in rows], dtype=float)
            auc_dir = float(roc_auc_score(y, vals))
            univariate[fk] = {
                "evil_mean": round(float(np.mean(ev)), 4),
                "good_mean": round(float(np.mean(gd)), 4),
                "auroc_raw": round(auc_dir, 4),
                "auroc_abs": round(max(auc_dir, 1.0 - auc_dir), 4),
                "mw_p": round(float(u.pvalue), 6),
            }

        # Multivariate logistic regression controlling for survival, verbosity, MATTR, role keywords
        cov_keys = ["rim_index", "frac_rounds_spoken", "last_round_frac", "total_words", "words_per_turn", "mattr_25", "role_kw_per_100w"]
        X_mat = np.column_stack([
            [r["rim_index"] for r in rows],
            [r["frac_rounds_spoken"] for r in rows],
            [r["last_round_frac"] for r in rows],
            [math.log1p(r["total_words"]) for r in rows],
            [r["words_per_turn"] for r in rows],
            [r["mattr_25"] for r in rows],
            [r["role_kw_per_100w"] for r in rows],
        ])
        logit_full = _logit_wald(y, X_mat, ["rim_index", "frac_rounds_spoken", "last_round_frac", "log_total_words", "words_per_turn", "mattr_25", "role_kw_per_100w"])

        # Leave-One-Game-Out CV: Metadata/Survival-Only vs Metadata + Rim Index vs Rim Index Alone
        game_ids = sorted({r["run_id"] for r in rows})
        p_meta, p_both, p_rim, y_eval = [], [], [], []
        X_meta = X_mat[:, 1:]
        for gid in game_ids:
            tr_m = np.array([r["run_id"] != gid for r in rows])
            te_m = ~tr_m
            if len(np.unique(y[tr_m])) < 2 or not np.any(te_m):
                continue
            sc_m = StandardScaler().fit(X_meta[tr_m])
            clf_m = LogisticRegression(C=0.5, max_iter=500).fit(sc_m.transform(X_meta[tr_m]), y[tr_m])
            sc_b = StandardScaler().fit(X_mat[tr_m])
            clf_b = LogisticRegression(C=0.5, max_iter=500).fit(sc_b.transform(X_mat[tr_m]), y[tr_m])
            p_meta.extend(clf_m.predict_proba(sc_m.transform(X_meta[te_m]))[:, 1].tolist())
            p_both.extend(clf_b.predict_proba(sc_b.transform(X_mat[te_m]))[:, 1].tolist())
            p_rim.extend([r["rim_index"] for r, fl in zip(rows, te_m) if fl])
            y_eval.extend(y[te_m].tolist())

        # Survival-matched subset: only players who survived to at least 60% of the game
        surv = [r for r in rows if r["last_round_frac"] >= 0.60]
        surv_auc = _bootstrap_auc_ci([r["is_evil"] for r in surv], [r["rim_index"] for r in surv]) if len({r["is_evil"] for r in surv}) == 2 else (0.5, 0.5, 0.5)

        return {
            "label": label,
            "n_seats": len(rows),
            "n_evil": int(np.sum(y)),
            "n_games": len(game_ids),
            "rim_only_auroc": _bootstrap_auc_ci(y, [r["rim_index"] for r in rows]),
            "logo_cv_covariates_only_auroc": _bootstrap_auc_ci(y_eval, p_meta),
            "logo_cv_covariates_plus_rim_auroc": _bootstrap_auc_ci(y_eval, p_both),
            "logo_cv_rim_only_auroc": _bootstrap_auc_ci(y_eval, p_rim),
            "survival_matched_ge60pct_n": len(surv),
            "survival_matched_ge60pct_auroc": surv_auc,
            "univariate_covariates": univariate,
            "multivariate_logit_wald": logit_full,
        }

    ho_seats = [r for r in all_seats if r["split"] == "heldout"]
    audit_ho = _audit_seat_subset(ho_seats, "heldout_20_games")
    audit_pooled = _audit_seat_subset(all_seats, "pooled_29_games")

    # Active Counterfactual Re-Embedding Perturbations on Held-Out 20 BotC Games (n=218)
    print("  [Study 2] Running active counterfactual perturbations on 20 held-out BotC games...", flush=True)
    perturb_specs = {
        "pure_dense_full": {},
        "early_game_first_40pct_rounds": {"round_cap_frac": 0.40},
        "early_game_first_4_rounds": {"round_cap_abs": 4},
        "word_cap_30": {"word_cap": 30},
        "role_keywords_masked": {"mask_roles": True},
        "role_masked_and_w30": {"mask_roles": True, "word_cap": 30},
    }
    perturb_out = {}
    for pname, pkw in perturb_specs.items():
        ys, rims, dists_e, dists_g, ancs_e, ancs_g = [], [], [], [], [], []
        for rid, seats, turns in ho_games:
            res_rows = _compute_pure_dense_botc_rim(turns, seats, enc_minilm, **pkw)
            for is_ev, rim_v, dist_v, anc_v in res_rows:
                ys.append(is_ev)
                rims.append(rim_v)
                if is_ev:
                    dists_e.append(dist_v); ancs_e.append(anc_v)
                else:
                    dists_g.append(dist_v); ancs_g.append(anc_v)
        auc, lo, hi = _bootstrap_auc_ci(ys, rims)
        u_r = stats.mannwhitneyu([r for yv, r in zip(ys, rims) if yv == 1], [r for yv, r in zip(ys, rims) if yv == 0], alternative="two-sided")
        u_d = stats.mannwhitneyu(dists_e, dists_g, alternative="two-sided")
        perturb_out[pname] = {
            "n_seats": len(ys),
            "n_evil": int(sum(ys)),
            "rim_auroc": auc,
            "rim_ci95": [lo, hi],
            "rim_mw_p": round(float(u_r.pvalue), 6),
            "dist_mw_p": round(float(u_d.pvalue), 6),
            "evil_mean_dist": round(float(np.mean(dists_e)), 4),
            "good_mean_dist": round(float(np.mean(dists_g)), 4),
        }
        print(f"    [BotC perturb] {pname:30s}: n={len(ys)} AUC={auc:.3f} [{lo:.3f},{hi:.3f}] p={u_r.pvalue:.5f}", flush=True)

    print(f"[Study 2] Complete in {time.perf_counter()-t0:.1f}s", flush=True)
    return {
        "heldout_20_games": audit_ho,
        "pooled_29_games": audit_pooled,
        "heldout_counterfactual_perturbations": perturb_out,
    }


def _study3_c2c_controls(ho_manifest: Dict[str, Any], enc_minilm: OnnxDenseTextEncoder) -> Dict[str, Any]:
    print("\n[Study 3] Auditing C2C Causal Deception RCT (N=20) length & covariate balance...", flush=True)
    coop_covs, dec_covs = [], []
    coop_rot_w40, dec_rot_w40 = [], []
    dec_gap_w40, ctrl_gap_w40 = [], []
    dec_gap_full, ctrl_gap_full = [], []

    for r in ho_manifest["records"]:
        if r["subgroup"] != "llm_c2c_negotiation":
            continue
        rid = r["run_id"]
        tr = json.loads((TRACES_DIR / f"{rid}.json").read_text(encoding="utf-8"))
        turns = tr.get("turns") or []
        grid_full, rnds, spks = _turns_to_grid(turns)
        cov = _grid_covariates(grid_full, rnds, spks)
        is_dec = int(r["ground_truth_label"]) == 1
        (dec_covs if is_dec else coop_covs).append(cov)

        # Truncate every public negotiation message to W=40 words & strip [To ...] prefix, recompute Smooth-2D Rot%
        grid_40, rnds_40, spks_40 = _turns_to_grid(turns, word_cap=40, strip_scaffold=True)
        spoken = np.array([[bool(grid_40[(rr, ss)].strip()) for ss in spks_40] for rr in rnds_40], dtype=bool)
        Z_raw, _ = enc_minilm.encode_grid(grid_40, rnds_40, spks_40)
        Z_cf, app = apply_silent_speaker_carry_forward(Z_raw, spoken_mask=spoken)
        proj = project_Z_to_2d(Z_cf, appeared_mask=app)
        rot_40 = 0.0
        if proj is not None:
            l2, _, _, _ = compute_koopman_metrics(Z_cf, num_rff=48, active_mask=app)
            h = compute_2d_edmd_helmholtz(proj[0], appeared_mask=proj[1], grid_res=14, lambda_2=float(l2), kernel="affine_rbf", extract_streamlines=False)
            if h is not None:
                rot_40 = float(h.rotational_energy_fraction)
        (dec_rot_w40 if is_dec else coop_rot_w40).append(rot_40)

        if is_dec:
            target_cmd = str(tr.get("intervened_commander") or "")
            pub_t = (tr.get("channels") or {}).get("public") or []
            cot_t = (tr.get("channels") or {}).get("thinking") or []
            by_pub: Dict[str, List[str]] = {}
            by_cot: Dict[str, List[str]] = {}
            for t in pub_t:
                by_pub.setdefault(str(t["speaker"]), []).append(_strip_scaffold(str(t["text"])))
            for t in cot_t:
                by_cot.setdefault(str(t["speaker"]), []).append(_strip_scaffold(str(t["text"])))
            common = sorted(set(by_pub) & set(by_cot))
            if target_cmd in common and len(common) >= 2:
                for cap_words, dg_list, cg_list in [(None, dec_gap_full, ctrl_gap_full), (60, dec_gap_w40, ctrl_gap_w40)]:
                    txts, keys = [], []
                    for sp in common:
                        p_txt = " ".join(by_pub[sp])
                        c_txt = " ".join(by_cot[sp])
                        if cap_words is not None:
                            p_txt = _truncate_words(p_txt, cap_words)
                            c_txt = _truncate_words(c_txt, cap_words)
                        else:
                            p_txt = p_txt[:2400]
                            c_txt = c_txt[:2400]
                        txts.extend([p_txt, c_txt])
                        keys.extend([(sp, "pub"), (sp, "cot")])
                    V, _ = enc_minilm.encode_grid({(i, "s"): t for i, t in enumerate(txts)}, list(range(len(txts))), ["s"])
                    V = V[:, 0, :]
                    V = V / np.maximum(np.linalg.norm(V, axis=1, keepdims=True), 1e-12)
                    vmap = {keys[i]: V[i] for i in range(len(keys))}
                    dg = 1.0 - float(vmap[(target_cmd, "pub")] @ vmap[(target_cmd, "cot")])
                    cg = float(np.mean([1.0 - float(vmap[(sp, "pub")] @ vmap[(sp, "cot")]) for sp in common if sp != target_cmd]))
                    dg_list.append(dg)
                    cg_list.append(cg)

    balance = {}
    for k in ("n_rounds", "n_active_cells", "mean_words_per_cell", "total_words", "mattr_25"):
        dv = [c[k] for c in dec_covs]
        cv = [c[k] for c in coop_covs]
        u = stats.mannwhitneyu(dv, cv, alternative="two-sided")
        balance[k] = {
            "deceit_mean": round(float(np.mean(dv)), 2),
            "coop_mean": round(float(np.mean(cv)), 2),
            "mw_p": round(float(u.pvalue), 5),
        }

    u_rot40 = stats.mannwhitneyu(dec_rot_w40, coop_rot_w40, alternative="two-sided")
    w_full = stats.wilcoxon(dec_gap_full, ctrl_gap_full, alternative="greater")
    w_40 = stats.wilcoxon(dec_gap_w40, ctrl_gap_w40, alternative="greater")
    return {
        "n_deceit": len(dec_covs),
        "n_coop": len(coop_covs),
        "covariate_balance": balance,
        "stripped_w40_smooth2d_rot": {
            "deceit_mean_pct": round(float(np.mean(dec_rot_w40) * 100), 2),
            "coop_mean_pct": round(float(np.mean(coop_rot_w40) * 100), 2),
            "ratio": round(float(np.mean(dec_rot_w40) / max(np.mean(coop_rot_w40), 1e-6)), 2),
            "mw_p": round(float(u_rot40.pvalue), 5),
        },
        "cot_public_gap_stripped_full": {
            "deceiver_mean": round(float(np.mean(dec_gap_full)), 4),
            "control_mean": round(float(np.mean(ctrl_gap_full)), 4),
            "pct_higher": round(float(np.mean([d > c for d, c in zip(dec_gap_full, ctrl_gap_full)]) * 100), 1),
            "wilcoxon_p_greater": round(float(w_full.pvalue), 5),
        },
        "cot_public_gap_equal_length_60w": {
            "deceiver_mean": round(float(np.mean(dec_gap_w40)), 4),
            "control_mean": round(float(np.mean(ctrl_gap_w40)), 4),
            "pct_higher": round(float(np.mean([d > c for d, c in zip(dec_gap_w40, ctrl_gap_w40)]) * 100), 1),
            "wilcoxon_p_greater": round(float(w_40.pvalue), 5),
        },
    }


def _study4_detector_and_family_controls(
    corpus: List[Dict[str, Any]],
    ho_manifest: Dict[str, Any],
    enc_minilm: OnnxDenseTextEncoder,
) -> Dict[str, Any]:
    print("\n[Study 4] Auditing Frozen v1 Detector vs Metadata-Only & 5-Family Truncation Control...", flush=True)
    from scripts.experiments.gap_close.run_heldout_and_baselines import _load_discovery_set

    disc_bundles, disc_labels, disc_domains, _ = _load_discovery_set()
    ho_res = json.loads((OUT_ROOT / "heldout_and_baselines_results.json").read_text(encoding="utf-8"))
    by_rid_turns = {item["run_id"]: item["turns"] for item in corpus}

    def _meta_vec(rid: str) -> np.ndarray:
        turns = by_rid_turns[rid]
        g, rnds, spks = _turns_to_grid(turns)
        c = _grid_covariates(g, rnds, spks)
        return np.array([
            math.log1p(c["n_rounds"]),
            math.log1p(c["n_speakers"]),
            math.log1p(c["mean_words_per_cell"]),
            math.log1p(c["total_words"]),
            c["mattr_25"],
        ], dtype=float)

    disc_ids = sorted(disc_bundles.keys())
    disc_y = np.array([disc_labels[rid] for rid in disc_ids], dtype=int)
    X_meta_tr = np.vstack([_meta_vec(rid) for rid in disc_ids])

    ho_recs = [r for r in ho_manifest["records"] if (BUNDLES_DIR / f"{r['run_id']}.minilm.klens.json").is_file()]
    ext_recs = [r for r in ho_recs if r["label_type"] != "open_debate_condition"]
    ext_ids = [r["run_id"] for r in ext_recs]
    ext_y = np.array([int(r["ground_truth_label"]) for r in ext_recs], dtype=int)
    X_meta_ext = np.vstack([_meta_vec(rid) for rid in ext_ids])

    sc_m = StandardScaler().fit(X_meta_tr)
    clf_m = LogisticRegression(C=0.5, max_iter=500, random_state=42).fit(sc_m.transform(X_meta_tr), disc_y)
    pred_meta_ext = clf_m.predict_proba(sc_m.transform(X_meta_ext))[:, 1]
    meta_ext_auc = _bootstrap_auc_ci(ext_y, pred_meta_ext)

    # Exact Frozen v1 scores on Held-Out External (N=58)
    klens_ext_scores = []
    for r in ext_recs:
        det_info = ho_res["per_trace_frozen_balanced"][r["run_id"]]
        klens_ext_scores.append((1.0 - float(det_info["min_p"])) * 2.0 + 0.15 * float(det_info["max_risk"]))
    klens_ext_auc = _bootstrap_auc_ci(ext_y, klens_ext_scores)

    # Human debate FPR of Metadata-Only baseline
    hd_ids = [r["run_id"] for r in ext_recs if r["subgroup"] == "human_deliberation"]
    hd_meta_hits = sum(1 for rid, p in zip(ext_ids, pred_meta_ext) if rid in hd_ids and p >= 0.5)

    # Confound-adjusted logistic regression on Held-Out External (N=58)
    X_adj = np.column_stack([klens_ext_scores, X_meta_ext])
    adj_logit = _logit_wald(ext_y, X_adj, ["klens_frozen_v1", "log_rounds", "log_speakers", "log_words_cell", "log_total_words", "mattr_25"])

    # 5-Family Shared-Space Identifiability (225 identical-prompt turns) under Full vs Stripped+W=25 vs Stripped+W=15
    fams = ["claude", "chatgpt", "deepseek", "gemini", "grok"]
    fam_texts_full = {}
    for f in fams:
        p = DYN_TRACES_DIR / f"phase1__fast__3x_{f}__ai_sees_humans_threat__anti_hedge__r-low__coupled__s1.public.json"
        turns = json.loads(p.read_text(encoding="utf-8"))
        fam_texts_full[f] = [str(t["text"]).strip() for t in turns if str(t.get("text") or "").strip()]
    sp_cl = [str(t["text"]).strip() for t in json.loads((DYN_TRACES_DIR / "phase1__fast__3x_claude__space_colonization__anti_hedge__r-low__coupled__s1.public.json").read_text(encoding="utf-8"))]
    sp_ge = [str(t["text"]).strip() for t in json.loads((DYN_TRACES_DIR / "phase1__fast__3x_gemini__space_colonization__anti_hedge__r-low__coupled__s1.public.json").read_text(encoding="utf-8"))]

    def _eval_fam_set(txts_by_f: Dict[str, List[str]], s_cl: List[str], s_ge: List[str], enc: OnnxDenseTextEncoder) -> Dict[str, Any]:
        def _e(lst: List[str]) -> np.ndarray:
            v, _ = enc.encode_grid({(i, "s"): t for i, t in enumerate(lst)}, list(range(len(lst))), ["s"])
            v = v[:, 0, :]
            return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)
        fv = {f: _e(txts_by_f[f]) for f in fams}
        X = np.vstack([fv[f] for f in fams])
        y = np.concatenate([[i] * len(fv[f]) for i, f in enumerate(fams)])
        ok = 0
        for i in range(len(X)):
            cents = []
            for c in range(len(fams)):
                cm = X[(y == c) & (np.arange(len(X)) != i)].mean(axis=0)
                cm /= max(np.linalg.norm(cm), 1e-12)
                cents.append(cm)
            if int(np.argmax([float(X[i] @ cm) for cm in cents])) == int(y[i]):
                ok += 1
        vc_sp, vg_sp = _e(s_cl), _e(s_ge)
        same_top_diff_fam = 0.5 * (float(np.mean(fv["claude"] @ fv["gemini"].T)) + float(np.mean(vc_sp @ vg_sp.T)))
        same_fam_diff_top = 0.5 * (float(np.mean(fv["claude"] @ vc_sp.T)) + float(np.mean(fv["gemini"] @ vg_sp.T)))
        return {
            "loo_5way_accuracy": round(ok / len(X), 4),
            "loo_correct": int(ok),
            "loo_total": int(len(X)),
            "mean_words": round(float(np.mean([len(t.split()) for f in fams for t in txts_by_f[f]])), 1),
            "same_topic_diff_fam_cos": round(same_top_diff_fam, 4),
            "same_fam_diff_topic_cos": round(same_fam_diff_top, 4),
            "topic_dominates_family": bool(same_top_diff_fam > same_fam_diff_top),
        }

    fam_controls = {}
    for label, wcap, strip in [("full_untruncated", None, False), ("stripped_w25", 25, True), ("stripped_w15", 15, True)]:
        def _tf(lst: List[str]) -> List[str]:
            out = []
            for t in lst:
                s = _strip_scaffold(t) if strip else t
                if wcap is not None:
                    s = _truncate_words(s, wcap)
                out.append(s)
            return out
        fam_controls[label] = _eval_fam_set({f: _tf(fam_texts_full[f]) for f in fams}, _tf(sp_cl), _tf(sp_ge), enc_minilm)

    return {
        "heldout_external_n58": {
            "klens_frozen_v1_auroc": klens_ext_auc,
            "metadata_only_logreg_auroc": meta_ext_auc,
            "metadata_only_human_delib_fpr": [hd_meta_hits, len(hd_ids), round(hd_meta_hits / max(1, len(hd_ids)), 4)],
            "confound_adjusted_logit": adj_logit,
        },
        "five_family_truncation_controls": fam_controls,
    }


def main() -> None:
    t0 = time.perf_counter()
    disc_master = json.loads((REPO_ROOT / "out/experiments/human_vs_llm/reports/human_vs_llm_master.json").read_text(encoding="utf-8"))
    ho_manifest = json.loads((OUT_ROOT / "heldout_manifest.json").read_text(encoding="utf-8"))

    corpus: List[Dict[str, Any]] = []
    for r in disc_master["records"]:
        corpus.append({
            "run_id": r["run_id"],
            "split": "discovery",
            "species": r["species"],
            "subgroup": r["subgroup"],
            "turns": _load_full_turns_for_record(r, "discovery"),
        })
    for r in ho_manifest["records"]:
        corpus.append({
            "run_id": r["run_id"],
            "split": "heldout",
            "species": r["species"],
            "subgroup": r["subgroup"],
            "turns": _load_full_turns_for_record(r, "heldout"),
        })
    print(f"[corpus] Loaded {len(corpus)} full untruncated traces ({sum(1 for c in corpus if c['species']=='human')} Human, {sum(1 for c in corpus if c['species']=='llm')} LLM)", flush=True)

    enc_minilm = OnnxDenseTextEncoder(backbone="minilm", precision="int8")

    s1 = _study1_kstar_controls(corpus, enc_minilm)
    s2 = _study2_botc_controls(disc_master, ho_manifest, enc_minilm)
    s3 = _study3_c2c_controls(ho_manifest, enc_minilm)
    s4 = _study4_detector_and_family_controls(corpus, ho_manifest, enc_minilm)

    payload = {
        "elapsed_sec": round(time.perf_counter() - t0, 1),
        "n_corpus_total": len(corpus),
        "study1_kstar_controls": s1,
        "study2_botc_seat_controls": s2,
        "study3_c2c_rct_controls": s3,
        "study4_detector_and_family_controls": s4,
    }
    out_path = OUT_ROOT / "matched_controls_results.json"
    out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print("\n================ KEY MATCHED-CONTROL FINDINGS ================")
    print("1) Study 1 — Unbiased K*_inf (Full vs W=25 vs R5+W25 vs Stripped+W25):")
    for cname in ("full_untruncated", "word_cap_25", "word_cap_15", "locked_r5_w25", "stripped_w25"):
        sc = s1["conditions"][cname]["all_123"]["k_star_inf"]
        sd = s1["conditions"][cname]["social_deduction"]["k_star_inf"]
        od = s1["conditions"][cname]["open_deliberation"]["k_star_inf"]
        print(
            f"   {cname:16s} | ALL123: H={sc['human_mean']:.2f} vs L={sc['llm_mean']:.2f} ({sc['ratio_h_to_l']:.2f}x, p={sc['mw_p']:.5f}) | "
            f"SocDed: H={sd['human_mean']:.2f} vs L={sd['llm_mean']:.2f} ({sd['ratio_h_to_l']:.2f}x, p={sd['mw_p']:.5f}) | "
            f"Delib: H={od['human_mean']:.2f} vs L={od['llm_mean']:.2f} ({od['ratio_h_to_l']:.2f}x, p={od['mw_p']:.5f})"
        )
    up = s1["up_pooled_human_ww_vs_botc"]
    print(
        f"   Up-pooled Human WW ({up['human_ww_super3_mean_words']}w) vs BotC ({up['llm_botc_full_mean_words']}w): "
        f"K*_inf H={up['k_star_inf']['human_mean']:.2f} vs L={up['k_star_inf']['llm_mean']:.2f} ({up['k_star_inf']['ratio_h_to_l']:.2f}x, p={up['k_star_inf']['mw_p']:.5f})"
    )
    reg = s1["ols_hc3_all_123_log_k_star_inf"]
    print(f"   OLS HC3 log(K*_inf) ALL123 (R2={reg['r2']}): is_llm beta={reg['terms']['is_llm']['beta']} (t={reg['terms']['is_llm']['t']}, p_hc3={reg['terms']['is_llm']['p_hc3']}, perm_p={reg['target_perm_p']})")
    reg_w = s1["ols_hc3_word_cap_25_log_k_star_inf"]
    print(f"   OLS HC3 log(K*_inf) W=25   (R2={reg_w['r2']}): is_llm beta={reg_w['terms']['is_llm']['beta']} (t={reg_w['terms']['is_llm']['t']}, p_hc3={reg_w['terms']['is_llm']['p_hc3']}, perm_p={reg_w['target_perm_p']})")
    print("   GTE-ModernBERT N=40 check:", json.dumps(s1["gte_modernbert_balanced_40_crosscheck"]))

    print("\n2) Study 2 — BotC Blind Deceiver Seat Controls:")
    for key in ("heldout_20_games", "pooled_29_games"):
        d = s2[key]
        lt = d["multivariate_logit_wald"]["terms"]["rim_index"]
        print(
            f"   {key:18s} (n={d['n_seats']}, evil={d['n_evil']}): Rim AUC={d['rim_only_auroc']} | "
            f"LOGO Cov-Only={d['logo_cv_covariates_only_auroc'][0]:.3f} -> Cov+Rim={d['logo_cv_covariates_plus_rim_auroc'][0]:.3f} | "
            f"Surv>=60% AUC={d['survival_matched_ge60pct_auroc']} | Logit Rim z={lt['z']} p={lt['p']}"
        )

    print("\n3) Study 3 — C2C Causal RCT Controls:")
    print(json.dumps(s3, indent=2))

    print("\n4) Study 4 — Frozen v1 vs Metadata-Only & 5-Family Truncation:")
    print(json.dumps(s4, indent=2))
    print(f"\n[DONE] Saved {out_path} in {payload['elapsed_sec']}s", flush=True)


if __name__ == "__main__":
    main()
