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
Y3_BOT = Y_VAULT_TOP + 2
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

    def add_dark_ceiling_vault(r_in: int, y_ceil: int, *, chandelier_drop: int = 4) -> None:
        """Add 8 radial dark-stone ceiling ribs strictly below y_ceil (the floor slab above) + a GTNH-safe Gothic chandelier."""
        y_rib = y_ceil - 1
        for d in range(2, r_in):
            for cx, cz in ((d, 0), (-d, 0), (0, d), (0, -d)):
                b.set(cx, y_rib, cz, _frame_at(cx, y_rib, cz))
                if d >= r_in - 3:
                    b.set(cx, y_rib - 1, cz, _frame_at(cx, y_rib - 1, cz))
            if d <= int(r_in * 0.72):
                for sx in (-1, 1):
                    for sz in (-1, 1):
                        b.set(sx * d, y_rib, sz * d, _frame_at(sx * d, y_rib, sz * d))
        y_ring = y_ceil - chandelier_drop
        b.set(0, y_rib, 0, "chiseled_blackstone")
        for cy in range(y_rib - 1, y_ring, -1):
            b.set(0, cy, 0, "iron_bars")
        b.set(0, y_ring, 0, "color_glowstone_cyan")
        for dx, dz in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            b.set(dx, y_rib, dz, "polished_blackstone")
            # Solid top-slab chandelier arm supporting a standing lantern (100% GTNH-safe, never pops off)
            b.set(dx, y_ring, dz, "deepslate_brick_slab_top")
            b.set(dx, y_ring + 1, dz, "lantern")

    # Floor 1 mob-proof octagonal star-spoke recessed lighting (including perimeter alcove rings -> 0 dark tiles)
    for d, col_card, col_diag in (
        (6, "color_glowstone_purple", "color_glowstone_cyan"),
        (11, "color_glowstone_blue", "color_glowstone_magenta"),
        (14, "color_glowstone_cyan", "color_glowstone_purple"),
    ):
        for lx, lz in ((d, 0), (-d, 0), (0, d), (0, -d)):
            b.set(lx, Y1_BOT - 1, lz, col_card)
        dd = int(round(d * 0.72))
        for sx in (-1, 1):
            for sz in (-1, 1):
                b.set(sx * dd, Y1_BOT - 1, sz * dd, col_diag)
    # Perimeter alcove & roofed outer plinth apron lights so all Floor 1 & apron tiles stay >= light 8
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.set(sx * 14, Y1_BOT - 1, sz * 8, "color_glowstone_blue")
            b.set(sx * 8, Y1_BOT - 1, sz * 14, "color_glowstone_blue")
            b.set(sx * 15, Y1_BOT - 1, sz * 11, "color_glowstone_purple")
            b.set(sx * 11, Y1_BOT - 1, sz * 15, "color_glowstone_purple")

    # Floor 1 dark-stone ribbed ceiling vault & Gothic chandelier
    add_dark_ceiling_vault(R1 - 2, Y1_TOP, chandelier_drop=4)

    place_oct_floor(R1, C1, Y2_BOT - 1, star_inlay=True)
    place_balcony_cornice(R2, C2, R1 + 1, C1 + 1, Y2_BOT - 1, corner_lantern="soul_lantern", mid_lantern="lantern")

    # ------------------------------------------------------------------
    # 3. FLOOR 2 — Triple-Arch Colonnade + Flush Arcane Lancets + Multi-Color Corner Slits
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
    # Flush recessed Gothic stained-glass + colored-glowstone lancets matching the 5-color Thaumic spectrum
    for wy in range(Y2_BOT + 7, Y2_BOT + 11):
        t_col = (wy - (Y2_BOT + 7)) / 3.0
        gl = _pick_spec(GLASS_SPECTRUM, t_col)
        gw = _pick_spec(GLOW_SPECTRUM, t_col)
        for t in (-1, 0, 1):
            if wy == Y2_BOT + 10 and t != 0:
                continue
            blk = gw if (t == 0 and wy in (Y2_BOT + 8, Y2_BOT + 9)) else gl
            b.set(t, wy, r2_in, blk)
            b.set(t, wy, -r2_in, blk)
            b.set(r2_in, wy, t, blk)
            b.set(-r2_in, wy, t, blk)

    # Floor 2 mob-proof octagonal star-spoke recessed lighting & dark-stone ribbed ceiling vault
    for d, col_card, col_diag in (
        (4, "color_glowstone_purple", "color_glowstone_cyan"),
        (8, "color_glowstone_light_blue", "color_glowstone_purple"),
        (11, "color_glowstone_cyan", "color_glowstone_blue"),
    ):
        for lx, lz in ((d, 0), (-d, 0), (0, d), (0, -d)):
            b.set(lx, Y2_BOT - 1, lz, col_card)
        dd = int(round(d * 0.72))
        for sx in (-1, 1):
            for sz in (-1, 1):
                b.set(sx * dd, Y2_BOT - 1, sz * dd, col_diag)
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.set(sx * 10, Y2_BOT - 1, sz * 6, "color_glowstone_purple")
            b.set(sx * 6, Y2_BOT - 1, sz * 10, "color_glowstone_purple")
            b.set(sx * 7, Y2_BOT - 1, sz * 7, "color_glowstone_cyan")
    add_dark_ceiling_vault(r2_in - 1, Y2_TOP, chandelier_drop=4)

    # ------------------------------------------------------------------
    # 3b. HIDDEN 3-BLOCK THAUMCRAFT STABILIZER VAULT (y = 33..35 clear!)
    # ------------------------------------------------------------------
    place_oct_floor(R2, C2, Y_VAULT_BOT - 1)
    place_grad_ring(R2, C2, Y_VAULT_BOT, Y_VAULT_TOP, use_frame=False)
    for cx, cz in octagon_corners(R2, C2):
        place_grad_pillar(cx, cz, Y_VAULT_BOT, Y_VAULT_TOP)
    # Vault mob-proof recessed ambient lighting
    v_light_fill, _ = octagon_points(R2 - 1, C2)
    for lx, lz in v_light_fill:
        if lx % 4 == 0 and lz % 4 == 0:
            b.set(lx, Y_VAULT_BOT - 1, lz, "color_glowstone_purple")
    for vx, vz in octagon_corners(R2 - 2, C2 - 1):
        b.set(vx, Y_VAULT_BOT - 1, vz, "color_glowstone_cyan")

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

    # Hidden 1-tier Beacon inside the 3-block Stabilizer Vault:
    #   y = Y_VAULT_BOT (33, world Y=121): 3x3 iron_block pyramid
    #   y = Y_VAULT_BOT + 1 (34, world Y=122): live minecraft:beacon
    #   y = Y_VAULT_TOP (35, world Y=123): clear air inside vault
    #   y = Y3_BOT - 1 (36, world Y=124): purple_stained_glass lens in Floor 3 floor (does NOT overwrite beacon!)
    b.fill(-1, Y_VAULT_BOT, -1, 1, Y_VAULT_BOT, 1, "iron_block")
    b.set(0, Y_VAULT_BOT + 1, 0, "beacon")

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

    Keeps all 4 Floor 1 cardinal portals unobstructed, keeps Floor 2's exterior colonnade
    100% 8-fold symmetrical, and keeps the central octagonal floorplan on every story open!
    """
    # ------------------------------------------------------------------
    # A. Floor 1 -> Floor 2: Dual symmetrical switchback staircases in NW and NE bays
    #    - Flight 1 (7 steps): climbs outward along z = -10..-11 from x = sx*4 -> sx*10
    #    - Mid-landing: x = sx*11..12, z = -6..-11 (y = Y1_BOT + 6) with grounded support pier
    #    - Flight 2 (7 steps): climbs inward along z = -6..-7 from x = sx*10 -> sx*4 onto Floor 2
    #    Result: ALL 4 cardinal grand portals (N/S/E/W) remain 100% unobstructed!
    # ------------------------------------------------------------------
    for sx in (-1, 1):
        out_dir = "e" if sx > 0 else "w"
        in_dir = "w" if sx > 0 else "e"
        for i in range(7):
            y = Y1_BOT + i
            x = sx * (4 + i)
            for z in (-10, -11):
                if abs(x) + abs(z) <= 22:
                    b.place_stair(x, y, z, STAIR_MAT, out_dir)
                    b.place_stair(x, y - 1, z, STAIR_MAT, in_dir, upside_down=True)
                    b.clear(x, y + 1, z, x, y + 5, z)
            b.set(x, y, -9, _frame_at(x, y, -9))
            b.set(x, y + 1, -9, "chiseled_blackstone" if i == 0 else "blackstone_wall")
            if i == 0:
                b.set(x, y + 2, -9, "lantern")

        # Mid-landing at y = Y1_BOT + 6 + grounded carved dark-stone pier below inner corner
        y_mid = Y1_BOT + 6
        for dx in (11, 12):
            x = sx * dx
            for z in (-6, -7, -8, -9, -10, -11):
                if abs(x) + abs(z) <= 22:
                    b.set(x, y_mid, z, _frame_at(x, y_mid, z))
                    b.clear(x, y_mid + 1, z, x, y_mid + 5, z)
        for py in range(Y1_BOT, y_mid):
            b.set(sx * 11, py, -6, "chiseled_blackstone" if py in (Y1_BOT, y_mid - 1) else _frame_at(sx * 11, py, -6))
        b.set(sx * 10, Y1_BOT, -6, "lantern")
        # Tuck mid-landing lantern post on the inner divider at x = sx*10, z = -8 so both landing lanes stay 100% clear
        b.set(sx * 10, y_mid, -8, _frame_at(sx * 10, y_mid, -8))
        b.set(sx * 10, y_mid + 1, -8, "chiseled_blackstone")
        b.set(sx * 10, y_mid + 2, -8, "soul_lantern")
        b.set(sx * 11, y_mid, -7, "color_glowstone_purple")

        # Flight 2 (7 steps): climbs inward along z = -6..-7 from x = sx*10 -> sx*4 onto Floor 2
        for i in range(7):
            y = y_mid + 1 + i
            x = sx * (10 - i)
            for z in (-6, -7):
                b.place_stair(x, y, z, STAIR_MAT, in_dir)
                b.place_stair(x, y - 1, z, STAIR_MAT, out_dir, upside_down=True)
                b.clear(x, y + 1, z, x, min(Y2_BOT + 4, y + 5), z)
            b.set(x, y, -5, _frame_at(x, y, -5))
            b.set(x, y + 1, -5, "chiseled_blackstone" if i == 6 else "blackstone_wall")
            if i == 6:
                b.set(x, y + 2, -5, "lantern")

        # Guard balustrade on Floor 2 around the stairwell opening
        for dx in range(4, 9):
            x = sx * dx
            if abs(x) + 5 <= 14 and dx != 4:
                b.set(x, Y2_BOT, -5, "blackstone_wall")
            if abs(x) + 8 <= 14:
                b.set(x, Y2_BOT, -8, "blackstone_wall")

    # ------------------------------------------------------------------
    # B. Floor 2 -> Stabilizer Vault -> Floor 3 Outer Balcony:
    #    Tucked strictly INSIDE Floor 2's inner study (r2_in=11) along the SE inner wall
    #    so Floor 2's entire exterior colonnade stays 100% 8-fold symmetrical, with a clean
    #    non-colliding doorway into the Stabilizer Vault and emergence onto the F3 South outer
    #    balcony (z=11..12), keeping Floor 3's entire Infusion Arena & South portal 100% solid!
    # ------------------------------------------------------------------
    # Flight 1 (9 steps): climbs South (+Z) inside SE inner bay (x = 8..9, z = -3..5)
    for i in range(9):
        y = Y2_BOT + i
        z = -3 + i
        for x in (8, 9):
            b.place_stair(x, y, z, STAIR_MAT, "s")
            b.place_stair(x, y - 1, z, STAIR_MAT, "n", upside_down=True)
            b.clear(x, y + 1, z, x, y + 4, z)
        b.set(7, y, z, _frame_at(7, y, z))
        b.set(7, y + 1, z, "chiseled_blackstone" if i in (0, 8) else "blackstone_wall")
        if i == 0:
            b.set(7, y + 2, z, "lantern")
        elif i == 8:
            # Mid-landing lantern sits on balustrade post at (7, y2_mid+1..2, 5) leaving 2x2 landing 100% clear
            b.set(7, y + 2, z, "soul_lantern")

    # Mid-landing at y = Y2_BOT + 8 (x = 7..8, z = 6..7)
    y2_mid = Y2_BOT + 8
    for x in (7, 8):
        for z in (6, 7):
            b.set(x, y2_mid, z, _frame_at(x, y2_mid, z))
            b.clear(x, y2_mid + 1, z, x, y2_mid + 4, z)

    # Flight 2 (6 steps): climbs West (-X) along z = 6..7 from x = 6..1 -> Vault landing!
    for i in range(6):
        y = y2_mid + 1 + i
        x = 6 - i
        for z in (6, 7):
            b.place_stair(x, y, z, STAIR_MAT, "w")
            b.place_stair(x, y - 1, z, STAIR_MAT, "e", upside_down=True)
            # Stay strictly below Floor 3 floor slab (Y3_BOT - 1 = 36) -> cap clear at Y_VAULT_TOP (35)!
            b.clear(x, y + 1, z, x, min(Y_VAULT_TOP, y + 4), z)

    # Vault Service Landing & South Passage at y = Y_VAULT_BOT - 1 (32), strictly under Floor 3's solid floor (y=36)
    for x in (-2, -1, 0):
        for z in (6, 7, 8, 9, 10):
            if x == -2 and z < 10:
                continue
            b.set(x, Y_VAULT_BOT - 1, z, _frame_at(x, Y_VAULT_BOT - 1, z))
            b.clear(x, Y_VAULT_BOT, z, x, Y_VAULT_TOP, z)
    # Clean 2-wide doorway north into the Stabilizer Vault at z = 5 (y = 33..35 clear!)
    b.clear(-1, Y_VAULT_BOT, 5, 0, Y_VAULT_TOP, 5)
    b.set(-2, Y_VAULT_BOT, 6, "soul_lantern")

    # Flight 3 (3 steps): climbs East (+X) strictly inside Floor 3's South outer balcony (z = 11..12)
    # so z = 10 stays a 100% solid walkway outside Floor 3's South portal (z = 9) and exit at x = 3 avoids (4, y, 10) microblocks!
    for x in (-2, -1):
        for z in (11, 12):
            b.set(x, Y_VAULT_BOT - 1, z, _frame_at(x, Y_VAULT_BOT - 1, z))
            b.clear(x, Y_VAULT_BOT, z, x, Y3_BOT + 3, z)
    for i in range(3):
        y = Y_VAULT_BOT + i
        x = i  # x = 0, 1, 2 -> y = 33, 34, 35 -> steps cleanly onto flat Floor 3 balcony at x = 3, y = 36!
        for z in (11, 12):
            b.place_stair(x, y, z, STAIR_MAT, "e")
            b.set(x, y - 1, z, _frame_at(x, y - 1, z))
            b.clear(x, y + 1, z, x, Y3_BOT + 4, z)

    # Floor 3 South outer balcony stairwell guard railing (completely outside Floor 3's r3=9 walls & z=10 walkway!)
    for x in range(-3, 3):
        b.set(x, Y3_BOT, 10, "blackstone_wall")
        b.set(x, Y3_BOT, 13, "blackstone_wall")
    for z in (11, 12):
        b.set(-3, Y3_BOT, z, "blackstone_wall")
    for gx, gz, lt in ((-3, 10, "soul_lantern"), (2, 10, "lantern"), (-3, 13, "soul_lantern"), (2, 13, "lantern")):
        b.set(gx, Y3_BOT, gz, "chiseled_blackstone")
        b.set(gx, Y3_BOT + 1, gz, lt)


def add_interior_details(b: Build) -> Build:
    """Overlay separable Thaumcraft 4 & AE2 interior furnishings onto the Grand F2 shell + stairs.

    Architectural furniture (dais, Greatwood shelves, bookshelves, altar pillars, lanterns) lives in
    Stage 1; all real functional Thaumcraft/AE2 blocks live in Stage 2B so they paste as working
    blocks in Creative preview worlds, render with 3D sub-voxel models in Three.js, and export cleanly
    to a dedicated manual placement stage for survival.
    """
    b.name = "Grand F2 2B Patterned Arcane — Furnished Thaumcraft Interior"

    # ------------------------------------------------------------------
    # 1. FLOOR 1 — Essentia Distillation Hall & Jar Gallery Alcoves
    # ------------------------------------------------------------------
    for x in range(-3, 4):
        for z in range(-3, 4):
            if abs(x) + abs(z) <= 4:
                b.set(x, Y1_BOT, z, "chiseled_blackstone" if (abs(x) == 3 or abs(z) == 3) else "tc_arcane_stone")
    # Real Thaumatorium multiblock (Crucible + 2 Alchemical Constructs) on the center dais (Stage 2B)
    b.functional_block(0, Y1_BOT + 1, 0, "tc_crucible")
    b.functional_block(0, Y1_BOT + 2, 0, "tc_alchemical_construct")
    b.functional_block(0, Y1_BOT + 3, 0, "tc_alchemical_construct")
    for dx, dz in ((2, 0), (-2, 0), (0, 2), (0, -2)):
        b.set(dx, Y1_BOT + 1, dz, "tc_amber_brick")
        b.set(dx, Y1_BOT + 2, dz, "soul_lantern" if dx != 0 else "lantern")

    # 4-tier Greatwood Essentia Jar Galleries along SE & SW diagonal walls (28 real Warded Jars per bay = 56 total!)
    jar_colors = ["cyan_stained_glass", "purple_stained_glass", "magenta_stained_glass", "light_blue_stained_glass"]
    for idx, (sx, sz) in enumerate(((1, 1), (-1, 1))):
        for k in range(-3, 4):
            ax = 9 + k
            az = 18 - ax
            x, z = sx * ax, sz * az
            if b.get(x, Y1_BOT, z) is None:
                # 4 vertical tiers of real Warded Jars (Stage 2B) separated by Greatwood shelves (Stage 1)
                for tier in range(4):
                    b.set(x, Y1_BOT + tier * 2, z, "tc_greatwood_planks")
                    b.functional_block(
                        x, Y1_BOT + tier * 2 + 1, z, "tc_warded_jar",
                        color_alias=jar_colors[(idx + k + tier) % len(jar_colors)],
                    )
                b.set(x, Y1_BOT + 8, z, "deepslate_brick_slab_top")
        b.set(sx * 8, Y1_BOT, sz * 8, "lantern")

    # South-East inner alcove (x=5..7, z=11..13): Real Advanced Alchemical Furnace (3x3x3, Stage 2B + Arcane Stone corners)
    for x in range(5, 8):
        for z in range(11, 14):
            if b.get(x, Y1_BOT, z) is None:
                is_corner = (x in (5, 7) and z in (11, 13))
                is_center = (x == 6 and z == 12)
                if is_center:
                    b.functional_block(x, Y1_BOT, z, "tc_alchemical_furnace")
                    b.functional_block(x, Y1_BOT + 1, z, "tc_alchemical_construct")
                    b.functional_block(x, Y1_BOT + 2, z, "tc_alembic")
                elif is_corner:
                    b.set(x, Y1_BOT, z, "tc_arcane_stone")
                    b.set(x, Y1_BOT + 1, z, "tc_arcane_brick")
                    b.set(x, Y1_BOT + 2, z, "tc_arcane_stone")
                else:
                    b.functional_block(x, Y1_BOT, z, "tc_alchemical_construct")
                    b.functional_block(x, Y1_BOT + 1, z, "tc_alchemical_construct")
                    b.functional_block(x, Y1_BOT + 2, z, "tc_alembic")
    b.set(6, Y1_BOT + 3, 12, "soul_lantern")

    # South-West inner alcove (x=-7..-5, z=12): Real AE2 ME Drives & Thaumic Energistics Essentia Providers (Stage 2B)
    for x in range(-7, -4):
        b.set(x, Y1_BOT, 12, "deepslate_tiles")
        b.functional_block(x, Y1_BOT + 1, 12, "ae2_me_drive")
        b.functional_block(x, Y1_BOT + 2, 12, "the_essentia_provider")
        b.set(x, Y1_BOT + 3, 12, "deepslate_brick_slab_top")
    b.set(-6, Y1_BOT + 4, 12, "lantern")

    # ------------------------------------------------------------------
    # 2. FLOOR 2 — Arcane Research Study, Library & Central Energized Node Chamber
    # ------------------------------------------------------------------
    b.fill(-1, Y2_BOT, -1, 1, Y2_BOT, 1, "chiseled_blackstone")
    for dx, dz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        b.pillar(dx, dz, Y2_BOT + 1, Y2_BOT + 4, "blackstone_wall")
        b.set(dx, Y2_BOT + 5, dz, "soul_lantern")
    # Real Advanced Node Stabilizer (y+1) + open Aura Node cell (y+2) + Node Transducer (y+3)
    b.functional_block(0, Y2_BOT + 1, 0, "tc_adv_node_stabilizer")
    b.functional_block(0, Y2_BOT + 3, 0, "tc_node_transducer")
    b.fill(-1, Y2_BOT + 4, -1, 1, Y2_BOT + 4, 1, "deepslate_brick_slab_top")

    for sx, sz in ((-1, -1), (-1, 1)):
        for k in range(-2, 3):
            ax = 6 + k
            az = 12 - ax
            x, z = sx * ax, sz * az
            # Never place floating bookshelves over the F1->F2 stairwell opening (z in -5..-8, |x| in 4..10)
            below = b.get(x, Y2_BOT - 1, z)
            if below is None or "stair" in below.alias:
                continue
            if z in (-5, -6, -7, -8) and 4 <= abs(x) <= 10:
                continue
            if b.get(x, Y2_BOT, z) is None:
                b.fill(x, Y2_BOT, z, x, Y2_BOT + 4, z, "bookshelf")
                b.set(x, Y2_BOT + 5, z, "deepslate_brick_slab_top")

    # Real Arcane Worktable + 2-block Research Table base (Stage 2B) + Spruce chair (Stage 1)
    b.functional_block(-5, Y2_BOT, -1, "tc_arcane_worktable")
    b.functional_block(-5, Y2_BOT, 0, "tc_research_table")
    b.functional_block(-5, Y2_BOT, 1, "tc_research_table")
    b.set(-5, Y2_BOT + 1, -1, "lantern")
    b.place_stair(-4, Y2_BOT, 0, "spruce", "w")

    # ------------------------------------------------------------------
    # 3. HIDDEN STABILIZER VAULT — Real Point-Symmetric Crystal Clusters & Tallow Candles (Stage 2B)
    # ------------------------------------------------------------------
    # Strictly point-symmetric around (0, 0) for Thaumcraft 4 Infusion Altar stability,
    # while leaving the South vault doorway (z>=4, x in -2..0) and Flight 2 clearance unobstructed.
    candle_colors = [(10, "purple_stained_glass"), (9, "cyan_stained_glass"), (11, "blue_stained_glass")]
    for x in range(-6, 7):
        for z in range(-6, 7):
            if abs(x) <= 1 and abs(z) <= 1:
                continue
            if abs(x) + abs(z) > 9 or (x + z) % 2 != 0:
                continue
            if (x in (-2, -1, 0) and z >= 4) or (x in (0, 1, 2) and z <= -4):
                continue
            if (x in (1, 2) and z in (6, 7)) or (x in (-1, -2) and z in (-6, -7)):
                continue
            # Point-symmetric mix of real Crystal Clusters & Tallow Candles (symmetric under (x,z) -> (-x,-z))
            sym_idx = (abs(x) * 3 + abs(z) * 5)
            if (abs(x) + abs(z)) % 4 == 2:
                b.functional_block(x, Y_VAULT_BOT, z, "tc_crystal_cluster", meta=sym_idx % 7)
            else:
                cm, calias = candle_colors[sym_idx % len(candle_colors)]
                b.functional_block(x, Y_VAULT_BOT, z, "tc_tallow_candle", meta=cm, color_alias=calias)

    # ------------------------------------------------------------------
    # 4. FLOOR 3 — Grand 16-Pedestal Octagonal Infusion Altar Arena (Real Stage 2B Altar)
    # ------------------------------------------------------------------
    for dx, dz in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        b.set(dx, Y3_BOT, dz, "tc_arcane_stone")
        b.set(dx, Y3_BOT + 1, dz, "tc_arcane_brick")
    # Center Pedestal + Floating Runic Matrix directly over the Purple->Cyan Beacon Beam!
    b.functional_block(0, Y3_BOT, 0, "tc_arcane_pedestal")
    b.functional_block(0, Y3_BOT + 2, 0, "tc_runic_matrix")

    pedestals = [
        (0, -4), (0, 4), (-4, 0), (4, 0),
        (-2, -4), (2, -4), (-2, 4), (2, 4),
        (-4, -2), (-4, 2), (4, -2), (4, 2),
        (-3, -3), (3, -3), (-3, 3), (3, 3),
    ]
    for px, pz in pedestals:
        if b.get(px, Y3_BOT, pz) is not None:
            continue
        b.functional_block(px, Y3_BOT, pz, "tc_arcane_pedestal")

    # 4 Corner Real Thaumic Energistics Infusion Provider Plinths
    for dx, dz in ((-5, -5), (5, -5), (-5, 5), (5, 5)):
        if b.get(dx, Y3_BOT, dz) is None:
            b.set(dx, Y3_BOT, dz, "chisel:voidstoneRunic:9")
            b.functional_block(dx, Y3_BOT + 1, dz, "the_infusion_provider")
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

    # 2. Floor 1 Diagonal Lancet Window Tracery (orthogonally attached obsidian mullions + amethyst sill bosses)
    limit1 = 2 * R1 - C1
    ax1 = limit1 // 2
    az1 = limit1 - ax1
    for sx in (-1, 1):
        for sz in (-1, 1):
            # Place twin slender obsidian edge strips hugging the stained-glass veil (sx*ax1, y, sz*az1)
            # and orthogonally adjacent halo blocks — 0 floating/unattached microblocks!
            mx1, mz1 = sx * (ax1 + 1), sz * az1
            mx2, mz2 = sx * ax1, sz * (az1 + 1)
            e1 = ("n" if sz > 0 else "s") + ("w" if sx > 0 else "e")
            e2 = ("n" if sz > 0 else "s") + ("w" if sx > 0 else "e")
            for y in range(Y1_BOT + 3, Y1_TOP - 2):
                safe_strip(mx1, y, mz1, e1, "obsidian", thickness=1)
                safe_strip(mx2, y, mz2, e2, "obsidian", thickness=1)
            # Subtle amethyst corner bosses at sill (attached to veil & halo)
            c_name = "top_" + ("n" if sz > 0 else "s") + ("w" if sx > 0 else "e")
            safe_corner(mx1, Y1_BOT + 2, mz1, c_name, "amethyst_block", thickness=2)
            safe_corner(mx2, Y1_BOT + 2, mz2, c_name, "amethyst_block", thickness=2)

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
        # Upper ceiling crown molding (2px crying_obsidian strip strictly below Y1_TOP floor slab!)
        safe_strip(t, Y1_TOP - 1, r1_in, "top_s", "crying_obsidian", thickness=1)
        safe_strip(t, Y1_TOP - 1, -r1_in, "top_n", "crying_obsidian", thickness=1)
        safe_strip(r1_in, Y1_TOP - 1, t, "top_e", "crying_obsidian", thickness=1)
        safe_strip(-r1_in, Y1_TOP - 1, t, "top_w", "crying_obsidian", thickness=1)

    # Floor 2 inner study ceiling crown molding (radius r2_in - 1 = 10, strictly below Y2_TOP floor slab!)
    for t in range(-4, 5):
        safe_strip(t, Y2_TOP - 1, r2_in - 1, "top_s", "polished_blackstone", thickness=1)
        safe_strip(t, Y2_TOP - 1, -(r2_in - 1), "top_n", "polished_blackstone", thickness=1)
        safe_strip(r2_in - 1, Y2_TOP - 1, t, "top_e", "polished_blackstone", thickness=1)
        safe_strip(-(r2_in - 1), Y2_TOP - 1, t, "top_w", "polished_blackstone", thickness=1)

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
