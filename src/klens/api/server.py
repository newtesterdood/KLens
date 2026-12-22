from __future__ import annotations

import base64
import hashlib
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import queue
import socket
import struct
import threading
from typing import Any, Dict, List, Optional, Tuple
import urllib.parse

import klens
from klens.api.atlas import build_corpus_atlas, render_atlas_html
from klens.api.stream_service import LiveAnalysisStore, StreamSessionManager
from klens.engine import AnalysisRequest
from klens.monograph import build_story_from_bundle, compile_monograph_html
from klens.references import (
    FOUNDATIONAL_LINEAGES,
    PRIMARY_PAPERS,
    run_paper_replication,
)
from klens.render_svg import ALL_SVG_STYLES, render_lens_svg
from klens.ui_bundle import assemble_folio_html, assemble_furnas_html, assemble_journey_html

_WS_MAGIC = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"
_REPO_ROOT = Path(__file__).resolve().parents[3]


def _resolve_transcript_path(raw_path: str) -> str:
    candidate = Path(raw_path)
    if candidate.is_file():
        return str(candidate.resolve())
    repo_candidate = _REPO_ROOT / candidate
    if repo_candidate.is_file():
        return str(repo_candidate.resolve())
    raise FileNotFoundError(f"Transcript file not found: {raw_path}")


def _recv_exact(sock: socket.socket, n: int) -> Optional[bytes]:
    chunks: List[bytes] = []
    remaining = n
    while remaining > 0:
        try:
            chunk = sock.recv(remaining)
        except OSError:
            return None
        if not chunk:
            return None
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def _ws_read_frame(sock: socket.socket) -> Optional[Tuple[bool, int, bytes]]:
    header = _recv_exact(sock, 2)
    if header is None:
        return None
    b1, b2 = header[0], header[1]
    fin = bool(b1 & 0x80)
    opcode = b1 & 0x0F
    masked = bool(b2 & 0x80)
    length = b2 & 0x7F

    if length == 126:
        ext = _recv_exact(sock, 2)
        if ext is None:
            return None
        length = struct.unpack("!H", ext)[0]
    elif length == 127:
        ext = _recv_exact(sock, 8)
        if ext is None:
            return None
        length = struct.unpack("!Q", ext)[0]

    mask_key = b""
    if masked:
        mk = _recv_exact(sock, 4)
        if mk is None:
            return None
        mask_key = mk

    payload = _recv_exact(sock, length) if length > 0 else b""
    if payload is None:
        return None

    if masked and length > 0:
        unmasked = bytearray(payload)
        for i in range(length):
            unmasked[i] ^= mask_key[i & 3]
        payload = bytes(unmasked)

    return fin, opcode, payload


def _ws_encode_frame(opcode: int, payload: bytes) -> bytes:
    n = len(payload)
    b1 = 0x80 | (opcode & 0x0F)
    if n < 126:
        header = struct.pack("!BB", b1, n)
    elif n <= 65535:
        header = struct.pack("!BBH", b1, 126, n)
    else:
        header = struct.pack("!BBQ", b1, 127, n)
    return header + payload


def _ws_send_frame(
    sock: socket.socket,
    send_lock: threading.Lock,
    opcode: int,
    payload: bytes,
) -> None:
    frame = _ws_encode_frame(opcode, payload)
    with send_lock:
        sock.sendall(frame)


def _health_payload(transport: str) -> Dict[str, Any]:
    return {
        "status": "ok",
        "version": str(getattr(klens, "__version__", "0.2.0")),
        "styles_count": len(ALL_SVG_STYLES),
        "papers_count": len(PRIMARY_PAPERS),
        "transport": transport,
    }


def _references_payload() -> Dict[str, Any]:
    return {
        "papers": [p.to_dict() for p in PRIMARY_PAPERS],
        "lineages": [lin.to_dict() for lin in FOUNDATIONAL_LINEAGES],
    }


def _build_analysis_request(body: Dict[str, Any]) -> AnalysisRequest:
    transcript_path = body.get("transcript_path")
    turns = body.get("turns")
    resolved_path: Optional[str] = None
    if transcript_path is not None and str(transcript_path).strip():
        resolved_path = _resolve_transcript_path(str(transcript_path).strip())
    elif turns is None:
        raise ValueError("Provide either 'transcript_path' or 'turns'.")

    return AnalysisRequest(
        transcript_path=resolved_path,
        turns=turns,
        encoder_mode=str(body.get("encoder_mode") or "tfidf"),
        backbone=str(body.get("backbone") or "minilm"),
        precision=str(body.get("precision") or "int8"),
        proposition=body.get("proposition"),
        threshold_mode=str(body.get("threshold_mode") or "adaptive"),
        hierarchical=bool(body.get("hierarchical", False)),
        max_factions=int(body.get("max_factions", 8)),
        solver=str(body.get("solver") or "auto"),
        t_cert_limit=int(body.get("t_cert_limit", 50)),
        title=str(body["title"]) if body.get("title") else None,
        domain=str(body.get("domain") or "dialogue"),
        style=str(body.get("style") or "dynamics"),
    )


def _analysis_summary_response(bundle: Dict[str, Any]) -> Dict[str, Any]:
    aid = str(bundle.get("analysis_id") or "")
    qid = urllib.parse.quote(aid, safe=":")
    meta = bundle.get("meta") if isinstance(bundle.get("meta"), dict) else {}
    return {
        "analysis_id": aid,
        "source_id": bundle.get("source_id"),
        "summary": meta.get("summary") or {},
        "bundle_url": f"/api/v1/analyses/{qid}/bundle",
        "workbench_url": f"/api/v1/analyses/{qid}/workbench",
        "folio_url": f"/api/v1/analyses/{qid}/folio",
        "journey_url": f"/api/v1/analyses/{qid}/journey",
        "monograph_url": f"/api/v1/analyses/{qid}/monograph",
        "shortcut_url": f"/api/v1/analyses/{qid}/shortcut",
    }


class _ObservatoryThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        server_address: Tuple[str, int],
        handler_cls: type[BaseHTTPRequestHandler],
        *,
        owner: "KLensApiServer",
    ) -> None:
        self.owner = owner
        super().__init__(server_address, handler_cls)


class _ObservatoryRequestHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:
        return

    @property
    def _owner(self) -> "KLensApiServer":
        return self.server.owner

    def _send_bytes(
        self,
        status: int,
        content_type: str,
        payload: bytes,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(payload)
        self.wfile.flush()

    def _send_json(self, status: int, data: Any) -> None:
        body = json.dumps(data, separators=(",", ":"), allow_nan=False, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status, "application/json; charset=utf-8", body)

    def _send_error_json(self, status: int, message: str) -> None:
        self._send_json(status, {"error": message, "status": int(status)})

    def _read_json_body(self) -> Dict[str, Any]:
        raw_len = self.headers.get("Content-Length")
        if not raw_len:
            return {}
        length = int(raw_len)
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        if not raw.strip():
            return {}
        parsed = json.loads(raw.decode("utf-8"))
        if not isinstance(parsed, dict):
            raise ValueError("JSON request body must be an object.")
        return parsed

    def do_GET(self) -> None:
        split = urllib.parse.urlsplit(self.path)
        path = split.path
        qs = urllib.parse.parse_qs(split.query, keep_blank_values=False)

        try:
            if path == "/":
                atlas = self._owner.get_atlas()
                html_doc = render_atlas_html(atlas, server_base="")
                self._send_bytes(HTTPStatus.OK, "text/html; charset=utf-8", html_doc.encode("utf-8"))
                return

            if path == "/api/v1/health":
                self._send_json(HTTPStatus.OK, _health_payload("stdlib_http_ws"))
                return

            if path == "/api/v1/atlas":
                self._send_json(HTTPStatus.OK, self._owner.get_atlas())
                return

            if path == "/api/v1/references":
                self._send_json(HTTPStatus.OK, _references_payload())
                return

            if path.startswith("/api/v1/analyses/"):
                self._handle_analyses_get(path, qs)
                return

            if path.startswith("/api/v1/streams/"):
                self._handle_streams_get(path)
                return

            self._send_error_json(HTTPStatus.NOT_FOUND, f"Not found: {path}")
        except FileNotFoundError as exc:
            self._send_error_json(HTTPStatus.NOT_FOUND, str(exc))
        except KeyError as exc:
            self._send_error_json(HTTPStatus.NOT_FOUND, str(exc))
        except ValueError as exc:
            self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
        except Exception as exc:
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, str(exc))

    def do_POST(self) -> None:
        split = urllib.parse.urlsplit(self.path)
        path = split.path

        try:
            body = self._read_json_body()

            if path == "/api/v1/analyses":
                req = _build_analysis_request(body)
                bundle = self._owner.analysis_store.analyze(req)
                self._send_json(HTTPStatus.OK, _analysis_summary_response(bundle))
                return

            if path.startswith("/api/v1/analyses/"):
                parts = [urllib.parse.unquote(p) for p in path.split("/") if p]
                if len(parts) == 5 and parts[4] == "shortcut":
                    aid = parts[3]
                    round_raw = body.get("shortcut_round_idx")
                    shortcut_round_idx = int(round_raw) if round_raw is not None else None
                    blend_alpha = float(body.get("blend_alpha", 0.35))
                    res = self._owner.analysis_store.run_live_shortcut(
                        aid,
                        shortcut_round_idx=shortcut_round_idx,
                        blend_alpha=blend_alpha,
                    )
                    self._send_json(HTTPStatus.OK, res)
                    return

            if path.startswith("/api/v1/replicate/"):
                parts = [urllib.parse.unquote(p) for p in path.split("/") if p]
                if len(parts) == 4:
                    paper_id = parts[3]
                    mode = str(body.get("mode") or "fast")
                    transcript_path = body.get("transcript_path")
                    encoder_mode = str(body.get("encoder_mode") or "tfidf")
                    backbone = str(body.get("backbone") or "minilm")
                    receipt = run_paper_replication(
                        paper_id,
                        mode=mode,
                        transcript_path=transcript_path,
                        encoder_mode=encoder_mode,
                        backbone=backbone,
                    )
                    self._send_json(HTTPStatus.OK, receipt)
                    return

            if path == "/api/v1/streams":
                title = str(body.get("title") or "Live Deliberation")
                dim = int(body.get("dim", 64))
                novelty_threshold = float(body.get("novelty_threshold", 0.72))
                session = self._owner.session_manager.create_session(
                    title=title,
                    dim=dim,
                    novelty_threshold=novelty_threshold,
                )
                sid = session.session_id
                self._send_json(
                    HTTPStatus.CREATED,
                    {
                        "session_id": sid,
                        "title": session.title,
                        "ws_url": f"/api/v1/streams/{sid}",
                        "sse_url": f"/api/v1/streams/{sid}/events",
                        "snapshot_url": f"/api/v1/streams/{sid}",
                    },
                )
                return

            if path.startswith("/api/v1/streams/"):
                parts = [urllib.parse.unquote(p) for p in path.split("/") if p]
                if len(parts) == 5 and parts[4] == "turns":
                    sid = parts[3]
                    speaker = str(body.get("speaker") or "").strip()
                    text = str(body.get("text") or "")
                    if not speaker:
                        raise ValueError("Turn 'speaker' is required.")
                    track = str(body.get("track") or "character")
                    round_raw = body.get("round_id")
                    round_id = int(round_raw) if round_raw is not None else None
                    delta = self._owner.session_manager.push_turn(
                        sid,
                        speaker=speaker,
                        text=text,
                        track=track,
                        round_id=round_id,
                    )
                    self._send_json(HTTPStatus.OK, delta)
                    return

            self._send_error_json(HTTPStatus.NOT_FOUND, f"Not found: {path}")
        except FileNotFoundError as exc:
            self._send_error_json(HTTPStatus.NOT_FOUND, str(exc))
        except KeyError as exc:
            self._send_error_json(HTTPStatus.NOT_FOUND, str(exc))
        except (ValueError, json.JSONDecodeError) as exc:
            self._send_error_json(HTTPStatus.BAD_REQUEST, str(exc))
        except Exception as exc:
            self._send_error_json(HTTPStatus.INTERNAL_SERVER_ERROR, str(exc))

    def _handle_analyses_get(self, path: str, qs: Dict[str, List[str]]) -> None:
        parts = [urllib.parse.unquote(p) for p in path.split("/") if p]
        if len(parts) < 5:
            self._send_error_json(HTTPStatus.NOT_FOUND, f"Not found: {path}")
            return
        aid = parts[3]
        action = parts[4]
        bundle = self._owner.analysis_store.get_bundle(aid)

        if len(parts) == 5 and action == "bundle":
            self._send_json(HTTPStatus.OK, bundle)
            return

        if len(parts) == 5 and action == "workbench":
            html_doc = assemble_furnas_html(bundle)
            self._send_bytes(HTTPStatus.OK, "text/html; charset=utf-8", html_doc.encode("utf-8"))
            return

        if len(parts) == 5 and action == "folio":
            html_doc = assemble_folio_html(bundle)
            self._send_bytes(HTTPStatus.OK, "text/html; charset=utf-8", html_doc.encode("utf-8"))
            return

        if len(parts) == 5 and action == "journey":
            html_doc = assemble_journey_html(bundle)
            self._send_bytes(HTTPStatus.OK, "text/html; charset=utf-8", html_doc.encode("utf-8"))
            return

        if len(parts) == 5 and action == "monograph":
            story = build_story_from_bundle(bundle)
            html_doc = compile_monograph_html(story, bundle)
            self._send_bytes(HTTPStatus.OK, "text/html; charset=utf-8", html_doc.encode("utf-8"))
            return

        if len(parts) == 6 and action == "svg":
            style = parts[5].strip().lower()
            if style not in ALL_SVG_STYLES:
                raise ValueError(f"Unsupported SVG style {style!r}.")
            panel = qs.get("panel", [None])[0]
            theme = qs.get("theme", ["auto"])[0]
            density = qs.get("density", ["auto"])[0]
            terrain_mode = qs.get("terrain_mode", ["wells"])[0]
            round_raw = qs.get("round_idx", [None])[0]
            round_idx = int(round_raw) if round_raw is not None else None
            width = int(qs.get("width", ["1200"])[0])
            height_raw = qs.get("height", [None])[0]
            height = int(height_raw) if height_raw is not None else None
            svg_xml = render_lens_svg(
                bundle,
                style,
                panel=panel,
                round_idx=round_idx,
                terrain_mode=terrain_mode,
                width=width,
                height=height,
                density=density,
                theme=theme,
            )
            self._send_bytes(HTTPStatus.OK, "image/svg+xml; charset=utf-8", svg_xml.encode("utf-8"))
            return

        self._send_error_json(HTTPStatus.NOT_FOUND, f"Not found: {path}")

    def _handle_streams_get(self, path: str) -> None:
        parts = [urllib.parse.unquote(p) for p in path.split("/") if p]
        if len(parts) == 4:
            sid = parts[3]
            if self.headers.get("Upgrade", "").strip().lower() == "websocket":
                self._serve_websocket(sid)
                return
            snap = self._owner.session_manager.get_snapshot(sid)
            self._send_json(HTTPStatus.OK, snap)
            return

        if len(parts) == 5 and parts[4] == "events":
            sid = parts[3]
            self._serve_sse(sid)
            return

        self._send_error_json(HTTPStatus.NOT_FOUND, f"Not found: {path}")

    def _serve_sse(self, session_id: str) -> None:
        q = self._owner.session_manager.subscribe(session_id)
        try:
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.flush()

            while True:
                try:
                    item = q.get(timeout=15.0)
                except queue.Empty:
                    self.wfile.write(b": keepalive\n\n")
                    self.wfile.flush()
                    continue
                if item is None:
                    break
                line = (
                    "data: "
                    + json.dumps(item, separators=(",", ":"), allow_nan=False, ensure_ascii=False)
                    + "\n\n"
                ).encode("utf-8")
                self.wfile.write(line)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        finally:
            self._owner.session_manager.unsubscribe(session_id, q)

    def _serve_websocket(self, session_id: str) -> None:
        self._owner.session_manager.get_session(session_id)
        ws_key = self.headers.get("Sec-WebSocket-Key")
        if not ws_key:
            self._send_error_json(HTTPStatus.BAD_REQUEST, "Missing Sec-WebSocket-Key header.")
            return

        accept = base64.b64encode(
            hashlib.sha1((ws_key.strip() + _WS_MAGIC).encode("ascii")).digest()
        ).decode("ascii")

        handshake = (
            "HTTP/1.1 101 Switching Protocols\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Accept: {accept}\r\n"
            "\r\n"
        ).encode("ascii")
        self.wfile.write(handshake)
        self.wfile.flush()
        self.close_connection = True

        sock: socket.socket = self.connection
        send_lock = threading.Lock()
        q = self._owner.session_manager.subscribe(session_id)
        stop_event = threading.Event()

        def _writer() -> None:
            try:
                while not stop_event.is_set():
                    item = q.get()
                    if item is None:
                        break
                    payload = json.dumps(
                        item, separators=(",", ":"), allow_nan=False, ensure_ascii=False
                    ).encode("utf-8")
                    _ws_send_frame(sock, send_lock, 0x1, payload)
            except OSError:
                pass

        writer_thread = threading.Thread(target=_writer, daemon=True)
        writer_thread.start()

        fragments: List[bytes] = []
        try:
            while True:
                frame = _ws_read_frame(sock)
                if frame is None:
                    break
                fin, opcode, payload = frame
                if opcode == 0x8:
                    try:
                        _ws_send_frame(sock, send_lock, 0x8, b"\x03\xe8")
                    except OSError:
                        pass
                    break
                if opcode == 0x9:
                    _ws_send_frame(sock, send_lock, 0xA, payload)
                    continue
                if opcode == 0xA:
                    continue
                if opcode in (0x1, 0x0):
                    fragments.append(payload)
                    if not fin:
                        continue
                    full_bytes = b"".join(fragments)
                    fragments.clear()
                    try:
                        msg = json.loads(full_bytes.decode("utf-8"))
                        if not isinstance(msg, dict):
                            raise ValueError("Turn frame must be a JSON object.")
                        speaker = str(msg.get("speaker") or "").strip()
                        text = str(msg.get("text") or "")
                        if not speaker:
                            raise ValueError("Turn frame requires non-empty 'speaker'.")
                        track = str(msg.get("track") or "character")
                        round_raw = msg.get("round_id")
                        round_id = int(round_raw) if round_raw is not None else None
                        self._owner.session_manager.push_turn(
                            session_id,
                            speaker=speaker,
                            text=text,
                            track=track,
                            round_id=round_id,
                        )
                    except Exception as exc:
                        err_bytes = json.dumps(
                            {"type": "error", "error": str(exc)},
                            separators=(",", ":"),
                        ).encode("utf-8")
                        _ws_send_frame(sock, send_lock, 0x1, err_bytes)
        except OSError:
            pass
        finally:
            stop_event.set()
            try:
                q.put_nowait(None)
            except queue.Full:
                pass
            writer_thread.join(timeout=1.0)
            self._owner.session_manager.unsubscribe(session_id, q)


class KLensApiServer:
    def __init__(
        self,
        host: str = "127.0.0.1",
        port: int = 8765,
        *,
        corpus_dir: str = "samples",
        cache_dir: Optional[str | os.PathLike[str]] = None,
    ) -> None:
        self.host = str(host)
        self.requested_port = int(port)
        self.corpus_dir = str(corpus_dir)
        self.session_manager = StreamSessionManager()
        self.analysis_store = LiveAnalysisStore(cache_dir=cache_dir)
        self._atlas_lock = threading.Lock()
        self._atlas_cache: Optional[Dict[str, Any]] = None
        self._httpd = _ObservatoryThreadingHTTPServer(
            (self.host, self.requested_port),
            _ObservatoryRequestHandler,
            owner=self,
        )
        self._thread: Optional[threading.Thread] = None

    @property
    def port(self) -> int:
        return int(self._httpd.server_address[1])

    @property
    def base_url(self) -> str:
        return f"http://{self.host}:{self.port}"

    @property
    def ws_base_url(self) -> str:
        return f"ws://{self.host}:{self.port}"

    def get_atlas(self, *, refresh: bool = False) -> Dict[str, Any]:
        with self._atlas_lock:
            if self._atlas_cache is None or refresh:
                self._atlas_cache = build_corpus_atlas(self.corpus_dir)
            return self._atlas_cache

    def serve_forever(self) -> None:
        self._httpd.serve_forever()

    def start_background(self) -> "KLensApiServer":
        if self._thread is None or not self._thread.is_alive():
            self._thread = threading.Thread(
                target=self._httpd.serve_forever,
                name="klens-api-server",
                daemon=True,
            )
            self._thread.start()
        return self

    def shutdown(self) -> None:
        self._httpd.shutdown()
        if self._thread is not None:
            self._thread.join(timeout=2.0)

    def close(self) -> None:
        try:
            self.shutdown()
        finally:
            self._httpd.server_close()
            self.analysis_store.close()


def create_fastapi_app(
    *,
    corpus_dir: str = "samples",
    cache_dir: Optional[str | os.PathLike[str]] = None,
) -> Any:
    try:
        from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
        from fastapi.responses import HTMLResponse, JSONResponse, Response, StreamingResponse
    except ImportError as exc:
        raise ImportError(
            "Install klens[api] (fastapi and uvicorn) to build the FastAPI ASGI app, or use KLensApiServer / start_server()."
        ) from exc

    session_manager = StreamSessionManager()
    analysis_store = LiveAnalysisStore(cache_dir=cache_dir)
    app = FastAPI(title="KLens Archival Observatory API", version=str(getattr(klens, "__version__", "0.2.0")))

    @app.get("/", response_class=HTMLResponse)
    def atlas_page() -> HTMLResponse:
        atlas = build_corpus_atlas(corpus_dir)
        return HTMLResponse(render_atlas_html(atlas, server_base=""))

    @app.get("/api/v1/health")
    def health() -> Dict[str, Any]:
        return _health_payload("fastapi_asgi")

    @app.get("/api/v1/atlas")
    def atlas_json() -> Dict[str, Any]:
        return build_corpus_atlas(corpus_dir)

    @app.get("/api/v1/references")
    def references_json() -> Dict[str, Any]:
        return _references_payload()

    @app.post("/api/v1/analyses")
    def create_analysis(body: Dict[str, Any]) -> Dict[str, Any]:
        try:
            req = _build_analysis_request(body)
            bundle = analysis_store.analyze(req)
            return _analysis_summary_response(bundle)
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/v1/analyses/{analysis_id}/bundle")
    def get_bundle(analysis_id: str) -> Dict[str, Any]:
        try:
            return analysis_store.get_bundle(analysis_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/v1/analyses/{analysis_id}/workbench", response_class=HTMLResponse)
    def get_workbench(analysis_id: str) -> HTMLResponse:
        try:
            bundle = analysis_store.get_bundle(analysis_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return HTMLResponse(assemble_furnas_html(bundle))

    @app.get("/api/v1/analyses/{analysis_id}/folio", response_class=HTMLResponse)
    def get_folio(analysis_id: str) -> HTMLResponse:
        try:
            bundle = analysis_store.get_bundle(analysis_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return HTMLResponse(assemble_folio_html(bundle))

    @app.get("/api/v1/analyses/{analysis_id}/journey", response_class=HTMLResponse)
    def get_journey(analysis_id: str) -> HTMLResponse:
        try:
            bundle = analysis_store.get_bundle(analysis_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return HTMLResponse(assemble_journey_html(bundle))

    @app.get("/api/v1/analyses/{analysis_id}/monograph", response_class=HTMLResponse)
    def get_monograph(analysis_id: str) -> HTMLResponse:
        try:
            bundle = analysis_store.get_bundle(analysis_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        story = build_story_from_bundle(bundle)
        return HTMLResponse(compile_monograph_html(story, bundle))

    @app.get("/api/v1/analyses/{analysis_id}/svg/{style}")
    def get_svg(
        analysis_id: str,
        style: str,
        panel: Optional[str] = None,
        theme: str = "auto",
        density: str = "auto",
        terrain_mode: str = "wells",
        round_idx: Optional[int] = None,
        width: int = 1200,
        height: Optional[int] = None,
    ) -> Response:
        if style.strip().lower() not in ALL_SVG_STYLES:
            raise HTTPException(status_code=400, detail=f"Unsupported SVG style {style!r}.")
        try:
            bundle = analysis_store.get_bundle(analysis_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        svg_xml = render_lens_svg(
            bundle,
            style,
            panel=panel,
            round_idx=round_idx,
            terrain_mode=terrain_mode,
            width=width,
            height=height,
            density=density,
            theme=theme,
        )
        return Response(content=svg_xml, media_type="image/svg+xml")

    @app.post("/api/v1/analyses/{analysis_id}/shortcut")
    def run_shortcut(analysis_id: str, body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        payload = body or {}
        round_raw = payload.get("shortcut_round_idx")
        shortcut_round_idx = int(round_raw) if round_raw is not None else None
        blend_alpha = float(payload.get("blend_alpha", 0.35))
        try:
            return analysis_store.run_live_shortcut(
                analysis_id,
                shortcut_round_idx=shortcut_round_idx,
                blend_alpha=blend_alpha,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/v1/replicate/{paper_id}")
    def replicate_paper(paper_id: str, body: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        payload = body or {}
        try:
            return run_paper_replication(
                paper_id,
                mode=str(payload.get("mode") or "fast"),
                transcript_path=payload.get("transcript_path"),
                encoder_mode=str(payload.get("encoder_mode") or "tfidf"),
                backbone=str(payload.get("backbone") or "minilm"),
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except (ValueError, FileNotFoundError) as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/v1/streams")
    def create_stream(body: Optional[Dict[str, Any]] = None) -> JSONResponse:
        payload = body or {}
        session = session_manager.create_session(
            title=str(payload.get("title") or "Live Deliberation"),
            dim=int(payload.get("dim", 64)),
            novelty_threshold=float(payload.get("novelty_threshold", 0.72)),
        )
        sid = session.session_id
        return JSONResponse(
            status_code=201,
            content={
                "session_id": sid,
                "title": session.title,
                "ws_url": f"/api/v1/streams/{sid}",
                "sse_url": f"/api/v1/streams/{sid}/events",
                "snapshot_url": f"/api/v1/streams/{sid}",
            },
        )

    @app.get("/api/v1/streams/{session_id}")
    def stream_snapshot(session_id: str) -> Dict[str, Any]:
        try:
            return session_manager.get_snapshot(session_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/v1/streams/{session_id}/turns")
    def push_stream_turn(session_id: str, body: Dict[str, Any]) -> Dict[str, Any]:
        speaker = str(body.get("speaker") or "").strip()
        if not speaker:
            raise HTTPException(status_code=400, detail="Turn 'speaker' is required.")
        round_raw = body.get("round_id")
        round_id = int(round_raw) if round_raw is not None else None
        try:
            return session_manager.push_turn(
                session_id,
                speaker=speaker,
                text=str(body.get("text") or ""),
                track=str(body.get("track") or "character"),
                round_id=round_id,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/v1/streams/{session_id}/events")
    def stream_sse(session_id: str) -> StreamingResponse:
        try:
            q = session_manager.subscribe(session_id)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        def _gen():
            try:
                while True:
                    try:
                        item = q.get(timeout=15.0)
                    except queue.Empty:
                        yield ": keepalive\n\n"
                        continue
                    if item is None:
                        break
                    yield "data: " + json.dumps(item, separators=(",", ":"), allow_nan=False) + "\n\n"
            finally:
                session_manager.unsubscribe(session_id, q)

        return StreamingResponse(_gen(), media_type="text/event-stream")

    @app.websocket("/api/v1/streams/{session_id}")
    async def stream_ws(websocket: WebSocket, session_id: str) -> None:
        try:
            session_manager.get_session(session_id)
        except KeyError:
            await websocket.close(code=1008)
            return
        await websocket.accept()
        try:
            while True:
                msg = await websocket.receive_json()
                speaker = str(msg.get("speaker") or "").strip()
                text = str(msg.get("text") or "")
                track = str(msg.get("track") or "character")
                round_raw = msg.get("round_id")
                round_id = int(round_raw) if round_raw is not None else None
                delta = session_manager.push_turn(
                    session_id,
                    speaker=speaker,
                    text=text,
                    track=track,
                    round_id=round_id,
                )
                await websocket.send_json(delta)
        except WebSocketDisconnect:
            pass

    return app


def start_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    corpus_dir: str = "samples",
    background: bool = False,
    *,
    prefer_fastapi: bool = False,
    cache_dir: Optional[str | os.PathLike[str]] = None,
) -> Any:
    if prefer_fastapi:
        try:
            import uvicorn

            app = create_fastapi_app(corpus_dir=corpus_dir, cache_dir=cache_dir)
            if background:
                config = uvicorn.Config(app, host=host, port=int(port), log_level="warning")
                uv_server = uvicorn.Server(config)
                thread = threading.Thread(target=uv_server.run, daemon=True)
                thread.start()
                return uv_server
            uvicorn.run(app, host=host, port=int(port))
            return None
        except ImportError:
            pass

    server = KLensApiServer(
        host=host,
        port=port,
        corpus_dir=corpus_dir,
        cache_dir=cache_dir,
    )
    if background:
        return server.start_background()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.close()
    return server
