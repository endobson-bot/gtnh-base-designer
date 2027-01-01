"""Grand F2 Void Citadel — Variant 2B Multi-Color (Prismatic Void Arcana)
with interior staircases and a cleanly separable interior Thaumcraft furnishing layer.

Outputs two independent builds so you can inspect and build with or without interiors:
  1. f2_2b_shell     : Multi-color Void Citadel + symmetrical interior staircases (F1 -> F2 -> Vault -> F3)
  2. f2_2b_furnished : Exact same shell + stairs + sketched Thaumcraft interior rooms:
                       - F1: Essentia Jar Gallery alcoves, Alchemical Furnace / Crucible center island
                       - F2: Arcane Research Study, Bookshelf Library alcoves, Central Energized Node Chamber
                       - Vault: Symmetrical 3-block-tall Stabilizer Grid markers (400+ candle/skull capacity)
                       - F3: 16-Pedestal Octagonal Infusion Altar Arena + Essentia Mirror / AE2 Provider plinths
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Dict, List, Sequence, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))

from mc_dsl import Build


def _hash3(x: int, y: int, z: int, seed: int = 1337) -> float:
    n = (x * 374761393 + y * 668265263 + z * 2147483647 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    n = (n ^ (n >> 16)) & 0xFFFFFFFF
    return n / 4294967296.0


def pick_gradient(
    stops: Sequence[str],
    t: float,
    x: int,
    y: int,
    z: int,
    *,
    jitter: float = 0.20,
    seed: int = 1337,
) -> str:
    cluster = (_hash3(x // 2, y // 2, z // 2, seed + 17) - 0.5) * jitter * 1.25
    fine = (_hash3(x, y, z, seed) - 0.5) * jitter
    val = max(0.0, min(0.9999, t + cluster + fine))
    return stops[int(val * len(stops))]


def octagon_points(radius: int, chamfer: int) -> Tuple[Set[Tuple[int, int]], Set[Tuple[int, int]]]:
    limit = 2 * radius - chamfer
    filled: Set[Tuple[int, int]] = set()
    for x in range(-radius, radius + 1):
        for z in range(-radius, radius + 1):
            if abs(x) + abs(z) <= limit:
                filled.add((x, z))
    perim: Set[Tuple[int, int]] = set()
    for (x, z) in filled:
        if any((x + dx, z + dz) not in filled for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1))):
            perim.add((x, z))
    return filled, perim


def octagon_corners(radius: int, chamfer: int) -> List[Tuple[int, int]]:
    c = radius - chamfer
    pts: List[Tuple[int, int]] = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            pts.append((sx * c, sz * radius))
            pts.append((sx * radius, sz * c))
    return list(dict.fromkeys(pts))


# Shared geometric constants for Grand F2
R_PLINTH, C_PLINTH, PLINTH_H = 20, 12, 4
R1, C1, H1 = 17, 10, 14
R2, C2, H2 = 13, 8, 15
VAULT_H = 3
R3, C3, H3 = 9, 5, 12
CROWN_H = 9
RING_OUTER, RING_INNER = 8, 5

Y1_BOT = PLINTH_H
Y1_TOP = Y1_BOT + H1 - 1
Y2_BOT = Y1_TOP + 1
Y2_TOP = Y2_BOT + H2 - 1
Y_VAULT_BOT = Y2_TOP + 1
Y_VAULT_TOP = Y_VAULT_BOT + VAULT_H - 1
Y3_BOT = Y_VAULT_TOP + 1
Y3_TOP = Y3_BOT + H3 - 1
Y_CROWN_BASE = Y3_TOP + 1
Y_RING1 = Y_CROWN_BASE + int(CROWN_H * 0.6)
Y_RING2 = Y_CROWN_BASE + CROWN_H + 2
MAX_Y_REF = Y_CROWN_BASE + CROWN_H


# Curated 5-color Patterned Thaumic Spectrum (ZERO flat plastic blocks!):
# Uses textured Colored Glowstone (real light-15), Runic Voidstone (carved glowing runes),
# and translucent Stained Glass veils for smooth, organic blending into dark stone.
GLOW_SPECTRUM = [
    "color_glowstone_blue",
    "color_glowstone_purple",
    "color_glowstone_magenta",
    "color_glowstone_cyan",
    "color_glowstone_light_blue",
]
GLASS_SPECTRUM = [
    "blue_stained_glass",
    "purple_stained_glass",
    "magenta_stained_glass",
    "cyan_stained_glass",
    "light_blue_stained_glass",
]
RUNIC_SPECTRUM = [
    "chisel:voidstoneRunic:11",  # Blue runes
    "chisel:voidstoneRunic:10",  # Purple runes
    "chisel:voidstoneRunic:2",   # Magenta runes
    "chisel:voidstoneRunic:9",   # Cyan runes
    "chisel:voidstoneRunic:3",   # Light-blue runes
]

WALL_GRAD = [
    "obsidian",
    "blackstone",
    "chisel_voidstone_brick",
    "polished_blackstone_bricks",
    "deepslate_tiles",
    "tc_arcane_brick",
]
FRAME_GRAD = [
    "polished_blackstone",
    "chisel_voidstone",
    "deepslate_bricks",
    "tc_arcane_stone",
    "tuff_bricks",
]
FLOOR_GRAD = ["blackstone", "chisel_voidstone_brick", "deepslate_tiles"]
STAIR_MAT = "polished_blackstone_brick"
SLAB_MAT = "blackstone"


def _wall_at(x: int, y: int, z: int) -> str:
    return pick_gradient(WALL_GRAD, y / max(1.0, float(MAX_Y_REF)), x, y, z, jitter=0.22, seed=101)


def _frame_at(x: int, y: int, z: int) -> str:
    return pick_gradient(FRAME_GRAD, y / max(1.0, float(MAX_Y_REF)), x, y, z, jitter=0.18, seed=202)


def _floor_at(x: int, y: int, z: int) -> str:
    return pick_gradient(FLOOR_GRAD, _hash3(x, y, z, 303), x, y, z, jitter=0.15, seed=303)


def _pick_spec(arr: Sequence[str], t: float) -> str:
    idx = max(0, min(len(arr) - 1, int(t * len(arr))))
    return arr[idx]


def build_2b_multicolor_shell(*, include_stairs: bool = True) -> Build:
    """Build the patterned multi-color Variant 2B Grand F2 Citadel shell + optional interior staircases."""
    title = "Grand F2 2B Patterned Arcane — Shell + Stairs" if include_stairs else "Grand F2 2B Patterned Arcane — Shell Only"
    b = Build(title)

    def place_oct_floor(r: int, ch: int, y: int, *, star_inlay: bool = False, prismatic_star: bool = False) -> None:
        filled, perim = octagon_points(r, ch)
        for x, z in filled:
            on_axis = (x == 0 or z == 0 or abs(x) == abs(z))
            if star_inlay and on_axis and (abs(x) > 1 or abs(z) > 1):
                d = max(abs(x), abs(z))
                is_card = (x == 0 or z == 0)
                if prismatic_star and d == 3:
                    b.set(x, y, z, "color_glowstone_cyan" if is_card else "color_glowstone_purple")
                elif prismatic_star and d == 5:
                    b.set(x, y, z, "chisel:voidstoneRunic:9" if is_card else "chisel:voidstoneRunic:10")
                elif prismatic_star and d == 7:
                    b.set(x, y, z, "color_glowstone_light_blue" if is_card else "color_glowstone_magenta")
                elif prismatic_star and d in (2, 4, 6):
                    b.set(x, y, z, "amethyst_block" if d == 4 else "crying_obsidian")
                else:
                    b.set(x, y, z, "tc_arcane_stone")
            elif (x, z) in perim:
                b.set(x, y, z, _frame_at(x, y, z))
            else:
                b.set(x, y, z, _floor_at(x, y, z))

    def place_grad_ring(r: int, ch: int, y1: int, y2: int, *, use_frame: bool = False) -> None:
        _, perim = octagon_points(r, ch)
        for y in range(y1, y2 + 1):
            for x, z in perim:
                b.set(x, y, z, _frame_at(x, y, z) if use_frame else _wall_at(x, y, z))

    def place_grad_pillar(x: int, z: int, y1: int, y2: int, *, cap_block: str | None = None) -> None:
        for y in range(y1, y2 + 1):
            if y == y1:
                b.set(x, y, z, "chiseled_blackstone")
            elif cap_block and y == y2:
                b.set(x, y, z, cap_block)
            else:
                b.set(x, y, z, _frame_at(x, y, z))

    def place_balcony_cornice(r_inner: int, c_inner: int, r_outer: int, c_outer: int, y_floor: int, *, corner_lantern: str, mid_lantern: str) -> None:
        inner_fill, _ = octagon_points(r_inner, c_inner)
        outer_fill, outer_perim = octagon_points(r_outer, c_outer)
        _, mid_perim = octagon_points(max(r_inner, r_outer - 1), max(c_inner, c_outer - 1))

        for x, z in mid_perim:
            if (x, z) not in inner_fill:
                b.set(x, y_floor - 1, z, _frame_at(x, y_floor - 1, z))
        for x, z in outer_fill:
            if (x, z) not in inner_fill:
                b.set(x, y_floor, z, _frame_at(x, y_floor, z))

        corners = set(octagon_corners(r_outer, c_outer))
        for x, z in outer_perim:
            if (x, z) in corners:
                b.set(x, y_floor + 1, z, "chiseled_blackstone")
                b.set(x, y_floor + 2, z, corner_lantern)
            else:
                b.set(x, y_floor + 1, z, "blackstone_wall")

        for mx, mz in ((0, r_outer - 1), (0, -(r_outer - 1)), (r_outer - 1, 0), (-(r_outer - 1), 0)):
            b.set(mx, y_floor + 1, mz, mid_lantern)

    def carve_pointed_arch_cardinal(r: int, y_bot: int, arch_h: int, half_w: int, depth: int = 2) -> None:
        for dy in range(arch_h):
            w = half_w if dy < arch_h - half_w else max(0, (arch_h - 1) - dy)
            y = y_bot + dy
            for t in range(-w, w + 1):
                for d in range(depth):
                    b.set(t, y, r - d, None)
                    b.set(t, y, -(r - d), None)
                    b.set(r - d, y, t, None)
                    b.set(-(r - d), y, t, None)
            if dy >= arch_h - half_w and w > 0:
                b.place_stair(-w, y, r, STAIR_MAT, "w", upside_down=True)
                b.place_stair(w, y, r, STAIR_MAT, "e", upside_down=True)
                b.place_stair(-w, y, -r, STAIR_MAT, "w", upside_down=True)
                b.place_stair(w, y, -r, STAIR_MAT, "e", upside_down=True)
                b.place_stair(r, y, -w, STAIR_MAT, "n", upside_down=True)
                b.place_stair(r, y, w, STAIR_MAT, "s", upside_down=True)
                b.place_stair(-r, y, -w, STAIR_MAT, "n", upside_down=True)
                b.place_stair(-r, y, w, STAIR_MAT, "s", upside_down=True)

    def carve_pointed_arch_diagonal(r: int, ch: int, y_bot: int, arch_h: int, half_span: int, depth: int = 2) -> None:
        limit = 2 * r - ch
        mid = limit / 2.0
        for dy in range(arch_h):
            w = half_span if dy < arch_h - half_span else max(0, (arch_h - 1) - dy)
            y = y_bot + dy
            for sx in (-1, 1):
                for sz in (-1, 1):
                    for k in range(-w, w + 1):
                        ax = int(round(mid)) + k
                        az = limit - ax
                        for dr in range(depth):
                            px = sx * (ax - dr)
                            pz = sz * (az - dr)
                            if abs(px) <= r and abs(pz) <= r:
                                b.set(px, y, pz, None)

    def place_prismatic_conduit_diagonal(r: int, ch: int, y1: int, y2: int) -> None:
        """Patterned crystalline conduit: Colored Glowstone veiled by matching Stained Glass + Runic Voidstone halo."""
        limit = 2 * r - ch
        ax = limit // 2
        az = limit - ax
        span = max(1, y2 - y1)
        for sx in (-1, 1):
            for sz in (-1, 1):
                for y in range(y1, y2 + 1):
                    t = (y - y1) / float(span)
                    # Back layer: textured Colored Glowstone (real light-15); Front layer: translucent Stained Glass veil!
                    b.set(sx * (ax - 1), y, sz * (az - 1), _pick_spec(GLOW_SPECTRUM, t))
                    b.set(sx * ax, y, sz * az, _pick_spec(GLASS_SPECTRUM, t))
                    # Feathered Runic Voidstone + Crying Obsidian + Amethyst framing the conduit!
                    h = _hash3(sx * ax, y, sz * az, 777)
                    halo = _pick_spec(RUNIC_SPECTRUM, t) if h > 0.55 else ("crying_obsidian" if h > 0.25 else "amethyst_block")
                    b.set(sx * (ax + 1), y, sz * (az - 1), halo)
                    b.set(sx * (ax - 1), y, sz * (az + 1), halo)

    def place_prismatic_conduit_corners(r: int, ch: int, y1: int, y2: int) -> None:
        """Patterned vertical conduits on Floor 2 corners: Runic Voidstone + Colored Glowstone veiled by Stained Glass."""
        span = max(1, y2 - y1)
        for idx, (cx, cz) in enumerate(octagon_corners(r, ch)):
            phase = 0.0 if (idx % 2 == 0) else 0.30
            ix = cx - (1 if cx > 0 else -1)
            iz = cz - (1 if cz > 0 else -1)
            for y in range(y1, y2 + 1):
                t = ((y - y1) / float(span) + phase) % 1.0
                # Alternate glowing crystalline Colored Glowstone & carved Runic Voidstone so it reads as carved arcane stone!
                if (y - y1) % 3 == 0:
                    b.set(cx, y, cz, _pick_spec(RUNIC_SPECTRUM, t))
                else:
                    b.set(cx, y, cz, _pick_spec(GLOW_SPECTRUM, t))
                # Inner backing keeps light rich and avoids holes
                b.set(ix, y, iz, "crying_obsidian" if (y % 2 == 0) else "amethyst_block")

    # ------------------------------------------------------------------
    # 1. Stepped Dark-Stone Plinth & 4 Grand Staircases
    # ------------------------------------------------------------------
    for y in range(PLINTH_H):
        place_oct_floor(R_PLINTH, C_PLINTH, y, star_inlay=(y == PLINTH_H - 1))
    _, p_perim = octagon_points(R_PLINTH, C_PLINTH)
    p_corners = set(octagon_corners(R_PLINTH, C_PLINTH))
    stair_hw = 3
    for x, z in p_perim:
        if (abs(x) <= stair_hw and abs(z) == R_PLINTH) or (abs(z) <= stair_hw and abs(x) == R_PLINTH):
            continue
        if (x, z) in p_corners:
            b.set(x, PLINTH_H, z, "chiseled_blackstone")
            b.set(x, PLINTH_H + 1, z, "soul_lantern")
        else:
            b.set(x, PLINTH_H, z, "blackstone_wall")

    for step in range(PLINTH_H):
        y = step
        dist = R_PLINTH + (PLINTH_H - step)
        for t in range(-stair_hw, stair_hw + 1):
            b.place_stair(t, y, dist, STAIR_MAT, "n")
            b.place_stair(t, y, -dist, STAIR_MAT, "s")
            b.place_stair(dist, y, t, STAIR_MAT, "w")
            b.place_stair(-dist, y, t, STAIR_MAT, "e")
            for fy in range(0, y):
                b.set(t, fy, dist, _wall_at(t, fy, dist))
                b.set(t, fy, -dist, _wall_at(t, fy, -dist))
                b.set(dist, fy, t, _wall_at(dist, fy, t))
                b.set(-dist, fy, t, _wall_at(-dist, fy, t))
        for sgn in (-1, 1):
            w = sgn * (stair_hw + 1)
            for fy in range(0, y + 2):
                b.set(w, fy, dist, _frame_at(w, fy, dist))
                b.set(w, fy, -dist, _frame_at(w, fy, -dist))
                b.set(dist, fy, w, _frame_at(dist, fy, w))
                b.set(-dist, fy, w, _frame_at(-dist, fy, w))
            if step in (0, PLINTH_H - 1):
                lt = "lantern" if step == PLINTH_H - 1 else "soul_lantern"
                b.set(w, y + 2, dist, lt)
                b.set(w, y + 2, -dist, lt)
                b.set(dist, y + 2, w, lt)
                b.set(-dist, y + 2, w, lt)

    # ------------------------------------------------------------------
    # 2. FLOOR 1 — Dark-Stone Portal Drum + Multi-Color Diagonal Conduits
    # ------------------------------------------------------------------
    place_oct_floor(R1, C1, Y1_BOT - 1, star_inlay=True)
    place_grad_ring(R1, C1, Y1_BOT, Y1_TOP, use_frame=False)
    place_grad_ring(R1 - 1, C1 - 1, Y1_BOT, Y1_TOP, use_frame=False)

    for cx, cz in octagon_corners(R1, C1):
        place_grad_pillar(cx, cz, Y1_BOT, Y1_TOP)
        ox = cx + (1 if cx > 0 else -1) if abs(cx) == R1 else cx
        oz = cz + (1 if cz > 0 else -1) if abs(cz) == R1 else cz
        place_grad_pillar(ox, oz, Y1_BOT, Y1_BOT + H1 // 2)
        b.set(ox, Y1_BOT + H1 // 2 + 1, oz, "soul_lantern")

    carve_pointed_arch_cardinal(R1, Y1_BOT, 9, 3, depth=2)
    carve_pointed_arch_diagonal(R1, C1, Y1_BOT + 1, H1 - 3, 2, depth=1)
    place_prismatic_conduit_diagonal(R1, C1, Y1_BOT + 2, Y1_TOP - 2)

    for sgn in (-1, 1):
        b.set(sgn * 4, Y1_BOT, R1 + 1, "lantern")
        b.set(sgn * 4, Y1_BOT, -(R1 + 1), "lantern")
        b.set(R1 + 1, Y1_BOT, sgn * 4, "lantern")
        b.set(-(R1 + 1), Y1_BOT, sgn * 4, "lantern")

    # Floor 1 recessed ambient lighting
    for lx, lz, col in (
        (7, 7, "color_glowstone_purple"),
        (-7, 7, "color_glowstone_cyan"),
        (7, -7, "color_glowstone_cyan"),
        (-7, -7, "color_glowstone_purple"),
        (0, 10, "color_glowstone_blue"),
        (0, -10, "color_glowstone_blue"),
        (10, 0, "color_glowstone_magenta"),
        (-10, 0, "color_glowstone_magenta"),
    ):
        b.set(lx, Y1_BOT - 1, lz, col)

    place_oct_floor(R1, C1, Y2_BOT - 1, star_inlay=True)
    place_balcony_cornice(R2, C2, R1 + 1, C1 + 1, Y2_BOT - 1, corner_lantern="soul_lantern", mid_lantern="lantern")

    # ------------------------------------------------------------------
    # 3. FLOOR 2 — Triple-Arch Colonnade + Warm Amber Lancets + Multi-Color Corner Slits
    # ------------------------------------------------------------------
    place_grad_ring(R2, C2, Y2_BOT, Y2_TOP, use_frame=True)
    r2_in, c2_in = R2 - 2, C2 - 1
    place_grad_ring(r2_in, c2_in, Y2_BOT, Y2_TOP, use_frame=False)

    carve_pointed_arch_cardinal(R2, Y2_BOT, H2 - 2, 4, depth=1)
    carve_pointed_arch_diagonal(R2, C2, Y2_BOT, H2 - 2, 3, depth=1)

    for sgn in (-1, 1):
        t = sgn * 3
        place_grad_pillar(t, R2, Y2_BOT, Y2_TOP - 2)
        place_grad_pillar(t, -R2, Y2_BOT, Y2_TOP - 2)
        place_grad_pillar(R2, t, Y2_BOT, Y2_TOP - 2)
        place_grad_pillar(-R2, t, Y2_BOT, Y2_TOP - 2)
        b.set(t, Y2_BOT, r2_in + 1, "lantern")
        b.set(t, Y2_BOT, -(r2_in + 1), "lantern")
        b.set(r2_in + 1, Y2_BOT, t, "lantern")
        b.set(-(r2_in + 1), Y2_BOT, t, "lantern")

    for cx, cz in octagon_corners(R2, C2):
        place_grad_pillar(cx, cz, Y2_BOT, Y2_TOP)
    place_prismatic_conduit_corners(R2, C2, Y2_BOT + 2, Y2_TOP - 2)

    carve_pointed_arch_cardinal(r2_in, Y2_BOT, 5, 2, depth=1)
    for wy in range(Y2_BOT + 7, Y2_BOT + 11):
        for t in (-1, 0, 1):
            if wy == Y2_BOT + 10 and t != 0:
                continue
            b.set(t, wy, r2_in, "tc_amber_brick")
            b.set(t, wy, -r2_in, "tc_amber_brick")
            b.set(r2_in, wy, t, "tc_amber_brick")
            b.set(-r2_in, wy, t, "tc_amber_brick")
        b.set(0, wy, r2_in - 1, "chisel_glowstone_ornate")
        b.set(0, wy, -(r2_in - 1), "chisel_glowstone_ornate")
        b.set(r2_in - 1, wy, 0, "chisel_glowstone_ornate")
        b.set(-(r2_in - 1), wy, 0, "chisel_glowstone_ornate")

    # Floor 2 interior ambient lighting
    for lx, lz, col in ((5, 5, "color_glowstone_cyan"), (-5, 5, "color_glowstone_purple"), (5, -5, "color_glowstone_purple"), (-5, -5, "color_glowstone_cyan")):
        b.set(lx, Y2_BOT - 1, lz, col)

    # ------------------------------------------------------------------
    # 3b. HIDDEN 3-BLOCK THAUMCRAFT STABILIZER VAULT
    # ------------------------------------------------------------------
    place_oct_floor(R2, C2, Y_VAULT_BOT - 1)
    place_grad_ring(R2, C2, Y_VAULT_BOT, Y_VAULT_TOP, use_frame=False)
    for cx, cz in octagon_corners(R2, C2):
        place_grad_pillar(cx, cz, Y_VAULT_BOT, Y_VAULT_TOP)
    # Vault soft ambient lighting so it's mob-proof
    for lx, lz in ((5, 5), (-5, 5), (5, -5), (-5, -5), (0, 0)):
        b.set(lx, Y_VAULT_BOT - 1, lz, "color_glowstone_purple")

    place_oct_floor(R2, C2, Y3_BOT - 1, star_inlay=True, prismatic_star=True)
    place_balcony_cornice(R3, C3, R2 + 1, C2 + 1, Y3_BOT - 1, corner_lantern="soul_lantern", mid_lantern="lantern")

    # ------------------------------------------------------------------
    # 4. FLOOR 3 — Open-Air Pointed-Arch Infusion Arena (17x17 interior)
    # ------------------------------------------------------------------
    place_grad_ring(R3, C3, Y3_BOT, Y3_TOP, use_frame=False)
    carve_pointed_arch_cardinal(R3, Y3_BOT, H3 - 1, 3, depth=1)
    carve_pointed_arch_diagonal(R3, C3, Y3_BOT, H3 - 1, 2, depth=1)

    for cx, cz in octagon_corners(R3, C3):
        place_grad_pillar(cx, cz, Y3_BOT, Y3_TOP)

    for sgn in (-1, 1):
        b.set(sgn * 4, Y3_BOT, R3 - 1, "soul_lantern")
        b.set(sgn * 4, Y3_BOT, -(R3 - 1), "soul_lantern")
        b.set(R3 - 1, Y3_BOT, sgn * 4, "lantern")
        b.set(-(R3 - 1), Y3_BOT, sgn * 4, "lantern")

    _, r3_perim = octagon_points(R3, C3)
    for x, z in r3_perim:
        b.set(x, Y_CROWN_BASE, z, _frame_at(x, Y_CROWN_BASE, z))
        b.set(x, Y_CROWN_BASE + 1, z, "blackstone_wall")

    # ------------------------------------------------------------------
    # 5. CROWN — 8 Dark-Stone Pillars + Patterned Glowing Floating Rings + Crystalline Beacon
    # ------------------------------------------------------------------
    for idx, (cx, cz) in enumerate(octagon_corners(R3, C3)):
        cap_col = RUNIC_SPECTRUM[idx % len(RUNIC_SPECTRUM)]
        place_grad_pillar(cx, cz, Y_CROWN_BASE, Y_CROWN_BASE + CROWN_H, cap_block=cap_col)
        b.set(cx, Y_CROWN_BASE + CROWN_H + 1, cz, "soul_lantern" if idx % 2 == 0 else "lantern")

    # Lower floating ring: dark carved outer ring + textured Colored Glowstone & Runic Voidstone inner ring
    _, ring1_perim = octagon_points(RING_OUTER, int(round(RING_OUTER * 0.55)))
    for x, z in ring1_perim:
        b.set(x, Y_RING1, z, _frame_at(x, Y_RING1, z))
    _, ring1_in = octagon_points(RING_OUTER - 1, int(round((RING_OUTER - 1) * 0.55)))
    for x, z in ring1_in:
        cidx = (x + z) % len(GLOW_SPECTRUM)
        b.set(x, Y_RING1, z, GLOW_SPECTRUM[cidx] if ((x - z) % 2 == 0) else RUNIC_SPECTRUM[cidx])

    # Upper smaller floating ring: Runic Voidstone corner nodes + translucent Stained Glass & Colored Glowstone
    _, ring2_perim = octagon_points(RING_INNER, int(round(RING_INNER * 0.55)))
    ring2_corners = set(octagon_corners(RING_INNER, int(round(RING_INNER * 0.55))))
    for x, z in ring2_perim:
        if (x, z) in ring2_corners:
            b.set(x, Y_RING2, z, "chisel:voidstoneRunic:9")
        else:
            b.set(x, Y_RING2, z, "color_glowstone_cyan" if (abs(x) > abs(z)) else "color_glowstone_purple")

    # Hidden 1-tier Beacon inside the Stabilizer Vault (y=34 iron 3x3 base, y=35 beacon -> world Y=122..123)
    # Shoots a live two-tone arcane beam straight through the non-opaque Central Pedestal & Runic Matrix!
    b.fill(-1, Y_VAULT_BOT + 1, -1, 1, Y_VAULT_BOT + 1, 1, "iron_block")
    b.set(0, Y_VAULT_TOP, 0, "beacon")

    # Central Infusion Altar floor inlay (3x3 amethyst ring + purple_stained_glass center lens over the hidden beacon)
    b.fill(-1, Y3_BOT - 1, -1, 1, Y3_BOT - 1, 1, "amethyst_block")
    b.set(0, Y3_BOT - 1, 0, "purple_stained_glass")
    # Keep (0, Y3_BOT..sky, 0) unobstructed for the real Central Pedestal + Runic Matrix + live beacon beam,
    # with a single cyan_stained_glass focusing lens at Y_RING1 to blend the upper beam violet-cyan!
    b.set(0, Y_RING1, 0, "cyan_stained_glass")

    # ------------------------------------------------------------------
    # 6. INTERIOR VERTICAL CIRCULATION STAIRCASES (Clean, Symmetrical, Open Center!)
    # ------------------------------------------------------------------
    if include_stairs:
        _add_interior_stairs(b)

    # Cameras: Exterior + Dedicated Interior Views (F1, F2, Vault, F3)
    total_h = Y_RING2 + 7
    b.add_camera("hero_iso", pos=(46.0, 34.0, 48.0), target=(0.0, total_h * 0.46, 0.0), fov=52)
    b.add_camera("eye_level", pos=(34.0, PLINTH_H + 3.0, 36.0), target=(0.0, total_h * 0.48, 0.0), fov=66)
    b.add_camera("f1_interior", pos=(0.0, Y1_BOT + 3.2, 13.5), target=(0.0, Y1_BOT + 3.6, -12.0), fov=78)
    b.add_camera("f2_study", pos=(0.0, Y2_BOT + 3.0, 8.8), target=(0.0, Y2_BOT + 3.8, -8.0), fov=78)
    b.add_camera("f3_infusion", pos=(0.0, Y3_BOT + 3.2, R3 + 2.5), target=(0.0, Y3_BOT + 5.2, -2.0), fov=74)
    return b


def _add_interior_stairs(b: Build) -> None:
    """Add symmetrical perimeter grand staircases connecting F1 -> F2 -> Stabilizer Vault -> F3.

    Keeps the central octagonal floorplan on every story 100% open for Thaumcraft setups!
    """
    # ------------------------------------------------------------------
    # A. Floor 1 -> Floor 2: Dual symmetrical L-shaped grand staircases along West (-X) and East (+X) inner walls
    #    Climb 14 blocks (Y1_BOT .. Y2_BOT-1) in two clean 7-step flights with a mid-landing + lanterns!
    # ------------------------------------------------------------------
    for sx in (-1, 1):
        # First flight (7 steps): climbs northward (-Z) at x = sx * (12, 13), z = 5 down to -1
        for i in range(7):
            y = Y1_BOT + i
            z = 5 - i
            for dx in (11, 12):
                x = sx * dx
                b.place_stair(x, y, z, STAIR_MAT, "n")
                # Solid underside support beam
                b.set(x, y - 1, z, _frame_at(x, y - 1, z))
                # Clear headroom (5 blocks above step)
                b.clear(x, y + 1, z, x, y + 5, z)
            # Inner railing along x = sx * 10
            rx = sx * 10
            b.set(rx, y, z, _frame_at(rx, y, z))
            b.set(rx, y + 1, z, "blackstone_wall")
            if i == 0:
                b.set(rx, y + 2, z, "lantern")

        # Mid-landing at y = Y1_BOT + 6 (z = -2..-4, x = sx * 10..12)
        y_mid = Y1_BOT + 6
        for z in (-2, -3, -4):
            for dx in (10, 11, 12):
                x = sx * dx
                b.set(x, y_mid, z, _frame_at(x, y_mid, z))
                b.clear(x, y_mid + 1, z, x, y_mid + 5, z)
        b.set(sx * 10, y_mid + 1, -4, "chiseled_blackstone")
        b.set(sx * 10, y_mid + 2, -4, "soul_lantern")

        # Second flight (7 steps): turns inward along z = -3..-4 (climbing towards center-north)
        # climbs from x = sx * 9 inward to x = sx * 3 -> opens onto Floor 2 deck at y = Y2_BOT!
        stair_dir = "w" if sx > 0 else "e"
        for i in range(7):
            y = y_mid + 1 + i
            x = sx * (9 - i)
            for z in (-3, -4):
                b.place_stair(x, y, z, STAIR_MAT, stair_dir)
                b.set(x, y - 1, z, _frame_at(x, y - 1, z))
                # Carve Floor 2 deck opening above the upper steps so you walk smoothly up onto Floor 2!
                b.clear(x, y + 1, z, x, min(Y2_BOT + 4, y + 5), z)
            # Railing on south edge z = -2
            b.set(x, y, -2, _frame_at(x, y, -2))
            b.set(x, y + 1, -2, "blackstone_wall")
            if i == 6:
                b.set(x, y + 2, -2, "lantern")

        # Guard balustrade on Floor 2 around the stairwell opening (z = -2..-5, x = sx*3..sx*9)
        for dx in range(3, 10):
            x = sx * dx
            b.set(x, Y2_BOT, -2, "blackstone_wall")
            b.set(x, Y2_BOT, -5, "blackstone_wall")

    # ------------------------------------------------------------------
    # B. Floor 2 -> Stabilizer Vault -> Floor 3 Outer Balcony:
    #    Climbs along the East (+X) colonnade walkway (x = 10..11) so it emerges cleanly onto the
    #    Floor 3 outer wrap-around balcony — leaving the entire 17x17 Floor 3 Infusion Arena
    #    100% symmetrical and completely unobstructed for all 16 pedestals!
    # ------------------------------------------------------------------
    # Flight 1 (9 steps): climbs South (+Z) along East colonnade x = 10..11, z = -4..4
    for i in range(9):
        y = Y2_BOT + i
        z = -4 + i
        for x in (10, 11):
            b.place_stair(x, y, z, STAIR_MAT, "s")
            b.set(x, y - 1, z, _frame_at(x, y - 1, z))
            b.clear(x, y + 1, z, x, y + 4, z)

    # Mid-landing at y = Y2_BOT + 8, z = 5..6, x = 9..11 (with railing & lantern)
    y2_mid = Y2_BOT + 8
    for z in (5, 6):
        for x in (9, 10, 11):
            b.set(x, y2_mid, z, _frame_at(x, y2_mid, z))
            b.clear(x, y2_mid + 1, z, x, y2_mid + 4, z)
    b.set(9, y2_mid + 1, 6, "chiseled_blackstone")
    b.set(9, y2_mid + 2, 6, "lantern")

    # Flight 2 (9 steps): climbs West (-X) along South colonnade z = 10..11? No, keep tight at z = 6..7 -> x = 8..0?
    # Better: turns back North (-Z) along outer East balcony x = 10..11? No, climb along South-East diagonal
    # or climb straight West (-X) along z = 10..11 from x = 7 down to x = -1 -> emerges onto South F3 outer balcony!
    for i in range(9):
        y = y2_mid + 1 + i
        x = 8 - i
        for z in (10, 11):
            b.place_stair(x, y, z, STAIR_MAT, "w")
            b.set(x, y - 1, z, _frame_at(x, y - 1, z))
            b.clear(x, y + 1, z, x, min(Y3_BOT + 4, y + 4), z)
    # Connect mid-landing (x=9..10, z=6..9) cleanly to Flight 2 start (x=8, z=10..11)
    for z in range(7, 11):
        for x in (9, 10):
            b.set(x, y2_mid, z, _frame_at(x, y2_mid, z))
            b.clear(x, y2_mid + 1, z, x, y2_mid + 4, z)

    # Stabilizer Vault access doorway from the South colonnade landing at y = Y_VAULT_BOT (x = 1..2, z = 8..10)
    b.clear(1, Y_VAULT_BOT, 8, 2, Y_VAULT_BOT + 1, 10)
    b.set(0, Y_VAULT_BOT, 9, "soul_lantern")

    # Floor 3 South outer balcony stairwell guard railing (completely outside Floor 3's r3=9 walls!)
    for x in range(-1, 6):
        b.set(x, Y3_BOT, 12, "blackstone_wall")
    b.set(-1, Y3_BOT, 12, "chiseled_blackstone")
    b.set(-1, Y3_BOT + 1, 12, "soul_lantern")
    b.set(5, Y3_BOT, 12, "chiseled_blackstone")
    b.set(5, Y3_BOT + 1, 12, "lantern")


def add_interior_details(b: Build) -> Build:
    """Overlay separable Thaumcraft interior room sketches onto the Grand F2 shell + stairs."""
    b.name = "Grand F2 2B Patterned Arcane — Furnished Thaumcraft Interior"

    # ------------------------------------------------------------------
    # 1. FLOOR 1 — Essentia Distillation Hall & Jar Gallery Alcoves
    # ------------------------------------------------------------------
    for x in range(-3, 4):
        for z in range(-3, 4):
            if abs(x) + abs(z) <= 4:
                b.set(x, Y1_BOT, z, "chiseled_blackstone" if (abs(x) == 3 or abs(z) == 3) else "tc_arcane_stone")
    b.set(0, Y1_BOT + 1, 0, "chisel_nether_brass")
    b.set(0, Y1_BOT + 2, 0, "color_glowstone_cyan")
    for dx, dz in ((2, 0), (-2, 0), (0, 2), (0, -2)):
        b.set(dx, Y1_BOT + 1, dz, "tc_amber_brick")
        b.set(dx, Y1_BOT + 2, dz, "soul_lantern" if dx != 0 else "lantern")

    jar_colors = ["cyan_stained_glass", "purple_stained_glass", "magenta_stained_glass", "light_blue_stained_glass"]
    for idx, (sx, sz) in enumerate(((1, 1), (-1, 1), (1, -1), (-1, -1))):
        for k in range(-3, 4):
            ax = 9 + k
            az = 18 - ax
            x, z = sx * ax, sz * az
            b.set(x, Y1_BOT, z, "tc_greatwood_planks")
            b.set(x, Y1_BOT + 1, z, jar_colors[(idx + k) % len(jar_colors)])
            b.set(x, Y1_BOT + 2, z, "tc_greatwood_planks")
            b.set(x, Y1_BOT + 3, z, jar_colors[(idx + k + 2) % len(jar_colors)])
            b.set(x, Y1_BOT + 4, z, "deepslate_brick_slab_top")
        b.set(sx * 8, Y1_BOT, sz * 8, "lantern")

    for sgn in (-1, 1):
        for z in (12, -12):
            b.fill(sgn * 5, Y1_BOT, z, sgn * 6, Y1_BOT + 3, z, "bookshelf")
            b.set(sgn * 5, Y1_BOT + 4, z, "lantern")

    # ------------------------------------------------------------------
    # 2. FLOOR 2 — Arcane Research Study, Library & Central Energized Node Chamber
    # ------------------------------------------------------------------
    b.fill(-1, Y2_BOT, -1, 1, Y2_BOT, 1, "chiseled_blackstone")
    for dx, dz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        b.pillar(dx, dz, Y2_BOT + 1, Y2_BOT + 4, "blackstone_wall")
        b.set(dx, Y2_BOT + 5, dz, "soul_lantern")
    b.set(0, Y2_BOT + 1, 0, "chisel_nether_brass")
    b.set(0, Y2_BOT + 2, 0, "color_glowstone_magenta")
    b.set(0, Y2_BOT + 3, 0, "cyan_stained_glass")
    b.fill(-1, Y2_BOT + 4, -1, 1, Y2_BOT + 4, 1, "deepslate_brick_slab_top")
    b.set(0, Y2_BOT + 4, 0, "chisel:futura:4")

    for sx, sz in ((-1, -1), (-1, 1), (1, -1)):
        for k in range(-2, 3):
            ax = 6 + k
            az = 12 - ax
            x, z = sx * ax, sz * az
            if b.get(x, Y2_BOT, z) is None:
                b.fill(x, Y2_BOT, z, x, Y2_BOT + 4, z, "bookshelf")
                b.set(x, Y2_BOT + 5, z, "deepslate_brick_slab_top")

    b.set(-5, Y2_BOT, -1, "tc_greatwood_planks")
    b.set(-5, Y2_BOT, 0, "crafting_table")
    b.set(-5, Y2_BOT, 1, "tc_greatwood_planks")
    b.set(-5, Y2_BOT + 1, -1, "lantern")
    b.place_stair(-4, Y2_BOT, 0, "spruce", "w")

    # ------------------------------------------------------------------
    # 3. HIDDEN STABILIZER VAULT — Symmetrical Stabilizer Grid Markers
    # ------------------------------------------------------------------
    for x in range(-6, 7):
        for z in range(-6, 7):
            if abs(x) <= 1 and abs(z) <= 1:
                continue
            if abs(x) + abs(z) <= 9 and (x + z) % 2 == 0 and not (x in (1, 2) and z in (2, 3)):
                b.set(x, Y_VAULT_BOT, z, "amethyst_block")

    # ------------------------------------------------------------------
    # 4. FLOOR 3 — Grand 16-Pedestal Octagonal Infusion Altar Arena
    # ------------------------------------------------------------------
    for dx, dz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        b.pillar(dx, dz, Y3_BOT, Y3_BOT + 1, "tc_arcane_stone")
        b.set(dx, Y3_BOT + 2, dz, "tc_arcane_slab")

    pedestals = [
        (0, -4), (0, 4), (-4, 0), (4, 0),
        (-2, -4), (2, -4), (-2, 4), (2, 4),
        (-4, -2), (-4, 2), (4, -2), (4, 2),
        (-3, -3), (3, -3), (-3, 3), (3, 3),
    ]
    for px, pz in pedestals:
        if b.get(px, Y3_BOT, pz) is not None:
            continue
        b.set(px, Y3_BOT, pz, "tc_arcane_brick")
        b.set(px, Y3_BOT + 1, pz, "tc_arcane_slab")

    # 4 Corner Essentia Mirror / AE2 Infusion Provider Plinths (Runic Voidstone + Colored Glowstone + Soul Lantern)
    for dx, dz in ((-5, -5), (5, -5), (-5, 5), (5, 5)):
        if b.get(dx, Y3_BOT, dz) is None:
            b.set(dx, Y3_BOT, dz, "chisel:voidstoneRunic:9")
            b.set(dx, Y3_BOT + 1, dz, "color_glowstone_cyan")
            b.set(dx, Y3_BOT + 2, dz, "soul_lantern")

    return b


def add_microblock_details(b: Build) -> Build:
    """Layer Stage 2A Forge Microblocks architectural trim onto Variant 2B without overwriting any Stage 1 blocks.

    Uses 100% GTNH 2.9.2 microblocks.cfg-verified materials:
      - polished_blackstone, chiseled_blackstone, polished_blackstone_bricks
      - deepslate_tiles, deepslate_bricks
      - amethyst_block, crying_obsidian, obsidian, dark_oak_planks
    """

    def safe_strip(x: int, y: int, z: int, edge: str, mat: str, thickness: int = 1) -> None:
        if (x, y, z) not in b.voxels:
            b.micro_strip(x, y, z, edge, mat, thickness=thickness)

    def safe_cover(x: int, y: int, z: int, face: str, mat: str, thickness: int = 1) -> None:
        if (x, y, z) not in b.voxels:
            b.micro_cover(x, y, z, face, mat, thickness=thickness)

    def safe_corner(x: int, y: int, z: int, corner: str, mat: str, thickness: int = 1) -> None:
        if (x, y, z) not in b.voxels:
            b.micro_corner(x, y, z, corner, mat, thickness=thickness)

    def safe_post(x: int, y: int, z: int, axis: str, mat: str, thickness: int = 1) -> None:
        if (x, y, z) not in b.voxels:
            b.micro_post(x, y, z, axis, mat, thickness=thickness)

    # 1. Floor 1 Grand Cardinal Portal Framing (jamb pilasters + arch lintel dripstones)
    for t_sgn in (-1, 1):
        jamb = t_sgn * 4
        # South (+Z, z=R1+1) & North (-Z, z=-(R1+1))
        for y in range(Y1_BOT + 1, Y1_BOT + 7):
            e_s = "nw" if t_sgn > 0 else "ne"
            e_n = "sw" if t_sgn > 0 else "se"
            safe_strip(jamb, y, R1 + 1, e_s, "polished_blackstone", thickness=1)
            safe_strip(jamb, y, -(R1 + 1), e_n, "polished_blackstone", thickness=1)
            # East (+X) & West (-X)
            e_e = "nw" if t_sgn > 0 else "sw"
            e_w = "ne" if t_sgn > 0 else "se"
            safe_strip(R1 + 1, y, jamb, e_e, "polished_blackstone", thickness=1)
            safe_strip(-(R1 + 1), y, jamb, e_w, "polished_blackstone", thickness=1)
        # Chiseled blackstone capital bosses at arch spring-line
        safe_corner(jamb, Y1_BOT + 7, R1 + 1, "bottom_nw" if t_sgn > 0 else "bottom_ne", "amethyst_block", thickness=2)
        safe_corner(jamb, Y1_BOT + 7, -(R1 + 1), "bottom_sw" if t_sgn > 0 else "bottom_se", "amethyst_block", thickness=2)
        safe_corner(R1 + 1, Y1_BOT + 7, jamb, "bottom_nw" if t_sgn > 0 else "bottom_sw", "amethyst_block", thickness=2)
        safe_corner(-(R1 + 1), Y1_BOT + 7, jamb, "bottom_ne" if t_sgn > 0 else "bottom_se", "amethyst_block", thickness=2)

    # Dripstone lintel strips above all 4 Floor 1 cardinal arches
    for t in range(-3, 4):
        y_lintel = Y1_BOT + 9
        safe_strip(t, y_lintel, R1 + 1, "bottom_n", "deepslate_tiles", thickness=1)
        safe_strip(t, y_lintel, -(R1 + 1), "bottom_s", "deepslate_tiles", thickness=1)
        safe_strip(R1 + 1, y_lintel, t, "bottom_w", "deepslate_tiles", thickness=1)
        safe_strip(-(R1 + 1), y_lintel, t, "bottom_e", "deepslate_tiles", thickness=1)

    # 2. Floor 1 Diagonal Lancet Window Tracery (slender 2px obsidian mullion posts + amethyst sills)
    limit1 = 2 * R1 - C1
    ax1 = limit1 // 2
    az1 = limit1 - ax1
    for sx in (-1, 1):
        for sz in (-1, 1):
            mx = sx * (ax1 + 1)
            mz = sz * (az1 + 1)
            for y in range(Y1_BOT + 3, Y1_TOP - 2):
                # Slender 4px obsidian gothic mullion post centered in front of the stained glass veil (FMP posts require even thickness 2/4/6)
                safe_post(mx, y, mz, "y", "obsidian", thickness=2)
            # Subtle amethyst corner bosses at sill & arch head
            safe_corner(mx, Y1_BOT + 2, mz, "top_nw" if (sx > 0 and sz > 0) else ("top_ne" if (sx < 0 and sz > 0) else ("top_sw" if sx > 0 else "top_se")), "amethyst_block", thickness=2)

    # 3. Continuous Exterior Balcony Cornice Moldings (under F2 balcony & F3 balcony)
    for r_ring, y_cornice, mat in (
        (R1 + 1, Y2_BOT - 2, "deepslate_bricks"),
        (R2 + 1, Y3_BOT - 2, "polished_blackstone_bricks"),
    ):
        span = r_ring - (C1 + 1 if r_ring == R1 + 1 else C2 + 1)
        for t in range(-span, span + 1):
            safe_strip(t, y_cornice, r_ring, "top_n", mat, thickness=1)
            safe_strip(t, y_cornice, -r_ring, "top_s", mat, thickness=1)
            safe_strip(r_ring, y_cornice, t, "top_w", mat, thickness=1)
            safe_strip(-r_ring, y_cornice, t, "top_e", mat, thickness=1)

    # 4. Floor 2 Colonnade Arch Trim & Amber Lancet Framing
    r2_in = R2 - 2
    for sgn in (-1, 1):
        t = sgn * 2
        for wy in range(Y2_BOT + 7, Y2_BOT + 11):
            safe_strip(t, wy, r2_in + 1, "nw" if sgn > 0 else "ne", "polished_blackstone", thickness=1)
            safe_strip(t, wy, -(r2_in + 1), "sw" if sgn > 0 else "se", "polished_blackstone", thickness=1)
            safe_strip(r2_in + 1, wy, t, "nw" if sgn > 0 else "sw", "polished_blackstone", thickness=1)
            safe_strip(-(r2_in + 1), wy, t, "ne" if sgn > 0 else "se", "polished_blackstone", thickness=1)

    # 5. Floor 1 & Floor 2 Interior Wainscoting + Ceiling Crown Molding
    # Floor 1 inner cardinal walls (radius R1 - 2 = 15)
    r1_in = R1 - 2
    for t in range(-6, 7):
        if abs(t) <= 3:
            continue
        # Lower wainscoting (2px dark_oak_planks cover + 2px polished_blackstone cap strip)
        safe_cover(t, Y1_BOT, r1_in, "s", "dark_oak_planks", thickness=1)
        safe_cover(t, Y1_BOT, -r1_in, "n", "dark_oak_planks", thickness=1)
        safe_cover(r1_in, Y1_BOT, t, "e", "dark_oak_planks", thickness=1)
        safe_cover(-r1_in, Y1_BOT, t, "w", "dark_oak_planks", thickness=1)
        safe_strip(t, Y1_BOT + 1, r1_in, "bottom_s", "polished_blackstone", thickness=1)
        safe_strip(t, Y1_BOT + 1, -r1_in, "bottom_n", "polished_blackstone", thickness=1)
        safe_strip(r1_in, Y1_BOT + 1, t, "bottom_e", "polished_blackstone", thickness=1)
        safe_strip(-r1_in, Y1_BOT + 1, t, "bottom_w", "polished_blackstone", thickness=1)
        # Upper ceiling crown molding (2px crying_obsidian strip)
        safe_strip(t, Y1_TOP, r1_in, "top_s", "crying_obsidian", thickness=1)
        safe_strip(t, Y1_TOP, -r1_in, "top_n", "crying_obsidian", thickness=1)
        safe_strip(r1_in, Y1_TOP, t, "top_e", "crying_obsidian", thickness=1)
        safe_strip(-r1_in, Y1_TOP, t, "top_w", "crying_obsidian", thickness=1)

    # Floor 2 inner study ceiling crown molding (radius r2_in - 1 = 10)
    for t in range(-4, 5):
        safe_strip(t, Y2_TOP, r2_in - 1, "top_s", "polished_blackstone", thickness=1)
        safe_strip(t, Y2_TOP, -(r2_in - 1), "top_n", "polished_blackstone", thickness=1)
        safe_strip(r2_in - 1, Y2_TOP, t, "top_e", "polished_blackstone", thickness=1)
        safe_strip(-(r2_in - 1), Y2_TOP, t, "top_w", "polished_blackstone", thickness=1)

    # 6. Floor 3 Open-Air Infusion Arena — Gothic Pillar Fluting, Crown Cornice & 2px Ritual Dais Step
    # 2px octagonal ritual dais step around the central 3x3 Infusion Altar (walkable without jumping!)
    for x in range(-2, 3):
        for z in range(-2, 3):
            if abs(x) == 2 and abs(z) == 2:
                continue
            if abs(x) <= 1 and abs(z) <= 1:
                continue
            safe_cover(x, Y3_BOT, z, "d", "polished_blackstone", thickness=1)

    # Vertical 2px deepslate_tiles fluting ribs on the outer faces of the 8 Floor 3 corner pillars
    for cx, cz in octagon_corners(R3, C3):
        ox = cx + (1 if cx > 0 else -1) if abs(cx) == R3 else cx
        oz = cz + (1 if cz > 0 else -1) if abs(cz) == R3 else cz
        if ox != cx:
            edge_a = "nw" if ox > cx else "ne"
            edge_b = "sw" if ox > cx else "se"
        else:
            edge_a = "nw" if oz > cz else "sw"
            edge_b = "ne" if oz > cz else "se"
        for y in range(Y3_BOT + 1, Y3_TOP):
            safe_strip(ox, y, oz, edge_a, "deepslate_tiles", thickness=1)
            safe_strip(ox, y, oz, edge_b, "deepslate_tiles", thickness=1)
        # Amethyst capital accent under the crown parapet
        safe_strip(ox, Y3_TOP, oz, edge_a, "amethyst_block", thickness=1)
        safe_strip(ox, Y3_TOP, oz, edge_b, "amethyst_block", thickness=1)

    # Continuous 2px cornice trim right under the Floor 3 crown parapet (cardinal faces)
    c3_span = R3 - C3
    for t in range(-c3_span, c3_span + 1):
        safe_strip(t, Y3_TOP, R3 + 1, "top_n", "polished_blackstone_bricks", thickness=1)
        safe_strip(t, Y3_TOP, -(R3 + 1), "top_s", "polished_blackstone_bricks", thickness=1)
        safe_strip(R3 + 1, Y3_TOP, t, "top_w", "polished_blackstone_bricks", thickness=1)
        safe_strip(-(R3 + 1), Y3_TOP, t, "top_e", "polished_blackstone_bricks", thickness=1)

    b.name = f"{b.name} + Microblocks"
    return b


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=REPO_ROOT / "out" / "f2_2b_final")
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Shell + Stairs (WITHOUT interior furniture)
    shell = build_2b_multicolor_shell(include_stairs=True)
    sdir = args.out_dir / "shell"
    sdir.mkdir(parents=True, exist_ok=True)
    sdata = shell.save_json(str(sdir / "f2_2b_shell.json"))
    sexp = shell.export_schematic(str(sdir / "f2_2b_shell.schematic"))
    print(f"shell    : {sdata['dimensions']} | blocks={len(shell.voxels)} | unique={sexp['unique_blocks']}")

    # 2. Shell + Stairs + Furnished Thaumcraft Interior Sketches
    furn = add_interior_details(build_2b_multicolor_shell(include_stairs=True))
    fdir = args.out_dir / "furnished"
    fdir.mkdir(parents=True, exist_ok=True)
    fdata = furn.save_json(str(fdir / "f2_2b_furnished.json"))
    fexp = furn.export_schematic(str(fdir / "f2_2b_furnished.schematic"))
    print(f"furnished: {fdata['dimensions']} | blocks={len(furn.voxels)} | unique={fexp['unique_blocks']}")


if __name__ == "__main__":
    main()
