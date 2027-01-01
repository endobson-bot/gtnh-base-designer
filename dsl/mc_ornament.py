"""Gothic rose windows, lancet tracery, and geometric floor mosaics.

High-craft ornamental architecture helpers for walls, gables, floors, and plazas:
  - build_rose_window: radial Gothic stained-glass rose window with stone
    outer ring, radiating mullions, multi-ring jewel-tone petals, and optional
    Stage 2A Forge Microblock fretwork accents.
  - build_lancet_window: pointed Gothic lancet window with recessed stone
    jambs, central mullion, and trefoil/pointed arch head.
  - inlay_compass_rose: 8-point geometric star compass medallion inlaid into
    any floor or plaza.
  - inlay_arcane_circle: concentric glowing runic summoning / Thaumcraft
    geometry circle with cardinal pedestals.
  - inlay_parquet_floor: herringbone or checkerboard marble/timber floor
    pattern across any rectangular room.
  - inlay_octagonal_mosaic: repeating Islamic/Renaissance octagonal star
    tilework across a rectangular floor.
"""

from __future__ import annotations

import math
from typing import Optional, Sequence, Tuple

from mc_blocks import REGISTRY
from mc_dsl import Build


def _pick(preferred: str, fallback: str) -> str:
    return preferred if preferred in REGISTRY else fallback


# ---------------------------------------------------------------------------
# Gothic Rose Windows & Lancet Tracery
# ---------------------------------------------------------------------------

def build_rose_window(
    build: Build,
    cx: int,
    cy: int,
    cz: int,
    *,
    radius: int = 5,
    axis: str = "z",
    frame_block: str = "deepslate_bricks",
    mullion_block: str = "chiseled_stone_brick",
    glass_palette: Sequence[str] = (
        "purple_stained_glass",
        "magenta_stained_glass",
        "light_blue_stained_glass",
        "yellow_stained_glass",
    ),
    petals: int = 8,
    glow_center: str = "chisel_glowstone_ornate",
    recess_depth: int = 1,
    with_stage2: bool = True,
) -> int:
    """Carve and build a radial Gothic rose window in a wall.

    axis="z": window sits in the XY plane at z = cz (faces +/-Z).
    axis="x": window sits in the ZY plane at x = cx (faces +/-X).
    """
    frame_blk = _pick(frame_block, "stone_brick")
    mullion_blk = _pick(mullion_block, "stone_brick")
    glow_blk = _pick(glow_center, "glowstone")
    glasses = [_pick(g, "glass") for g in glass_palette]
    placed = 0

    for du in range(-radius - 1, radius + 2):
        for dv in range(-radius - 1, radius + 2):
            dist = math.hypot(du, dv)
            if dist > radius + 1.15:
                continue

            if axis == "z":
                px, py, pz = cx + du, cy + dv, cz
            else:
                px, py, pz = cx, cy + dv, cz + du

            # Outer stone ring
            if dist >= radius - 0.35:
                build.set(px, py, pz, frame_blk)
                placed += 1
                # Optional Stage 2A projecting microblock trim ring
                if with_stage2 and dist <= radius + 0.45 and (du + dv) % 2 == 0:
                    if axis == "z":
                        build.micro_cover(px, py, pz + recess_depth, "s", frame_blk, thickness=2)
                    else:
                        build.micro_cover(px + recess_depth, py, pz, "e", frame_blk, thickness=2)
                continue

            # Center boss / oculus
            if dist <= 0.9:
                build.set(px, py, pz, glow_blk)
                placed += 1
                continue

            # Radiating stone mullions along petal spokes
            angle = math.atan2(dv, du)
            spoke_phase = abs(math.sin(angle * (petals * 0.5)))
            is_spoke = spoke_phase < (0.24 / max(1.0, dist / 2.2)) and dist > 1.3
            is_mid_ring = abs(dist - radius * 0.55) < 0.42

            if is_spoke or is_mid_ring:
                build.set(px, py, pz, mullion_blk)
            else:
                sector_idx = int(((angle + math.pi) / (2.0 * math.pi)) * petals) % len(glasses)
                ring_shift = 1 if dist > radius * 0.55 else 0
                build.set(px, py, pz, glasses[(sector_idx + ring_shift) % len(glasses)])
            placed += 1

    return placed


def build_lancet_window(
    build: Build,
    cx: int,
    y0: int,
    cz: int,
    *,
    width: int = 5,
    height: int = 9,
    axis: str = "z",
    frame_block: str = "deepslate_bricks",
    mullion_block: str = "cobblestone_wall",
    glass_main: str = "purple_stained_glass_pane",
    glass_accent: str = "yellow_stained_glass_pane",
    sill_block: str = "chiseled_stone_brick",
) -> int:
    """Build a tall pointed Gothic lancet window with central mullion and sill."""
    frame_blk = _pick(frame_block, "stone_brick")
    mullion_blk = _pick(mullion_block, "iron_bars")
    g_main = _pick(glass_main, "glass_pane")
    g_acc = _pick(glass_accent, "glass_pane")
    sill_blk = _pick(sill_block, "stone_brick")
    half_w = width // 2
    arch_start = max(2, height - half_w - 2)
    placed = 0

    for dy in range(0, height + 1):
        y = y0 + dy
        if dy <= arch_start:
            cur_hw = half_w
        else:
            t = (dy - arch_start) / max(1, height - arch_start)
            cur_hw = int(round(half_w * math.pow(max(0.0, 1.0 - t), 0.72)))

        for du in range(-half_w - 1, half_w + 2):
            if axis == "z":
                px, pz = cx + du, cz
            else:
                px, pz = cx, cz + du

            if dy == 0:
                if abs(du) <= half_w + 1:
                    build.set(px, y, pz, sill_blk)
                    placed += 1
                continue

            if abs(du) > cur_hw + 1:
                continue
            if abs(du) == cur_hw + 1 or dy == height:
                build.set(px, y, pz, frame_blk)
                placed += 1
            elif du == 0 and width >= 5 and dy < height - 1:
                build.set(px, y, pz, mullion_blk)
                placed += 1
            else:
                is_crown = dy >= arch_start + 1
                build.set(px, y, pz, g_acc if is_crown else g_main)
                placed += 1

    return placed


# ---------------------------------------------------------------------------
# Geometric Floor Mosaics & Inlays
# ---------------------------------------------------------------------------

def inlay_compass_rose(
    build: Build,
    cx: int,
    y: int,
    cz: int,
    *,
    radius: int = 6,
    bg_block: str = "chisel_marble",
    ring_block: str = "deepslate_bricks",
    star_primary: str = "chisel_nether_brass",
    star_secondary: str = "chisel_arcane",
    center_glow: str = "botania_sea_lamp",
) -> int:
    """Inlay an 8-point geometric compass rose medallion into a floor at Y."""
    bg = _pick(bg_block, "quartz_block")
    ring = _pick(ring_block, "stone_brick")
    p_star = _pick(star_primary, "gold_block")
    s_star = _pick(star_secondary, "lapis_block")
    glow = _pick(center_glow, "glowstone")
    placed = 0

    for dx in range(-radius, radius + 1):
        for dz in range(-radius, radius + 1):
            dist = math.hypot(dx, dz)
            if dist > radius + 0.35:
                continue

            if dist <= 0.8:
                blk = glow
            elif dist >= radius - 0.65:
                blk = ring
            else:
                # 4 cardinal rays (long) & 4 diagonal rays (medium)
                adx, adz = abs(dx), abs(dz)
                on_cardinal = (adx == 0 or adz == 0) and dist <= radius - 0.7
                on_cardinal_flare = (min(adx, adz) == 1) and dist <= radius * 0.55
                on_diag = (abs(adx - adz) <= 0.5) and dist <= radius * 0.78
                if on_cardinal or on_cardinal_flare:
                    blk = p_star
                elif on_diag:
                    blk = s_star
                elif abs(dist - radius * 0.5) < 0.45:
                    blk = ring
                else:
                    blk = bg

            build.set(cx + dx, y, cz + dz, blk)
            placed += 1

    return placed


def inlay_arcane_circle(
    build: Build,
    cx: int,
    y: int,
    cz: int,
    *,
    radius: int = 7,
    base_block: str = "chisel_arcane",
    rune_block: str = "chisel_arcane_rune",
    glow_block: str = "color_glowstone_purple",
    accent_block: str = "chisel_voidstone_runic_purple",
) -> int:
    """Inlay a concentric glowing arcane/Thaumcraft summoning circle."""
    base = _pick(base_block, "stone_brick")
    rune = _pick(rune_block, "chiseled_stone_brick")
    glow = _pick(glow_block, "glowstone")
    acc = _pick(accent_block, "obsidian")
    placed = 0

    for dx in range(-radius, radius + 1):
        for dz in range(-radius, radius + 1):
            dist = math.hypot(dx, dz)
            if dist > radius + 0.35:
                continue

            # Inscribed square & rotated diamond inside circle
            sq_edge = abs(max(abs(dx), abs(dz)) - radius * 0.62) < 0.55
            dia_edge = abs((abs(dx) + abs(dz)) - radius * 0.88) < 0.55
            outer_ring = abs(dist - (radius - 0.4)) < 0.58
            inner_ring = abs(dist - (radius * 0.32)) < 0.52

            if dist <= 0.8:
                blk = glow
            elif outer_ring:
                blk = glow if (dx == 0 or dz == 0 or abs(dx) == abs(dz)) else rune
            elif inner_ring:
                blk = acc
            elif sq_edge or dia_edge:
                blk = rune
            else:
                blk = base

            build.set(cx + dx, y, cz + dz, blk)
            placed += 1

    return placed


def inlay_parquet_floor(
    build: Build,
    x0: int,
    y: int,
    z0: int,
    x1: int,
    z1: int,
    *,
    style: str = "herringbone",
    primary_block: str = "spruce_planks",
    secondary_block: str = "dark_oak_planks",
    border_block: str = "chisel_marble",
    border_width: int = 1,
) -> int:
    """Fill a rectangular floor with herringbone, chevron, or checkerboard tilework."""
    p_blk = _pick(primary_block, "oak_planks")
    s_blk = _pick(secondary_block, "spruce_planks")
    b_blk = _pick(border_block, "stone_brick")
    placed = 0

    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            is_border = (
                x - x0 < border_width
                or x1 - x < border_width
                or z - z0 < border_width
                or z1 - z < border_width
            )
            if is_border:
                blk = b_blk
            elif style == "checkerboard":
                blk = p_blk if (x + z) % 2 == 0 else s_blk
            elif style == "octagonal":
                mx, mz = (x - x0) % 4, (z - z0) % 4
                blk = s_blk if (mx == 0 and mz == 0) or (mx == 2 and mz == 2) else p_blk
            else:
                # Herringbone / basketweave timber pattern
                phase = ((x - x0) + (z - z0)) % 4
                blk = p_blk if phase in (0, 1) else s_blk
            build.set(x, y, z, blk)
            placed += 1

    return placed
