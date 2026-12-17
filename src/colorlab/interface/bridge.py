"""Lock-Free RAM SHM + Atomic JSON Two-Way Live Bridge between Chromance.app and Chromance.ofx.

1. Outbound Fast Path (Chromance Studio -> Chromance.ofx):
   Writes all 15 active HK parameters into a 128-byte lock-free seqlock POSIX RAM
   shared-memory control block (``/tmp/chromance_ctrl_v1.shm``, overridable via
   ``$CHROMANCE_CTRL_SHM_PATH``) with strict monotonic ``param_seq`` + ``studio_pid``
   + ``studio_alive_ms`` (~0.02 ms, zero SSD I/O, zero out-of-order races).
   Also mirrors human-readable JSON atomically to ``~/.chromance/live_params.json``
   and ``/tmp/chromance_live_params.json`` for diagnostics & legacy fallback.

2. Inbound (Chromance.ofx -> Chromance Studio):
   Reads the live render heartbeat written by ``Chromance.ofx``
   (``~/.chromance/ofx_heartbeat.json`` or ``/tmp/chromance_ofx_heartbeat.json``)
   passing through every v3.10 field including ``applied_bridge_seq``,
   ``last_host_edit_at``, ``timeline_fps``, ``view_mode``, ``fc_mode``,
   ``split_angle``, ``show_legend``, and ``bypass``.
"""

from __future__ import annotations

import json
import mmap
import os
from pathlib import Path
import struct
import threading
import time
from typing import Any

MIRROR_PARAMS_PATH = Path("/tmp/chromance_live_params.json")
MIRROR_HEARTBEAT_PATH = Path("/tmp/chromance_ofx_heartbeat.json")
DEFAULT_CTRL_SHM_PATH = Path("/tmp/chromance_ctrl_v1.shm")
DEFAULT_HB_SHM_PATH = Path("/tmp/chromance_hb_v1.shm")

# 128-byte naturally aligned RAM Control Block (matches C++ struct ShmControlBlock 1:1)
#   0..4   magic = b"CHCT"
#   4..8   version = 2
#   8..16  seq (seqlock: odd = writing, even = committed; param_seq = seq // 2)
#  16..24  studio_alive_ms (epoch ms)
#  24..32  updated_at (float64 epoch sec)
#  32..36  studio_pid (uint32)
#  36..56  5 x float32: la, strength, skin_protect, split_pos, split_angle
#  56..104 12 x int32:  input_space, method, mode, gamut_compress, view_mode,
#                       fc_mode, split_enable, show_legend, bypass, overlay_sync,
#                       output_space, drt_enable
# 104..128 24 bytes reserved (zeros)
CTRL_SHM_MAGIC = b"CHCT"
CTRL_SHM_VERSION = 2
CTRL_SHM_FMT = "<4sIQQdIfffffiiiiiiiiiiii24s"
CTRL_SHM_SIZE = struct.calcsize(CTRL_SHM_FMT)
assert CTRL_SHM_SIZE == 128

# 128-byte naturally aligned RAM Heartbeat Block (matches C++ struct ShmHeartbeatBlock 1:1)
HB_SHM_MAGIC = b"CHHB"
HB_SHM_VERSION = 1
HB_SHM_FMT = "<4sIQddQdfffffffiiiiiiiiII12s"
HB_SHM_SIZE = struct.calcsize(HB_SHM_FMT)
assert HB_SHM_SIZE == 128

_BRIDGE_WRITE_LOCK = threading.Lock()
_CTRL_MMAP_LOCK = threading.Lock()
_CTRL_MMAP_CACHE: tuple[str, int, mmap.mmap] | None = None
_HB_MMAP_LOCK = threading.Lock()
_HB_MMAP_CACHE: tuple[str, int, mmap.mmap] | None = None

_ASYNC_JSON_LOCK = threading.Lock()
_ASYNC_JSON_WRITE_LOCK = threading.Lock()
_ASYNC_JSON_GEN = 0
_ASYNC_JSON_PENDING: tuple[int, Path, str] | None = None
_ASYNC_JSON_THREAD_RUNNING = False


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

_SPACE_STR_TO_INT = {
    "host": -1,
    "same": -1,
    "srgb": 0,
    "rec709": 1,
    "linear": 2,
    "dwg": 3,
    "p3": 4,
    "rec2020": 5,
    "acescct": 6,
}
_INT_TO_SPACE_STR = {
    0: "srgb",
    1: "rec709",
    2: "linear",
    3: "dwg",
    4: "p3",
    5: "rec2020",
    6: "acescct",
}
_METHOD_STR_TO_INT = {"VCC": 0, "VAC": 1}
_MODE_STR_TO_INT = {"object_lstar": 0, "luminous_ratio": 1, "legacy_linear": 2}
_INT_TO_MODE_STR = {0: "object_lstar", 1: "luminous_ratio", 2: "legacy_linear"}


def _env_override(*names: str) -> str:
    for name in names:
        val = os.environ.get(name, "").strip()
        if val:
            return val
    return ""


def get_ctrl_shm_path() -> Path:
    """Resolve the POSIX RAM shared-memory control block path."""
    override = _env_override("CHROMANCE_CTRL_SHM_PATH")
    if override:
        return Path(override)
    return DEFAULT_CTRL_SHM_PATH


def get_hb_shm_path() -> Path:
    """Resolve the POSIX RAM shared-memory heartbeat block path."""
    override = _env_override("CHROMANCE_HB_SHM_PATH")
    if override:
        return Path(override)
    return DEFAULT_HB_SHM_PATH


def get_bridge_path() -> Path:
    """Resolve the primary outbound OpenFX live bridge JSON file path."""
    override = _env_override("CHROMANCE_BRIDGE_PATH", "EARLY_ONE_BRIDGE_PATH")
    if override:
        return Path(override)
    return Path.home() / ".chromance" / "live_params.json"


def get_heartbeat_path() -> Path:
    """Resolve the primary inbound OpenFX heartbeat JSON file path."""
    override = _env_override("CHROMANCE_HEARTBEAT_PATH", "EARLY_ONE_HEARTBEAT_PATH")
    if override:
        return Path(override)
    return Path.home() / ".chromance" / "ofx_heartbeat.json"


def _map_ctrl_shm(path: Path) -> mmap.mmap | None:
    """Open and mmap the 128-byte RAM control block (inode-safe, fd-leak-free & thread-safe)."""
    global _CTRL_MMAP_CACHE
    path_str = str(path)
    with _CTRL_MMAP_LOCK:
        try:
            st = os.stat(path_str) if os.path.exists(path_str) else None
        except OSError:
            st = None
        if _CTRL_MMAP_CACHE is not None:
            c_path, c_ino, c_mm = _CTRL_MMAP_CACHE
            if c_path == path_str and st is not None and st.st_ino == c_ino and st.st_size >= CTRL_SHM_SIZE:
                return c_mm
            # Drop cache reference without calling .close() so concurrent threads holding c_mm stay safe
            _CTRL_MMAP_CACHE = None

        fd = -1
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            fd = os.open(path_str, os.O_CREAT | os.O_RDWR, 0o600)
            try:
                os.fchmod(fd, 0o600)
            except OSError:
                pass
            st_fd = os.fstat(fd)
            if st_fd.st_size < CTRL_SHM_SIZE:
                os.ftruncate(fd, CTRL_SHM_SIZE)
                st_fd = os.fstat(fd)
            mm = mmap.mmap(fd, CTRL_SHM_SIZE, access=mmap.ACCESS_WRITE)
            _CTRL_MMAP_CACHE = (path_str, int(st_fd.st_ino), mm)
            return mm
        except OSError:
            return None
        finally:
            if fd >= 0:
                try:
                    os.close(fd)
                except OSError:
                    pass


def _write_ctrl_shm_locked(
    *,
    path: Path,
    updated_at: float,
    la: float,
    strength: float,
    skin_protect: float,
    split_pos: float,
    split_angle: float,
    input_space_code: int,
    output_space_code: int,
    drt_enable: bool,
    method_code: int,
    mode_code: int,
    gamut_compress: bool,
    view_mode: int,
    fc_mode: int,
    split_enable: bool,
    show_legend: bool,
    bypass: bool,
    overlay_sync: bool,
) -> int:
    """Write parameters into the 128-byte seqlock RAM control block; returns monotonic param_seq."""
    mm = _map_ctrl_shm(path)
    if mm is None:
        return 0
    try:
        cur_magic = bytes(mm[0:4])
        if cur_magic == CTRL_SHM_MAGIC:
            cur_seq = struct.unpack_from("<Q", mm, 8)[0]
        else:
            cur_seq = 0
        if cur_seq & 1:
            cur_seq += 1
        odd_seq = cur_seq + 1
        even_seq = cur_seq + 2
        alive_ms = int(time.time() * 1000.0)
        pid = int(os.getpid())

        # 1. Begin seqlock write (odd seq)
        struct.pack_into("<4sIQ", mm, 0, CTRL_SHM_MAGIC, CTRL_SHM_VERSION, odd_seq)
        # 2. Write payload (offsets 16..128)
        struct.pack_into(
            "<QdIfffffiiiiiiiiiiii24s",
            mm,
            16,
            alive_ms,
            float(updated_at),
            pid,
            float(la),
            float(strength),
            float(skin_protect),
            float(split_pos),
            float(split_angle),
            int(input_space_code),
            int(method_code),
            int(mode_code),
            1 if gamut_compress else 0,
            int(view_mode),
            int(fc_mode),
            1 if split_enable else 0,
            1 if show_legend else 0,
            1 if bypass else 0,
            1 if overlay_sync else 0,
            int(output_space_code),
            1 if drt_enable else 0,
            b"\x00" * 24,
        )
        # 3. Commit seqlock write (even seq)
        struct.pack_into("<Q", mm, 8, even_seq)
        return int(even_seq // 2)
    except (OSError, struct.error, ValueError):
        return 0


def pulse_studio_alive(path: Path | None = None) -> bool:
    """Refresh studio_alive_ms & studio_pid in RAM control block without bumping param_seq."""
    target = Path(path) if path is not None else get_ctrl_shm_path()
    with _BRIDGE_WRITE_LOCK:
        mm = _map_ctrl_shm(target)
        if mm is None:
            return False
        try:
            if bytes(mm[0:4]) != CTRL_SHM_MAGIC:
                return False
            alive_ms = int(time.time() * 1000.0)
            struct.pack_into("<Q", mm, 16, alive_ms)
            struct.pack_into("<I", mm, 32, int(os.getpid()))
            return True
        except (OSError, struct.error, ValueError):
            return False


def mark_studio_offline(path: Path | None = None) -> None:
    """Zero studio_alive_ms & studio_pid so Resolve immediately returns to standalone mode on quit."""
    target = Path(path) if path is not None else get_ctrl_shm_path()
    with _BRIDGE_WRITE_LOCK:
        mm = _map_ctrl_shm(target)
        if mm is None:
            return
        try:
            if bytes(mm[0:4]) == CTRL_SHM_MAGIC:
                struct.pack_into("<Q", mm, 16, 0)
                struct.pack_into("<I", mm, 32, 0)
        except (OSError, struct.error, ValueError):
            pass


def _atomic_write_json(target: Path, text: str) -> bool:
    tmp_path = target.with_name(f".{target.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp_path.write_text(text, encoding="utf-8")
        os.replace(tmp_path, target)
        return True
    except OSError:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except OSError:
            pass
        return False


def _schedule_async_json_mirror(primary: Path, text: str) -> None:
    """Coalesced off-thread JSON diagnostic mirror (keeps /api/bridge-push < 0.3ms, zero SSD stall!)."""
    global _ASYNC_JSON_PENDING, _ASYNC_JSON_THREAD_RUNNING

    def _worker() -> None:
        global _ASYNC_JSON_PENDING, _ASYNC_JSON_THREAD_RUNNING
        while True:
            time.sleep(0.18)
            with _ASYNC_JSON_LOCK:
                job = _ASYNC_JSON_PENDING
                _ASYNC_JSON_PENDING = None
                if job is None:
                    _ASYNC_JSON_THREAD_RUNNING = False
                    return
            job_gen, tgt, body = job
            with _ASYNC_JSON_WRITE_LOCK:
                with _ASYNC_JSON_LOCK:
                    if job_gen != _ASYNC_JSON_GEN:
                        continue
                _atomic_write_json(tgt, body)
                _atomic_write_json(MIRROR_PARAMS_PATH, body)

    with _ASYNC_JSON_LOCK:
        _ASYNC_JSON_PENDING = (_ASYNC_JSON_GEN, primary, text)
        if not _ASYNC_JSON_THREAD_RUNNING:
            _ASYNC_JSON_THREAD_RUNNING = True
            threading.Thread(target=_worker, name="chromance-json-mirror", daemon=True).start()


def write_live_bridge_params(
    *,
    la: float,
    y_target: float,
    chroma_max: float,
    method: str,
    mode: str,
    gamut: str,
    strength: float = 1.0,
    skin_protect: float = 0.0,
    false_color: bool = False,
    view_mode: int | None = None,
    fc_mode: int = 0,
    split_enable: bool = False,
    split_pos: float = 0.5,
    split_angle: float = 0.0,
    show_legend: bool = True,
    bypass: bool = False,
    overlay_sync: bool = True,
    input_space: str = "host",
    output_space: str = "same",
    drt_enable: bool = True,
    path: Path | None = None,
) -> dict[str, Any]:
    """Atomically write live HK parameters to RAM SHM Control Block (0.02 ms) + async JSON mirror."""
    explicit_json_target = path is not None or bool(
        _env_override("CHROMANCE_BRIDGE_PATH", "EARLY_ONE_BRIDGE_PATH")
    )
    explicit_ctrl_target = bool(_env_override("CHROMANCE_CTRL_SHM_PATH"))
    target = Path(path) if path is not None else get_bridge_path()

    # Resolve canonical 4-way view_mode: 0=HK-Comp, 1=Original, 2=False-Color, 3=OOG Mask
    if view_mode is None:
        eff_view = 2 if bool(false_color) else 0
    else:
        eff_view = int(max(0, min(3, int(view_mode))))
    eff_fc = bool(false_color or (eff_view == 2))
    eff_fc_mode = int(max(0, min(3, int(fc_mode))))
    eff_strength = round(float(max(0.0, min(3.0, strength))), 4)
    eff_skin = round(float(max(0.0, min(1.0, skin_protect))), 4)
    eff_spos = round(float(max(0.0, min(1.0, split_pos))), 4)
    eff_sang = round(float(split_angle) % 360.0, 2)
    eff_la = round(float(max(0.5, min(5000.0, la))), 4)
    eff_gamut_compress = str(gamut) == "chroma_compress"
    space_key = str(input_space).lower().strip()
    space_code = _SPACE_STR_TO_INT.get(space_key, -1)
    out_space_key = str(output_space).lower().strip()
    out_space_code = _SPACE_STR_TO_INT.get(out_space_key, -1)
    eff_drt = bool(drt_enable)
    method_code = _METHOD_STR_TO_INT.get(str(method), 0)
    mode_code = _MODE_STR_TO_INT.get(str(mode), 0)

    with _BRIDGE_WRITE_LOCK:
        updated_at = round(time.time(), 4)
        param_seq = 0
        if (not explicit_json_target) or explicit_ctrl_target:
            param_seq = _write_ctrl_shm_locked(
                path=get_ctrl_shm_path(),
                updated_at=updated_at,
                la=eff_la,
                strength=eff_strength,
                skin_protect=eff_skin,
                split_pos=eff_spos,
                split_angle=eff_sang,
                input_space_code=space_code,
                output_space_code=out_space_code,
                drt_enable=eff_drt,
                method_code=method_code,
                mode_code=mode_code,
                gamut_compress=eff_gamut_compress,
                view_mode=eff_view,
                fc_mode=eff_fc_mode,
                split_enable=bool(split_enable),
                show_legend=bool(show_legend),
                bypass=bool(bypass),
                overlay_sync=bool(overlay_sync),
            )

        payload: dict[str, Any] = {
            "schema_version": 6,
            "source": "CHROMANCE_STUDIO",
            "param_seq": param_seq,
            "la": eff_la,
            "y_target": round(float(y_target), 5),
            "chroma_max": round(float(chroma_max), 5),
            "method": str(method),
            "mode": str(mode),
            "gamut": str(gamut),
            "gamut_compress": eff_gamut_compress,
            "strength": eff_strength,
            "skin_protect": eff_skin,
            "view_mode": eff_view,
            "false_color": eff_fc,
            "fc_mode": eff_fc_mode,
            "split_enable": bool(split_enable),
            "split_pos": eff_spos,
            "split_angle": eff_sang,
            "show_legend": bool(show_legend),
            "bypass": bool(bypass),
            "overlay_sync": bool(overlay_sync),
            "output_space": out_space_key if out_space_key in _SPACE_STR_TO_INT else "same",
            "drt_enable": eff_drt,
            "updated_at": updated_at,
        }
        if space_key in ("srgb", "rec709", "linear", "dwg", "p3", "rec2020", "acescct"):
            payload["input_space"] = space_key
        text = json.dumps(payload, indent=2, sort_keys=True) + "\n"

        primary_ok = False
        mirror_ok = False
        if explicit_json_target:
            primary_ok = _atomic_write_json(target, text)
        else:
            # Fast-path production: RAM SHM already committed in 0.02ms; flush JSON mirror off-thread!
            _schedule_async_json_mirror(target, text)
            primary_ok = True
            mirror_ok = True

    return {
        "active": bool(primary_ok or mirror_ok or param_seq > 0),
        "path": str(target if primary_ok else MIRROR_PARAMS_PATH),
        "updated_at": updated_at,
        "param_seq": param_seq,
        "payload": payload,
    }


def read_live_bridge_params(path: Path | None = None) -> dict[str, Any] | None:
    """Read the current outbound bridge JSON payload if present and valid."""
    target = Path(path) if path is not None else get_bridge_path()
    if not target.is_file():
        return None
    try:
        return json.loads(target.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _map_hb_shm_ro(path: Path) -> mmap.mmap | None:
    """Open and mmap the 128-byte RAM heartbeat block read-only (inode-safe, fd-leak-free & thread-safe)."""
    global _HB_MMAP_CACHE
    path_str = str(path)
    with _HB_MMAP_LOCK:
        try:
            st = os.stat(path_str) if os.path.exists(path_str) else None
        except OSError:
            st = None
        if st is None or st.st_size < HB_SHM_SIZE:
            _HB_MMAP_CACHE = None
            return None
        if _HB_MMAP_CACHE is not None:
            c_path, c_ino, c_mm = _HB_MMAP_CACHE
            if c_path == path_str and st.st_ino == c_ino:
                return c_mm
            _HB_MMAP_CACHE = None
        fd = -1
        try:
            fd = os.open(path_str, os.O_RDONLY)
            st_fd = os.fstat(fd)
            if st_fd.st_size < HB_SHM_SIZE:
                return None
            mm = mmap.mmap(fd, HB_SHM_SIZE, access=mmap.ACCESS_READ)
            _HB_MMAP_CACHE = (path_str, int(st_fd.st_ino), mm)
            return mm
        except OSError:
            return None
        finally:
            if fd >= 0:
                try:
                    os.close(fd)
                except OSError:
                    pass


def _read_hb_shm(path: Path | None = None) -> dict[str, Any] | None:
    """Lock-free 0.01ms seqlock read of the 128-byte RAM SHM Heartbeat written by Chromance.ofx."""
    target = Path(path) if path is not None else get_hb_shm_path()
    mm = _map_hb_shm_ro(target)
    if mm is None:
        return None
    for _ in range(8):
        try:
            s1 = struct.unpack_from("<Q", mm, 8)[0]
            if s1 == 0 or (s1 & 1):
                continue
            raw = bytes(mm[0:HB_SHM_SIZE])
            s2 = struct.unpack_from("<Q", mm, 8)[0]
            if s1 != s2:
                continue
            vals = struct.unpack(HB_SHM_FMT, raw)
        except (OSError, struct.error, ValueError):
            return None
        magic, ver, _seq = vals[0], vals[1], vals[2]
        if magic != HB_SHM_MAGIC or ver != HB_SHM_VERSION:
            return None
        (
            last_render_at, applied_bridge_ts, applied_bridge_seq, last_host_edit_at,
            tl_fps, r_fps, la, strength, skin_protect, split_pos, split_angle,
            width, height, isp, osp, meth, mode, view_mode, fc_mode,
            flags, host_pid, ver_bytes,
        ) = vals[3:]
        if int(host_pid) > 1 and not _is_pid_alive(int(host_pid)):
            return None
        pver = ver_bytes.split(b"\x00", 1)[0].decode("ascii", errors="ignore") or "3.14.0"
        return {
            "last_render_at": float(last_render_at),
            "applied_bridge_ts": float(applied_bridge_ts),
            "applied_bridge_seq": int(applied_bridge_seq),
            "last_host_edit_at": float(last_host_edit_at),
            "timeline_fps": float(tl_fps),
            "resolve_fps": float(r_fps),
            "la": round(float(la), 2),
            "strength": round(float(strength), 3),
            "skin_protect": round(float(skin_protect), 3),
            "split_pos": round(float(split_pos), 3),
            "split_angle": round(float(split_angle), 1),
            "width": int(width),
            "height": int(height),
            "sample_w": 960,
            "sample_h": 540,
            "input_space": _INT_TO_SPACE_STR.get(int(isp), "srgb"),
            "output_space": _INT_TO_SPACE_STR.get(int(osp), "same"),
            "method": "VAC" if int(meth) == 1 else "VCC",
            "mode": _INT_TO_MODE_STR.get(int(mode), "object_lstar"),
            "view_mode": int(max(0, min(3, view_mode))),
            "fc_mode": int(max(0, min(3, fc_mode))),
            "bridge_enabled": bool(flags & (1 << 0)),
            "bridge_synced": bool(flags & (1 << 1)),
            "gamut_compress": bool(flags & (1 << 2)),
            "split_enable": bool(flags & (1 << 3)),
            "show_legend": bool(flags & (1 << 4)),
            "bypass": bool(flags & (1 << 5)),
            "drt_enable": bool(flags & (1 << 6)),
            "renderer": "Metal GPU" if (flags & (1 << 7)) else "CPU",
            "false_color": int(view_mode) == 2,
            "plugin_version": pver,
        }
    return None


def read_ofx_heartbeat(
    *,
    max_age_sec: float = 8.0,
    path: Path | None = None,
) -> dict[str, Any]:
    """Read the latest real render heartbeat written by Chromance.ofx (0.01ms RAM SHM first, JSON fallback)."""
    explicit_json_hb = path is not None or bool(
        _env_override("CHROMANCE_HEARTBEAT_PATH", "EARLY_ONE_HEARTBEAT_PATH")
    )
    now = time.time()
    best_data: dict[str, Any] | None = None
    best_ts = -1.0

    if not explicit_json_hb or bool(_env_override("CHROMANCE_HB_SHM_PATH")):
        shm_hb = _read_hb_shm()
        if shm_hb is not None and float(shm_hb.get("last_render_at", 0.0)) > 0.0:
            best_data = shm_hb
            best_ts = float(shm_hb["last_render_at"])

    shm_fresh = best_data is not None and (now - best_ts) <= float(max_age_sec)
    candidates: list[Path] = []
    if path is not None:
        candidates.append(Path(path))
    elif (not shm_fresh) or explicit_json_hb:
        candidates.append(get_heartbeat_path())
        if not _env_override("CHROMANCE_HEARTBEAT_PATH", "EARLY_ONE_HEARTBEAT_PATH"):
            candidates.append(MIRROR_HEARTBEAT_PATH)

    for cand in candidates:
        if not cand.is_file():
            continue
        try:
            data = json.loads(cand.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        ts = float(data.get("last_render_at", 0.0))
        if ts > best_ts:
            best_ts = ts
            best_data = data

    now = time.time()
    if best_data is None or best_ts <= 0.0:
        return {
            "connected": False,
            "state": "waiting",
            "age_sec": None,
            "last_render_at": 0.0,
            "renderer": None,
            "width": 0,
            "height": 0,
            "bridge_enabled": False,
            "bridge_synced": False,
        }

    age = max(0.0, now - best_ts)
    connected = age <= float(max_age_sec)
    fc_bool = bool(best_data.get("false_color", False))
    view_mode = int(best_data.get("view_mode", 2 if fc_bool else 0))
    return {
        "connected": connected,
        "state": "connected" if connected else "idle",
        "age_sec": round(age, 1),
        "last_render_at": best_ts,
        "plugin_version": str(best_data.get("plugin_version", "2.0.0")),
        "renderer": best_data.get("renderer", "OFX"),
        "width": int(best_data.get("width", 0)),
        "height": int(best_data.get("height", 0)),
        "sample_w": int(best_data.get("sample_w", 960)),
        "sample_h": int(best_data.get("sample_h", 540)),
        "timeline_fps": round(float(best_data.get("timeline_fps", 0.0)), 3),
        "resolve_fps": round(float(best_data.get("resolve_fps", 0.0)), 1),
        "bridge_enabled": bool(best_data.get("bridge_enabled", False)),
        "bridge_synced": bool(best_data.get("bridge_synced", False)),
        "input_space": best_data.get("input_space", "srgb"),
        "output_space": best_data.get("output_space", "same"),
        "drt_enable": bool(best_data.get("drt_enable", True)),
        "la": best_data.get("la"),
        "strength": best_data.get("strength"),
        "skin_protect": float(best_data.get("skin_protect", 0.0)),
        "method": best_data.get("method"),
        "mode": best_data.get("mode"),
        "gamut_compress": bool(best_data.get("gamut_compress", False)),
        "view_mode": view_mode,
        "false_color": fc_bool or (view_mode == 2),
        "fc_mode": int(best_data.get("fc_mode", 0)),
        "split_enable": bool(best_data.get("split_enable", False)),
        "split_pos": float(best_data.get("split_pos", 0.5)),
        "split_angle": float(best_data.get("split_angle", 0.0)),
        "show_legend": bool(best_data.get("show_legend", True)),
        "bypass": bool(best_data.get("bypass", False)),
        "applied_bridge_ts": float(best_data.get("applied_bridge_ts", 0.0)),
        "applied_bridge_seq": int(best_data.get("applied_bridge_seq", 0)),
        "last_host_edit_at": float(best_data.get("last_host_edit_at", 0.0)),
    }


def get_session_dir() -> Path:
    return Path.home() / ".chromance"


def get_backup_dir() -> Path:
    return get_session_dir() / "backups"


def get_saved_session_path() -> Path:
    return get_session_dir() / "last_session.json"


def save_session_and_backup(settings: dict[str, Any]) -> dict[str, Any]:
    """Save active session settings AND create a timestamped backup JSON."""
    now_str = time.strftime("%Y-%m-%d_%H-%M-%S")
    payload = {
        "schema_version": 5,
        "saved_at": round(time.time(), 3),
        "saved_label": time.strftime("%Y-%m-%d %H:%M:%S"),
        "settings": dict(settings),
    }
    text = json.dumps(payload, indent=2, sort_keys=True) + "\n"

    sess_path = get_saved_session_path()
    ok_session = _atomic_write_json(sess_path, text)

    bdir = get_backup_dir()
    bpath = bdir / f"chromance_backup_{now_str}.json"
    ok_backup = _atomic_write_json(bpath, text)
    return {
        "saved": bool(ok_session and ok_backup),
        "ok_session": ok_session,
        "ok_backup": ok_backup,
        "session_path": str(sess_path),
        "backup_path": str(bpath),
        "backup_name": bpath.name,
        "backup_dir": str(bdir),
    }


def load_saved_session() -> dict[str, Any] | None:
    """Load saved session only if user explicitly saved on previous exit."""
    sess_path = get_saved_session_path()
    if not sess_path.is_file():
        return None
    try:
        data = json.loads(sess_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("settings"), dict):
            return data
    except (OSError, json.JSONDecodeError):
        return None
    return None


def list_session_backups(limit: int = 12) -> list[dict[str, Any]]:
    """List timestamped backup files newest-first."""
    bdir = get_backup_dir()
    if not bdir.is_dir():
        return []
    dated: list[tuple[float, Path]] = []
    for p in bdir.glob("chromance_backup_*.json"):
        try:
            dated.append((p.stat().st_mtime, p))
        except OSError:
            continue
    dated.sort(key=lambda item: item[0], reverse=True)
    out: list[dict[str, Any]] = []
    for _, p in dated[:limit]:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            out.append({
                "name": p.name,
                "path": str(p),
                "saved_label": data.get("saved_label", p.stem),
                "settings": data.get("settings", {}),
            })
        except (OSError, json.JSONDecodeError):
            continue
    return out


def clear_saved_session_and_bridge() -> dict[str, Any]:
    """Reset session & bridge files and mark Studio offline so next launch starts clean."""
    global _ASYNC_JSON_GEN, _ASYNC_JSON_PENDING
    with _ASYNC_JSON_LOCK:
        _ASYNC_JSON_GEN += 1
        _ASYNC_JSON_PENDING = None
    mark_studio_offline()
    removed: list[str] = []
    with _ASYNC_JSON_WRITE_LOCK:
        for p in (get_saved_session_path(), get_bridge_path(), MIRROR_PARAMS_PATH):
            try:
                if p.is_file():
                    p.unlink()
                    removed.append(str(p))
            except OSError:
                pass
    return {"cleared": True, "removed": removed}
