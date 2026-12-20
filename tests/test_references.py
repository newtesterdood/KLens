from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

import pytest

from klens.bundle import CANONICAL_PAPERS, FOUNDATIONAL_LINEAGES as BUNDLE_LINEAGES, LENS_CATALOG
from klens.references import (
    FOUNDATIONAL_LINEAGES,
    LINEAGES_BY_ID,
    PAPERS_BY_ID,
    PRIMARY_PAPERS,
    REPLICATION_SCHEMA_VERSION,
    LineageReference,
    PaperReference,
    export_bibtex,
    format_references_markdown,
    format_references_table,
    get_lineage,
    get_paper,
    list_papers,
    run_all_replications,
    run_paper_replication,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
VALID_LENS_IDS = {entry["id"] for entry in LENS_CATALOG}


def test_registry_matches_bundle_canon_and_lineages():
    assert len(PRIMARY_PAPERS) == 14
    assert len(FOUNDATIONAL_LINEAGES) == 4
    assert len(PAPERS_BY_ID) == 14
    assert len(LINEAGES_BY_ID) == 4

    assert [p.id for p in PRIMARY_PAPERS] == [c["id"] for c in CANONICAL_PAPERS]
    for paper, canon in zip(PRIMARY_PAPERS, CANONICAL_PAPERS):
        assert isinstance(paper, PaperReference)
        assert paper.id == canon["id"]
        assert paper.short == canon["short"]
        assert paper.title == canon["title"]
        assert paper.authors == canon["authors"]
        assert list(paper.modules) == list(canon["modules"])
        assert paper.primary_lenses
        assert set(paper.primary_lenses).issubset(VALID_LENS_IDS)
        assert paper.primary_panels
        assert paper.replication_metrics
        assert paper.key_claim.strip()
        assert paper.epistemic_guard.strip()
        as_dict = paper.to_dict()
        assert as_dict["id"] == paper.id
        assert isinstance(as_dict["modules"], list)

    assert [lin.id for lin in FOUNDATIONAL_LINEAGES] == [b["id"] for b in BUNDLE_LINEAGES]
    for lineage, canon_lin in zip(FOUNDATIONAL_LINEAGES, BUNDLE_LINEAGES):
        assert isinstance(lineage, LineageReference)
        assert lineage.id == canon_lin["id"]
        assert lineage.title == canon_lin["title"]
        assert list(lineage.citations) == list(canon_lin["citations"])
        assert lineage.summary == canon_lin["summary"]
        assert list(lineage.modules) == list(canon_lin["modules"])
        assert set(lineage.primary_lenses).issubset(VALID_LENS_IDS)
        assert lineage.to_dict()["id"] == lineage.id


def test_all_paper_datasets_exist_on_disk():
    for paper in PRIMARY_PAPERS:
        default_path = REPO_ROOT / paper.default_dataset
        assert default_path.is_file(), f"Missing default_dataset for {paper.id}: {default_path}"
        assert paper.alternate_datasets, f"Expected alternate_datasets for {paper.id}"
        for alt in paper.alternate_datasets:
            alt_path = REPO_ROOT / alt
            assert alt_path.is_file(), f"Missing alternate dataset for {paper.id}: {alt_path}"


def test_registry_lookup_filtering_and_formatting():
    khan = get_paper("2608.05956")
    assert khan.short == "Khan & Dey"
    assert get_paper("arXiv:2608.05956") == khan
    assert get_paper("GUO2015_ECHO").id == "guo2015_echo"

    with pytest.raises(KeyError):
        get_paper("9999.99999")

    assert get_lineage("koopman_edmd_rff").title == "Koopman Operator & EDMD/RFF"
    with pytest.raises(KeyError):
        get_lineage("nonexistent_lineage")

    spectral_papers = list_papers(module="spectral.py")
    assert {p.id for p in spectral_papers} >= {"2608.05956", "2610.28285", "2506.15589", "2602.03794", "2603.20324"}

    placebo_papers = list_papers(module="placebos.py")
    assert {p.id for p in placebo_papers} == {"2410.19685", "guo2015_echo", "1112.3670"}

    integrity_papers = list_papers(lens="integrity")
    assert {"2612.03780", "2605.15343", "2606.00820"}.issubset({p.id for p in integrity_papers})

    md = format_references_markdown()
    table = format_references_table()
    for paper in PRIMARY_PAPERS:
        assert paper.id in md
        assert paper.id in table
    for lineage in FOUNDATIONAL_LINEAGES:
        assert lineage.id in md
        assert lineage.id in table


def test_export_bibtex_valid_for_all_14_papers():
    bib = export_bibtex()
    entries = re.findall(r"@(article|inproceedings)\{([^,]+),", bib)
    assert len(entries) == 14
    citekeys = [key for _, key in entries]
    assert len(set(citekeys)) == 14

    depth = 0
    for ch in bib:
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            assert depth >= 0
    assert depth == 0

    for paper in PRIMARY_PAPERS:
        subset = export_bibtex([paper.id])
        assert paper.url in subset
        assert f"year={{{paper.year}}}" in subset
        assert "title={" in subset
        assert "author={" in subset


def test_fast_replication_all_14_papers_and_artifacts(tmp_path: Path):
    manifest = run_all_replications(mode="fast", out_dir=tmp_path)

    serialized_manifest = json.dumps(manifest, allow_nan=False)
    assert serialized_manifest
    assert manifest["schema_version"] == REPLICATION_SCHEMA_VERSION
    assert manifest["total_papers"] == 14
    assert manifest["passed_count"] == 14
    assert manifest["all_passed"] is True
    assert (tmp_path / "manifest.replication.json").is_file()

    for paper in PRIMARY_PAPERS:
        receipt = manifest["papers"][paper.id]
        raw_json = json.dumps(receipt, allow_nan=False)
        assert raw_json
        assert receipt["schema_version"] == REPLICATION_SCHEMA_VERSION
        assert receipt["paper_id"] == paper.id
        assert receipt["mode"] == "fast"
        assert receipt["passed"] is True
        assert receipt["klens_version"]
        assert receipt["timestamp_utc"].endswith("Z")
        assert receipt["cli_repro_command"].startswith("klens run ")
        assert receipt["dataset_sha256"].startswith("sha256:")
        expected_sha = "sha256:" + hashlib.sha256((REPO_ROOT / paper.default_dataset).read_bytes()).hexdigest()
        assert receipt["dataset_sha256"] == expected_sha
        assert receipt["verdict"].strip()

        metrics = receipt["metrics"]
        missing_keys = set(paper.replication_metrics) - set(metrics.keys())
        assert not missing_keys, f"{paper.id} missing metrics: {missing_keys}"

        guards = receipt["epistemic_guards"]
        assert guards
        for guard in guards:
            assert set(guard.keys()) == {"code", "label", "status", "detail"}
            assert guard["status"] in {"pass", "caution", "guard_active", "info"}

        checks = receipt["checks"]
        assert checks
        for chk in checks:
            assert set(chk.keys()) == {"name", "passed", "observed", "expectation"}
            assert chk["passed"] is True

        rec_file = Path(receipt["artifacts"]["replication_json"])
        bun_file = Path(receipt["artifacts"]["bundle_json"])
        assert rec_file.is_file()
        assert bun_file.is_file()
        assert json.loads(rec_file.read_text(encoding="utf-8"))["paper_id"] == paper.id
        assert json.loads(bun_file.read_text(encoding="utf-8"))["schema_version"] == "klens.bundle.v1"


@pytest.mark.parametrize("paper", PRIMARY_PAPERS, ids=[p.id for p in PRIMARY_PAPERS])
def test_active_source_mode_on_custom_transcript(paper: PaperReference):
    custom_path = "samples/debate_bush_clinton_perot_1992.json"
    receipt = run_paper_replication(
        paper.id,
        mode="active_source",
        transcript_path=custom_path,
    )
    assert json.dumps(receipt, allow_nan=False)
    assert receipt["mode"] == "active_source"
    assert receipt["dataset_path"] == custom_path
    assert receipt["passed"] is True
    assert set(paper.replication_metrics).issubset(receipt["metrics"].keys())


def test_active_source_requires_transcript_path_and_valid_mode():
    with pytest.raises(ValueError):
        run_paper_replication("2608.05956", mode="active_source")
    with pytest.raises(ValueError):
        run_paper_replication("2608.05956", mode="invalid_mode")


def test_full_mode_split_cp_loto_echo_agenda_and_cross_trace():
    cp_receipt = run_paper_replication("2610.28285", mode="full")
    assert json.dumps(cp_receipt, allow_nan=False)
    assert cp_receipt["passed"] is True
    assert cp_receipt["metrics"]["calibration_mode"] == "split_cp"
    assert cp_receipt["metrics"]["exchangeable"] is True
    assert cp_receipt["metrics"]["n_calibration"] >= 9
    assert cp_receipt["metrics"]["q_primary_is_infinite"] is False
    assert cp_receipt["metrics"]["q_primary_exact"] is not None
    assert cp_receipt["cross_trace_summary"]["n_traces"] >= 10

    echo_receipt = run_paper_replication("guo2015_echo", mode="full")
    assert json.dumps(echo_receipt, allow_nan=False)
    assert echo_receipt["passed"] is True
    assert echo_receipt["metrics"]["centering_mode"] == "loto_global"
    assert echo_receipt["metrics"]["n_traces_evaluated"] >= 2

    power_receipt = run_paper_replication("1112.3670", mode="full")
    assert json.dumps(power_receipt, allow_nan=False)
    assert power_receipt["passed"] is True
    assert power_receipt["cross_trace_summary"]["n_traces"] >= 2

    okawa_receipt = run_paper_replication("2608.02827", mode="full")
    assert json.dumps(okawa_receipt, allow_nan=False)
    assert okawa_receipt["passed"] is True
    assert okawa_receipt["cross_trace_summary"]["n_traces"] >= 2
    assert "lambda_2" in okawa_receipt["cross_trace_summary"]["numeric_metric_ranges"]
