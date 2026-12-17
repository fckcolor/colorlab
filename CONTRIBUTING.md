# Contributing to Chromance

Thank you for your interest in contributing to **Chromance**!

## Development Setup (macOS Apple Silicon)

```bash
uv sync --extra dev --extra tools
./scripts/build_ofx_plugin.sh
./scripts/build_macos_app.sh
.venv/bin/pytest -v
```

## Engineering Invariants (Please Keep Intact)

1. **Single Source of Truth:** Color-science constants (CIE 1931 $2^\circ$ D65, 7×7 gamut matrices, Nayatani 1997 VCC/VAC coefficients, $C^1$ Filmic DRT) must stay 1:1 synchronized across:
   - Python (`src/colorlab/`)
   - OpenFX C++17 (`src/ofx/early_one_kernel.hpp`)
   - Apple Metal GPU (`src/ofx/early_one_metal.mm`)
   - WebGL2 (`src/colorlab/studio/static/monitor.glsl`)
   - 3D `.cube` LUT export (`src/colorlab/export/cube_lut.py`)
2. **Zero Compiler & Test Warnings:** C++17 (`-Wall -Wextra`), Metal MRC, Swift 6 (`-swift-version 6`), and `pytest -v` must all pass with zero warnings.
3. **Zero Disk I/O on Hot Paths:** Live video frames, control blocks, and heartbeats use lock-free RAM `mmap` SHM seqlocks — never write temporary PNGs or synchronous per-frame disk files.
4. **Bilingual Parity (`EN | TR`):** Every new UI label, tooltip, or Smart Diagnostic card must include both English and Turkish strings (`I18N.en` / `I18N.tr`, `live_frame.py`, and `ChromanceApp.swift`).
5. **Security:** Mutating HTTP endpoints on `127.0.0.1` must be `POST`-only with `_is_trusted_origin()` CSRF checks, strict finite numeric validation, and no `innerHTML` with untrusted strings.

## Pull Request Checklist

- [ ] `.venv/bin/pytest -v` passes (`0` failures, `0` warnings)
- [ ] `./scripts/build_ofx_plugin.sh` compiles with `0` warnings and passes `./build/ofx_host_harness`
- [ ] `./scripts/build_macos_app.sh` compiles with `0` Swift 6 warnings
- [ ] `jsc` syntax check passes on `src/colorlab/studio/static/app.js`
- [ ] Regression test added for bug fixes or new math/UI features
