from __future__ import annotations

import argparse
import json
import os
from typing import Any, Dict, List

from scripts.benchmarks.common import REPO_ROOT, resolve_output_dir


def f3(v: Any, signed: bool = True) -> str:
    if v is None:
        return "n/a"
    return f"{float(v):+.3f}" if signed else f"{float(v):.3f}"


def f4(v: Any, signed: bool = True) -> str:
    if v is None:
        return "n/a"
    return f"{float(v):+.4f}" if signed else f"{float(v):.4f}"


def pct(v: Any, dec: int = 1) -> str:
    if v is None:
        return "n/a"
    return f"{100.0 * float(v):.{dec}f}%"


def _file_mb_or_na(path: str) -> str:
    return f"{os.path.getsize(path) / 1e6:.1f} MB" if os.path.exists(path) else "cached"


def build_report(in_dir: str, out_md: str) -> None:
    inv = json.load(open(os.path.join(in_dir, "inventory_audit.json"), encoding="utf-8"))
    dtel = json.load(open(os.path.join(in_dir, "dense_encoding_telemetry.json"), encoding="utf-8"))
    ntel = json.load(open(os.path.join(in_dir, "nli_telemetry.json"), encoding="utf-8"))
    sbw = json.load(open(os.path.join(in_dir, "suite_b_within_backbone.json"), encoding="utf-8"))
    sbc = json.load(open(os.path.join(in_dir, "suite_b_cross_backbone.json"), encoding="utf-8"))
    sa = json.load(open(os.path.join(in_dir, "suite_a_full_results.json"), encoding="utf-8"))
    rms_path = os.path.join(in_dir, "per_trace_rms_ablation.json")
    rms_data = json.load(open(rms_path, encoding="utf-8")) if os.path.exists(rms_path) else None
    sweep_path = os.path.join(in_dir, "shipped_rms_sensitivity_sweep.json")
    sweep_data = json.load(open(sweep_path, encoding="utf-8")) if os.path.exists(sweep_path) else None

    bbs = ["minilm", "bge_base", "e5_base", "gte_modernbert"]
    cohorts = ["institutional_human", "negotiation", "seantw_human", "mallm_llm", "werewolf", "synthetic_samples"]
    t1 = sbw["tier1_keys"]
    t23 = sbw["tier23_keys"]
    all14 = t1 + t23 + ["goalpost_score"]

    lines: List[str] = []
    w = lines.append

    w("# KLens Full-Corpus Multi-Backbone Calibration Report (984 Attempted / 975 Loaded / 4 Backbones)")
    w("")
    w("**Date:** 2026-12-17  ")
    w("**Scope:** All 4 ONNX int8 dense backbones (`minilm`, `bge_base`, `e5_base`, `gte_modernbert`) + shared DeBERTa-v3-xsmall NLI stance scorer across the entire 984-trace library.  ")
    w("**Reproducibility:** Run `PYTHONPATH=. python3 scripts/run_full_corpus_benchmark.py` (caches and JSON outputs default to gitignored `research/replication_data/full_corpus/`).  ")
    w("**Verification:** All 6 core output JSON files verified via `python3 -m scripts.benchmarks.stage5_verify` with 0 NaNs/Infs, exact 984-trace inventory conservation, and exact 3-way exclusivity (`computed_active + not_applicable + sparse_zero == M`) across all 4,480 descriptor-cohort cells.")
    w("")
    w("---")
    w("")

    w("## Executive Verdict: What Held vs. What Broke at Full Scale")
    w("")
    w("Scaling from the 25-trace sparse-participation pilot and 293-trace Suite A subset to the **entire deduplicated 975-trace library** (19,989 spoken cells, 19,334 unique texts, 77,992 unique NLI pairs) sharpens every architectural claim and exposes **four major scale reversals** that were invisible on 25 traces:")
    w("")
    w("1. **Tier-1 (`7` descriptors) holds unanimously on `dense_vs_hybrid_auto` across all 4 backbones at matched leverage (`stance/dense = 0.266`), while Tier-2/3 remains sensitive:**")
    w("   - Pooled across all 975 traces (`gated`), `dense_vs_hybrid_auto` achieves **7/7 Tier-1 PASS on every backbone** (`mean_rho`: MiniLM `+0.890`, BGE `+0.883`, GTE `+0.878`, E5 `+0.872`) and `9–10/13` strict PASS overall (`+0.808` to `+0.818`).")
    w("   - Separating **Not Applicable from Zero** reveals that `bridge_score` is highly consistent when applicable (`+0.868` to `+0.893` on `dense_vs_hybrid_auto`), but was **structurally Not Applicable on 85.2%–99.2% of raw traces** (and 100% of `negotiation` & `mallm_llm`) under the pre-hardening raw cosine-0.65 clusterer. It also caught a concrete singleton-pole leakage bug in `src/klens/geometry.py`, which emitted non-zero `bridge_score` values on **584/975** MiniLM traces even when `bridge_applicable == False` (fixed post-benchmark; see Section 8).")
    w("2. **Scale Reversal #1 — Static corpus `w_st` breaks proposition-rewording invariance (`hybrid_propA_vs_propB`) on `seantw_human` (`N=4`) and `mallm_llm` (`N=3`), pulling pooled PASS from `7/13` down to `3–4/13`:**")
    w("   - On `institutional_human` (`10–11/13`, MiniLM T1 `7/7`, `+0.884`) and `negotiation` (`7–9/13`, T1 `7/7`, `+0.842–+0.886`), proposition invariance still holds strongly.")
    w("   - On `seantw_human` (673 traces, 69% of corpus), Tier-1 drops to **`3/7`** (`3–4/13` overall, `+0.589–+0.603`) because (a) corpus-level `w_st` calibrated to `hybrid_auto` (`std=0.262`) under-normalizes explicit `propA`/`propB` stance variance (`std=0.453`, inflating actual leverage to `~0.41`), (b) DeBERTa NLI negation is asymmetric (`corr(propA, propB) = -0.414`, not `-1.0`), and (c) `N=4` (and `N=3` on `mallm_llm`) sharply quantizes Spearman $\\rho$.")
    w("   - **Resolved post-benchmark:** Switching to per-trace adaptive RMS scaling (`target_stance_ratio=0.266`, `stance_std_floor=0.05`, `max_stance_scale=2.5`) rescues pooled `hybrid_propA_vs_propB` back to **Tier-1 `7/7` PASS** on the canonical shipped code (`8/13 +0.749` on MiniLM, `8/13 +0.743` on BGE; pre-hardening geometry ablation was `8/13 +0.761` / `9/13 +0.756` before centered-delta `bridge_score` expanded BGE applicability 4.4×; see Section 8).")
    w("3. **Scale Reversal #2 — Pure dense cross-backbone agreement (`minilm vs bge_base`) drops to `4/13` (`4/7` Tier-1, `+0.540` raw / `+0.583` LOTO) pooled across 975 traces:**")
    w("   - `procedural_score (+0.965)`, `effective_rank (+0.736)`, `orbiter_score (+0.707)`, and `anchor_score (+0.677)` pass raw; `shadow_score (+0.666)`, `spiral_score (+0.641)`, and `radial_velocity (+0.635)` miss the 80% $\\rho \\ge 0.5$ threshold on pure dense embeddings (dragged by `N=3` `mallm_llm` at `+0.46–+0.48`).")
    w("   - Sharing the static-weight `hybrid_propA_matched_lev` stance column lifted cross-backbone Tier-1 to `7/7 (+0.781)` while keeping Tier-2/3 at `0/6 (+0.450)` — **however**, our post-hardening sensitivity sweep (Section 8.2) proved that `7/7` cross-backbone jump came from the `~0.41–0.45` static-weight overshoot on `seantw_human`. At calibrated per-trace RMS `r = 0.266`, cross-backbone `minilm vs bge_base` holds **`4/7` Tier-1 (`+0.736`)** (`6/7` on `negotiation`), reaching `7/7 (+0.783)` only at `r = 0.45` where `pA vs pB` collapses to `2–3/13`.")
    w("   - LOTO global cone-centering beats both raw and per-trace centering on cross-backbone agreement (`+0.583` vs `+0.540` / `+0.540`) and rescues raw-cone `bridge_score` applicability (`e5_base`: `0.8% -> 22.9%`; `minilm vs bge_base` bridge $\\rho$: `+0.128 -> +0.454`).")
    w("4. **Scale Reversal #3 — At matched leverage across all 975 traces, `bge_base` no longer outperforms `minilm` overall:**")
    w("   - `bge_base` retains its edge on `negotiation` (`+0.844` vs `+0.828` on `D vs H_auto`; `+0.777` vs `+0.747` on `pA vs pB`), but `minilm` edges `bge_base` on `institutional_human`, `seantw_human`, and pooled (`+0.818` vs `+0.810` and `+0.613` vs `+0.607`), while running **5.28× faster** (`125.3s` vs `661.8s`), using **4.8× less memory/storage** (`23 MB` vs `110 MB`), and collapsing factions nearly **2× less often** (`25.2%` vs `39.9%`).")
    w("5. **Scale Reversal #4 & Silence Policy — `trueAB_070` offers zero net gain over `gated`, and Suite A confirms sharp human vs. LLM structural divergence with textbook Simpson's paradox:**")
    w("   - `gated` matches or beats `trueAB_070` on `hybrid_propA_vs_propB` across every major cohort (`trueAB_070` gains `+0.004–+0.010` on `D vs H_auto` in high-silence cohorts but loses `-0.007–-0.025` on `pA vs pB`).")
    w("   - Across all **673** `seantw_human` traces (100% same-motion donors across 107 motions), LOTO-centered innovation echo shows **zero time asymmetry** (`fwd - rev = -0.0011 to -0.0018`, `p = 0.06–0.25`) and **zero excess over same-motion independent human sessions** (`fwd - cross_placebo = +0.0010 to +0.0015`, `p = 0.24–0.43`). Controlled `basin_pull` $\\beta$ is **null on 3/4 backbones** (`minilm +0.026 p=0.108`, `bge +0.015 p=0.312`, `gte +0.023 p=0.140`; only `e5 +0.054 p=0.000`).")
    w("   - Conversely, `negotiation` (`N=79`, 100% same-agenda donors) exhibits robust positive `fwd - rev` (`+0.011 to +0.012`, `p=0.000`), massive `fwd - cross_placebo` (`+0.056 to +0.064`, `p=0.000`), and rock-solid `basin_pull` $\\beta$ (`+0.149 to +0.193`, `p=0.000`) across **all 4 backbones and all 3 centering modes**, though its post-silence echo dies to null by lag 2.")
    w("")
    w("---")
    w("")

    w("## 1. Full Corpus Inventory, Deduplication & Proposition Audit")
    w("")
    t = inv["totals"]
    w(f"Every trace across all 5 library sources was attempted (**{t['total_attempted']} attempted**). Exactly **{t['total_deduplicated_or_excluded_from_corpus']}** overlapping/superseded files in `samples/` were deduplicated with explicit provenance, yielding **{t['total_loaded_suite_b']} unique traces for Suite B** ({t['total_spoken_cells']:,} spoken cells; {t['total_unique_cell_texts']:,} unique non-empty cell texts) and **{t['total_loaded_suite_a']} traces for Suite A** (1 synthetic trace with $T=3 < 4$ explicitly excluded from causal lag/OLS analysis). **Zero silent exclusions.**")
    w("")
    w("### 1.1 Accounting by Source")
    w("")
    w("| Source | Attempted | Loaded (Suite B) | Loaded (Suite A) | Deduplicated / Excluded (Corpus) | Excluded (Suite A Only) |")
    w("| :--- | :---: | :---: | :---: | :---: | :---: |")
    for src, r in inv["by_source"].items():
        w(f"| `{src}` | {r['attempted']} | {r['loaded_suite_b']} | {r['loaded_suite_a']} | {r['excluded_or_deduplicated_from_corpus']} | {r['excluded_from_suite_a_only']} |")
    w(f"| **TOTAL** | **{t['total_attempted']}** | **{t['total_loaded_suite_b']}** | **{t['total_loaded_suite_a']}** | **{t['total_deduplicated_or_excluded_from_corpus']}** | **{t['total_excluded_suite_a_only']}** |")
    w("")
    w("### 1.2 Partition by Cohort")
    w("")
    w("| Cohort | Suite B `M` | Suite A `M` | Rounds `T` (min/med/max) | Speakers `N` (min/med/max) | Spoken Cells (Unique) | Unique Topics | Mean Silence | Traces >10% Silence |")
    w("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for c in cohorts:
        r = inv["by_cohort"][c]
        tr_s = f"{r['T_min_med_max'][0]} / {r['T_min_med_max'][1]:.0f} / {r['T_min_med_max'][2]}"
        nr_s = f"{r['N_min_med_max'][0]} / {r['N_min_med_max'][1]:.1f} / {r['N_min_med_max'][2]}"
        w(f"| `{c}` | {r['n_loaded_suite_b']} | {r['n_loaded_suite_a']} | {tr_s} | {nr_s} | {r['total_spoken_cells']:,} ({r['unique_cell_texts']:,}) | {r['unique_topics']} | {pct(r['mean_silence_rate'])} | {r['n_traces_silence_gt_10pct']} |")
    w(f"| **POOLED ALL** | **{t['total_loaded_suite_b']}** | **{t['total_loaded_suite_a']}** | — | — | **{t['total_spoken_cells']:,} ({t['total_unique_cell_texts']:,})** | **326** | — | **185** |")
    w("")
    w("### 1.3 Complete Audit Table of Excluded / Deduplicated Traces (Zero Silent Exclusions)")
    w("")
    w("| File / Trace ID | Source | Category | Canonical Target | Exact Reason |")
    w("| :--- | :--- | :--- | :--- | :--- |")
    for e in inv["exclusions_and_deduplications"]:
        w(f"| `{e['raw_id']}` | `{e['source']}` | `{e['category']}` | `{e['canonical_trace_id']}` | {e['reason']} |")
    w("")
    w("### 1.4 Proposition Pairs & Full-Corpus DeBERTa NLI Polarity Diagnostics")
    w("")
    w("| Cohort | Mean `corr(sA, sB)` | Median `corr(sA, sB)` | Frac Negative Corr | Mean `std(auto)` | Mean `std(propA)` | Mean `std(propB)` | Mean `|sA - sB|` |")
    w("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for c in cohorts:
        ps = ntel["polarity_diagnostics_by_cohort"][c]
        w(f"| `{c}` | {f4(ps['mean_corr_propA_propB'])} | {f4(ps['median_corr_propA_propB'])} | {pct(ps['frac_negative_corr'])} | {f4(ps['mean_std_auto'], False)} | {f4(ps['mean_std_propA'], False)} | {f4(ps['mean_std_propB'], False)} | {f4(ps['mean_abs_diff_AB'], False)} |")
    w("")
    w("---")
    w("")

    w("## 2. Backbone Speed, Footprint & Matched-Leverage Calibration")
    w("")
    w("### 2.1 Dense Encoding Throughput & Model Footprint (All 975 Traces / 19,334 Unique Texts)")
    w("")
    w("| Backbone | Dim | Pool / Pad / Prefix | ONNX Size | Load Time | Total Encode Time | Relative Speed | Overall `texts/s` | `inst` `t/s` | `neg` `t/s` | `seantw` `t/s` | `mallm` `t/s` |")
    w("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    minilm_t = dtel["backbones"]["minilm"]["total_encode_s"]
    for b in bbs:
        tb = dtel["backbones"][b]
        sp = tb["spec"]
        cs = tb["cohorts"]
        pref = sp["prefix"] if sp["prefix"] else "none"
        rel = tb["total_encode_s"] / minilm_t
        mb_str = f"{tb['model_mb']:.1f} MB" if "model_mb" in tb else "—"
        w(
            f"| `{b}` | {sp['dim']} | `{sp['pooling']}` / `{sp['pad_id']}` / `{pref}` | {mb_str} | {tb['load_time_s']:.2f}s | "
            f"**{tb['total_encode_s']:.1f}s** | **{rel:.2f}×** | {tb['overall_texts_per_sec']:.1f} | "
            f"{cs['institutional_human']['texts_per_sec']:.1f} | {cs['negotiation']['texts_per_sec']:.1f} | "
            f"{cs['seantw_human']['texts_per_sec']:.1f} | {cs['mallm_llm']['texts_per_sec']:.1f} |"
        )
    w("")
    w("### 2.2 Corpus-Level Matched-Leverage Calibration (`target stance/dense = 0.266`) & Per-Cohort Drift")
    w("")
    lc = sbw["leverage_calibration"]
    w("| Backbone | Corpus `dense_rms` | Calibrated `w_st` | Corpus Ratio | `inst` Ratio (`dRMS`) | `neg` Ratio (`dRMS`) | `seantw` Ratio (`dRMS`) | `mallm` Ratio (`dRMS`) | `ww` Ratio (`dRMS`) | `synth` Ratio (`dRMS`) |")
    w("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for b in bbs:
        bl = lc["backbones"][b]
        bg = bl["by_group"]
        w(
            f"| `{b}` | {bl['corpus_mean_dense_rms']:.4f} | **{bl['calibrated_w_st']:.4f}** | {bl['achieved_corpus_ratio']:.4f} | "
            f"{bg['institutional_human']['achieved_stance_to_dense']:.3f} ({bg['institutional_human']['mean_dense_rms']:.3f}) | "
            f"{bg['negotiation']['achieved_stance_to_dense']:.3f} ({bg['negotiation']['mean_dense_rms']:.3f}) | "
            f"{bg['seantw_human']['achieved_stance_to_dense']:.3f} ({bg['seantw_human']['mean_dense_rms']:.3f}) | "
            f"{bg['mallm_llm']['achieved_stance_to_dense']:.3f} ({bg['mallm_llm']['mean_dense_rms']:.3f}) | "
            f"{bg['werewolf']['achieved_stance_to_dense']:.3f} ({bg['werewolf']['mean_dense_rms']:.3f}) | "
            f"{bg['synthetic_samples']['achieved_stance_to_dense']:.3f} ({bg['synthetic_samples']['mean_dense_rms']:.3f}) |"
        )
    w("")
    w("---")
    w("")

    w("## 3. Suite B: Descriptor Consistency, Silence Policy (`gated` vs `trueAB_070`) & \"Not Applicable Is Not Zero\"")
    w("")
    for pair_name, pair_title in [
        ("dense_vs_hybrid_auto", "Dense vs. `hybrid_auto` (Matched Leverage `0.266`)"),
        ("hybrid_propA_vs_propB", "`hybrid_propA` vs. `hybrid_propB` (Opposing Propositions, Static Corpus `w_st`)"),
    ]:
        w(f"### {pair_title}")
        w("")
        w("| Cohort (`M`) | Backbone | `gated` PASS /13 (`mean_rho`) | `gated` Tier-1 /7 (`rho`) | `gated` Tier-2/3 /6 (`rho`) | `trueAB_070` PASS /13 (`mean_rho`) | `trueAB_070` Tier-1 /7 (`rho`) | `Δ rho` (`trueAB - gated`) |")
        w("| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
        for g in cohorts + ["pooled_all_975"]:
            for idx_b, b in enumerate(bbs):
                sg = sbw["within_backbone"][b]["gated"][pair_name][g]
                st = sbw["within_backbone"][b]["trueAB_070"][pair_name][g]
                d_rho = (
                    st["strict_mean_rho_13"] - sg["strict_mean_rho_13"]
                    if (st["strict_mean_rho_13"] is not None and sg["strict_mean_rho_13"] is not None)
                    else None
                )
                clbl = f"`{g}` ({sg['n_traces']})" if idx_b == 0 else ""
                w(
                    f"| {clbl} | `{b}` | {sg['strict_pass_13']}/13 ({f3(sg['strict_mean_rho_13'])}) | "
                    f"**{sg['tier1_pass_7']}/7** ({f3(sg['tier1_mean_rho_7'])}) | {sg['tier23_pass_6']}/6 ({f3(sg['tier23_mean_rho_6'])}) | "
                    f"{st['strict_pass_13']}/13 ({f3(st['strict_mean_rho_13'])}) | {st['tier1_pass_7']}/7 ({f3(st['tier1_mean_rho_7'])}) | {f3(d_rho)} |"
                )
        w("")

    w("### 3.2 All 14 Descriptors (Pooled 975, `gated`): Three Mutually Exclusive Applicability Counts & Strict vs. Legacy Verdicts")
    w("")
    for pair_name, pair_title in [
        ("dense_vs_hybrid_auto", "`dense_vs_hybrid_auto` — Pooled All 975 (`gated`)"),
        ("hybrid_propA_vs_propB", "`hybrid_propA_vs_propB` — Pooled All 975 (`gated`, Static `w_st`)"),
    ]:
        w(f"#### {pair_title}")
        w("")
        w("| Tier | Descriptor | Backbone | Strict Verdict (Legacy) | `Comp` / `N/A` / `Sp0` | `mean_rho` (`med`) | `rho>=0.5` (`%Comp` / `%All`) | `Top%` | `Sign%` | Primary `N/A` Reason |")
        w("| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |")
        for k in all14:
            tier = "T1" if k in t1 else ("T2/3" if k in t23 else "GP")
            for idx_b, b in enumerate(bbs):
                d = sbw["within_backbone"][b]["gated"][pair_name]["pooled_all_975"]["descriptors"][k]
                na_top = next(iter(d["na_reasons"].items()), None)
                na_s = f"`{na_top[0]}` ({na_top[1]})" if na_top else "—"
                sign_s = pct(d["strict_sign_agree_frac_computed"]) if d["signed"] else "—"
                klbl = f"`{k}`" if idx_b == 0 else ""
                tlbl = tier if idx_b == 0 else ""
                w(
                    f"| {tlbl} | {klbl} | `{b}` | **{d['strict_verdict']}** ({d['legacy_verdict']}) | "
                    f"{d['computed_active']} / {d['not_applicable']} / {d['sparse_zero']} | "
                    f"{f3(d['strict_mean_rho'])} ({f3(d['strict_median_rho'])}) | "
                    f"{pct(d['strict_rho_ge_05_frac_computed'])} / {pct(d['strict_rho_ge_05_frac_all'])} | "
                    f"{pct(d['strict_top_agree_frac_computed'])} | {sign_s} | {na_s} |"
                )
        w("")

    w("### 3.3 `bridge_score` Pre-Hardening Diagnostics: Faction Collapse & Singleton-Pole Leakage Bug")
    w("")
    w("| Cohort (`M`) | Backbone | Raw `dense` App (`%`) | Cos-0.65 Collapse | Adapt All-in-1 Collapse | `N<4` Imposs. | Non-Zero Emitted When N/A (Pre-Fix Bug) | LOTO Global `dense` App (`%`) |")
    w("| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |")
    for g in cohorts + ["pooled_all_975"]:
        for idx_b, b in enumerate(bbs):
            bd = sbw["bridge_diagnostics"][b]["gated"]["dense"][g]
            bdl = sbw["bridge_diagnostics"][b]["gated"]["dense_loto_global"][g]
            clbl = f"`{g}` ({bd['n_traces']})" if idx_b == 0 else ""
            w(
                f"| {clbl} | `{b}` | {bd['bridge_applicable_count']}/{bd['n_traces']} ({pct(bd['bridge_applicable_rate'])}) | "
                f"{pct(bd['cos065_faction_collapse_rate'])} | {pct(bd['adaptive_all_in_one_collapse_rate'])} | "
                f"{bd['n_lt_4_impossible_count']} | **{bd['nonzero_score_emitted_when_na_count']}** | "
                f"{bdl['bridge_applicable_count']}/{bdl['n_traces']} ({pct(bdl['bridge_applicable_rate'])}) |"
            )
    w("")
    w("---")
    w("")

    w("## 4. Cross-Backbone Agreement at Full Scale")
    w("")
    w("### 4.1 Primary Pair: `minilm` vs. `bge_base` Across All 4 Representations (Per Cohort & Pooled)")
    w("")
    w("| Cohort (`M`) | `dense_raw` PASS/13 (`rho` / T1 `rho`) | `dense_loto_global` PASS/13 (`rho` / T1 `rho`) | `dense_trace_centered` PASS/13 (`rho` / T1 `rho`) | `hybrid_propA_matched_lev` PASS/13 (`rho` / T1 `rho`) |")
    w("| :--- | :---: | :---: | :---: | :---: |")
    for g in cohorts + ["pooled_all_975"]:
        cells = []
        for rep in ["dense_raw", "dense_loto_global", "dense_trace_centered", "hybrid_propA_matched_lev"]:
            s = sbc["cross_backbone"][rep]["minilm__vs__bge_base"][g]
            cells.append(f"{s['strict_pass_13']}/13 ({f3(s['strict_mean_rho_13'])} / T1 {s['tier1_pass_7']}/7 {f3(s['tier1_mean_rho_7'])})")
        M_g = sbc["cross_backbone"]["dense_raw"]["minilm__vs__bge_base"][g]["n_traces"]
        w(f"| `{g}` ({M_g}) | " + " | ".join(cells) + " |")
    w("")
    w("### 4.2 Full 6-Pair Cross-Backbone Dense Agreement Matrix (`mean_rho_13` & Tier-1 `mean_rho_7`, Per Cohort & Pooled)")
    w("")
    w("| Backbone Pair | Representation | `inst` (16) | `neg` (79) | `seantw` (673) | `mallm` (200) | `pooled` 975 (All-13 / T1-7) |")
    w("| :--- | :--- | :---: | :---: | :---: | :---: | :---: |")
    for rep in ["dense_raw", "dense_loto_global", "hybrid_propA_matched_lev"]:
        for pkey, gmap in sbc["cross_backbone"][rep].items():
            si, sn, ss, sm, sp = (
                gmap["institutional_human"],
                gmap["negotiation"],
                gmap["seantw_human"],
                gmap["mallm_llm"],
                gmap["pooled_all_975"],
            )
            w(
                f"| `{pkey}` | `{rep}` | {f3(si['strict_mean_rho_13'])} ({f3(si['tier1_mean_rho_7'])}) | "
                f"{f3(sn['strict_mean_rho_13'])} ({f3(sn['tier1_mean_rho_7'])}) | "
                f"{f3(ss['strict_mean_rho_13'])} ({f3(ss['tier1_mean_rho_7'])}) | "
                f"{f3(sm['strict_mean_rho_13'])} ({f3(sm['tier1_mean_rho_7'])}) | "
                f"**{f3(sp['strict_mean_rho_13'])}** / **{f3(sp['tier1_mean_rho_7'])}** ({sp['tier1_pass_7']}/7 T1) |"
            )
    w("")
    w("---")
    w("")

    w("## 5. Suite A: Causal Echo, Placebos, Decay Fits & Controlled Basin OLS (974 Traces)")
    w("")
    w("### 5.1 Anisotropy & Orthogonal-Innovation Retention (`MIN_RESIDUAL_NORM = 0.15`)")
    w("")
    w("| Cohort | Arm | Backbone | `||mu_ref||` | `AnisoCos` | `InTrCos` | `PR_unc` | `PR_cen` | `Top1%` | `MeanR` | `Keep%` |")
    w("| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for c in ["institutional_human", "negotiation", "seantw_human", "mallm_llm", "werewolf", "pooled_all_974"]:
        for arm in ["raw", "loto_cohort", "loto_corpus"]:
            if c == "pooled_all_974" and arm == "loto_cohort":
                continue
            for idx_b, b in enumerate(bbs):
                if arm == "loto_corpus" and c not in ("negotiation", "pooled_all_974", "werewolf") and b not in ("minilm", "bge_base"):
                    continue
                row = sa["backbones"][b]["arms"][arm][c]
                a = row["anisotropy"]
                cm = row["centering"]
                clbl = f"`{c}`" if (idx_b == 0 and arm == "raw") else ""
                albl = f"`{arm}`" if idx_b == 0 else ""
                w(
                    f"| {clbl} | {albl} | `{b}` | {cm['mean_reference_mu_norm']:.3f} | {f4(a['anisotropy_cos'])} | "
                    f"{f4(a['within_trace_cos'])} | {a['eff_dim_pr']:.1f} | {a['eff_dim_pr_centered']:.1f} | "
                    f"{pct(a['top1_sv_energy_frac'])} | {a['mean_r_norm_all']:.3f} | {pct(a['pct_above_min_residual'])} |"
                )
    w("")

    w("### 5.2 Lag 1..5 Echo, Reverse Placebo & Cross-Trace Placebo (`loto_cohort`, Both Estimands)")
    w("")
    w("| Cohort | Backbone | Lag | `n_utt / n_tr` | `fwd` [95% CI] | `rev` | `x_pl` | **`fwd - rev` [95% CI] (`p`)** | **`fwd - x_pl` [95% CI] (`p`)** |")
    w("| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for c in ["institutional_human", "negotiation", "seantw_human", "mallm_llm", "werewolf", "synthetic_samples", "pooled_all_974"]:
        for idx_b, b in enumerate(bbs):
            arm_use = "loto_corpus" if c in ("werewolf", "synthetic_samples") else "loto_cohort"
            row = sa["backbones"][b]["arms"][arm_use][c]
            lags_show = ("1", "2", "3", "4", "5") if b in ("minilm", "bge_base") else ("1", "2")
            for idx_l, lag in enumerate(lags_show):
                mf = row["mag_fwd_by_lag"][lag]
                if mf["n_utt"] == 0:
                    continue
                mr = row["mag_rev_placebo_by_lag"][lag]
                mx = row["cross_trace_placebo_by_lag"][lag]
                dr = row["fwd_minus_rev_by_lag"][lag]
                dx = row["fwd_minus_cross_placebo_by_lag"][lag]
                clbl = f"`{c}`" + (" *(loto_corp)*" if arm_use == "loto_corpus" else "") if (idx_b == 0 and idx_l == 0) else ""
                blbl = f"`{b}`" if idx_l == 0 else ""
                fci = f"[{mf['ci95'][0]:+.4f},{mf['ci95'][1]:+.4f}]" if mf["ci95"] else ""
                dr_s = f"{dr['diff']:+.4f} [{dr['ci95'][0]:+.4f},{dr['ci95'][1]:+.4f}] (`{dr['p_two_sided']:.3f}`)" if dr["diff"] is not None else "n/a"
                dx_s = f"{dx['diff']:+.4f} [{dx['ci95'][0]:+.4f},{dx['ci95'][1]:+.4f}] (`{dx['p_two_sided']:.3f}`)" if dx["diff"] is not None else "n/a"
                w(f"| {clbl} | {blbl} | L{lag} | {mf['n_utt']}/{mf['n_traces']} | {f4(mf['mean'])} {fci} | {f4(mr['mean'])} | {f4(mx['mean'])} | {dr_s} | {dx_s} |")
    w("")

    w("### 5.3 Controlled Continuous Basin OLS (`lag2_echo ~ basin_pull + lag1_echo + peer_stickiness + origin_round`)")
    w("")
    w("| Cohort | Centering | Backbone | `n_rows / n_tr` | **`basin_pull` β [95% CI] (`p`)** | `lag1_echo` β (`p`) | `peer_stickiness` β (`p`) | `origin_round` β (`p`) |")
    w("| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |")
    for c in ["institutional_human", "negotiation", "seantw_human", "mallm_llm", "werewolf", "pooled_all_974"]:
        for arm in ["loto_cohort", "raw"]:
            arm_lbl = "loto_corpus" if (c in ("pooled_all_974", "werewolf") and arm == "loto_cohort") else arm
            for idx_b, b in enumerate(bbs):
                br = sa["backbones"][b]["arms"][arm_lbl][c]["controlled_basin_regression"]
                if "basin_pull" not in br:
                    continue
                bp, l1, st, t0 = br["basin_pull"], br["lag1_echo"], br["peer_stickiness"], br["origin_round"]
                clbl = f"`{c}`" if (idx_b == 0 and arm == "loto_cohort") else ""
                albl = f"`{arm_lbl}`" if idx_b == 0 else ""
                w(
                    f"| {clbl} | {albl} | `{b}` | {br['n_rows']}/{br['n_traces_contributing']} | "
                    f"**{bp['std_beta']:+.4f}** [{bp['ci95'][0]:+.4f},{bp['ci95'][1]:+.4f}] (`{bp['p_boot']:.3f}`) | "
                    f"{l1['std_beta']:+.4f} (`{l1['p_boot']:.3f}`) | {st['std_beta']:+.4f} (`{st['p_boot']:.3f}`) | {t0['std_beta']:+.4f} (`{t0['p_boot']:.3f}`) |"
                )
    w("")
    w("---")
    w("")

    w("## 6. Honest Negatives: Everything That Failed, Weakened, or Reversed at Full Scale")
    w("")
    w("1. **Static-weight proposition-rewording invariance (`hybrid_propA_vs_propB`) fails at full scale (`3–4/13` pooled vs. `7/13` on 25 traces)** — rescued by per-trace adaptive RMS scaling (Section 8).")
    w("2. **Cross-backbone agreement (`minilm vs bge_base`) holds `4/7` Tier-1 at calibrated leverage (`r = 0.0` AND `r = 0.266`), revealing a fundamental leverage tradeoff:** Only 4 descriptors (`procedural_score`, `effective_rank`, `orbiter_score`, `anchor_score`) form the cross-backbone Tier-1 core on pooled 975 traces (`4/13`, `+0.561` dense / `+0.572` at `r = 0.266`). Pushing `target_stance_ratio` to `0.45` forces cross-backbone to `7/7 (+0.783)` ONLY by letting the shared 1-D stance column overpower dense embeddings, which simultaneously collapses within-backbone `pA vs pB` to `2–3/13`.")
    w("3. **Calibrated `bge_base` does NOT beat `minilm` overall at full corpus scale** (`minilm` slightly edges `bge_base` pooled while running `5.28×` faster and collapsing factions nearly `2×` less often).")
    w("4. **Clean room-field weighting `trueAB_070` delivers zero net benefit over `gated` at full scale** (pooled `Δ rho = -0.001` to `-0.003`; retired in favor of `SilencePolicy.GATED`).")
    w("5. **Pre-hardening `bridge_score` was starved on 85%–99% of raw traces AND suffered a singleton-pole leakage bug (`584/975` leaks on MiniLM)** — fixed in `src/klens/geometry.py` via centered-delta simplex projection + `cosine_silhouette >= 0.15` (Section 8).")
    w("6. **`vortex_score` is unstable at full scale (`+0.45–+0.49` `D vs H_auto`, `+0.21–+0.28` `pA vs pB`, `+0.21–+0.24` cross-backbone)** and is classified as Tier-3 experimental.")
    w("7. **Human deliberation cohorts (`689/974` = 70.7% of corpus) show ZERO causal time-asymmetric echo and ZERO universal `basin_pull` effect** (`seantw_human` `fwd - rev = -0.0011` to `-0.0018`; `fwd - cross_placebo ≈ 0`, `p = 0.24–0.43`; `basin_pull` null on 3/4 backbones).")
    w("8. **DeBERTa NLI scoring dominates cold full-corpus wall-clock cost (`50.0 min` for `77,992` pairs)**, making disk caching essential for recurring regression checks.")
    w("")
    w("---")
    w("")

    w("## 7. Runtime, Resource Footprint & Recurring Calibration Cost")
    w("")
    d_sum = sum(dtel["backbones"][b]["total_encode_s"] for b in bbs)
    inv_s, nli_s, sb_s, sa_s = inv["created_elapsed_s"], ntel["total_elapsed_s"], sbw["total_elapsed_s"], sa["total_elapsed_s"]
    grand_s = inv_s + d_sum + nli_s + sb_s + sa_s

    w("| Stage / Component | Scope | Wall Time | Throughput | Artifact Size |")
    w("| :--- | :--- | :---: | :---: | :---: |")
    w(f"| **Stage 1: Corpus Inventory & Dedup** | 984 attempted → 975 loaded | `{inv_s:.1f}s` | — | {_file_mb_or_na(os.path.join(in_dir, 'corpus_inventory.pkl'))} |")
    for b in bbs:
        tb = dtel["backbones"][b]
        w(f"| **Stage 2a: Dense `{b}`** | 19,334 uniq texts (`{tb['spec']['dim']}d`) | **`{tb['total_encode_s']:.1f}s`** ({tb['total_encode_s']/60:.1f}m) | {tb['overall_texts_per_sec']:.1f} texts/s | {_file_mb_or_na(os.path.join(in_dir, f'dense_{b}.pkl'))} |")
    w(f"| **Stage 2b: Shared DeBERTa NLI Pass** | 77,992 uniq pairs | **`{nli_s:.1f}s`** ({nli_s/60:.1f}m) | {ntel['unique_pairs_per_sec']:.1f} pairs/s | {_file_mb_or_na(os.path.join(in_dir, 'nli_scores_full.pkl'))} |")
    w(f"| **Stage 3: Suite B Geometry & Agreement** | 39,000 geometry runs | **`{sb_s:.1f}s`** ({sb_s/60:.1f}m) | 57.6 runs/s | ~40 MB |")
    w(f"| **Stage 4: Suite A Echo, Placebos, OLS** | 974 traces × 4 BBs × 3 centerings | **`{sa_s:.1f}s`** ({sa_s/60:.1f}m) | 103.0 tr-arms/s | {_file_mb_or_na(os.path.join(in_dir, 'suite_a_full_results.json'))} |")
    w(f"| **GRAND TOTAL (Cold 4-Backbone Run)** | **All 4 BBs + Full NLI + A & B** | **`{grand_s:.1f}s`** (**{grand_s/60:.1f} min**) | — | **\\$0 API cost** |")
    w("")
    w("---")
    w("")

    w("## 8. Post-Hardening Canonical Verification & `target_stance_ratio` Sensitivity Sweep")
    w("")
    w("Following the pre-hardening benchmark (Sections 1–7), KLens was hardened in commit `04c8f52` across `src/klens/state.py`, `src/klens/encoders.py`, `src/klens/geometry.py`, and `src/klens/calibration/`. **The shipped-code numbers in Section 8.2 are canonical for KLens**; Section 8.1 preserves the pre-hardening geometry ablation (`per_trace_rms_ablation.json`) for exact provenance.")
    w("")
    if rms_data is not None:
        w("### 8.1 Pre-Hardening Geometry Ablation (`per_trace_rms_ablation.json` — Prior to Centered-Delta `bridge_score` & `t_prev_sp`)")
        w("")
        w("> **Record reconciliation:** This table ran on pre-`04c8f52` `geometry.py`, where BGE's `bridge_score` passed (`+0.792`) over only `~61` non-collapsed raw traces (`7.1%`), yielding `9/13 (+0.756)` on BGE and `8/13 (+0.761)` on MiniLM. On shipped `04c8f52`, centered-delta `bridge_score` expanded BGE applicability **4.4×** (`69 -> 303` traces) and MiniLM **2.3×** (`144 -> 337`), pulling `bridge_score` `pA vs pB` below the 80% bar on that wider pool (`9/13 -> 8/13` on BGE) and shifting the 13-descriptor mean to the canonical shipped **`8/13 (+0.749)`** MiniLM / **`8/13 (+0.743)`** BGE (both `T1 7/7`).")
        w("")
        w("| Backbone | Cohort (`M`) | Static Corpus `w_st` `pA vs pB` | Pre-Ship Per-Trace RMS `0.266` `pA vs pB` (Tier-1) | Pre-Ship Per-Trace RMS `0.200` `pA vs pB` (Tier-1) | Achieved `r_pA` (`0.266`) |")
        w("| :--- | :--- | :---: | :---: | :---: | :---: |")
        for bb in ("minilm", "bge_base"):
            for idx_g, gname in enumerate(("institutional_human", "negotiation", "seantw_human", "mallm_llm", "pooled_all_975")):
                st_ab = sbw["within_backbone"][bb]["gated"]["hybrid_propA_vs_propB"][gname]
                p266 = rms_data["ratio_0.266"][bb]["cohorts"][gname]
                p200 = rms_data["ratio_0.200"][bb]["cohorts"][gname]
                bbl = f"`{bb}`" if idx_g == 0 else ""
                w(
                    f"| {bbl} | `{gname}` ({p266['n']}) | {st_ab['strict_pass_13']}/13 ({f3(st_ab['strict_mean_rho_13'])}) | "
                    f"{p266['H_pA_vs_H_pB']['pass_13']}/13 ({f3(p266['H_pA_vs_H_pB']['mean_rho_13'])}, T1 {p266['H_pA_vs_H_pB']['t1_pass_7']}/7 {f3(p266['H_pA_vs_H_pB']['t1_rho_7'])}) | "
                    f"{p200['H_pA_vs_H_pB']['pass_13']}/13 ({f3(p200['H_pA_vs_H_pB']['mean_rho_13'])}, T1 {p200['H_pA_vs_H_pB']['t1_pass_7']}/7) | "
                    f"`{p266['achieved_ratio_pA_mean']:.3f}` |"
                )
        w("")
    if sweep_data is not None:
        w("### 8.2 Canonical Shipped (`04c8f52`) Verification & `target_stance_ratio` Sensitivity Sweep (All 975 Traces)")
        w("")
        w("Sweeping `target_stance_ratio` across `{0.000, 0.150, 0.200, 0.266, 0.350, 0.450}` on the **shipped `InteractionState` + centered-delta `bridge_score` + `klens.calibration.evaluate_descriptor_pair` code path** (`python3 -m scripts.benchmarks.verify_per_trace_rms --mode sweep`, `425.8s`, `0/975` bridge leaks on both backbones) establishes both the plateau stability around `0.266` (carried from MiniLM's pre-existing `stance_weight=0.75` on the 25-trace pilot, never tuned on 975 traces) and the exact stance-signal vs. invariance Pareto curve:")
        w("")
        w("| `target_stance_ratio` | `minilm` `D vs H` (T1) | `minilm` `pA vs pB` (T1) | `bge` `D vs H` (T1) | `bge` `pA vs pB` (T1) | Cross-BB `minilm vs bge` `pA` (T1) | Stance Var% | `PC1 |corr|` (`Δ` vs dense) | `Spk |ρ|` (`Δ`) |")
        w("| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
        xb0 = sweep_data["dense_baseline"]["cross_backbone_minilm_vs_bge"]["pooled_all_975"]
        bm0 = sweep_data["dense_baseline"]["minilm"]["pooled_all_975"]
        w(
            f"| `0.000` *(pure dense)* | — | — | — | — | "
            f"{xb0['pass_13']}/13 ({f3(xb0['mean_rho_13'])}, T1 {xb0['t1_pass_7']}/7 {f3(xb0['t1_rho_7'])}) | "
            f"`0.0%` | `{bm0['pc1_stance_cell_abs_corr']:.4f}` (`+0.000`) | `{bm0['pc1_stance_spk_abs_rho']:.4f}` (`+0.000`) |"
        )
        for r in sweep_data["ratios"]:
            rk = f"{float(r):.3f}"
            rb = sweep_data["by_ratio"][rk]
            pm = rb["backbones"]["minilm"]["pooled_all_975"]
            pb = rb["backbones"]["bge_base"]["pooled_all_975"]
            px = rb["cross_backbone_minilm_vs_bge_propA"]["pooled_all_975"]
            bold = "**" if abs(float(r) - 0.266) < 1e-6 else ""
            w(
                f"| {bold}`{rk}`{bold} | "
                f"{bold}{pm['D_vs_H_auto']['pass_13']}/13 ({f3(pm['D_vs_H_auto']['mean_rho_13'])}, T1 {pm['D_vs_H_auto']['t1_pass_7']}/7){bold} | "
                f"{bold}{pm['H_pA_vs_H_pB']['pass_13']}/13 ({f3(pm['H_pA_vs_H_pB']['mean_rho_13'])}, T1 {pm['H_pA_vs_H_pB']['t1_pass_7']}/7){bold} | "
                f"{bold}{pb['D_vs_H_auto']['pass_13']}/13 ({f3(pb['D_vs_H_auto']['mean_rho_13'])}, T1 {pb['D_vs_H_auto']['t1_pass_7']}/7){bold} | "
                f"{bold}{pb['H_pA_vs_H_pB']['pass_13']}/13 ({f3(pb['H_pA_vs_H_pB']['mean_rho_13'])}, T1 {pb['H_pA_vs_H_pB']['t1_pass_7']}/7){bold} | "
                f"{px['pass_13']}/13 ({f3(px['mean_rho_13'])}, T1 {px['t1_pass_7']}/7 {f3(px['t1_rho_7'])}) | "
                f"`{100.0 * pm['stance_var_share_pA']:.1f}%` | "
                f"`{pm['pc1_stance_cell_abs_corr']:.4f}` (`{pm['delta_pc1_cell_abs_corr']:+.4f}`) | "
                f"`{pm['pc1_stance_spk_abs_rho']:.4f}` (`{pm['delta_pc1_spk_abs_rho']:+.4f}`) |"
            )
        w("")
        w("**Three findings settled by the shipped sensitivity sweep:**")
        w("1. **Broad plateau `[0.150, 0.266]`, sharp cliff at `0.350`:** Across `[0.150, 0.266]`, BOTH `D vs H_auto` and `pA vs pB` hold `7/7` Tier-1 simultaneously on both `minilm` and `bge_base`. At `0.350`, `D vs H_auto` immediately drops to `5/7` Tier-1 (`6/13`) on both backbones and `seantw_human` `pA vs pB` breaks to `4/7`; at `0.450`, `pA vs pB` collapses to `2–3/13` (reproducing the pre-RMS static-weight overshoot failure). **`0.266` sits at the upper knee of the safe plateau**, delivering `+0.128` pooled PC1 stance alignment (`+0.307` on `institutional_human`: `0.265 -> 0.572`) while preserving `7/7` pooled Tier-1 invariance. (`0.200` is a clean conservative alternative with `9/13` `pA vs pB` and `7/7` Tier-1 on every individual cohort including `institutional_human`, at half the institutional PC1 lift: `+0.112`.)")
        w("2. **No simultaneous `7/7` within-backbone AND `7/7` cross-backbone operating point exists:** At calibrated `r = 0.266`, cross-backbone `minilm vs bge_base` (`hybrid_propA`) holds **`4/7` Tier-1 (`+0.736`)** pooled (`6/7` on `negotiation`), matching the `4` pure-dense core descriptors (`procedural_score`, `effective_rank`, `anchor_score`, `orbiter_score`). Cross-backbone only hits `7/7 (+0.783)` at `r = 0.450` overshoot — confirming that the earlier static-weight `7/7 (+0.781)` cross-backbone jump came from overscaled stance dominance (`~0.41–0.45`) on `seantw_human`, not calibrated leverage.")
        w("3. **Evaluator note (`top-1` strictness on `N > 8`):** `klens.calibration.evaluate_descriptor_pair` checks strict `top-1` (`argmax`) speaker agreement for all `N` (stricter than legacy `stage3_suite_b`'s `top-2` rule for `N > 8`), which affects only `institutional_human` (`N=10..25`, `16/975` traces) while matching `stage3_suite_b` to within `±0.005` on pooled `975` traces.")
        w("")
    w("### 8.3 Pre-Hardening vs. Canonical Shipped (`04c8f52`) Summary Checklist")
    w("")
    w("| Verification Check | Pre-Hardening Baseline | Canonical Shipped (`04c8f52`) |")
    w("| :--- | :---: | :---: |")
    w("| `bridge_score` singleton-pole leaks when `bridge_applicable == False` (`minilm` / `bge_base`) | `584/975` / `509/975` | **`0/975` / `0/975`** |")
    w("| `bridge_score` applicability rate on raw dense embeddings (`minilm` / `bge_base`) | `144/975` (14.8%) / `69/975` (7.1%) | **`337/975` (34.6%) / `303/975` (31.1%)** |")
    w("| `minilm` `dense_vs_hybrid_auto` (975 traces, `r = 0.266`) | `10/13 (+0.818, T1 7/7)` | **`10/13 (+0.810, T1 7/7)`** (`bridge`: PASS `+0.782`) |")
    w("| `minilm` `hybrid_propA_vs_propB` (975 traces, `r = 0.266`) | `3/13 (+0.613, T1 3/7)` | **`8/13 (+0.749, T1 7/7)`** |")
    w("| `bge_base` `dense_vs_hybrid_auto` (975 traces, `r = 0.266`) | `10/13 (+0.810, T1 7/7)` | **`10/13 (+0.799, T1 7/7)`** (`bridge`: PASS `+0.794`) |")
    w("| `bge_base` `hybrid_propA_vs_propB` (975 traces, `r = 0.266`) | `3/13 (+0.607, T1 3/7)` | **`8/13 (+0.743, T1 7/7)`** |")
    w("| Cross-backbone `minilm vs bge_base` (`dense` / `hybrid_propA` at `r = 0.266`) | `4/13 (+0.540, T1 4/7)` / `7/13*` *(overshoot)* | **`4/13 (+0.561, T1 4/7)` / `4/13 (+0.572, T1 4/7)`** |")
    w("| Cross-backbone `minilm vs bge_base` raw dense `bridge_score` | `+0.128` (`n=25`) | **`+0.403`** (`n=212`, strict) |")
    w("| ONNX `OnnxDenseTextEncoder(backbone='minilm', precision='fp32')` batch invariance | `int8` padding jitter `~1e-3` | **`max_diff = 0.00e+00`, `cos = 1.00000000`** |")
    w("")

    os.makedirs(os.path.dirname(os.path.abspath(out_md)), exist_ok=True)
    with open(out_md, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print(f"Generated {out_md} ({len(lines)} lines, {os.path.getsize(out_md) / 1e3:.1f} KB)")


def main(argv=None) -> None:
    os.chdir(str(REPO_ROOT))
    parser = argparse.ArgumentParser(description="Build docs/FULL_CORPUS_BENCHMARK_REPORT.md from verified JSON outputs")
    parser.add_argument("--input-dir", default=None)
    parser.add_argument("--output", default=str(REPO_ROOT / "docs" / "FULL_CORPUS_BENCHMARK_REPORT.md"))
    args = parser.parse_args(argv)
    in_dir = resolve_output_dir(args.input_dir)
    build_report(in_dir, args.output)


if __name__ == "__main__":
    main()
