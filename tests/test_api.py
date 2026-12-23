from __future__ import annotations

import base64
import hashlib
import http.client
import json
import os
from pathlib import Path
import socket
import statistics
import struct
import urllib.error
import urllib.request

import pytest

from klens.api import (
    STREAM_DELTA_SCHEMA_VERSION,
    KLensApiServer,
    create_fastapi_app,
    start_server,
)

_WS_MAGIC = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
_NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _http_get(url: str) -> tuple[int, dict[str, str], bytes]:
    with _NO_PROXY_OPENER.open(url, timeout=30) as resp:
        headers = {k.lower(): v for k, v in resp.headers.items()}
        return resp.status, headers, resp.read()


def _http_post_json(url: str, payload: dict) -> tuple[int, dict]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with _NO_PROXY_OPENER.open(req, timeout=60) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def _ws_send_masked_text(sock: socket.socket, text: str) -> None:
    payload = text.encode("utf-8")
    mask = b"\x37\xfa\x21\x3d"
    n = len(payload)
    if n < 126:
        header = struct.pack("!BB", 0x81, 0x80 | n)
    elif n <= 65535:
        header = struct.pack("!BBH", 0x81, 0x80 | 126, n)
    else:
        header = struct.pack("!BBQ", 0x81, 0x80 | 127, n)
    masked = bytes(payload[i] ^ mask[i & 3] for i in range(n))
    sock.sendall(header + mask + masked)


def _ws_send_close(sock: socket.socket) -> None:
    mask = b"\x11\x22\x33\x44"
    payload = b"\x03\xe8"
    masked = bytes(payload[i] ^ mask[i & 3] for i in range(2))
    sock.sendall(struct.pack("!BB", 0x88, 0x82) + mask + masked)


def _recv_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise EOFError("Unexpected EOF reading WebSocket frame.")
        buf.extend(chunk)
    return bytes(buf)


def _ws_read_frame(sock: socket.socket) -> tuple[int, bytes]:
    b1, b2 = _recv_exact(sock, 2)
    opcode = b1 & 0x0F
    masked = bool(b2 & 0x80)
    length = b2 & 0x7F
    if length == 126:
        length = struct.unpack("!H", _recv_exact(sock, 2))[0]
    elif length == 127:
        length = struct.unpack("!Q", _recv_exact(sock, 8))[0]
    mask = _recv_exact(sock, 4) if masked else b""
    payload = _recv_exact(sock, length) if length > 0 else b""
    if masked and length > 0:
        payload = bytes(payload[i] ^ mask[i & 3] for i in range(length))
    return opcode, payload


@pytest.fixture()
def live_server(tmp_path: Path):
    srv: KLensApiServer = start_server(
        host="127.0.0.1",
        port=0,
        corpus_dir="samples",
        background=True,
        cache_dir=tmp_path / "cache",
    )
    try:
        yield srv
    finally:
        srv.close()


def test_health_atlas_and_act0_html(live_server: KLensApiServer) -> None:
    status, _, raw = _http_get(f"{live_server.base_url}/api/v1/health")
    assert status == 200
    health = json.loads(raw.decode("utf-8"))
    assert health["status"] == "ok"
    from klens.render_svg import ALL_SVG_STYLES
    assert health["styles_count"] == len(ALL_SVG_STYLES)
    assert health["papers_count"] == 14
    assert health["transport"] == "stdlib_http_ws"

    status, _, raw_atlas = _http_get(f"{live_server.base_url}/api/v1/atlas")
    assert status == 200
    atlas = json.loads(raw_atlas.decode("utf-8"))
    assert atlas["counts"]["papers"] == 14
    assert atlas["counts"]["transcripts"] >= 20
    assert any(
        "debate_bush_clinton_perot_1992.json" in t["path"]
        for t in atlas["transcripts"]
    )

    status, headers, html_bytes = _http_get(f"{live_server.base_url}/")
    assert status == 200
    assert "text/html" in headers["content-type"]
    html_text = html_bytes.decode("utf-8")
    assert "#f5f1e8" in html_text
    assert "Act 0 Corpus Atlas" in html_text
    assert "CLI-First Run Configuration" in html_text
    assert "2610.28285" in html_text
    assert "debate_bush_clinton_perot_1992" in html_text


def test_analysis_bundle_live_shortcut_svg_and_surfaces(live_server: KLensApiServer) -> None:
    status, created = _http_post_json(
        f"{live_server.base_url}/api/v1/analyses",
        {"transcript_path": "samples/debate_bush_clinton_perot_1992.json", "encoder_mode": "tfidf"},
    )
    assert status == 200
    aid = created["analysis_id"]
    assert created["primary_url"].endswith("/journey")
    assert created["bundle_url"].endswith("/bundle")
    assert created["csv_url"].endswith("/csv")
    assert created["workbench_url"].endswith("/workbench")
    assert created["monograph_url"].endswith("/monograph")

    status, _, bundle_bytes = _http_get(f"{live_server.base_url}{created['bundle_url']}")
    assert status == 200
    bundle = json.loads(bundle_bytes.decode("utf-8"))
    assert bundle["analysis_id"] == aid

    z_path = live_server.analysis_store.get_z_sidecar_path(aid)
    assert z_path.is_file()
    z_before_bytes = z_path.read_bytes()
    z_before_mtime = z_path.stat().st_mtime_ns

    status, shortcut = _http_post_json(
        f"{live_server.base_url}{created['shortcut_url']}",
        {"shortcut_round_idx": 2, "blend_alpha": 0.4},
    )
    assert status == 200
    assert shortcut["z_sidecar_readonly"] is True
    assert 0.0 <= shortcut["short_lambda_2"] <= 2.0
    assert shortcut["terminal_reduction_pct"] > 0.0
    assert len(shortcut["base_norms"]) == len(shortcut["short_norms"])
    assert z_path.read_bytes() == z_before_bytes
    assert z_path.stat().st_mtime_ns == z_before_mtime

    status, headers, svg_bytes = _http_get(
        f"{live_server.base_url}/api/v1/analyses/{aid}/svg/triad?theme=paper&density=compact"
    )
    assert status == 200
    assert "image/svg+xml" in headers["content-type"]
    svg_text = svg_bytes.decode("utf-8")
    assert svg_text.startswith("<svg")

    status, _, wb_bytes = _http_get(f"{live_server.base_url}{created['workbench_url']}")
    assert status == 200
    assert "window.__KLENS_BUNDLE__" in wb_bytes.decode("utf-8")

    status, _, mono_bytes = _http_get(f"{live_server.base_url}{created['monograph_url']}")
    assert status == 200
    assert "window.__KLENS_MONOGRAPH__" in mono_bytes.decode("utf-8")

    status, csv_headers, csv_bytes = _http_get(f"{live_server.base_url}{created['csv_url']}")
    assert status == 200
    assert "text/csv" in csv_headers["content-type"]
    assert "round_id,active_agents,lambda_2" in csv_bytes.decode("utf-8")

    status, _, exp_bytes = _http_get(f"{live_server.base_url}/api/v1/analyses/{aid}/export?surface=journey&potential_mode=linear")
    assert status == 200
    exp_text = exp_bytes.decode("utf-8")
    assert 'window.__KLENS_DEFAULT_SURFACE__ = "journey"' in exp_text
    assert '"potentialMode":"linear"' in exp_text


def test_cli_parity_api_endpoints(live_server: KLensApiServer) -> None:
    status, demo = _http_post_json(f"{live_server.base_url}/api/v1/demo", {"encoder_mode": "tfidf"})
    assert status == 200
    assert demo["primary_url"].endswith("/journey")
    assert "klens demo" in demo["cli_command"]

    status, cmp_res = _http_post_json(
        f"{live_server.base_url}/api/v1/compare",
        {
            "trace_a": "samples/debate_bush_clinton_perot_1992.json",
            "trace_b": "samples/debate_kennedy_nixon_1960.json",
            "encoder_mode": "tfidf",
        },
    )
    assert status == 200
    assert "comparison" in cmp_res and "cli_command" in cmp_res
    assert "klens compare" in cmp_res["cli_command"]

    status, ing_res = _http_post_json(
        f"{live_server.base_url}/api/v1/ingest",
        {
            "text": "ALICE: We must prioritize safety reviews.\nBOB: Speed matters more for launch.\nALICE: Let us adopt a hybrid gate.",
            "title": "Inline Test Script",
        },
    )
    assert status == 200
    assert ing_res["turn_count"] >= 2
    assert "klens ingest" in ing_res["cli_command"]

    status, cal_res = _http_post_json(
        f"{live_server.base_url}/api/v1/calibrate",
        {"corpus_dir": "samples", "backbones": ["tfidf"], "no_hybrid": True, "no_placebos": True, "max_traces": 2},
    )
    assert status == 200
    assert cal_res["report"]["inventory"]["loaded"] >= 1
    assert "klens calibrate" in cal_res["cli_command"]

    status, _, bib_bytes = _http_get(f"{live_server.base_url}/api/v1/references?format=bibtex")
    assert status == 200
    assert "@" in bib_bytes.decode("utf-8")


def test_references_and_replication_endpoint(live_server: KLensApiServer) -> None:
    status, _, raw_refs = _http_get(f"{live_server.base_url}/api/v1/references")
    assert status == 200
    refs = json.loads(raw_refs.decode("utf-8"))
    assert len(refs["papers"]) == 14
    assert len(refs["lineages"]) == 4

    status, receipt = _http_post_json(
        f"{live_server.base_url}/api/v1/replicate/2610.28285",
        {"mode": "fast"},
    )
    assert status == 200
    assert receipt["schema_version"] == "klens.replication.v1"
    assert receipt["paper_id"] == "2610.28285"
    assert receipt["passed"] is True
    assert len(receipt["checks"]) >= 1


def test_websocket_stream_delta_and_dissent_intervention(live_server: KLensApiServer) -> None:
    status, session = _http_post_json(
        f"{live_server.base_url}/api/v1/streams",
        {"title": "WS Saturation Test"},
    )
    assert status == 201
    sid = session["session_id"]

    ws_key = base64.b64encode(os.urandom(16)).decode("ascii")
    expected_accept = base64.b64encode(
        hashlib.sha1((ws_key + _WS_MAGIC).encode("ascii")).digest()
    ).decode("ascii")

    sock = socket.create_connection((live_server.host, live_server.port), timeout=5.0)
    try:
        req = (
            f"GET {session['ws_url']} HTTP/1.1\r\n"
            f"Host: {live_server.host}:{live_server.port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {ws_key}\r\n"
            "Sec-WebSocket-Version: 13\r\n"
            "\r\n"
        ).encode("ascii")
        sock.sendall(req)

        raw_hdr = bytearray()
        while b"\r\n\r\n" not in raw_hdr:
            chunk = sock.recv(1024)
            assert chunk
            raw_hdr.extend(chunk)
        header_text = raw_hdr.split(b"\r\n\r\n", 1)[0].decode("ascii")
        assert "101 Switching Protocols" in header_text
        assert expected_accept in header_text

        turns = [
            {
                "speaker": "Alice",
                "text": "Quantum encryption protocols require lattice key exchange verification before deployment.",
                "track": "character",
            },
            {
                "speaker": "Bob",
                "text": "Fiscal liquidity reserves must stabilize sovereign bond yields across regional banks.",
                "track": "character",
            },
            {
                "speaker": "Alice",
                "text": "Judicial precedent on administrative deference constrains statutory agency rulemaking.",
                "track": "character",
            },
            {
                "speaker": "Bob",
                "text": "We fully agree on the baseline consensus and ratify the exact shared protocol.",
                "track": "character",
            },
            {
                "speaker": "Alice",
                "text": "We fully agree on the baseline consensus and ratify the exact shared protocol.",
                "track": "character",
            },
            {
                "speaker": "Bob",
                "text": "We fully agree on the baseline consensus and ratify the exact shared protocol.",
                "track": "character",
            },
        ]

        deltas: list[dict] = []
        for turn in turns:
            _ws_send_masked_text(sock, json.dumps(turn))
            opcode, payload = _ws_read_frame(sock)
            assert opcode == 0x1
            delta = json.loads(payload.decode("utf-8"))
            deltas.append(delta)

        _ws_send_close(sock)
    finally:
        sock.close()

    assert len(deltas) == 6
    latencies = [float(d["elapsed_ms"]) for d in deltas]
    assert all(ms < 250.0 for ms in latencies)
    assert statistics.median(latencies) < 60.0

    for idx, delta in enumerate(deltas):
        assert delta["schema_version"] == STREAM_DELTA_SCHEMA_VERSION
        assert delta["session_id"] == sid
        assert delta["seq"] == idx
        assert delta["tier"] in (1, 2, 3)
        assert "unlocked_instruments" in delta["warmup"]
        assert "veiled_instruments" in delta["warmup"]
        assert "label" in delta["warmup"]

    phases = [d["warmup"]["phase"] for d in deltas]
    assert phases[0] == "genesis"
    assert "ignition" in phases
    assert len(deltas[-1]["field"]["basins"]) >= 1

    all_cards = [c for d in deltas for c in d["intervention_cards"]]
    assert len(all_cards) >= 1
    assert any(c["paper_id"] == "2612.03780" for c in all_cards)

    status, _, snap_bytes = _http_get(f"{live_server.base_url}{session['snapshot_url']}")
    assert status == 200
    snap = json.loads(snap_bytes.decode("utf-8"))
    assert snap["total_turns"] == 6
    assert len(snap["intervention_history"]) >= 1


def test_workbench_shell_comparative_rerun_and_exports(live_server: KLensApiServer) -> None:
    # 1. Verify unified workbench shell & Archival Cotton / Dusk Folio design tokens
    status, _, html_bytes = _http_get(f"{live_server.base_url}/")
    assert status == 200
    html_text = html_bytes.decode("utf-8")
    for marker in (
        'role="tablist"',
        'id="tab-corpus"',
        'id="tab-inspect"',
        'id="tab-compare"',
        'id="tab-calibrate"',
        'id="tab-replicate"',
        'id="tab-stream"',
        'id="wb-run-tray"',
        'id="cfg-calibration-dir"',
        'id="cfg-t-cert-limit"',
        'id="cfg-max-factions"',
        'id="ingest-backend"',
        'id="ingest-turns-per-round"',
        'id="wb-exports-popover"',
        'id="shortcut-alpha-slider"',
        'id="compare-mode"',
        'id="wb-matrix-tbody"',
        'id="btn-replicate-all"',
        'id="btn-open-origin-monograph"',
        "#f5f1e8",
        "#151412",
        "#2f4562",
        "#973b1f",
        "#2e6d56",
        "#80540d",
    ):
        assert marker in html_text

    # 2. Analyze a run, verify GET /api/v1/analyses lists it, and re-run with new config
    status, run_a = _http_post_json(
        f"{live_server.base_url}/api/v1/analyses",
        {
            "transcript_path": "samples/debate_bush_clinton_perot_1992.json",
            "encoder_mode": "tfidf",
            "threshold_mode": "adaptive",
        },
    )
    assert status == 200
    assert run_a["z_sidecar_url"].endswith("/z-sidecar")
    assert run_a["rerun_url"].endswith("/rerun")

    status, run_b = _http_post_json(
        f"{live_server.base_url}{run_a['rerun_url']}",
        {"encoder_mode": "tfidf-300", "threshold_mode": "fixed"},
    )
    assert status == 200
    assert run_b["analysis_id"] != run_a["analysis_id"]

    status, _, list_bytes = _http_get(f"{live_server.base_url}/api/v1/analyses")
    assert status == 200
    listed = json.loads(list_bytes.decode("utf-8"))["analyses"]
    ids = {r["analysis_id"] for r in listed}
    assert run_a["analysis_id"] in ids
    assert run_b["analysis_id"] in ids

    # 3. Comparative analysis: pinned runs (A vs B) AND same-trace two-config sweep
    status, cmp_pinned = _http_post_json(
        f"{live_server.base_url}/api/v1/compare",
        {
            "analysis_id_a": run_a["analysis_id"],
            "analysis_id_b": run_b["analysis_id"],
            "label_a": "Adaptive TF-IDF",
            "label_b": "Fixed TF-IDF-300",
        },
    )
    assert status == 200
    assert cmp_pinned["analysis_a"]["analysis_id"] == run_a["analysis_id"]
    assert cmp_pinned["analysis_b"]["analysis_id"] == run_b["analysis_id"]
    assert "metric_deltas" in cmp_pinned and "delta" in cmp_pinned["metric_deltas"]
    assert len(cmp_pinned["round_series_a"]) >= 2
    assert len(cmp_pinned["round_series_b"]) >= 2

    status, cmp_same = _http_post_json(
        f"{live_server.base_url}/api/v1/compare",
        {
            "trace_a": "samples/debate_bush_clinton_perot_1992.json",
            "trace_b": "samples/debate_bush_clinton_perot_1992.json",
            "config_a": {"encoder_mode": "tfidf", "threshold_mode": "adaptive"},
            "config_b": {"encoder_mode": "tfidf", "threshold_mode": "fixed"},
        },
    )
    assert status == 200
    assert cmp_same["analysis_a"]["analysis_id"] != cmp_same["analysis_b"]["analysis_id"]

    # 4. Artifact exports: Z.npz sidecar, SVG/PNG plate, paper monograph with receipt, origin monograph
    status, z_headers, z_bytes = _http_get(f"{live_server.base_url}{run_a['z_sidecar_url']}")
    assert status == 200
    assert z_bytes[:2] == b"PK"  # ZIP-compressed .npz archive
    assert "attachment" in z_headers.get("content-disposition", "")

    status, png_headers, png_bytes = _http_get(
        f"{live_server.base_url}/api/v1/analyses/{run_a['analysis_id']}/plate/triad?format=png&theme=folio&density=compact"
    )
    assert status == 200
    assert png_headers["content-type"] == "image/png"
    assert png_bytes[:4] == b"\x89PNG"

    status, _, paper_mono = _http_get(
        f"{live_server.base_url}/api/v1/analyses/{run_a['analysis_id']}/monograph?paper_id=2610.28285&with_receipt=1"
    )
    assert status == 200
    assert "2610.28285" in paper_mono.decode("utf-8")

    status, _, origin_mono = _http_get(f"{live_server.base_url}/api/v1/monograph/origin?encoder=tfidf")
    assert status == 200
    assert "window.__KLENS_MONOGRAPH__" in origin_mono.decode("utf-8")

    # 5. Calibration C4 plate SVG inline
    status, cal_res = _http_post_json(
        f"{live_server.base_url}/api/v1/calibrate",
        {
            "corpus_dir": "samples",
            "backbones": ["tfidf"],
            "no_hybrid": True,
            "no_placebos": True,
            "max_traces": 2,
            "include_plate": True,
            "plate_theme": "folio",
        },
    )
    assert status == 200
    assert cal_res.get("c4_svg", "").lstrip().startswith("<svg")

    # 6. Replication active_source mode with custom transcript
    status, rep_custom = _http_post_json(
        f"{live_server.base_url}/api/v1/replicate/2608.05956",
        {
            "mode": "active_source",
            "transcript_path": "samples/debate_bush_clinton_perot_1992.json",
            "encoder_mode": "tfidf",
        },
    )
    assert status == 200
    assert rep_custom["mode"] == "active_source"
    assert "klens replicate 2608.05956" in rep_custom["cli_command"]


def test_representation_catalog_and_author_validation_ui(live_server: KLensApiServer) -> None:
    from klens.references.registry import PAPERS_BY_ID, PRIMARY_PAPERS
    from klens.render_svg import ALL_SVG_STYLES

    status, _, raw_cat = _http_get(f"{live_server.base_url}/api/v1/catalog")
    assert status == 200
    cat = json.loads(raw_cat.decode("utf-8"))
    assert cat["schema_version"] == "klens.representation_catalog.v1"

    lens_ids = [item["id"] for item in cat["lenses"]]
    assert lens_ids == list(ALL_SVG_STYLES)
    assert len(cat["surfaces"]) == 5

    for item in [*cat["surfaces"], *cat["lenses"]]:
        for field in (
            "title",
            "category",
            "invariant",
            "why_representation",
            "visual_channels",
            "blind_spots",
            "validation_check",
        ):
            assert str(item.get(field) or "").strip(), f"Missing {field} on {item['id']}"
        for pid in item.get("papers") or []:
            assert pid in PAPERS_BY_ID, f"Unknown paper_id {pid!r} in catalog item {item['id']}"

    lens_id_set = set(lens_ids)
    for paper in PRIMARY_PAPERS:
        for ln in paper.primary_lenses:
            assert ln in lens_id_set, f"Paper {paper.id} references uncataloged lens {ln!r}"

    status, _, html_bytes = _http_get(f"{live_server.base_url}/")
    assert status == 200
    html_text = html_bytes.decode("utf-8")
    assert 'id="inspect-rationale-box"' in html_text
    assert 'data-inspect-surface="lens"' in html_text
    assert 'data-open-paper-lens="conformal"' in html_text
    assert "Validate Receipt" in html_text
    assert "klens.representation_catalog.v1" in html_text


def test_create_fastapi_app_missing_dependency_error() -> None:
    try:
        import fastapi
        _ = fastapi
    except ImportError:
        with pytest.raises(ImportError, match=r"klens\[api\]"):
            create_fastapi_app()
    else:
        app = create_fastapi_app()
        assert app is not None
