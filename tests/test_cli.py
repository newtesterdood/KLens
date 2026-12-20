import json
import os
from pathlib import Path
import tempfile
import pytest

from klens import __version__
from klens.cli import build_parser, main


def test_cli_demo(capsys):
    with tempfile.TemporaryDirectory() as tmpdir:
        csv_path = os.path.join(tmpdir, "demo_out.csv")
        ret = main(["demo", "--output", csv_path, "--t-cert-limit", "50"])
        assert ret == 0

        captured = capsys.readouterr()
        assert "KLens" in captured.out
        assert "Round  2" in captured.out
        assert "Round  3" in captured.out
        assert os.path.exists(csv_path)


def test_cli_run_json(capsys):
    with tempfile.TemporaryDirectory() as tmpdir:
        json_path = os.path.join(tmpdir, "turns.json")
        csv_path = os.path.join(tmpdir, "run_out.csv")

        turns_data = [
            {"round": 1, "speaker": "A1", "text": "Auditing is mandatory for model integrity."},
            {"round": 1, "speaker": "A2", "text": "Cost efficiency requires fewer audits."},
            {"round": 2, "speaker": "A1", "text": "Selective auditing is acceptable."},
            {"round": 2, "speaker": "A2", "text": "We agree on selective auditing compromise."},
        ]
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(turns_data, f)

        ret = main(["run", json_path, "--output", csv_path])
        assert ret == 0
        assert os.path.exists(csv_path)


def test_cli_version_and_pyproject_synced(capsys):
    assert __version__ == "0.2.0"
    with pytest.raises(SystemExit) as exc_info:
        main(["--version"])
    assert exc_info.value.code == 0
    captured = capsys.readouterr()
    assert "0.2.0" in captured.out

    pyproject = (Path(__file__).resolve().parent.parent / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "0.2.0"' in pyproject


def test_cli_help_lists_all_7_backbones_and_cast_narrator_flags(capsys):
    for subcmd in ("run", "plot"):
        with pytest.raises(SystemExit) as exc_info:
            main([subcmd, "--help"])
        assert exc_info.value.code == 0
        help_txt = capsys.readouterr().out
        for preset in ("minilm", "bge-base", "e5-base", "gte-modernbert", "me5-base", "pm-mpnet", "pm-minilm"):
            assert preset in help_txt
        assert "--max-speakers" in help_txt
        assert "--narrator-mode" in help_txt


def test_cli_max_speakers_and_narrator_mode_execution(tmp_path):
    turns_data = [
        {"round": 1, "speaker": "[Narrator]", "text": "The council chamber convenes in silence."},
        {"round": 1, "speaker": "Alpha", "text": "Strict regulation protects system reliability."},
        {"round": 1, "speaker": "Beta", "text": "Rapid deployment matters more than heavy auditing."},
        {"round": 1, "speaker": "Gamma", "text": "We briefly note an editorial footnote."},
        {"round": 2, "speaker": "[Narrator]", "text": "Tensions rise across the table."},
        {"round": 2, "speaker": "Alpha", "text": "Strict regulation remains essential for safety."},
        {"round": 2, "speaker": "Beta", "text": "Balanced deployment with targeted auditing can work."},
    ]
    json_path = tmp_path / "narrated.json"
    csv_path = tmp_path / "out.csv"
    bundle_path = tmp_path / "out.klens.json"
    json_path.write_text(json.dumps(turns_data), encoding="utf-8")

    rc = main(
        [
            "run",
            str(json_path),
            "--output",
            str(csv_path),
            "--bundle",
            str(bundle_path),
            "--max-speakers",
            "2",
            "--narrator-mode",
            "context_only",
        ]
    )
    assert rc == 0
    bundle = json.loads(bundle_path.read_text(encoding="utf-8"))
    in_manifold = [s["name"] for s in bundle["speakers"] if s["in_manifold"]]
    assert len(in_manifold) == 2
    assert "[Narrator]" not in in_manifold
    assert bundle["meta"]["cast_filter"]["max_manifold_speakers"] == 2
    assert bundle["meta"]["narrator_mode"] == "context_only"
    assert bundle["context_track"]["total_blocks"] == len(turns_data)

    parser = build_parser()
    parsed = parser.parse_args(
        ["run", str(json_path), "--backbone", "me5-base", "--max-speakers", "4", "--narrator-mode", "manifold"]
    )
    assert parsed.backbone == "me5-base"
    assert parsed.max_speakers == 4
    assert parsed.narrator_mode == "manifold"
