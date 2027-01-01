"""Grand F2 Octagonal Thaumcraft Citadel (35x35 base drum, 49x49 w/ stairs, ~60 tall)
with swappable storyboard color palettes:
  - magitech_d : Original D palette (dark charcoal, pale stone, bronze, cyan/violet glow)
  - ivory_s2   : S2 Celestial Ivory & Sapphire (bright quartz, lapis/blue, gold, cyan glow)
  - void_s4    : S4 Obsidian & Violet Void (nether brick/obsidian, crisp stone, purple/magenta glow)

Includes:
  - Stepped octagonal plinth + 4 cardinal grand staircases + perimeter balustrades
  - Floor 1 (31x31 interior): Solid portal drum, 8 buttressed piers, recessed arcane conduits
  - Floor 2 (21x21 core + walkable arched colonnade): Triple-arch pale loggia + warm lancet windows
  - Hidden 3-block Stabilizer Vault directly beneath Floor 3 (within TileInfusionMatrix y-10 scan box)
  - Floor 3 (17x17 open Infusion Arena): Open pointed-arch lantern gallery + central altar & beacon axis
  - Crown: 8 slender corner pillars framing two concentric floating octagonal rings
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))

from mc_dsl import Build


PALETTES: Dict[str, Dict[str, str]] = {
    "magitech_d": {
        "title": "Grand F2 — Magitech Citadel (Original D Palette)",
        "frame": "smooth_stone_double_slab",
        "pillar": "quartz_pillar_y",
        "trim": "chiseled_stone_brick",
        "bronze": "spruce_planks",
        "accent_gold": "gold_block",
        "wall": "gray_stained_clay",
        "wall_alt": "stone_brick",
        "dark": "cyan_stained_clay",
        "floor_main": "stone_brick",
        "floor_inlay": "smooth_stone_double_slab",
        "balustrade": "cobblestone_wall",
        "stair_mat": "stone_brick",
        "slab_mat": "stone",
        "conduit_a": "cyan_stained_glass",
        "conduit_b": "purple_stained_glass",
        "window_warm": "orange_stained_glass",
        "light": "glowstone",
        "ring_glow": "cyan_stained_glass",
        "plinth_base": "stone_brick",
    },
    "ivory_s2": {
        "title": "Grand F2 — Celestial Ivory & Sapphire (S2 Palette)",
        "frame": "quartz_block",
        "pillar": "quartz_pillar_y",
        "trim": "chiseled_quartz",
        "bronze": "smooth_sandstone",
        "accent_gold": "gold_block",
        "wall": "blue_stained_clay",
        "wall_alt": "lapis_block",
        "dark": "blue_stained_clay",
        "floor_main": "quartz_block",
        "floor_inlay": "lapis_block",
        "balustrade": "cobblestone_wall",
        "stair_mat": "quartz",
        "slab_mat": "quartz",
        "conduit_a": "light_blue_stained_glass",
        "conduit_b": "cyan_stained_glass",
        "window_warm": "yellow_stained_glass",
        "light": "glowstone",
        "ring_glow": "light_blue_stained_glass",
        "plinth_base": "quartz_block",
    },
    "void_s4": {
        "title": "Grand F2 — Obsidian & Violet Void (S4 Palette)",
        "frame": "stone_brick",
        "pillar": "smooth_stone_double_slab",
        "trim": "chiseled_stone_brick",
        "bronze": "nether_brick",
        "accent_gold": "chiseled_stone_brick",
        "wall": "nether_brick",
        "wall_alt": "obsidian",
        "dark": "obsidian",
        "floor_main": "nether_brick",
        "floor_inlay": "stone_brick",
        "balustrade": "nether_brick_fence",
        "stair_mat": "stone_brick",
        "slab_mat": "stone_brick",
        "conduit_a": "purple_stained_glass",
        "conduit_b": "magenta_stained_glass",
        "window_warm": "orange_stained_glass",
        "light": "glowstone",
        "ring_glow": "purple_stained_glass",
        "plinth_base": "obsidian",
    },
    # ------------------------------------------------------------------
    # GTNH 2.9.2 Modded Decorative Palettes (Et Futurum, Chisel, Railcraft, Thaumcraft)
    # ------------------------------------------------------------------
    "gtnh_magitech": {
        "title": "Grand F2 — GTNH Magitech Citadel (Deepslate, Quarried Marble & Nether Brass)",
        "frame": "rc_quarried_fitted",
        "pillar": "chisel_marble_pillar",
        "trim": "rc_quarried_ornate",
        "bronze": "chisel_nether_brass",
        "accent_gold": "chisel_bronze",
        "wall": "deepslate_bricks",
        "wall_alt": "deepslate_tiles",
        "dark": "polished_deepslate",
        "floor_main": "deepslate_bricks",
        "floor_inlay": "rc_quarried_fitted",
        "balustrade": "tuff_wall",
        "stair_mat": "chisel_marble",
        "slab_mat": "chisel_marble",
        "conduit_a": "cyan_stained_glass",
        "conduit_b": "purple_stained_glass",
        "window_warm": "tc_amber_brick",
        "light": "chisel_glowstone_ornate",
        "ring_glow": "cyan_stained_glass",
        "plinth_base": "deepslate_tiles",
    },
    "gtnh_thaumic": {
        "title": "Grand F2 — Thaumic Arcane Sanctum (Arcane Stone, Chisel Marble & Runic Voidstone)",
        "frame": "chisel_marble_panel",
        "pillar": "chisel_marble_pillar",
        "trim": "chisel_arcane_rune",
        "bronze": "chisel_voidstone_runic_purple",
        "accent_gold": "chisel_nether_brass",
        "wall": "tc_arcane_brick",
        "wall_alt": "chisel_arcane",
        "dark": "chisel_voidstone_brick",
        "floor_main": "chisel_marble_brick",
        "floor_inlay": "tc_arcane_stone",
        "balustrade": "deepslate_brick_wall",
        "stair_mat": "smooth_quartz",
        "slab_mat": "smooth_quartz",
        "conduit_a": "purple_stained_glass",
        "conduit_b": "cyan_stained_glass",
        "window_warm": "tc_amber_block",
        "light": "chisel_glowstone_neon",
        "ring_glow": "purple_stained_glass",
        "plinth_base": "chisel_voidstone_brick",
    },
    "gtnh_tyrian": {
        "title": "Grand F2 — Abyssal & Tyrian Citadel (Abyssal, Blackstone, Lab Tile & Gilded Tyrian)",
        "frame": "chisel_lab_tile",
        "pillar": "quartz_pillar_y",
        "trim": "chisel_tyrian_gold",
        "bronze": "chisel_tyrian_dark",
        "accent_gold": "chisel_bronze",
        "wall": "rc_abyssal_brick",
        "wall_alt": "polished_blackstone_bricks",
        "dark": "blackstone",
        "floor_main": "rc_abyssal_fitted",
        "floor_inlay": "chisel_lab_tile",
        "balustrade": "blackstone_wall",
        "stair_mat": "smooth_quartz",
        "slab_mat": "smooth_quartz",
        "conduit_a": "purple_stained_glass",
        "conduit_b": "magenta_stained_glass",
        "window_warm": "tc_amber_brick",
        "light": "chisel_glowstone_neon",
        "ring_glow": "magenta_stained_glass",
        "plinth_base": "polished_blackstone_bricks",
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


def build_grand_f2(palette_key: str) -> Build:
    pal = PALETTES[palette_key]
    stair_mat = pal["stair_mat"]
    slab_mat = pal["slab_mat"]

    b = Build(pal["title"], palette={k: v for k, v in pal.items() if k not in ("title", "stair_mat", "slab_mat")})

    # Grand dimensions (35x35 base drum, 49x49 total w/ grand stairs)
    r_plinth, c_plinth, plinth_h = 20, 12, 4
    r1, c1, h1 = 17, 10, 14
    r2, c2, h2 = 13, 8, 15
    vault_h = 3  # Hidden Thaumcraft stabilizer vault directly beneath Floor 3!
    r3, c3, h3 = 9, 5, 12
    crown_h = 9
    ring_outer, ring_inner = 8, 5

    def place_oct_floor(r: int, ch: int, y: int, main_blk: str, inlay_blk: str | None = None) -> None:
        filled, perim = octagon_points(r, ch)
        for x, z in filled:
            if inlay_blk and ((x, z) in perim or abs(x) == 0 or abs(z) == 0 or abs(x) == abs(z)):
                b.set(x, y, z, inlay_blk)
            else:
                b.set(x, y, z, main_blk)

    def place_oct_ring(r: int, ch: int, y1: int, y2: int, block: str, *, band_y: Set[int] | None = None, band_blk: str | None = None) -> None:
        _, perim = octagon_points(r, ch)
        for y in range(y1, y2 + 1):
            blk = band_blk if (band_y and band_blk and y in band_y) else block
            for x, z in perim:
                b.set(x, y, z, blk)

    def place_balcony_cornice(r_inner: int, c_inner: int, r_outer: int, c_outer: int, y_floor: int) -> None:
        inner_fill, _ = octagon_points(r_inner, c_inner)
        outer_fill, outer_perim = octagon_points(r_outer, c_outer)
        _, mid_perim = octagon_points(max(r_inner, r_outer - 1), max(c_inner, c_outer - 1))

        # Bronze frieze band under corbel
        for x, z in mid_perim:
            if (x, z) not in inner_fill:
                b.set(x, y_floor - 2, z, "@bronze")
                b.set(x, y_floor - 1, z, "@frame")
        # Balcony deck
        for x, z in outer_fill:
            if (x, z) not in inner_fill:
                b.set(x, y_floor, z, "@frame")
        # Balustrade + lit corner lanterns
        corners = set(octagon_corners(r_outer, c_outer))
        for x, z in outer_perim:
            if (x, z) in corners:
                b.set(x, y_floor + 1, z, "@trim")
                b.place_slab(x, y_floor + 2, z, slab_mat, top=False)
            else:
                b.set(x, y_floor + 1, z, "@balustrade")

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

    def place_arcane_conduit_diagonal(r: int, ch: int, y1: int, y2: int) -> None:
        """Place a glowing backlit vertical cyan/violet arcane conduit centered on all 4 diagonal faces."""
        limit = 2 * r - ch
        ax = limit // 2
        az = limit - ax
        for sx in (-1, 1):
            for sz in (-1, 1):
                for y in range(y1, y2 + 1):
                    glass = "@conduit_a" if ((y - y1) % 4 < 2) else "@conduit_b"
                    b.set(sx * ax, y, sz * az, glass)
                    b.set(sx * (ax - 1), y, sz * (az - 1), "@light")

    def place_arcane_conduit_corners(r: int, ch: int, y1: int, y2: int) -> None:
        """Place glowing backlit cyan/violet arcane slits recessed into the 8 corner piers (F2 signature)."""
        for cx, cz in octagon_corners(r, ch):
            # Step 1 block inward for glowstone backing
            ix = cx - (1 if cx > 0 else -1)
            iz = cz - (1 if cz > 0 else -1)
            for y in range(y1, y2 + 1):
                glass = "@conduit_a" if ((y - y1) % 5 < 3) else "@conduit_b"
                b.set(cx, y, cz, glass)
                b.set(ix, y, iz, "@light")

    # ------------------------------------------------------------------
    # 1. Stepped Octagonal Plinth & 4 Grand Entry Staircases
    # ------------------------------------------------------------------
    for y in range(plinth_h):
        place_oct_floor(r_plinth, c_plinth, y, "@plinth_base" if y < plinth_h - 1 else "@floor_main", "@floor_inlay" if y == plinth_h - 1 else None)
    _, p_perim = octagon_points(r_plinth, c_plinth)
    p_corners = set(octagon_corners(r_plinth, c_plinth))
    stair_hw = 3
    for x, z in p_perim:
        if (abs(x) <= stair_hw and abs(z) == r_plinth) or (abs(z) <= stair_hw and abs(x) == r_plinth):
            continue
        if (x, z) in p_corners:
            b.set(x, plinth_h, z, "@trim")
            b.set(x, plinth_h + 1, z, "@light")
            b.place_slab(x, plinth_h + 2, z, slab_mat, top=False)
        else:
            b.set(x, plinth_h, z, "@balustrade")

    for step in range(plinth_h):
        y = step
        dist = r_plinth + (plinth_h - step)
        for t in range(-stair_hw, stair_hw + 1):
            b.place_stair(t, y, dist, stair_mat, "n")
            b.place_stair(t, y, -dist, stair_mat, "s")
            b.place_stair(dist, y, t, stair_mat, "w")
            b.place_stair(-dist, y, t, stair_mat, "e")
            for fy in range(0, y):
                b.set(t, fy, dist, "@plinth_base")
                b.set(t, fy, -dist, "@plinth_base")
                b.set(dist, fy, t, "@plinth_base")
                b.set(-dist, fy, t, "@plinth_base")
        for sgn in (-1, 1):
            w = sgn * (stair_hw + 1)
            b.fill(w, 0, dist, w, y + 1, dist, "@frame")
            b.fill(w, 0, -dist, w, y + 1, -dist, "@frame")
            b.fill(dist, 0, w, dist, y + 1, w, "@frame")
            b.fill(-dist, 0, w, -dist, y + 1, w, "@frame")
            if step == plinth_h - 1:
                # Entrance lantern braziers at top of each stair cheek
                b.set(w, y + 2, dist, "@light")
                b.set(w, y + 2, -dist, "@light")
                b.set(dist, y + 2, w, "@light")
                b.set(-dist, y + 2, w, "@light")

    # ------------------------------------------------------------------
    # 2. FLOOR 1 — Solid Portal Base Drum (31x31 interior) + Corner Piers + Arcane Conduits
    # ------------------------------------------------------------------
    y1_bot = plinth_h
    y1_top = y1_bot + h1 - 1
    place_oct_floor(r1, c1, y1_bot - 1, "@floor_main", "@floor_inlay")
    place_oct_ring(r1, c1, y1_bot, y1_top, "@wall", band_y={y1_bot, y1_top - 1}, band_blk="@bronze")
    place_oct_ring(r1 - 1, c1 - 1, y1_bot, y1_top, "@wall_alt")

    # 8 Prominent Pale Corner Buttress Piers
    for cx, cz in octagon_corners(r1, c1):
        b.pillar(cx, cz, y1_bot, y1_top, "@pillar", base="@trim", cap="@accent_gold")
        ox = cx + (1 if cx > 0 else -1) if abs(cx) == r1 else cx
        oz = cz + (1 if cz > 0 else -1) if abs(cz) == r1 else cz
        b.pillar(ox, oz, y1_bot, y1_bot + h1 // 2, "@frame", base="@trim", cap="@bronze")

    # Grand pointed portals on 4 cardinal faces
    carve_pointed_arch_cardinal(r1, y1_bot, 9, 3, depth=2)
    # Recessed blind-arch panels + vertical glowing arcane conduits on all 4 diagonal faces
    carve_pointed_arch_diagonal(r1, c1, y1_bot + 1, h1 - 3, 2, depth=1)
    place_arcane_conduit_diagonal(r1, c1, y1_bot + 2, y1_top - 2)

    # Interior floor lighting ring on Floor 1
    for lx, lz in ((7, 7), (-7, 7), (7, -7), (-7, -7), (0, 10), (0, -10), (10, 0), (-10, 0)):
        b.set(lx, y1_bot - 1, lz, "@light")

    # Floor 1 -> Floor 2 Corbeled Balcony & Floor 2 Deck
    y2_bot = y1_top + 1
    place_oct_floor(r1, c1, y2_bot - 1, "@floor_main", "@floor_inlay")
    place_balcony_cornice(r2, c2, r1 + 1, c1 + 1, y2_bot - 1)

    # ------------------------------------------------------------------
    # 3. FLOOR 2 — Open Triple-Arch Pale Colonnade + Warm Recessed Inner Core
    # ------------------------------------------------------------------
    y2_top = y2_bot + h2 - 1
    place_oct_ring(r2, c2, y2_bot, y2_top, "@frame", band_y={y2_top}, band_blk="@bronze")
    r2_in, c2_in = r2 - 2, c2 - 1
    place_oct_ring(r2_in, c2_in, y2_bot, y2_top, "@wall", band_y={y2_bot, y2_top - 1}, band_blk="@bronze")

    # Wide pointed arches on all 8 faces of Floor 2 colonnade
    a2_hw = (r2 - c2) - 1  # 4
    carve_pointed_arch_cardinal(r2, y2_bot, h2 - 2, a2_hw, depth=1)
    carve_pointed_arch_diagonal(r2, c2, y2_bot, h2 - 2, (c2 // 2) - 1, depth=1)

    # Flanking slender colonnade columns (triple-arch rhythm!)
    for sgn in (-1, 1):
        t = sgn * 3
        b.pillar(t, r2, y2_bot, y2_top - 2, "@pillar", base="@trim")
        b.pillar(t, -r2, y2_bot, y2_top - 2, "@pillar", base="@trim")
        b.pillar(r2, t, y2_bot, y2_top - 2, "@pillar", base="@trim")
        b.pillar(-r2, t, y2_bot, y2_top - 2, "@pillar", base="@trim")

    # Re-stamp crisp corner piers WITH glowing recessed cyan/violet arcane slits (F2 signature!)
    for cx, cz in octagon_corners(r2, c2):
        b.pillar(cx, cz, y2_bot, y2_top, "@pillar", base="@trim", cap="@accent_gold")
    place_arcane_conduit_corners(r2, c2, y2_bot + 2, y2_top - 2)

    # Inner Floor 2 core: cardinal doorways + warm amber lancet windows glowing behind the colonnade!
    carve_pointed_arch_cardinal(r2_in, y2_bot, 5, 2, depth=1)
    for wy in range(y2_bot + 7, y2_bot + 11):
        for t in (-1, 0, 1):
            b.set(t, wy, r2_in, "@window_warm")
            b.set(t, wy, -r2_in, "@window_warm")
            b.set(r2_in, wy, t, "@window_warm")
            b.set(-r2_in, wy, t, "@window_warm")
        b.set(0, wy, r2_in - 1, "@light")
        b.set(0, wy, -(r2_in - 1), "@light")
        b.set(r2_in - 1, wy, 0, "@light")
        b.set(-(r2_in - 1), wy, 0, "@light")

    # Warm glowing cloister ceiling lamps inside the Floor 2 walkway
    for sx in (-1, 1):
        for sz in (-1, 1):
            b.set(sx * (r2 - 1), y2_top - 1, sz * 2, "@light")
            b.set(sx * 2, y2_top - 1, sz * (r2 - 1), "@light")

    # ------------------------------------------------------------------
    # 3b. HIDDEN THAUMCRAFT STABILIZER VAULT (3 blocks tall beneath Floor 3)
    # ------------------------------------------------------------------
    # Sits right inside the thick cornice/plinth between Floor 2 ceiling and Floor 3 Infusion Deck!
    y_vault_bot = y2_top + 1
    y_vault_top = y_vault_bot + vault_h - 1
    place_oct_floor(r2, c2, y_vault_bot - 1, "@floor_main")  # Floor 2 ceiling / Vault floor
    place_oct_ring(r2, c2, y_vault_bot, y_vault_top, "@wall", band_y={y_vault_bot, y_vault_top}, band_blk="@bronze")
    for cx, cz in octagon_corners(r2, c2):
        b.pillar(cx, cz, y_vault_bot, y_vault_top, "@frame", base="@trim", cap="@trim")

    # Floor 2/Vault -> Floor 3 Corbeled Balcony & Floor 3 Infusion Deck
    y3_bot = y_vault_top + 1
    place_oct_floor(r2, c2, y3_bot - 1, "@floor_main", "@floor_inlay")
    place_balcony_cornice(r3, c3, r2 + 1, c2 + 1, y3_bot - 1)

    # ------------------------------------------------------------------
    # 4. FLOOR 3 — Open-Air Pointed-Arch Lantern Gallery (17x17 Infusion Arena)
    # ------------------------------------------------------------------
    y3_top = y3_bot + h3 - 1
    place_oct_ring(r3, c3, y3_bot, y3_top, "@wall", band_y={y3_top}, band_blk="@bronze")

    # Tall open-air pointed arches on all 8 faces
    carve_pointed_arch_cardinal(r3, y3_bot, h3 - 1, (r3 - c3) - 1, depth=1)
    carve_pointed_arch_diagonal(r3, c3, y3_bot, h3 - 1, (c3 // 2) - 1, depth=1)

    for cx, cz in octagon_corners(r3, c3):
        b.pillar(cx, cz, y3_bot, y3_top, "@pillar", base="@trim", cap="@accent_gold")

    # Top cornice ring & parapet
    y_crown_base = y3_top + 1
    _, r3_perim = octagon_points(r3, c3)
    for x, z in r3_perim:
        b.set(x, y_crown_base, z, "@frame")
        b.set(x, y_crown_base + 1, z, "@balustrade")

    # ------------------------------------------------------------------
    # 5. CROWN — 8 Tall Corner Pillars + Concentric Floating Rings + Beacon Axis
    # ------------------------------------------------------------------
    for cx, cz in octagon_corners(r3, c3):
        b.pillar(cx, cz, y_crown_base, y_crown_base + crown_h, "@pillar", base="@trim", cap="@accent_gold")
        b.set(cx, y_crown_base + crown_h + 1, cz, "@balustrade")

    # Lower floating ring (framed with glow accent)
    y_ring1 = y_crown_base + int(crown_h * 0.6)
    _, ring1_perim = octagon_points(ring_outer, int(round(ring_outer * 0.55)))
    for x, z in ring1_perim:
        b.set(x, y_ring1, z, "@frame")
    # Glowing arcane underside ring inside lower floating ring
    _, ring1_in = octagon_points(ring_outer - 1, int(round((ring_outer - 1) * 0.55)))
    for x, z in ring1_in:
        if (x + z) % 2 == 0:
            b.set(x, y_ring1, z, "@ring_glow")

    # Upper smaller floating ring
    y_ring2 = y_crown_base + crown_h + 2
    _, ring2_perim = octagon_points(ring_inner, int(round(ring_inner * 0.55)))
    for x, z in ring2_perim:
        b.set(x, y_ring2, z, "@frame")

    # Central Infusion Altar plinth + luminous cyan-violet beacon column rising through the crown!
    b.fill(-1, y3_bot - 1, -1, 1, y3_bot - 1, 1, "@accent_gold")
    b.set(0, y3_bot, 0, "@trim")
    b.set(0, y3_bot + 1, 0, "@light")
    # Subtle translucent arcane beacon column rising from Floor 3 through the floating rings
    for by in range(y3_bot + 3, y_ring2 + 6):
        b.set(0, by, 0, "@conduit_a" if (by % 3 != 0) else "@conduit_b")
    # Glowing core right inside the upper floating ring
    b.set(0, y_ring1, 0, "@light")
    b.set(0, y_ring2, 0, "@light")

    # Subtle Floor 3 altar perimeter lighting
    for lx, lz in ((5, 5), (-5, 5), (5, -5), (-5, -5)):
        b.set(lx, y3_bot - 1, lz, "@light")

    # Cameras tuned to frame the full Grand citadel cleanly in both Three.js and GTNH!
    total_h = y_ring2 + 6
    b.add_camera("hero_iso", pos=(46.0, 34.0, 48.0), target=(0.0, total_h * 0.46, 0.0), fov=52)
    b.add_camera("eye_level", pos=(34.0, plinth_h + 3.0, 36.0), target=(0.0, total_h * 0.48, 0.0), fov=66)
    b.add_camera("infusion_deck", pos=(0.0, y3_bot + 3.2, r3 + 2.5), target=(0.0, y3_bot + 5.5, -2.0), fov=74)
    return b


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=REPO_ROOT / "out" / "f2_grand")
    ap.add_argument("--palettes", nargs="+", default=["magitech_d", "ivory_s2", "void_s4"])
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    for pkey in args.palettes:
        b = build_grand_f2(pkey)
        pdir = args.out_dir / pkey
        pdir.mkdir(parents=True, exist_ok=True)
        data = b.save_json(str(pdir / f"f2_grand_{pkey}.json"))
        b.export_schematic(str(pdir / f"f2_grand_{pkey}.schematic"))
        dims = data["dimensions"]
        print(f"{pkey:12s}: {dims['width']}x{dims['height']}x{dims['length']} | blocks={len(b.voxels):5d}")


if __name__ == "__main__":
    main()
