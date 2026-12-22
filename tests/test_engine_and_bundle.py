from __future__ import annotations

import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess

import numpy as np
import pytest

from klens.bundle import (
    CANONICAL_PAPERS,
    FOUNDATIONAL_LINEAGES,
    LENS_CATALOG,
    _compute_warmup_metadata,
    build_klens_bundle,
    load_klens_bundle,
    load_z_sidecar,
    save_klens_bundle,
    save_z_sidecar,
)
from klens.cli import build_parser, main as cli_main
from klens.engine import (
    AnalysisRequest,
    CastFilter,
    clear_encoder_cache,
    encoder_cache_stats,
    get_warm_encoder,
    run_analysis,
)
from klens.spectral import compute_effective_channels_k_star
from klens.state import SilencePolicy
from klens.stream import LiveTranscriptStreamProcessor
from klens.vis_leverage import extract_spectral_leverage_data

SAMPLES_DIR = Path(__file__).resolve().parent.parent / "samples"


def test_analysis_request_cli_parity():
    req_default = AnalysisRequest(transcript_path="samples/demo.json")
    argv_def = req_default.to_cli_argv()
    assert argv_def[:3] == ["klens", "run", "samples/demo.json"]
    assert "--encoder" not in argv_def
    assert "--hierarchical" not in argv_def

    req_custom = AnalysisRequest(
        transcript_path="samples/my trace.json",
        encoder_mode="hybrid",
        backbone="bge-base",
        precision="fp32",
        proposition="Adopt strict policy",
        threshold_mode="fixed",
        hierarchical=True,
        max_factions=5,
        solver="dual",
        t_cert_limit=40,
        style="triad",
    )
    argv = req_custom.to_cli_argv()
    assert "--encoder" not in argv
    assert "--backbone" in argv and "bge-base" in argv
    assert "--precision" in argv and "fp32" in argv
    assert "--proposition" in argv and "Adopt strict policy" in argv
    argv_tfidf = AnalysisRequest(transcript_path="samples/demo.json", encoder_mode="tfidf").to_cli_argv()
    assert "--encoder" in argv_tfidf and "tfidf" in argv_tfidf
    assert "--threshold-mode" in argv and "fixed" in argv
    assert "--hierarchical" in argv
    assert "--max-factions" in argv and "5" in argv
    assert "--solver" in argv and "dual" in argv
    assert "--style" in argv and "triad" in argv
    cmd = req_custom.to_cli_command()
    assert "'samples/my trace.json'" in cmd
    assert "'Adopt strict policy'" in cmd


def test_warm_encoder_lru_cache_eviction(monkeypatch):
    import klens.engine as eng_mod

    clear_encoder_cache()
    created = []

    class _FakeDense:
        def __init__(self, backbone="minilm", precision="int8"):
            self.backbone = backbone
            self.precision = precision
            created.append((backbone, precision))

    monkeypatch.setattr(eng_mod, "OnnxDenseTextEncoder", _FakeDense)

    e1 = get_warm_encoder("dense", backbone="minilm", precision="int8")
    e1_again = get_warm_encoder("dense", backbone="minilm", precision="int8")
    assert e1 is e1_again
    assert len(created) == 1

    e2 = get_warm_encoder("dense", backbone="bge-base", precision="int8")
    assert e2 is not e1
    stats = encoder_cache_stats()
    assert stats["size"] == 2
    assert stats["max_size"] == 2

    _ = get_warm_encoder("dense", backbone="e5-base", precision="fp32")
    stats2 = encoder_cache_stats()
    assert stats2["size"] == 2
    assert len(created) == 3

    t1 = get_warm_encoder("tfidf")
    t2 = get_warm_encoder("tfidf")
    assert t1 is not t2
    clear_encoder_cache()


def test_single_pass_engine_and_bundle_v1_contract(tmp_path):
    sample = SAMPLES_DIR / "real_llm_negotiation_targeted_adv.json"
    req = AnalysisRequest(
        transcript_path=str(sample),
        encoder_mode="tfidf",
        title="Negotiation Targeted Adversary",
        domain="debate",
    )
    res = run_analysis(req)

    assert res.analysis_id.startswith("sha256:")
    assert res.source_id.startswith("sha256:")
    assert res.state.silence_policy == SilencePolicy.GATED
    assert not res.state.Z_cf.flags.writeable
    assert not np.any(res.state.spoken_mask & ~res.state.present_mask)

    bundle = res.bundle
    assert bundle["schema_version"] == "klens.bundle.v1"
    assert bundle["analysis_id"] == res.analysis_id
    assert bundle["source_id"] == res.source_id
    assert "Z_raw" not in bundle and "Z_cf" not in bundle

    raw_json = json.dumps(bundle, allow_nan=False)
    assert len(raw_json.encode("utf-8")) < 1_500_000

    assert set(bundle["lenses"].keys()) >= {
        "dynamics",
        "paths",
        "footprints",
        "triad",
        "flow",
        "conformal",
        "rigor",
        "integrity",
    }
    assert len(bundle["lens_salience"]) == len(LENS_CATALOG) == 21
    assert set(bundle["lens_salience"].keys()) == {entry["id"] for entry in LENS_CATALOG}
    for view_key, entry in bundle["lens_salience"].items():
        assert entry["group"] in {"space", "participants", "tensions", "certify"}
        assert entry["tier"] in {"A", "B"}
        assert 0.0 <= float(entry["api"]) <= 1.0
        assert isinstance(entry["residue"], str) and len(entry["residue"]) > 0

    assert len(bundle["provenance"]["applicable_papers"]) == len(CANONICAL_PAPERS) == 14
    paper_ids = {p["id"] for p in bundle["provenance"]["applicable_papers"]}
    assert {"2410.19685", "1009.2653", "guo2015_echo", "1112.3670"} <= paper_ids
    assert len(bundle["provenance"]["foundational_lineages"]) == len(FOUNDATIONAL_LINEAGES) == 4
    assert "bridge_score" in bundle["provenance"]["descriptor_applicability"]
    assert len(bundle["speakers"]) == res.state.num_speakers
    assert len(bundle["rounds"]) == res.state.num_rounds
    assert len(bundle["context_track"]["blocks"]) == len(res.all_turns)

    valid_topo_states = {"Dissolution", "Migration", "Dissent", "Factionalization", "Convergence"}
    last_round = bundle["rounds"][-1]
    assert last_round["topological_state"] in valid_topo_states
    assert isinstance(last_round["agent_migrations"], list)
    assert bundle["meta"]["terminal_topological_state"] == last_round["topological_state"]

    warmup = bundle["meta"]["warmup"]
    assert warmup["phase"] in {"genesis", "ignition", "full_telemetry", "deep_dynamics"}
    assert 1 <= warmup["phase_index"] <= 4
    assert isinstance(warmup["active_instruments"], list) and len(warmup["active_instruments"]) > 0
    assert isinstance(warmup["veiled_instruments"], list)

    nli_tel = bundle["provenance"]["hybrid_nli_telemetry"]
    assert nli_tel["stance_source"] == "svd_fallback"
    assert nli_tel["enabled"] is False

    assert isinstance(bundle["alerts"], list)
    for alert in bundle["alerts"]:
        assert set(alert.keys()) >= {"round_id", "code", "level", "message", "paper_id"}
    assert isinstance(last_round["alert_details"], list)
    assert last_round["alerts"] == [d["code"] for d in last_round["alert_details"]]

    synth = bundle["lenses"]["synthesis"]
    assert synth is not None
    assert "center_of_disagreement" in synth
    assert "disagreement_poles" in synth
    assert "centroid_concept" in synth
    assert "centroid_statement" in synth
    assert isinstance(synth["factions"], list) and len(synth["factions"]) >= 1
    for fac in synth["factions"]:
        assert set(fac.keys()) >= {
            "id",
            "topic",
            "members",
            "dynamical_role",
            "consensus_weight",
            "orthogonality_sin_theta",
            "contributed_terms",
            "representative_statement",
        }

    spk0 = bundle["speakers"][0]
    assert len(spk0["sparkline_pull"]) == res.state.num_rounds
    assert spk0["ally_id"] is not None
    assert spk0["antipode_id"] is not None
    assert spk0["antipode_angle_deg"] is not None

    bundle_path = tmp_path / "adv.klens.json"
    saved_b = save_klens_bundle(bundle, str(bundle_path))
    reloaded = load_klens_bundle(saved_b)
    assert reloaded["analysis_id"] == bundle["analysis_id"]

    sidecar_path = tmp_path / "adv.z.npz"
    saved_z = save_z_sidecar(res.state, str(sidecar_path))
    z_data = load_z_sidecar(saved_z)
    assert z_data["Z_raw"].dtype == np.float32
    assert z_data["Z_cf"].dtype == np.float32
    assert z_data["Z_cf"].shape == res.state.Z_cf.shape
    assert np.array_equal(z_data["spoken_mask"], res.state.spoken_mask)
    assert np.array_equal(z_data["present_mask"], res.state.present_mask)


def test_cast_filter_preserves_full_context_track():
    sample = SAMPLES_DIR / "fomc_monetary_policy_aug2011.json"
    req = AnalysisRequest(
        transcript_path=str(sample),
        encoder_mode="tfidf",
        cast_filter=CastFilter(max_manifold_speakers=8, min_utterances=2),
    )
    res = run_analysis(req)
    assert res.state.num_speakers <= 8
    manifold_speakers = [s for s in res.bundle["speakers"] if s["in_manifold"]]
    assert len(manifold_speakers) == res.state.num_speakers
    assert res.bundle["context_track"]["total_blocks"] == len(res.all_turns)
    assert len(res.bundle["context_track"]["blocks"]) == len(res.all_turns)


def test_cli_bundle_sidecar_and_legacy_mpl_flags(tmp_path):
    sample = SAMPLES_DIR / "real_llm_negotiation_targeted_adv.json"
    out_csv = tmp_path / "out.csv"
    out_bundle = tmp_path / "out.klens.json"
    out_z = tmp_path / "out.z.npz"
    out_png = tmp_path / "out_triad.png"

    rc = cli_main(
        [
            "run",
            str(sample),
            "--output",
            str(out_csv),
            "--bundle",
            str(out_bundle),
            "--z-sidecar",
            str(out_z),
            "--style",
            "triad",
            "--plot",
            str(out_png),
        ]
    )
    assert rc == 0
    assert out_bundle.exists() and out_bundle.stat().st_size < 1_500_000
    assert out_z.exists() and out_z.stat().st_size > 500
    assert out_png.exists() and out_png.stat().st_size > 15_000

    out_legacy = tmp_path / "out_triad_legacy.png"
    rc_legacy = cli_main(
        [
            "plot",
            str(sample),
            "--style",
            "triad",
            "--output",
            str(out_legacy),
            "--legacy-mpl",
        ]
    )
    assert rc_legacy == 0
    assert out_legacy.exists() and out_legacy.stat().st_size > 15_000


def test_bundle_loo_delta_k_star_matches_vis_leverage_sign_convention():
    turns = [
        {"round": 1, "speaker": "EchoA", "text": "budget cuts reduce deficit fiscal discipline austerity"},
        {"round": 1, "speaker": "EchoB", "text": "budget cuts reduce deficit fiscal discipline austerity"},
        {"round": 1, "speaker": "Keystone", "text": "ocean biodiversity coral reefs marine conservation ecology"},
        {"round": 2, "speaker": "EchoA", "text": "budget cuts reduce deficit fiscal discipline austerity"},
        {"round": 2, "speaker": "EchoB", "text": "budget cuts reduce deficit fiscal discipline austerity"},
        {"round": 2, "speaker": "Keystone", "text": "ocean biodiversity coral reefs marine conservation ecology"},
        {"round": 3, "speaker": "EchoA", "text": "budget cuts reduce deficit fiscal discipline austerity"},
        {"round": 3, "speaker": "EchoB", "text": "budget cuts reduce deficit fiscal discipline austerity"},
        {"round": 3, "speaker": "Keystone", "text": "ocean biodiversity coral reefs marine conservation ecology"},
    ]
    res = run_analysis(AnalysisRequest(turns=turns, encoder_mode="tfidf"))
    bundle = res.bundle
    Z_cf = res.state.Z_cf
    speakers = list(res.state.speakers)
    k_full = float(compute_effective_channels_k_star(Z_cf[-1]))

    lev_by_spk = {entry["speaker"]: entry["delta_k_star"] for entry in bundle["lenses"]["leverage"]["speakers"]}
    spk_by_name = {entry["name"]: entry["leave_one_out_delta_k_star"] for entry in bundle["speakers"]}

    for i, spk in enumerate(speakers):
        keep = [j for j in range(len(speakers)) if j != i]
        expected_dk = k_full - float(compute_effective_channels_k_star(Z_cf[-1, keep]))
        assert lev_by_spk[spk] == pytest.approx(expected_dk, abs=1e-5)
        assert spk_by_name[spk] == pytest.approx(expected_dk, abs=1e-5)

    vis_lev = extract_spectral_leverage_data(
        res.state.Z_raw,
        speakers=speakers,
        rounds=res.state.rounds,
        feature_names=res.state.feature_names,
        spoken_mask=res.state.spoken_mask,
    )
    vis_by_spk = {e["speaker"]: e["delta_k_star"] for e in vis_lev["speaker_leverage"]}
    assert lev_by_spk["Keystone"] > 0.2
    assert vis_by_spk["Keystone"] > 0.2
    assert lev_by_spk["EchoA"] <= 0.0
    assert lev_by_spk["EchoB"] <= 0.0


def test_warmup_phases_and_hybrid_nli_telemetry_variants():
    w2 = _compute_warmup_metadata(2)
    assert w2["phase"] == "genesis" and w2["phase_index"] == 1
    assert len(w2["veiled_instruments"]) > 0

    w4 = _compute_warmup_metadata(4)
    assert w4["phase"] == "ignition" and w4["phase_index"] == 2

    w6 = _compute_warmup_metadata(6)
    assert w6["phase"] == "full_telemetry" and w6["phase_index"] == 3

    w8 = _compute_warmup_metadata(8)
    assert w8["phase"] == "deep_dynamics" and w8["phase_index"] == 4
    assert w8["veiled_instruments"] == []

    class _MockHybridEncoder:
        def __init__(self, proposition=None):
            self.is_dense = True
            self.proposition = proposition
            self.stance_calibration = "per_trace_rms"
            self.target_stance_ratio = 0.266
            self.latest_effective_stance_scale = 0.84
            self.latest_dense_rms = 0.62
            self.latest_stance_std = 0.21
            self.latest_achieved_stance_ratio = 0.266
            self.latest_anchors = (proposition,) if proposition else ("Anchor A", "Anchor B")
            self.latest_stance_matrix = None
            self.latest_stance_confidence = None

        def encode_grid(self, text_grid, rounds, speakers):
            T, N = len(rounds), len(speakers)
            rng = np.random.RandomState(7)
            Z = rng.normal(size=(T, N, 6))
            self.latest_stance_matrix = np.linspace(-0.8, 0.8, T * N).reshape(T, N)
            self.latest_stance_confidence = np.full((T, N), 0.77, dtype=float)
            return Z, [f"emb_{i}" for i in range(5)] + ["__stance_polarity__"]

    for prop, expected_src in [("Adopt strict auditing", "nli_explicit"), (None, "nli_auto_anchors")]:
        enc = _MockHybridEncoder(proposition=prop)
        proc = LiveTranscriptStreamProcessor(auto_init_csv=False, encoder=enc)
        for r in (1, 2, 3):
            proc.ingest_turn(r, "Alice", f"Round {r} strict auditing required")
            proc.ingest_turn(r, "Bob", f"Round {r} lightweight automated checks preferred")
        proc.process_round_event(3)
        b = build_klens_bundle(proc, title="Mock Hybrid")
        tel = b["provenance"]["hybrid_nli_telemetry"]
        assert tel["stance_source"] == expected_src
        assert tel["enabled"] is True
        assert tel["stance_calibration"] == "per_trace_rms"
        assert tel["target_stance_ratio"] == pytest.approx(0.266, abs=1e-5)
        assert tel["effective_stance_scale"] == pytest.approx(0.84, abs=1e-5)
        assert tel["achieved_stance_ratio"] == pytest.approx(0.266, abs=1e-5)
        assert tel["mean_stance_confidence"] == pytest.approx(0.77, abs=1e-5)
        assert len(tel["anchors"]) == (1 if prop else 2)


def test_lens_strip_provenance_no_object_object_and_state_cli_validity():
    node = shutil.which("node")
    if not node:
        pytest.skip("node runtime unavailable")

    sample = SAMPLES_DIR / "real_llm_negotiation_targeted_adv.json"
    res = run_analysis(AnalysisRequest(transcript_path=str(sample), encoder_mode="tfidf"))
    bundle = res.bundle

    ui_root = Path(__file__).resolve().parent.parent / "src" / "klens" / "ui_assets"
    lens_strip_js = ui_root / "components" / "lens_strip.js"
    state_js = ui_root / "core" / "state.js"

    script = f"""
const fs = require("fs");
const vm = require("vm");
const bundle = JSON.parse(fs.readFileSync(0, "utf8"));
const sandbox = {{ console }};
sandbox.window = sandbox;
sandbox.globalThis = sandbox;
vm.createContext(sandbox);
vm.runInContext(fs.readFileSync({json.dumps(str(state_js))}, "utf8"), sandbox);
vm.runInContext(fs.readFileSync({json.dumps(str(lens_strip_js))}, "utf8"), sandbox);

const appFmt = sandbox.KLensLensStrip.formatApplicabilityEntry({{
  applicable: false,
  status: "not_applicable",
  reason: "no_channel_expansion_gt_0.05",
}});
const tierFmt = sandbox.KLensLensStrip.formatTierEntry({{
  tier: "tier2_applicability_gated",
  family: "faction",
  signed: false,
}});
const html = sandbox.KLensLensStrip.buildProvenanceMarkup(
  bundle.provenance,
  "klens run trace.json --style dynamics"
);

const store = sandbox.KLensState.createStore(bundle, "dynamics");
store.setFocus([0, 1]);
store.setRange([0, Math.max(1, bundle.rounds.length - 1)]);
const cmds = [
  store.buildCliCommand(),
  store.buildCliCommand("triad"),
  store.buildCliCommand("leverage", {{ theme: "paper" }}),
];

const dirtyBundle = JSON.parse(JSON.stringify(bundle));
dirtyBundle.meta.cli_command = "klens run sample.json --speaker Alice,Bob --range 1:3 --style paths";
dirtyBundle.meta.encoder = {{ mode: "dense", backbone: "me5-base", precision: "fp32" }};
dirtyBundle.meta.threshold_mode = "fixed";
dirtyBundle.meta.cast_filter = {{ max_manifold_speakers: 6, min_utterances: 1 }};
dirtyBundle.meta.narrator_mode = "manifold";
const dirtyStore = sandbox.KLensState.createStore(dirtyBundle, "triad");
dirtyStore.setFocus([0]);
dirtyStore.setRange([0, 2]);
cmds.push(dirtyStore.buildCliCommand());
cmds.push(dirtyStore.buildCliCommand("conformal", {{ theme: "dark" }}));

process.stdout.write(JSON.stringify({{ appFmt, tierFmt, html, cmds }}));
"""
    proc = subprocess.run(
        [node, "-e", script],
        input=json.dumps(bundle),
        text=True,
        capture_output=True,
        check=True,
    )
    out = json.loads(proc.stdout)

    assert out["appFmt"]["badgeTxt"] == "n/a"
    assert "no channel expansion" in out["appFmt"]["reasonLabel"]
    assert "[object Object]" not in out["appFmt"]["badgeTxt"]
    assert out["tierFmt"]["label"] == "T2 · Gated"
    assert "[object Object]" not in out["tierFmt"]["label"]
    assert "[object Object]" not in out["html"]
    assert "Applicable Literature (14)" in out["html"]
    assert "Foundational Lineages (4)" in out["html"]
    assert "2410.19685" in out["html"]
    assert "guo2015_echo" in out["html"]
    assert "Furnas (1986)" in out["html"]

    parser = build_parser()
    for cmd in out["cmds"]:
        assert "--speaker" not in cmd
        assert "--range" not in cmd
        tokens = shlex.split(cmd)
        assert tokens[0] == "klens"
        parsed = parser.parse_args(tokens[1:])
        assert parsed.command in {"run", "plot"}


def test_tier_b_lens_payloads_schema_shapes_and_json_safety():
    sample = SAMPLES_DIR / "debate_bush_clinton_perot_1992.json"
    res = run_analysis(AnalysisRequest(transcript_path=str(sample), encoder_mode="tfidf"))
    bundle = res.bundle
    T = res.state.num_rounds
    N = res.state.num_speakers

    serialized = json.dumps(bundle, separators=(",", ":"), allow_nan=False)
    assert len(serialized.encode("utf-8")) < 1_500_000

    lenses = bundle["lenses"]
    required_lenses = {
        "spectrum",
        "basins",
        "leverage",
        "narrative",
        "fields",
        "envelopes",
        "shortcut",
        "diagnostic",
        "geometry",
    }
    assert required_lenses <= set(lenses.keys())

    spec = lenses["spectrum"]
    assert {
        "lambda_2",
        "t_cert",
        "k_star_by_round",
        "terminal_eigenvalues",
        "prefix_spectra",
        "mode_trajectories",
        "mode_argument_trajectories",
        "bifurcation_warnings",
        "transient_growth",
        "oscillatory_modes",
        "rounds",
        "max_modes",
        "horizon",
    } <= set(spec.keys())
    assert len(spec["k_star_by_round"]) == T
    assert len(spec["prefix_spectra"]) == T - 1
    assert len(spec["mode_trajectories"]) == spec["max_modes"] == 4
    assert len(spec["mode_argument_trajectories"]) == 4
    assert spec["horizon"] == 12
    assert len(spec["transient_growth"]["operator_norms"]) == 13
    assert len(spec["rounds"]) == T

    bas = lenses["basins"]
    assert {
        "grid_x",
        "grid_y",
        "Vx",
        "Vy",
        "divergence",
        "speed",
        "trajectories_2d",
        "centroid_2d",
        "terminal_centroid_2d",
        "radial_profile",
        "speaker_displacements",
        "displacement_fidelity",
        "poles",
        "lambda_2",
        "t_cert",
    } <= set(bas.keys())
    assert "pca_mean" not in bas and "pca_components" not in bas
    assert "XX" not in bas and "YY" not in bas
    assert len(bas["grid_x"]) == 20 and len(bas["grid_y"]) == 20
    assert len(bas["Vx"]) == 20 and len(bas["Vx"][0]) == 20
    assert len(bas["Vy"]) == 20 and len(bas["divergence"]) == 20 and len(bas["speed"]) == 20
    assert len(bas["trajectories_2d"]) == T and len(bas["trajectories_2d"][0]) == N
    assert len(bas["centroid_2d"]) == T and len(bas["centroid_2d"][0]) == 2

    lev = lenses["leverage"]
    assert {
        "k_star_full",
        "base_lambda_2",
        "base_t_cert",
        "loo_skipped",
        "quadrant_counts",
        "lead_lag_matrix",
        "lead_lag_raw_max",
        "edge_terms",
        "short_names",
        "speakers",
    } <= set(lev.keys())
    assert len(lev["speakers"]) == N
    assert len(lev["lead_lag_matrix"]) == N and len(lev["lead_lag_matrix"][0]) == N
    assert len(lev["edge_terms"]) == N and len(lev["edge_terms"][0]) == N
    assert len(lev["short_names"]) == N
    assert sum(lev["quadrant_counts"].values()) == N
    for row in lev["speakers"]:
        assert {
            "speaker_id",
            "speaker",
            "short_name",
            "delta_k_star",
            "delta_lambda_2",
            "loo_lambda_2",
            "loo_k_star",
            "quadrant",
            "activity_ratio",
        } <= set(row.keys())

    nar = lenses["narrative"]
    assert {
        "speaker_profiles",
        "med_concession",
        "med_influence",
        "concept_transfers",
        "phase_rounds",
        "mid_k_star",
        "mid_velocity",
        "catalyst_events",
    } <= set(nar.keys())
    assert len(nar["speaker_profiles"]) == N
    assert len(nar["phase_rounds"]) == T

    fld = lenses["fields"]
    assert {
        "fields",
        "bounds_3d",
        "explained_variance_ratio",
        "grid_x",
        "grid_y",
        "field_grids",
        "spatial_overlap_matrix",
        "orientation_cosine_matrix",
        "orientation_angle_deg_matrix",
        "centroid_distance_3d_matrix",
        "speaker_3d_rounds",
        "centroid_3d",
    } <= set(fld.keys())
    assert "_field_vectors" not in fld
    k_f = len(fld["fields"])
    assert k_f >= 1
    assert len(fld["grid_x"]) == 20 and len(fld["grid_y"]) == 20
    assert len(fld["field_grids"]) == k_f
    assert len(fld["field_grids"][0]) == 20 and len(fld["field_grids"][0][0]) == 20
    assert len(fld["spatial_overlap_matrix"]) == k_f
    assert len(fld["speaker_3d_rounds"]) == T and len(fld["speaker_3d_rounds"][0]) == N
    assert len(fld["centroid_3d"]) == T

    env = lenses["envelopes"]
    assert {
        "focal_groups",
        "speaker_profiles",
        "speaker_order",
        "strata_order",
        "angular_order",
        "final_overlap_matrix",
        "ordered_overlap_matrix",
        "round_mean_overlap",
        "round_k_star",
    } <= set(env.keys())
    assert len(env["speaker_profiles"]) == N
    assert len(env["speaker_order"]) == N
    assert len(env["strata_order"]) == k_f
    assert len(env["angular_order"]) == k_f
    assert len(env["final_overlap_matrix"]) == N
    assert len(env["ordered_overlap_matrix"]) == N
    assert len(env["round_mean_overlap"]) == T
    assert len(env["round_k_star"]) == T

    shc = lenses["shortcut"]
    assert {
        "rounds",
        "shortcut_idx",
        "shortcut_round",
        "base_norms",
        "short_norms",
        "base_lambda_2",
        "short_lambda_2",
        "base_t_cert",
        "short_t_cert",
        "blend_alpha",
        "terminal_reduction_pct",
        "sweep",
    } <= set(shc.keys())
    assert "Z_counterfactual" not in shc
    assert shc["blend_alpha"] == pytest.approx(0.35, abs=1e-6)
    assert len(shc["base_norms"]) == T and len(shc["short_norms"]) == T
    assert [entry["alpha"] for entry in shc["sweep"]] == [0.15, 0.35, 0.55]
    for entry in shc["sweep"]:
        assert {"alpha", "short_lambda_2", "short_t_cert", "short_norms", "terminal_reduction_pct"} <= set(entry.keys())
        assert len(entry["short_norms"]) == T

    diag = lenses["diagnostic"]
    assert {
        "conic_angles",
        "forward_horizon",
        "disagreement_norms",
        "cos_start",
        "cos_end",
        "eigen_spectrum",
    } <= set(diag.keys())
    assert len(diag["conic_angles"]) == N
    for item in diag["conic_angles"]:
        assert 0.0 <= float(item["sin_theta"]) <= 1.0
        assert 0.0 <= float(item["angle_deg"]) <= 90.0
    assert len(diag["forward_horizon"]) == 9
    assert [pt["k"] for pt in diag["forward_horizon"]] == list(range(9))
    assert len(diag["disagreement_norms"]) == T
    assert len(diag["cos_start"]) == N and len(diag["cos_end"]) == N
    assert len(diag["eigen_spectrum"]) >= 1
    for ev in diag["eigen_spectrum"]:
        assert {"re", "im", "mag", "is_bias", "is_subdominant"} <= set(ev.keys())


def test_tier_b_degenerate_edge_cases_and_basins_import_fallback(monkeypatch):
    import builtins

    turns_stationary = [
        {"round": 1, "speaker": "Alice", "text": "consensus agreement harmony"},
        {"round": 1, "speaker": "Bob", "text": "consensus agreement harmony"},
        {"round": 2, "speaker": "Alice", "text": "consensus agreement harmony"},
        {"round": 2, "speaker": "Bob", "text": "consensus agreement harmony"},
    ]
    res_stat = run_analysis(AnalysisRequest(turns=turns_stationary, encoder_mode="tfidf"))
    json.dumps(res_stat.bundle, allow_nan=False)
    assert res_stat.bundle["lenses"]["leverage"]["loo_skipped"] is True
    assert res_stat.bundle["lenses"]["basins"]["is_stationary"] is True
    assert len(res_stat.bundle["lenses"]["diagnostic"]["forward_horizon"]) == 9

    real_import = builtins.__import__

    def _block_vis_basins(name, *args, **kwargs):
        if name == "klens.vis_basins":
            raise ImportError("matplotlib unavailable")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _block_vis_basins)
    res_no_mpl = run_analysis(AnalysisRequest(turns=turns_stationary, encoder_mode="tfidf"))
    json.dumps(res_no_mpl.bundle, allow_nan=False)
    assert res_no_mpl.bundle["lenses"]["basins"]["grid_x"] == []
    assert res_no_mpl.bundle["lenses"]["basins"]["is_stationary"] is True
