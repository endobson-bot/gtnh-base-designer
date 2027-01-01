"""Export tight-bounding-box, stage-sliced .schematic files for the South A Thaumcraft Citadel.

Produces a 100% exact, disjoint partition of `south_a_v2_full` (all 60,118 Stage 1 blocks +
528 Stage 2A Forge Microblocks) matching `designs/SURVIVAL_BUILD_ROADMAP.md`:

  Act A — General Shape & Silhouette (Holes OK!):
    - stage1_bridge_frame.schematic         : Bridge core structural mass (tight 9x35x56 box!)
    - stage2a_spire_base.schematic          : Spire primary rock (Deepslate/Tuff/Cobbled), Y=55..64
    - stage2b_spire_undercroft.schematic    : Spire primary rock, Y=65..83 (Undercroft shell)
    - stage2c_spire_crown.schematic         : Spire primary rock, Y=84..87 (Plateau crown)
    - stage3a_tower_plinth_f1.schematic     : Tower primary dark stone, Y=88..105 (Plinth + F1)
    - stage3b_tower_f2_f3.schematic         : Tower primary dark stone, Y=106..148 (F2 + Vault + F3)

  Act B — Dither-Fill (Closing the Holes):
    - stage4_spire_strata_fill.schematic    : Spire & Undercroft secondary rock strata + stairwell
    - stage5a_bridge_stone_fill.schematic   : Bridge Voidstone & Obsidian fill (tight 9x35x56 box!)
    - stage5b_tower_stone_fill.schematic    : Tower & Undercroft Voidstone, Obsidian, Tuff Bricks

  Act C — Trim, Arcane Accents & Final Polish:
    - stage7a_bridge_accents.schematic      : Bridge Arcane Stone, Walls, Chiseled, Lanterns, Runes
    - stage7b_spire_tower_trim.schematic    : Spire & Tower Arcane Stone, Walls, Slabs, Snow, Woodwork
    - stage8_arcane_lights_and_glass.schematic : Colored Glowstone, Stained Glass, Amethyst, Runic, Crying Obs, Lanterns, Beacon
    - stage9_microblocks.schematic          : Stage 2A Forge Microblocks overlay (528 parts, hand-placed)

Usage:
    python3 examples/export_south_a_stages.py \
        --out-dir designs/south_a_thaumcraft_citadel/schematics/stages
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import OrderedDict
from pathlib import Path
from typing import Dict, List, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))
sys.path.insert(0, str(REPO_ROOT / "examples"))

from mc_dsl import Build  # noqa: E402
from south_a_inworld_citadel import (  # noqa: E402
    SITE_X,
    SITE_Z,
    WORLD_ORIGIN_Y,
    _add_north_gothic_bridge,
    build_south_a_citadel_inworld,
)

PRIMARY_SPIRE_ROCK: Set[str] = {
    "deepslate",
    "tuff",
    "cobbled_deepslate",
}

PRIMARY_DARK_STONE_PREFIXES: Tuple[str, ...] = (
    "polished_blackstone_brick_stairs:",
)

PRIMARY_DARK_STONE: Set[str] = {
    "blackstone",
    "deepslate_tiles",
    "polished_blackstone",
    "deepslate_bricks",
    "polished_blackstone_bricks",
}

SECONDARY_STONE_FILL: Set[str] = {
    "chisel_voidstone",
    "chisel_voidstone_brick",
    "obsidian",
    "tuff_bricks",
}

SPIRE_STRATA_FILL: Set[str] = {
    "blackstone",
    "gravel",
    "stone",
    "cobblestone",
    "cobblestone_slab",
    "mossy_cobblestone",
    "deepslate_tiles",
    "deepslate_bricks",
    "polished_blackstone",
    "polished_blackstone_bricks",
}

TRIM_AND_WOODWORK: Set[str] = {
    "tc_arcane_stone",
    "tc_arcane_brick",
    "tc_arcane_slab",
    "blackstone_wall",
    "chiseled_blackstone",
    "blackstone_slab",
    "deepslate_brick_slab_top",
    "tuff_wall",
    "snow_block",
    "tc_greatwood_planks",
    "bookshelf",
    "iron_bars",
    "tc_amber_brick",
    "chisel_nether_brass",
    "crafting_table",
    "spruce_stairs:w",
}

ARCANE_ACCENTS_AND_LIGHTS: Set[str] = {
    "amethyst_block",
    "crying_obsidian",
    "lantern",
    "soul_lantern",
    "chisel_voidstone_runic_cyan",
    "chisel_voidstone_runic_purple",
    "chisel:voidstoneRunic:11",
    "chisel:voidstoneRunic:3",
    "chisel:voidstoneRunic:2",
    "chisel:futura:4",
    "color_glowstone_purple",
    "color_glowstone_cyan",
    "color_glowstone_blue",
    "color_glowstone_magenta",
    "color_glowstone_light_blue",
    "cyan_stained_glass",
    "purple_stained_glass",
    "light_blue_stained_glass",
    "blue_stained_glass",
    "magenta_stained_glass",
    "iron_block",
    "beacon",
}


def _is_primary_dark(alias: str) -> bool:
    return alias in PRIMARY_DARK_STONE or alias.startswith(PRIMARY_DARK_STONE_PREFIXES)


def classify_stage(
    x: int, y: int, z: int, alias: str, bridge_coords: Set[Tuple[int, int, int]]
) -> str:
    # Crying Obsidian is post-End (HEE) in GTNH 2.9.2, so pull it into its own late-game stage
    # so Stages 7A & 8 can hit Materials = 0 in HV!
    if alias == "crying_obsidian":
        return "stage11_post_end_crying_obsidian"

    wy = y + WORLD_ORIGIN_Y
    in_bridge = (x, y, z) in bridge_coords

    if in_bridge:
        if _is_primary_dark(alias):
            return "stage1_bridge_frame"
        if alias in SECONDARY_STONE_FILL:
            return "stage5a_bridge_stone_fill"
        return "stage7a_bridge_accents"

    # Spire + Undercroft (Y = 55..87)
    if wy <= 87:
        # All spire blocks at or below the frozen lake ice (Y = 55..62) go into one underwater pass
        # so you only have to dive once and never return underwater!
        if wy <= 62 and (alias in PRIMARY_SPIRE_ROCK or alias in SPIRE_STRATA_FILL or alias.startswith(PRIMARY_DARK_STONE_PREFIXES)):
            return "stage2a_spire_underwater"
        if alias in PRIMARY_SPIRE_ROCK:
            if wy <= 83:
                return "stage2b_spire_undercroft"
            return "stage2c_spire_crown"
        if alias in SPIRE_STRATA_FILL or alias.startswith(PRIMARY_DARK_STONE_PREFIXES):
            return "stage4_spire_strata_fill"
        if alias in SECONDARY_STONE_FILL:
            return "stage5b_tower_stone_fill"
        if alias in TRIM_AND_WOODWORK:
            return "stage7b_spire_tower_trim"
        if alias in ARCANE_ACCENTS_AND_LIGHTS:
            return "stage8_arcane_lights_and_glass"
        raise ValueError(f"Unclassified spire/undercroft block: {alias} at {(x, y, z)}")

    # Tower (Y = 88..148)
    if _is_primary_dark(alias):
        if wy <= 105:
            return "stage3a_tower_plinth_f1"
        return "stage3b_tower_f2_f3"
    if alias in SECONDARY_STONE_FILL or alias in PRIMARY_SPIRE_ROCK:
        return "stage5b_tower_stone_fill"
    if alias in TRIM_AND_WOODWORK:
        return "stage7b_spire_tower_trim"
    if alias in ARCANE_ACCENTS_AND_LIGHTS:
        return "stage8_arcane_lights_and_glass"
    raise ValueError(f"Unclassified tower block: {alias} at {(x, y, z)}")


STAGE_ORDER: List[Tuple[str, str]] = [
    ("stage1_bridge_frame", "Stage 1 — North Gothic Bridge Structural Frame"),
    ("stage2a_spire_underwater", "Stage 2A — Spire Underwater & Ice-Line Footing (All Rock, Y 55..62)"),
    ("stage2b_spire_undercroft", "Stage 2B — Spire Primary Rock: Above-Ice & Undercroft Shell (Y 63..83)"),
    ("stage2c_spire_crown", "Stage 2C — Spire Primary Rock: Crown & Plateau (Y 84..87)"),
    ("stage3a_tower_plinth_f1", "Stage 3A — Tower Primary Shell: Plinth & Floor 1 (Y 88..105)"),
    ("stage3b_tower_f2_f3", "Stage 3B — Tower Primary Shell: Floor 2, Vault & Floor 3 (Y 106..148)"),
    ("stage4_spire_strata_fill", "Stage 4 — Spire & Undercroft Above-Ice Secondary Strata Fill (Y 63..87)"),
    ("stage5a_bridge_stone_fill", "Stage 5A — Bridge Secondary Stone Fill (Voidstone & Obsidian)"),
    ("stage5b_tower_stone_fill", "Stage 5B — Tower & Undercroft Secondary Stone Fill (Voidstone & Obsidian)"),
    ("stage7a_bridge_accents", "Stage 7A — Bridge Trim, Arcane Stone & Lanterns"),
    ("stage7b_spire_tower_trim", "Stage 7B — Spire & Tower Trim, Arcane Stone, Snow & Woodwork"),
    ("stage8_arcane_lights_and_glass", "Stage 8 — Arcane Glowstone, Stained Glass, Amethyst, Runes, Lanterns & Beacon"),
    ("stage9_microblocks", "Stage 9 — Stage 2A Forge Microblocks Polish (528 parts, hand-placed)"),
    ("stage10_thaumcraft_functional", "Stage 10 — Stage 2B Real Functional Thaumcraft, AE2 & OpenBlocks (manual placement)"),
    ("stage11_post_end_crying_obsidian", "Stage 11 — Post-End Polish: Crying Obsidian Fill (Bridge, Spire & Tower)"),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--out-dir",
        type=Path,
        default=REPO_ROOT / "designs" / "south_a_thaumcraft_citadel" / "schematics" / "stages",
    )
    ap.add_argument(
        "--refresh-bundle",
        action="store_true",
        help="Also refresh top-level designs/south_a_thaumcraft_citadel schematics & BOMs.",
    )
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    combo, origin = build_south_a_citadel_inworld(furnished=True, microblocks=True)

    # Exact set of bridge voxel coordinates
    bridge_only = Build("bridge_only")
    _add_north_gothic_bridge(bridge_only)
    bridge_coords = set(bridge_only.voxels.keys())

    stage_builds: Dict[str, Build] = OrderedDict(
        (key, Build(title)) for key, title in STAGE_ORDER
    )

    for (x, y, z), alias in combo.voxels.items():
        stage_key = classify_stage(x, y, z, alias, bridge_coords)
        stage_builds[stage_key].voxels[(x, y, z)] = alias

    for (x, y, z), te in combo.tile_entities.items():
        if te.stage == "2a":
            stage_builds["stage9_microblocks"].tile_entities[(x, y, z)] = te
        elif te.stage == "2b":
            stage_builds["stage10_thaumcraft_functional"].tile_entities[(x, y, z)] = te
        else:
            raise ValueError(f"Unexpected TE stage '{te.stage}' at {(x, y, z)}")

    # Verify exact 100% disjoint partition
    total_voxels = sum(len(sb.voxels) for sb in stage_builds.values())
    total_tes = sum(len(sb.tile_entities) for sb in stage_builds.values())
    assert total_voxels == len(combo.voxels), f"Voxel mismatch: {total_voxels} != {len(combo.voxels)}"
    assert total_tes == len(combo.tile_entities), f"TE mismatch: {total_tes} != {len(combo.tile_entities)}"

    manifest = []
    for key, title in STAGE_ORDER:
        sb = stage_builds[key]
        (min_x, min_y, min_z), (max_x, max_y, max_z) = sb.bounds()
        st_origin = [SITE_X + min_x, WORLD_ORIGIN_Y + min_y, SITE_Z + min_z]
        dims = [max_x - min_x + 1, max_y - min_y + 1, max_z - min_z + 1]
        out_path = args.out_dir / f"{key}.schematic"
        sb.export_schematic(out_path)
        bom = sb.bom()
        entry = {
            "id": key,
            "title": title,
            "file": f"{key}.schematic",
            "origin": st_origin,
            "size": dims,
            "world_min": st_origin,
            "world_max": [SITE_X + max_x, WORLD_ORIGIN_Y + max_y, SITE_Z + max_z],
            "blocks": len(sb.voxels) if sb.voxels else len(sb.tile_entities),
            "stage1_voxels": len(sb.voxels),
            "tile_entities": len(sb.tile_entities),
            "bom": bom,
        }
        manifest.append(entry)
        print(
            f"{key:32s} | origin={str(tuple(st_origin)):16s} | size={str(tuple(dims)):15s} | "
            f"voxels={len(sb.voxels):6d} | tes={len(sb.tile_entities):3d}"
        )

    manifest_path = args.out_dir / "stages_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    n_2a = len(stage_builds["stage9_microblocks"].tile_entities)
    n_2b = len(stage_builds["stage10_thaumcraft_functional"].tile_entities)
    print(f"\nVerified 100% partition: {total_voxels} Stage 1 blocks + {n_2a} Stage 2A microblocks + {n_2b} Stage 2B functional blocks.")
    print(f"Wrote {len(manifest)} schematics + {manifest_path}")

    if args.refresh_bundle:
        bundle_root = REPO_ROOT / "designs" / "south_a_thaumcraft_citadel"
        schem_dir = bundle_root / "schematics"
        combo.export_schematic(schem_dir / "south_a_v2_full.schematic", stage="all")
        combo.export_schematic(schem_dir / "south_a_v2_stage1_shell.schematic", stage="1")
        combo.export_schematic(schem_dir / "south_a_v2_stage2_microblocks.schematic", stage="2a")
        combo.export_schematic(schem_dir / "south_a_v2_stage2b_functional.schematic", stage="2b")
        (bundle_root / "bom_full_spire_bridge_tower.json").write_text(
            json.dumps(combo.bom("all"), indent=2), encoding="utf-8"
        )
        print(f"Refreshed top-level bundle schematics & BOM in {bundle_root}")


if __name__ == "__main__":
    main()
