#!/usr/bin/env python3
"""CLI for fetching, inspecting, surveying, and exporting GTNH world snapshots.

Usage:
  python3 world_sync/world_cli.py inspect <world_dir> [--dim 0] [--hotspots 10]
  python3 world_sync/world_cli.py survey <world_dir> --box X1,Y1,Z1,X2,Y2,Z2 [--dim 0] [--out survey.json]
  python3 world_sync/world_cli.py export <world_dir> --box X1,Y1,Z1,X2,Y2,Z2 --out-dir <dir> [--name base] [--dim 0] [--schematic] [--render]
  python3 world_sync/world_cli.py fetch-gdrive --folder-id <id> --out-dir <dir> [--file-name latest.tar.gz]
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tarfile
import zipfile
from pathlib import Path
from typing import List, Optional, Tuple

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from anvil_reader import WorldSave, parse_nbt_bytes  # noqa: E402


def _parse_box(spec: str) -> Tuple[int, int, int, int, int, int]:
    parts = [int(p.strip()) for p in spec.split(",")]
    if len(parts) != 6:
        raise argparse.ArgumentTypeError("Expected 6 comma-separated integers: X1,Y1,Z1,X2,Y2,Z2")
    return parts[0], parts[1], parts[2], parts[3], parts[4], parts[5]


def cmd_inspect(args: argparse.Namespace) -> int:
    ws = WorldSave(args.world_dir)
    dims = ws.list_dimensions()
    regions = ws.list_regions(args.dim)
    chunks = ws.list_chunks(args.dim)

    players = []
    pdata_dir = ws.root / "playerdata"
    if pdata_dir.is_dir():
        for p in sorted(pdata_dir.glob("*.dat")):
            try:
                nbt = parse_nbt_bytes(p.read_bytes())
                pos = [round(float(x), 1) for x in nbt.get("Pos", [])]
                bed = (
                    [int(nbt["SpawnX"]), int(nbt["SpawnY"]), int(nbt["SpawnZ"])]
                    if all(k in nbt for k in ("SpawnX", "SpawnY", "SpawnZ"))
                    else None
                )
                players.append(
                    {
                        "uuid": p.stem,
                        "dim": int(nbt.get("Dimension", 0)),
                        "pos": pos,
                        "bed_spawn": bed,
                    }
                )
            except Exception:
                continue

    summary = {
        "world_dir": str(ws.root),
        "level_info": ws.level_info,
        "dimensions": dims,
        "players": players,
        "inspected_dim": args.dim,
        "region_files_count": len(regions),
        "populated_chunks": len(chunks),
    }
    if chunks:
        cxs = [c[0] for c in chunks]
        czs = [c[1] for c in chunks]
        summary["chunk_bounds"] = {
            "min_chunk": [min(cxs), min(czs)],
            "max_chunk": [max(cxs), max(czs)],
            "min_block": [min(cxs) * 16, min(czs) * 16],
            "max_block": [max(cxs) * 16 + 15, max(czs) * 16 + 15],
        }

    if args.hotspots > 0 and chunks:
        # Rank chunks by InhabitedTime to help auto-locate the player's base
        ranked: List[Tuple[int, int, int, int]] = []
        for cx, cz in chunks:
            ch = ws.read_chunk(cx, cz, dim=args.dim)
            if ch is not None and ch.inhabited_time > 0:
                ranked.append((ch.inhabited_time, cx, cz, len(ch.tile_entities)))
        ranked.sort(reverse=True)
        summary["most_inhabited_chunks"] = [
            {
                "chunk": [cx, cz],
                "block_center": [cx * 16 + 8, cz * 16 + 8],
                "inhabited_ticks": inh,
                "inhabited_hours": round(inh / 72000.0, 2),
                "tile_entities": te_cnt,
            }
            for inh, cx, cz, te_cnt in ranked[: args.hotspots]
        ]

    print(json.dumps(summary, indent=2))
    return 0


def cmd_survey(args: argparse.Namespace) -> int:
    ws = WorldSave(args.world_dir)
    x1, y1, z1, x2, y2, z2 = _parse_box(args.box)
    region = ws.extract_region(x1, y1, z1, x2, y2, z2, dim=args.dim, name=args.name)
    report = region.survey_report()
    text = json.dumps(report, indent=2)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"Wrote survey report to {args.out}")
    else:
        print(text)
    return 0


def cmd_export(args: argparse.Namespace) -> int:
    ws = WorldSave(args.world_dir)
    x1, y1, z1, x2, y2, z2 = _parse_box(args.box)
    skip = set(s.strip() for s in args.skip.split(",") if s.strip()) if args.skip else None
    region = ws.extract_region(x1, y1, z1, x2, y2, z2, dim=args.dim, name=args.name, skip_blocks=skip)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    json_path = out_dir / f"{args.name}.json"
    region.save_designer_json(json_path)

    result = {
        "json": str(json_path),
        "survey": region.survey_report(),
    }

    if args.schematic:
        schem_path = out_dir / f"{args.name}.schematic"
        result["schematic"] = region.export_schematic(schem_path)

    if args.render:
        render_script = _REPO_ROOT / "renderer" / "render_build.py"
        three_dir = out_dir / "three_renders"
        html_path = out_dir / f"{args.name}_viewer.html"
        cmd = [
            sys.executable,
            str(render_script),
            str(json_path),
            "--out-dir",
            str(three_dir),
            "--html",
            str(html_path),
        ]
        subprocess.run(cmd, check=True)
        result["renders_dir"] = str(three_dir)
        result["viewer_html"] = str(html_path)

    print(json.dumps(result, indent=2))
    return 0


def _extract_archive(archive_path: Path, extract_dir: Path) -> Path:
    """Safely extract .zip, .tar.gz, or .tgz and return the directory containing level.dat."""
    extract_dir.mkdir(parents=True, exist_ok=True)
    resolved_root = extract_dir.resolve()

    if archive_path.suffix == ".zip":
        with zipfile.ZipFile(archive_path, "r") as zf:
            for info in zf.infolist():
                target = (extract_dir / info.filename).resolve()
                if not str(target).startswith(str(resolved_root)):
                    raise ValueError(f"Unsafe path in zip archive: {info.filename}")
            zf.extractall(extract_dir)
    else:
        with tarfile.open(archive_path, "r:*") as tf:
            for member in tf.getmembers():
                target = (extract_dir / member.name).resolve()
                if not str(target).startswith(str(resolved_root)):
                    raise ValueError(f"Unsafe path in tar archive: {member.name}")
            tf.extractall(extract_dir, filter="data")

    # Locate level.dat (may be at root or inside a subfolder like World/)
    if (extract_dir / "level.dat").exists():
        return extract_dir
    for p in sorted(extract_dir.rglob("level.dat")):
        return p.parent
    return extract_dir


def cmd_fetch_gdrive(args: argparse.Namespace) -> int:
    """Download and extract a world snapshot (.zip/.tar.gz/.tgz) from Google Drive by file ID or folder ID."""
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.file_id:
        info_proc = subprocess.run(
            ["gdrive", "readonly", "info", args.file_id, "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        chosen = json.loads(info_proc.stdout)
        file_id = chosen["id"]
        file_name = chosen.get("name", f"{file_id}.zip")
    elif args.folder_id:
        ls_proc = subprocess.run(
            ["gdrive", "readonly", "ls", args.folder_id, "--max", "50", "--json"],
            capture_output=True,
            text=True,
            check=True,
        )
        items = json.loads(ls_proc.stdout)
        if isinstance(items, dict):
            items = items.get("files", [])

        candidates = [
            it
            for it in items
            if isinstance(it, dict)
            and (
                (args.file_name and it.get("name") == args.file_name)
                or (not args.file_name and str(it.get("name", "")).endswith((".zip", ".tar.gz", ".tgz")))
            )
        ]
        if not candidates:
            raise SystemExit(f"No matching snapshot archive (.zip/.tar.gz/.tgz) found in Drive folder {args.folder_id}")

        candidates.sort(key=lambda x: str(x.get("modifiedTime", "")), reverse=True)
        chosen = candidates[0]
        file_id = chosen["id"]
        file_name = chosen["name"]
    else:
        raise SystemExit("Provide either --file-id or --folder-id")

    archive_dest = out_dir / file_name
    subprocess.run(
        ["gdrive", "readonly", "download", file_id, "--out", str(archive_dest)],
        check=True,
    )

    world_dir = _extract_archive(archive_dest, out_dir / "world")

    print(
        json.dumps(
            {
                "downloaded_file": file_name,
                "file_id": file_id,
                "modified_time": chosen.get("modifiedTime"),
                "extracted_world_dir": str(world_dir),
            },
            indent=2,
        )
    )
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="GTNH World Snapshot CLI (read-only)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_ins = sub.add_parser("inspect", help="Inspect world metadata, dimensions, players, and base hotspots")
    p_ins.add_argument("world_dir", help="Path to extracted world snapshot directory")
    p_ins.add_argument("--dim", type=int, default=0, help="Dimension ID (0=Overworld, -1=Nether, etc.)")
    p_ins.add_argument("--hotspots", type=int, default=10, help="Top N most-inhabited chunks to report (0 to skip)")
    p_ins.set_defaults(func=cmd_inspect)

    p_sur = sub.add_parser("survey", help="Survey terrain, biomes, lighting, and blocks in a 3D bounding box")
    p_sur.add_argument("world_dir", help="Path to extracted world snapshot directory")
    p_sur.add_argument("--box", required=True, help="World bounding box: X1,Y1,Z1,X2,Y2,Z2")
    p_sur.add_argument("--dim", type=int, default=0, help="Dimension ID")
    p_sur.add_argument("--name", default="base_survey", help="Survey label")
    p_sur.add_argument("--out", default=None, help="Optional output JSON path")
    p_sur.set_defaults(func=cmd_survey)

    p_exp = sub.add_parser("export", help="Export a 3D region to gtnh-base-designer JSON, .schematic, and 3D viewer")
    p_exp.add_argument("world_dir", help="Path to extracted world snapshot directory")
    p_exp.add_argument("--box", required=True, help="World bounding box: X1,Y1,Z1,X2,Y2,Z2")
    p_exp.add_argument("--out-dir", required=True, help="Output directory")
    p_exp.add_argument("--name", default="base_extract", help="Export name")
    p_exp.add_argument("--dim", type=int, default=0, help="Dimension ID")
    p_exp.add_argument("--skip", default="", help="Comma-separated block names to omit (e.g. minecraft:tallgrass)")
    p_exp.add_argument("--schematic", action="store_true", help="Also export GTNH 1.7.10 .schematic")
    p_exp.add_argument("--render", action="store_true", help="Also run Three.js renderer + 3D HTML viewer")
    p_exp.set_defaults(func=cmd_export)

    p_fetch = sub.add_parser("fetch-gdrive", help="Fetch & extract a snapshot archive (.zip/.tar.gz) from Google Drive")
    p_fetch.add_argument("--file-id", default=None, help="Google Drive file ID (recommended with drive.file scope)")
    p_fetch.add_argument("--folder-id", default=None, help="Google Drive folder ID")
    p_fetch.add_argument("--out-dir", required=True, help="Local directory to download & extract into")
    p_fetch.add_argument("--file-name", default=None, help="Exact archive filename when using --folder-id")
    p_fetch.set_defaults(func=cmd_fetch_gdrive)

    raw_argv = list(sys.argv[1:] if argv is None else argv)
    norm_argv: List[str] = []
    i = 0
    while i < len(raw_argv):
        if raw_argv[i] == "--box" and i + 1 < len(raw_argv) and raw_argv[i + 1].startswith("-"):
            norm_argv.append(f"--box={raw_argv[i + 1]}")
            i += 2
        else:
            norm_argv.append(raw_argv[i])
            i += 1

    args = parser.parse_args(norm_argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
