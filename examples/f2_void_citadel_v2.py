"""Grand F2 Dark-Stone Void Obsidian & Amethyst Citadel (Variant 2, Iteration 2).

Key upgrades from live Complementary Unbound swatch testing:
  - True sunset/night-glowing solid-color highlights using ExtraUtilities Lapis Caelestis
    (ExtraUtilities:greenscreen) paired with ExtraUtilities Colored Glowstone (light=15)
    for real surrounding light cast + Crying Obsidian & Amethyst feathered halo seams.
  - Standing Et Futurum Lanterns (warm amber) and Soul Lanterns (arcane cyan) along all
    walkable areas: plinth staircases, wrap-around balconies, Floor 2 colonnade, and F3 Infusion Deck.
  - Organic bottom-to-top dark-stone masonry gradients with subtle recessed patterns and zero harsh bands.

Generates two closely related Variant 2 refinements for side-by-side comparison:
  1. void_amethyst_v2 : Pure Void Purple/Magenta Lapis Caelestis + Colored Glowstone + warm Lanterns & Soul Lanterns
  2. void_dual_v2     : Void Purple + Cyan Lapis Caelestis conduits + Amethyst veins + Soul Lanterns & Lanterns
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


VARIANTS: Dict[str, Dict[str, object]] = {
    "void_amethyst_v2": {
        "title": "Grand F2 Variant 2 — Void Amethyst (Lapis Caelestis + Colored Glowstone + Lanterns)",
        "wall_grad": [
            "obsidian",
            "blackstone",
            "chisel_voidstone_brick",
            "polished_blackstone_bricks",
            "deepslate_tiles",
            "tc_arcane_brick",
        ],
        "frame_grad": [
            "polished_blackstone",
            "chisel_voidstone",
            "deepslate_bricks",
            "tc_arcane_stone",
            "tuff_bricks",
        ],
        "floor_grad": ["blackstone", "chisel_voidstone_brick", "deepslate_tiles"],
        "floor_inlay": "tc_arcane_stone",
        "balustrade": "blackstone_wall",
        "stair_mat": "polished_blackstone_brick",
        "slab_mat": "blackstone",
        "trim": "chiseled_blackstone",
        "halo_a": "crying_obsidian",
        "halo_b": "amethyst_block",
        # Blazing fullbright solid-color Lapis Caelestis + real light-15 Colored Glowstone!
        "neon_a": "lapis_caelestis_purple",
        "neon_b": "lapis_caelestis_magenta",
        "neon_c": "color_glowstone_purple",
        "glow_real": "color_glowstone_purple",
        "glow_accent": "color_glowstone_magenta",
        "window_warm": "tc_amber_brick",
        "walk_lantern_a": "lantern",
        "walk_lantern_b": "soul_lantern",
    },
    "void_dual_v2": {
        "title": "Grand F2 Variant 2 — Void Purple & Cyan Arcana (Dual Lapis Caelestis + Soul Lanterns)",
        "wall_grad": [
            "obsidian",
            "blackstone",
            "chisel_voidstone_brick",
            "polished_blackstone_bricks",
            "deepslate_tiles",
            "tc_arcane_brick",
        ],
        "frame_grad": [
            "polished_blackstone",
            "chisel_voidstone",
            "deepslate_bricks",
            "tc_arcane_stone",
            "tuff_bricks",
        ],
        "floor_grad": ["blackstone", "chisel_voidstone_brick", "deepslate_tiles"],
        "floor_inlay": "tc_arcane_stone",
        "balustrade": "blackstone_wall",
        "stair_mat": "polished_blackstone_brick",
        "slab_mat": "blackstone",
        "trim": "chiseled_blackstone",
        "halo_a": "crying_obsidian",
        "halo_b": "amethyst_block",
        # Dual Purple + Cyan Lapis Caelestis & Colored Glowstone!
        "neon_a": "lapis_caelestis_purple",
        "neon_b": "lapis_caelestis_cyan",
        "neon_c": "color_glowstone_cyan",
        "glow_real": "color_glowstone_purple",
        "glow_accent": "color_glowstone_cyan",
        "window_warm": "tc_amber_brick",
        "walk_lantern_a": "soul_lantern",
        "walk_lantern_b": "lantern",
    },
}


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


def build_void_v2(variant_key: str) -> Build:
    th = VARIANTS[variant_key]
    wall_grad: Sequence[str] = th["wall_grad"]  # type: ignore[assignment]
    frame_grad: Sequence[str] = th["frame_grad"]  # type: ignore[assignment]
    floor_grad: Sequence[str] = th["floor_grad"]  # type: ignore[assignment]
    stair_mat = str(th["stair_mat"])
    slab_mat = str(th["slab_mat"])

    b = Build(str(th["title"]))

    r_plinth, c_plinth, plinth_h = 20, 12, 4
    r1, c1, h1 = 17, 10, 14
    r2, c2, h2 = 13, 8, 15
    vault_h = 3
    r3, c3, h3 = 9, 5, 12
    crown_h = 9
    ring_outer, ring_inner = 8, 5
    max_y_ref = plinth_h + h1 + h2 + vault_h + h3 + crown_h

    def wall_at(x: int, y: int, z: int) -> str:
        t = y / max(1.0, float(max_y_ref))
        return pick_gradient(wall_grad, t, x, y, z, jitter=0.22, seed=101)

    def frame_at(x: int, y: int, z: int) -> str:
        t = y / max(1.0, float(max_y_ref))
        return pick_gradient(frame_grad, t, x, y, z, jitter=0.18, seed=202)

    def floor_at(x: int, y: int, z: int) -> str:
        return pick_gradient(floor_grad, _hash3(x, y, z, 303), x, y, z, jitter=0.15, seed=303)

    def place_oct_floor(r: int, ch: int, y: int, *, star_inlay: bool = False, glowing_star: bool = False) -> None:
        filled, perim = octagon_points(r, ch)
        for x, z in filled:
            on_axis = (x == 0 or z == 0 or abs(x) == abs(z))
            if star_inlay and on_axis and (abs(x) > 1 or abs(z) > 1):
                d = max(abs(x), abs(z))
                if glowing_star and d == 3:
                    b.set(x, y, z, str(th["neon_a"]))
                elif glowing_star and d == 6:
                    b.set(x, y, z, str(th["glow_real"]))
                elif glowing_star and d in (2, 4, 5):
                    b.set(x, y, z, str(th["halo_b"]))
                else:
                    b.set(x, y, z, str(th["floor_inlay"]))
            elif (x, z) in perim:
                b.set(x, y, z, frame_at(x, y, z))
            else:
                b.set(x, y, z, floor_at(x, y, z))

    def place_grad_ring(r: int, ch: int, y1: int, y2: int, *, use_frame: bool = False) -> None:
        _, perim = octagon_points(r, ch)
        for y in range(y1, y2 + 1):
            for x, z in perim:
                b.set(x, y, z, frame_at(x, y, z) if use_frame else wall_at(x, y, z))

    def place_grad_pillar(x: int, z: int, y1: int, y2: int, *, cap_glow: bool = False) -> None:
        for y in range(y1, y2 + 1):
            if y == y1:
                b.set(x, y, z, str(th["trim"]))
            elif cap_glow and y == y2:
                b.set(x, y, z, str(th["neon_a"]))
            else:
                b.set(x, y, z, frame_at(x, y, z))

    def place_balcony_cornice(r_inner: int, c_inner: int, r_outer: int, c_outer: int, y_floor: int, *, lantern_blk: str) -> None:
        inner_fill, _ = octagon_points(r_inner, c_inner)
        outer_fill, outer_perim = octagon_points(r_outer, c_outer)
        _, mid_perim = octagon_points(max(r_inner, r_outer - 1), max(c_inner, c_outer - 1))

        for x, z in mid_perim:
            if (x, z) not in inner_fill:
                b.set(x, y_floor - 1, z, frame_at(x, y_floor - 1, z))
        for x, z in outer_fill:
            if (x, z) not in inner_fill:
                b.set(x, y_floor, z, frame_at(x, y_floor, z))

        # Balustrade with real standing Lanterns / Soul Lanterns on every corner pier!
        corners = set(octagon_corners(r_outer, c_outer))
        for x, z in outer_perim:
            if (x, z) in corners:
                b.set(x, y_floor + 1, z, str(th["trim"]))
                b.set(x, y_floor + 2, z, lantern_blk)
            else:
                b.set(x, y_floor + 1, z, str(th["balustrade"]))

        # Also place warm/soul lanterns at the 4 cardinal balcony midpoints on the deck!
        b.set(0, y_floor + 1, r_outer - 1, str(th["walk_lantern_a"]))
        b.set(0, y_floor + 1, -(r_outer - 1), str(th["walk_lantern_a"]))
        b.set(r_outer - 1, y_floor + 1, 0, str(th["walk_lantern_a"]))
        b.set(-(r_outer - 1), y_floor + 1, 0, str(th["walk_lantern_a"]))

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
                b.place_stair(-w, y, r, stair_mat, "w", upside_down=True)
                b.place_stair(w, y, r, stair_mat, "e", upside_down=True)
                b.place_stair(-w, y, -r, stair_mat, "w", upside_down=True)
                b.place_stair(w, y, -r, stair_mat, "e", upside_down=True)
                b.place_stair(r, y, -w, stair_mat, "n", upside_down=True)
                b.place_stair(r, y, w, stair_mat, "s", upside_down=True)
                b.place_stair(-r, y, -w, stair_mat, "n", upside_down=True)
                b.place_stair(-r, y, w, stair_mat, "s", upside_down=True)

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

    def place_glowing_conduit_diagonal(r: int, ch: int, y1: int, y2: int) -> None:
        """Recessed vertical Lapis Caelestis + Colored Glowstone conduit with crying_obsidian/amethyst halo."""
        limit = 2 * r - ch
        ax = limit // 2
        az = limit - ax
        span = max(1, y2 - y1)
        for sx in (-1, 1):
            for sz in (-1, 1):
                for y in range(y1, y2 + 1):
                    t = (y - y1) / float(span)
                    # Alternate Lapis Caelestis (blazing fullbright neon) with Colored Glowstone (real light-15 cast!)
                    if (y - y1) % 3 == 1:
                        core = str(th["glow_real"]) if t < 0.55 else str(th["glow_accent"])
                    else:
                        core = str(th["neon_a"]) if t < 0.55 else str(th["neon_b"])
                    b.set(sx * (ax - 1), y, sz * (az - 1), core)
                    b.set(sx * ax, y, sz * az, None)
                    # Feathered crying_obsidian + amethyst halo bleeding organically into dark stone
                    h = _hash3(sx * ax, y, sz * az, 777)
                    if h > 0.35:
                        halo = str(th["halo_a"]) if h > 0.65 else str(th["halo_b"])
                        b.set(sx * (ax + 1), y, sz * (az - 1), halo)
                        b.set(sx * (ax - 1), y, sz * (az + 1), halo)

    def place_glowing_conduit_corners(r: int, ch: int, y1: int, y2: int) -> None:
        """Vertical blazing Lapis Caelestis + Colored Glowstone slits embedded in the 8 corner piers."""
        span = max(1, y2 - y1)
        for cx, cz in octagon_corners(r, ch):
            for y in range(y1, y2 + 1):
                t = (y - y1) / float(span)
                if (y - y1) % 3 == 1:
                    blk = str(th["glow_real"]) if t < 0.5 else str(th["glow_accent"])
                else:
                    blk = str(th["neon_a"]) if t < 0.5 else str(th["neon_b"])
                b.set(cx, y, cz, blk)

    # ------------------------------------------------------------------
    # 1. Stepped Dark-Stone Plinth & 4 Grand Staircases with Lanterns & Soul Lanterns
    # ------------------------------------------------------------------
    for y in range(plinth_h):
        place_oct_floor(r_plinth, c_plinth, y, star_inlay=(y == plinth_h - 1))
    _, p_perim = octagon_points(r_plinth, c_plinth)
    p_corners = set(octagon_corners(r_plinth, c_plinth))
    stair_hw = 3
    for x, z in p_perim:
        if (abs(x) <= stair_hw and abs(z) == r_plinth) or (abs(z) <= stair_hw and abs(x) == r_plinth):
            continue
        if (x, z) in p_corners:
            b.set(x, plinth_h, z, str(th["trim"]))
            b.set(x, plinth_h + 1, z, str(th["walk_lantern_b"]))
        else:
            b.set(x, plinth_h, z, str(th["balustrade"]))

    for step in range(plinth_h):
        y = step
        dist = r_plinth + (plinth_h - step)
        for t in range(-stair_hw, stair_hw + 1):
            b.place_stair(t, y, dist, stair_mat, "n")
            b.place_stair(t, y, -dist, stair_mat, "s")
            b.place_stair(dist, y, t, stair_mat, "w")
            b.place_stair(-dist, y, t, stair_mat, "e")
            for fy in range(0, y):
                b.set(t, fy, dist, wall_at(t, fy, dist))
                b.set(t, fy, -dist, wall_at(t, fy, -dist))
                b.set(dist, fy, t, wall_at(dist, fy, t))
                b.set(-dist, fy, t, wall_at(-dist, fy, t))
        for sgn in (-1, 1):
            w = sgn * (stair_hw + 1)
            for fy in range(0, y + 2):
                b.set(w, fy, dist, frame_at(w, fy, dist))
                b.set(w, fy, -dist, frame_at(w, fy, -dist))
                b.set(dist, fy, w, frame_at(dist, fy, w))
                b.set(-dist, fy, w, frame_at(-dist, fy, w))
            # Standing Lanterns at both bottom & top of each grand staircase cheek!
            if step in (0, plinth_h - 1):
                lt = str(th["walk_lantern_a"]) if step == plinth_h - 1 else str(th["walk_lantern_b"])
                b.set(w, y + 2, dist, lt)
                b.set(w, y + 2, -dist, lt)
                b.set(dist, y + 2, w, lt)
                b.set(-dist, y + 2, w, lt)

    # ------------------------------------------------------------------
    # 2. FLOOR 1 — Dark-Stone Gradient Portal Drum + Glowing Diagonal Conduits
    # ------------------------------------------------------------------
    y1_bot = plinth_h
    y1_top = y1_bot + h1 - 1
    place_oct_floor(r1, c1, y1_bot - 1, star_inlay=True)
    place_grad_ring(r1, c1, y1_bot, y1_top, use_frame=False)
    place_grad_ring(r1 - 1, c1 - 1, y1_bot, y1_top, use_frame=False)

    for cx, cz in octagon_corners(r1, c1):
        place_grad_pillar(cx, cz, y1_bot, y1_top)
        ox = cx + (1 if cx > 0 else -1) if abs(cx) == r1 else cx
        oz = cz + (1 if cz > 0 else -1) if abs(cz) == r1 else cz
        place_grad_pillar(ox, oz, y1_bot, y1_bot + h1 // 2)
        # Standing Soul Lantern / Lantern perched on top of each stepped buttress!
        b.set(ox, y1_bot + h1 // 2 + 1, oz, str(th["walk_lantern_b"]))

    carve_pointed_arch_cardinal(r1, y1_bot, 9, 3, depth=2)
    carve_pointed_arch_diagonal(r1, c1, y1_bot + 1, h1 - 3, 2, depth=1)
    place_glowing_conduit_diagonal(r1, c1, y1_bot + 2, y1_top - 2)

    # Standing lanterns flanking all 4 cardinal entrance portals on the plinth walkway
    for sgn in (-1, 1):
        b.set(sgn * 4, y1_bot, r1 + 1, str(th["walk_lantern_a"]))
        b.set(sgn * 4, y1_bot, -(r1 + 1), str(th["walk_lantern_a"]))
        b.set(r1 + 1, y1_bot, sgn * 4, str(th["walk_lantern_a"]))
        b.set(-(r1 + 1), y1_bot, sgn * 4, str(th["walk_lantern_a"]))

    for lx, lz in ((7, 7), (-7, 7), (7, -7), (-7, -7), (0, 10), (0, -10), (10, 0), (-10, 0)):
        b.set(lx, y1_bot - 1, lz, str(th["glow_real"]))

    y2_bot = y1_top + 1
    place_oct_floor(r1, c1, y2_bot - 1, star_inlay=True)
    place_balcony_cornice(r2, c2, r1 + 1, c1 + 1, y2_bot - 1, lantern_blk=str(th["walk_lantern_a"]))

    # ------------------------------------------------------------------
    # 3. FLOOR 2 — Dark-Stone Triple-Arch Colonnade + Warm Amber Lancets + Glowing Slits
    # ------------------------------------------------------------------
    y2_top = y2_bot + h2 - 1
    place_grad_ring(r2, c2, y2_bot, y2_top, use_frame=True)
    r2_in, c2_in = r2 - 2, c2 - 1
    place_grad_ring(r2_in, c2_in, y2_bot, y2_top, use_frame=False)

    carve_pointed_arch_cardinal(r2, y2_bot, h2 - 2, 4, depth=1)
    carve_pointed_arch_diagonal(r2, c2, y2_bot, h2 - 2, 3, depth=1)

    for sgn in (-1, 1):
        t = sgn * 3
        place_grad_pillar(t, r2, y2_bot, y2_top - 2)
        place_grad_pillar(t, -r2, y2_bot, y2_top - 2)
        place_grad_pillar(r2, t, y2_bot, y2_top - 2)
        place_grad_pillar(-r2, t, y2_bot, y2_top - 2)
        # Warm lanterns tucked inside the colonnade walkway flanking each inner doorway!
        b.set(t, y2_bot, r2_in + 1, str(th["walk_lantern_a"]))
        b.set(t, y2_bot, -(r2_in + 1), str(th["walk_lantern_a"]))
        b.set(r2_in + 1, y2_bot, t, str(th["walk_lantern_a"]))
        b.set(-(r2_in + 1), y2_bot, t, str(th["walk_lantern_a"]))

    for cx, cz in octagon_corners(r2, c2):
        place_grad_pillar(cx, cz, y2_bot, y2_top)
    place_glowing_conduit_corners(r2, c2, y2_bot + 2, y2_top - 2)

    carve_pointed_arch_cardinal(r2_in, y2_bot, 5, 2, depth=1)
    for wy in range(y2_bot + 7, y2_bot + 11):
        for t in (-1, 0, 1):
            if wy == y2_bot + 10 and t != 0:
                continue
            b.set(t, wy, r2_in, str(th["window_warm"]))
            b.set(t, wy, -r2_in, str(th["window_warm"]))
            b.set(r2_in, wy, t, str(th["window_warm"]))
            b.set(-r2_in, wy, t, str(th["window_warm"]))
        b.set(0, wy, r2_in - 1, str(th["glow_real"]))
        b.set(0, wy, -(r2_in - 1), str(th["glow_real"]))
        b.set(r2_in - 1, wy, 0, str(th["glow_real"]))
        b.set(-(r2_in - 1), wy, 0, str(th["glow_real"]))

    # ------------------------------------------------------------------
    # 3b. HIDDEN 3-BLOCK THAUMCRAFT STABILIZER VAULT
    # ------------------------------------------------------------------
    y_vault_bot = y2_top + 1
    y_vault_top = y_vault_bot + vault_h - 1
    place_oct_floor(r2, c2, y_vault_bot - 1)
    place_grad_ring(r2, c2, y_vault_bot, y_vault_top, use_frame=False)
    for cx, cz in octagon_corners(r2, c2):
        place_grad_pillar(cx, cz, y_vault_bot, y_vault_top)

    y3_bot = y_vault_top + 1
    place_oct_floor(r2, c2, y3_bot - 1, star_inlay=True, glowing_star=True)
    place_balcony_cornice(r3, c3, r2 + 1, c2 + 1, y3_bot - 1, lantern_blk=str(th["walk_lantern_b"]))

    # ------------------------------------------------------------------
    # 4. FLOOR 3 — Open-Air Pointed-Arch Infusion Arena (17x17 interior)
    # ------------------------------------------------------------------
    y3_top = y3_bot + h3 - 1
    place_grad_ring(r3, c3, y3_bot, y3_top, use_frame=False)
    carve_pointed_arch_cardinal(r3, y3_bot, h3 - 1, 3, depth=1)
    carve_pointed_arch_diagonal(r3, c3, y3_bot, h3 - 1, 2, depth=1)

    for cx, cz in octagon_corners(r3, c3):
        place_grad_pillar(cx, cz, y3_bot, y3_top)

    # Standing Soul Lanterns & Lanterns framing the F3 Infusion Arena walkways
    for sgn in (-1, 1):
        b.set(sgn * 4, y3_bot, r3 - 1, str(th["walk_lantern_b"]))
        b.set(sgn * 4, y3_bot, -(r3 - 1), str(th["walk_lantern_b"]))
        b.set(r3 - 1, y3_bot, sgn * 4, str(th["walk_lantern_b"]))
        b.set(-(r3 - 1), y3_bot, sgn * 4, str(th["walk_lantern_b"]))

    y_crown_base = y3_top + 1
    _, r3_perim = octagon_points(r3, c3)
    for x, z in r3_perim:
        b.set(x, y_crown_base, z, frame_at(x, y_crown_base, z))
        b.set(x, y_crown_base + 1, z, str(th["balustrade"]))

    # ------------------------------------------------------------------
    # 5. CROWN — 8 Dark-Stone Pillars + Blazing Lapis Caelestis Floating Rings + Beacon
    # ------------------------------------------------------------------
    for cx, cz in octagon_corners(r3, c3):
        place_grad_pillar(cx, cz, y_crown_base, y_crown_base + crown_h, cap_glow=True)
        b.set(cx, y_crown_base + crown_h + 1, cz, str(th["walk_lantern_b"]))

    # Lower floating ring: dark carved outer ring + blazing Lapis Caelestis & Colored Glowstone inner ring!
    y_ring1 = y_crown_base + int(crown_h * 0.6)
    _, ring1_perim = octagon_points(ring_outer, int(round(ring_outer * 0.55)))
    for x, z in ring1_perim:
        b.set(x, y_ring1, z, frame_at(x, y_ring1, z))
    _, ring1_in = octagon_points(ring_outer - 1, int(round((ring_outer - 1) * 0.55)))
    for x, z in ring1_in:
        b.set(x, y_ring1, z, str(th["neon_a"]) if ((x + z) % 2 == 0) else str(th["glow_real"]))

    # Upper smaller floating ring: pure blazing Lapis Caelestis ring with dark corner nodes!
    y_ring2 = y_crown_base + crown_h + 2
    _, ring2_perim = octagon_points(ring_inner, int(round(ring_inner * 0.55)))
    ring2_corners = set(octagon_corners(ring_inner, int(round(ring_inner * 0.55))))
    for x, z in ring2_perim:
        if (x, z) in ring2_corners:
            b.set(x, y_ring2, z, str(th["glow_accent"]))
        else:
            b.set(x, y_ring2, z, str(th["neon_b"]))

    # Central Infusion Altar plinth + blazing neon beacon axis rising through the floating rings
    b.fill(-1, y3_bot - 1, -1, 1, y3_bot - 1, 1, str(th["halo_b"]))
    b.set(0, y3_bot, 0, str(th["trim"]))
    b.set(0, y3_bot + 1, 0, str(th["neon_a"]))
    for by in range(y3_bot + 3, y_ring2 + 7):
        b.set(0, by, 0, str(th["neon_a"]) if (by % 3 != 0) else str(th["neon_b"]))

    total_h = y_ring2 + 7
    b.add_camera("hero_iso", pos=(46.0, 34.0, 48.0), target=(0.0, total_h * 0.46, 0.0), fov=52)
    b.add_camera("eye_level", pos=(34.0, plinth_h + 3.0, 36.0), target=(0.0, total_h * 0.48, 0.0), fov=66)
    b.add_camera("infusion_deck", pos=(0.0, y3_bot + 3.2, r3 + 2.5), target=(0.0, y3_bot + 5.5, -2.0), fov=74)
    return b


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=REPO_ROOT / "out" / "f2_void_v2")
    ap.add_argument("--variants", nargs="+", default=["void_amethyst_v2", "void_dual_v2"])
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    for vkey in args.variants:
        b = build_void_v2(vkey)
        vdir = args.out_dir / vkey
        vdir.mkdir(parents=True, exist_ok=True)
        data = b.save_json(str(vdir / f"f2_{vkey}.json"))
        exp = b.export_schematic(str(vdir / f"f2_{vkey}.schematic"))
        dims = data["dimensions"]
        print(f"{vkey:18s}: {dims['width']}x{dims['height']}x{dims['length']} | blocks={len(b.voxels):5d} | unique={exp['unique_blocks']}")


if __name__ == "__main__":
    main()
