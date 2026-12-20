from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pytest

from klens.bundle import (
    CANONICAL_PAPERS,
    LENS_CATALOG,
    build_klens_bundle,
    load_klens_bundle,
    load_z_sidecar,
    save_klens_bundle,
    save_z_sidecar,
)
from klens.cli import main as cli_main
from klens.engine import (
    AnalysisRequest,
    CastFilter,
    clear_encoder_cache,
    encoder_cache_stats,
    get_warm_encoder,
    run_analysis,
)
from klens.state import SilencePolicy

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
    assert "--encoder" in argv and "hybrid" in argv
    assert "--backbone" in argv and "bge-base" in argv
    assert "--precision" in argv and "fp32" in argv
    assert "--proposition" in argv and "Adopt strict policy" in argv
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
    assert len(bundle["lens_salience"]) == 20
    assert set(bundle["lens_salience"].keys()) == {entry["id"] for entry in LENS_CATALOG}
    for view_key, entry in bundle["lens_salience"].items():
        assert entry["group"] in {"space", "participants", "tensions", "certify"}
        assert entry["tier"] in {"A", "B"}
        assert 0.0 <= float(entry["api"]) <= 1.0
        assert isinstance(entry["residue"], str) and len(entry["residue"]) > 0

    assert len(bundle["provenance"]["applicable_papers"]) == len(CANONICAL_PAPERS) == 10
    assert "bridge_score" in bundle["provenance"]["descriptor_applicability"]
    assert len(bundle["speakers"]) == res.state.num_speakers
    assert len(bundle["rounds"]) == res.state.num_rounds
    assert len(bundle["context_track"]["blocks"]) == len(res.all_turns)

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
