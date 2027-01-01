"""Grand F2 Dark-Stone Octagonal Thaumcraft Citadel with organic vertical/noise
wall gradients (zero harsh bands) and popping fake-emissive Chisel Antiblock highlights.

Three variants:
  - dark_cyan_violet : Deep blackstone -> deepslate -> tuff weathered stone + cyan/purple/light_blue Antiblocks
  - dark_void_amethyst: Obsidian/crying obsidian -> blackstone -> arcane stone + purple/magenta Antiblocks
  - dark_basalt_gold  : Blackstone -> abyssal -> deepslate -> grimstone + molten orange/yellow & cyan Antiblocks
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
    """Deterministic 3D hash returning [0.0, 1.0) for organic stone dithering."""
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
    jitter: float = 0.16,
    seed: int = 1337,
) -> str:
    """Pick a block along a vertical gradient `stops` (bottom -> top) with feathered 3D dithering."""
    # Combine smooth low-frequency cluster noise + fine pixel dither so masonry reads naturally
    cluster = (_hash3(x // 2, y // 2, z // 2, seed + 17) - 0.5) * jitter * 1.2
    fine = (_hash3(x, y, z, seed) - 0.5) * jitter
    val = max(0.0, min(0.9999, t + cluster + fine))
    idx = int(val * len(stops))
    return stops[idx]


THEMES: Dict[str, Dict[str, object]] = {
    "dark_cyan_violet": {
        "title": "Grand F2 Dark — Abyssal Slate & Cyan-Violet Arcana",
        # Organic bottom -> top dark stone wall gradient (no harsh horizontal bands!)
        "wall_grad": [
            "blackstone",
            "polished_blackstone_bricks",
            "rc_abyssal_brick",
            "deepslate_tiles",
            "deepslate_bricks",
            "cobbled_deepslate",
            "tuff_bricks",
        ],
        # Structural piers, arches, and balconies: dark-to-mid carved stone so the whole build stays dark stone
        "frame_grad": [
            "polished_blackstone",
            "polished_deepslate",
            "deepslate_bricks",
            "tuff_bricks",
            "stone_brick",
        ],
        "floor_grad": ["deepslate_tiles", "deepslate_bricks", "polished_deepslate"],
        "floor_inlay": "tuff_bricks",
        "balustrade": "deepslate_brick_wall",
        "stair_mat": "deepslate_brick",
        "slab_mat": "deepslate_brick",
        "trim": "chiseled_deepslate",
        "conduit_halo": "crying_obsidian",
        # Popping fullbright fake-emissive Chisel Antiblocks!
        "emissive_a": "antiblock_cyan",
        "emissive_b": "antiblock_purple",
        "emissive_c": "antiblock_light_blue",
        "window_warm": "antiblock_orange",
        "lamp": "chisel_glowstone_neon",
    },
    "dark_void_amethyst": {
        "title": "Grand F2 Dark — Void Obsidian & Amethyst Pulse",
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
            "stone_brick",
        ],
        "floor_grad": ["blackstone", "chisel_voidstone_brick", "deepslate_tiles"],
        "floor_inlay": "tc_arcane_stone",
        "balustrade": "blackstone_wall",
        "stair_mat": "polished_blackstone_brick",
        "slab_mat": "blackstone",
        "trim": "chiseled_blackstone",
        "conduit_halo": "crying_obsidian",
        "emissive_a": "antiblock_purple",
        "emissive_b": "antiblock_magenta",
        "emissive_c": "antiblock_pink",
        "window_warm": "tc_amber_brick",
        "lamp": "chisel_glowstone_neon",
    },
    "dark_basalt_gold": {
        "title": "Grand F2 Dark — Basalt Forge & Molten Runes",
        "wall_grad": [
            "blackstone",
            "rc_abyssal_brick",
            "chisel_grimstone",
            "deepslate_tiles",
            "deepslate_bricks",
            "tuff",
        ],
        "frame_grad": [
            "polished_blackstone",
            "rc_abyssal_fitted",
            "polished_deepslate",
            "tuff_bricks",
            "chisel_tyrian_plate",
        ],
        "floor_grad": ["rc_abyssal_fitted", "deepslate_tiles", "deepslate_bricks"],
        "floor_inlay": "gilded_blackstone",
        "balustrade": "deepslate_brick_wall",
        "stair_mat": "deepslate_tile",
        "slab_mat": "deepslate_brick",
        "trim": "gilded_blackstone",
        "conduit_halo": "chisel_nether_brass",
        "emissive_a": "antiblock_orange",
        "emissive_b": "antiblock_yellow",
        "emissive_c": "antiblock_cyan",
        "window_warm": "antiblock_yellow",
        "lamp": "chisel_glowstone_ornate",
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


def build_dark_grand_f2(theme_key: str) -> Build:
    th = THEMES[theme_key]
    wall_grad: Sequence[str] = th["wall_grad"]  # type: ignore[assignment]
    frame_grad: Sequence[str] = th["frame_grad"]  # type: ignore[assignment]
    floor_grad: Sequence[str] = th["floor_grad"]  # type: ignore[assignment]
    stair_mat = str(th["stair_mat"])
    slab_mat = str(th["slab_mat"])

    b = Build(str(th["title"]))

    # Grand dimensions (35x35 base drum, 49x49 total w/ grand stairs, ~65 tall)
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

    def place_oct_floor(r: int, ch: int, y: int, *, star_inlay: bool = False, emissive_star: bool = False) -> None:
        filled, perim = octagon_points(r, ch)
        for x, z in filled:
            on_axis = (x == 0 or z == 0 or abs(x) == abs(z))
            if star_inlay and on_axis and (abs(x) > 1 or abs(z) > 1):
                if emissive_star and (max(abs(x), abs(z)) in (3, 6)):
                    b.set(x, y, z, str(th["emissive_a"]))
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

    def place_grad_pillar(x: int, z: int, y1: int, y2: int, *, cap_emissive: bool = False) -> None:
        for y in range(y1, y2 + 1):
            if y == y1:
                b.set(x, y, z, str(th["trim"]))
            elif cap_emissive and y == y2:
                b.set(x, y, z, str(th["emissive_b"]))
            else:
                b.set(x, y, z, frame_at(x, y, z))

    def place_balcony_cornice(r_inner: int, c_inner: int, r_outer: int, c_outer: int, y_floor: int) -> None:
        """Organic dark-stone corbeled balcony (NO harsh contrasting stripe!) + corner emissive beacons."""
        inner_fill, _ = octagon_points(r_inner, c_inner)
        outer_fill, outer_perim = octagon_points(r_outer, c_outer)
        _, mid_perim = octagon_points(max(r_inner, r_outer - 1), max(c_inner, c_outer - 1))

        # Feathered corbel underside (dark stone stepping smoothly outward)
        for x, z in mid_perim:
            if (x, z) not in inner_fill:
                b.set(x, y_floor - 1, z, frame_at(x, y_floor - 1, z))
        # Walkable deck
        for x, z in outer_fill:
            if (x, z) not in inner_fill:
                b.set(x, y_floor, z, frame_at(x, y_floor, z))
        # Balustrade + popping corner emissive finials!
        corners = set(octagon_corners(r_outer, c_outer))
        for x, z in outer_perim:
            if (x, z) in corners:
                b.set(x, y_floor + 1, z, str(th["trim"]))
                b.set(x, y_floor + 2, z, str(th["emissive_c"]))
                b.place_slab(x, y_floor + 3, z, slab_mat, top=False)
            else:
                b.set(x, y_floor + 1, z, str(th["balustrade"]))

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

    def place_popping_conduit_diagonal(r: int, ch: int, y1: int, y2: int) -> None:
        """Recessed vertical fullbright Antiblock conduit with feathered halo blocks along diagonal faces."""
        limit = 2 * r - ch
        ax = limit // 2
        az = limit - ax
        span = max(1, y2 - y1)
        for sx in (-1, 1):
            for sz in (-1, 1):
                for y in range(y1, y2 + 1):
                    t = (y - y1) / float(span)
                    # Smooth vertical color shift: emissive_a -> emissive_b -> emissive_c
                    if t < 0.35:
                        core = str(th["emissive_a"])
                    elif t < 0.70:
                        core = str(th["emissive_b"])
                    else:
                        core = str(th["emissive_c"])
                    # Recessed 1 block inward so dark stone casts crisp shadows around the popping strip!
                    b.set(sx * (ax - 1), y, sz * (az - 1), core)
                    b.set(sx * ax, y, sz * az, None)  # Open recessed slit so fullbright antiblock shines directly!
                    # Subtle feathered crying_obsidian / brass halo flanking the slit
                    if _hash3(sx * ax, y, sz * az, 777) > 0.45:
                        b.set(sx * (ax + 1), y, sz * (az - 1), str(th["conduit_halo"]))
                        b.set(sx * (ax - 1), y, sz * (az + 1), str(th["conduit_halo"]))

    def place_popping_conduit_corners(r: int, ch: int, y1: int, y2: int) -> None:
        """Crisp vertical fullbright Antiblock energy slits embedded into the 8 corner piers."""
        span = max(1, y2 - y1)
        for cx, cz in octagon_corners(r, ch):
            for y in range(y1, y2 + 1):
                t = (y - y1) / float(span)
                blk = str(th["emissive_a"]) if t < 0.45 else (str(th["emissive_b"]) if t < 0.80 else str(th["emissive_c"]))
                b.set(cx, y, cz, blk)

    # ------------------------------------------------------------------
    # 1. Stepped Dark-Stone Plinth & 4 Grand Staircases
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
            b.set(x, plinth_h + 1, z, str(th["emissive_a"]))
            b.place_slab(x, plinth_h + 2, z, slab_mat, top=False)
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
            if step == plinth_h - 1:
                b.set(w, y + 2, dist, str(th["emissive_a"]))
                b.set(w, y + 2, -dist, str(th["emissive_a"]))
                b.set(dist, y + 2, w, str(th["emissive_a"]))
                b.set(-dist, y + 2, w, str(th["emissive_a"]))

    # ------------------------------------------------------------------
    # 2. FLOOR 1 — Dark-Stone Gradient Portal Drum + Weathered Buttresses + Popping Conduits
    # ------------------------------------------------------------------
    y1_bot = plinth_h
    y1_top = y1_bot + h1 - 1
    place_oct_floor(r1, c1, y1_bot - 1, star_inlay=True)
    place_grad_ring(r1, c1, y1_bot, y1_top, use_frame=False)
    place_grad_ring(r1 - 1, c1 - 1, y1_bot, y1_top, use_frame=False)

    # 8 Prominent Stepped Dark-Stone Corner Buttresses
    for cx, cz in octagon_corners(r1, c1):
        place_grad_pillar(cx, cz, y1_bot, y1_top)
        ox = cx + (1 if cx > 0 else -1) if abs(cx) == r1 else cx
        oz = cz + (1 if cz > 0 else -1) if abs(cz) == r1 else cz
        place_grad_pillar(ox, oz, y1_bot, y1_bot + h1 // 2)

    carve_pointed_arch_cardinal(r1, y1_bot, 9, 3, depth=2)
    carve_pointed_arch_diagonal(r1, c1, y1_bot + 1, h1 - 3, 2, depth=1)
    place_popping_conduit_diagonal(r1, c1, y1_bot + 2, y1_top - 2)

    for lx, lz in ((7, 7), (-7, 7), (7, -7), (-7, -7), (0, 10), (0, -10), (10, 0), (-10, 0)):
        b.set(lx, y1_bot - 1, lz, str(th["lamp"]))

    y2_bot = y1_top + 1
    place_oct_floor(r1, c1, y2_bot - 1, star_inlay=True)
    place_balcony_cornice(r2, c2, r1 + 1, c1 + 1, y2_bot - 1)

    # ------------------------------------------------------------------
    # 3. FLOOR 2 — Dark-Stone Triple-Arch Colonnade + Warm Glowing Lancets + Popping Corner Slits
    # ------------------------------------------------------------------
    y2_top = y2_bot + h2 - 1
    place_grad_ring(r2, c2, y2_bot, y2_top, use_frame=True)
    r2_in, c2_in = r2 - 2, c2 - 1
    place_grad_ring(r2_in, c2_in, y2_bot, y2_top, use_frame=False)

    carve_pointed_arch_cardinal(r2, y2_bot, h2 - 2, 4, depth=1)
    carve_pointed_arch_diagonal(r2, c2, y2_bot, h2 - 2, 3, depth=1)

    # Triple-arch flanking columns
    for sgn in (-1, 1):
        t = sgn * 3
        place_grad_pillar(t, r2, y2_bot, y2_top - 2)
        place_grad_pillar(t, -r2, y2_bot, y2_top - 2)
        place_grad_pillar(r2, t, y2_bot, y2_top - 2)
        place_grad_pillar(-r2, t, y2_bot, y2_top - 2)

    # Re-stamp corner piers with popping fullbright Antiblock vertical slits!
    for cx, cz in octagon_corners(r2, c2):
        place_grad_pillar(cx, cz, y2_bot, y2_top)
    place_popping_conduit_corners(r2, c2, y2_bot + 2, y2_top - 2)

    # Inner Floor 2 doorways + popping warm arched lancet windows behind the shadowed colonnade
    carve_pointed_arch_cardinal(r2_in, y2_bot, 5, 2, depth=1)
    for wy in range(y2_bot + 7, y2_bot + 11):
        for t in (-1, 0, 1):
            if wy == y2_bot + 10 and t != 0:
                continue  # Pointed lancet tip!
            b.set(t, wy, r2_in, str(th["window_warm"]))
            b.set(t, wy, -r2_in, str(th["window_warm"]))
            b.set(r2_in, wy, t, str(th["window_warm"]))
            b.set(-r2_in, wy, t, str(th["window_warm"]))

    for sx in (-1, 1):
        for sz in (-1, 1):
            b.set(sx * (r2 - 1), y2_top - 1, sz * 2, str(th["lamp"]))
            b.set(sx * 2, y2_top - 1, sz * (r2 - 1), str(th["lamp"]))

    # ------------------------------------------------------------------
    # 3b. HIDDEN 3-BLOCK THAUMCRAFT STABILIZER VAULT (feathered seamlessly into dark stone!)
    # ------------------------------------------------------------------
    y_vault_bot = y2_top + 1
    y_vault_top = y_vault_bot + vault_h - 1
    place_oct_floor(r2, c2, y_vault_bot - 1)
    place_grad_ring(r2, c2, y_vault_bot, y_vault_top, use_frame=False)
    for cx, cz in octagon_corners(r2, c2):
        place_grad_pillar(cx, cz, y_vault_bot, y_vault_top)

    y3_bot = y_vault_top + 1
    place_oct_floor(r2, c2, y3_bot - 1, star_inlay=True, emissive_star=True)
    place_balcony_cornice(r3, c3, r2 + 1, c2 + 1, y3_bot - 1)

    # ------------------------------------------------------------------
    # 4. FLOOR 3 — Open-Air Pointed-Arch Infusion Arena (17x17 interior)
    # ------------------------------------------------------------------
    y3_top = y3_bot + h3 - 1
    place_grad_ring(r3, c3, y3_bot, y3_top, use_frame=False)
    carve_pointed_arch_cardinal(r3, y3_bot, h3 - 1, 3, depth=1)
    carve_pointed_arch_diagonal(r3, c3, y3_bot, h3 - 1, 2, depth=1)

    for cx, cz in octagon_corners(r3, c3):
        place_grad_pillar(cx, cz, y3_bot, y3_top)

    y_crown_base = y3_top + 1
    _, r3_perim = octagon_points(r3, c3)
    for x, z in r3_perim:
        b.set(x, y_crown_base, z, frame_at(x, y_crown_base, z))
        b.set(x, y_crown_base + 1, z, str(th["balustrade"]))

    # ------------------------------------------------------------------
    # 5. CROWN — 8 Dark-Stone Corner Pillars + Popping Emissive Floating Rings + Beacon
    # ------------------------------------------------------------------
    for cx, cz in octagon_corners(r3, c3):
        place_grad_pillar(cx, cz, y_crown_base, y_crown_base + crown_h, cap_emissive=True)
        b.set(cx, y_crown_base + crown_h + 1, cz, str(th["balustrade"]))

    # Lower floating ring: dark carved stone outer ring + fullbright Antiblock inner energy ring!
    y_ring1 = y_crown_base + int(crown_h * 0.6)
    _, ring1_perim = octagon_points(ring_outer, int(round(ring_outer * 0.55)))
    for x, z in ring1_perim:
        b.set(x, y_ring1, z, frame_at(x, y_ring1, z))
    _, ring1_in = octagon_points(ring_outer - 1, int(round((ring_outer - 1) * 0.55)))
    for x, z in ring1_in:
        b.set(x, y_ring1, z, str(th["emissive_a"]) if ((x + z) % 2 == 0) else str(th["emissive_b"]))

    # Upper smaller floating ring: pure glowing arcane ring framed by dark corner nodes!
    y_ring2 = y_crown_base + crown_h + 2
    _, ring2_perim = octagon_points(ring_inner, int(round(ring_inner * 0.55)))
    ring2_corners = set(octagon_corners(ring_inner, int(round(ring_inner * 0.55))))
    for x, z in ring2_perim:
        if (x, z) in ring2_corners:
            b.set(x, y_ring2, z, frame_at(x, y_ring2, z))
        else:
            b.set(x, y_ring2, z, str(th["emissive_c"]))

    # Central Infusion Altar plinth + popping arcane energy beam rising through the floating rings
    b.fill(-1, y3_bot - 1, -1, 1, y3_bot - 1, 1, str(th["trim"]))
    b.set(0, y3_bot, 0, str(th["trim"]))
    b.set(0, y3_bot + 1, 0, str(th["emissive_c"]))
    for by in range(y3_bot + 3, y_ring2 + 7):
        b.set(0, by, 0, str(th["emissive_a"]) if (by % 3 != 0) else str(th["emissive_b"]))

    for lx, lz in ((5, 5), (-5, 5), (5, -5), (-5, -5)):
        b.set(lx, y3_bot - 1, lz, str(th["lamp"]))

    total_h = y_ring2 + 7
    b.add_camera("hero_iso", pos=(46.0, 34.0, 48.0), target=(0.0, total_h * 0.46, 0.0), fov=52)
    b.add_camera("eye_level", pos=(34.0, plinth_h + 3.0, 36.0), target=(0.0, total_h * 0.48, 0.0), fov=66)
    b.add_camera("infusion_deck", pos=(0.0, y3_bot + 3.2, r3 + 2.5), target=(0.0, y3_bot + 5.5, -2.0), fov=74)
    return b


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=REPO_ROOT / "out" / "f2_dark")
    ap.add_argument("--themes", nargs="+", default=["dark_cyan_violet", "dark_void_amethyst", "dark_basalt_gold"])
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    for tkey in args.themes:
        b = build_dark_grand_f2(tkey)
        tdir = args.out_dir / tkey
        tdir.mkdir(parents=True, exist_ok=True)
        data = b.save_json(str(tdir / f"f2_{tkey}.json"))
        exp = b.export_schematic(str(tdir / f"f2_{tkey}.schematic"))
        dims = data["dimensions"]
        print(f"{tkey:20s}: {dims['width']}x{dims['height']}x{dims['length']} | blocks={len(b.voxels):5d} | unique={exp['unique_blocks']}")


if __name__ == "__main__":
    main()
