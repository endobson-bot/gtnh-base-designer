"""Parametric massing & scale study for the F2 Octagonal Magitech Wizard's Tower.

Concentrates purely on 8-fold symmetrical octagonal geometry, stepped stories,
pointed-arch colonnades, wrap-around balustrades, and floating crown rings
in neutral monochrome grays across three scales: Compact (19), Medium (27), Grand (35).
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Set, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))

from mc_dsl import Build


def octagon_points(radius: int, chamfer: int) -> Tuple[Set[Tuple[int, int]], Set[Tuple[int, int]]]:
    """Return (filled_coords, perimeter_coords) for a clean 8-fold symmetrical octagon centered at (0, 0).

    A cell (x, z) is inside iff |x| <= R, |z| <= R, and |x| + |z| <= 2*R - chamfer.
    """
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
    """Return the 8 exact outer vertices of the octagon where cardinal edges meet diagonal edges."""
    c = radius - chamfer  # half-width of the flat cardinal face
    pts: List[Tuple[int, int]] = []
    for sx in (-1, 1):
        for sz in (-1, 1):
            pts.append((sx * c, sz * radius))
            pts.append((sx * radius, sz * c))
    return list(dict.fromkeys(pts))


def build_f2_massing(scale: str) -> Build:
    """Build one of three F2 massing scales: 'compact', 'medium', or 'grand'."""
    configs = {
        "compact": dict(
            label="F2 Massing — Compact (19×19 drum, 27×27 w/ stairs)",
            r_plinth=11, c_plinth=6,
            r1=9, c1=5, h1=8,
            r2=7, c2=4, h2=9,
            r3=5, c3=3, h3=7,
            crown_h=5,
            ring_outer=4, ring_inner=2,
            plinth_h=2,
        ),
        "medium": dict(
            label="F2 Massing — Medium (27×27 drum, 37×37 w/ stairs)",
            r_plinth=15, c_plinth=9,
            r1=13, c1=7, h1=11,
            r2=10, c2=6, h2=12,
            r3=7, c3=4, h3=9,
            crown_h=7,
            ring_outer=6, ring_inner=4,
            plinth_h=3,
        ),
        "grand": dict(
            label="F2 Massing — Grand (35×35 drum, 49×49 w/ stairs)",
            r_plinth=20, c_plinth=12,
            r1=17, c1=10, h1=14,
            r2=13, c2=8, h2=15,
            r3=9, c3=5, h3=12,
            crown_h=9,
            ring_outer=8, ring_inner=5,
            plinth_h=4,
        ),
    }
    cfg = configs[scale]

    # Neutral monochrome massing palette (pure silhouette, depth & proportion focus)
    b = Build(
        cfg["label"],
        palette={
            "frame": "smooth_stone_double_slab",   # Light gray: pillars, arches, balconies, rings
            "wall": "stone_brick",                 # Mid gray: recessed walls
            "dark": "gray_stained_clay",           # Dark gray: deep recesses, shadowed inner core
            "floor": "stone",                      # Neutral floor
            "balustrade": "cobblestone_wall",      # Delicate railing posts
            "trim": "chiseled_stone_brick",        # Capitals & cornice accents
            "beacon": "glowstone",                 # Minimal central vertical marker
        },
    )

    def place_oct_floor(r: int, ch: int, y: int, block: str) -> None:
        filled, _ = octagon_points(r, ch)
        for x, z in filled:
            b.set(x, y, z, block)

    def place_oct_ring(r: int, ch: int, y1: int, y2: int, block: str) -> None:
        _, perim = octagon_points(r, ch)
        for y in range(y1, y2 + 1):
            for x, z in perim:
                b.set(x, y, z, block)

    def place_balcony_cornice(r_inner: int, c_inner: int, r_outer: int, c_outer: int, y_floor: int) -> None:
        """Corbeled cantilever cornice + walkable terrace + carved balustrade."""
        inner_fill, _ = octagon_points(r_inner, c_inner)
        outer_fill, outer_perim = octagon_points(r_outer, c_outer)
        mid_fill, mid_perim = octagon_points(max(r_inner, r_outer - 1), max(c_inner, c_outer - 1))

        # Corbel underside (y_floor - 1)
        for x, z in mid_perim:
            if (x, z) not in inner_fill:
                b.set(x, y_floor - 1, z, "@frame")
        # Balcony floor deck (y_floor)
        for x, z in outer_fill:
            if (x, z) not in inner_fill:
                b.set(x, y_floor, z, "@frame")
        # Balustrade (y_floor + 1) with solid corner piers
        corners = set(octagon_corners(r_outer, c_outer))
        for x, z in outer_perim:
            if (x, z) in corners:
                b.set(x, y_floor + 1, z, "@trim")
                b.place_slab(x, y_floor + 2, z, "stone", top=False)
            else:
                b.set(x, y_floor + 1, z, "@balustrade")

    def carve_pointed_arch_cardinal(r: int, y_bot: int, arch_h: int, half_w: int, depth: int = 2, *, clear_all: bool = True) -> None:
        """Carve symmetrical pointed arches on all 4 cardinal faces (N/S/E/W) at radius r."""
        # Profile: straight sides up to ~60% height, then steps inward to a pointed peak
        for dy in range(arch_h):
            if dy < arch_h - half_w:
                w = half_w
            else:
                w = max(0, (arch_h - 1) - dy)
            y = y_bot + dy
            for t in range(-w, w + 1):
                for d in range(depth):
                    # +Z, -Z, +X, -X
                    if clear_all:
                        b.set(t, y, r - d, None)
                        b.set(t, y, -(r - d), None)
                        b.set(r - d, y, t, None)
                        b.set(-(r - d), y, t, None)
            # Frame the arch shoulder with upside-down stairs on the outer face
            if dy >= arch_h - half_w and w > 0:
                b.place_stair(-w, y, r, "stone_brick", "w", upside_down=True)
                b.place_stair(w, y, r, "stone_brick", "e", upside_down=True)
                b.place_stair(-w, y, -r, "stone_brick", "w", upside_down=True)
                b.place_stair(w, y, -r, "stone_brick", "e", upside_down=True)
                b.place_stair(r, y, -w, "stone_brick", "n", upside_down=True)
                b.place_stair(r, y, w, "stone_brick", "s", upside_down=True)
                b.place_stair(-r, y, -w, "stone_brick", "n", upside_down=True)
                b.place_stair(-r, y, w, "stone_brick", "s", upside_down=True)

    def carve_pointed_arch_diagonal(r: int, ch: int, y_bot: int, arch_h: int, half_span: int) -> None:
        """Carve symmetrical pointed arches centered on all 4 diagonal faces of the octagon."""
        limit = 2 * r - ch
        mid = limit / 2.0  # center coordinate along diagonal (|x| ~ mid, |z| ~ mid)
        for dy in range(arch_h):
            if dy < arch_h - half_span:
                w = half_span
            else:
                w = max(0, (arch_h - 1) - dy)
            y = y_bot + dy
            for sx in (-1, 1):
                for sz in (-1, 1):
                    for k in range(-w, w + 1):
                        # Move along the diagonal tangent (1, -1)
                        ax = int(round(mid)) + k
                        az = limit - ax
                        # Carve outer & 1-block inward thickness
                        for dr in (0, 1):
                            px = sx * (ax - dr)
                            pz = sz * (az - dr)
                            if abs(px) <= r and abs(pz) <= r:
                                b.set(px, y, pz, None)

    # ------------------------------------------------------------------
    # 1. Stepped Octagonal Plinth & 4 Cardinal Entry Staircases
    # ------------------------------------------------------------------
    plinth_h = cfg["plinth_h"]
    for y in range(plinth_h):
        place_oct_floor(cfg["r_plinth"], cfg["c_plinth"], y, "@wall" if y < plinth_h - 1 else "@floor")
    # Plinth edge balustrade (with gaps at the 4 cardinal staircases)
    _, p_perim = octagon_points(cfg["r_plinth"], cfg["c_plinth"])
    p_corners = set(octagon_corners(cfg["r_plinth"], cfg["c_plinth"]))
    stair_hw = max(2, (cfg["r1"] - cfg["c1"]) // 2)
    for x, z in p_perim:
        # Leave openings at the 4 cardinal stairs
        if (abs(x) <= stair_hw and abs(z) == cfg["r_plinth"]) or (abs(z) <= stair_hw and abs(x) == cfg["r_plinth"]):
            continue
        if (x, z) in p_corners:
            b.set(x, plinth_h, z, "@trim")
            b.place_slab(x, plinth_h + 1, z, "stone", top=False)
        else:
            b.set(x, plinth_h, z, "@balustrade")

    # 4 Grand Cardinal Entry Staircases leading up to plinth_h
    rp = cfg["r_plinth"]
    for step in range(plinth_h):
        y = step
        dist = rp + (plinth_h - step)
        for t in range(-stair_hw, stair_hw + 1):
            b.place_stair(t, y, dist, "stone_brick", "n")
            b.place_stair(t, y, -dist, "stone_brick", "s")
            b.place_stair(dist, y, t, "stone_brick", "w")
            b.place_stair(-dist, y, t, "stone_brick", "e")
            # Solid fill under stairs
            for fy in range(0, y):
                b.set(t, fy, dist, "@wall")
                b.set(t, fy, -dist, "@wall")
                b.set(dist, fy, t, "@wall")
                b.set(-dist, fy, t, "@wall")
        # Stair side cheek walls
        for sgn in (-1, 1):
            w = sgn * (stair_hw + 1)
            b.fill(w, 0, dist, w, y + 1, dist, "@frame")
            b.fill(w, 0, -dist, w, y + 1, -dist, "@frame")
            b.fill(dist, 0, w, dist, y + 1, w, "@frame")
            b.fill(-dist, 0, w, -dist, y + 1, w, "@frame")

    # ------------------------------------------------------------------
    # 2. FLOOR 1 — Solid Portal Base Drum + 8 Corner Buttresses
    # ------------------------------------------------------------------
    y1_bot = plinth_h
    y1_top = y1_bot + cfg["h1"] - 1
    r1, c1 = cfg["r1"], cfg["c1"]
    place_oct_floor(r1, c1, y1_bot - 1, "@floor")
    place_oct_ring(r1, c1, y1_bot, y1_top, "@wall")
    # Inner thickness so portals have deep reveals
    place_oct_ring(r1 - 1, max(1, c1 - 1), y1_bot, y1_top, "@dark")

    # 8 Prominent Corner Buttress Piers (protruding 1 block outward at corners)
    for cx, cz in octagon_corners(r1, c1):
        b.pillar(cx, cz, y1_bot, y1_top, "@frame", base="@trim", cap="@trim")
        # Outer stepped buttress foot
        ox = cx + (1 if cx > 0 else -1) if abs(cx) == r1 else cx
        oz = cz + (1 if cz > 0 else -1) if abs(cz) == r1 else cz
        b.pillar(ox, oz, y1_bot, y1_bot + cfg["h1"] // 2, "@frame", cap="@trim")

    # Grand pointed portals on 4 cardinal faces
    p_hw = max(2, (r1 - c1) // 2)
    carve_pointed_arch_cardinal(r1, y1_bot, min(cfg["h1"] - 2, p_hw * 2 + 2), p_hw, depth=2)
    # Recessed blind-arch niches on diagonal faces
    carve_pointed_arch_diagonal(r1, c1, y1_bot + 1, cfg["h1"] - 3, max(1, c1 // 4))

    # Floor 1 -> Floor 2 Corbeled Wrap-Around Balcony & Floor 2 Deck
    y2_bot = y1_top + 1
    place_oct_floor(r1, c1, y2_bot - 1, "@floor")
    place_balcony_cornice(cfg["r2"], cfg["c2"], r1 + 1, c1 + 1, y2_bot - 1)

    # ------------------------------------------------------------------
    # 3. FLOOR 2 — Open Arched Colonnade (Loggia) + Recessed Inner Core
    # ------------------------------------------------------------------
    r2, c2, h2 = cfg["r2"], cfg["c2"], cfg["h2"]
    y2_top = y2_bot + h2 - 1

    # Outer colonnade wall (light frame) — we carve tall pointed arches through it!
    place_oct_ring(r2, c2, y2_bot, y2_top, "@frame")
    # Recessed inner dark core (2 blocks inward -> real walkable shadowed gallery!)
    r2_in = max(3, r2 - 2)
    c2_in = max(2, c2 - 1)
    place_oct_ring(r2_in, c2_in, y2_bot, y2_top, "@dark")

    # Carve wide open pointed arches on all 8 faces of Floor 2 colonnade!
    a2_hw = max(2, (r2 - c2) - 1)
    carve_pointed_arch_cardinal(r2, y2_bot, h2 - 2, a2_hw, depth=1)
    carve_pointed_arch_diagonal(r2, c2, y2_bot, h2 - 2, max(1, (c2 // 2) - 1))

    # On Medium & Grand, add slender flanking colonnade columns inside the Floor 2 cardinal bays
    if scale in ("medium", "grand") and a2_hw >= 3:
        col_off = max(2, a2_hw - 1)
        for sgn in (-1, 1):
            t = sgn * col_off
            b.pillar(t, r2, y2_bot, y2_top - 2, "@frame", base="@trim")
            b.pillar(t, -r2, y2_bot, y2_top - 2, "@frame", base="@trim")
            b.pillar(r2, t, y2_bot, y2_top - 2, "@frame", base="@trim")
            b.pillar(-r2, t, y2_bot, y2_top - 2, "@frame", base="@trim")

    # Re-stamp solid corner piers on Floor 2 so the 8 corners stay strong & clean
    for cx, cz in octagon_corners(r2, c2):
        b.pillar(cx, cz, y2_bot, y2_top, "@frame", base="@trim", cap="@trim")

    # Carve doorways into the inner Floor 2 core on the 4 cardinal faces
    carve_pointed_arch_cardinal(r2_in, y2_bot, min(h2 - 3, 5), max(1, a2_hw // 2), depth=1)

    # Floor 2 -> Floor 3 Corbeled Wrap-Around Balcony & Floor 3 Deck
    y3_bot = y2_top + 1
    place_oct_floor(r2, c2, y3_bot - 1, "@floor")
    place_balcony_cornice(cfg["r3"], cfg["c3"], r2 + 1, c2 + 1, y3_bot - 1)

    # ------------------------------------------------------------------
    # 4. FLOOR 3 — Open-Air Pointed-Arch Lantern Gallery (Infusion Floor)
    # ------------------------------------------------------------------
    r3, c3, h3 = cfg["r3"], cfg["c3"], cfg["h3"]
    y3_top = y3_bot + h3 - 1
    place_oct_ring(r3, c3, y3_bot, y3_top, "@wall")

    # Open-air tall pointed arches on ALL 8 faces (so the sky & central beacon shine straight through!)
    a3_hw = max(1, (r3 - c3) - 1)
    carve_pointed_arch_cardinal(r3, y3_bot, h3 - 1, a3_hw, depth=1)
    carve_pointed_arch_diagonal(r3, c3, y3_bot, h3 - 1, max(1, (c3 // 2) - 1))

    # Re-stamp crisp pale corner piers on Floor 3
    for cx, cz in octagon_corners(r3, c3):
        b.pillar(cx, cz, y3_bot, y3_top, "@frame", base="@trim", cap="@trim")

    # Top cornice ring & parapet around open ritual terrace
    y_crown_base = y3_top + 1
    _, r3_perim = octagon_points(r3, c3)
    for x, z in r3_perim:
        b.set(x, y_crown_base, z, "@frame")
        b.set(x, y_crown_base + 1, z, "@balustrade")

    # ------------------------------------------------------------------
    # 5. CROWN — 8 Tall Corner Pillars + Concentric Floating Octagonal Rings
    # ------------------------------------------------------------------
    crown_h = cfg["crown_h"]
    for cx, cz in octagon_corners(r3, c3):
        b.pillar(cx, cz, y_crown_base, y_crown_base + crown_h, "@frame", base="@trim", cap="@trim")
        b.set(cx, y_crown_base + crown_h + 1, cz, "@balustrade")

    # Lower floating ring (hovering cleanly INSIDE the 8 corner pillars!)
    y_ring1 = y_crown_base + int(crown_h * 0.65)
    ro = cfg["ring_outer"]
    co = max(1, int(round(ro * 0.55)))
    _, ring1_perim = octagon_points(ro, co)
    for x, z in ring1_perim:
        b.set(x, y_ring1, z, "@frame")

    # Upper smaller floating ring (hovering cleanly above the pillars!)
    y_ring2 = y_crown_base + crown_h + 2
    ri = cfg["ring_inner"]
    ci = max(1, int(round(ri * 0.55)))
    _, ring2_perim = octagon_points(ri, ci)
    for x, z in ring2_perim:
        b.set(x, y_ring2, z, "@frame")

    # Subtle central altar pedestal & vertical beacon marker on Floor 3
    b.set(0, y3_bot, 0, "@trim")
    b.set(0, y3_bot + 1, 0, "@beacon")

    # Cameras scaled proportionally to tower size so full silhouette fits cleanly
    total_h = y_ring2 + 2
    dist = max(cfg["r_plinth"] * 3.1, total_h * 1.45)
    b.add_camera("hero_iso", pos=(dist * 0.72, total_h * 0.64, dist * 0.72), target=(0.0, total_h * 0.48, 0.0), fov=50)
    b.add_camera("eye_level", pos=(cfg["r_plinth"] * 1.6 + 12.0, plinth_h + 3.0, cfg["r_plinth"] * 1.5 + 10.0), target=(0.0, total_h * 0.46, 0.0), fov=62)
    b.add_camera("interior_f1", pos=(0.0, y1_bot + 2.6, r1 - 2.5), target=(0.0, y1_bot + 3.0, -r1 + 2.0), fov=78)
    return b


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", type=Path, default=REPO_ROOT / "out" / "f2_massing")
    args = ap.parse_args()
    args.out_dir.mkdir(parents=True, exist_ok=True)

    for scale in ("compact", "medium", "grand"):
        b = build_f2_massing(scale)
        sdir = args.out_dir / scale
        sdir.mkdir(parents=True, exist_ok=True)
        data = b.save_json(str(sdir / f"f2_{scale}.json"))
        b.export_schematic(str(sdir / f"f2_{scale}.schematic"))
        dims = data["dimensions"]
        print(
            f"{scale:8s}: {dims['width']}x{dims['height']}x{dims['length']} "
            f"| blocks={len(b.voxels):5d} | chunks={data['lint']['chunks_spanned']}"
        )


if __name__ == "__main__":
    main()
