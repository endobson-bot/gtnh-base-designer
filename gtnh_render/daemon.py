"""Headless GTNH 2.9.2 render daemon launcher & beauty-shot client.

Usage:
  python3 daemon.py run-daemon         # Runs GTNH in foreground (use with IsDaemon=True)
  python3 daemon.py wait-ready         # Blocks until RenderBridge writes ready.json
  python3 daemon.py render <build.json> <schematic> --out-dir <dir> [--wait-frames 35]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

from PIL import Image, ImageDraw

REPO_ROOT = Path(__file__).resolve().parent.parent
RUNTIME_DIR = REPO_ROOT / ".gtnh_runtime"
BRIDGE_DIR = RUNTIME_DIR / "bridge"
SPEC_PATH = RUNTIME_DIR / "launch_spec.json"
LOG_PATH = RUNTIME_DIR / "gtnh.log"


def look_at_yaw_pitch(pos: Tuple[float, float, float], target: Tuple[float, float, float]) -> Tuple[float, float]:
    """Convert (pos, target) in Minecraft coords (+X East, +Y Up, +Z South) to MC (yaw, pitch) degrees."""
    dx = target[0] - pos[0]
    dy = target[1] - pos[1]
    dz = target[2] - pos[2]
    horiz = math.hypot(dx, dz)
    yaw = math.degrees(math.atan2(-dx, dz))
    pitch = -math.degrees(math.atan2(dy, max(1e-6, horiz)))
    return float(yaw), float(pitch)


def run_daemon(world_name: str = "render_studio") -> int:
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    BRIDGE_DIR.mkdir(parents=True, exist_ok=True)
    for f in ("ready.json", "request.json", "response.json"):
        p = BRIDGE_DIR / f
        if p.exists():
            p.unlink()

    env = os.environ.copy()
    xdg_data = RUNTIME_DIR / "xdg_data"
    xdg_data.mkdir(parents=True, exist_ok=True)
    env.setdefault("XDG_DATA_HOME", str(xdg_data))
    env["LIBGL_ALWAYS_SOFTWARE"] = "1"
    env["GALLIUM_DRIVER"] = "llvmpipe"
    env["LP_NUM_THREADS"] = "4"
    env["MESA_GL_VERSION_OVERRIDE"] = "4.5"
    env["MESA_GLSL_VERSION_OVERRIDE"] = "450"

    cmd = [
        "xvfb-run", "-a", "-s", "-screen 0 1280x720x24 -ac +extension GLX +render -noreset",
        "java",
        "-Xms2G", "-Xmx6G",
        "-XX:+UseG1GC",
        f"-Dgtnh.bridge.dir={BRIDGE_DIR}",
        f"-Dgtnh.bridge.world={world_name}",
        "-Dorg.lwjgl.opengl.Display.allowSoftwareOpenGL=true",
        *spec["jvm_args"],
        "-cp", ":".join(spec["classpath"]),
        spec["main_class"],
        *spec["game_args"],
    ]

    print(f"Launching GTNH 2.9.2 headless daemon (world={world_name})... Log: {LOG_PATH}", flush=True)
    with open(LOG_PATH, "w", encoding="utf-8") as logf:
        proc = subprocess.Popen(cmd, cwd=spec["mc_dir"], env=env, stdout=logf, stderr=subprocess.STDOUT)
        return proc.wait()


def wait_ready(timeout_s: int = 420) -> bool:
    ready_file = BRIDGE_DIR / "ready.json"
    t0 = time.time()
    while time.time() - t0 < timeout_s:
        if ready_file.exists():
            print("GTNH RenderBridge READY:", ready_file.read_text(encoding="utf-8"))
            return True
        time.sleep(3)
    print(f"Timed out after {timeout_s}s waiting for {ready_file}", file=sys.stderr)
    return False


def render_job(
    build_json: Path,
    schematic_path: Path,
    out_dir: Path,
    origin: Tuple[int, int, int] = (0, 4, 0),
    wait_frames: int = 35,
    times: List[Tuple[str, int]] = (("day", 5000), ("sunset", 12600)),
    timeout_s: int = 600,
    skip_air: bool = False,
    clear_box: Any = "auto",
) -> List[Path]:
    data = json.loads(build_json.read_text(encoding="utf-8"))
    ox, oy, oz = origin
    W = data["dimensions"]["width"]
    H = data["dimensions"]["height"]
    L = data["dimensions"]["length"]

    cameras: List[Dict[str, Any]] = []
    raw_cams = data.get("cameras") or {}
    if not raw_cams:
        raw_cams = {
            "exterior_iso": {"pos": [W + 10.0, H * 0.9, L + 10.0], "target": [W / 2.0, H * 0.4, L / 2.0], "fov": 60.0},
        }

    for cname, cam in raw_cams.items():
        px, py, pz = cam["pos"][0] + ox, cam["pos"][1] + oy, cam["pos"][2] + oz
        tx, ty, tz = cam["target"][0] + ox, cam["target"][1] + oy, cam["target"][2] + oz
        yaw, pitch = look_at_yaw_pitch((px, py, pz), (tx, ty, tz))
        for tlabel, tval in times:
            cameras.append({
                "name": f"{cname}_{tlabel}",
                "x": px, "y": py, "z": pz,
                "yaw": yaw, "pitch": pitch,
                "fov": float(cam.get("fov", 70.0)),
                "time": int(tval),
                "wait_frames": int(wait_frames),
            })

    out_dir.mkdir(parents=True, exist_ok=True)
    resp_file = BRIDGE_DIR / "response.json"
    if resp_file.exists():
        resp_file.unlink()

    if clear_box == "auto":
        cbox = [ox - 4, oy, oz - 4, ox + W + 4, oy + H + 8, oz + L + 4]
    else:
        cbox = clear_box

    req = {
        "schematic": str(schematic_path.resolve()),
        "origin": [ox, oy, oz],
        "clear_box": cbox,
        "skip_air": bool(skip_air),
        "post_paste_ticks": 12 if data.get("complex") else 4,
        "out_dir": str(out_dir.resolve()),
        "cameras": cameras,
    }
    tmp = BRIDGE_DIR / "request.json.tmp"
    tmp.write_text(json.dumps(req, indent=2), encoding="utf-8")
    tmp.replace(BRIDGE_DIR / "request.json")
    print(f"Submitted render job with {len(cameras)} shots -> waiting for response...", flush=True)

    t0 = time.time()
    while time.time() - t0 < timeout_s:
        if resp_file.exists():
            resp = json.loads(resp_file.read_text(encoding="utf-8"))
            if not resp.get("ok"):
                raise RuntimeError(f"RenderBridge error: {resp.get('error')}")
            imgs = [Path(p) for p in resp.get("images", [])]
            _make_sheet(imgs, out_dir / "beauty_sheet.png")
            print(f"Captured {len(imgs)} beauty shots in {time.time() - t0:.1f}s!")
            return imgs
        time.sleep(2)
    raise TimeoutError(f"Timed out after {timeout_s}s waiting for GTNH render response")


def _make_sheet(images: List[Path], out_path: Path, cols: int = 2) -> None:
    existing = [p for p in images if p.exists()]
    if not existing:
        return
    tw, th = 640, 360
    rows = (len(existing) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * th), (15, 18, 24))
    draw = ImageDraw.Draw(sheet)
    for i, p in enumerate(existing):
        r, c = divmod(i, cols)
        im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        sheet.paste(im, (c * tw, r * th))
        label = p.stem
        x0, y0 = c * tw + 10, r * th + 10
        draw.rectangle([x0 - 4, y0 - 2, x0 + len(label) * 7 + 8, y0 + 18], fill=(12, 16, 22))
        draw.text((x0 + 2, y0 + 2), label, fill=(245, 248, 255))
    sheet.save(out_path)


def render_two_stage_comparison(
    build_json: Path,
    stage1_schematic: Path,
    full_schematic: Path,
    out_dir: Path,
    wait_frames: int = 35,
    timeout_s: int = 600,
    origin: Tuple[int, int, int] = (0, 4, 0),
    skip_air: bool = False,
    clear_box: Any = "auto",
) -> Path:
    """Render Stage 1 shell vs Stage 1+2 full schematics back-to-back and assemble a side-by-side comparison sheet."""
    s1_imgs = render_job(
        build_json, stage1_schematic, out_dir / "stage1",
        origin=origin, wait_frames=wait_frames, timeout_s=timeout_s,
        skip_air=skip_air, clear_box=clear_box,
    )
    full_imgs = render_job(
        build_json, full_schematic, out_dir / "full",
        origin=origin, wait_frames=wait_frames, timeout_s=timeout_s,
        skip_air=skip_air, clear_box=clear_box,
    )
    paired: List[Path] = []
    for a, b in zip(s1_imgs, full_imgs):
        paired.extend([a, b])
    cmp_path = out_dir / "stage1_vs_full_beauty.png"
    _make_sheet(paired, cmp_path, cols=2)
    return cmp_path


def dump_blocks(out_path: Path, timeout_s: int = 180) -> Path:
    """Request the warm RenderBridge daemon to dump every registered GTNH block + meta variant."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    resp_file = BRIDGE_DIR / "response.json"
    if resp_file.exists():
        resp_file.unlink()

    req = {
        "action": "dump_blocks",
        "dump_out": str(out_path.resolve()),
    }
    tmp = BRIDGE_DIR / "request.json.tmp"
    tmp.write_text(json.dumps(req, indent=2), encoding="utf-8")
    tmp.replace(BRIDGE_DIR / "request.json")
    print(f"Submitted dump_blocks job -> {out_path} ...", flush=True)

    t0 = time.time()
    while time.time() - t0 < timeout_s:
        if resp_file.exists():
            resp = json.loads(resp_file.read_text(encoding="utf-8"))
            if not resp.get("ok"):
                raise RuntimeError(f"RenderBridge dump_blocks error: {resp.get('error')}")
            print(f"Dumped {resp.get('count', '?')} block variants to {resp.get('dump_out')} in {time.time() - t0:.1f}s!")
            return Path(resp["dump_out"])
        time.sleep(1)
    raise TimeoutError(f"Timed out after {timeout_s}s waiting for GTNH dump_blocks response")


def _parse_origin(s: str) -> Tuple[int, int, int]:
    parts = [int(p.strip()) for p in s.split(",")]
    if len(parts) != 3:
        raise argparse.ArgumentTypeError("origin must be X,Y,Z")
    return (parts[0], parts[1], parts[2])


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    rd = sub.add_parser("run-daemon")
    rd.add_argument("--world", default="render_studio", help="Save folder name inside saves/")
    w = sub.add_parser("wait-ready")
    w.add_argument("--timeout", type=int, default=420)
    r = sub.add_parser("render")
    r.add_argument("build_json", type=Path)
    r.add_argument("schematic", type=Path)
    r.add_argument("--out-dir", type=Path, required=True)
    r.add_argument("--origin", type=_parse_origin, default=(0, 4, 0))
    r.add_argument("--skip-air", action="store_true")
    r.add_argument("--no-clear", action="store_true")
    r.add_argument("--wait-frames", type=int, default=35)
    r.add_argument("--timeout", type=int, default=600)
    c = sub.add_parser("compare-stages")
    c.add_argument("build_json", type=Path)
    c.add_argument("stage1_schematic", type=Path)
    c.add_argument("full_schematic", type=Path)
    c.add_argument("--out-dir", type=Path, required=True)
    c.add_argument("--origin", type=_parse_origin, default=(0, 4, 0))
    c.add_argument("--skip-air", action="store_true")
    c.add_argument("--no-clear", action="store_true")
    c.add_argument("--wait-frames", type=int, default=35)
    c.add_argument("--timeout", type=int, default=600)
    db = sub.add_parser("dump-blocks", help="Dump full GTNH block registry (mc_name, meta, icon, light, shape, has_te)")
    db.add_argument("--out", type=Path, default=RUNTIME_DIR / "block_registry_dump.json")
    db.add_argument("--timeout", type=int, default=180)
    args = ap.parse_args()

    if args.cmd == "run-daemon":
        sys.exit(run_daemon(world_name=args.world))
    elif args.cmd == "wait-ready":
        sys.exit(0 if wait_ready(args.timeout) else 1)
    elif args.cmd == "render":
        render_job(
            args.build_json, args.schematic, args.out_dir,
            origin=args.origin, wait_frames=args.wait_frames, timeout_s=args.timeout,
            skip_air=args.skip_air, clear_box=None if args.no_clear else "auto",
        )
    elif args.cmd == "compare-stages":
        cmp = render_two_stage_comparison(
            args.build_json, args.stage1_schematic, args.full_schematic, args.out_dir,
            wait_frames=args.wait_frames, timeout_s=args.timeout,
            origin=args.origin, skip_air=args.skip_air, clear_box=None if args.no_clear else "auto",
        )
        print(f"Saved two-stage beauty comparison: {cmp}")
    elif args.cmd == "dump-blocks":
        dump_blocks(args.out, timeout_s=args.timeout)


if __name__ == "__main__":
    main()
