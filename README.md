# Chromance

**Real-Time Helmholtz–Kohlrausch (HK) Perceptual Lightness Compensation, Color-Space Studio & OpenFX 1.4 Plugin for DaVinci Resolve (Free & Studio) and Nuke**

[![Version](https://img.shields.io/badge/version-v3.14.0--beta-4ea1ff.svg)](CHANGELOG.md)
[![License: MIT](https://img.shields.io/badge/License-MIT-34d378.svg)](LICENSE)
[![Platform](https://img.shields.io/badge/macOS-Apple%20Silicon%2013%2B-black.svg)](#installation-macos-apple-silicon)
[![OpenFX](https://img.shields.io/badge/OpenFX-1.4%20Metal%20GPU%20%2B%20CPU-f0b429.svg)](#architecture)
[![Tests](https://img.shields.io/badge/tests-86%2F86%20passing-34d378.svg)](#verification--tests)

> **Bilingual Interface (`EN | TR`):** Instant zero-reload **English / Türkçe** switcher in the top bar (auto-detects macOS locale).  
> **Türkçe teknik tarihçe & mimari dokümantasyon:** [`docs/README_TR.md`](docs/README_TR.md) · [`docs/CHROMANCE_SUNUM.md`](docs/CHROMANCE_SUNUM.md)

---

## Why Chromance?

Highly saturated colors—especially deep blues, magentas, and reds—appear **significantly brighter than neutral grays of identical physical luminance ($Y$)**. This perceptual phenomenon is the **Helmholtz–Kohlrausch (HK) effect**.

In grading suites, VFX pipelines, and broadcast monitors, physical luminance scopes ($Y$, IRE, Rec.709 Luma) are blind to HK brightness lift. **Chromance** measures and compensates the HK effect in real time using calibrated color appearance models (**Nayatani 1997** & **Hellwig–Fairchild 2022**), directly inside **DaVinci Resolve Free & Studio** and **Nuke** via an **Apple Silicon Metal GPU OpenFX 1.4** plugin paired with a live native macOS broadcast monitor (`Chromance.app`).

---

## Key Features (`v3.14.0-beta`)

- **Works in DaVinci Resolve Free, Resolve Studio & Nuke:** Native OpenFX 1.4 C++17 + Apple Silicon Metal GPU plugin (no Studio-only DCTL restriction).
- **Exact Perceptual Math (Single Source of Truth):**
  - **Nayatani (1997)** object-color VCC / VAC models with exact CIE $L^*$ inverse ($L^*_{\text{comp}} = L^* / \Gamma_{\text{obj}}$) — avoiding the ~+40.4% luminance overshoot of naive linear `XYZ / Γ` scaling — plus Eq. 15 luminous ratio and constant-chroma Oklab solver.
  - **Hellwig & Fairchild (2022)** CAM16-HK comparison curve, SymPy analytical proofs, and SciPy `brentq` solver verification.
- **Full 7×7 Input → Output CST + $C^1$ Filmic DRT (1:1 Parity):**
  - `sRGB (IEC 61966-2-1)` · `Rec.709 (Gamma 2.4)` · `Linear Rec.709 / sRGB` · `DaVinci Wide Gamut / Intermediate` · `Display P3` · `Rec.2020 (Gamma 2.4)` · `ACEScct (AP1 D60→D65 Bradford)`.
  - Identical math across **Metal GPU**, **4-thread SMP CPU**, **WebGL2 Monitor**, and **33³ `.cube` 3D LUT** export.
- **Zero-Disk `<50 ms` Live Bidirectional Sync:**
  - Lock-free POSIX RAM `mmap` video streaming (`960×540` 10-bit `RGB10A2` & unclamped HDR `RGBA16F` at host timeline FPS), 128-byte Control SHM, and 128-byte Heartbeat SHM.
  - App-Nap immune (`NSActivityLatencyCritical`) with 4 ms `DISPATCH_TIMER_STRICT` watcher and Value-Diff echo immunity.
- **Professional Grading & Metrology Tools:**
  - **5-Mode View Bar:** `Original` · `Before | After` (360° rotatable Split wipe) · `After (HK)` · `HK False-Color` (4 modes including single-scale residual $\Gamma$ and bidirectional $\Delta L^*$) · `OOG Mask` (separating true chromaticity OOG from scene-referred HDR $Y > 1$).
  - **Skin-Tone Protection:** Narrow CIE $u'v'$ I-Line mask ($\theta \approx +33.5^\circ$, $\sigma = 14.3^\circ$) preserving natural facial luminance.
  - **3 Live Scopes:** CIE 1976 $(u', v')$ / CIE 1931 $(x, y)$ horseshoe + video cloud, 360° Oklab polar vectorscope, and live $\Gamma$ histogram / perceptual $L^*$ vs $L^*_{\text{eq}}$ waveform.
  - **Smart Scene Diagnostics:** Automatic detection of color-space mismatches (e.g., Rec.709 decoded as DWG), high-HK hotspots, OOG pixels, and skin tones with 1-click fixes.
  - **Instant A/B Slots & 1-Click 33³ `.cube` 3D LUT Export.**

---

## Architecture

```mermaid
flowchart LR
    Resolve["DaVinci Resolve / Nuke<br/>Chromance.ofx (Metal GPU + 4-Thread CPU)"] -->|"960×540 RGB10A2 / RGBA16F<br/>POSIX mmap SHM v4 Seqlock"| Py["Python colorlab Backend<br/>/api/video-stream · SSE · /api/export-lut"]
    Py -->|"Persistent Binary Stream<br/>Ping-Pong Buffers"| App["Chromance.app (Swift 6 + WKWebView)<br/>WebGL2 16:9 Monitor + 3 Live Scopes"]
    App -->|"Single-Flight POST<br/>0.02 ms Monotonic seq++"| Ctrl["128-Byte RAM mmap Control SHM<br/>/tmp/chromance_ctrl_v1.shm"]
    Ctrl -->|"4 ms Strict GCD Watcher<br/>Value-Diff Echo Immunity"| Resolve
```

---

## Installation (macOS Apple Silicon)

### Requirements
- **macOS 13.0+** on **Apple Silicon (ARM64)**
- **Xcode Command Line Tools** (`xcode-select --install`)
- **Python 3.9+** and [`uv`](https://docs.astral.sh/uv/) (recommended) or `pip`
- **DaVinci Resolve 18/19/20 (Free or Studio)** or **Nuke**

### Quick Install — 1-Click Installer (Recommended)

No manual `sudo` paths required! Either **double-click `Install Chromance.command`** in Finder, or run:

```bash
git clone https://github.com/fckcolor/colorlab chromance
cd chromance
./install.sh
```

`./install.sh` automatically sets up `.venv` (via `uv` or `python3 -m venv`), compiles & signs `Chromance.ofx.bundle` and `Chromance.app`, asks once via the standard macOS administrator dialog to install the OpenFX plugin into `/Library/OFX/Plugins/`, and launches **Chromance.app**.

### Pre-Built OpenFX Installer (`.pkg`)
If you only want to install the DaVinci Resolve / Nuke OpenFX plugin with zero Terminal commands, download **`Chromance-OFX-v3.14.0-beta-macOS-arm64.pkg`** from this repository's **GitHub Releases** page and double-click it (right-click → **Open** if macOS Gatekeeper prompts for the ad-hoc Beta build).

### Manual Step-by-Step Build (Advanced)

```bash
uv sync --extra dev --extra tools
./scripts/build_ofx_plugin.sh
sudo ./scripts/build_ofx_plugin.sh --install-only
./scripts/build_macos_app.sh
open Chromance.app
```

> **Browser-only mode (no `.app` build needed):**
> ```bash
> .venv/bin/python chromance_studio.py
> ```

### Using Inside DaVinci Resolve
1. Restart DaVinci Resolve after installing `Chromance.ofx.bundle`.
2. Open the **Color** page, add a serial node, and drag **Effects → Open FX → Chromance → Chromance HK** onto the node.
3. Open `Chromance.app` — live timeline-FPS video streaming, scopes, and `<50 ms` bidirectional sync activate automatically (even while paused!).

> **Note on Beta Code Signing:** Pre-built `.zip` assets in GitHub Releases are ad-hoc signed (`codesign -s -`). If macOS Gatekeeper flags a downloaded beta binary, build from source above or run `xattr -dr com.apple.quarantine Chromance.app` after verifying `SHA256SUMS.txt`.

---

## Keyboard Shortcuts

| Key | Action |
| :--- | :--- |
| `1` `2` `3` `4` `5` | `Original` · `Before \| After` · `After (HK)` · `HK False-Color` · `OOG Mask` |
| `B` | Toggle HK Bypass (`0%` ↔ active) |
| `F` / `Shift+F` | Toggle False-Color / Cycle False-Color mode (`Residual Γ` · `ΔL*` · `Map\|Comp` · `Orig\|Map`) |
| `S` / `W` / `X` | Toggle Split A/B · Cycle direction (`0° / 90° / 45° / 135°`) · Flip sides (`+180°`) |
| `[` `]` / `←` `→` / `0` | Rotate split angle `±15°` · Nudge split `±5%` · Center `50%` |
| `↑` `↓` (`Shift`) | HK Strength `±5%` (`±1%`) |
| `K` / `G` / `O` | Cycle Skin Protection · Soft Gamut Protect · Mirror overlays to Resolve |
| `L` / `Space` / `E` | Grading ↔ Lab mode · Lock/unlock pixel readout · Export 33³ `.cube` LUT |
| `Alt+1` / `Alt+2` | Recall A/B memory slots (double-click button to save) |
| `R` / `?` | Reset all parameters · Open shortcuts overlay |

---

## Verification & Tests

```bash
# Run all 86 scientific, symbolic, GPU parity, RAM SHM, CST/DRT, i18n & security tests
.venv/bin/pytest -v

# Run the native ARM64 OpenFX 1.4 C ABI host harness
./build/ofx_host_harness ./build/Chromance.ofx.bundle/Contents/MacOS/Chromance.ofx

# Validate frontend JS syntax via macOS JavaScriptCore
/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc -e 'checkSyntax("src/colorlab/studio/static/app.js"); print("JSC_SYNTAX_OK");'
```

---

## Scientific References

1. **Nayatani, Y. (1997).** *Simple estimation methods for the Helmholtz–Kohlrausch effect.* Color Research & Application, 22(6), 385–401.
2. **Hellwig, L., Stolitzka, D., & Fairchild, M. D. (2022).** *Extending CIECAM02 and CAM16 for the Helmholtz–Kohlrausch effect.* Color Research & Application, 47(5), 1096–1104.
3. **IEC 61966-2-1:1999** (Exact piecewise sRGB OETF/EOTF) & **CIE 1931 $2^\circ$ Standard Observer / D65**.
4. **Ottosson, B. (2020).** *A perceptual color space for image processing (Oklab).*

---

## License

Released under the [MIT License](LICENSE). Contributions are welcome — see [CONTRIBUTING.md](CONTRIBUTING.md).






## Download

https://github.com/fckcolor/colorlab/releases

