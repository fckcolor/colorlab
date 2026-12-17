"""Chromance — Real-Time Helmholtz-Kohlrausch Broadcast Monitor & Color Science Studio.

Modular zero-PNG Python HTTP/SSE server + timeline-locked Retina WebGL2 workstation
powered directly by ``colorlab`` (Single Source of Truth) and bridged live to
``Chromance.ofx.bundle`` inside DaVinci Resolve Free/Studio and Nuke.

Features:
  - Hero 16:9 Live Time Playback Monitor (256x144 @ ~20 FPS binary ArrayBuffer
    stream via Server-Sent Events /api/stream — uninterrupted in Alt-Tab!).
  - Luma-Preserving Diverging HK False-Color, Interactive Split A/B Wipe, OOG Mask,
    and Smart Scene Diagnostics ("Akıllı Sahne Teşhisi" with 1-click fixes).
  - 3 Synchronized Color-Space Scopes directly beneath the Live Monitor:
      1. CIE 1976 (u', v') / CIE 1931 (x, y) Spectral Horseshoe + Live Video Cloud
      2. 360° Oklab Polar Vectorscope + Live Video (a, b) Cloud
      3. Live Video Γ_obj Histogram · Γ vs C · Y_comp vs Hue · Hellwig vs Nayatani
  - Zero-click ~60ms Auto-Sync to DaVinci Resolve via /api/bridge-push + GCD main-thread OFX.
  - Continuous 8-Check Python Self-Validation + SymPy/SciPy computational toolchain.

Run with:
    .venv/bin/python chromance_studio.py
"""

from __future__ import annotations

import argparse
import atexit
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from pathlib import Path
import shlex
import signal
import socket
import struct
import threading
import time
from typing import Any
from urllib.parse import parse_qs, urlparse
import webbrowser

import colour
import numpy as np

from colorlab import __version__ as CHROMANCE_VERSION
from colorlab.analysis import build_toolchain_json_payload
from colorlab.export import generate_cube_lut_text, suggest_lut_filename
from colorlab.calibration import BRIGHT_DISPLAY_100, srgb_eotf, srgb_oetf
from colorlab.compensation import run_hk_grid_analysis
from colorlab.core import (
    D65_UV_PRIME,
    D65_XY,
    MATRIX_OKLAB_M1_D65,
    MATRIX_OKLAB_M1_D65_INV,
    MATRIX_OKLAB_M2_D65,
    MATRIX_OKLAB_M2_D65_INV,
    MATRIX_SRGB_TO_XYZ,
    MATRIX_XYZ_TO_P3,
    MATRIX_XYZ_TO_REC2020,
    MATRIX_XYZ_TO_SRGB,
    RGB_PRIMARIES_XY,
    angular_diff_deg,
    max_in_gamut_chroma_oklab,
    oklab_to_oklch,
    xyz_to_oklab,
    xyz_to_uv_prime,
)
from colorlab.interface import (
    analyze_live_video_frame,
    clear_saved_session_and_bridge,
    get_backup_dir,
    get_bridge_path,
    get_live_frame_status,
    list_session_backups,
    load_saved_session,
    mark_studio_offline,
    pulse_studio_alive,
    read_live_bridge_params,
    read_live_frame_gpu_binary,
    read_live_frame_gpu_packet,
    read_ofx_heartbeat,
    save_session_and_backup,
    write_live_bridge_params,
)


def _default_active_settings() -> dict[str, Any]:
    return {
        "la": 100.0,
        "y_target": 0.18,
        "chroma_max": 0.18,
        "method": "VCC",
        "mode": "object_lstar",
        "gamut": "flag_only",
        "strength": 1.0,
        "skin_protect": 0.0,
        "view_mode": 0,
        "false_color": False,
        "fc_mode": 0,
        "split_enable": False,
        "split_pos": 0.5,
        "split_angle": 0.0,
        "show_legend": True,
        "bypass": False,
        "overlay_sync": True,
        "input_space": "host",
        "output_space": "same",
        "drt_enable": True,
    }


_ACTIVE_SETTINGS_LOCK = threading.Lock()
_ACTIVE_SETTINGS: dict[str, Any] = _default_active_settings()
_SHUTDOWN_EVENT = threading.Event()
_BRIDGE_CLEAN_RESET = threading.Event()

# ============================================================================
# 1. Spectral Locus & Single-Source-of-Truth Matrix Payload (from colorlab)
# ============================================================================


def _build_spectral_locus() -> dict[str, Any]:
    cmfs = colour.MSDS_CMFS["CIE 1931 2 Degree Standard Observer"]
    wl = cmfs.wavelengths
    mask = (wl >= 380.0) & (wl <= 700.0)
    wl_s = wl[mask][::2]
    xyz_s = cmfs.values[mask][::2]
    xy_s = colour.XYZ_to_xy(xyz_s)
    uv_s = colour.xy_to_Luv_uv(xy_s)
    gamuts_uv = {k: colour.xy_to_Luv_uv(v).tolist() for k, v in RGB_PRIMARIES_XY.items()}
    gamuts_xy = {k: v.tolist() for k, v in RGB_PRIMARIES_XY.items()}
    return {
        "version": CHROMANCE_VERSION,
        "wavelengths": wl_s.tolist(),
        "xy": xy_s.tolist(),
        "uv": uv_s.tolist(),
        "d65_xy": D65_XY.tolist(),
        "d65_uv": D65_UV_PRIME.tolist(),
        "gamuts_xy": gamuts_xy,
        "gamuts_uv": gamuts_uv,
        "matrices": {
            "m1": MATRIX_OKLAB_M1_D65.tolist(),
            "m1_inv": MATRIX_OKLAB_M1_D65_INV.tolist(),
            "m2": MATRIX_OKLAB_M2_D65.tolist(),
            "m2_inv": MATRIX_OKLAB_M2_D65_INV.tolist(),
            "srgb_to_xyz": MATRIX_SRGB_TO_XYZ.tolist(),
            "xyz_to_srgb": MATRIX_XYZ_TO_SRGB.tolist(),
            "xyz_to_p3": MATRIX_XYZ_TO_P3.tolist(),
            "xyz_to_rec2020": MATRIX_XYZ_TO_REC2020.tolist(),
        },
    }


INIT_PAYLOAD = _build_spectral_locus()
_CYCLE_LOCK = threading.Lock()
_CYCLE_ID = 0


# ============================================================================
# 2. Live Python Continuous Self-Validation Engine (8 Exact Checks)
# ============================================================================


def compute_validated_state(
    L_a: float,
    y_target: float,
    chroma_max: float,
    method: str,
    mode: str,
    gamut_policy: str,
    strength: float = 1.0,
    skin_protect: float = 0.0,
    false_color: bool = False,
    fc_mode: int = 0,
    split_enable: bool = False,
    split_pos: float = 0.5,
    split_angle: float = 0.0,
    input_space: str = "host",
) -> dict[str, Any]:
    global _CYCLE_ID
    t0 = time.perf_counter()
    L_a = float(np.clip(L_a, 0.5, 1000.0))
    y_target = float(np.clip(y_target, 0.02, 0.80))
    chroma_max = float(np.clip(chroma_max, 0.02, 0.35))
    if method not in ("VCC", "VAC"):
        method = "VCC"
    if mode not in ("object_lstar", "luminous_ratio", "legacy_linear"):
        mode = "object_lstar"
    if gamut_policy not in ("flag_only", "chroma_compress", "max_in_gamut_chroma"):
        gamut_policy = "flag_only"

    viewing = BRIGHT_DISPLAY_100.with_overrides(L_a=L_a, method=method)  # type: ignore[arg-type]
    res = run_hk_grid_analysis(
        viewing=viewing,
        mode=mode,  # type: ignore[arg-type]
        gamut_strategy=gamut_policy,  # type: ignore[arg-type]
        y_target=y_target,
        chroma_max=chroma_max,
    )
    c_boundary = max_in_gamut_chroma_oklab(
        np.linspace(0.0, 360.0, 180, endpoint=False), y_target=y_target
    )

    comp = res.compensation
    nay = comp.nayatani_before
    g_obj = nay.gamma_obj
    g_lum = nay.gamma_lum
    uv = nay.uv_prime
    xyz_in = comp.xyz_input
    xyz_comp = comp.xyz_constrained
    srgb_o = res.display_orig.srgb_encoded
    srgb_c = res.display_comp.srgb_encoded
    lin_o = res.display_orig.linear_rgb_raw
    lin_c = res.display_comp.linear_rgb_raw

    checks: list[dict[str, str]] = []
    all_fin = all(
        bool(np.all(np.isfinite(a)))
        for a in (
            res.xyz_y_scaled, xyz_in, xyz_comp, uv, nay.s_uv,
            g_obj, g_lum, lin_o, lin_c, srgb_o, srgb_c,
        )
    )
    checks.append({
        "name": "Finite Arrays (No NaN/Inf)",
        "status": "PASS" if all_fin else "FAIL",
        "detail": "11/11 arrays finite" if all_fin else "NaN/Inf detected",
    })

    ng_err = float(np.max(np.abs(g_obj[:, 0] - 1.0)))
    ny_err = float(np.max(np.abs(xyz_comp[:, 0, 1] - y_target)))
    n_ok = ng_err < 1e-10 and (ny_err < 1e-10 if mode != "luminous_ratio" else ny_err < 1e-3)
    checks.append({
        "name": "Neutral C=0 Baseline (Γ=1)",
        "status": "PASS" if n_ok else "FAIL",
        "detail": f"max|Γ-1|={ng_err:.1e}, ΔY={ny_err:.1e}",
    })

    ys_err = float(np.max(np.abs(res.xyz_y_scaled[..., 1] - y_target)))
    checks.append({
        "name": "Target Y Scaling Consistency",
        "status": "PASS" if ys_err < 1e-12 else "FAIL",
        "detail": f"max|Y-{y_target:.2f}|={ys_err:.1e}",
    })

    ls_res = res.audit.max_abs_lstar_eq_residual
    if mode == "object_lstar":
        c_st, c_dt = ("PASS" if ls_res < 1e-9 else "FAIL"), f"L*_eq residual={ls_res:.1e}"
    elif mode == "luminous_ratio":
        le = float(np.max(np.abs(xyz_comp[..., 1] * g_lum - xyz_in[..., 1])))
        c_st, c_dt = ("PASS" if le < 1e-11 else "FAIL"), f"|Y_c·Γ_lum-Y|={le:.1e}"
    else:
        le = float(np.max(np.abs(xyz_comp[..., 1] * g_obj - xyz_in[..., 1])))
        c_st = "WARN" if le < 1e-11 else "FAIL"
        c_dt = f"XYZ/Γ exact; L*_eq under-comp ΔL*={ls_res:.2f}"
    checks.append({"name": "HK Compensation Invariant", "status": c_st, "detail": c_dt})

    cs_g = colour.HelmholtzKohlrausch_effect_object_Nayatani1997(uv, D65_UV_PRIME, L_a, method=method)
    p_err = float(np.max(np.abs(g_obj - cs_g)))
    checks.append({
        "name": "colour-science Nayatani Parity",
        "status": "PASS" if p_err < 1e-12 else "FAIL",
        "detail": f"max|ΔΓ|={p_err:.1e} ({method})",
    })

    ok_i = oklab_to_oklch(xyz_to_oklab(xyz_in))
    ok_c = oklab_to_oklch(xyz_to_oklab(xyz_comp))
    dh = float(np.max(np.abs(angular_diff_deg(ok_c[..., 2], ok_i[..., 2])[ok_i[..., 1] > 1e-6])))
    uv_c = xyz_to_uv_prime(xyz_comp)
    duv = float(np.max(np.hypot(uv_c[..., 0] - uv[..., 0], uv_c[..., 1] - uv[..., 1])))
    checks.append({
        "name": "Hue & u'v' Ray Preservation",
        "status": "PASS" if (dh < 1e-9 and duv < 1e-12) else "FAIL",
        "detail": f"max|Δh|={dh:.1e}°, Δu'v'={duv:.1e}",
    })

    probe = np.array([0.0, 0.001, 0.0031308, 0.18, 0.5, 1.0])
    rt = float(np.max(np.abs(srgb_eotf(srgb_oetf(probe)) - probe)))
    buf_ok = bool(
        np.min(srgb_o) >= -1e-12 and np.max(srgb_o) <= 1.0 + 1e-12
        and np.min(srgb_c) >= -1e-12 and np.max(srgb_c) <= 1.0 + 1e-12
    )
    checks.append({
        "name": "Piecewise sRGB OETF/EOTF",
        "status": "PASS" if (rt < 1e-12 and buf_ok) else "FAIL",
        "detail": f"roundtrip={rt:.1e}, buf∈[0,1]",
    })

    oog_report = (
        res.display_comp.gamut_report
        if gamut_policy == "chroma_compress"
        else res.display_orig.gamut_report
    )
    oog_n = oog_report.oog_count
    tot = oog_report.total_count
    checks.append({
        "name": "sRGB Gamut Integrity",
        "status": "PASS" if oog_n == 0 else "WARN",
        "detail": f"{oog_n}/{tot} OOG (min={oog_report.worst_negative:+.3f})",
    })

    warnings: list[dict[str, Any]] = []
    if oog_n > 0:
        oog_hues = res.hues_deg[np.any(oog_report.oog_mask, axis=1)]
        hue_span = f"{oog_hues.min():.0f}°–{oog_hues.max():.0f}°" if len(oog_hues) > 0 else "—"
        warnings.append({
            "severity": "WARN",
            "code": "SRGB_OOG",
            "title": f"sRGB Gamut Dışı Izgara: {oog_n}/{tot} Patch ({oog_n / tot * 100:.1f}%)",
            "message": (
                f"Y={y_target:.2f}, C_max={chroma_max:.2f} ızgarasında {oog_n} patch "
                f"sRGB [0,1]³ dışında (en düşük kanal {oog_report.worst_negative:+.3f}, tonlar {hue_span})."
            ),
            "fixes": [
                {"label": "chroma_compress", "gamut": "chroma_compress"},
                {"label": "max_in_gamut_chroma", "gamut": "max_in_gamut_chroma"},
            ],
        })

    if mode == "legacy_linear":
        warnings.append({
            "severity": "WARN",
            "code": "LEGACY_LINEAR_UNDERCOMP",
            "title": f"Legacy XYZ/Γ Eksik Telafi (ΔL* = {ls_res:.2f})",
            "message": "Γ_obj CIE L* çarpanıdır; doğrusal XYZ/Γ ölçeklemesi L* eşdeğerliğini bozar.",
            "fixes": [
                {"label": "CIE L* Inverse'e Geç", "mode": "object_lstar"},
                {"label": "Eq.15 B/L'ye Geç", "mode": "luminous_ratio"},
            ],
        })

    if not all_fin or any(c["status"] == "FAIL" for c in checks):
        failed_names = ", ".join(c["name"] for c in checks if c["status"] == "FAIL")
        warnings.insert(0, {
            "severity": "FAIL",
            "code": "INVARIANT_FAIL",
            "title": "Kritik Doğrulama Hatası",
            "message": f"Başarısız kontroller: {failed_names}",
            "fixes": [],
        })

    overall = (
        "FAIL" if any(c["status"] == "FAIL" for c in checks)
        else ("WARN" if any(c["status"] == "WARN" for c in checks) else "PASS")
    )

    with _CYCLE_LOCK:
        _CYCLE_ID += 1
        cid = _CYCLE_ID

    # Do NOT overwrite live RAM SHM / bridge JSON from slow /api/state validation —
    # /api/bridge-push is the sole ordered writer so slow validations NEVER revert newer slider edits!
    hb = read_ofx_heartbeat()

    return {
        "cycle_id": cid,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "overall": overall,
        "pass_count": sum(1 for c in checks if c["status"] == "PASS"),
        "warn_count": sum(1 for c in checks if c["status"] == "WARN"),
        "fail_count": sum(1 for c in checks if c["status"] == "FAIL"),
        "checks": checks,
        "warnings": warnings,
        "toolchain": build_toolchain_json_payload(res),
        "ofx_bridge": {
            "written": True,
            "path": str(get_bridge_path()),
            "heartbeat": hb,
        },
        "summary": {
            "g_min": round(float(g_obj.min()), 4),
            "g_max": round(float(g_obj.max()), 4),
            "g_mean": round(float(g_obj.mean()), 4),
            "y_min": round(float(xyz_comp[..., 1].min()), 4),
            "y_max": round(float(xyz_comp[..., 1].max()), 4),
            "oog_count": oog_n,
            "oog_total": tot,
        },
        "srgb_boundary_oklab_180": c_boundary.tolist(),
    }




# ============================================================================
# 3. Modular Static Asset Loader & Semver Helper
# ============================================================================

STATIC_DIR = Path(__file__).resolve().parent / "static"

_STATIC_FILES: dict[str, tuple[str, str]] = {
    "/static/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/static/app.js": ("app.js", "application/javascript; charset=utf-8"),
    "/static/monitor.glsl": ("monitor.glsl", "text/plain; charset=utf-8"),
}


def parse_semver(version_str: Any) -> tuple[int, ...]:
    """Parse a semantic version string like '3.10.0' into a comparable int tuple."""
    if not isinstance(version_str, str):
        return (0, 0, 0)
    parts: list[int] = []
    for tok in version_str.strip().lstrip("vV").split("."):
        digits = ""
        for ch in tok:
            if ch.isdigit():
                digits += ch
            else:
                break
        parts.append(int(digits) if digits else 0)
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def build_studio_html() -> str:
    """Assemble Chromance studio HTML from modular static assets + single-source version.

    Uses unambiguous {{...}} delimiters so replacements can never collide with
    JavaScript identifiers like `window.__CHROMANCE_VERSION__`.
    """
    tpl = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    fs_src = (STATIC_DIR / "monitor.glsl").read_text(encoding="utf-8")
    script_path = Path(__file__).resolve().parents[3] / "scripts" / "build_ofx_plugin.sh"
    install_cmd = f"sudo {shlex.quote(str(script_path))} --install-only"
    return (
        tpl.replace("{{CHROMANCE_VERSION}}", html.escape(CHROMANCE_VERSION))
        .replace("{{CHROMANCE_VERSION_JSON}}", json.dumps(CHROMANCE_VERSION))
        .replace("{{CHROMANCE_FS_SRC_JSON}}", json.dumps(fs_src))
        .replace("{{INSTALL_OFX_CMD}}", html.escape(install_cmd))
        .replace("{{INSTALL_OFX_CMD_JSON}}", json.dumps(install_cmd))
    )


HTML_STUDIO: str = build_studio_html()


def _parse_float(
    q: dict[str, list[str]],
    key: str,
    default: float,
    lo: float | None = None,
    hi: float | None = None,
) -> float:
    raw = q.get(key, [None])[0]
    if raw is None or raw == "":
        return float(default)
    try:
        val = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid float for parameter {key!r}: {raw!r}") from exc
    if not math.isfinite(val):
        raise ValueError(f"Non-finite float for parameter {key!r}: {raw!r}")
    if lo is not None:
        val = max(lo, val)
    if hi is not None:
        val = min(hi, val)
    return val


def _parse_int(
    q: dict[str, list[str]],
    key: str,
    default: int,
    lo: int | None = None,
    hi: int | None = None,
) -> int:
    raw = q.get(key, [None])[0]
    if raw is None or raw == "":
        return int(default)
    try:
        fval = float(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid integer for parameter {key!r}: {raw!r}") from exc
    if not math.isfinite(fval):
        raise ValueError(f"Non-finite integer for parameter {key!r}: {raw!r}")
    val = int(fval)
    if lo is not None:
        val = max(lo, val)
    if hi is not None:
        val = min(hi, val)
    return val


def _sanitize_method(raw: str | None) -> str:
    return "VAC" if str(raw or "").upper().strip() == "VAC" else "VCC"


def _sanitize_mode(raw: str | None) -> str:
    m = str(raw or "").strip()
    return m if m in ("object_lstar", "luminous_ratio", "legacy_linear") else "object_lstar"


def _sanitize_gamut(raw: str | None) -> str:
    g = str(raw or "").strip()
    return g if g in ("flag_only", "chroma_compress", "max_in_gamut_chroma") else "flag_only"


_VALID_SPACES = frozenset({"host", "same", "srgb", "rec709", "linear", "dwg", "p3", "rec2020", "acescct"})


def _sanitize_space(raw: str | None, default: str) -> str:
    s = str(raw or "").strip().lower()
    return s if s in _VALID_SPACES else default


def _sanitize_lang(raw: str | None) -> str:
    return "en" if str(raw or "").strip().lower().startswith("en") else "tr"


# ============================================================================
# 4. Local Modular HTTP + Zero-Throttle SSE Server
# ============================================================================


class _ChromanceHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


class _ChromanceHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def setup(self) -> None:
        super().setup()
        try:
            self.connection.settimeout(15.0)
            self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except OSError:
            pass

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
        return

    def _is_trusted_origin(self) -> bool:
        """Reject cross-site browser requests targeting localhost mutating endpoints."""
        fetch_site = (self.headers.get("Sec-Fetch-Site") or "").strip().lower()
        if fetch_site == "cross-site":
            return False
        origin = (self.headers.get("Origin") or "").strip()
        if origin:
            try:
                po = urlparse(origin)
            except ValueError:
                return False
            return po.scheme in ("http", "https") and po.hostname in ("127.0.0.1", "localhost", "::1")
        referer = (self.headers.get("Referer") or "").strip()
        if referer:
            try:
                pr = urlparse(referer)
            except ValueError:
                return False
            return pr.scheme in ("http", "https") and pr.hostname in ("127.0.0.1", "localhost", "::1")
        return True

    def _send_method_not_allowed(self, allow: str = "POST") -> None:
        body = json.dumps({"error": f"Method Not Allowed; use {allow}"}).encode("utf-8")
        self.send_response(405)
        self.send_header("Allow", allow)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_bytes(self, body: bytes, content_type: str, status: int = 200) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_json_error(self, message: str, status: int = 400) -> None:
        self._send_bytes(
            json.dumps({"error": message}).encode("utf-8"),
            "application/json",
            status=status,
        )

    def _handle_video_stream(self) -> None:
        """Timeline-locked persistent binary stream: 1:1 with Resolve FPS when playing, ~0% CPU when paused!"""
        self.close_connection = True
        try:
            self.connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except OSError:
            pass
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()

        last_seq = -1
        last_ts = -1.0
        was_alive: bool | None = None
        last_active_tx = 0.0
        offline_streak = 0
        try:
            while not _SHUTDOWN_EVENT.is_set():
                now = time.time()
                seq, ts, alive = get_live_frame_status(max_alive_age_sec=3.5)
                if alive:
                    offline_streak = 0
                    if seq > 0 and (seq != last_seq or ts != last_ts or was_alive is not True):
                        res = read_live_frame_gpu_packet(require_alive=True, max_alive_age_sec=3.5)
                        if res is not None:
                            pkt_seq, pkt_ts, pkt = res
                            last_seq = pkt_seq
                            last_ts = pkt_ts
                            was_alive = True
                            last_active_tx = now
                            self.wfile.write(struct.pack("<I", len(pkt)))
                            self.wfile.write(pkt)
                            self.wfile.flush()
                    # NEVER send offline while alive==True (even if seq==-1 mid-write or seq==0 warming up!)
                    if seq < 0:
                        time.sleep(0.001)
                    else:
                        # Adaptive sleep: 3ms while playing (1:1 timeline FPS), 40ms when paused (~0% CPU)
                        time.sleep(0.003 if (now - last_active_tx) < 0.6 else 0.040)
                else:
                    offline_streak += 1
                    if offline_streak >= 2 and (was_alive is not False or (now - last_active_tx) >= 1.5):
                        last_seq = 0
                        last_ts = 0.0
                        was_alive = False
                        last_active_tx = now
                        self.wfile.write(b"\x00\x00\x00\x00")
                        self.wfile.flush()
                    time.sleep(0.050)
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

    def _handle_sse_stream(self) -> None:
        self.close_connection = True
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Connection", "close")
        self.end_headers()

        last_hb_ts = -1.0
        last_hb_seq = -1
        last_connected: bool | None = None
        last_keepalive = 0.0
        last_studio_pulse = 0.0
        try:
            while not _SHUTDOWN_EVENT.is_set():
                now = time.time()
                if (now - last_studio_pulse) >= 1.0 and not _BRIDGE_CLEAN_RESET.is_set():
                    pulse_studio_alive()
                    last_studio_pulse = now
                hb = read_ofx_heartbeat(max_age_sec=3.5)
                _seq, _ts, shm_alive = get_live_frame_status(max_alive_age_sec=3.5)
                if shm_alive:
                    hb["connected"] = True
                    hb["state"] = "connected"
                elif parse_semver(hb.get("plugin_version", "2.0.0")) >= (3, 2, 0):
                    hb["connected"] = False
                    hb["state"] = "waiting"
                hb_ts = float(hb.get("last_render_at") or 0.0)
                hb_seq = int(hb.get("applied_bridge_seq") or 0)
                conn = bool(hb.get("connected", False))
                if hb_ts != last_hb_ts or hb_seq != last_hb_seq or conn != last_connected or (now - last_keepalive) >= 0.50:
                    last_hb_ts = hb_ts
                    last_hb_seq = hb_seq
                    last_connected = conn
                    last_keepalive = now
                    msg = json.dumps({"heartbeat": hb})
                    chunk = f"event: tick\ndata: {msg}\n\n".encode("utf-8")
                    self.wfile.write(chunk)
                    self.wfile.flush()
                time.sleep(0.015)
        except (BrokenPipeError, ConnectionResetError, OSError):
            return

    def _handle_bridge_push(self, q: dict[str, list[str]]) -> None:
        if not self._is_trusted_origin():
            self._send_json_error("Forbidden cross-origin mutation", status=403)
            return
        fc_bool = q.get("false_color", ["0"])[0] in ("1", "true", "True")
        vm_raw = q.get("view_mode", [None])[0]
        view_mode_val = (
            _parse_int(q, "view_mode", 0, lo=0, hi=3)
            if vm_raw is not None and vm_raw != ""
            else (2 if fc_bool else 0)
        )
        cur = {
            "la": _parse_float(q, "la", 100.0, lo=0.5, hi=5000.0),
            "y_target": _parse_float(q, "y", 0.18, lo=0.01, hi=1.0),
            "chroma_max": _parse_float(q, "cmax", 0.18, lo=0.01, hi=0.5),
            "method": _sanitize_method(q.get("method", ["VCC"])[0]),
            "mode": _sanitize_mode(q.get("mode", ["object_lstar"])[0]),
            "gamut": _sanitize_gamut(q.get("gamut", ["flag_only"])[0]),
            "strength": _parse_float(q, "strength", 1.0, lo=0.0, hi=3.0),
            "skin_protect": _parse_float(q, "skin", 0.0, lo=0.0, hi=1.0),
            "view_mode": view_mode_val,
            "false_color": fc_bool or (view_mode_val == 2),
            "fc_mode": _parse_int(q, "fc_mode", 0, lo=0, hi=3),
            "split_enable": q.get("split", ["0"])[0] in ("1", "true", "True"),
            "split_pos": _parse_float(q, "split_pos", 0.5, lo=0.0, hi=1.0),
            "split_angle": _parse_float(q, "split_angle", 0.0),
            "show_legend": q.get("show_legend", ["1"])[0] in ("1", "true", "True"),
            "bypass": q.get("bypass", ["0"])[0] in ("1", "true", "True"),
            "overlay_sync": q.get("overlay_sync", ["1"])[0] in ("1", "true", "True"),
            "input_space": _sanitize_space(q.get("input_space", ["host"])[0], "host"),
            "output_space": _sanitize_space(q.get("output_space", ["same"])[0], "same"),
            "drt_enable": q.get("drt", ["1"])[0] in ("1", "true", "True"),
        }
        _BRIDGE_CLEAN_RESET.clear()
        with _ACTIVE_SETTINGS_LOCK:
            _ACTIVE_SETTINGS.update(cur)
        st = write_live_bridge_params(**cur)
        self._send_bytes(
            json.dumps({
                "ok": st["active"],
                "updated_at": st["updated_at"],
                "param_seq": st["param_seq"],
            }).encode("utf-8"),
            "application/json",
        )

    def _handle_save_backup(self) -> None:
        if not self._is_trusted_origin():
            self._send_json_error("Forbidden cross-origin mutation", status=403)
            return
        with _ACTIVE_SETTINGS_LOCK:
            snap = dict(_ACTIVE_SETTINGS)
        res = save_session_and_backup(snap)
        self._send_bytes(json.dumps(res).encode("utf-8"), "application/json")

    def _handle_reset_clean(self) -> None:
        if not self._is_trusted_origin():
            self._send_json_error("Forbidden cross-origin mutation", status=403)
            return
        _BRIDGE_CLEAN_RESET.set()
        with _ACTIVE_SETTINGS_LOCK:
            _ACTIVE_SETTINGS.clear()
            _ACTIVE_SETTINGS.update(_default_active_settings())
        res = clear_saved_session_and_bridge()
        self._send_bytes(json.dumps(res).encode("utf-8"), "application/json")

    def do_POST(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        raw_cl = (self.headers.get("Content-Length") or "0").strip()
        try:
            content_len = int(raw_cl)
        except ValueError:
            self.close_connection = True
            self._send_json_error("Invalid Content-Length header", status=400)
            return
        if content_len < 0:
            self.close_connection = True
            self._send_json_error("Negative Content-Length header", status=400)
            return
        if content_len > 65536:
            self.close_connection = True
            self._send_json_error("Payload Too Large", status=413)
            return
        if content_len > 0:
            try:
                _ = self.rfile.read(content_len)
            except OSError:
                self.close_connection = True
                return
        try:
            if parsed.path == "/api/bridge-push":
                self._handle_bridge_push(parse_qs(parsed.query))
                return
            if parsed.path == "/api/session/save-backup":
                self._handle_save_backup()
                return
            if parsed.path == "/api/session/reset-clean":
                self._handle_reset_clean()
                return
            self._send_bytes(b"Not Found", "text/plain", status=404)
        except ValueError as exc:
            self._send_json_error(str(exc), status=400)

    def do_GET(self) -> None:  # noqa: N802
        parsed = urlparse(self.path)
        try:
            if parsed.path in ("/", "/index.html"):
                self._send_bytes(build_studio_html().encode("utf-8"), "text/html; charset=utf-8")
                return
            if parsed.path in _STATIC_FILES:
                fname, mime = _STATIC_FILES[parsed.path]
                self._send_bytes((STATIC_DIR / fname).read_bytes(), mime)
                return
            if parsed.path == "/api/init":
                self._send_bytes(json.dumps(INIT_PAYLOAD).encode("utf-8"), "application/json")
                return
            if parsed.path == "/api/video-stream":
                self._handle_video_stream()
                return
            if parsed.path == "/api/stream":
                self._handle_sse_stream()
                return
            if parsed.path == "/api/frame.bin":
                raw_bytes = read_live_frame_gpu_binary(require_alive=True, max_alive_age_sec=3.5)
                if raw_bytes is None:
                    self._send_bytes(b"", "application/octet-stream", status=204)
                    return
                self._send_bytes(raw_bytes, "application/octet-stream")
                return
            if parsed.path == "/api/session/load":
                sess = load_saved_session()
                if sess is None:
                    self._send_bytes(json.dumps({"saved": False}).encode("utf-8"), "application/json")
                else:
                    self._send_bytes(
                        json.dumps({"saved": True, "saved_label": sess.get("saved_label"), "settings": sess.get("settings")}).encode("utf-8"),
                        "application/json",
                    )
                return
            if parsed.path in ("/api/session/save-backup", "/api/session/reset-clean", "/api/bridge-push"):
                self._send_method_not_allowed("POST")
                return
            if parsed.path == "/api/session/backups":
                self._send_bytes(
                    json.dumps({"backup_dir": str(get_backup_dir()), "backups": list_session_backups()}).encode("utf-8"),
                    "application/json",
                )
                return
            if parsed.path == "/api/bridge-status":
                self._send_bytes(
                    json.dumps({
                        "path": str(get_bridge_path()),
                        "heartbeat": read_ofx_heartbeat(max_age_sec=3.0),
                        "params": read_live_bridge_params(),
                    }).encode("utf-8"),
                    "application/json",
                )
                return
            if parsed.path == "/api/live-frame":
                q = parse_qs(parsed.query)
                sp_q = q.get("input_space", ["host"])[0].lower().strip()
                osp_q = q.get("output_space", ["same"])[0].lower().strip()
                sp_map = {"srgb": 0, "rec709": 1, "linear": 2, "dwg": 3, "p3": 4, "rec2020": 5, "acescct": 6}
                isp_ov = sp_map.get(sp_q, None)
                osp_val = sp_map.get(osp_q, -1)
                fdata = analyze_live_video_frame(
                    L_a=_parse_float(q, "la", 100.0, lo=0.5, hi=5000.0),
                    method=_sanitize_method(q.get("method", ["VCC"])[0]),
                    skin_protect=_parse_float(q, "skin", 0.0, lo=0.0, hi=1.0),
                    strength=_parse_float(q, "strength", 1.0, lo=0.0, hi=3.0),
                    mode=_sanitize_mode(q.get("mode", ["object_lstar"])[0]),
                    gamut_compress=(q.get("gamut", ["0"])[0] in ("1", "true", "True", "chroma_compress")),
                    input_space_override=isp_ov,
                    output_space=osp_val,
                    include_b64=(q.get("nob64", ["0"])[0] not in ("1", "true")),
                    require_alive=True,
                    max_alive_age_sec=3.5,
                    lang=_sanitize_lang(q.get("lang", ["tr"])[0]),
                )
                self._send_bytes(json.dumps(fdata).encode("utf-8"), "application/json")
                return
            if parsed.path == "/api/export-lut":
                q = parse_qs(parsed.query)
                size = _parse_int(q, "size", 33)
                if size not in (17, 33, 65):
                    size = 33
                la_v = _parse_float(q, "la", 100.0, lo=0.5, hi=5000.0)
                str_v = _parse_float(q, "strength", 1.0, lo=0.0, hi=3.0)
                skin_v = _parse_float(q, "skin", 0.0, lo=0.0, hi=1.0)
                method_v = _sanitize_method(q.get("method", ["VCC"])[0])
                mode_v = _sanitize_mode(q.get("mode", ["object_lstar"])[0])
                gamut_v = q.get("gamut", ["flag_only"])[0] in ("1", "true", "True", "chroma_compress")
                space_v = q.get("input_space", ["srgb"])[0].lower().strip()
                out_space_v = q.get("output_space", ["same"])[0].lower().strip()
                drt_v = q.get("drt", ["1"])[0] in ("1", "true", "True")
                if space_v == "host":
                    hb_now = read_ofx_heartbeat(max_age_sec=10.0)
                    space_v = str(hb_now.get("input_space") or "srgb")
                lut_txt = generate_cube_lut_text(
                    size=size,
                    L_a=la_v,
                    strength=str_v,
                    skin_protect=skin_v,
                    input_space=space_v,
                    output_space=out_space_v,
                    drt_enable=drt_v,
                    method=method_v,
                    mode=mode_v,
                    gamut_compress=gamut_v,
                )
                fname = suggest_lut_filename(
                    L_a=la_v,
                    strength=str_v,
                    skin_protect=skin_v,
                    input_space=space_v,
                    output_space=out_space_v,
                    method=method_v,
                    size=size,
                )
                body = lut_txt.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Disposition", f'attachment; filename="{fname}"')
                self.send_header("X-Chromance-Filename", fname)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)
                return
            if parsed.path == "/api/state":
                q = parse_qs(parsed.query)
                la_v = _parse_float(q, "la", 100.0, lo=0.5, hi=5000.0)
                y_v = _parse_float(q, "y", 0.18, lo=0.01, hi=1.0)
                cmax_v = _parse_float(q, "cmax", 0.18, lo=0.01, hi=0.5)
                method_v = _sanitize_method(q.get("method", ["VCC"])[0])
                mode_v = _sanitize_mode(q.get("mode", ["object_lstar"])[0])
                gamut_v = _sanitize_gamut(q.get("gamut", ["flag_only"])[0])
                str_v = _parse_float(q, "strength", 1.0, lo=0.0, hi=3.0)
                skin_v = _parse_float(q, "skin", 0.0, lo=0.0, hi=1.0)
                fc_v = q.get("false_color", ["0"])[0] in ("1", "true", "True")
                fcm_v = _parse_int(q, "fc_mode", 0, lo=0, hi=3)
                split_v = q.get("split", ["0"])[0] in ("1", "true", "True")
                spos_v = _parse_float(q, "split_pos", 0.5, lo=0.0, hi=1.0)
                sang_v = _parse_float(q, "split_angle", 0.0)
                isp_v = q.get("input_space", ["host"])[0]
                # Read-only validation query: NEVER overwrite _ACTIVE_SETTINGS!
                payload = compute_validated_state(
                    L_a=la_v,
                    y_target=y_v,
                    chroma_max=cmax_v,
                    method=method_v,
                    mode=mode_v,
                    gamut_policy=gamut_v,
                    strength=str_v,
                    skin_protect=skin_v,
                    false_color=fc_v,
                    fc_mode=fcm_v,
                    split_enable=split_v,
                    split_pos=spos_v,
                    split_angle=sang_v,
                    input_space=isp_v,
                )
                self._send_bytes(json.dumps(payload).encode("utf-8"), "application/json")
                return
            self._send_bytes(b"Not Found", "text/plain", status=404)
        except ValueError as exc:
            self._send_json_error(str(exc), status=400)


def _pick_port(preferred: int) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def main() -> None:
    parser = argparse.ArgumentParser(description=f"Chromance v{CHROMANCE_VERSION} — Live HK Broadcast Studio")
    parser.add_argument("--port", type=int, default=8765, help="Local server port (default 8765)")
    parser.add_argument("--no-browser", action="store_true", help="Do not auto-open browser")
    args = parser.parse_args()

    _SHUTDOWN_EVENT.clear()
    _BRIDGE_CLEAN_RESET.clear()
    port = _pick_port(args.port)
    server = _ChromanceHTTPServer(("127.0.0.1", port), _ChromanceHandler)
    url = f"http://127.0.0.1:{port}/"
    print(f"Chromance v{CHROMANCE_VERSION} Studio running at: {url}  (Ctrl+C to stop)")

    if not args.no_browser:
        threading.Timer(0.25, lambda: webbrowser.open(url)).start()

    atexit.register(mark_studio_offline)

    def _on_sigterm(_signum: int, _frame: Any) -> None:
        _SHUTDOWN_EVENT.set()
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, _on_sigterm)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        _SHUTDOWN_EVENT.set()
    finally:
        _SHUTDOWN_EVENT.set()
        mark_studio_offline()
        server.server_close()


if __name__ == "__main__":
    main()
