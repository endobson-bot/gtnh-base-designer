#!/usr/bin/env python3
"""Parametric generator for the Y=16 underground dual Personal Anchor tunnel grid.

Uses EnderIO Item Conduits (no Ender Chests required) routed along the tunnel ceiling
(Y=18) from a central vertical riser + OpenBlocks Elevator shaft at (16, 15..98, 56).

Produces two GTNH 1.7.10 Schematica schematics:
  - chunkloader_core_y16.schematic : 6-pair H-grid (12 Personal Anchors, 54 chunks)
  - chunkloader_full_y16.schematic : 8-pair grid (16 Personal Anchors, 69 chunks,
                                     adding North Mob Farm and East House/Apiaries)

Vertical shaft notes (verified against GTNH OpenBlocks.cfg):
  - searchDistance = 20, maxPassThrough = 4
  - OpenBlocks Elevators are placed at Y = 15, 33, 51, 69, 87, 98 (max step 18 <= 20)
    inside an open 1x1 shaft, with the EnderIO Item Conduit riser right next to it
    at (16, 18..98, 55).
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
Y_HEAD = 17
Y_CONDUIT = 18
Y_SURFACE = 98

HUB_X = 16
HUB_Z = 56
RISER_X = 16
RISER_Z = 55
ELEVATOR_YS = (15, 33, 51, 69, 87, 98)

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


def _draw_tunnel_segment(
    b: Build,
    ox: int,
    oz: int,
    x0: int,
    z0: int,
    x1: int,
    z1: int,
    *,
    light_step: int = 12,
) -> None:
    """Draw a straight 1-wide underground walkway (Y=15 floor, Y=18 overhead conduit)."""
    assert x0 == x1 or z0 == z1, "Tunnel segments must be axis-aligned"
    if x0 == x1:
        step = 1 if z1 >= z0 else -1
        for i, z in enumerate(range(z0, z1 + step, step)):
            lx, lz = x0 - ox, z - oz
            b.set(lx, 0, lz, "@light" if i % light_step == 0 else "@pad")
            b.set(lx, Y_CONDUIT - Y_FLOOR, lz, "@conduit")
    else:
        step = 1 if x1 >= x0 else -1
        for i, x in enumerate(range(x0, x1 + step, step)):
            lx, lz = x - ox, z0 - oz
            b.set(lx, 0, lz, "@light" if i % light_step == 0 else "@pad")
            b.set(lx, Y_CONDUIT - Y_FLOOR, lz, "@conduit")


def build_grid(
    name: str,
    spots: list[tuple[str, int, int, str]],
    *,
    include_extras: bool,
) -> tuple[Build, tuple[int, int, int]]:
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
            "conduit": "EnderIO:blockConduitBundle:0",
            "elevator": "OpenBlocks:elevator:0",
        },
    )

    # 1. Core H-grid tunnels (West spine X=-8, East spine X=40, Cross-tunnel Z=56)
    _draw_tunnel_segment(b, origin_x, origin_z, -8, 8, -8, 104)
    _draw_tunnel_segment(b, origin_x, origin_z, 40, 8, 40, 104)
    _draw_tunnel_segment(b, origin_x, origin_z, -8, 56, 40, 56)

    # Optional branches for Full grid (A7 North Mob Farm, A8 East House)
    if include_extras:
        # Branch from A1 (-8, 8) east to (8, 8) then north to A7 (8, -24)
        _draw_tunnel_segment(b, origin_x, origin_z, -8, 8, 8, 8)
        _draw_tunnel_segment(b, origin_x, origin_z, 8, 8, 8, -24)
        # Branch from A4 (40, 56) east to (88, 56) then south to A8 (88, 72)
        _draw_tunnel_segment(b, origin_x, origin_z, 40, 56, 88, 56)
        _draw_tunnel_segment(b, origin_x, origin_z, 88, 56, 88, 72)

    # 2. Central Hub at (16, 15..18, 56) + OpenBlocks Elevator & EnderIO Conduit Riser up to Y=98
    hlx, hlz = HUB_X - origin_x, HUB_Z - origin_z
    b.fill(hlx - 1, 0, hlz - 1, hlx + 1, 0, hlz + 1, "@pad")
    b.set(hlx - 1, 0, hlz, "@light")
    b.set(hlx + 1, 0, hlz, "@light")

    # OpenBlocks Elevators at Y = 15, 33, 51, 69, 87, 98 (max step 18 <= GTNH searchDistance=20)
    for ey in ELEVATOR_YS:
        b.set(hlx, ey - origin_y, hlz, "@elevator")

    # Vertical EnderIO Item Conduit riser at (16, 18..98, 55), tied into hub ceiling at (16, 18, 56)
    rlx, rlz = RISER_X - origin_x, RISER_Z - origin_z
    b.set(hlx, Y_CONDUIT - origin_y, hlz, "@conduit")
    b.fill(rlx, Y_CONDUIT - origin_y, rlz, rlx, Y_SURFACE - origin_y, rlz, "@conduit")

    # 3. Anchor pockets (placed last so pocket pads/anchors/drops override tunnel segments cleanly)
    for _, _, _, ax, az, _ in centers:
        lx = ax - origin_x
        lz = az - origin_z

        # Y=15 (local y=0): 3x3 Stone Brick floor pad with flush Glowstone center
        b.fill(lx - 1, 0, lz - 1, lx + 1, 0, lz + 1, "@pad")
        b.set(lx, 0, lz, "@light")

        # Y=16 (local y=1): Player A Personal Anchor (west) | walkthrough air | Player B Personal Anchor (east)
        b.set(lx - 1, 1, lz, "@anchor")
        b.set(lx + 1, 1, lz, "@anchor")

        # Y=17 (local y=2): Item Conduit drops into top of both anchors (center stays open headroom)
        b.set(lx - 1, 2, lz, "@conduit")
        b.set(lx + 1, 2, lz, "@conduit")

        # Y=18 (local y=3): Overhead conduit T-junction feeding both drops from the spine
        b.fill(lx - 1, 3, lz, lx + 1, 3, lz, "@conduit")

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
        ("chunkloader_core_y16", CORE_SPOTS, False),
        ("chunkloader_full_y16", CORE_SPOTS + EXTRA_SPOTS, True),
    ]

    meta_out: dict[str, object] = {
        "name": "Underground Y=16 Dual Personal Anchor Tunnel Grid (EnderIO Conduit + Elevators)",
        "anchor_y": Y_ANCHOR,
        "conduit_y": Y_CONDUIT,
        "hub": [HUB_X, Y_FLOOR, HUB_Z],
        "conduit_riser": [RISER_X, Y_CONDUIT, RISER_Z, Y_SURFACE],
        "elevator_ys": list(ELEVATOR_YS),
        "variants": {},
    }
    coord_entries: dict[str, tuple[int, int, int]] = {}

    for vname, spots, include_extras in variants:
        b, origin = build_grid(vname, spots, include_extras=include_extras)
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
            print(f"  - {item['item']}: {item['count']}")

    (design_dir / "paste_meta.json").write_text(json.dumps(meta_out, indent=2) + "\n", encoding="utf-8")
    update_coordinates_json(REPO_ROOT / "designs" / "schematics" / "Coordinates.json", coord_entries)
    print("Updated paste_meta.json and designs/schematics/Coordinates.json")


if __name__ == "__main__":
    main()
