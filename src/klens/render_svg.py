from __future__ import annotations

import atexit
import json
import math
import shutil
import subprocess
import threading
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

TIER_A_STYLES = (
    "dynamics",
    "paths",
    "footprints",
    "triad",
    "flow",
    "conformal",
    "rigor",
    "integrity",
    "spectrum",
    "basins",
    "geometry",
    "leverage",
    "channels",
    "narrative",
    "shortcut",
    "fields",
    "envelopes",
    "ribbons",
    "evolution",
    "telemetry",
    "diagnostic",
)

BEDROCK_STYLES = (
    "applicability",
    "placebos",
    "congruence",
    "encoder",
    "provenance",
)

EVIDENCE_STYLES = ("replication_evidence",)

ALL_SVG_STYLES = TIER_A_STYLES + BEDROCK_STYLES + EVIDENCE_STYLES

DOSSIER_STYLES = frozenset(style for style in ALL_SVG_STYLES if style != "dynamics")

DOSSIER_DEFAULT_HEIGHTS: Dict[str, int] = {
    "triad": 1080,
    "conformal": 1080,
    "rigor": 1120,
    "integrity": 1100,
    "paths": 1080,
    "flow": 1040,
    "footprints": 960,
    "spectrum": 1100,
    "basins": 1100,
    "geometry": 1120,
    "leverage": 1080,
    "channels": 1160,
    "narrative": 1080,
    "shortcut": 1000,
    "fields": 1080,
    "envelopes": 1080,
    "ribbons": 1040,
    "evolution": 1040,
    "telemetry": 1040,
    "diagnostic": 1060,
    "applicability": 1080,
    "placebos": 1080,
    "congruence": 1080,
    "encoder": 1080,
    "provenance": 1080,
    "replication_evidence": 1080,
}

VALID_THEMES = frozenset(("dark", "paper", "folio", "folio_dusk"))


def resolve_render_theme(style: str, theme: str = "auto") -> str:
    norm_style = str(style).strip().lower()
    norm_theme = str(theme or "auto").strip().lower()
    if norm_theme == "auto":
        return "dark" if norm_style == "dynamics" else "paper"
    if norm_theme not in VALID_THEMES:
        raise ValueError(
            f"Unsupported theme {theme!r}. Expected 'auto', 'dark', 'paper', 'folio', or 'folio_dusk'."
        )
    return norm_theme


def resolve_render_layout(
    style: str,
    *,
    density: str = "auto",
    width: int = 1200,
    height: Optional[int] = None,
) -> tuple[str, int, int]:
    norm_style = str(style).strip().lower()
    norm_density = str(density or "auto").strip().lower()
    if norm_density == "auto":
        resolved_density = "dossier" if norm_style in DOSSIER_STYLES else "compact"
    elif norm_density in {"compact", "dossier"}:
        resolved_density = norm_density if norm_style in DOSSIER_STYLES else "compact"
    else:
        raise ValueError(f"density must be 'auto', 'compact', or 'dossier', got {density!r}")
    resolved_height = (
        int(height)
        if height is not None
        else (DOSSIER_DEFAULT_HEIGHTS[norm_style] if resolved_density == "dossier" else 760)
    )
    return resolved_density, int(width), resolved_height

_SCRIPT_PATH = Path(__file__).resolve().parent / "ui_assets" / "headless_render.mjs"


def find_js_runtime() -> Optional[List[str]]:
    node = shutil.which("node")
    if node:
        return [node]
    bun = shutil.which("bun")
    if bun:
        return [bun, "run"]
    deno = shutil.which("deno")
    if deno:
        return [deno, "run", "--allow-read", "--allow-write"]
    return None


def has_js_runtime() -> bool:
    return find_js_runtime() is not None


def _sanitize_json(obj: Any) -> Any:
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else None
    if isinstance(obj, dict):
        return {str(k): _sanitize_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_json(v) for v in obj]
    return obj


class HeadlessSvgRenderer:
    def __init__(self, script_path: Optional[Path] = None) -> None:
        self._script_path = Path(script_path) if script_path is not None else _SCRIPT_PATH
        self._lock = threading.Lock()
        self._proc: Optional[subprocess.Popen[str]] = None
        self._req_id = 0
        self._closed = False
        atexit.register(self.close)

    def _start_locked(self) -> subprocess.Popen[str]:
        runtime = find_js_runtime()
        if not runtime:
            raise RuntimeError(
                "No JavaScript runtime (node, bun, or deno) found on PATH for headless SVG rendering."
            )
        if not self._script_path.is_file():
            raise FileNotFoundError(f"Headless renderer script not found: {self._script_path}")

        cmd = [*runtime, str(self._script_path), "--server"]
        self._proc = subprocess.Popen(
            cmd,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            bufsize=1,
        )
        self._closed = False
        return self._proc

    def _ensure_proc_locked(self) -> subprocess.Popen[str]:
        if self._proc is None or self._proc.poll() is not None:
            return self._start_locked()
        return self._proc

    def _stop_locked(self) -> None:
        proc = self._proc
        self._proc = None
        if proc is None:
            return
        try:
            if proc.stdin and not proc.stdin.closed:
                proc.stdin.close()
        except OSError:
            pass
        try:
            proc.wait(timeout=2.0)
        except subprocess.TimeoutExpired:
            proc.kill()
            try:
                proc.wait(timeout=1.0)
            except subprocess.TimeoutExpired:
                pass
        for stream in (proc.stdout, proc.stderr):
            try:
                if stream and not stream.closed:
                    stream.close()
            except OSError:
                pass

    def close(self) -> None:
        with self._lock:
            self._closed = True
            self._stop_locked()

    def _roundtrip_locked(self, payload_line: str) -> Dict[str, Any]:
        proc = self._ensure_proc_locked()
        assert proc.stdin is not None and proc.stdout is not None
        proc.stdin.write(payload_line + "\n")
        proc.stdin.flush()
        response_line = proc.stdout.readline()
        if not response_line:
            stderr_out = ""
            if proc.stderr is not None and proc.poll() is not None:
                try:
                    stderr_out = proc.stderr.read().strip()
                except OSError:
                    stderr_out = ""
            raise BrokenPipeError(
                f"Headless SVG renderer exited unexpectedly.{(' ' + stderr_out) if stderr_out else ''}"
            )
        return json.loads(response_line)

    def render_svg(
        self,
        bundle: Dict[str, Any],
        style: str,
        *,
        panel: Optional[str] = None,
        round_idx: Optional[int] = None,
        focus: Optional[Iterable[int]] = None,
        terrain_mode: str = "wells",
        width: int = 1200,
        height: Optional[int] = None,
        density: str = "compact",
        theme: str = "auto",
    ) -> str:
        norm_style = str(style).strip().lower()
        if norm_style not in ALL_SVG_STYLES:
            raise ValueError(
                f"Unsupported lens style {style!r}. Expected one of: {', '.join(ALL_SVG_STYLES)}"
            )
        norm_theme = resolve_render_theme(norm_style, theme)

        resolved_density, resolved_w, resolved_h = resolve_render_layout(
            norm_style,
            density=density,
            width=width,
            height=height,
        )

        state: Dict[str, Any] = {
            "terrainMode": "peaks" if terrain_mode == "peaks" else "wells",
        }
        if round_idx is not None:
            state["time"] = {"now": int(round_idx)}
        if focus is not None:
            state["focus"] = [int(x) for x in focus]

        with self._lock:
            self._req_id += 1
            req_id = self._req_id
            payload: Dict[str, Any] = {
                "id": req_id,
                "style": norm_style,
                "bundle": _sanitize_json(bundle),
                "state": state,
                "width": resolved_w,
                "height": resolved_h,
                "density": resolved_density,
                "theme": norm_theme,
            }
            if panel is not None and str(panel).strip():
                payload["panel"] = str(panel).strip().lower()
            payload_line = json.dumps(payload, separators=(",", ":"), allow_nan=False)

            last_err: Optional[Exception] = None
            for attempt in range(2):
                try:
                    resp = self._roundtrip_locked(payload_line)
                    break
                except (BrokenPipeError, OSError, json.JSONDecodeError) as exc:
                    last_err = exc
                    self._stop_locked()
                    if attempt == 1:
                        raise RuntimeError(f"Headless SVG render failed after restart: {exc}") from exc
            else:
                raise RuntimeError(f"Headless SVG render failed: {last_err}")

        if not resp.get("ok"):
            raise RuntimeError(
                f"Headless SVG renderer returned error for style {norm_style!r}: {resp.get('error')}"
            )
        svg = resp.get("svg")
        if not isinstance(svg, str) or not svg.startswith("<svg"):
            raise RuntimeError(f"Headless SVG renderer returned malformed SVG for style {norm_style!r}")
        return svg


_DEFAULT_RENDERER: Optional[HeadlessSvgRenderer] = None
_DEFAULT_LOCK = threading.Lock()


def _get_default_renderer() -> HeadlessSvgRenderer:
    global _DEFAULT_RENDERER
    with _DEFAULT_LOCK:
        if _DEFAULT_RENDERER is None:
            _DEFAULT_RENDERER = HeadlessSvgRenderer()
        return _DEFAULT_RENDERER


def render_lens_svg(
    bundle: Dict[str, Any],
    style: str,
    *,
    panel: Optional[str] = None,
    round_idx: Optional[int] = None,
    focus: Optional[Iterable[int]] = None,
    terrain_mode: str = "wells",
    width: int = 1200,
    height: Optional[int] = None,
    density: str = "compact",
    theme: str = "auto",
) -> str:
    return _get_default_renderer().render_svg(
        bundle,
        style,
        panel=panel,
        round_idx=round_idx,
        focus=focus,
        terrain_mode=terrain_mode,
        width=width,
        height=height,
        density=density,
        theme=theme,
    )


def rasterize_svg(
    svg_xml: str,
    output_path: str,
    *,
    fmt: Optional[str] = None,
    width: Optional[int] = None,
    height: Optional[int] = None,
) -> str:
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    target_fmt = (fmt or out.suffix.lstrip(".") or "svg").strip().lower()

    if target_fmt == "svg":
        out.write_text(svg_xml, encoding="utf-8")
        return str(out)

    if target_fmt not in ("png", "pdf"):
        raise ValueError(f"Unsupported output format {target_fmt!r}. Expected 'svg', 'png', or 'pdf'.")

    rsvg = shutil.which("rsvg-convert")
    if rsvg:
        cmd: List[str] = [rsvg, "-f", target_fmt]
        if width is not None:
            cmd.extend(["-w", str(int(width))])
        if height is not None:
            cmd.extend(["-h", str(int(height))])
        cmd.extend(["-o", str(out), "-"])
        proc = subprocess.run(
            cmd,
            input=svg_xml.encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if proc.returncode != 0:
            err = proc.stderr.decode("utf-8", errors="replace").strip()
            raise RuntimeError(f"rsvg-convert failed (exit {proc.returncode}): {err}")
        return str(out)

    if target_fmt == "png":
        try:
            import resvg_py
        except ImportError as exc:
            raise RuntimeError(
                "Neither rsvg-convert nor resvg_py is available to rasterize SVG to PNG."
            ) from exc
        kwargs: Dict[str, Any] = {}
        if width is not None:
            kwargs["width"] = int(width)
        if height is not None:
            kwargs["height"] = int(height)
        png_bytes = resvg_py.svg_to_bytes(svg_string=svg_xml, **kwargs)
        out.write_bytes(png_bytes)
        return str(out)

    raise RuntimeError("rsvg-convert is required on PATH to export PDF files.")


def render_lens_file(
    bundle: Dict[str, Any],
    style: str,
    output_path: str,
    *,
    panel: Optional[str] = None,
    round_idx: Optional[int] = None,
    focus: Optional[Iterable[int]] = None,
    terrain_mode: str = "wells",
    width: int = 1200,
    height: Optional[int] = None,
    density: str = "auto",
    theme: str = "auto",
    png_scale: float = 1.0,
) -> str:
    resolved_density, resolved_w, resolved_h = resolve_render_layout(
        style,
        density=density,
        width=width,
        height=height,
    )
    svg_xml = render_lens_svg(
        bundle,
        style,
        panel=panel,
        round_idx=round_idx,
        focus=focus,
        terrain_mode=terrain_mode,
        width=resolved_w,
        height=resolved_h,
        density=resolved_density,
        theme=theme,
    )
    scale = float(png_scale) if png_scale is not None and float(png_scale) > 0 else 1.0
    is_png = Path(output_path).suffix.lstrip(".").lower() == "png"
    out_w = int(round(resolved_w * scale)) if is_png else resolved_w
    out_h = int(round(resolved_h * scale)) if is_png else resolved_h
    return rasterize_svg(svg_xml, output_path, width=out_w, height=out_h)
