"""1-chunk (16x16) vanilla 1.7.10 HV/EV decorative workshop module."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))

from mc_dsl import Build


def build_workshop() -> Build:
    b = Build(
        "HV/EV Workshop Module (1-Chunk Demo)",
        palette={
            "foundation": "stone_brick",
            "plinth": "chiseled_stone_brick",
            "frame": "spruce_log_y",
            "beam_x": "spruce_log_x",
            "beam_z": "spruce_log_z",
            "wall": "light_gray_stained_clay",
            "accent": "cyan_stained_clay",
            "floor_a": "smooth_stone_double_slab",
            "floor_b": "stone_brick",
            "glass": "cyan_stained_glass_pane",
            "light": "lit_redstone_lamp",
        },
    )

    # 1. Foundation & decorative patterned floor (y=0 foundation, y=1 floor)
    b.fill(1, 0, 1, 14, 0, 14, "@foundation")
    for x in range(2, 14):
        for z in range(2, 14):
            if x in (2, 13) or z in (2, 13) or x in (7, 8) or z in (7, 8):
                b.set(x, 1, z, "@floor_b")
            else:
                b.set(x, 1, z, "@floor_a")

    # Recessed floor lamps (spaced so entire interior has light >= 8)
    for lx, lz in [(4, 4), (11, 4), (4, 11), (11, 11), (7, 7), (8, 8)]:
        b.set(lx, 1, lz, "@light")

    # 2. Outer structural pillars (3D relief: pillars on x=1,14 & z=1,14; walls recessed at x=2,13 & z=2,13)
    for x in (1, 5, 10, 14):
        for z in (1, 14):
            b.pillar(x, z, 1, 6, "@frame", base="@plinth", cap="@plinth")
    for z in (5, 10):
        for x in (1, 14):
            b.pillar(x, z, 1, 6, "@frame", base="@plinth", cap="@plinth")

    # Horizontal cornice beams at y=6
    b.fill(1, 6, 1, 14, 6, 1, "@beam_x")
    b.fill(1, 6, 14, 14, 6, 14, "@beam_x")
    b.fill(1, 6, 2, 1, 6, 13, "@beam_z")
    b.fill(14, 6, 2, 14, 6, 13, "@beam_z")

    # 3. Recessed walls (y=2..5)
    for x in range(2, 14):
        for z in (2, 13):
            b.set(x, 2, z, "@foundation")
            b.fill(x, 3, z, x, 5, z, "@wall")
    for z in range(2, 14):
        for x in (2, 13):
            b.set(x, 2, z, "@foundation")
            b.fill(x, 3, z, x, 5, z, "@wall")

    # 4. Front & Back arched entryways (x=6..9, z=2 and z=13)
    for z in (2, 13):
        b.clear(6, 2, z, 9, 5, z)
        b.place_stair(6, 5, z, "spruce", "w", upside_down=True)
        b.place_stair(9, 5, z, "spruce", "e", upside_down=True)
        oz = 1 if z == 2 else 14
        for sx in range(6, 10):
            b.place_stair(sx, 1, oz, "stone_brick", "s" if z == 2 else "n", upside_down=False)

    # 5. Tall recessed windows with exterior sills
    for x in (3, 4, 11, 12):
        for z in (2, 13):
            b.fill(x, 3, z, x, 4, z, "@glass")
            oz = 1 if z == 2 else 14
            b.place_slab(x, 2, oz, "stone_brick", top=True)
    for z in (3, 4, 6, 7, 8, 9, 11, 12):
        for x in (2, 13):
            b.fill(x, 3, z, x, 4, z, "@glass")
            ox = 1 if x == 2 else 14
            b.place_slab(ox, 2, z, "stone_brick", top=True)

    # 6. Interior vaulted ceiling ribs & hanging lamps
    for z in (5, 10):
        b.fill(3, 6, z, 12, 6, z, "@beam_x")
        b.place_stair(3, 5, z, "spruce", "w", upside_down=True)
        b.place_stair(12, 5, z, "spruce", "e", upside_down=True)
        b.set(7, 6, z, "@light")
        b.set(8, 6, z, "@light")

    # 7. Pitched gable roof with 1-block overhang (x=0..15, z=0..15)
    b.gable_roof_z(
        0, 15, 0, 15,
        y_eave=7,
        stair_material="dark_oak",
        trim_material="stone_brick",
        gable_fill="@accent",
        ridge_slab="stone_brick",
    )
    for z in (1, 14):
        b.fill(7, 8, z, 8, 9, z, "@glass")
        b.set(7, 10, z, "@light")
        b.set(8, 10, z, "@light")

    # Cameras for both Three.js and headless GTNH beauty shots
    b.add_camera("exterior_iso", pos=(25.0, 14.0, 26.0), target=(8.0, 6.0, 8.0), fov=55)
    b.add_camera("exterior_front", pos=(8.0, 4.5, 25.0), target=(8.0, 5.5, 8.0), fov=60)
    b.add_camera("interior", pos=(7.5, 3.2, 12.2), target=(7.5, 3.8, 2.0), fov=75)
    return b


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=REPO_ROOT / "out" / "workshop_demo")
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    b = build_workshop()
    report = b.lint()
    print(json.dumps(report, indent=2))
    b.save_json(str(args.out_dir / "workshop_demo.json"))
    exp = b.export_schematic(str(args.out_dir / "workshop_demo.schematic"))
    print("Exported:", exp)


if __name__ == "__main__":
    main()
