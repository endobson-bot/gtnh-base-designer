"""Export tight-bounding-box, stage-sliced .schematic files for the Stone Lily Geological Gallery
and Stage 2 Manicured Botanical Garden.

Produces a verified 100% exact, disjoint partition of:
  - Stage 1 Gallery + Processing Basement (16,061 blocks, origin (-48, 57, -64))
  - Stage 2 Manicured Botanical Garden    (11,684 blocks, origin (-60, 64, -74))
  Total: 27,745 blocks across 11 survival stages matching `designs/SURVIVAL_BUILD_ROADMAP.md`:

  Act A — Basement & Structural Shell (Shape-First):
    - slg_stage1_basement_shell.schematic       : Basement concrete/deepslate box + South stairwell (Y=57..66)
    - slg_stage2_gallery_frame.schematic        : Two-story exterior walls, floors, piers, mezzanine & North stairs (Y=67..79)
    - slg_stage3_roof_and_skylight.schematic    : Pitched side roofs, skylight ribs, Managlass & Chisel Steel Glass (Y=80..86)

  Act B — Geological Showcase Bays, Glazing & Functional Move-In:
    - slg_stage4_ground_bays.schematic          : All 8 Ground-Floor stone-themed showcase alcoves (Y=67..72)
    - slg_stage5_mezz_bays.schematic            : All 8 Mezzanine stone-themed showcase alcoves & Bulk Wall frame (Y=73..78)
    - slg_stage6_glazing_trim_lighting.schematic: Managlass window panes, iron bar railings/ties, glowstone & lanterns
    - slg_stage7_farms_storage_basement.schematic: 15 MV Industrial Farms, Exhibit/Bulk Drawers, GT pipes & basement machines

  Act C — Stage 2 Manicured Botanical Garden (Exterior Landscaping):
    - slg_stage8_garden_terrace.schematic       : Terrace earthworks (dirt/grass) & deepslate/stone-brick retaining wall
    - slg_stage9_garden_paths_fountain.schematic: South plaza, perimeter gravel promenade & octagonal Marble fountain
    - slg_stage10_garden_hedges_lights.schematic: Oak-leaf parterre hedges, spruce topiaries & garden lampposts
    - slg_stage11_garden_flowers.schematic      : All 27 non-spreading GTNH flower species (Vanilla/Botania/BoP/EFR)

Usage:
    python3 designs/stone_lily_gallery/export_stages.py
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import OrderedDict
from pathlib import Path
from typing import Dict, List, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from mc_dsl import Build  # noqa: E402
from build_gallery import build_gallery  # noqa: E402
from build_garden_stage2 import (  # noqa: E402
    GAL_X0,
    GAL_Y0,
    GAL_Z0,
    G_X0,
    G_Y0,
    G_Z0,
    build_garden,
)

# Functional GTNH machinery, pipes, drawers, and farm multiblock components
GALLERY_FUNCTIONAL: Set[str] = {
    "if_casing",
    "if_controller",
    "if_hatch",
    "if_seedbed_mv",
    "if_glass_mv",
    "oak_fence",
    "storage_drawer",
    "drawer_controller",
    "gt_pipe_line",
    "gt_electrolyzer",
    "gt_centrifuge",
}

# Gallery glazing, railings, and permanent lighting (non-roof)
GALLERY_GLAZING_AND_LIGHTING: Set[str] = {
    "botania_managlass_pane",
    "iron_bars",
    "glowstone",
    "lantern_hanging",
    "soul_lantern_hanging",
    "lit_redstone_lamp",
}

# Primary structural masonry shared by basement & two-story gallery frame
GALLERY_STRUCTURE: Set[str] = {
    "deepslate_bricks",
    "deepslate_tiles",
    "stone_brick",
    "smooth_stone_double_slab",
    "efr_smooth_stone",
    "cobbled_deepslate",
    "chiseled_deepslate",
    "mossy_stone_brick",
    "mossy_cobblestone",
    "tuff_bricks",
    "cracked_stone_brick",
    "stone_brick_stairs:e",
    "stone_brick_stairs:n",
    "deepslate_brick_stairs:e_top",
    "deepslate_brick_stairs:w_top",
}

# Roof & skylight glazing + pitched roof stonework (Y >= 80)
GALLERY_ROOF_GLASS: Set[str] = {
    "botania_managlass",
    "chisel_glass_steelframe",
    "chisel_glass_ornate_steel",
    "deepslate_brick_stairs:e",
    "deepslate_brick_stairs:w",
    "stone_brick_slab",
}

# Showcase bay decorative stones (distinct from the structural frame)
GALLERY_BAY_STONES: Set[str] = {
    # Ground floor bays
    "stone",
    "chiseled_stone_brick",
    "efr_andesite",
    "efr_andesite_polished",
    "efr_diorite",
    "efr_diorite_polished",
    "efr_granite",
    "efr_granite_polished",
    "deepslate",
    "tuff",
    "chisel_marble",
    "chisel_marble_brick",
    "chisel_marble_pillar",
    "calcite",
    "gt_basalt",
    "gt_basalt_bricks",
    "polished_blackstone",
    # Mezzanine bays
    "gt_black_granite",
    "gt_black_granite_bricks",
    "chiseled_blackstone",
    "gt_red_granite",
    "gt_red_granite_bricks",
    "bricks",
    "netherrack",
    "nether_brick",
    "chisel_nether_brass",
    "soul_sand",
    "polished_blackstone_bricks",
    "blackstone",
    "clay",
    "hardened_clay",
    "sandstone",
    "smooth_sandstone",
    "chiseled_sandstone",
    "end_stone",
    "end_bricks",
    "smooth_quartz",
}

# Garden Stage 2 classifications
GARDEN_TERRACE: Set[str] = {
    "dirt",
    "grass",
    "deepslate_bricks",
    "cobbled_deepslate",
    "stone_brick_slab",
}

GARDEN_PATHS_FOUNTAIN: Set[str] = {
    "gravel",
    "deepslate_tiles",
    "smooth_stone_double_slab",
    "efr_smooth_stone",
    "stone_brick",
    "mossy_cobblestone",
    "mossy_stone_brick",
    "cobblestone",
    "chisel_marble_brick",
    "chisel_marble_pillar",
    "water_still",
}

GARDEN_HEDGES_LIGHTS: Set[str] = {
    "oak_leaves",
    "spruce_leaves",
    "deepslate_brick_wall",
    "iron_bars",
    "lantern",
    "glowstone",
}


def _is_garden_flower(alias: str) -> bool:
    return (
        alias.startswith("flower_")
        or alias.startswith("bop_")
        or alias.startswith("botania_")
        or alias.startswith("efr_")
    )


def classify_gallery_block(lx: int, ly: int, lz: int, alias: str) -> str:
    wy = GAL_Y0 + ly

    # Functional GTNH farms, drawers, pipes, and basement processing machines
    if alias in GALLERY_FUNCTIONAL:
        return "slg_stage7_farms_storage_basement"

    # Glazing panes, iron bars, and permanent lights
    if alias in GALLERY_GLAZING_AND_LIGHTING:
        # Roof skylight tie-bars sit at Y=84; keep all iron_bars in glazing/trim/lighting
        return "slg_stage6_glazing_trim_lighting"

    # Roof & vaulted skylight (Y >= 80, including roof gable stonework & glass)
    if wy >= 80 or alias in GALLERY_ROOF_GLASS:
        return "slg_stage3_roof_and_skylight"

    # Basement structural shell (Y = 57..66) — note smooth_quartz is used for basement switchboard plinth
    if wy <= 66:
        if alias in GALLERY_STRUCTURE or alias == "smooth_quartz":
            return "slg_stage1_basement_shell"
        raise ValueError(f"Unclassified basement block '{alias}' at local {(lx, ly, lz)} (wy={wy})")

    # Ground & Mezzanine showcase bay stones
    if alias in GALLERY_BAY_STONES:
        if wy <= 72:
            return "slg_stage4_ground_bays"
        return "slg_stage5_mezz_bays"

    # Two-story primary structural masonry frame (Y = 67..79)
    if alias in GALLERY_STRUCTURE:
        return "slg_stage2_gallery_frame"

    raise ValueError(f"Unclassified gallery block '{alias}' at local {(lx, ly, lz)} (wy={wy})")


def classify_garden_block(lx: int, ly: int, lz: int, alias: str) -> str:
    if alias in GARDEN_TERRACE:
        return "slg_stage8_garden_terrace"
    if alias in GARDEN_PATHS_FOUNTAIN:
        return "slg_stage9_garden_paths_fountain"
    if alias in GARDEN_HEDGES_LIGHTS:
        return "slg_stage10_garden_hedges_lights"
    if _is_garden_flower(alias):
        return "slg_stage11_garden_flowers"
    raise ValueError(f"Unclassified garden block '{alias}' at local {(lx, ly, lz)}")


STAGE_ORDER: List[Tuple[str, str]] = [
    ("slg_stage1_basement_shell", "Stage 1 — Basement Shell & South Stairwell (Y 57..66)"),
    ("slg_stage2_gallery_frame", "Stage 2 — Two-Story Gallery Structural Frame & Mezzanine (Y 67..79)"),
    ("slg_stage3_roof_and_skylight", "Stage 3 — Pitched Side Roofs & Vaulted Managlass Skylight (Y 80..86)"),
    ("slg_stage4_ground_bays", "Stage 4 — Ground-Floor Geological Showcase Bays (8 Stone Themes)"),
    ("slg_stage5_mezz_bays", "Stage 5 — Mezzanine Geological Showcase Bays & Bulk Wall Frame"),
    ("slg_stage6_glazing_trim_lighting", "Stage 6 — Managlass Windows, Iron Railings & Permanent Lighting"),
    ("slg_stage7_farms_storage_basement", "Stage 7 — Functional Move-In: 15 MV Industrial Farms, Drawers & Basement"),
    ("slg_stage8_garden_terrace", "Stage 8 — Botanical Garden Terrace Earthworks & Retaining Wall"),
    ("slg_stage9_garden_paths_fountain", "Stage 9 — Garden Forecourt Plaza, Perimeter Paths & Marble Fountain"),
    ("slg_stage10_garden_hedges_lights", "Stage 10 — Parterre Box Hedges, Topiary Trees & Garden Lampposts"),
    ("slg_stage11_garden_flowers", "Stage 11 — 27-Species Non-Spreading GTNH Botanical Flowerbeds"),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--out-dir",
        type=Path,
        default=REPO_ROOT / "designs" / "stone_lily_gallery" / "schematics" / "stages",
    )
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    gal = build_gallery()
    gar = build_garden()

    # Work in unified world coordinates so every stage gets its exact tight world bounding box!
    stage_builds: Dict[str, Build] = OrderedDict(
        (key, Build(title)) for key, title in STAGE_ORDER
    )

    for (lx, ly, lz), alias in gal.voxels.items():
        key = classify_gallery_block(lx, ly, lz, alias)
        wx, wy, wz = GAL_X0 + lx, GAL_Y0 + ly, GAL_Z0 + lz
        stage_builds[key].voxels[(wx, wy, wz)] = alias

    for (lx, ly, lz), alias in gar.voxels.items():
        key = classify_garden_block(lx, ly, lz, alias)
        wx, wy, wz = G_X0 + lx, G_Y0 + ly, G_Z0 + lz
        if (wx, wy, wz) in stage_builds[key].voxels:
            raise ValueError(f"Duplicate world coord {(wx, wy, wz)} in {key}")
        stage_builds[key].voxels[(wx, wy, wz)] = alias

    # Verify exact 100% disjoint partition across all stages
    seen_coords: Set[Tuple[int, int, int]] = set()
    for key, sb in stage_builds.items():
        overlap = seen_coords.intersection(sb.voxels.keys())
        assert not overlap, f"Overlap of {len(overlap)} voxels in {key}!"
        seen_coords.update(sb.voxels.keys())

    expected_total = len(gal.voxels) + len(gar.voxels)
    assert len(seen_coords) == expected_total, (
        f"Total voxel mismatch: {len(seen_coords)} != {expected_total}"
    )

    manifest = []
    for key, title in STAGE_ORDER:
        sb = stage_builds[key]
        (min_x, min_y, min_z), (max_x, max_y, max_z) = sb.bounds()
        st_origin = [min_x, min_y, min_z]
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
            "world_max": [max_x, max_y, max_z],
            "blocks": len(sb.voxels),
            "stage1_voxels": len(sb.voxels),
            "tile_entities": len(sb.tile_entities),
            "bom": bom,
        }
        manifest.append(entry)
        print(
            f"{key:36s} | origin={str(tuple(st_origin)):16s} | size={str(tuple(dims)):15s} | "
            f"blocks={len(sb.voxels):6d}"
        )

    manifest_path = args.out_dir / "stages_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    # Write paste_meta.json for the bundle
    paste_meta = {
        "name": "NW Stone Lily Geological Gallery & Manicured Botanical Garden",
        "gallery_origin": [GAL_X0, GAL_Y0, GAL_Z0],
        "garden_origin": [G_X0, G_Y0, G_Z0],
        "gallery_blocks": len(gal.voxels),
        "garden_blocks": len(gar.voxels),
        "total_blocks": expected_total,
        "stages": len(manifest),
    }
    meta_path = REPO_ROOT / "designs" / "stone_lily_gallery" / "paste_meta.json"
    meta_path.write_text(json.dumps(paste_meta, indent=2) + "\n", encoding="utf-8")

    print(
        f"\nVerified 100% disjoint partition: {len(gal.voxels)} Gallery + {len(gar.voxels)} Garden "
        f"= {expected_total} total blocks across {len(manifest)} stages."
    )
    print(f"Wrote {len(manifest)} schematics + {manifest_path}")


if __name__ == "__main__":
    main()
