"""C++ OpenFX 1.4 <-> Python colorlab pixel-parity, bridge, and mock-host tests.

Loads the actual compiled Mach-O bundle:
    build/EARLY_ONE.ofx.bundle/Contents/MacOS/EARLY_ONE.ofx
and verifies:
  1. Mandatory OpenFX 1.4 C ABI symbols & descriptor metadata.
  2. Pixel-by-pixel parity between compiled C++ and Python float64 colorlab
     across all compensation modes, methods (VCC/VAC), and gamut policies.
  3. Zero-NaN safety on negative OOG linear values, black, neutral gray,
     Rec.709, DaVinci Wide Gamut / Intermediate, and False-Color heatmap.
  4. Atomic live JSON bridge round-trip (Python writer -> C++ stat-cached reader).
  5. Full mock OpenFX 1.4 host lifecycle (Load -> Describe -> DescribeInContext
     -> CreateInstance -> Render -> DestroyInstance -> Unload).
"""

from __future__ import annotations

import ctypes
import os
from pathlib import Path
import subprocess
import time

import colour
import numpy as np
import pytest

from colorlab.calibration import (
    BRIGHT_DISPLAY_100,
    encode_xyz_for_srgb_display,
    srgb_eotf,
    srgb_oetf,
)
from colorlab.compensation import compensate_hk
from colorlab.core import (
    D65_XYZ,
    generate_oklch_grid,
    linear_srgb_to_xyz,
    oklab_to_xyz,
    scale_xyz_to_luminance,
    xyz_to_linear_srgb,
)
from colorlab.interface import (
    analyze_live_video_frame,
    diagnose_live_frame,
    get_live_frame_seq_and_ts,
    get_live_frame_status,
    read_live_frame_gpu_binary,
    read_live_frame_linear_srgb_binary,
    read_ofx_heartbeat,
    write_live_bridge_params,
)

ROOT_DIR = Path(__file__).resolve().parents[3]
OFX_BUNDLE = ROOT_DIR / "build" / "Chromance.ofx.bundle"
OFX_BINARY = OFX_BUNDLE / "Contents" / "MacOS" / "Chromance.ofx"
OFX_HARNESS = ROOT_DIR / "build" / "ofx_host_harness"


class _OfxHost(ctypes.Structure):
    _fields_ = [
        ("host", ctypes.c_void_p),
        (
            "fetchSuite",
            ctypes.CFUNCTYPE(
                ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p, ctypes.c_int
            ),
        ),
    ]


class _OfxPlugin(ctypes.Structure):
    _fields_ = [
        ("pluginApi", ctypes.c_char_p),
        ("apiVersion", ctypes.c_int),
        ("pluginIdentifier", ctypes.c_char_p),
        ("pluginVersionMajor", ctypes.c_uint),
        ("pluginVersionMinor", ctypes.c_uint),
        ("setHost", ctypes.CFUNCTYPE(None, ctypes.POINTER(_OfxHost))),
        (
            "mainEntry",
            ctypes.CFUNCTYPE(
                ctypes.c_int,
                ctypes.c_char_p,
                ctypes.c_void_p,
                ctypes.c_void_p,
                ctypes.c_void_p,
            ),
        ),
    ]


def _load_ofx_lib() -> ctypes.CDLL:
    if not OFX_BINARY.is_file():
        pytest.skip(f"OpenFX binary not built at {OFX_BINARY}")
    lib = ctypes.CDLL(str(OFX_BINARY))
    lib.OfxGetNumberOfPlugins.restype = ctypes.c_int
    lib.OfxGetPlugin.argtypes = [ctypes.c_int]
    lib.OfxGetPlugin.restype = ctypes.POINTER(_OfxPlugin)
    lib.early_one_process_buffer_f32.argtypes = [
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float),
        ctypes.c_int,
        ctypes.c_float,
        ctypes.c_float,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
    ]
    lib.early_one_process_buffer_f32.restype = None
    lib.early_one_process_buffer_skin_f32.argtypes = [
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float),
        ctypes.c_int,
        ctypes.c_float,
        ctypes.c_float,
        ctypes.c_float,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
    ]
    lib.early_one_process_buffer_skin_f32.restype = None
    lib.early_one_process_buffer_fc_after_f32.argtypes = [
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float),
        ctypes.c_int,
        ctypes.c_float,
        ctypes.c_float,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
    ]
    lib.early_one_process_buffer_fc_after_f32.restype = None
    lib.early_one_eval_split_plane.argtypes = [
        ctypes.c_double,
        ctypes.c_double,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_float,
        ctypes.c_float,
    ]
    lib.early_one_eval_split_plane.restype = ctypes.c_int
    lib.early_one_process_buffer_fc_mode_f32.argtypes = [
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float),
        ctypes.c_int,
        ctypes.c_float,
        ctypes.c_float,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
    ]
    lib.early_one_process_buffer_fc_mode_f32.restype = None
    lib.early_one_read_bridge_params.argtypes = [
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_int32),
        ctypes.POINTER(ctypes.c_int32),
        ctypes.POINTER(ctypes.c_int32),
    ]
    lib.early_one_read_bridge_params.restype = ctypes.c_int
    lib.early_one_read_bridge_ext.argtypes = [
        ctypes.POINTER(ctypes.c_uint64),
        ctypes.POINTER(ctypes.c_int32),
        ctypes.POINTER(ctypes.c_int32),
        ctypes.POINTER(ctypes.c_int32),
        ctypes.POINTER(ctypes.c_int32),
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_int32),
        ctypes.POINTER(ctypes.c_int32),
    ]
    lib.early_one_read_bridge_ext.restype = ctypes.c_int
    lib.early_one_process_buffer_view_f32.argtypes = [
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float),
        ctypes.c_int,
        ctypes.c_float,
        ctypes.c_float,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
    ]
    lib.early_one_process_buffer_view_f32.restype = None
    lib.early_one_process_buffer_cst_f32.argtypes = [
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float),
        ctypes.c_int,
        ctypes.c_float,
        ctypes.c_float,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
    ]
    lib.early_one_process_buffer_cst_f32.restype = None
    lib.early_one_process_buffer_view_cst_f32.argtypes = [
        ctypes.POINTER(ctypes.c_float),
        ctypes.POINTER(ctypes.c_float),
        ctypes.c_int,
        ctypes.c_float,
        ctypes.c_float,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
        ctypes.c_int32,
    ]
    lib.early_one_process_buffer_view_cst_f32.restype = None
    return lib


def _run_cpp_rgba(
    lib: ctypes.CDLL,
    rgba: np.ndarray,
    *,
    la: float = 100.0,
    strength: float = 1.0,
    input_space: int = 0,
    method: int = 0,
    mode: int = 0,
    gamut_compress: int = 0,
    false_color: int = 0,
) -> np.ndarray:
    src = np.ascontiguousarray(rgba, dtype=np.float32)
    dst = np.empty_like(src)
    n_pix = src.size // 4
    lib.early_one_process_buffer_f32(
        src.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        dst.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        n_pix,
        float(la),
        float(strength),
        int(input_space),
        int(method),
        int(mode),
        int(gamut_compress),
        int(false_color),
    )
    return dst


def test_ofx_bundle_structure_and_symbols() -> None:
    assert (OFX_BUNDLE / "Contents" / "Info.plist").is_file()
    assert OFX_BINARY.is_file()

    lib = _load_ofx_lib()
    assert lib.OfxGetNumberOfPlugins() == 1
    plug_ptr = lib.OfxGetPlugin(0)
    assert bool(plug_ptr)
    plug = plug_ptr.contents
    assert plug.pluginApi == b"OfxImageEffectPluginAPI"
    assert plug.apiVersion == 1
    assert plug.pluginIdentifier == b"com.chromance.ofx.hk"
    import colorlab
    assert plug.pluginVersionMajor == colorlab.__version_info__[0]
    assert plug.pluginVersionMinor == colorlab.__version_info__[1]
    assert bool(plug.setHost)
    assert bool(plug.mainEntry)
    assert not bool(lib.OfxGetPlugin(1))


@pytest.mark.parametrize("method_name,method_idx", [("VCC", 0), ("VAC", 1)])
@pytest.mark.parametrize(
    "mode_name,mode_idx",
    [("object_lstar", 0), ("luminous_ratio", 1), ("legacy_linear", 2)],
)
@pytest.mark.parametrize("gamut_compress", [0, 1])
def test_ofx_cpp_vs_python_srgb_parity(
    method_name: str,
    method_idx: int,
    mode_name: str,
    mode_idx: int,
    gamut_compress: int,
) -> None:
    lib = _load_ofx_lib()

    # Generate 24x8 Oklab grid -> Y=0.18 -> in-gamut sRGB patches
    _, _, _, oklab = generate_oklch_grid(n_hues=24, n_chromas=8, L_init=0.6, chroma_max=0.14)
    xyz = scale_xyz_to_luminance(oklab_to_xyz(oklab), 0.18)
    srgb_in = encode_xyz_for_srgb_display(xyz, gamut_policy="chroma_compress").srgb_encoded
    srgb_in_f32 = srgb_in.astype(np.float32)

    # Python float64 reference starting from the exact same float32 sRGB inputs
    xyz_from_srgb = linear_srgb_to_xyz(srgb_eotf(srgb_in_f32.astype(np.float64)))
    viewing = BRIGHT_DISPLAY_100.with_overrides(method=method_name)  # type: ignore[arg-type]
    comp = compensate_hk(
        xyz_from_srgb,
        viewing,
        mode=mode_name,  # type: ignore[arg-type]
    )
    if gamut_compress:
        py_out = encode_xyz_for_srgb_display(
            comp.xyz_compensated, gamut_policy="chroma_compress"
        ).srgb_encoded
    else:
        py_out = srgb_oetf(xyz_to_linear_srgb(comp.xyz_compensated))

    # C++ OpenFX binary execution
    rgba_in = np.concatenate(
        [srgb_in_f32, np.ones((*srgb_in_f32.shape[:-1], 1), dtype=np.float32)], axis=-1
    )
    rgba_out = _run_cpp_rgba(
        lib,
        rgba_in,
        la=100.0,
        strength=1.0,
        input_space=0,  # sRGB IEC
        method=method_idx,
        mode=mode_idx,
        gamut_compress=gamut_compress,
        false_color=0,
    )

    assert np.all(np.isfinite(rgba_out))
    assert np.allclose(rgba_out[..., 3], 1.0, atol=1e-7)
    max_diff = float(np.max(np.abs(rgba_out[..., :3].astype(np.float64) - py_out)))
    assert max_diff < 1e-5, f"C++ vs Python sRGB drift too large: {max_diff:.3e}"


def test_ofx_cpp_linear_rec709_dwg_and_edge_cases() -> None:
    lib = _load_ofx_lib()

    # 1. Neutral D65 gray must remain invariant across all 4 input spaces
    for space_idx in (0, 1, 2, 3):
        gray = np.array([[0.45, 0.45, 0.45, 0.75]], dtype=np.float32)
        out = _run_cpp_rgba(lib, gray, la=100.0, strength=1.0, input_space=space_idx)
        assert np.all(np.isfinite(out))
        assert np.max(np.abs(out[0, :3] - 0.45)) < 1e-5
        assert out[0, 3] == pytest.approx(0.75)

    # 2. Strength == 0.0 must be exact bit-for-bit identity
    edge = np.array(
        [
            [0.0, 0.0, 0.0, 1.0],
            [-0.25, 0.50, 1.35, 1.0],
            [0.95, 0.10, 0.85, 0.5],
        ],
        dtype=np.float32,
    )
    out_id = _run_cpp_rgba(lib, edge, la=100.0, strength=0.0, input_space=2)
    assert np.array_equal(out_id, edge)

    # 3. Negative out-of-gamut linear values & black produce zero NaN/Inf
    for space_idx in (0, 1, 2, 3):
        out_edge = _run_cpp_rgba(
            lib, edge, la=63.66, strength=1.0, input_space=space_idx, gamut_compress=1
        )
        assert np.all(np.isfinite(out_edge))
        assert np.allclose(out_edge[0, :3], 0.0, atol=1e-7)

    # 4. DaVinci Wide Gamut / Intermediate matches colour-science DWG/DI + Nayatani
    dwg_cs = colour.RGB_COLOURSPACES["DaVinci Wide Gamut"]
    test_xyz = np.array([0.40 * D65_XYZ, [0.35, 0.18, 0.05], [0.12, 0.15, 0.55]])
    dwg_lin = (dwg_cs.matrix_XYZ_to_RGB @ test_xyz.T).T
    dwg_di = colour.models.oetf_DaVinciIntermediate(dwg_lin).astype(np.float32)
    rgba_dwg = np.concatenate([dwg_di, np.ones((3, 1), dtype=np.float32)], axis=-1)
    out_dwg = _run_cpp_rgba(lib, rgba_dwg, la=100.0, strength=1.0, input_space=3)
    assert np.all(np.isfinite(out_dwg))
    # Neutral row 0 unchanged, saturated rows 1 & 2 darkened by HK compensation
    assert np.max(np.abs(out_dwg[0, :3] - dwg_di[0])) < 1e-5
    assert float(np.mean(out_dwg[1, :3])) < float(np.mean(dwg_di[1]))
    assert float(np.mean(out_dwg[2, :3])) < float(np.mean(dwg_di[2]))

    # 5. Luma-preserving diverging False-Color stays in [0, 1], neutral stays B&W grayscale (NEVER blue!)
    fc_in = np.array(
        [
            [0.50, 0.50, 0.50, 1.0],  # Neutral D65 gray -> monochrome grayscale luma
            [0.95, 0.05, 0.85, 1.0],  # Saturated magenta -> bright red/magenta hotspot
            [0.65, 0.72, 0.15, 1.0],  # Yellow-green (Gamma < 1) -> cool indigo tint
        ],
        dtype=np.float32,
    )
    fc_out = _run_cpp_rgba(lib, fc_in, la=100.0, strength=1.0, input_space=0, false_color=1)
    assert np.all(np.isfinite(fc_out))
    assert np.min(fc_out[..., :3]) >= 0.0 and np.max(fc_out[..., :3]) <= 1.0
    # Neutral row must be pure grayscale (R == G == B) and visible (not dark blue!)
    assert abs(float(fc_out[0, 0] - fc_out[0, 1])) < 1e-4
    assert abs(float(fc_out[0, 1] - fc_out[0, 2])) < 1e-4
    assert float(fc_out[0, 0]) > 0.35
    # Saturated magenta shows high red/magenta response (luma-proportional shade)
    assert float(fc_out[1, 0]) > 0.45
    # Yellow-green negative-HK shifts toward cool blue/indigo
    assert float(fc_out[2, 2]) > float(fc_out[2, 0])


def test_ofx_skin_tone_protection_selective() -> None:
    """Verify Skin-Tone Protection protects human skin while preserving full HK on saturated hues."""
    lib = _load_ofx_lib()
    # [0]=ColorChecker Light Skin, [1]=Dark Skin, [2]=Neon Blue, [3]=Magenta
    src = np.ascontiguousarray(
        [
            [194.0 / 255.0, 150.0 / 255.0, 130.0 / 255.0, 1.0],
            [115.0 / 255.0, 82.0 / 255.0, 68.0 / 255.0, 1.0],
            [0.05, 0.15, 1.00, 1.0],
            [0.90, 0.12, 0.80, 1.0],
        ],
        dtype=np.float32,
    )
    out_off = np.empty_like(src)
    out_on = np.empty_like(src)
    lib.early_one_process_buffer_skin_f32(
        src.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        out_off.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        4, 100.0, 1.0, 0.0, 0, 0, 0,
    )
    lib.early_one_process_buffer_skin_f32(
        src.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        out_on.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        4, 100.0, 1.0, 1.0, 0, 0, 0,
    )
    assert np.all(np.isfinite(out_on))
    # Light & Dark skin stay almost identical to input when skin_protect=1.0
    assert float(np.max(np.abs(out_on[0, :3] - src[0, :3]))) < 2e-3
    assert float(np.max(np.abs(out_on[1, :3] - src[1, :3]))) < 2e-3
    # Neon blue & magenta keep virtually identical HK compensation as skin_protect=0.0
    assert float(np.max(np.abs(out_on[2, :3] - out_off[2, :3]))) < 1e-4
    assert float(np.max(np.abs(out_on[3, :3] - out_off[3, :3]))) < 1e-4


def test_ofx_live_bridge_json_roundtrip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    lib = _load_ofx_lib()
    bridge_file = tmp_path / "live_params.json"
    monkeypatch.setenv("EARLY_ONE_BRIDGE_PATH", str(bridge_file))

    st1 = write_live_bridge_params(
        la=63.66,
        y_target=0.18,
        chroma_max=0.18,
        method="VAC",
        mode="luminous_ratio",
        gamut="chroma_compress",
        strength=0.75,
        path=bridge_file,
    )
    assert st1["active"] is True

    la = ctypes.c_float()
    strength = ctypes.c_float()
    method = ctypes.c_int32()
    mode = ctypes.c_int32()
    gamut = ctypes.c_int32()
    ok = lib.early_one_read_bridge_params(
        ctypes.byref(la),
        ctypes.byref(strength),
        ctypes.byref(method),
        ctypes.byref(mode),
        ctypes.byref(gamut),
    )
    assert ok == 1
    assert la.value == pytest.approx(63.66, abs=1e-3)
    assert strength.value == pytest.approx(0.75, abs=1e-4)
    assert method.value == 1  # VAC
    assert mode.value == 1  # luminous_ratio
    assert gamut.value == 1  # chroma_compress

    # Update bridge file and verify stat() cache invalidates cleanly
    time.sleep(0.02)
    write_live_bridge_params(
        la=20.0,
        y_target=0.22,
        chroma_max=0.15,
        method="VCC",
        mode="object_lstar",
        gamut="flag_only",
        strength=1.0,
        path=bridge_file,
    )
    ok2 = lib.early_one_read_bridge_params(
        ctypes.byref(la),
        ctypes.byref(strength),
        ctypes.byref(method),
        ctypes.byref(mode),
        ctypes.byref(gamut),
    )
    assert ok2 == 1
    assert la.value == pytest.approx(20.0, abs=1e-3)
    assert strength.value == pytest.approx(1.0, abs=1e-4)
    assert method.value == 0  # VCC
    assert mode.value == 0  # object_lstar
    assert gamut.value == 0  # flag_only


def test_ofx_full_mock_host_lifecycle_render(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Exercise the real OpenFX 1.4 C ABI, 4-thread SMP render, heartbeat & live video stream."""
    if not OFX_BINARY.is_file() or not OFX_HARNESS.is_file():
        pytest.skip("OpenFX binary or host harness not built")
    hb_file = tmp_path / "ofx_heartbeat.json"
    frame_file = tmp_path / "live_frame.bin"
    ctrl_file = tmp_path / "isolated_ctrl.shm"
    env = dict(
        **os.environ,
        EARLY_ONE_HEARTBEAT_PATH=str(hb_file),
        EARLY_ONE_FRAME_PATH=str(frame_file),
        CHROMANCE_CTRL_SHM_PATH=str(ctrl_file),
    )
    proc = subprocess.run(
        [str(OFX_HARNESS), str(OFX_BINARY)],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert proc.returncode == 0, f"Host harness failed ({proc.returncode}): {proc.stderr}\n{proc.stdout}"
    assert "OFX_HOST_HARNESS_PASS" in proc.stdout

    # Verify the compiled C++ plugin actually wrote a valid two-way heartbeat
    hb = read_ofx_heartbeat(max_age_sec=10.0, path=hb_file)
    assert hb["connected"] is True
    import colorlab
    assert hb["plugin_version"] == colorlab.__version__
    assert hb["renderer"] == "CPU"
    assert hb["width"] == 16 and hb["height"] == 16

    # Verify the compiled C++ plugin streamed a valid 960x540 live video frame and Python analyzed it
    vf = analyze_live_video_frame(L_a=100.0, method="VCC", path=frame_file)
    assert vf["available"] is True
    assert vf["full_w"] == 16 and vf["full_h"] == 16
    assert vf["sample_w"] == 960 and vf["sample_h"] == 540
    assert vf["cloud"]["count"] > 1000
    assert vf["stats"]["max_gamma"] > 1.25
    assert vf["stats"]["high_hk_pct"] > 50.0
    assert len(vf["gamma_histogram"]["counts"]) == 28
    assert any(d["code"] == "HIGH_HK_HOTSPOTS" for d in vf["diagnostics"])

    # Verify zero-math GPU binary packet payload size (32-byte header + 960*540*3*4 legacy file float32)
    gpu_bytes = read_live_frame_gpu_binary(path=frame_file)
    assert gpu_bytes is not None
    assert len(gpu_bytes) == 32 + 960 * 540 * 3 * 4


def test_ofx_posix_shared_memory_seqlock_stream(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify SHM v4 seqlock 10-bit RGB10A2, node-destroy Standby, and 60s Paused-Alive hold."""
    import struct

    if not OFX_BINARY.is_file() or not OFX_HARNESS.is_file():
        pytest.skip("OpenFX binary or host harness not built")
    shm_path = tmp_path / "chromance_frame_v4.shm"
    hb_file = tmp_path / "shm_hb.json"
    ctrl_file = tmp_path / "shm_isolated_ctrl.shm"
    env = dict(os.environ)
    env.pop("CHROMANCE_FRAME_PATH", None)
    env.pop("EARLY_ONE_FRAME_PATH", None)
    env["CHROMANCE_SHM_PATH"] = str(shm_path)
    env["CHROMANCE_HEARTBEAT_PATH"] = str(hb_file)
    env["CHROMANCE_CTRL_SHM_PATH"] = str(ctrl_file)

    monkeypatch.delenv("CHROMANCE_FRAME_PATH", raising=False)
    monkeypatch.delenv("EARLY_ONE_FRAME_PATH", raising=False)
    monkeypatch.setenv("CHROMANCE_SHM_PATH", str(shm_path))

    proc = subprocess.run(
        [str(OFX_HARNESS), str(OFX_BINARY)],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert proc.returncode == 0, f"Host harness failed: {proc.stderr}\n{proc.stdout}"
    seq, ts = get_live_frame_seq_and_ts(max_age_sec=10.0)
    assert seq >= 2 and (seq % 2 == 0) and ts > 0.0
    gpu_bytes = read_live_frame_gpu_binary(max_age_sec=10.0)
    assert gpu_bytes is not None
    # 32-byte header + 960x540 10-bit RGB10A2 (4 bytes/pixel = 2,073,600 bytes)
    assert len(gpu_bytes) == 32 + 960 * 540 * 4

    # 1. After ofx_host_harness exits, dead host_pid triggers instant clean Standby!
    _s0, _t0, alive0 = get_live_frame_status(max_alive_age_sec=3.5)
    assert alive0 is False
    assert read_live_frame_gpu_binary(require_alive=True, max_alive_age_sec=3.5) is None

    # 2. Simulate live host PID + transient active_instances=0 (render clone teardown) + 60s PAUSED frame -> ZERO FLICKER!
    with open(shm_path, "r+b") as fh:
        old_ts = time.time() - 60.0
        now_ms = int(time.time() * 1000.0)
        fh.seek(40)
        fh.write(struct.pack("<dQII", old_ts, now_ms, 0, os.getpid()))
        fh.flush()
    seq1, ts1, alive1 = get_live_frame_status(max_alive_age_sec=3.5)
    assert alive1 is True and seq1 >= 2 and ts1 < time.time() - 50.0
    paused_pkt = read_live_frame_gpu_binary(require_alive=True, max_alive_age_sec=3.5)
    assert paused_pkt is not None and len(paused_pkt) == 32 + 960 * 540 * 4

    # 3. After 3.5s grace expires (node truly deleted while host still open) -> clean Standby!
    with open(shm_path, "r+b") as fh:
        expired_ms = int((time.time() - 5.0) * 1000.0)
        fh.seek(48)
        fh.write(struct.pack("<QII", expired_ms, 0, os.getpid()))
        fh.flush()
    _s2, _t2, alive2 = get_live_frame_status(max_alive_age_sec=3.5)
    assert alive2 is False


def test_ofx_false_color_hdr_and_negative_y_guards() -> None:
    """Verify False-Color C^1 HDR shoulder, shadow roll-off, and negative/zero Y produce zero NaN."""
    lib = _load_ofx_lib()
    probes = np.array(
        [
            [-0.25, -0.10, -0.05, 1.0],   # Negative linear / sensor noise
            [0.0, 0.0, 0.0, 1.0],         # Pure black (Y == 0)
            [1e-7, 1e-7, 1e-7, 1.0],      # Sub-threshold near-zero
            [0.001, 0.0005, 0.0002, 1.0], # Deep shadow roll-off zone
            [0.799, 0.799, 0.799, 1.0],   # Just below C^1 shoulder y0=0.80
            [0.801, 0.801, 0.801, 1.0],   # Just above C^1 shoulder y0=0.80
            [16.0, 16.0, 16.0, 1.0],      # Bright linear HDR specular (Y = 16.0)
            [0.0, 0.0, 1.0, 1.0],         # Pure DWG imaginary blue (negative Y!)
        ],
        dtype=np.float32,
    )
    for space_idx in (0, 2, 3):
        out_fc = _run_cpp_rgba(lib, probes, la=100.0, strength=1.0, input_space=space_idx, false_color=1)
        assert np.all(np.isfinite(out_fc))
        assert float(np.min(out_fc[:, :3])) >= 0.0
        assert float(np.max(out_fc[:, :3])) <= 1.0
    # Verify C^1 smoothness across y0=0.80 in Linear space (no jump discontinuity!)
    out_lin = _run_cpp_rgba(lib, probes, la=100.0, strength=1.0, input_space=2, false_color=1)
    assert abs(float(out_lin[5, 0] - out_lin[4, 0])) < 0.005
    # Verify HDR Y=16.0 neutral stays grayscale, and when displayed via sRGB OETF matches sRGB (0.75..0.90)
    assert abs(float(out_lin[6, 0] - out_lin[6, 1])) < 1e-4
    hdr_disp = float(srgb_oetf(np.array([out_lin[6, 0]], dtype=np.float64))[0])
    assert 0.75 < hdr_disp < 0.90


def test_smart_scene_diagnostics_detects_log_oog_and_skin() -> None:
    """Verify automatic scene analyzer flags flat Log clips, OOG, and skin tones."""
    flat_log = np.full((32, 32, 3), 0.38, dtype=np.float32)
    findings = diagnose_live_frame(
        rgb_raw=flat_log,
        input_space=0,  # sRGB
        stats={
            "mean_gamma": 1.01,
            "max_gamma": 1.06,
            "high_hk_pct": 0.0,
            "srgb_oog_pct": 2.4,
            "p3_oog_pct": 0.3,
            "dominant_hue_deg": 35.0,
        },
        skin_pct=18.0,
        skin_protect=0.0,
    )
    codes = {f["code"] for f in findings}
    assert "FLAT_LOG_SUSPECTED" in codes
    assert "VIDEO_OOG" in codes
    assert "SKIN_TONES_DETECTED" in codes


def test_odd_seq_seqlock_concurrent_write_never_flickers_offline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Regression test for v3.4 Bug #1: mid-memcpy odd seq MUST NEVER trigger offline/Sinyal Yok!"""
    import mmap
    import struct
    import threading
    from colorlab.interface import live_frame as lf

    shm_path = tmp_path / "odd_seq_stress_v4.shm"
    sw, sh = 64, 36
    payload_bytes = sw * sh * 4
    total_size = lf.SHM_V4_HEADER_SIZE + payload_bytes
    with open(shm_path, "wb") as fh:
        now_sec = time.time()
        now_ms = int(now_sec * 1000.0)
        hdr = struct.pack(
            lf.SHM_V4_HEADER_FMT,
            b"CHSM", 4, 2, sw, sh, 1920, 1080, 0, lf.SHM_FMT_RGB10A2,
            now_sec, now_ms, 1, os.getpid(),
        )
        fh.write(hdr)
        fh.write(b"\xff\x03\x00\xc0" * (sw * sh))

    monkeypatch.delenv("CHROMANCE_FRAME_PATH", raising=False)
    monkeypatch.delenv("EARLY_ONE_FRAME_PATH", raising=False)
    monkeypatch.setenv("CHROMANCE_SHM_PATH", str(shm_path))

    # 1. Concurrent writer simulating Metal 0.4 ms odd-seq memcpy across 80 frames
    stop_evt = threading.Event()
    writer_fd = open(shm_path, "r+b")
    writer_mm = mmap.mmap(writer_fd.fileno(), total_size)

    def _metal_writer() -> None:
        seq = 2
        while not stop_evt.is_set() and seq < 162:
            seq += 1  # odd -> writing in progress
            struct.pack_into("<Q", writer_mm, 8, seq)
            time.sleep(0.00035)  # simulate ~350 us 2.07 MB memcpy
            now_s = time.time()
            struct.pack_into("<dQ", writer_mm, 40, now_s, int(now_s * 1000.0))
            seq += 1  # even -> commit
            struct.pack_into("<Q", writer_mm, 8, seq)
            time.sleep(0.00015)

    t = threading.Thread(target=_metal_writer, daemon=True)
    t.start()

    false_offline_count = 0
    zero_seq_while_alive = 0
    reads_ok = 0
    for _ in range(180):
        seq_val, _ts_val, alive_val = get_live_frame_status(max_alive_age_sec=3.5)
        if not alive_val:
            false_offline_count += 1
        if alive_val and seq_val == 0:
            zero_seq_while_alive += 1
        pkt = read_live_frame_gpu_binary(require_alive=True, max_alive_age_sec=3.5)
        if pkt is not None and len(pkt) == 32 + payload_bytes:
            reads_ok += 1
        if not t.is_alive():
            break

    stop_evt.set()
    t.join(timeout=2.0)
    assert false_offline_count == 0, f"Saw {false_offline_count} false offline transitions during playback!"
    assert zero_seq_while_alive == 0, f"Saw {zero_seq_while_alive} seq=0 returns during odd-seq writes!"
    assert reads_ok > 20

    # 2. Persistent odd seq while host is alive MUST return seq=-1 & alive=True (NEVER seq=0 or alive=False!)
    now_s = time.time()
    struct.pack_into("<Q", writer_mm, 8, 999)  # odd!
    struct.pack_into("<dQ", writer_mm, 40, now_s, int(now_s * 1000.0))
    seq_odd, _ts_odd, alive_odd = get_live_frame_status(max_alive_age_sec=3.5)
    assert alive_odd is True
    assert seq_odd == -1

    writer_mm.close()
    writer_fd.close()


def test_ofx_false_color_vibrant_at_full_strength() -> None:
    """Verify HK False-Color stays vivid (never flat grayscale) at strength=100% for saturated colors."""
    lib = _load_ofx_lib()
    probes = np.array(
        [
            [0.50, 0.50, 0.50, 1.0],  # Neutral gray -> monochrome
            [0.02, 0.15, 0.95, 1.0],  # Saturated blue (high positive HK) -> warm crimson/magenta
            [0.95, 0.08, 0.12, 1.0],  # Saturated red (high positive HK) -> warm orange/red
        ],
        dtype=np.float32,
    )
    out = _run_cpp_rgba(lib, probes, la=100.0, strength=1.0, input_space=0, false_color=1)
    # Neutral stays monochrome
    assert abs(float(out[0, 0] - out[0, 1])) < 1e-4
    assert abs(float(out[0, 1] - out[0, 2])) < 1e-4
    # Saturated blue & red must have strong chroma in false-color (luma-proportional, NEVER flat grayscale!)
    blue_spread = float(np.max(out[1, :3]) - np.min(out[1, :3]))
    red_spread = float(np.max(out[2, :3]) - np.min(out[2, :3]))
    assert blue_spread > 0.25, f"Blue false-color too flat: {out[1, :3]}"
    assert red_spread > 0.30, f"Red false-color too flat: {out[2, :3]}"


def test_ofx_false_color_working_space_roundtrip_parity() -> None:
    """Verify Resolve False-Color in sRGB, Rec.709, Linear, and DWG/DI all map to IDENTICAL display sRGB!"""
    from colorlab.core import MATRIX_SRGB_TO_XYZ, MATRIX_XYZ_TO_SRGB
    from colorlab.interface.live_frame import MATRIX_DWG_TO_XYZ

    lib = _load_ofx_lib()
    # Same physical linear sRGB scene probes: gray, saturated blue, saturated red, yellow
    lin_probes = np.array(
        [
            [0.214, 0.214, 0.214],
            [0.015, 0.040, 0.850],
            [0.850, 0.020, 0.030],
            [0.820, 0.780, 0.040],
        ],
        dtype=np.float64,
    )
    # Encode identical scene colors into all 4 OpenFX working color spaces
    srgb_in = srgb_oetf(lin_probes)
    rec709_in = np.power(np.clip(lin_probes, 0.0, None), 1.0 / 2.4)
    xyz_in = np.einsum("ij,...j->...i", MATRIX_SRGB_TO_XYZ, lin_probes)
    mat_xyz_to_dwg = np.linalg.inv(MATRIX_DWG_TO_XYZ)
    dwg_lin = np.einsum("ij,...j->...i", mat_xyz_to_dwg, xyz_in)
    dwg_in = np.where(dwg_lin <= 0.00262409, dwg_lin * 10.44426855, (np.log2(np.maximum(dwg_lin + 0.0075, 1e-12)) + 7.0) * 0.07329248)

    def _to_rgba(arr: np.ndarray) -> np.ndarray:
        out = np.ones((arr.shape[0], 4), dtype=np.float32)
        out[:, :3] = arr.astype(np.float32)
        return out

    fc_srgb = _run_cpp_rgba(lib, _to_rgba(srgb_in), la=100.0, strength=1.0, input_space=0, false_color=1)[:, :3]
    fc_rec709 = _run_cpp_rgba(lib, _to_rgba(rec709_in), la=100.0, strength=1.0, input_space=1, false_color=1)[:, :3]
    fc_linear = _run_cpp_rgba(lib, _to_rgba(lin_probes), la=100.0, strength=1.0, input_space=2, false_color=1)[:, :3]
    fc_dwg = _run_cpp_rgba(lib, _to_rgba(dwg_in), la=100.0, strength=1.0, input_space=3, false_color=1)[:, :3]

    # Convert each working-space False-Color output through Resolve's display CST back to display sRGB
    disp_rec709 = srgb_oetf(np.power(np.clip(fc_rec709, 0.0, None), 2.4))
    disp_linear = srgb_oetf(np.clip(fc_linear, 0.0, 1.0))
    dwg_dec_lin = np.where(
        fc_dwg <= 0.02740668,
        fc_dwg / 10.44426855,
        np.exp2((fc_dwg / 0.07329248) - 7.0) - 0.0075,
    )
    dwg_xyz = np.einsum("ij,...j->...i", MATRIX_DWG_TO_XYZ, dwg_dec_lin)
    disp_dwg = srgb_oetf(np.clip(np.einsum("ij,...j->...i", MATRIX_XYZ_TO_SRGB, dwg_xyz), 0.0, 1.0))

    assert float(np.max(np.abs(disp_rec709 - fc_srgb))) < 2e-3
    assert float(np.max(np.abs(disp_linear - fc_srgb))) < 2e-3
    assert float(np.max(np.abs(disp_dwg - fc_srgb))) < 2e-3


def test_ofx_false_color_deadband_and_single_scale_rules() -> None:
    """Verify exact +/-2% (0.98-1.02) neutral deadband and single-scale blue vs warm separation."""
    lib = _load_ofx_lib()
    # Near-neutral slightly tinted gray (Gamma within 0.98..1.02) MUST stay exact monochrome gray!
    probes = np.array(
        [
            [0.50, 0.50, 0.50, 1.0],   # Exact neutral -> Gamma = 1.000
            [0.51, 0.50, 0.49, 1.0],   # Barely tinted -> |Gamma - 1| < 0.02 -> still neutral gray
            [0.02, 0.15, 0.95, 1.0],   # Saturated blue -> positive HK -> warm red/magenta (R > G)
        ],
        dtype=np.float32,
    )
    out = _run_cpp_rgba(lib, probes, la=100.0, strength=1.0, input_space=0, false_color=1)
    assert float(np.max(out[0, :3]) - np.min(out[0, :3])) < 1e-4
    assert float(np.max(out[1, :3]) - np.min(out[1, :3])) < 1e-4
    assert float(out[2, 0]) > float(out[2, 1]) + 0.25


def test_live_frame_before_after_stats_and_rgba16f_hdr(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify live Before->After metrology stats and unclamped Scene-Linear RGBA16F SHM v4 stream."""
    import struct
    from colorlab.interface import live_frame as lf

    shm_path = tmp_path / "hdr_rgba16f_v4.shm"
    sw, sh = 32, 18
    # Scene-Linear HDR frame: half saturated blue (>1.0 HDR!), half neutral gray
    rgba16 = np.zeros((sh, sw, 4), dtype=np.float16)
    rgba16[:, : sw // 2, :3] = np.array([0.05, 0.10, 2.50], dtype=np.float16)  # HDR > 1.0!
    rgba16[:, sw // 2 :, :3] = np.array([0.18, 0.18, 0.18], dtype=np.float16)
    rgba16[:, :, 3] = np.float16(1.0)
    payload = rgba16.tobytes()

    now_s = time.time()
    hdr = struct.pack(
        lf.SHM_V4_HEADER_FMT,
        b"CHSM", 4, 2, sw, sh, 1920, 1080, 2, lf.SHM_FMT_RGBA16F,
        now_s, int(now_s * 1000.0), 1, os.getpid(),
    )
    with open(shm_path, "wb") as fh:
        fh.write(hdr)
        fh.write(payload)

    monkeypatch.delenv("CHROMANCE_FRAME_PATH", raising=False)
    monkeypatch.delenv("EARLY_ONE_FRAME_PATH", raising=False)
    monkeypatch.setenv("CHROMANCE_SHM_PATH", str(shm_path))

    seq, _ts, alive = get_live_frame_status(max_alive_age_sec=3.5)
    assert alive is True and seq == 2

    raw = lf.read_live_frame_raw(require_alive=True, max_alive_age_sec=3.5)
    assert raw is not None
    # Verify HDR blue channel 2.50 was NOT clamped to 1.0!
    assert float(raw["rgb"][0, 0, 2]) == pytest.approx(2.50, abs=0.01)

    # Full compensation (strength=1.0) -> Gamma_after drops to ~1.00, Delta L* < 0, balanced ~100%
    res100 = analyze_live_video_frame(L_a=100.0, method="VCC", strength=1.0, require_alive=True, max_alive_age_sec=3.5)
    assert res100["available"] is True
    assert res100["stats"]["mean_gamma"] > 1.15
    assert res100["stats"]["mean_gamma_after"] == pytest.approx(1.000, abs=0.01)
    assert res100["stats"]["mean_delta_lstar"] < -3.0
    assert res100["stats"]["balanced_after_pct"] > 95.0

    # Zero compensation (strength=0.0) -> Gamma_after == Gamma_orig, Delta L* == 0.0
    res0 = analyze_live_video_frame(L_a=100.0, method="VCC", strength=0.0, require_alive=True, max_alive_age_sec=3.5)
    assert res0["stats"]["mean_gamma_after"] == pytest.approx(res0["stats"]["mean_gamma"], abs=0.01)
    assert res0["stats"]["mean_delta_lstar"] == pytest.approx(0.0, abs=0.05)


def test_ofx_false_color_zero_shadow_jump_and_noise_gate() -> None:
    """v3.6 M1 & M2: Verify luma-proportional shade (<1.6x ratio vs old 26.3x) and 4:2:0 shadow noise gate."""
    lib = _load_ofx_lib()
    # 1. Deep shadow 4:2:0 noise pixel (Y < 0.002, e.g. sRGB [0.025, 0.015, 0.005]) -> MUST stay monochrome!
    # 2. Equal-luma shadow neutral vs saturated red at Y = 0.025 (sRGB luma ~0.17) -> brightness ratio < 1.6x!
    probes = np.array(
        [
            [0.025, 0.015, 0.005, 1.0],  # Deep shadow (Y < 0.002) -> shadow_rolloff_w == 0 -> monochrome
            [0.170, 0.170, 0.170, 1.0],  # Shadow neutral gray (Y ~ 0.024)
            [0.340, 0.040, 0.040, 1.0],  # Dark saturated red (same Y ~ 0.024, high positive HK)
        ],
        dtype=np.float32,
    )
    out = _run_cpp_rgba(lib, probes, la=100.0, strength=1.0, input_space=0, false_color=1)
    # Deep shadow stays exact monochrome gray (zero false blue/yellow noise speckles)
    assert float(np.max(out[0, :3]) - np.min(out[0, :3])) < 1e-4
    # Equal-luma shadow red vs shadow gray has NO giant brightness jump (< 1.6x vs old 26.3x)
    gray_luma = float(0.2126 * out[1, 0] + 0.7152 * out[1, 1] + 0.0722 * out[1, 2])
    red_luma = float(0.2126 * out[2, 0] + 0.7152 * out[2, 1] + 0.0722 * out[2, 2])
    assert red_luma / max(gray_luma, 1e-6) < 1.60


def test_ofx_skin_mask_excludes_saturated_yellow_orange_sign() -> None:
    """v3.6 M3 & M4: Calibrated I-Line skin mask protects skin while leaving saturated orange/yellow signs free."""
    lib = _load_ofx_lib()
    probes = np.array(
        [
            [194.0 / 255.0, 150.0 / 255.0, 130.0 / 255.0, 1.0],  # Real ColorChecker light skin
            [0.95, 0.55, 0.04, 1.0],                              # Saturated orange/yellow MOTEL sign (s_uv > 1.1)
            [0.95, 0.90, 0.05, 1.0],                              # Negative-HK bright yellow (tests scale <= 2.5)
        ],
        dtype=np.float32,
    )
    out_off = np.empty_like(probes)
    out_on = np.empty_like(probes)
    lib.early_one_process_buffer_skin_f32(
        probes.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        out_off.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        3, 100.0, 1.0, 0.0, 0, 0, 0,
    )
    lib.early_one_process_buffer_skin_f32(
        probes.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        out_on.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        3, 100.0, 1.0, 1.0, 0, 0, 0,
    )
    # Real skin is strongly protected
    assert float(np.max(np.abs(out_on[0, :3] - probes[0, :3]))) < 2e-3
    # Saturated orange/yellow MOTEL sign is NOT protected (stays close to un-protected HK output!)
    assert float(np.max(np.abs(out_on[1, :3] - out_off[1, :3]))) < 0.015
    # High strength (3.0) on negative-HK yellow stays finite and bounded (scale <= 2.5)
    out_hi = _run_cpp_rgba(lib, probes[2:3], la=100.0, strength=3.0, input_space=0, false_color=0)
    assert np.all(np.isfinite(out_hi))
    assert float(np.max(out_hi[0, :3])) < 1.60


def test_v37_python_base_math_hardening() -> None:
    """v3.7 M2-M5 & M8: Non-negative L*, black u'v'=D65, Gamma>=0.25, safe constraints, SymPy CIE toe."""
    import colorlab
    from colorlab.analysis import compute_sympy_diagnostics
    from colorlab.compensation import CompensationConstraints
    from colorlab.compensation.constraints import apply_constraints
    from colorlab.core import CIE_K, D65_UV_PRIME, lstar_to_y, xyz_to_uv_prime, y_to_lstar
    from colorlab.models import (
        evaluate_nayatani_1997,
        gamma_luminous_nayatani1997,
        gamma_object_nayatani1997,
    )

    assert colorlab.__version__ == "3.14.0"

    # M2: Negative Y and negative L* clamp cleanly to 0 (parity with C++/Metal/GLSL)
    assert float(y_to_lstar(-0.05)) == 0.0
    assert float(lstar_to_y(-12.0)) == 0.0

    # M4: Pure black XYZ -> D65_UV_PRIME -> s_uv=0, Gamma_obj=1.0 (never bogus s_uv=6.61!)
    uv_blk = xyz_to_uv_prime(np.array([0.0, 0.0, 0.0]))
    assert np.allclose(uv_blk, D65_UV_PRIME, atol=1e-12)
    nay_blk = evaluate_nayatani_1997(np.array([[0.0, 0.0, 0.0], [-0.01, -0.02, 0.05]]), BRIGHT_DISPLAY_100)
    assert np.allclose(nay_blk.gamma_obj, 1.0, atol=1e-12)
    assert np.allclose(nay_blk.s_uv, 0.0, atol=1e-12)

    # M3: Extreme imaginary chromaticity clamps Gamma_obj >= 0.25 and Gamma_lum >= 0.1
    extreme_uv = np.array([[0.25, 0.99], [0.001, 0.999]], dtype=np.float64)
    g_obj_ext = gamma_object_nayatani1997(extreme_uv, L_a=1.0, method="VCC")
    g_lum_ext = gamma_luminous_nayatani1997(extreme_uv, L_a=1.0, method="VCC")
    assert float(np.min(g_obj_ext)) >= 0.25
    assert float(np.min(g_lum_ext)) >= 0.1

    # M5: apply_constraints on Y=0 and Y<0 maps to y_min * D65_XYZ without sign-flipping X/Z
    cons = CompensationConstraints(gamut_strategy="flag_only", y_min=1e-4, y_max=1.0)
    bad = np.array([[0.0, 0.0, 0.0], [0.05, -0.02, 0.03]], dtype=np.float64)
    fixed, _, _ = apply_constraints(bad, cons)
    assert np.allclose(fixed[0], 1e-4 * D65_XYZ, atol=1e-12)
    assert np.allclose(fixed[1], 1e-4 * D65_XYZ, atol=1e-12)

    # M8: SymPy piecewise L* derivative matches exact CIE_K inside linear shadow toe Y <= 216/24389
    sym_toe = compute_sympy_diagnostics(100.0, 0.004)
    assert sym_toe.dlstar_dy == pytest.approx(CIE_K, rel=1e-6)
    assert sym_toe.dy_comp_dgamma_at_1_2 < 0.0


def test_v37_ofx_shadow_after_false_color_no_false_blue() -> None:
    """v3.7 M1: SONRA false-color in shadow transition band Y in [0.002, 0.018] has zero false blue."""
    lib = _load_ofx_lib()
    # Saturated blue & red pixels inside Y in [0.004, 0.014] (sRGB ~0.06..0.22)
    probes = np.array(
        [
            [0.02, 0.05, 0.28, 1.0],  # Shadow blue: Y ~ 0.0053, w_sh ~ 0.11, Gamma_obj > 1.25
            [0.24, 0.02, 0.02, 1.0],  # Shadow red:  Y ~ 0.0102, w_sh ~ 0.52, Gamma_obj > 1.20
            [0.05, 0.12, 0.40, 1.0],  # Mid-shadow blue: Y ~ 0.013, w_sh ~ 0.76
        ],
        dtype=np.float32,
    )
    out_after_100 = np.empty_like(probes)
    lib.early_one_process_buffer_fc_after_f32(
        probes.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        out_after_100.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        3, 100.0, 1.0, 0, 0, 0, 0, 1,
    )
    # Full compensation (strength=1.0) -> Gamma_after == 1.0 -> strictly neutral monochrome gray!
    for i in range(3):
        chroma_spread = float(np.max(out_after_100[i, :3]) - np.min(out_after_100[i, :3]))
        assert chroma_spread < 1e-4, f"False color cast in shadow pixel {i}: {out_after_100[i, :3]}"

    # Zero compensation (strength=0.0) -> SONRA preserves positive-HK warm hue (R > B) without false blue!
    out_before_0 = np.empty_like(probes)
    out_after_0 = np.empty_like(probes)
    lib.early_one_process_buffer_fc_after_f32(
        probes.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        out_before_0.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        3, 100.0, 0.0, 0, 0, 0, 0, 0,
    )
    lib.early_one_process_buffer_fc_after_f32(
        probes.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        out_after_0.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        3, 100.0, 0.0, 0, 0, 0, 0, 1,
    )
    # After uses slightly brighter crisp neutral backdrop (0.88 vs 0.82), identical HK hue direction
    assert np.allclose(out_after_0[:, :3], out_before_0[:, :3], atol=0.02)
    assert float(out_after_0[1, 0]) > float(out_after_0[1, 2])


def test_v37_shm_inode_recreation_and_resize_recovery(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """v3.7 M9: Unlinking, recreating (new inode), or resizing SHM v4 recovers immediately."""
    import struct
    from colorlab.interface import live_frame as lf

    shm_path = tmp_path / "recreated_v4.shm"
    monkeypatch.delenv("CHROMANCE_FRAME_PATH", raising=False)
    monkeypatch.delenv("EARLY_ONE_FRAME_PATH", raising=False)
    monkeypatch.setenv("CHROMANCE_SHM_PATH", str(shm_path))

    # 1. Write initial RGB10A2 SHM file (inode A)
    sw, sh = 16, 10
    now_s = time.time()
    hdr1 = struct.pack(
        lf.SHM_V4_HEADER_FMT,
        b"CHSM", 4, 4, sw, sh, 1920, 1080, 0, lf.SHM_FMT_RGB10A2,
        now_s, int(now_s * 1000.0), 1, os.getpid(),
    )
    shm_path.write_bytes(hdr1 + (b"\x00" * (sw * sh * 4)))
    seq1, _, alive1 = get_live_frame_status(max_alive_age_sec=3.5)
    assert alive1 is True and seq1 == 4

    # 2. Unlink and recreate with a NEW inode & LARGER RGBA16F size (inode B)
    shm_path.unlink()
    tmp_new = tmp_path / "recreated_v4_new.shm"
    rgba16 = np.full((sh, sw, 4), np.float16(0.5), dtype=np.float16)
    hdr2 = struct.pack(
        lf.SHM_V4_HEADER_FMT,
        b"CHSM", 4, 10, sw, sh, 1920, 1080, 2, lf.SHM_FMT_RGBA16F,
        now_s + 0.1, int((now_s + 0.1) * 1000.0), 1, os.getpid(),
    )
    tmp_new.write_bytes(hdr2 + rgba16.tobytes())
    os.replace(tmp_new, shm_path)

    seq2, _, alive2 = get_live_frame_status(max_alive_age_sec=3.5)
    assert alive2 is True and seq2 == 10
    raw2 = lf.read_live_frame_raw(require_alive=True, max_alive_age_sec=3.5)
    assert raw2 is not None and raw2["seq"] == 10
    assert float(raw2["rgb"][0, 0, 0]) == pytest.approx(0.5, abs=0.01)


def test_v37_modular_studio_semver_and_static_assets() -> None:
    """v3.7 M10: Modular studio package, single-source version, and proper semver comparison."""
    import colorlab
    from colorlab.studio import HTML_STUDIO, INIT_PAYLOAD, STATIC_DIR, parse_semver

    assert parse_semver("3.10.0") > parse_semver("3.2.0")
    assert parse_semver("3.7.0") >= (3, 7, 0)
    assert INIT_PAYLOAD["version"] == colorlab.__version__
    assert f"v{colorlab.__version__}" in HTML_STUDIO
    for fname in ("index.html", "styles.css", "monitor.glsl", "app.js"):
        assert (STATIC_DIR / fname).is_file()
    glsl_src = (STATIC_DIR / "monitor.glsl").read_text(encoding="utf-8")
    assert "mix(1.0, clamped, wSh)" in glsl_src


def test_v38_rendered_html_inline_scripts_and_zero_60fps(tmp_path: Path) -> None:
    """v3.8: Validate EVERY inline <script> in build_studio_html() via jsc + zero hardcoded 60 FPS."""
    import re
    from colorlab.studio import STATIC_DIR, build_studio_html

    html = build_studio_html()
    assert "window.__CHROMANCE_VERSION__ =" in html
    assert "window.__CHROMANCE_FS_SRC__ =" in html
    assert "window.__CHROMANCE_INSTALL_CMD__ =" in html
    assert "{{" not in html and "}}" not in html

    # No hardcoded "60 FPS" marketing text anywhere in rendered HTML or app.js
    app_js = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
    assert "60 FPS" not in html
    assert "60 FPS" not in app_js

    # Execute & syntax-verify EVERY inline <script> block using macOS JavaScriptCore
    jsc = Path("/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc")
    if jsc.is_file():
        inline_scripts = re.findall(r"<script>(.*?)</script>", html, flags=re.S)
        assert len(inline_scripts) >= 1
        probe_js = tmp_path / "inline_check.js"
        probe_js.write_text(
            "var window = {};\n"
            + "\n".join(inline_scripts)
            + '\nif (typeof window.__CHROMANCE_FS_SRC__ !== "string" || !window.__CHROMANCE_FS_SRC__.includes("#version 300 es")) throw new Error("FS_SRC_MISSING");\n'
            + 'if (typeof window.__CHROMANCE_VERSION__ !== "string") throw new Error("VERSION_MISSING");\n'
            + 'print("INLINE_OK:" + window.__CHROMANCE_VERSION__);\n',
            encoding="utf-8",
        )
        res = subprocess.run([str(jsc), str(probe_js)], capture_output=True, text=True, check=False)
        assert res.returncode == 0, f"Inline script failed: {res.stderr}"
        assert "INLINE_OK:" in res.stdout


def test_v38_omnidirectional_360_split_plane_parity() -> None:
    """v3.8: Verify 360-degree split plane across L/R (0), T/B (90), Diagonal (45/135), Flip (180)."""
    lib = _load_ofx_lib()
    # 0 deg (Left/Right): (0.2, 0.5) is Before (1), (0.8, 0.5) is After (2), (0.5, 0.5) is Divider (0)
    assert lib.early_one_eval_split_plane(0.2, 0.5, 1920, 1080, 0.5, 0.0) == 1
    assert lib.early_one_eval_split_plane(0.8, 0.5, 1920, 1080, 0.5, 0.0) == 2
    assert lib.early_one_eval_split_plane(0.5, 0.5, 1920, 1080, 0.5, 0.0) == 0

    # 90 deg (Top/Bottom): (0.5, 0.2) is Before (1), (0.5, 0.8) is After (2), (0.5, 0.5) is Divider (0)
    assert lib.early_one_eval_split_plane(0.5, 0.2, 1920, 1080, 0.5, 90.0) == 1
    assert lib.early_one_eval_split_plane(0.5, 0.8, 1920, 1080, 0.5, 90.0) == 2
    assert lib.early_one_eval_split_plane(0.5, 0.5, 1920, 1080, 0.5, 90.0) == 0

    # 45 deg (Diagonal): top-left (0.1, 0.1) is Before (1), bottom-right (0.9, 0.9) is After (2)
    assert lib.early_one_eval_split_plane(0.1, 0.1, 1920, 1080, 0.5, 45.0) == 1
    assert lib.early_one_eval_split_plane(0.9, 0.9, 1920, 1080, 0.5, 45.0) == 2

    # 135 deg (Anti-Diagonal): top-right (0.9, 0.1) is Before (1), bottom-left (0.1, 0.9) is After (2)
    assert lib.early_one_eval_split_plane(0.9, 0.1, 1920, 1080, 0.5, 135.0) == 1
    assert lib.early_one_eval_split_plane(0.1, 0.9, 1920, 1080, 0.5, 135.0) == 2

    # 180 deg (Flipped Left/Right): (0.2, 0.5) is After (2), (0.8, 0.5) is Before (1)
    assert lib.early_one_eval_split_plane(0.2, 0.5, 1920, 1080, 0.5, 180.0) == 2
    assert lib.early_one_eval_split_plane(0.8, 0.5, 1920, 1080, 0.5, 180.0) == 1


def test_v38_false_color_delta_lstar_and_shadow_cleanliness() -> None:
    """v3.8: Applied Delta L* mode lights up compensated blue, stays neutral on gray/zero-strength & deep shadow."""
    lib = _load_ofx_lib()
    probes = np.array(
        [
            [0.50, 0.50, 0.50, 1.0],   # Neutral gray -> Delta L* == 0 -> monochrome
            [0.05, 0.15, 0.95, 1.0],   # Saturated blue -> strong -Delta L* -> bright Purple/Pink/Gold!
            [0.02, 0.01, 0.005, 1.0],  # Deep shadow (Y < 0.002) -> gated monochrome (no shadow jump)
        ],
        dtype=np.float32,
    )
    out_100 = np.empty_like(probes)
    lib.early_one_process_buffer_fc_mode_f32(
        probes.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        out_100.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        3, 100.0, 1.0, 0, 1, 1,
    )
    assert float(np.max(out_100[0, :3]) - np.min(out_100[0, :3])) < 1e-4  # neutral gray
    assert float(np.max(out_100[1, :3]) - np.min(out_100[1, :3])) > 0.12  # compensated blue lights up!
    assert float(np.max(out_100[2, :3]) - np.min(out_100[2, :3])) < 1e-4  # deep shadow stays clean monochrome!

    # Zero strength -> Delta L* == 0 everywhere -> all monochrome!
    out_0 = np.empty_like(probes)
    lib.early_one_process_buffer_fc_mode_f32(
        probes.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        out_0.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        3, 100.0, 0.0, 0, 1, 1,
    )
    for i in range(3):
        assert float(np.max(out_0[i, :3]) - np.min(out_0[i, :3])) < 1e-4


def test_v39_cube_lut_3d_generation_and_ofx_cpp_parity() -> None:
    """v3.9 E1: 3D .cube LUT format, bounds, neutral preservation, and 1:1 parity with Chromance.ofx C++."""
    from colorlab.export import evaluate_hk_rgb_array, generate_cube_lut_text, suggest_lut_filename

    lib = _load_ofx_lib()
    fname = suggest_lut_filename(
        L_a=100.0, strength=1.0, skin_protect=0.5, input_space="srgb", method="VCC", size=33
    )
    assert fname == "Chromance_HK_srgb_VCC_La100_Str100_Skin50_33x.cube"

    lut_text = generate_cube_lut_text(
        size=17,
        L_a=100.0,
        strength=1.0,
        skin_protect=0.4,
        input_space="srgb",
        method="VCC",
        mode="object_lstar",
        gamut_compress=True,
    )
    assert "LUT_3D_SIZE 17" in lut_text
    assert "DOMAIN_MIN 0.0 0.0 0.0" in lut_text
    assert "DOMAIN_MAX 1.0 1.0 1.0" in lut_text

    data_lines = [
        ln for ln in lut_text.splitlines()
        if ln.strip() and not ln.startswith(("#", "TITLE", "LUT_3D_SIZE", "DOMAIN_"))
    ]
    assert len(data_lines) == 17 ** 3
    parsed = np.array([[float(x) for x in ln.split()] for ln in data_lines], dtype=np.float64)
    assert np.all(np.isfinite(parsed))
    assert float(np.min(parsed)) >= 0.0 and float(np.max(parsed)) <= 1.0

    # Neutral diagonal (r=g=b) stays strictly neutral across the entire cube
    diag_idx = [i * 17 * 17 + i * 17 + i for i in range(17)]
    diag = parsed[diag_idx]
    assert float(np.max(np.abs(diag[:, 0] - diag[:, 1]))) < 1e-5
    assert float(np.max(np.abs(diag[:, 1] - diag[:, 2]))) < 1e-5

    # Exact pixel-for-pixel parity against compiled Chromance.ofx C++ across all 4 color spaces
    rng = np.random.default_rng(39)
    probes = rng.uniform(0.02, 0.98, size=(64, 3)).astype(np.float32)
    probes_rgba = np.concatenate([probes, np.ones((64, 1), dtype=np.float32)], axis=1)

    for space_name, space_idx in (("srgb", 0), ("rec709", 1), ("linear", 2), ("dwg", 3)):
        py_out = evaluate_hk_rgb_array(
            probes,
            L_a=100.0,
            strength=1.0,
            skin_protect=0.0,
            input_space=space_name,
            method="VCC",
            mode="object_lstar",
            gamut_compress=False,
        )
        cpp_out = _run_cpp_rgba(
            lib,
            probes_rgba,
            la=100.0,
            strength=1.0,
            input_space=space_idx,
            method=0,
            mode=0,
            gamut_compress=0,
            false_color=0,
        )[:, :3]
        assert float(np.max(np.abs(py_out - cpp_out))) < 1.5e-4, f"Mismatch in {space_name}"

    # Verify skin_protect parity with early_one_process_buffer_skin_f32
    py_skin = evaluate_hk_rgb_array(
        probes,
        L_a=100.0,
        strength=1.0,
        skin_protect=0.65,
        input_space="srgb",
        method="VCC",
        mode="object_lstar",
        gamut_compress=False,
    )
    cpp_skin = np.empty_like(probes_rgba)
    lib.early_one_process_buffer_skin_f32(
        probes_rgba.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        cpp_skin.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        len(probes_rgba), 100.0, 1.0, 0.65, 0, 0, 0,
    )
    assert float(np.max(np.abs(py_skin - cpp_skin[:, :3]))) < 1.5e-4


def test_v39_unified_false_color_and_sync_ui_contracts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """v3.9: Single-source False-Color toggle, echo-free 1:1 sync contracts, A/B slots & L* Wave."""
    from colorlab.studio import STATIC_DIR

    glsl = (STATIC_DIR / "monitor.glsl").read_text(encoding="utf-8")
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    js = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
    bridge_hpp = (ROOT_DIR / "src" / "ofx" / "early_one_bridge.hpp").read_text(encoding="utf-8")
    ofx_cpp = (ROOT_DIR / "src" / "ofx" / "early_one_ofx.cpp").read_text(encoding="utf-8")

    # 1. Single-source False-Color (no dual OR-lock!)
    assert "bool isFC = (u_monMode == 2);" in glsl
    assert "u_ofxFalseColor" not in glsl
    assert 'id="chkOfxOverlaySync"' in html
    assert 'id="chkOfxFalseColor"' not in html
    assert 'id="chkOfxSplit"' not in html

    # 2. v3.9 E1 (.cube LUT), E2 (A/B slots), E3 (L* Wave) + Hellwig key fix
    assert 'id="btnExportLut"' in html
    assert 'id="btnSlotA"' in html and 'id="btnSlotB"' in html
    assert 'data-v="wave"' in html
    assert "nayatani_gamma_max_c" in js
    assert "hellwig_gamma_max_c" in js

    # 3. Echo-free reverse sync & live SYNC confirmation badge
    assert "last_host_edit_at" in bridge_hpp and "applied_bridge_ts" in bridge_hpp
    assert "kOfxActionInstanceChanged" in ofx_cpp
    assert "merge_live_bridge_if_newer" in ofx_cpp
    assert "hb.last_host_edit_at" in js and "hb.applied_bridge_ts" in js

    # 4. Bridge JSON v4 round-trip cleanly clears false_color=False -> C++ reads bridge params
    bridge_path = tmp_path / "v39_bridge.json"
    monkeypatch.setenv("CHROMANCE_BRIDGE_PATH", str(bridge_path))
    monkeypatch.delenv("EARLY_ONE_BRIDGE_PATH", raising=False)
    res = write_live_bridge_params(
        la=120.0,
        y_target=0.18,
        chroma_max=0.18,
        strength=0.85,
        method="VAC",
        mode="object_lstar",
        gamut="chroma_compress",
        false_color=False,
        split_enable=True,
        split_pos=0.42,
        split_angle=45.0,
        fc_mode=1,
        skin_protect=0.30,
        input_space="srgb",
        path=bridge_path,
    )
    payload = res["payload"]
    assert res["active"] is True
    assert res["updated_at"] > 0
    assert payload["false_color"] is False
    assert payload["split_enable"] is True
    assert payload["split_angle"] == pytest.approx(45.0)
    assert payload["fc_mode"] == 1

    lib = _load_ofx_lib()
    out_la = ctypes.c_float()
    out_st = ctypes.c_float()
    out_me = ctypes.c_int32()
    out_mo = ctypes.c_int32()
    out_gc = ctypes.c_int32()
    ok = lib.early_one_read_bridge_params(
        ctypes.byref(out_la), ctypes.byref(out_st), ctypes.byref(out_me),
        ctypes.byref(out_mo), ctypes.byref(out_gc),
    )
    assert ok == 1
    assert out_la.value == pytest.approx(120.0, abs=1e-4)
    assert out_st.value == pytest.approx(0.85, abs=1e-4)
    assert out_me.value == 1
    assert out_gc.value == 1


def test_v310_ram_shm_control_block_and_heartbeat_passthrough(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """v3.10: Lock-free 128-byte RAM SHM control block, monotonic seq, offline clean, & full heartbeat fields."""
    import json
    from colorlab.interface import mark_studio_offline

    lib = _load_ofx_lib()
    ctrl_path = tmp_path / "ctrl_v1.shm"
    json_path = tmp_path / "live_params.json"
    monkeypatch.setenv("CHROMANCE_CTRL_SHM_PATH", str(ctrl_path))
    monkeypatch.setenv("CHROMANCE_BRIDGE_PATH", str(json_path))
    monkeypatch.delenv("EARLY_ONE_BRIDGE_PATH", raising=False)

    r1 = write_live_bridge_params(
        la=63.66,
        y_target=0.18,
        chroma_max=0.18,
        method="VAC",
        mode="object_lstar",
        gamut="chroma_compress",
        strength=1.25,
        skin_protect=0.40,
        view_mode=3,
        fc_mode=3,
        split_enable=True,
        split_pos=0.62,
        split_angle=135.0,
        show_legend=False,
        bypass=True,
        overlay_sync=True,
        input_space="dwg",
        path=json_path,
    )
    assert r1["param_seq"] == 1

    seq = ctypes.c_uint64()
    alive = ctypes.c_int32()
    vmode = ctypes.c_int32()
    fcmode = ctypes.c_int32()
    spen = ctypes.c_int32()
    spang = ctypes.c_float()
    byp = ctypes.c_int32()
    leg = ctypes.c_int32()
    ok = lib.early_one_read_bridge_ext(
        ctypes.byref(seq), ctypes.byref(alive), ctypes.byref(vmode), ctypes.byref(fcmode),
        ctypes.byref(spen), ctypes.byref(spang), ctypes.byref(byp), ctypes.byref(leg),
    )
    assert ok == 1
    assert seq.value == 1
    assert alive.value == 1
    assert vmode.value == 3
    assert fcmode.value == 3
    assert spen.value == 1
    assert spang.value == pytest.approx(135.0, abs=1e-3)
    assert byp.value == 1
    assert leg.value == 0

    # Second write strictly bumps monotonic param_seq -> 2
    r2 = write_live_bridge_params(
        la=100.0, y_target=0.18, chroma_max=0.18, method="VCC", mode="object_lstar",
        gamut="flag_only", strength=1.0, view_mode=0, fc_mode=0, split_enable=False,
        split_angle=0.0, show_legend=True, bypass=False, path=json_path,
    )
    assert r2["param_seq"] == 2
    ok2 = lib.early_one_read_bridge_ext(
        ctypes.byref(seq), ctypes.byref(alive), ctypes.byref(vmode), ctypes.byref(fcmode),
        ctypes.byref(spen), ctypes.byref(spang), ctypes.byref(byp), ctypes.byref(leg),
    )
    assert ok2 == 1 and seq.value == 2 and vmode.value == 0 and byp.value == 0 and leg.value == 1

    # mark_studio_offline() immediately clears studio_alive in RAM SHM
    mark_studio_offline(ctrl_path)
    ok3 = lib.early_one_read_bridge_ext(
        ctypes.byref(seq), ctypes.byref(alive), ctypes.byref(vmode), ctypes.byref(fcmode),
        ctypes.byref(spen), ctypes.byref(spang), ctypes.byref(byp), ctypes.byref(leg),
    )
    assert ok3 == 1 and alive.value == 0  # Falls back cleanly to JSON with studio_alive=0

    # read_ofx_heartbeat() MUST pass through ALL v3.10 telemetry & sync fields!
    hb_path = tmp_path / "hb_v310.json"
    now_s = time.time()
    hb_path.write_text(json.dumps({
        "plugin": "CHROMANCE_OFX", "plugin_version": "3.10.0", "renderer": "Metal GPU",
        "width": 1920, "height": 1080, "timeline_fps": 23.976, "resolve_fps": 24.0,
        "bridge_enabled": True, "bridge_synced": True, "input_space": "dwg",
        "la": 63.66, "strength": 1.25, "skin_protect": 0.4, "method": "VAC", "mode": "object_lstar",
        "gamut_compress": True, "view_mode": 3, "false_color": False, "fc_mode": 3,
        "split_enable": True, "split_pos": 0.62, "split_angle": 135.0,
        "show_legend": False, "bypass": True,
        "applied_bridge_ts": now_s - 0.1, "applied_bridge_seq": 42,
        "last_host_edit_at": now_s - 5.0, "last_render_at": now_s,
    }), encoding="utf-8")
    hb = read_ofx_heartbeat(max_age_sec=5.0, path=hb_path)
    assert hb["connected"] is True
    assert hb["timeline_fps"] == pytest.approx(23.976, abs=1e-3)
    assert hb["view_mode"] == 3
    assert hb["fc_mode"] == 3
    assert hb["split_angle"] == pytest.approx(135.0)
    assert hb["show_legend"] is False
    assert hb["bypass"] is True
    assert hb["applied_bridge_seq"] == 42
    assert hb["applied_bridge_ts"] > 0 and hb["last_host_edit_at"] > 0


def test_v310_ofx_view_mode_oog_mask_bypass_and_sync_contracts() -> None:
    """v3.10: OpenFX 1:1 View Mode (Original / OOG Mask / FC Mode 3), Bypass, & echo-free contracts."""
    from colorlab.studio import STATIC_DIR

    lib = _load_ofx_lib()
    probes = np.array(
        [
            [0.50, 0.50, 0.50, 1.0],   # Neutral gray (in-gamut)
            [0.05, 0.15, 0.95, 1.0],   # Saturated blue (strong HK)
            [-0.08, 0.40, 0.85, 1.0],  # True sRGB OOG (negative linear red)
        ],
        dtype=np.float32,
    )

    # 1. View Mode 1 (Original) -> exact passthrough even at strength=1.0
    out_orig = np.empty_like(probes)
    lib.early_one_process_buffer_view_f32(
        probes.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        out_orig.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        3, 100.0, 1.0, 0, 1, 0, 0, 1,
    )
    assert np.allclose(out_orig, probes, atol=1e-6)

    # 2. Bypass == 1 -> exact passthrough while preserving strength=1.0
    out_byp = np.empty_like(probes)
    lib.early_one_process_buffer_view_f32(
        probes.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        out_byp.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        3, 100.0, 1.0, 0, 0, 0, 1, 1,
    )
    assert np.allclose(out_byp, probes, atol=1e-6)

    # 3. View Mode 3 (OOG Mask) -> gray stays monochrome, negative-R OOG lights up Hot Magenta!
    out_oog = np.empty_like(probes)
    lib.early_one_process_buffer_view_f32(
        probes.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        out_oog.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        3, 100.0, 1.0, 0, 3, 0, 0, 0,
    )
    assert float(np.max(out_oog[0, :3]) - np.min(out_oog[0, :3])) < 1e-4  # neutral stays gray
    assert float(out_oog[2, 0]) > 0.90 and float(out_oog[2, 2]) > 0.50 and float(out_oog[2, 1]) < 0.25

    # 4. FC Mode 3 (Original | HK Map) raw Gamma_orig heatmap on saturated blue
    out_fc3 = np.empty_like(probes)
    lib.early_one_process_buffer_view_f32(
        probes.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        out_fc3.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        3, 100.0, 1.0, 0, 2, 3, 0, 0,
    )
    assert float(np.max(out_fc3[1, :3]) - np.min(out_fc3[1, :3])) > 0.25

    # 5. Architectural contract checks: zero clone-anchor bug, spatial-aware, value-diff anti-echo, ordered push
    ofx_cpp = (ROOT_DIR / "src" / "ofx" / "early_one_ofx.cpp").read_text(encoding="utf-8")
    js = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    assert 'kOfxImageEffectPropNoSpatialAwareness, 0, "false"' in ofx_cpp
    assert "params_match_snapshot(" in ofx_cpp
    assert "inst->lastAppliedBridgeTs = br0.updated_at" not in ofx_cpp
    assert "effectiveInputSpaceCode()" in js
    assert "_flushBridgePush()" in js
    assert "cfg.inputSpace" not in js
    assert 'id="chkShowLegend"' in html


def test_v311_wide_gamut_7space_cpp_vs_cube_lut_parity() -> None:
    """v3.11: Exact 7-space parity (incl. Display P3, Rec.2020, ACEScct Bradford D60->D65) C++ vs Python LUT."""
    from colorlab.export import evaluate_hk_rgb_array

    lib = _load_ofx_lib()
    rng = np.random.default_rng(311)
    probes = rng.uniform(0.18, 0.78, size=(48, 3)).astype(np.float32)
    probes_rgba = np.concatenate([probes, np.ones((48, 1), dtype=np.float32)], axis=1)

    for space_name, space_idx in (
        ("srgb", 0), ("rec709", 1), ("linear", 2), ("dwg", 3),
        ("p3", 4), ("rec2020", 5), ("acescct", 6),
    ):
        py_out = evaluate_hk_rgb_array(
            probes,
            L_a=100.0,
            strength=1.0,
            skin_protect=0.0,
            input_space=space_name,
            method="VCC",
            mode="object_lstar",
            gamut_compress=False,
        )
        cpp_out = np.clip(
            _run_cpp_rgba(
                lib,
                probes_rgba,
                la=100.0,
                strength=1.0,
                input_space=space_idx,
                method=0,
                mode=0,
                gamut_compress=0,
                false_color=0,
            )[:, :3],
            0.0,
            1.0,
        )
        assert float(np.max(np.abs(py_out - cpp_out))) < 2e-4, f"7-space parity mismatch in {space_name}"

    # Verify Display P3 & Rec.2020 working-space-aware gamut_compress parity
    for space_name, space_idx in (("p3", 4), ("rec2020", 5)):
        py_gc = evaluate_hk_rgb_array(
            probes, L_a=100.0, strength=1.0, input_space=space_name, gamut_compress=True,
        )
        cpp_gc = _run_cpp_rgba(
            lib, probes_rgba, la=100.0, strength=1.0, input_space=space_idx, gamut_compress=1,
        )[:, :3]
        assert float(np.max(np.abs(py_gc - cpp_gc))) < 2e-4

    # ACEScct AMPAS S-2016-001 middle gray (0.18 -> 0.4135884) stays strictly neutral & invariant!
    aces_gray = np.array([[0.4135884, 0.4135884, 0.4135884, 1.0]], dtype=np.float32)
    aces_out = _run_cpp_rgba(lib, aces_gray, la=100.0, strength=1.0, input_space=6)
    assert float(np.max(np.abs(aces_out[0, :3] - 0.4135884))) < 2e-5


def test_v311_scene_referred_hdr_not_oog_and_space_mismatch_detector(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """v3.11: Scene-referred HDR neutral Y=5.0 has 0% false OOG + Rec.709-as-DWG triggers SPACE_MISMATCH."""
    import struct
    from colorlab.interface import live_frame as lf
    from colorlab.studio import STATIC_DIR

    lib = _load_ofx_lib()

    # 1. C++ Scene-Linear OOG Mask: neutral HDR Y=5.0 -> Ice Cyan (NOT Hot Magenta!), negative R -> Hot Magenta!
    hdr_probes = np.array(
        [
            [5.0, 5.0, 5.0, 1.0],     # Neutral HDR highlight -> Ice Cyan (in-gamut HDR!)
            [-0.2, 0.6, 0.9, 1.0],    # True chromaticity OOG -> Hot Magenta!
        ],
        dtype=np.float32,
    )
    out_mask = np.empty_like(hdr_probes)
    lib.early_one_process_buffer_view_f32(
        hdr_probes.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        out_mask.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        2, 100.0, 1.0, 2, 3, 0, 0, 0,
    )
    # In Linear space, Ice Cyan sRGB(0.18, 0.85, 1.0) -> B > G > R, while Magenta -> R > B > G
    assert float(out_mask[0, 2]) > float(out_mask[0, 1]) > float(out_mask[0, 0]) + 0.50
    assert float(out_mask[1, 0]) > float(out_mask[1, 2]) > float(out_mask[1, 1]) + 0.15

    # 2. Python analyze_live_video_frame: Scene-Linear neutral HDR Y=5.0 -> srgb_oog_pct == 0.0, hdr_over1_pct == 100.0!
    shm_hdr = tmp_path / "hdr_neutral_v4.shm"
    sw, sh = 16, 10
    rgba16 = np.full((sh, sw, 4), np.float16(5.0), dtype=np.float16)
    rgba16[:, :, 3] = np.float16(1.0)
    now_s = time.time()
    hdr_b = struct.pack(
        lf.SHM_V4_HEADER_FMT,
        b"CHSM", 4, 2, sw, sh, 1920, 1080, 2, lf.SHM_FMT_RGBA16F,
        now_s, int(now_s * 1000.0), 1, os.getpid(),
    )
    shm_hdr.write_bytes(hdr_b + rgba16.tobytes())
    monkeypatch.delenv("CHROMANCE_FRAME_PATH", raising=False)
    monkeypatch.delenv("EARLY_ONE_FRAME_PATH", raising=False)
    monkeypatch.setenv("CHROMANCE_SHM_PATH", str(shm_hdr))

    res_hdr = analyze_live_video_frame(L_a=100.0, require_alive=True, max_alive_age_sec=3.5)
    assert res_hdr["available"] is True
    assert res_hdr["stats"]["srgb_oog_pct"] == 0.0
    assert res_hdr["stats"]["hdr_over1_pct"] == 100.0

    # 3. Rec.709 display-referred frame mistakenly decoded as DWG/DI -> SPACE_MISMATCH_SUSPECTED + rec709 quick fix!
    rec709_frame = np.zeros((sh, sw, 3), dtype=np.float32)
    rec709_frame[:, : sw // 2, :] = [0.28, 0.33, 0.46]  # Rec.709 desert sky
    rec709_frame[:, sw // 2 :, :] = [0.75, 0.69, 0.64]  # Rec.709 bright sand (p95 > 0.60, DI Y > 8!)
    pack10 = (
        (np.rint(rec709_frame[..., 0] * 1023).astype(np.uint32) & 0x3FF)
        | ((np.rint(rec709_frame[..., 1] * 1023).astype(np.uint32) & 0x3FF) << 10)
        | ((np.rint(rec709_frame[..., 2] * 1023).astype(np.uint32) & 0x3FF) << 20)
        | (np.uint32(3) << 30)
    )
    shm_mis = tmp_path / "mismatch_v4.shm"
    hdr_m = struct.pack(
        lf.SHM_V4_HEADER_FMT,
        b"CHSM", 4, 2, sw, sh, 1920, 1080, 3, lf.SHM_FMT_RGB10A2,
        now_s, int(now_s * 1000.0), 1, os.getpid(),
    )
    shm_mis.write_bytes(hdr_m + pack10.tobytes())
    monkeypatch.setenv("CHROMANCE_SHM_PATH", str(shm_mis))

    res_mis = analyze_live_video_frame(L_a=100.0, require_alive=True, max_alive_age_sec=3.5)
    codes = {d["code"] for d in res_mis["diagnostics"]}
    assert "SPACE_MISMATCH_SUSPECTED" in codes
    assert "VIDEO_OOG" not in codes  # Never emit dead sRGB gamut compress button in DWG!
    mis_card = next(d for d in res_mis["diagnostics"] if d["code"] == "SPACE_MISMATCH_SUSPECTED")
    assert mis_card["fix"]["input_space"] == "rec709"

    # 4. Verify WebGL2 Filmic DRT shader & UI toggle exist
    glsl = (STATIC_DIR / "monitor.glsl").read_text(encoding="utf-8")
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    assert "display_render_srgb(" in glsl and "uniform int u_drtEnable;" in glsl
    assert 'id="btnMonDrt"' in html
    assert 'value="acescct"' in html and 'value="p3"' in html and 'value="rec2020"' in html


def test_v312_input_to_output_cst_and_drt_cpp_vs_cube_parity() -> None:
    """v3.12: Input->Output Color Space Transform + C^1 Filmic DRT matches 1:1 between C++ OFX & .cube LUT."""
    from colorlab.export import evaluate_hk_rgb_array, generate_cube_lut_text, suggest_lut_filename

    lib = _load_ofx_lib()
    rng = np.random.default_rng(312)
    probes = rng.uniform(0.15, 0.78, size=(48, 3)).astype(np.float32)
    probes_rgba = np.concatenate([probes, np.ones((48, 1), dtype=np.float32)], axis=1)

    pairs = [
        ("rec2020", 5, "rec709", 1, 1),
        ("p3", 4, "srgb", 0, 1),
        ("dwg", 3, "rec709", 1, 1),
        ("acescct", 6, "rec709", 1, 1),
        ("rec709", 1, "rec2020", 5, 0),
    ]
    for in_name, in_idx, out_name, out_idx, drt in pairs:
        py_out = evaluate_hk_rgb_array(
            probes,
            L_a=100.0,
            strength=1.0,
            input_space=in_name,
            output_space=out_name,
            drt_enable=bool(drt),
            gamut_compress=False,
        )
        cpp_rgba = np.empty_like(probes_rgba)
        lib.early_one_process_buffer_cst_f32(
            probes_rgba.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            cpp_rgba.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            len(probes_rgba), 100.0, 1.0, in_idx, out_idx, drt, 0,
        )
        cpp_out = np.clip(cpp_rgba[:, :3], 0.0, 1.0)
        assert float(np.max(np.abs(py_out - cpp_out))) < 2e-4, f"CST parity mismatch {in_name}->{out_name}"
        # Confirm CST produces a genuine visible difference vs same-space passthrough!
        same_out = evaluate_hk_rgb_array(
            probes, L_a=100.0, strength=1.0, input_space=in_name, output_space="same",
        )
        assert float(np.max(np.abs(py_out - same_out))) > 0.05, f"CST {in_name}->{out_name} had no effect!"

    # Verify filename & .cube header record Input->Output CST cleanly
    fn = suggest_lut_filename(
        L_a=100.0, strength=1.0, skin_protect=0.0, input_space="dwg", output_space="rec709", method="VCC", size=33,
    )
    assert "dwg_to_rec709" in fn
    lut_txt = generate_cube_lut_text(size=17, input_space="rec2020", output_space="rec709", drt_enable=True)
    assert "Space=rec2020->rec709" in lut_txt and "DRT=1" in lut_txt


def test_v312_ram_shm_heartbeat_zero_nap_and_after_view_contracts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """v3.12: 128-byte RAM SHM Heartbeat round-trip, App-Nap immunity, 5-mode View Bar & Output Space UI."""
    import struct
    from colorlab.interface import bridge as br_mod
    from colorlab.studio import STATIC_DIR

    # 1. Verify 128-byte RAM SHM Heartbeat (zero disk I/O!) parses all v3.12 fields cleanly
    hb_shm = tmp_path / "hb_v1.shm"
    monkeypatch.setenv("CHROMANCE_HB_SHM_PATH", str(hb_shm))
    monkeypatch.delenv("CHROMANCE_HEARTBEAT_PATH", raising=False)
    monkeypatch.delenv("EARLY_ONE_HEARTBEAT_PATH", raising=False)
    now_s = time.time()
    flags = (1 << 0) | (1 << 1) | (1 << 2) | (0 << 3) | (1 << 4) | (0 << 5) | (1 << 6) | (1 << 7)
    blob = struct.pack(
        br_mod.HB_SHM_FMT,
        b"CHHB", 1, 8, now_s, now_s - 0.01, 77, 0.0,
        24.0, 24.0, 63.66, 1.0, 0.25, 0.5, 0.0,
        1920, 1080, 5, 1, 0, 0, 0, 0,
        flags, os.getpid(), b"3.12.0\x00\x00\x00\x00\x00\x00",
    )
    assert len(blob) == 128
    hb_shm.write_bytes(blob)

    hb = read_ofx_heartbeat(max_age_sec=5.0)
    assert hb["connected"] is True
    assert hb["plugin_version"] == "3.12.0"
    assert hb["renderer"] == "Metal GPU"
    assert hb["input_space"] == "rec2020"
    assert hb["output_space"] == "rec709"
    assert hb["drt_enable"] is True
    assert hb["applied_bridge_seq"] == 77
    assert hb["split_enable"] is False

    # 2. Verify zero-nap / strict watcher / TCP_NODELAY / 5-mode View Bar contracts
    ofx_cpp = (ROOT_DIR / "src" / "ofx" / "early_one_ofx.cpp").read_text(encoding="utf-8")
    metal_mm = (ROOT_DIR / "src" / "ofx" / "early_one_metal.mm").read_text(encoding="utf-8")
    server_py = (ROOT_DIR / "src" / "colorlab" / "studio" / "server.py").read_text(encoding="utf-8")
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    glsl = (STATIC_DIR / "monitor.glsl").read_text(encoding="utf-8")
    assert "DISPATCH_TIMER_STRICT" in ofx_cpp
    assert "set_macos_live_sync_activity(" in ofx_cpp
    assert "NSActivityLatencyCritical" in metal_mm
    assert "TCP_NODELAY" in server_py
    assert 'id="selOutputSpace"' in html
    assert 'data-v="split"' in html and "After (HK)" in html and "Before | After" in html
    assert "uniform int u_outputSpace;" in glsl


def test_v313_shadow_gamma_after_live_frame_parity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """v3.13 C6 & M21: Shadow roll-off Gamma_after parity in live_frame.py + atomic GPU packet read."""
    import struct
    from colorlab.interface import read_live_frame_gpu_packet
    from colorlab.interface.live_frame import SHM_FMT_RGB10A2, SHM_V4_HEADER_FMT

    shm_path = tmp_path / "shadow_frame_v4.shm"
    monkeypatch.setenv("CHROMANCE_SHM_PATH", str(shm_path))
    monkeypatch.delenv("CHROMANCE_FRAME_PATH", raising=False)
    monkeypatch.delenv("EARLY_ONE_FRAME_PATH", raising=False)

    # Build a 16x16 RGB10A2 v4 SHM frame filled with dark saturated blue sRGB [0.04, 0.04, 0.25]
    # (linear Y ~ 0.0067, right inside the [0.002, 0.018] shadow roll-off transition band).
    w, h = 16, 16
    r10 = int(round(0.04 * 1023.0))
    g10 = int(round(0.04 * 1023.0))
    b10 = int(round(0.25 * 1023.0))
    packed_px = (r10 & 0x3FF) | ((g10 & 0x3FF) << 10) | ((b10 & 0x3FF) << 20) | (3 << 30)
    payload = np.full(w * h, packed_px, dtype="<u4").tobytes()
    now_s = time.time()
    now_ms = int(now_s * 1000.0)
    # SHM_V4_HEADER_FMT = "<4sIQIIIIiIdQII":
    # magic, ver, seq, sw, sh, fw, fh, isp, pfmt, ts, alive_ms, active_inst, host_pid
    hdr = struct.pack(
        SHM_V4_HEADER_FMT,
        b"CHSM", 4, 12, w, h, w, h, 0, SHM_FMT_RGB10A2,
        now_s, now_ms, 1, os.getpid(),
    )
    shm_path.write_bytes(hdr + payload)

    res = analyze_live_video_frame(L_a=100.0, strength=1.0, require_alive=True)
    assert res["available"] is True
    # Before C6 fix, naive g_after = l_after * g_eff / l_orig gave ~0.85 (< 0.90) in shadow band.
    # With 1:1 C++/Metal/GLSL shadow roll-off parity, fully compensated shadow stays ~1.000!
    assert abs(res["stats"]["mean_gamma_after"] - 1.0) < 0.02

    seq, ts, pkt = read_live_frame_gpu_packet(require_alive=True, max_alive_age_sec=5.0)
    assert seq == 12
    assert ts > 0.0
    assert pkt is not None and len(pkt) == 32 + len(payload)


def test_v313_ofx_oog_mask_after_cst_drt_and_delta_lstar_legend() -> None:
    """v3.13 H3, M4 & C5: OOG Mask After-side uses CST+DRT, Delta L* legend & GLSL gamut compress."""
    from colorlab.studio import STATIC_DIR

    lib = _load_ofx_lib()
    # HDR Scene-Linear neutral white [5.0, 5.0, 5.0] -> Output Rec.709 with Filmic DRT ON
    src = np.array([[5.0, 5.0, 5.0, 1.0]], dtype=np.float32)
    dst_before = np.empty_like(src)
    dst_after = np.empty_like(src)

    # after_side = 0 (Before): Scene-Linear Y=5.0 > 1.0 -> Ice Cyan HDR indicator
    lib.early_one_process_buffer_view_cst_f32(
        src.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        dst_before.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        1, 100.0, 1.0, 2, 1, 1, 0, 3, 0, 0,
    )
    # after_side = 1 (After): Filmic DRT brings Y=5.0 inside [0, 1] Rec.709 -> neutral gray (in gamut!)
    lib.early_one_process_buffer_view_cst_f32(
        src.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        dst_after.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
        1, 100.0, 1.0, 2, 1, 1, 0, 3, 0, 1,
    )
    assert np.all(np.isfinite(dst_before)) and np.all(np.isfinite(dst_after))
    assert float(dst_before[0, 2]) > float(dst_before[0, 0]) + 0.30, "Before HDR OOG must flag Ice Cyan"
    after_spread = float(np.max(dst_after[0, :3]) - np.min(dst_after[0, :3]))
    assert after_spread < 0.02, f"After DRT-compressed Rec.709 must be neutral gray, got {dst_after[0, :3]}"

    # M4: Dedicated 6-stop Delta L* legend in both C++ CPU & Metal GPU kernels
    kernel_hpp = (ROOT_DIR / "src" / "ofx" / "early_one_kernel.hpp").read_text(encoding="utf-8")
    metal_mm = (ROOT_DIR / "src" / "ofx" / "early_one_metal.mm").read_text(encoding="utf-8")
    glsl = (STATIC_DIR / "monitor.glsl").read_text(encoding="utf-8")
    assert "kLegendDeltaLstarRgb" in kernel_hpp
    assert "if (fc_mode == 1)" in metal_mm and "float3(0.99f, 0.89f, 0.30f)" in metal_mm
    assert "compute_output_linear_rgb(" in kernel_hpp
    assert "compute_output_linear_rgb(" in metal_mm
    assert "compute_output_linear_rgb(" in glsl


def test_v313_security_crlf_csrf_and_finite_validation() -> None:
    """v3.13 C7, H12, H13 & H15: CRLF sanitization, NaN/Inf HTTP 400, CSRF Origin check & pure /api/state."""
    from email.message import Message
    import io
    from colorlab.calibration import ViewingConditions
    from colorlab.export import suggest_lut_filename
    from colorlab.models import coefficient_k_br
    from colorlab.studio import server as srv_mod

    # C7: CRLF / header injection in LUT filename method is strictly rejected to VCC/VAC
    evil_fn = suggest_lut_filename(
        L_a=100.0, strength=1.0, skin_protect=0.0,
        input_space="srgb", output_space="same",
        method='VCC"\r\nX-Evil: 1', size=33,
    )
    assert "\r" not in evil_fn and "\n" not in evil_fn and '"' not in evil_fn
    assert "_VCC_" in evil_fn

    # H12: NaN/Inf rejected in ViewingConditions and coefficient_k_br
    with pytest.raises(ValueError):
        ViewingConditions(name="Bad", L_white=500.0, surround_ratio=0.2, L_a=float("nan"))
    with pytest.raises(ValueError):
        coefficient_k_br(float("inf"))

    # Socket-free in-process invocation of _ChromanceHandler.do_GET / do_POST
    def _dispatch(method: str, path: str, headers: dict[str, str] | None = None) -> tuple[int, str, bytes]:
        h = object.__new__(srv_mod._ChromanceHandler)
        h.command = method
        h.path = path
        h.request_version = "HTTP/1.1"
        h.requestline = f"{method} {path} HTTP/1.1"
        h.client_address = ("127.0.0.1", 0)
        h.headers = Message()
        for k, v in (headers or {}).items():
            h.headers[k] = v
        h.rfile = io.BytesIO(b"")
        h.wfile = io.BytesIO()
        h._headers_buffer = []
        if method == "POST":
            h.do_POST()
        else:
            h.do_GET()
        raw = h.wfile.getvalue()
        head, _, body = raw.partition(b"\r\n\r\n")
        head_txt = head.decode("iso-8859-1", errors="replace")
        status_code = int(head_txt.split(" ", 2)[1])
        return status_code, head_txt, body

    # 1. H12: NaN parameter returns HTTP 400 JSON error (never crashes or leaks NaN JSON)
    st1, _, _ = _dispatch("GET", "/api/state?la=nan")
    assert st1 == 400

    # 2. C7: CRLF-injected LUT export query produces clean Content-Disposition
    st2, hdr2, _ = _dispatch("GET", "/api/export-lut?size=17&method=VCC%0d%0aSet-Cookie:evil=1")
    assert st2 == 200
    cd_lines = [ln for ln in hdr2.splitlines() if ln.lower().startswith("content-disposition:")]
    assert len(cd_lines) == 1
    assert "Set-Cookie" not in hdr2 and "_VCC_" in cd_lines[0]

    # 3. H15: Cross-origin POST, cross-site Referer & GET on mutating endpoints are blocked
    st3, _, _ = _dispatch("POST", "/api/bridge-push?la=100", {"Origin": "https://evil.example"})
    assert st3 == 403
    st3b, _, _ = _dispatch("POST", "/api/bridge-push?la=100", {"Sec-Fetch-Site": "cross-site"})
    assert st3b == 403
    st3c, _, _ = _dispatch("POST", "/api/bridge-push?la=100", {"Referer": "https://evil.example/pwn"})
    assert st3c == 403
    st_get_push, hdr_405, _ = _dispatch("GET", "/api/bridge-push?la=100")
    assert st_get_push == 405 and "Allow: POST" in hdr_405
    st_get_bak, _, _ = _dispatch("GET", "/api/session/save-backup")
    assert st_get_bak == 405
    st_get_rst, _, _ = _dispatch("GET", "/api/session/reset-clean")
    assert st_get_rst == 405

    # 3b. Malformed or oversized Content-Length returns HTTP 400 / 413 cleanly (no 500 or socket desync)
    st_bad_cl, _, _ = _dispatch("POST", "/api/bridge-push?la=100", {"Content-Length": "not-a-number"})
    assert st_bad_cl == 400
    st_big_cl, _, _ = _dispatch("POST", "/api/bridge-push?la=100", {"Content-Length": "999999"})
    assert st_big_cl == 413

    # 4. H13: GET /api/state is pure read-only and never mutates _ACTIVE_SETTINGS
    before_la = srv_mod._ACTIVE_SETTINGS.get("la")
    st4, _, _ = _dispatch("GET", "/api/state?la=33.3&strength=0.42")
    assert st4 == 200
    assert srv_mod._ACTIVE_SETTINGS.get("la") == before_la


def test_v313_math_edge_cases_black_sampler_hdr_lut_and_constant_chroma() -> None:
    """v3.13 M13, M14, M15 & M16: Black sampler D65 guard, exact black const-chroma, Hellwig Y_b & HDR LUT."""
    from colorlab.calibration import SRGB_OFFICE_20, ViewingConditions
    from colorlab.export import evaluate_hk_rgb_array, generate_cube_lut_text
    from colorlab.interface.sampler import sample_srgb_pixel
    from colorlab.models import evaluate_hellwig_2022

    # M13: Pure black pixel in sampler aligns to D65 axis (Gamma_obj == 1.0, C == 0.0)
    blk = sample_srgb_pixel((0.0, 0.0, 0.0), viewing=BRIGHT_DISPLAY_100)
    assert blk.gamma_obj == pytest.approx(1.0, abs=1e-12)
    assert blk.chroma == pytest.approx(0.0, abs=1e-9)

    # M14: Constant-chroma solver preserves exact black without NaN or chromatic drift
    res_cc = compensate_hk(
        np.array([[0.0, 0.0, 0.0], [0.25, 0.18, 0.06]], dtype=np.float64),
        viewing=BRIGHT_DISPLAY_100,
        mode="constant_chroma",
    )
    assert np.all(np.isfinite(res_cc.xyz_compensated))
    assert np.allclose(res_cc.xyz_compensated[0], 0.0, atol=1e-12)
    assert float(res_cc.xyz_compensated[1, 1]) > 0.0

    # M15: Hellwig 2022 respects viewing.surround_ratio as default Y_b (different surround -> different J_HK)
    probe = np.array([[0.28, 0.18, 0.05]], dtype=np.float64)
    custom_vc = ViewingConditions(name="Dim 10%", L_white=200.0, surround_ratio=0.10, L_a=20.0)
    hw_default = evaluate_hellwig_2022(probe, viewing=custom_vc)
    hw_explicit = evaluate_hellwig_2022(probe, viewing=custom_vc, y_b=10.0)
    hw_20pct = evaluate_hellwig_2022(probe, viewing=SRGB_OFFICE_20)
    assert np.allclose(hw_default.J_HK, hw_explicit.J_HK, atol=1e-12)
    assert not np.allclose(hw_default.J_HK, hw_20pct.J_HK, atol=1e-3)

    # M16: evaluate_hk_rgb_array preserves HDR (> 1.0) when clip_output=False (default),
    # while generate_cube_lut_text clamps LUT entries cleanly to [0, 1].
    hdr_in = np.array([[2.5, 2.5, 2.5]], dtype=np.float32)
    hdr_out = evaluate_hk_rgb_array(hdr_in, input_space="linear", strength=0.0)
    assert np.allclose(hdr_out, 2.5, atol=1e-6)
    cube_txt = generate_cube_lut_text(size=17, input_space="linear", strength=0.0)
    data_vals = [
        float(tok)
        for line in cube_txt.splitlines()
        if line and not line.startswith("#") and not line.startswith(("TITLE", "LUT_", "DOMAIN_"))
        for tok in line.split()
    ]
    assert min(data_vals) >= 0.0 and max(data_vals) <= 1.0


def test_v313_oss_hygiene_and_hardening_contracts() -> None:
    """v3.13 C1, C2, C9, H1, H2, H8, H9 & M15: OSS cleanliness & C++/Metal/Swift/WebGL2 safety contracts."""
    from colorlab.studio import STATIC_DIR

    # C9: MIT LICENSE, .gitignore ignores Chromance.app/, pyproject.toml slim & versioned 3.13.0
    lic = (ROOT_DIR / "LICENSE").read_text(encoding="utf-8")
    gi = (ROOT_DIR / ".gitignore").read_text(encoding="utf-8")
    pp = (ROOT_DIR / "pyproject.toml").read_text(encoding="utf-8")
    assert "MIT License" in lic
    assert "Chromance.app/" in gi
    assert 'version = "3.14.0"' in pp
    assert "opencv-python" not in pp and "jupyterlab" not in pp

    # H8: Zero hardcoded personal home path in runtime/build source files
    import re
    home_path_re = re.compile(r"/Users/[A-Za-z0-9._-]+/")
    for rel in (
        "src/macos/ChromanceApp.swift",
        "scripts/generate_app_icon.py",
        "src/colorlab/studio/server.py",
        "chromance_studio.py",
        "docs/CHROMANCE_SUNUM.md",
    ):
        txt = (ROOT_DIR / rel).read_text(encoding="utf-8")
        assert not home_path_re.search(txt), f"Hardcoded macOS user path found in {rel}"

    # C1/C2/H1/H2/H9/M15 safety contracts
    ofx_cpp = (ROOT_DIR / "src" / "ofx" / "early_one_ofx.cpp").read_text(encoding="utf-8")
    metal_mm = (ROOT_DIR / "src" / "ofx" / "early_one_metal.mm").read_text(encoding="utf-8")
    bridge_hpp = (ROOT_DIR / "src" / "ofx" / "early_one_bridge.hpp").read_text(encoding="utf-8")
    swift_src = (ROOT_DIR / "src" / "macos" / "ChromanceApp.swift").read_text(encoding="utf-8")
    app_js = (STATIC_DIR / "app.js").read_text(encoding="utf-8")

    assert "InstanceHandleBox" in ofx_cpp and "br.overlay_sync == 0" in ofx_cpp
    assert "cleanup_metal_resources(" in ofx_cpp and "cleanup_metal_resources()" in metal_mm
    assert "drain_async_bridge_tasks()" in ofx_cpp and "drain_async_bridge_tasks()" in bridge_hpp
    assert "LockedBox" in swift_src and "resolveProjectRoot(" in swift_src
    assert "webglcontextlost" in app_js and "PUSH_SENT_TIMES" in app_js


def test_v314_bilingual_en_tr_diagnostics_and_ui_contracts() -> None:
    """v3.14: Full English & Turkish localization parity across Smart Diagnostics, Studio UI & Swift app."""
    import re
    from colorlab.studio import STATIC_DIR

    # 1. Verify diagnose_live_frame produces clean native English (zero Turkish diacritics) & Turkish
    rgb_sdr = np.full((16, 16, 3), [0.85, 0.20, 0.80], dtype=np.float32)
    stats_hi = {
        "mean_gamma": 1.18,
        "max_gamma": 1.42,
        "high_hk_pct": 42.0,
        "dominant_hue_deg": 310.0,
        "srgb_oog_pct": 18.0,
        "p3_oog_pct": 4.0,
        "p95_y": 3.5,
        "max_y": 15.0,
    }
    tr_turkish_chars = re.compile(r"[ğüşıöçĞÜŞİÖÇ]")
    for isp in (0, 3):
        diags_en = diagnose_live_frame(
            rgb_raw=rgb_sdr, input_space=isp, stats=stats_hi, skin_pct=15.0, lang="en"
        )
        diags_tr = diagnose_live_frame(
            rgb_raw=rgb_sdr, input_space=isp, stats=stats_hi, skin_pct=15.0, lang="tr"
        )
        assert [d["code"] for d in diags_en] == [d["code"] for d in diags_tr]
        assert len(diags_en) >= 2
        for d in diags_en:
            combined = f"{d['title']} {d['detail']} {(d.get('fix') or {}).get('label', '')}"
            assert not tr_turkish_chars.search(combined), f"Turkish character leaked in EN diagnostic: {combined}"

    # 2. Verify Studio HTML, JS I18N & Swift bilingual switcher contracts
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    app_js = (STATIC_DIR / "app.js").read_text(encoding="utf-8")
    swift_src = (ROOT_DIR / "src" / "macos" / "ChromanceApp.swift").read_text(encoding="utf-8")
    assert 'id="langSwitch"' in html and 'data-lang="en"' in html and 'data-lang="tr"' in html
    assert "const I18N = {" in app_js and "function applyLanguage(" in app_js
    assert 'action: "setLanguage"' in app_js and 'action == "setLanguage"' in swift_src

    # 3. Verify EVERY data-i18n / data-i18n-title key referenced in index.html exists in BOTH I18N.en & I18N.tr
    i18n_keys = set(re.findall(r'data-i18n(?:-title)?="([^"]+)"', html))
    assert len(i18n_keys) >= 50
    for k in sorted(i18n_keys):
        assert app_js.count(f"{k}:") >= 2, f"Missing EN or TR translation for key '{k}' in app.js"











