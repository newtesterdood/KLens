from __future__ import annotations

import http.server
import json
import threading

import numpy as np
import pytest

from klens.engine import AnalysisRequest, run_analysis
from klens.ingest import (
    DIARIZER_TO_LEDGER_TRACK,
    NARRATOR_SPEAKER,
    TRACK_CHARACTER,
    TRACK_EVENT,
    TRACK_NARRATOR,
    TRACK_SETTING,
    VALID_TRACKS,
    DiarizationResult,
    DiarizedTurn,
    diarize_file,
    diarize_text,
)


NOVEL_SAMPLE = """
CHAPTER I — The Council Hall

[Setting: A stone chamber lit by tall iron lanterns at dusk.]

Rain drummed steadily against the narrow gothic windows as the delegates assembled.

"We cannot postpone the treaty vote any longer," said Darcy.

Elizabeth replied, "A hasty decree will fracture the coalition before winter."

"And yet the border garrisons are already waiting for orders."

"Let them hold position until dawn," he answered, folding the parchment.

Suddenly, an explosion shook the outer gate and alarms sounded across the yard!

"What was that?" Elizabeth crossed to the window. "A signal flare is rising over the river."

CHAPTER II — The Reckoning

[Setting: The courtyard under storm clouds at midnight.]

The lanterns swung wildly in the cold wind.

"The northern bridge has fallen," said Darcy.

Elizabeth replied, "Then we march at first light with every banner raised."

"Agreed, though the road will be treacherous."

"We have no other path left."

CHAPTER III — The Dawn Accord

[Setting: The ridge overlooking the valley at sunrise.]

Morning mist cleared across the quiet fields.

"The vanguard is in formation," said Darcy.

Elizabeth replied, "Sound the horns and open the eastern gate."
"""


PLAY_SAMPLE = """
[Scene: The Agora at high noon]

INT. COUNCIL CHAMBER - DAY

SOCRATES: Tell me, Euthyphro, what is the nature of piety?
EUTHYPHRO: Piety is doing what is pleasing to the gods, Socrates.
[Enter ANYTUS]
SOCRATES: Then do the gods never disagree among themselves on justice?
[Event: A herald's trumpet sounds from the steps of the Acropolis.]
EUTHYPHRO: They quarrel endlessly, as the old poets recount.
**Alice**: Notice how Euthyphro shifts his definition under questioning.
[Bob] That contradiction drives the entire dialogue forward.

HAMLET
To be, or not to be, that is the question.
"""


def test_rules_novel_four_tracks_and_dialogue_attribution():
    res = diarize_text(NOVEL_SAMPLE, title="Council Chronicles", backend="rules")
    assert isinstance(res, DiarizationResult)
    assert res.title == "Council Chronicles"
    assert res.backend == "rules"
    assert res.narrator_mode == "context_only"

    for track in VALID_TRACKS:
        assert res.track_counts[track] >= 1

    assert "Darcy" in res.speakers
    assert "Elizabeth" in res.speakers
    assert NARRATOR_SPEAKER not in res.speakers
    assert len(res.chapters) >= 3
    assert any("CHAPTER I" in ch for ch in res.chapters)
    assert any("CHAPTER II" in ch for ch in res.chapters)
    assert any("CHAPTER III" in ch for ch in res.chapters)

    char_turns = [t for t in res.turns if t.track == TRACK_CHARACTER]
    assert char_turns[0].speaker == "Darcy"
    assert "postpone the treaty vote" in char_turns[0].text
    assert char_turns[1].speaker == "Elizabeth"
    assert "hasty decree" in char_turns[1].text
    assert char_turns[2].speaker == "Darcy"
    assert char_turns[2].attribution_method == "rules_alternating"
    assert char_turns[3].speaker == "Elizabeth"
    assert char_turns[3].attribution_method == "rules_pronoun"

    assert any(
        t.track == TRACK_EVENT and "explosion" in t.text.lower()
        for t in res.turns
    )
    assert any(
        t.track == TRACK_NARRATOR and t.speaker == NARRATOR_SPEAKER
        for t in res.turns
    )
    assert any(
        t.track == TRACK_SETTING and "stone chamber" in t.text.lower()
        for t in res.turns
    )

    rounds = sorted({t.round_id for t in res.turns if t.track == TRACK_CHARACTER})
    assert len(rounds) >= 3
    assert [t.turn_index for t in res.turns] == list(range(len(res.turns)))


def test_rules_play_and_screenplay_formats():
    res = diarize_text(PLAY_SAMPLE, title="Agora Remix")
    assert res.track_counts[TRACK_SETTING] >= 2
    assert res.track_counts[TRACK_EVENT] >= 2
    assert res.track_counts[TRACK_CHARACTER] >= 6
    assert set(["SOCRATES", "EUTHYPHRO", "Alice", "Bob", "HAMLET"]).issubset(
        set(res.speakers)
    )
    hamlet_turns = [t for t in res.turns if t.speaker == "HAMLET"]
    assert len(hamlet_turns) == 1
    assert "To be, or not to be" in hamlet_turns[0].text


def test_narrator_mode_and_to_klens_turns():
    ctx_res = diarize_text(NOVEL_SAMPLE, narrator_mode="context_only")
    turns_default = ctx_res.to_klens_turns()
    assert all(t["speaker"] != NARRATOR_SPEAKER for t in turns_default)
    assert all(t["track"] == TRACK_CHARACTER for t in turns_default)

    turns_with_nar = ctx_res.to_klens_turns(include_narrator_in_manifold=True)
    assert any(t["speaker"] == NARRATOR_SPEAKER for t in turns_with_nar)

    man_res = diarize_text(NOVEL_SAMPLE, narrator_mode="manifold")
    turns_man = man_res.to_klens_turns()
    assert any(t["speaker"] == NARRATOR_SPEAKER for t in turns_man)


def test_max_speakers_and_turns_per_round_subdivision():
    lines = ["CHAPTER I — Single Chapter Debate\n"]
    for i in range(6):
        lines.append(f'ALICE: Argument alpha number {i} on policy reform.')
        lines.append(f'BOB: Counterpoint beta number {i} on budget safety.')
    lines.append('CAROL: One brief remark from the gallery.')
    lines.append('DAVE: Another single remark from the back row.')
    text = "\n".join(lines)

    res = diarize_text(
        text,
        max_speakers=2,
        turns_per_round=4,
    )
    assert res.speakers == ["ALICE", "BOB"]
    assert len(res.speakers) <= 2
    char_rounds = sorted({t.round_id for t in res.turns if t.track == TRACK_CHARACTER})
    assert len(char_rounds) >= 3


def test_end_to_end_klens_engine_and_bundle_v1(tmp_path):
    res = diarize_text(NOVEL_SAMPLE, title="Council E2E")
    klens_turns = res.to_klens_turns()
    req = AnalysisRequest(
        turns=klens_turns,
        encoder_mode="tfidf",
        title=res.title,
        narrator_mode=res.narrator_mode,
    )
    analysis = run_analysis(req)
    assert analysis.bundle.get("schema_version") == "klens.bundle.v1"
    assert analysis.state.num_rounds >= 3
    assert analysis.state.num_speakers == 2

    out_json = tmp_path / "council.klens.json"
    saved_path = res.save_json(str(out_json))
    assert saved_path == str(out_json)
    assert out_json.exists()

    req_file = AnalysisRequest(
        transcript_path=saved_path,
        encoder_mode="tfidf",
    )
    file_analysis = run_analysis(req_file)
    assert file_analysis.bundle.get("schema_version") == "klens.bundle.v1"
    blocks = file_analysis.bundle["context_track"]["blocks"]
    kinds = {b["kind"] for b in blocks}
    assert {"setting_anchor", "utterance", "event_shock", "prose"}.issubset(kinds)


def test_diarize_file_formats(tmp_path):
    md_path = tmp_path / "play_notes.md"
    md_path.write_text(PLAY_SAMPLE, encoding="utf-8")
    md_res = diarize_file(str(md_path))
    assert "SOCRATES" in md_res.speakers

    txt_path = tmp_path / "novel_excerpt.txt"
    txt_path.write_text(NOVEL_SAMPLE, encoding="utf-8")
    txt_res = diarize_file(str(txt_path))
    assert txt_res.speakers == ["Darcy", "Elizabeth"]

    klens_json = tmp_path / "saved.klens.json"
    txt_res.save_json(str(klens_json))
    reloaded = diarize_file(str(klens_json))
    assert reloaded.speakers == txt_res.speakers
    assert reloaded.track_counts == txt_res.track_counts

    jsonl_path = tmp_path / "stream.jsonl"
    jsonl_rows = [
        {"speaker": "Alice", "text": "We should verify the invariant first.", "chapter": "Ch1"},
        {"speaker": "Bob", "text": "Agreed, let us test edge cases.", "chapter": "Ch1"},
        {"speaker": "[Narrator]", "text": "The room fell quiet.", "track": "narrator", "chapter": "Ch1"},
        {"speaker": "Alice", "text": "Now advance to phase two.", "chapter": "Ch2"},
        {"speaker": "Bob", "text": "Phase two benchmarks look solid.", "chapter": "Ch2"},
    ]
    jsonl_path.write_text(
        "\n".join(json.dumps(r) for r in jsonl_rows),
        encoding="utf-8",
    )
    jsonl_res = diarize_file(str(jsonl_path))
    assert jsonl_res.speakers == ["Alice", "Bob"]
    assert jsonl_res.track_counts[TRACK_NARRATOR] == 1


def test_to_causal_ledger_four_tracks_and_causal_safety():
    res = diarize_text(NOVEL_SAMPLE, title="Causal Test")
    ledger = res.to_causal_ledger()

    ledger_tracks = {ev.track for ev in ledger.events()}
    for expected in DIARIZER_TO_LEDGER_TRACK.values():
        assert expected in ledger_tracks

    assert len(ledger.setting_anchors()) >= 1
    assert len(ledger.events(tracks=("prose",))) >= 1

    state = ledger.to_interaction_state()
    state.assert_causal_safe()
    assert state.exogenous_shocks
    assert len(state.scene_boundaries) >= 1
    assert set(state.speakers) == {"Darcy", "Elizabeth"}

    custom_ledger = res.to_causal_ledger(
        encoder_fn=lambda texts: np.ones((len(texts), 6), dtype=float)
    )
    assert custom_ledger.dim == 6
    custom_ledger.to_interaction_state().assert_causal_safe()


def test_onnx_backend_graceful_fallback_and_disambiguation(monkeypatch):
    import sys
    import types

    fake_hf = types.ModuleType("huggingface_hub")

    def _raise_missing(**kwargs):
        raise FileNotFoundError("no cached onnx weights")

    fake_hf.hf_hub_download = _raise_missing
    monkeypatch.setitem(sys.modules, "huggingface_hub", fake_hf)

    fallback_res = diarize_text(NOVEL_SAMPLE, backend="onnx")
    assert fallback_res.backend == "rules"
    assert all(t.attribution_method == "rules_fallback" for t in fallback_res.turns)
    assert "Darcy" in fallback_res.speakers and "Elizabeth" in fallback_res.speakers

    fake_hf.hf_hub_download = lambda **kwargs: "/tmp/dummy"
    fake_ort = types.ModuleType("onnxruntime")
    fake_tok = types.ModuleType("tokenizers")
    fake_tok.Tokenizer = object
    monkeypatch.setitem(sys.modules, "onnxruntime", fake_ort)
    monkeypatch.setitem(sys.modules, "tokenizers", fake_tok)

    class _FakeOnnxEncoder:
        def __init__(self, **kwargs):
            pass

        def encode_texts(self, texts):
            out = []
            for txt in texts:
                low = txt.lower()
                if "treaty" in low or "garrison" in low or "bridge" in low:
                    out.append(np.array([1.0, 0.0, 0.0]))
                else:
                    out.append(np.array([0.0, 1.0, 0.0]))
            return np.vstack(out)

    import klens.encoders as enc_mod

    monkeypatch.setattr(enc_mod, "OnnxDenseTextEncoder", _FakeOnnxEncoder)
    onnx_res = diarize_text(NOVEL_SAMPLE, backend="onnx")
    assert onnx_res.backend == "onnx"
    assert any(t.attribution_method == "onnx_continuity" for t in onnx_res.turns)


def test_local_llm_backend_offline_fallback_and_mock_server():
    offline_res = diarize_text(
        NOVEL_SAMPLE,
        backend="local-llm",
        local_llm_url="http://127.0.0.1:9/v1/chat/completions",
    )
    assert offline_res.backend == "rules"
    assert all(t.attribution_method == "rules_fallback" for t in offline_res.turns)
    assert offline_res.speakers == ["Darcy", "Elizabeth"]

    canned_turns = [
        {"track": "setting", "speaker": "[Setting]", "text": "The Harbor", "chapter": "Act I"},
        {"track": "character", "speaker": "Alice", "text": "Hold the line.", "chapter": "Act I"},
        {"track": "character", "speaker": "Bob", "text": "Standing ready.", "chapter": "Act I"},
        {"track": "event", "speaker": "[Event]", "text": "Signal horn blows.", "chapter": "Act II"},
        {"track": "character", "speaker": "Alice", "text": "Advance now.", "chapter": "Act II"},
        {"track": "character", "speaker": "Bob", "text": "Moving forward.", "chapter": "Act II"},
    ]

    class _Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            _ = self.rfile.read(length)
            body = json.dumps(
                {"choices": [{"message": {"content": json.dumps(canned_turns)}}]}
            ).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format, *args):
            return

    server = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    port = server.server_port
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        llm_res = diarize_text(
            "Ignored raw text",
            backend="local-llm",
            local_llm_url=f"http://127.0.0.1:{port}/v1/chat/completions",
            local_llm_model="test-model",
        )
    finally:
        server.shutdown()
        server.server_close()

    assert llm_res.backend == "local-llm"
    assert llm_res.speakers == ["Alice", "Bob"]
    assert llm_res.track_counts[TRACK_EVENT] == 1
    assert all(t.attribution_method == "local_llm" for t in llm_res.turns)


def test_validation_and_empty_input():
    empty = diarize_text("   \n\t  ")
    assert empty.turns == []
    assert empty.speakers == []
    assert empty.chapters == []

    with pytest.raises(ValueError):
        diarize_text("hello", backend="cloud")
    with pytest.raises(ValueError):
        diarize_text("hello", narrator_mode="invalid")
    with pytest.raises(ValueError):
        diarize_text("hello", max_speakers=0)
    with pytest.raises(ValueError):
        diarize_text("hello", turns_per_round=0)
    with pytest.raises(FileNotFoundError):
        diarize_file("/nonexistent/path/to/book.txt")
    with pytest.raises(ValueError):
        bad_kwargs: dict[str, object] = {
            "round_id": 1,
            "speaker": "A",
            "text": "hi",
            "track": "bad",
            "confidence": 0.5,
        }
        DiarizedTurn(**bad_kwargs)
