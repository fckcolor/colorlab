"""Live DaVinci Resolve / Nuke OpenFX video frame reader, zero-copy mmap SHM & smart diagnostics.

Reads 960x540 10-bit RGB10A2 / Scene-Linear RGBA16F frames streamed 1:1 at the
host timeline frame rate by ``Chromance.ofx`` via lock-free seqlock memory-mapped
shared memory (``/tmp/chromance_frame_v4.shm`` in kernel RAM page cache), with
automatic file fallback for unit tests and legacy runs.
"""

from __future__ import annotations

import base64
import mmap
import os
from pathlib import Path
import struct
import threading
import time
from typing import Any

import numpy as np

from colorlab.calibration import BRIGHT_DISPLAY_100, srgb_eotf, srgb_oetf
from colorlab.core import (
    D65_UV_PRIME,
    MATRIX_SRGB_TO_XYZ,
    MATRIX_XYZ_TO_P3,
    MATRIX_XYZ_TO_REC2020,
    MATRIX_XYZ_TO_SRGB,
    lstar_to_y,
    xyz_to_oklab,
    xyz_to_uv_prime,
    xyz_to_xy,
    y_to_lstar,
)
from colorlab.models.nayatani_1997 import evaluate_nayatani_1997

MIRROR_FRAME_PATH = Path("/tmp/chromance_live_frame.bin")
DEFAULT_SHM_PATH = Path("/tmp/chromance_frame_v4.shm")

SHM_FMT_RGB32F = 0
SHM_FMT_RGBA16F = 1
SHM_FMT_RGB10A2 = 2

# Legacy file header (40 bytes), v2/v3 SHM (48 bytes), v4 SHM with alive_epoch_ms (64 bytes)
HEADER_FMT = "<4sIIIIiiId"
HEADER_SIZE = struct.calcsize(HEADER_FMT)  # 40 bytes
SHM_HEADER_FMT = "<4sIQIIIIiId"
SHM_HEADER_SIZE = struct.calcsize(SHM_HEADER_FMT)  # 48 bytes
SHM_V4_HEADER_FMT = "<4sIQIIIIiIdQII"
SHM_V4_HEADER_SIZE = struct.calcsize(SHM_V4_HEADER_FMT)  # 64 bytes
GPU_PACKET_HDR_FMT = "<IIIIiId"
GPU_PACKET_HDR_SIZE = struct.calcsize(GPU_PACKET_HDR_FMT)  # 32 bytes

# Exact DaVinci Wide Gamut, Display P3, Rec.2020 & ACES AP1 (Bradford D60->D65) -> CIE XYZ (D65)
MATRIX_DWG_TO_XYZ = np.array(
    [
        [0.7006223920936715, 0.14877481512319676, 0.10105871983480325],
        [0.27411851090664896, 0.8736318959404367, -0.14775040684708576],
        [-0.09896291288323114, -0.1378953250755433, 1.3259159887186527],
    ],
    dtype=np.float64,
)
MATRIX_P3_TO_XYZ = np.array(
    [
        [0.4865709486482161, 0.2656676931690930, 0.1982172852343625],
        [0.2289745640697487, 0.6917385218365062, 0.0792869140937450],
        [0.0, 0.04511338185890263, 1.0439443689009757],
    ],
    dtype=np.float64,
)
MATRIX_2020_TO_XYZ = np.array(
    [
        [0.6369580483012912, 0.14461690358620843, 0.1688809751641721],
        [0.2627002120112670, 0.6779980715188712, 0.0593017164698620],
        [0.0, 0.02807269304908744, 1.0609850577107911],
    ],
    dtype=np.float64,
)
MATRIX_AP1_TO_XYZ = np.array(
    [
        [0.6522375418862884, 0.1282361359997125, 0.1699822491656705],
        [0.2676721801253367, 0.6743399888015505, 0.0579878310731124],
        [-0.0053818157663876, 0.0013690602090959, 1.0930705063171702],
    ],
    dtype=np.float64,
)

INPUT_SPACE_NAMES = {
    0: "sRGB (IEC 61966-2-1)",
    1: "Rec.709 (Gamma 2.4)",
    2: "Linear Rec.709 / sRGB",
    3: "DaVinci Wide Gamut / Int.",
    4: "Display P3 (sRGB Curve)",
    5: "Rec.2020 (Gamma 2.4)",
    6: "ACEScct (AP1 D60→D65)",
}
SCENE_REFERRED_SPACES = {2, 3, 6}
UNBOUNDED_WIDE_GAMUT_SPACES = {3, 6}

# ---------------------------------------------------------------------------
# Zero-Copy Memory-Mapped Shared Frame Seqlock Reader (RAM Page-Cache mmap)
# ---------------------------------------------------------------------------
_SHM_LOCK = threading.Lock()
_SHM_MMAP: mmap.mmap | None = None
_SHM_MAPPED_KEY: tuple[str, int, int] = ("", 0, 0)


def get_shm_frame_path() -> Path:
    env = os.environ.get("CHROMANCE_SHM_PATH", "").strip()
    if env:
        return Path(env)
    return DEFAULT_SHM_PATH


def _get_shm_mmap() -> mmap.mmap | None:
    """Return a thread-safe, inode- and size-aware read-only mmap for SHM v4.

    Verifies `(path, st_ino, st_size)` on every call (~2 us stat) so unlinking,
    recreating, or resizing `/tmp/chromance_frame_v4.shm` never locks onto a
    stale inode. Never calls `.close()` on a replaced mmap while other HTTP
    worker threads may still hold a local reference (CPython refcounting
    safely `munmap`s the old mapping as soon as in-flight reads return).
    """
    global _SHM_MMAP, _SHM_MAPPED_KEY
    target = get_shm_frame_path()
    path_str = str(target)
    try:
        st_path = os.stat(path_str)
    except OSError:
        with _SHM_LOCK:
            _SHM_MMAP = None
            _SHM_MAPPED_KEY = ("", 0, 0)
        return None
    if st_path.st_size < SHM_HEADER_SIZE:
        return None
    cur_key = (path_str, int(st_path.st_ino), int(st_path.st_size))
    with _SHM_LOCK:
        if _SHM_MMAP is not None and _SHM_MAPPED_KEY == cur_key:
            return _SHM_MMAP
        try:
            fd = os.open(path_str, os.O_RDONLY)
        except OSError:
            return None
        try:
            st_fd = os.fstat(fd)
            if st_fd.st_size < SHM_HEADER_SIZE:
                return None
            mm = mmap.mmap(fd, st_fd.st_size, access=mmap.ACCESS_READ)
            _SHM_MMAP = mm
            _SHM_MAPPED_KEY = (path_str, int(st_fd.st_ino), int(st_fd.st_size))
            return _SHM_MMAP
        except OSError:
            return None
        finally:
            os.close(fd)


def _parse_shm_header(mm: mmap.mmap) -> tuple[Any, ...] | None:
    """Return (ver, seq, sw, sh, fw, fh, isp, pfmt, ts, alive_ms, active_inst, host_pid, hdr_size) or None."""
    if len(mm) < SHM_HEADER_SIZE:
        return None
    magic, ver = struct.unpack_from("<4sI", mm, 0)
    if magic != b"CHSM":
        return None
    if ver == 4 and len(mm) >= SHM_V4_HEADER_SIZE:
        _, _, seq, sw, sh, fw, fh, isp, pfmt, ts, alive_ms, active_inst, host_pid = struct.unpack_from(
            SHM_V4_HEADER_FMT, mm, 0
        )
        return (4, seq, sw, sh, fw, fh, isp, int(pfmt), float(ts), int(alive_ms), int(active_inst), int(host_pid), SHM_V4_HEADER_SIZE)
    if ver in (2, 3):
        _, _, seq, sw, sh, fw, fh, isp, pfmt, ts = struct.unpack_from(SHM_HEADER_FMT, mm, 0)
        alive_ms = int(float(ts) * 1000.0) if ts > 0 else 0
        return (ver, seq, sw, sh, fw, fh, isp, int(pfmt) if ver >= 3 else SHM_FMT_RGB32F, float(ts), alive_ms, 1, 0, SHM_HEADER_SIZE)
    return None


def _is_pid_alive(pid: int) -> bool:
    if pid <= 1:
        return True
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return True


def _is_shm_alive(alive_ms: int, _active_inst: int, host_pid: int, max_alive_age_sec: float) -> bool:
    """Zero-flicker liveness check: tolerates transient render-clone teardown via 3.5s grace,
    and detects host quit immediately via host_pid!"""
    if alive_ms <= 0:
        return False
    if host_pid > 1 and not _is_pid_alive(host_pid):
        return False
    age_sec = (time.time() * 1000.0 - float(alive_ms)) / 1000.0
    return age_sec <= float(max_alive_age_sec)


def _read_shm_seqlock(
    max_age_sec: float | None = None,
    *,
    require_alive: bool = False,
    max_alive_age_sec: float = 3.5,
) -> tuple[tuple[Any, ...], bytes] | None:
    """Lock-free seqlock read from RAM shared memory (~0.08 ms for 960x540 RGB10A2).

    Tolerates concurrent Metal/CPU writes (odd seq lasting ~0.2–0.4 ms) by yielding
    briefly instead of aborting on the first try.
    """
    mm = _get_shm_mmap()
    if mm is None:
        return None
    for _ in range(20):
        parsed = _parse_shm_header(mm)
        if parsed is None:
            return None
        ver, seq1, sw, sh, fw, fh, isp, pixel_format, ts, alive_ms, active_inst, host_pid, hdr_size = parsed
        if require_alive and not _is_shm_alive(alive_ms, active_inst, host_pid, max_alive_age_sec):
            return None
        if sw == 0 or sh == 0:
            return None
        if (seq1 & 1) != 0:
            # Writer is mid-memcpy (~0.2–0.4 ms); yield briefly and retry.
            time.sleep(0.00025)
            continue
        if max_age_sec is not None and (time.time() - ts) > float(max_age_sec):
            return None
        if pixel_format == SHM_FMT_RGB10A2:
            payload_len = sw * sh * 4
        elif pixel_format == SHM_FMT_RGBA16F:
            payload_len = sw * sh * 4 * 2
        else:
            payload_len = sw * sh * 3 * 4
        if hdr_size + payload_len > len(mm):
            return None
        payload = mm[hdr_size : hdr_size + payload_len]
        seq2 = struct.unpack_from("<Q", mm, 8)[0]
        if seq1 == seq2:
            return (sw, sh, fw, fh, isp, pixel_format, ts, seq1), payload
        # A new frame started mid-copy; yield briefly and retry.
        time.sleep(0.00025)
    return None


def get_live_frame_status(
    path: Path | None = None, *, max_alive_age_sec: float = 3.5
) -> tuple[int, float, bool]:
    """Ultra-fast (~4 us) check of (seq, frame_ts, node_alive).

    Never mistakes an in-progress seqlock write (odd seq) for an offline host:
    yields briefly up to ~5 ms for the write to commit, and returns seq = -1
    (writing-in-progress) rather than 0 if the host is still alive.
    """
    if path is None and not (
        os.environ.get("CHROMANCE_FRAME_PATH", "").strip()
        or os.environ.get("EARLY_ONE_FRAME_PATH", "").strip()
    ):
        mm = _get_shm_mmap()
        if mm is not None:
            for _ in range(20):
                parsed = _parse_shm_header(mm)
                if parsed is None:
                    return 0, 0.0, False
                _ver, seq, sw, sh, _fw, _fh, _isp, _pfmt, ts, alive_ms, active_inst, host_pid, _hs = parsed
                alive = _is_shm_alive(alive_ms, active_inst, host_pid, max_alive_age_sec)
                if sw > 0 and sh > 0:
                    if (seq & 1) == 0:
                        return int(seq), float(ts), bool(alive)
                    if not alive:
                        return 0, 0.0, False
                    # Seqlock write in progress (~0.2–0.4 ms): yield briefly and re-read
                    time.sleep(0.00025)
                    continue
                return 0, 0.0, bool(alive)
            # Still mid-write after 20 brief yields while alive -> signal WRITING (-1), NEVER offline!
            return -1, float(ts), True
        return 0, 0.0, False
    raw = read_live_frame_raw(path=path)
    if raw is None:
        return 0, 0.0, False
    age = time.time() - float(raw["timestamp"])
    return int(raw.get("seq", 0)), float(raw["timestamp"]), age <= float(max_alive_age_sec)


def get_live_frame_seq_and_ts(
    path: Path | None = None, *, max_age_sec: float | None = None
) -> tuple[int, float]:
    """Ultra-fast (~4 us) check of the current frame sequence & timestamp."""
    if path is None and not (
        os.environ.get("CHROMANCE_FRAME_PATH", "").strip()
        or os.environ.get("EARLY_ONE_FRAME_PATH", "").strip()
    ):
        mm = _get_shm_mmap()
        if mm is not None:
            for _ in range(20):
                parsed = _parse_shm_header(mm)
                if parsed is None:
                    break
                _ver, seq, sw, sh, _fw, _fh, _isp, _pfmt, ts, _alive_ms, _inst, _pid, _hs = parsed
                if sw == 0 or sh == 0:
                    break
                if (seq & 1) != 0:
                    time.sleep(0.00025)
                    continue
                if max_age_sec is not None and (time.time() - ts) > float(max_age_sec):
                    return 0, 0.0
                return int(seq), float(ts)
    raw = read_live_frame_raw(path=path, max_age_sec=max_age_sec)
    if raw is None:
        return 0, 0.0
    return int(raw.get("seq", 0)), float(raw["timestamp"])


def get_live_frame_path() -> Path:
    for name in ("CHROMANCE_FRAME_PATH", "EARLY_ONE_FRAME_PATH"):
        override = os.environ.get(name, "").strip()
        if override:
            return Path(override)
    return Path.home() / ".chromance" / "live_frame.bin"


def _di_eotf(v: np.ndarray) -> np.ndarray:
    return np.where(
        v <= 0.02740668,
        v / 10.44426855,
        np.exp2((v / 0.07329248) - 7.0) - 0.0075,
    )


def _acescct_eotf(v: np.ndarray) -> np.ndarray:
    return np.where(
        v <= 0.155251141552511,
        (v - 0.0729055341958355) / 10.5402377416545,
        np.exp2(v * 17.52 - 9.72),
    )


def _decode_input_space_to_xyz(rgb: np.ndarray, input_space: int) -> np.ndarray:
    arr = np.asarray(rgb, dtype=np.float64)
    if input_space == 0:  # sRGB IEC
        lin = srgb_eotf(arr)
        return np.einsum("ij,...j->...i", MATRIX_SRGB_TO_XYZ, lin)
    if input_space == 1:  # Rec.709 Gamma 2.4
        lin = np.sign(arr) * np.power(np.abs(arr), 2.4)
        return np.einsum("ij,...j->...i", MATRIX_SRGB_TO_XYZ, lin)
    if input_space == 3:  # DaVinci Wide Gamut / Intermediate
        lin = _di_eotf(arr)
        return np.einsum("ij,...j->...i", MATRIX_DWG_TO_XYZ, lin)
    if input_space == 4:  # Display P3 (sRGB transfer)
        lin = srgb_eotf(arr)
        return np.einsum("ij,...j->...i", MATRIX_P3_TO_XYZ, lin)
    if input_space == 5:  # Rec.2020 (Gamma 2.4)
        lin = np.sign(arr) * np.power(np.abs(arr), 2.4)
        return np.einsum("ij,...j->...i", MATRIX_2020_TO_XYZ, lin)
    if input_space == 6:  # ACEScct (AP1 D60->D65 Bradford)
        lin = _acescct_eotf(arr)
        return np.einsum("ij,...j->...i", MATRIX_AP1_TO_XYZ, lin)
    # 2 = Linear Rec.709 / sRGB
    return np.einsum("ij,...j->...i", MATRIX_SRGB_TO_XYZ, arr)


def read_live_frame_raw(
    path: Path | None = None,
    *,
    max_age_sec: float | None = None,
    require_alive: bool = False,
    max_alive_age_sec: float = 2.5,
) -> dict[str, Any] | None:
    """Read newest live frame from zero-copy mmap SHM (preferred) or file fallback."""
    explicit_file = path is not None or bool(
        os.environ.get("CHROMANCE_FRAME_PATH", "").strip()
        or os.environ.get("EARLY_ONE_FRAME_PATH", "").strip()
    )
    if not explicit_file:
        shm_res = _read_shm_seqlock(
            max_age_sec=max_age_sec,
            require_alive=require_alive,
            max_alive_age_sec=max_alive_age_sec,
        )
        if shm_res is not None:
            (sw, sh, fw, fh, isp, pfmt, ts, seq), payload = shm_res
            if pfmt == SHM_FMT_RGB10A2:
                u32 = np.frombuffer(payload, dtype="<u4", count=sw * sh).reshape(sh, sw)
                rgb = np.empty((sh, sw, 3), dtype=np.float32)
                inv10 = np.float32(1.0 / 1023.0)
                rgb[..., 0] = (u32 & 0x3FF) * inv10
                rgb[..., 1] = ((u32 >> 10) & 0x3FF) * inv10
                rgb[..., 2] = ((u32 >> 20) & 0x3FF) * inv10
            elif pfmt == SHM_FMT_RGBA16F:
                rgb = (
                    np.frombuffer(payload, dtype="<f2", count=sw * sh * 4)
                    .reshape(sh, sw, 4)[..., :3]
                    .astype(np.float32)
                )
            else:
                rgb = np.frombuffer(payload, dtype="<f4", count=sw * sh * 3).reshape(sh, sw, 3).copy()
            return {
                "sample_w": int(sw),
                "sample_h": int(sh),
                "full_w": int(fw),
                "full_h": int(fh),
                "input_space": int(isp),
                "input_space_name": INPUT_SPACE_NAMES.get(int(isp), "sRGB"),
                "pixel_format": int(pfmt),
                "timestamp": float(ts),
                "seq": int(seq),
                "rgb": rgb,
            }

    if not explicit_file and require_alive:
        # When live-mode requires an active Resolve node, do NOT fall back to stale disk files!
        return None

    candidates: list[Path] = []
    if path is not None:
        candidates.append(Path(path))
    else:
        candidates.append(get_live_frame_path())
        if not explicit_file:
            candidates.append(MIRROR_FRAME_PATH)

    best_raw: bytes | None = None
    best_hdr: tuple[Any, ...] | None = None
    best_ts = -1.0

    for cand in candidates:
        if not cand.is_file():
            continue
        try:
            raw = cand.read_bytes()
        except OSError:
            continue
        if len(raw) < HEADER_SIZE:
            continue
        hdr = struct.unpack_from(HEADER_FMT, raw, 0)
        magic, ver, sw, sh, fw, fh, isp, _res, ts = hdr
        expected = HEADER_SIZE + sw * sh * 3 * 4
        if magic not in (b"CHFR", b"EOFR") or ver != 1 or sw == 0 or sh == 0 or len(raw) < expected:
            continue
        if ts > best_ts:
            best_ts = ts
            best_raw = raw
            best_hdr = hdr

    if best_raw is None or best_hdr is None:
        return None
    if max_age_sec is not None and (time.time() - float(best_ts)) > float(max_age_sec):
        return None

    _, _, sw, sh, fw, fh, isp, _, ts = best_hdr
    rgb = np.frombuffer(
        best_raw, dtype="<f4", count=sw * sh * 3, offset=HEADER_SIZE
    ).reshape(sh, sw, 3).copy()
    return {
        "sample_w": int(sw),
        "sample_h": int(sh),
        "full_w": int(fw),
        "full_h": int(fh),
        "input_space": int(isp),
        "input_space_name": INPUT_SPACE_NAMES.get(int(isp), "sRGB"),
        "timestamp": float(ts),
        "seq": 0,
        "rgb": rgb,
    }


def read_live_frame_gpu_packet(
    path: Path | None = None,
    *,
    max_age_sec: float | None = None,
    require_alive: bool = False,
    max_alive_age_sec: float = 2.5,
) -> tuple[int, float, bytes] | None:
    """Atomically read `(seq, ts, gpu_packet_bytes)` in a single seqlock transaction."""
    explicit_file = path is not None or bool(
        os.environ.get("CHROMANCE_FRAME_PATH", "").strip()
        or os.environ.get("EARLY_ONE_FRAME_PATH", "").strip()
    )
    if not explicit_file:
        shm_res = _read_shm_seqlock(
            max_age_sec=max_age_sec,
            require_alive=require_alive,
            max_alive_age_sec=max_alive_age_sec,
        )
        if shm_res is not None:
            (sw, sh, fw, fh, isp, pfmt, ts, seq), payload = shm_res
            hdr = struct.pack(GPU_PACKET_HDR_FMT, sw, sh, fw, fh, isp, pfmt, ts)
            return int(seq), float(ts), hdr + payload
        if require_alive:
            return None

    frame = read_live_frame_raw(
        path=path,
        max_age_sec=max_age_sec,
        require_alive=require_alive,
        max_alive_age_sec=max_alive_age_sec,
    )
    if frame is None:
        return None
    rgb_c = np.ascontiguousarray(frame["rgb"], dtype="<f4")
    hdr = struct.pack(
        GPU_PACKET_HDR_FMT,
        frame["sample_w"],
        frame["sample_h"],
        frame["full_w"],
        frame["full_h"],
        frame["input_space"],
        SHM_FMT_RGB32F,
        frame["timestamp"],
    )
    return int(frame.get("seq", 0)), float(frame["timestamp"]), hdr + rgb_c.tobytes()


def read_live_frame_gpu_binary(
    path: Path | None = None,
    *,
    max_age_sec: float | None = None,
    require_alive: bool = False,
    max_alive_age_sec: float = 2.5,
) -> bytes | None:
    """Zero-math sub-millisecond GPU binary packet for the WebGL2 (ANGLE-Metal) shader."""
    res = read_live_frame_gpu_packet(
        path=path,
        max_age_sec=max_age_sec,
        require_alive=require_alive,
        max_alive_age_sec=max_alive_age_sec,
    )
    return None if res is None else res[2]


def diagnose_live_frame(
    *,
    rgb_raw: np.ndarray,
    input_space: int,
    stats: dict[str, float],
    skin_pct: float,
    skin_protect: float = 0.0,
    output_space: int = -1,
    lang: str = "tr",
) -> list[dict[str, Any]]:
    """Automatically detect scene anomalies and actionable grading suggestions (bilingual EN/TR)."""
    en = str(lang or "tr").lower().startswith("en")
    findings: list[dict[str, Any]] = []

    p5 = float(np.percentile(rgb_raw, 5))
    p95 = float(np.percentile(rgb_raw, 95))
    p95_y = float(stats.get("p95_y", 0.0))
    max_y = float(stats.get("max_y", 0.0))

    # Reverse Color-Space Mismatch Detector: Rec.709 / SDR frame mistakenly decoded as DWG/DI or ACEScct Log!
    space_mismatch = False
    if input_space in UNBOUNDED_WIDE_GAMUT_SPACES and p95 > 0.60 and p95_y > 2.2 and (
        stats["srgb_oog_pct"] > 12.0 or max_y > 12.0
    ):
        space_mismatch = True
        sp_lbl = "DaVinci Wide Gamut / Int." if input_space == 3 else "ACEScct"
        findings.append({
            "severity": "WARN",
            "code": "SPACE_MISMATCH_SUSPECTED",
            "title": (
                "Color Space Mismatch (Frame Looks Rec.709 / SDR)"
                if en else "Renk Uzayı Uyumsuzluğu (Kare Rec.709/SDR Görünüyor)"
            ),
            "detail": (
                f"Incoming pixels (p95={p95:.2f}) decoded as {sp_lbl} Log spike luminance to Y={max_y:.1f} "
                f"and push {stats['srgb_oog_pct']:.1f}% outside sRGB chromaticity. Unless DaVinci YRGB Color Managed "
                "or a CST→DWG node is active, switch Input Color Space to Rec.709 (Gamma 2.4)."
                if en else
                f"Gelen pikseller (p95={p95:.2f}) {sp_lbl} Log olarak çözülünce parlaklık Y={max_y:.1f}'ye ve "
                f"sRGB kromatisite dışına (%{stats['srgb_oog_pct']:.1f}) taşıyor. Resolve Proje Ayarları'nda "
                "DaVinci YRGB Color Managed / CST→DWG açık değilse çalışma uzayını Rec.709 (Gamma 2.4) seçin."
            ),
            "fix": {
                "input_space": "rec709",
                "label": "Switch to Rec.709 (Gamma 2.4)" if en else "Rec.709 (Gamma 2.4)'e Geç",
            },
        })

    if input_space in (0, 1) and p5 > 0.05 and p95 < 0.72 and stats["mean_gamma"] < 1.04:
        findings.append({
            "severity": "WARN",
            "code": "FLAT_LOG_SUSPECTED",
            "title": "Low Contrast / Possible Log Footage" if en else "Düşük Kontrast / Olası Log Görüntü",
            "detail": (
                f"Code-value range [{p5:.2f}–{p95:.2f}] looks flat. "
                "If working in DaVinci Intermediate / Log, switch Working Color Space to 'DaVinci Wide Gamut / Int.'."
                if en else
                f"Kare aralığı [{p5:.2f}–{p95:.2f}] dar görünüyor. "
                "Eğer DaVinci Intermediate / Log akışındaysan Working Color Space'i 'DaVinci Wide Gamut / Int.' yap."
            ),
            "fix": {
                "input_space": "dwg",
                "label": "Switch to DWG / Intermediate" if en else "DWG / Intermediate'e Geç",
            },
        })

    if not space_mismatch and (stats["high_hk_pct"] >= 5.0 or stats["max_gamma"] >= 1.25):
        findings.append({
            "severity": "WARN",
            "code": "HIGH_HK_HOTSPOTS",
            "title": (
                f"High HK Brightness Illusion ({stats['high_hk_pct']:.1f}%)"
                if en else f"Yüksek HK Parlaklık Yanılsaması ({stats['high_hk_pct']:.1f}%)"
            ),
            "detail": (
                f"Peak Γ_obj = {stats['max_gamma']:.3f} (dominant hue {stats['dominant_hue_deg']:.0f}°). "
                "These saturated regions look noticeably brighter than their physical luminance; "
                "CIE L* Exact (100%) compensation is recommended."
                if en else
                f"Pik Γ_obj = {stats['max_gamma']:.3f} (baskın ton {stats['dominant_hue_deg']:.0f}°). "
                "Bu doygun alanlar fiziksel luminansından belirgin şekilde parlak algılanır; "
                "CIE L* Exact (%100) telafi önerilir."
            ),
            "fix": {
                "mode": "object_lstar",
                "strength": 1.0,
                "label": "Apply CIE L* 100%" if en else "CIE L* %100 Uygula",
            },
        })

    if not space_mismatch and stats["srgb_oog_pct"] >= 0.5:
        if input_space in UNBOUNDED_WIDE_GAMUT_SPACES:
            findings.append({
                "severity": "INFO",
                "code": "WIDE_GAMUT_COVERAGE",
                "title": (
                    f"Wide-Gamut Colors (Outside sRGB: {stats['srgb_oog_pct']:.1f}%)"
                    if en else f"Geniş Gamut Renkler (sRGB Dışı: {stats['srgb_oog_pct']:.1f}%)"
                ),
                "detail": (
                    f"Frame contains genuine wide-gamut colors outside sRGB (outside P3: {stats['p3_oog_pct']:.1f}%). "
                    "In DWG/ACEScct pipelines sRGB clipping is bypassed to preserve cinema data; the monitor previews via Filmic DRT."
                    if en else
                    f"Karede sRGB üçgeni dışında (P3 dışı: {stats['p3_oog_pct']:.1f}%) gerçek geniş-gamut renkler var. "
                    "DWG/ACEScct akışında sinema verisini korumak için sRGB kırpması atlanır; monitör Filmic DRT ile izler."
                ),
                "fix": None,
            })
        else:
            findings.append({
                "severity": "WARN",
                "code": "VIDEO_OOG",
                "title": (
                    f"Out-of-sRGB-Gamut Pixels ({stats['srgb_oog_pct']:.1f}%)"
                    if en else f"sRGB Gamut Dışı Pikseller ({stats['srgb_oog_pct']:.1f}%)"
                ),
                "detail": (
                    f"Frame exceeds sRGB gamut (P3 OOG: {stats['p3_oog_pct']:.1f}%). "
                    "Constant-Y radial gamut compression recovers these regions without hue shift."
                    if en else
                    f"Karede sRGB dışı (P3 OOG: {stats['p3_oog_pct']:.1f}%) taşan bölgeler var. "
                    "Sabit-Y radyal gamut sıkıştırma ile renk tonu bozulmadan toparlanabilir."
                ),
                "fix": {
                    "gamut": "chroma_compress",
                    "label": "Enable Radial Gamut Compress" if en else "Radial Gamut Compress Aç",
                },
            })

    if not space_mismatch and input_space >= 2 and output_space < 0:
        sp_lbl = INPUT_SPACE_NAMES.get(input_space, "Wide Gamut" if en else "Geniş Gamut")
        findings.append({
            "severity": "INFO",
            "code": "CST_SAME_SPACE_PASSTHROUGH",
            "title": (
                f"Output = Same as Input ({sp_lbl} → Pure HK)"
                if en else f"Çıkış = Girişle Aynı ({sp_lbl} → Saf HK)"
            ),
            "detail": (
                "Resolve is currently applying pure HK luminance compensation and outputting the same color space. "
                "Select Rec.709 as Output Space to also apply a 1:1 CST + Filmic DRT inside Resolve."
                if en else
                "Resolve şu an yalnızca HK parlaklık telafisi uygulayıp aynı renk uzayında çıkış veriyor. "
                "Resolve'da da 1:1 renk uzayı dönüşümü (CST + Filmic DRT) görmek için Çıkış Uzayı'nı Rec.709 seçebilirsin."
            ),
            "fix": {
                "output_space": "rec709",
                "drt_enable": True,
                "label": "Output: Rec.709 + DRT" if en else "Çıkış: Rec.709 + DRT Uygula",
            },
        })

    if skin_pct >= 8.0 and skin_protect < 0.05:
        findings.append({
            "severity": "INFO",
            "code": "SKIN_TONES_DETECTED",
            "title": (
                f"Skin-Tone Density Detected (~{skin_pct:.0f}%)"
                if en else f"Cilt Tonu Yoğunluğu Algılandı (~{skin_pct:.0f}%)"
            ),
            "detail": (
                "Natural skin-tone hues (CIE u'v' +33.5°) are prominent in this frame. "
                "Enable Skin-Tone Protection (60–80%) to preserve natural facial luminance."
                if en else
                "Sahnede doğal ten tonu bölgesi (CIE u'v' +33.5°) belirgin. "
                "Yüz parlaklığını doğal korumak için Skin-Tone Protection (%60–80) açabilirsin."
            ),
            "fix": {
                "skin_protect": 0.70,
                "label": "Skin Protection 70%" if en else "Skin Protection %70",
            },
        })

    if not findings:
        findings.append({
            "severity": "PASS",
            "code": "SCENE_BALANCED",
            "title": (
                "Scene Balanced — No Critical HK/Gamut Anomalies"
                if en else "Sahne Dengeli — Kritik HK/Gamut Anomalisi Yok"
            ),
            "detail": (
                f"Mean Γ_obj = {stats['mean_gamma']:.3f}, Peak = {stats['max_gamma']:.3f}, "
                f"sRGB OOG = {stats['srgb_oog_pct']:.1f}%."
                if en else
                f"Ortalama Γ_obj = {stats['mean_gamma']:.3f}, Pik = {stats['max_gamma']:.3f}, "
                f"sRGB OOG = {stats['srgb_oog_pct']:.1f}%."
            ),
            "fix": None,
        })

    return findings


def analyze_live_video_frame(
    *,
    L_a: float = 100.0,
    method: str = "VCC",
    skin_protect: float = 0.0,
    strength: float = 1.0,
    mode: str = "object_lstar",
    gamut_compress: bool = False,
    input_space_override: int | None = None,
    output_space: int = -1,
    include_b64: bool = False,
    path: Path | None = None,
    max_age_sec: float | None = None,
    require_alive: bool = False,
    max_alive_age_sec: float = 2.5,
    lang: str = "tr",
) -> dict[str, Any]:
    """Analyze the active Resolve/Nuke video frame (runs decoupled at ~8 Hz)."""
    frame = read_live_frame_raw(
        path=path,
        max_age_sec=max_age_sec,
        require_alive=require_alive,
        max_alive_age_sec=max_alive_age_sec,
    )
    if frame is None:
        return {"available": False}

    rgb_full = frame["rgb"]
    # Subsample 960x540 -> 160x90 (14,400 pixels) for fast ~5ms decoupled 8Hz analytics
    if rgb_full.shape[1] >= 960:
        stride = 6
    elif rgb_full.shape[1] >= 512:
        stride = 4
    elif rgb_full.shape[1] >= 256:
        stride = 2
    else:
        stride = 1
    rgb_raw = rgb_full[::stride, ::stride, :]
    isp = int(input_space_override) if (input_space_override is not None and 0 <= int(input_space_override) <= 6) else int(frame["input_space"])
    isp_name = INPUT_SPACE_NAMES.get(isp, "sRGB")
    xyz = _decode_input_space_to_xyz(rgb_raw, isp)
    Y = xyz[..., 1]
    denom = xyz[..., 0] + 15.0 * Y + 3.0 * xyz[..., 2]
    valid = np.isfinite(Y) & (Y > 1e-6) & (denom > 1e-6)

    viewing = BRIGHT_DISPLAY_100.with_overrides(L_a=float(L_a), method=method)  # type: ignore[arg-type]
    safe_xyz = np.where(valid[..., None], xyz, np.array([0.9504559, 1.0, 1.0890578]))
    nay = evaluate_nayatani_1997(safe_xyz, viewing)
    gamma_obj = np.where(valid, nay.gamma_obj, 1.0)
    uv = np.where(valid[..., None], nay.uv_prime, D65_UV_PRIME)
    xy = xyz_to_xy(safe_xyz)
    oklab = xyz_to_oklab(np.clip(xyz, -0.5, 50.0))

    lin_srgb = np.einsum("ij,...j->...i", MATRIX_XYZ_TO_SRGB, xyz)
    lin_p3 = np.einsum("ij,...j->...i", MATRIX_XYZ_TO_P3, xyz)
    lin_2020 = np.einsum("ij,...j->...i", MATRIX_XYZ_TO_REC2020, xyz)

    # Separate true Chromaticity OOG from HDR Dynamic Range (Y > 1.0) in scene-referred spaces!
    if isp in SCENE_REFERRED_SPACES:
        srgb_oog = valid & (np.min(lin_srgb, axis=-1) < -1e-4)
        p3_oog = valid & (np.min(lin_p3, axis=-1) < -1e-4)
        r2020_oog = valid & (np.min(lin_2020, axis=-1) < -1e-4)
        hdr_over1_pct = float(np.mean(valid & (Y > 1.0001)) * 100.0)
    else:
        srgb_oog = (np.min(lin_srgb, axis=-1) < -1e-4) | (np.max(lin_srgb, axis=-1) > 1.0 + 1e-4)
        p3_oog = (np.min(lin_p3, axis=-1) < -1e-4) | (np.max(lin_p3, axis=-1) > 1.0 + 1e-4)
        r2020_oog = (np.min(lin_2020, axis=-1) < -1e-4) | (np.max(lin_2020, axis=-1) > 1.0 + 1e-4)
        hdr_over1_pct = 0.0

    dtheta = (nay.theta_rad - 0.585 + np.pi) % (2.0 * np.pi) - np.pi
    skin_mask = valid & (np.abs(dtheta) < 0.25) & (nay.s_uv > 0.15) & (nay.s_uv < 0.72) & (Y > 0.03)
    skin_pct = float(np.mean(skin_mask) * 100.0)

    # Use C^1 Filmic Luminance DRT for CIE cloud preview dots in scene-referred spaces
    if isp in SCENE_REFERRED_SPACES:
        yc_pos = np.maximum(Y, 0.0)
        y_disp = np.where(yc_pos <= 0.18, yc_pos, 0.18 + (0.82 * (yc_pos - 0.18)) / ((yc_pos - 0.18) + 0.82))
        tm_scale = np.where(yc_pos > 1e-6, y_disp / np.maximum(yc_pos, 1e-6), 0.0)
        disp_lin = np.clip(lin_srgb * tm_scale[..., None], 0.0, 1.0)
    else:
        disp_lin = np.clip(lin_srgb, 0.0, 1.0)
    disp_srgb = np.clip(srgb_oetf(disp_lin), 0.0, 1.0)
    rgb8 = np.rint(disp_srgb * 255.0).astype(np.uint8)

    v_gamma = gamma_obj[valid] if np.any(valid) else np.array([1.0])
    v_y = Y[valid] if np.any(valid) else np.array([0.0])
    v_lstar = y_to_lstar(np.maximum(v_y, 0.0))

    # Compute real post-compensation metrics (Gamma_after & Delta L*) matching Metal/C++/WebGL2 1:1
    if np.any(valid):
        v_th = nay.theta_rad[valid]
        v_suv = nay.s_uv[valid]
        if mode == "luminous_ratio":
            g_lum = np.maximum(0.1, 0.4462 * np.power(v_gamma + 0.3086, 3.0))
            v_ycomp = v_y / g_lum
        elif mode == "legacy_linear":
            v_ycomp = v_y / v_gamma
        else:
            v_ycomp = lstar_to_y(v_lstar / v_gamma)

        eff_str = np.full_like(v_y, float(np.clip(strength, 0.0, 3.0)))
        if skin_protect > 0.0:
            dt_v = (v_th - 0.585 + np.pi) % (2.0 * np.pi) - np.pi
            w_h = np.exp(-0.5 * (dt_v / 0.250) ** 2)
            u_lo = np.clip((v_suv - 0.08) / (0.22 - 0.08), 0.0, 1.0)
            w_s_lo = u_lo * u_lo * (3.0 - 2.0 * u_lo)
            w_s_hi = np.exp(-0.5 * (np.maximum(0.0, v_suv - 0.68) / 0.28) ** 2)
            eff_str = eff_str * (1.0 - float(np.clip(skin_protect, 0.0, 1.0)) * w_h * w_s_lo * w_s_hi)

        v_scale = np.clip(1.0 + eff_str * ((v_ycomp / np.maximum(v_y, 1e-12)) - 1.0), 0.05, 2.5)
        v_y_after = v_y * v_scale
        v_g_out = v_gamma

        eff_out_sp = int(output_space) if (0 <= int(output_space) <= 6) else isp
        if gamut_compress and eff_out_sp not in UNBOUNDED_WIDE_GAMUT_SPACES:
            if eff_out_sp == 4:
                m_to = MATRIX_P3_TO_XYZ
                out_lin = lin_p3[valid] * v_scale[:, None]
            elif eff_out_sp == 5:
                m_to = MATRIX_2020_TO_XYZ
                out_lin = lin_2020[valid] * v_scale[:, None]
            else:
                m_to = MATRIX_SRGB_TO_XYZ
                out_lin = lin_srgb[valid] * v_scale[:, None]
            lw = m_to[1]
            y_luma = lw[0] * out_lin[:, 0] + lw[1] * out_lin[:, 1] + lw[2] * out_lin[:, 2]
            g_gray = np.clip(y_luma, 0.0, 1.0)
            diff = out_lin - g_gray[:, None]
            alpha = np.ones_like(g_gray)
            for ch in range(3):
                dc = diff[:, ch]
                neg = dc < -1e-9
                pos = dc > 1e-9
                if np.any(neg):
                    alpha[neg] = np.minimum(alpha[neg], -g_gray[neg] / dc[neg])
                if np.any(pos):
                    alpha[pos] = np.minimum(alpha[pos], (1.0 - g_gray[pos]) / dc[pos])
            alpha = np.clip(alpha, 0.0, 1.0)
            comp_lin = np.clip(g_gray[:, None] + alpha[:, None] * diff, 0.0, 1.0)
            xyz_after = np.einsum("ij,...j->...i", m_to, comp_lin)
            v_y_after = xyz_after[:, 1]
            safe_after = np.where(
                (v_y_after > 1e-6)[:, None], xyz_after, np.array([0.9504559, 1.0, 1.0890578])
            )
            v_g_out = evaluate_nayatani_1997(safe_after, viewing).gamma_obj

        # 1:1 parity with C++ (early_one_kernel.hpp), Metal (early_one_metal.mm), and WebGL2 (monitor.glsl):
        # apply shadow roll-off weight w_sh to the clamped ratio AFTER computing (L*_after * Gamma_out) / L*_orig!
        u_sh = np.clip((v_y - 0.002) / (0.018 - 0.002), 0.0, 1.0)
        w_sh = u_sh * u_sh * (3.0 - 2.0 * u_sh)
        v_l_after = y_to_lstar(np.maximum(v_y_after, 0.0))
        raw_ratio = (v_l_after * v_g_out) / np.maximum(v_lstar, 1e-12)
        clamped_ratio = np.where(np.isfinite(raw_ratio), np.clip(raw_ratio, 0.25, 2.5), 1.0)
        v_gamma_after = np.where(
            (v_y > 1e-5) & (v_lstar > 1e-5),
            1.0 + w_sh * (clamped_ratio - 1.0),
            1.0,
        )
        v_delta_lstar = v_l_after - v_lstar
        v_gamma_orig_vis = 1.0 + w_sh * (v_gamma - 1.0)
    else:
        v_gamma_after = np.array([1.0])
        v_delta_lstar = np.array([0.0])
        v_gamma_orig_vis = np.array([1.0])

    a_v = oklab[..., 1][valid]
    b_v = oklab[..., 2][valid]
    c_v = np.hypot(a_v, b_v)
    if c_v.size > 0 and float(np.sum(c_v)) > 1e-6:
        dom_hue = float((np.degrees(np.arctan2(np.sum(b_v), np.sum(a_v))) + 360.0) % 360.0)
    else:
        dom_hue = 0.0

    hist_counts, hist_edges = np.histogram(v_gamma, bins=28, range=(0.92, 1.48))
    hist_norm = (hist_counts / max(1, int(hist_counts.max()))).round(3).tolist()

    flat_valid = valid.reshape(-1)
    idxs = np.flatnonzero(flat_valid)
    if idxs.size > 2200:
        idxs = idxs[:: max(1, idxs.size // 2200)]

    uv_f = uv.reshape(-1, 2)[idxs]
    xy_f = xy.reshape(-1, 2)[idxs]
    ab_f = oklab.reshape(-1, 3)[idxs, 1:3]
    rgb8_f = rgb8.reshape(-1, 3)[idxs]
    g_f = gamma_obj.reshape(-1)[idxs]

    cloud = {
        "count": int(idxs.size),
        "uv": np.round(uv_f, 4).tolist(),
        "xy": np.round(xy_f, 4).tolist(),
        "ab": np.round(ab_f, 4).tolist(),
        "rgb8": rgb8_f.tolist(),
        "gamma": np.round(g_f, 3).tolist(),
    }

    stats = {
        "mean_gamma": round(float(np.mean(v_gamma)), 4),
        "p95_gamma": round(float(np.percentile(v_gamma, 95)), 4),
        "max_gamma": round(float(np.max(v_gamma)), 4),
        "min_gamma": round(float(np.min(v_gamma)), 4),
        "mean_gamma_after": round(float(np.mean(v_gamma_after)), 4),
        "max_gamma_after": round(float(np.max(v_gamma_after)), 4),
        "mean_delta_lstar": round(float(np.mean(v_delta_lstar)), 2),
        "balanced_before_pct": round(float(np.mean(np.abs(v_gamma_orig_vis - 1.0) <= 0.02) * 100.0), 1),
        "balanced_after_pct": round(float(np.mean(np.abs(v_gamma_after - 1.0) <= 0.02) * 100.0), 1),
        "high_hk_pct": round(float(np.mean(v_gamma > 1.20) * 100.0), 1),
        "skin_pct": round(skin_pct, 1),
        "mean_y": round(float(np.mean(v_y)), 4),
        "p95_y": round(float(np.percentile(v_y, 95)), 4),
        "max_y": round(float(np.max(v_y)), 4),
        "hdr_over1_pct": round(hdr_over1_pct, 1),
        "mean_lstar": round(float(np.mean(v_lstar)), 1),
        "srgb_oog_pct": round(float(np.mean(srgb_oog) * 100.0), 1),
        "p3_oog_pct": round(float(np.mean(p3_oog) * 100.0), 1),
        "rec2020_oog_pct": round(float(np.mean(r2020_oog) * 100.0), 1),
        "dominant_hue_deg": round(dom_hue, 1),
    }

    diagnostics = diagnose_live_frame(
        rgb_raw=rgb_raw,
        input_space=isp,
        stats=stats,
        skin_pct=skin_pct,
        skin_protect=skin_protect,
        output_space=int(output_space),
        lang=lang,
    )

    age_sec = max(0.0, time.time() - frame["timestamp"])
    result: dict[str, Any] = {
        "available": True,
        "timestamp": frame["timestamp"],
        "age_sec": round(age_sec, 1),
        "sample_w": frame["sample_w"],
        "sample_h": frame["sample_h"],
        "full_w": frame["full_w"],
        "full_h": frame["full_h"],
        "input_space": isp,
        "input_space_name": isp_name,
        "stats": stats,
        "gamma_histogram": {
            "counts": hist_norm,
            "min": float(hist_edges[0]),
            "max": float(hist_edges[-1]),
        },
        "diagnostics": diagnostics,
        "cloud": cloud,
    }
    if include_b64:
        lin_srgb_f32 = np.ascontiguousarray(lin_srgb, dtype="<f4")
        result["lin_srgb_f32_b64"] = base64.b64encode(lin_srgb_f32.tobytes()).decode("ascii")
    return result


def read_live_frame_linear_srgb_binary(path: Path | None = None) -> tuple[bytes, dict[str, Any]] | None:
    """Backwards-compatible linear sRGB binary helper."""
    frame = read_live_frame_raw(path=path)
    if frame is None:
        return None
    xyz = _decode_input_space_to_xyz(frame["rgb"], frame["input_space"])
    lin_srgb = np.einsum("ij,...j->...i", MATRIX_XYZ_TO_SRGB, xyz).astype("<f4", copy=False)
    lin_c = np.ascontiguousarray(lin_srgb, dtype="<f4")
    hdr = struct.pack(
        "<IIIIid",
        frame["sample_w"],
        frame["sample_h"],
        frame["full_w"],
        frame["full_h"],
        frame["input_space"],
        frame["timestamp"],
    )
    return hdr + lin_c.tobytes(), frame
