"""Headless multi-angle PNG renderer & self-contained 3D HTML viewer generator.

Usage:
  python3 render_build.py <build.json> --out-dir <dir> [--html <viewer.html>] [--width 960 --height 720]
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

_HERE = Path(__file__).resolve().parent
ASSETS_DIR = (_HERE / "assets") if (_HERE / "assets").exists() else (_HERE.parent / "assets")
THREE_JS_PATH = ASSETS_DIR / "three.min.js"
TEMPLATE_PATH = ASSETS_DIR / "viewer_template.html"
ATLAS_PATH = ASSETS_DIR / "gtnh_textures.json"


def build_html(build_json_str: str) -> str:
    three_js = THREE_JS_PATH.read_text(encoding="utf-8")
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    atlas_json = ATLAS_PATH.read_text(encoding="utf-8") if ATLAS_PATH.exists() else "{}"
    html = template.replace("/*__THREE_JS__*/", three_js, 1)
    html = html.replace("/*__ATLAS_TEXTURES__*/{}", atlas_json, 1)
    html = html.replace("/*__BUILD_JSON__*/null", build_json_str, 1)
    return html


def make_contact_sheet(images: List[Tuple[str, Path]], out_path: Path, cols: int = 3) -> None:
    if not images:
        return
    opened = [(label, Image.open(p).convert("RGB")) for label, p in images]
    tw, th = 640, 480
    rows = (len(opened) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * th), (20, 24, 33))
    draw = ImageDraw.Draw(sheet)

    for i, (label, img) in enumerate(opened):
        r, c = divmod(i, cols)
        resized = img.resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(resized, (c * tw, r * th))
        # Label badge
        x0, y0 = c * tw + 10, r * th + 10
        draw.rectangle([x0 - 4, y0 - 2, x0 + len(label) * 7 + 8, y0 + 18], fill=(15, 19, 28))
        draw.text((x0 + 2, y0 + 2), label, fill=(240, 245, 255))

    sheet.save(out_path)


def render_views(
    build_json_path: Path,
    out_dir: Path,
    html_out: Path | None = None,
    width: int = 960,
    height: int = 720,
    cutaway_y: int | None = None,
    compare_stages: bool = False,
    tod: str = "noon",
) -> List[Path]:
    build_json_str = build_json_path.read_text(encoding="utf-8")
    data = json.loads(build_json_str)
    H = data["dimensions"]["height"]
    has_complex = bool(data.get("complex"))
    html = build_html(build_json_str)

    out_dir.mkdir(parents=True, exist_ok=True)
    if html_out is not None:
        html_out.parent.mkdir(parents=True, exist_ok=True)
        html_out.write_text(html, encoding="utf-8")

    # Write temp HTML for Playwright (avoids data-URL size limits)
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as tf:
        tf.write(html)
        tmp_html = Path(tf.name)

    rendered: List[Tuple[str, Path]] = []
    stage_shots: List[Tuple[str, Path]] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                executable_path="/usr/bin/google-chrome",
                args=[
                    "--use-gl=angle",
                    "--use-angle=swiftshader",
                    "--enable-webgl",
                    "--ignore-gpu-blocklist",
                ],
            )
            page = browser.new_page(viewport={"width": width, "height": height})
            page.goto(f"file://{tmp_html}")
            page.wait_for_function("() => window.MCViewer !== undefined")
            page.evaluate("() => window.MCViewer.setHeadless(true)")

            def snap(label: str, filename: str, target_list: List[Tuple[str, Path]] = rendered) -> None:
                page.evaluate("() => window.MCViewer.renderNow()")
                dest = out_dir / filename
                page.screenshot(path=str(dest))
                target_list.append((label, dest))

    # 1. Iso Front (selected time-of-day, with chunk grid)
            page.evaluate(f"() => {{ window.MCViewer.setStageMode('all'); window.MCViewer.setTimeOfDay({json.dumps(tod)}); window.MCViewer.setChunkGrid(true); window.MCViewer.setSlice({H - 1}, false); window.MCViewer.setPreset('iso_front'); }}")
            snap(f"Iso Front ({tod.title()})", "iso_front.png")

            # 2. Iso Back
            page.evaluate("() => { window.MCViewer.setPreset('iso_back'); }")
            snap("Iso Back", "iso_back.png")

            # 3. Front Elevation
            page.evaluate("() => { window.MCViewer.setChunkGrid(false); window.MCViewer.setPreset('elev_front'); }")
            snap("Front Elevation", "elev_front.png")

            # 4. Side Elevation
            page.evaluate("() => { window.MCViewer.setPreset('elev_side'); }")
            snap("Side Elevation", "elev_side.png")

            # 5. Cutaway Floorplan
            cy = cutaway_y if cutaway_y is not None else min(H - 1, max(2, H // 3))
            page.evaluate(f"() => {{ window.MCViewer.setTimeOfDay('noon'); window.MCViewer.setChunkGrid(true); window.MCViewer.setSlice({cy}, false); window.MCViewer.setPreset('top'); }}")
            snap(f"Floorplan (Y<= {cy})", "plan_cutaway.png")

            # 6. Custom cameras at full height (Golden Hour on first, Dusk on rest)
            page.evaluate(f"() => {{ window.MCViewer.setChunkGrid(false); window.MCViewer.setSlice({H - 1}, false); }}")
            custom_cams = list((data.get("cameras") or {}).keys())
            for ci, cname in enumerate(custom_cams):
                cam_tod = "golden" if (ci == 0 and tod == "noon") else ("dusk" if tod != "dusk" else "golden")
                page.evaluate(f"() => {{ window.MCViewer.setTimeOfDay({json.dumps(cam_tod)}); window.MCViewer.setPreset({json.dumps(cname)}); }}")
                snap(f"Cam: {cname} ({cam_tod.title()})", f"cam_{cname}.png")

            # If no custom cameras, render Iso Front at Golden Hour & Dusk
            if not custom_cams:
                page.evaluate("() => { window.MCViewer.setTimeOfDay('golden'); window.MCViewer.setPreset('iso_front'); }")
                snap("Iso Front (Golden)", "iso_golden.png")

            # 7. Optional Stage 1 vs Combined vs Stage 2 Focus comparison sheet
            if compare_stages and has_complex:
                page.evaluate(f"() => {{ window.MCViewer.setTimeOfDay('noon'); window.MCViewer.setChunkGrid(true); window.MCViewer.setSlice({H - 1}, false); window.MCViewer.setPreset('iso_front'); }}")
                page.evaluate("() => window.MCViewer.setStageMode('stage1')")
                snap("Stage 1: Shell Only", "stage1_shell.png", stage_shots)
                page.evaluate("() => window.MCViewer.setStageMode('all')")
                snap("Stage 1 + 2: Combined", "stage_all.png", stage_shots)
                page.evaluate("() => window.MCViewer.setStageMode('stage2_focus')")
                snap("Stage 2 Focus (Ghosted Shell)", "stage2_focus.png", stage_shots)

            browser.close()
    finally:
        if tmp_html.exists():
            tmp_html.unlink()

    sheet_path = out_dir / "overview.png"
    make_contact_sheet(rendered, sheet_path, cols=3)
    outputs = [sheet_path] + [p for _, p in rendered]
    if stage_shots:
        cmp_path = out_dir / "stage1_vs_stage2.png"
        make_contact_sheet(stage_shots, cmp_path, cols=3)
        outputs.append(cmp_path)
    return outputs


def main() -> None:
    ap = argparse.ArgumentParser(description="Render a build.json into multi-angle PNGs and optional 3D HTML viewer.")
    ap.add_argument("build_json", type=Path)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--html", type=Path, default=None, help="Optional path for self-contained interactive 3D HTML viewer.")
    ap.add_argument("--width", type=int, default=960)
    ap.add_argument("--height", type=int, default=720)
    ap.add_argument("--cutaway-y", type=int, default=None)
    ap.add_argument("--compare-stages", action="store_true", help="Render Stage 1 vs Combined vs Stage 2 Focus comparison sheet.")
    ap.add_argument("--tod", choices=["noon", "golden", "dusk", "overcast"], default="noon", help="Time-of-day atmosphere preset.")
    args = ap.parse_args()

    paths = render_views(args.build_json, args.out_dir, args.html, args.width, args.height, args.cutaway_y, args.compare_stages, tod=args.tod)
    for p in paths:
        print(p)


if __name__ == "__main__":
    main()
