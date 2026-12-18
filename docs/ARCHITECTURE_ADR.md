# ADR-001: Five-Layer Domain-Neutral Spine, Hardened Encoders & First-Class Calibration

**Date:** 2026-12-17  
**Status:** Accepted & Implemented (Phases 1–3; Phase 4 `vis.py` split deferred until friction warrants it)

---

## 1. Context & Empirical Basis

Full-corpus benchmarking across all **975 unique deliberations** (`673` `seantw_human`, `200` `mallm_llm`, `79` `negotiation`, `16` `institutional_human`, `4` `werewolf`, `3` `synthetic_samples`) and **4 ONNX dense backbones** (`all-MiniLM-L6-v2`, `bge-base-en-v1.5`, `e5-base-v2`, `gte-modernbert-base`) surfaced four structural lessons that shaped this architecture:

1. **Ego-motion vs. room-field must be unrepresentable to mix.** Mutating carry-forward state `Z_cf` leaked centroid-fade steps into speaker velocity `v_i` and collapsed terminal faction poles. At 975-trace scale, clean room-field weighting (`trueAB_070`) also delivered zero net gain over `gated` (`-0.001` to `-0.003` pooled). **`SilencePolicy.GATED` with immutable `Z_cf` stays default on evidence.**
2. **Encoder details silently change the instrument.**
   - `onnx/model_quantized.onnx` uses per-tensor `DynamicQuantizeLinear`, coupling outputs across batch neighbors (`cos ≈ 0.987`). FP32 `onnx/model.onnx` is strictly batch-invariant (`max_diff = 0.0`).
   - Hardcoded `stance_weight = 0.75` over-weighted narrow-cone encoders (`e5-base`) and static corpus `w_st` drifted `2.3×` across cohorts, overshooting `seantw` explicit propositions by `1.56×`. Per-trace adaptive RMS stance scaling (`target_stance_ratio = 0.266`, `stance_std_floor = 0.05`, `max_stance_scale = 2.5`) rescued canonical shipped pooled `propA vs propB` from `3/13 (+0.613, T1 3/7)` to **`8/13 (+0.749, T1 7/7)`** on MiniLM and **`8/13 (+0.743, T1 7/7)`** on BGE-base (pre-hardening geometry ablation was `8/13 +0.761` / `9/13 +0.756` before centered-delta `bridge_score` expanded BGE applicability 4.4×). A 6-point shipped sensitivity sweep (`r ∈ {0.0, 0.15, 0.20, 0.266, 0.35, 0.45}`) confirmed `[0.15, 0.266]` is a stable within-backbone `7/7` Tier-1 plateau with a sharp cliff at `0.35` (`T1 7/7 -> 5/7`), while `0.266` maximizes PC1 stance alignment (`+0.128` pooled, `+0.307` institutional) on that plateau.
   - `all-MiniLM-L6-v2` remains the default backbone on accuracy, `5.3×` speed (`125s` vs. `662s`), `23 MB` size, and `2.4×` lower raw faction collapse; `bge-base` is a first-class preset for negotiation strength and cross-backbone checking.
3. **"Not applicable is not zero."** `geometry.py` previously leaked non-zero singleton-pole `bridge_score` values onto `584/975` MiniLM traces where `bridge_applicable == False`, and uncentered raw-cone NNLS collapsed `e5-base` to `0.4%` applicability. Replacing raw-cone NNLS with **affine-invariant centered-delta simplex projection** + centered-delta cosine-silhouette (`>= 0.15`) pole discovery eliminated the leak (`0/975` leaks across MiniLM & BGE), lifted applicability to `34.6%` (MiniLM) / `31.1%` (BGE) / `33.2%` (E5), passed `D-vs-H` (`rho = +0.782` MiniLM, `+0.794` BGE), and lifted raw `minilm vs bge` cross-backbone agreement from `+0.128 (n=25)` to `+0.403 (n=212)` strict (`+0.576` on non-degenerate active pairs).
4. **Causal operators require strict preprocessing guards.** Per-trace mean centering imposes $\sum_{s,j} z_{j,s} \approx 0$, algebraically forcing orthogonal innovation dot products negative. Only raw or out-of-trace (`LOTO` / reference-mean) centering is valid upstream of causal operators. Human causal echo (`689/974` traces) is null across all 4 backbones, so Hawkes/Echo decay and basin-conditional silence policies remain retired; cross-trace **agenda provenance** ("power sets agenda") is retained in `calibration/`.

---

## 2. Shipped Architecture Spine

| Layer | Module(s) | Responsibility & Enforced Invariants |
| :--- | :--- | :--- |
| **1. State Core** | [`src/klens/state.py`](../src/klens/state.py) | Domain-neutral `InteractionState` (`DeliberationState` alias): read-only `Z_cf`, strict `spoken_mask <= present_mask`, `SilencePolicy.GATED` default, `scene_boundaries` carry-forward reset, explicit `ExogenousShock` (`u_t`) inputs outside speaker turns, `ego_transitions()` anchored to `t_prev_sp`, and `assert_causal_safe()` blocking per-trace centered states. |
| **2. Encoders** | [`src/klens/encoders.py`](../src/klens/encoders.py) | Pluggable ONNX presets (`minilm`, `bge-base`, `e5-base`, `gte-modernbert`) with config-driven `pooling` (`cls`/`mean`), `pad_id`, `prefix`, `precision="int8"|"fp32"` (strict batch invariance), optional out-of-trace `reference_mean` cone-centering, and per-trace adaptive RMS `HybridSemanticStanceEncoder` (`stance_calibration="per_trace_rms"` default, `"fixed"` retained). |
| **3. Analyzers** | [`src/klens/geometry.py`](../src/klens/geometry.py), [`src/klens/spectral.py`](../src/klens/spectral.py), [`src/klens/evidence.py`](../src/klens/evidence.py), [`src/klens/stream.py`](../src/klens/stream.py) | Accepts `InteractionState` directly; `v_i` and `wedge_score` anchored strictly to `t_prev_sp`; centered-delta simplex `bridge_score` strictly gated on `bridge_applicable` (`0.0` when `not_applicable`, zero singleton leak); emits `descriptor_applicability` and `descriptor_tiers` on every audit. |
| **4. Calibration** | [`src/klens/calibration/`](../src/klens/calibration/__init__.py) | First-class calibration package (`descriptors.py`, `placebos.py`, `runner.py`) + `klens calibrate` CLI: `DESCRIPTOR_REGISTRY` (`4` cross-backbone pure-dense + `3` additional within-backbone hybrid Tier-1 core vs. Tier-2/3 sensitive), strict 3-way applicability separation (`computed_active` / `not_applicable` / `sparse_zero`), LOTO causal placebos (`fwd - rev`, `fwd - cross_placebo`), and cross-trace `analyze_agenda_provenance()`. |
| **5. Views** | `src/klens/vis*.py` | Unchanged monolith deferred (Phase 4) except `vis_geometry.py` Panel A rendering `"n/a"` when `bridge_applicable == False`. |

---

## 3. Scope Guard: Generalizing Beyond Deliberation

`InteractionState` intentionally models domain-neutral primitives (`present_mask` vs. `spoken_mask`, `scene_boundaries`, `ExogenousShock`) that immediately sharpen deliberation (silent-in-room vs. absent; moderator/agenda injections) while supporting future narrative dialogue tracks without premature lens abstraction. Any second domain lens (e.g., plays/screenplays) must first validate an adapter prototype through `klens.calibration` (Tier-1 invariance + placebos) before being promoted to core architecture.
