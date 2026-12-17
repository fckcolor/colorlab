# Changelog

All notable changes to **Chromance** are documented here.

## [3.14.0-beta] — 2026-12-16 (First Public GitHub Beta)
### Added
- **Full Bilingual Localization (`EN | TR`):** Zero-reload language switcher in the Studio top bar with automatic locale detection and `localStorage` persistence. Localizes all UI controls, tooltips, 360° Split/HUD badges, False-Color/OOG legends, keyboard shortcuts modal, all 7 Smart Scene Diagnostic cards + 1-click fixes (`live_frame.py`), and native Swift 6 macOS menus & dialogs (`ChromanceApp.swift`).
- **GitHub Open-Source Release Infrastructure:** International English `README.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, MIT `LICENSE`, GitHub Actions CI workflow, and issue templates.
- **Bilingual Regression Coverage:** Expanded suite to **86/86 passing tests** (`test_v314_bilingual_en_tr_diagnostics_and_ui_contracts`).

## [3.13.0] — 2026-12-16 (Full Codebase Audit & Hardening)
### Fixed & Hardened
- **OpenFX C++17 & Metal GPU:** `std::shared_ptr<InstanceData>` (`InstanceHandleBox`) + per-instance `paramMutex`; `RTLD_NODELETE` GCD pin & full Metal/async-JSON drain on `kOfxActionUnload`; device-keyed Metal pipeline cache; `MTLCommandBufferStatusCompleted` & RAII `InflightGroupGuard`; shared `frame_shm_write_mutex()`; `write_hb_shm` mutex ordering & `fstat` control-SHM guard; `overlay_sync == 0` clean output enforcement; `OOG Mask` After-side CST+DRT parity & 6-stop `ΔL*` legend.
- **WebGL2 & Studio UI:** Unified `compute_output_linear_rgb()` (fixes `u_gamutCompress` when `!cstActive`); `evaluateXyzSample()` CST+DRT swatch parity; DOM `e.detail` A/B slot double-click; `webglcontextlost`/`restored` recovery; real RTT tracking (`PUSH_SENT_TIMES`); safe DOM rendering (zero `innerHTML` injection); responsive header wrapping.
- **Python Backend & Security:** `live_frame.py` shadow roll-off `Γ_after` 1:1 parity & atomic `read_live_frame_gpu_packet()`; `POST`-only mutating endpoints (`405` on `GET`), `Origin`/`Sec-Fetch-Site`/`Referer` CSRF protection (`403`), `Content-Length` validation (`400`/`413`), strict CRLF-safe LUT filename whitelists, `NaN`/`Inf` rejection (`400`), read-only `/api/state`, fd-leak-free `mmap`, and unclipped HDR `evaluate_hk_rgb_array()`.
- **Swift 6 & Packaging:** Thread-safe `LockedBox`, bounded `SIGTERM/SIGKILL` shutdown, UTF-8-safe stderr decoding, portable `resolveProjectRoot()`, zero hardcoded user paths, and slim 27-package `uv.lock`.

## [3.12.0] — 2026-12-16
- Full **7×7 Input → Output CST + $C^1$ Filmic DRT** across Metal GPU, CPU, WebGL2, and `.cube` LUT.
- Zero-Nap `<50 ms` sync (`NSActivityLatencyCritical`, 4 ms `DISPATCH_TIMER_STRICT`, 128-byte RAM Heartbeat SHM, `TCP_NODELAY`).
- 5-Mode View Bar (`Original` · `Before | After` · `After (HK)` · `HK False-Color` · `OOG Mask`).

## [3.11.0] — 2026-12-16
- Expanded all engines to 7 working spaces (`sRGB`, `Rec.709`, `Linear`, `DaVinci Wide Gamut / Int.`, `Display P3`, `Rec.2020`, `ACEScct AP1 D60→D65 Bradford`), Filmic DRT preview, and `SPACE_MISMATCH_SUSPECTED` detector.

## [3.0.0 – 3.10.0] — 2026-12-14 to 2026-12-16
- Rebranded from Early One to **Chromance**; built lock-free POSIX `mmap` SHM v4 (`960×540` 10-bit `RGB10A2` & HDR `RGBA16F`), WebGL2 GPU monitor, 128-byte Control SHM, Value-Diff echo immunity, 360° rotatable Split wipe, metrology single-scale False-Color, narrow I-Line Skin-Tone Protection, 33³ `.cube` LUT export, A/B memory slots, and live $L^*_{\text{eq}}$ Waveform scope.

## [0.1.0 – 2.1.0] — 2026-12-14
- Validated Nayatani (1997) & Hellwig (2022) Python `colorlab` core (SymPy + SciPy), IEC 61966-2-1 piecewise sRGB, constant-$Y$ radial gamut compression, native Swift 6 Cocoa + WKWebView app, and OpenFX 1.4 Apple Metal GPU plugin.
