"""Generate a crisp macOS AppIcon.icns for Chromance.app."""

from __future__ import annotations

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from colorlab.core import oklab_to_xyz, oklch_to_oklab, scale_xyz_to_luminance, xyz_to_linear_srgb
from colorlab.calibration import srgb_oetf


def render_icon_1024() -> Image.Image:
    size = 1024
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    cx = cy = size / 2.0
    dx = (xx - cx) / (size / 2.0)
    dy = -(yy - cy) / (size / 2.0)
    r = np.hypot(dx, dy)
    angle_deg = (np.degrees(np.arctan2(dy, dx)) + 360.0) % 360.0

    # Deep grading-suite dark background with subtle radial vignette
    bg_r = np.clip(18.0 + 18.0 * (1.0 - np.clip(r, 0.0, 1.0)), 12.0, 38.0)
    bg_g = np.clip(22.0 + 22.0 * (1.0 - np.clip(r, 0.0, 1.0)), 16.0, 46.0)
    bg_b = np.clip(30.0 + 28.0 * (1.0 - np.clip(r, 0.0, 1.0)), 22.0, 60.0)
    canvas = np.stack([bg_r, bg_g, bg_b], axis=-1)

    # Vivid 360° Oklab color ring (inner radius 0.42 -> outer radius 0.72)
    ring_inner, ring_outer = 0.41, 0.73
    aa = 0.012
    ring_mask = np.clip((r - (ring_inner - aa)) / (2 * aa), 0.0, 1.0) * np.clip(
        ((ring_outer + aa) - r) / (2 * aa), 0.0, 1.0
    )

    # Sample vivid Oklab spectrum along the ring (with gentle radial chroma gradient)
    chroma = 0.145 + 0.035 * np.clip((r - ring_inner) / (ring_outer - ring_inner), 0.0, 1.0)
    oklch = np.stack([np.full_like(angle_deg, 0.68), chroma, angle_deg], axis=-1)
    xyz = scale_xyz_to_luminance(oklab_to_xyz(oklch_to_oklab(oklch)), y_target=0.28)
    srgb = srgb_oetf(np.clip(xyz_to_linear_srgb(xyz), 0.0, 1.0)) * 255.0

    # Split-wipe contrast hint: slightly darker HK-compensated right half inside ring
    hk_darken = np.where(dx > 0.0, 0.84, 1.0)[..., np.newaxis]
    srgb = srgb * hk_darken

    canvas = canvas * (1.0 - ring_mask[..., np.newaxis]) + srgb * ring_mask[..., np.newaxis]

    # Subtle outer metallic rim around the ring
    rim_mask = np.exp(-(((r - ring_outer) / 0.008) ** 2)) * 0.45
    canvas = np.clip(canvas + rim_mask[..., np.newaxis] * 255.0, 0, 255)

    # Inner dark optical lens core + glowing D65 center crosshair
    inner_rim = np.exp(-(((r - ring_inner) / 0.008) ** 2)) * 0.35
    canvas = np.clip(canvas + inner_rim[..., np.newaxis] * 255.0, 0, 255)

    # macOS rounded squircle alpha mask (22.3% corner radius)
    img = Image.fromarray(canvas.astype(np.uint8)).convert("RGBA")
    mask = Image.new("L", (size, size), 0)
    mdraw = ImageDraw.Draw(mask)
    pad = 48
    mdraw.rounded_rectangle([pad, pad, size - pad, size - pad], radius=212, fill=255)
    img.putalpha(mask)

    # Draw precision split-line, crosshair & subtle border
    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad], radius=212, outline=(72, 92, 120, 180), width=8
    )
    # Vertical HK split divider inside the ring
    draw.line([(cx, cy - 374), (cx, cy + 374)], fill=(88, 166, 255, 225), width=7)
    # Center D65 precision reticle
    draw.ellipse([cx - 56, cy - 56, cx + 56, cy + 56], outline=(230, 237, 243, 220), width=7)
    draw.line([(cx - 92, cy), (cx + 92, cy)], fill=(230, 237, 243, 210), width=6)
    draw.ellipse([cx - 14, cy - 14, cx + 14, cy + 14], fill=(88, 166, 255, 255))
    return img


def build_icns(output_icns: Path, preview_png: Path | None = None) -> None:
    master = render_icon_1024()
    if preview_png is not None:
        master.resize((512, 512), Image.Resampling.LANCZOS).save(preview_png)

    output_icns.parent.mkdir(parents=True, exist_ok=True)
    master.save(
        output_icns,
        format="ICNS",
        sizes=[(16, 16), (32, 32), (64, 64), (128, 128), (256, 256), (512, 512), (1024, 1024)],
    )
    print(f"Generated {output_icns} ({output_icns.stat().st_size:,} bytes)")


if __name__ == "__main__":
    repo_root = Path(__file__).resolve().parents[1]
    build_icns(repo_root / "Chromance.app/Contents/Resources/AppIcon.icns")
