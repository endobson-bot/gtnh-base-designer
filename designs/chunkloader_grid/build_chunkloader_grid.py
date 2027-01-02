#!/usr/bin/env python3
"""Parametric generator for the Y=16 underground dual Personal Anchor chunkloading grid.

Produces two GTNH 1.7.10 Schematica schematics:
  - chunkloader_core_y16.schematic : 6-pair core grid (12 Personal Anchors, 54 chunks)
  - chunkloader_full_y16.schematic : 8-pair full grid (16 Personal Anchors, 69 chunks,
                                     adding North Mob Farm and East House/Apiaries)

Each anchor pocket sits cleanly at Y=15..17 in solid rock (verified cave/lava-free at Y=16
against the live Overworld backup) with:
  - Y=15 : 3x3 Stone Brick pad + central Glowstone (light level 15, mob-proof)
  - Y=16 : [Personal Anchor A] - [Ender Chest] - [Personal Anchor B] (all inside center chunk)
  - Y=17 : 3x EnderIO Conduit Bundle linking the Ender Chest to both Personal Anchors
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "dsl"))

from mc_dsl import Build  # noqa: E402

Y_FLOOR = 15
Y_ANCHOR = 16
Y_CONDUIT = 17

CORE_SPOTS = [
    ("A1", -1, 0, "NW CropsNH"),
    ("A2", 2, 0, "NE CropsNH & Trees"),
    ("A3", -1, 3, "West Factory & Thaumcraft"),
    ("A4", 2, 3, "East Factory & Smeltery"),
    ("A5", -1, 6, "SW Factory & Solars"),
    ("A6", 2, 6, "SE Tanks & Alvearies"),
]

EXTRA_SPOTS = [
    ("A7", 0, -2, "North Mob Farm / XP Obelisks"),
    ("A8", 5, 4, "East House & Apiaries"),
]


def build_grid(name: str, spots: list[tuple[str, int, int, str]]) -> tuple[Build, tuple[int, int, int]]:
    centers = [(label, cx, cz, cx * 16 + 8, cz * 16 + 8, desc) for label, cx, cz, desc in spots]
    origin_x = min(ax - 1 for _, _, _, ax, _, _ in centers)
    origin_y = Y_FLOOR
    origin_z = min(az - 1 for _, _, _, _, az, _ in centers)

    b = Build(
        name,
        palette={
            "pad": "stone_brick",
            "light": "glowstone",
            "anchor": "Railcraft:machine.alpha:2",
            "ender_chest": "EnderStorage:enderChest:0",
            "conduit": "EnderIO:blockConduitBundle:0",
        },
    )

    for _, _, _, ax, az, _ in centers:
        lx = ax - origin_x
        lz = az - origin_z

        # Y=15 (local y=0): 3x3 Stone Brick floor pad with central Glowstone
        b.fill(lx - 1, 0, lz - 1, lx + 1, 0, lz + 1, "@pad")
        b.set(lx, 0, lz, "@light")

        # Y=16 (local y=1): Player A Personal Anchor | Ender Chest | Player B Personal Anchor
        b.set(lx - 1, 1, lz, "@anchor")
        b.set(lx, 1, lz, "@ender_chest")
        b.set(lx + 1, 1, lz, "@anchor")

        # Y=17 (local y=2): Item Conduit bridge from Ender Chest to both Personal Anchors
        b.fill(lx - 1, 2, lz, lx + 1, 2, lz, "@conduit")

    return b, (origin_x, origin_y, origin_z)


def update_coordinates_json(coords_path: Path, entries: dict[str, tuple[int, int, int]]) -> None:
    data = json.loads(coords_path.read_text(encoding="utf-8"))
    coords = data.setdefault("Coordinates", {})
    for key, (x, y, z) in entries.items():
        coords[key] = {
            "X": x,
            "Y": y,
            "Z": z,
            "RotationX": 0,
            "Rotation": 0,
            "RotationZ": 0,
            "FlipX": 0,
            "FlipY": 0,
            "FlipZ": 0,
        }
    coords_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    design_dir = Path(__file__).resolve().parent
    schem_dir = design_dir / "schematics"
    schem_dir.mkdir(parents=True, exist_ok=True)

    dropin_dir = REPO_ROOT / "designs" / "schematics" / "chunkloader_grid"
    dropin_dir.mkdir(parents=True, exist_ok=True)

    variants = [
        ("chunkloader_core_y16", CORE_SPOTS),
        ("chunkloader_full_y16", CORE_SPOTS + EXTRA_SPOTS),
    ]

    meta_out: dict[str, object] = {
        "name": "Underground Y=16 Dual Personal Anchor Chunkloading Grid",
        "anchor_y": Y_ANCHOR,
        "variants": {},
    }
    coord_entries: dict[str, tuple[int, int, int]] = {}

    for vname, spots in variants:
        b, origin = build_grid(vname, spots)
        out_schem = schem_dir / f"{vname}.schematic"
        b.export_schematic(str(out_schem))
        shutil.copy2(out_schem, dropin_dir / f"{vname}.schematic")

        bom = b.bom()
        total_blocks = sum(item["count"] for item in bom)
        coord_entries[vname] = origin
        meta_out["variants"][vname] = {
            "origin": list(origin),
            "spots": len(spots),
            "personal_anchors": len(spots) * 2,
            "chunks_covered": len({
                (cx + dx, cz + dz)
                for _, cx, cz, _ in spots
                for dx in (-1, 0, 1)
                for dz in (-1, 0, 1)
            }),
            "total_blocks": total_blocks,
            "bom": bom,
            "schematic": str(out_schem.relative_to(REPO_ROOT)),
        }
        print(f"Exported {vname}: origin={origin}, blocks={total_blocks}")
        for item in bom:
            print(f"  - {item}")

    (design_dir / "paste_meta.json").write_text(json.dumps(meta_out, indent=2) + "\n", encoding="utf-8")
    update_coordinates_json(REPO_ROOT / "designs" / "schematics" / "Coordinates.json", coord_entries)
    print("Updated paste_meta.json and designs/schematics/Coordinates.json")


if __name__ == "__main__":
    main()
