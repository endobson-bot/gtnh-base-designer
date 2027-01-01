"""Castle fortifications: terrain-hugging curtain walls, towers, and gatehouses.

High-craft medieval & fantasy defensive architecture helpers:
  - build_curtain_wall: runs a thick masonry defensive wall along any 2D
    polyline/polygon, grounding it cleanly into a HeightField, with
    overhanging machicolations (corbeled gallery), crenellated battlements,
    arrow-slit merlons, wall-walk paving, and parapet lanterns.
  - build_watchtower: round or octagonal flanking defensive tower with
    battered plinth, arrow slits, overhanging corbeled parapet, and conical
    or domed roof spire.
  - build_bartizan: cantilevered corner turret corbeled outward from an upper
    wall corner (classic Scottish/Gothic castle silhouette!).
  - build_gatehouse: twin drum-tower grand gatehouse with pointed archway,
    raised iron-bar portcullis, murder-hole vault, heraldic banners, and
    crenellated bridge parapet.
"""

from __future__ import annotations

import math
from typing import List, Optional, Sequence, Tuple

from mc_blocks import REGISTRY
from mc_dsl import Build
from mc_terrain import HeightField


def _pick(preferred: str, fallback: str) -> str:
    return preferred if preferred in REGISTRY else fallback


# ---------------------------------------------------------------------------
# Terrain-Hugging Curtain Walls with Machicolations & Battlements
# ---------------------------------------------------------------------------

def build_curtain_wall(
    build: Build,
    waypoints: Sequence[Tuple[int, int]],
    *,
    hf: Optional[HeightField] = None,
    base_y: int = 0,
    wall_height: int = 9,
    thickness: int = 3,
    closed: bool = False,
    wall_block: str = "stone_brick",
    trim_block: str = "chiseled_stone_brick",
    accent_block: str = "deepslate_bricks",
    walkway_block: str = "stone_brick",
    parapet_block: str = "cobblestone_wall",
    lamp_block: str = "lantern",
    machicolations: bool = True,
    lamp_spacing: int = 8,
    skip_zones: Optional[Sequence[Tuple[int, int, float]]] = None,
) -> int:
    """Build a terrain-hugging curtain wall along 2D (x, z) waypoints.

    skip_zones: optional list of (cx, cz, radius) circles to leave open for
                gatehouses or intersecting watchtowers.
    """
    if len(waypoints) < 2:
        return 0

    pts = list(waypoints)
    if closed and pts[0] != pts[-1]:
        pts.append(pts[0])

    w_blk = _pick(wall_block, "stone_brick")
    t_blk = _pick(trim_block, "stone_brick")
    a_blk = _pick(accent_block, "stone_brick")
    wk_blk = _pick(walkway_block, "stone_brick")
    par_blk = _pick(parapet_block, "cobblestone_wall")
    lamp_blk = _pick(lamp_block, "glowstone")
    half_t = thickness // 2
    skips = skip_zones or []
    placed = 0

    def _in_skip(x: int, z: int) -> bool:
        for (sx, sz, sr) in skips:
            if math.hypot(x - sx, z - sz) <= sr:
                return True
        return False

    for seg_i in range(len(pts) - 1):
        x0, z0 = pts[seg_i]
        x1, z1 = pts[seg_i + 1]
        dx, dz = x1 - x0, z1 - z0
        dist = math.hypot(dx, dz)
        if dist < 1.0:
            continue
        fx, fz = dx / dist, dz / dist
        rx, rz = -fz, fx
        steps = max(1, int(math.ceil(dist * 1.5)))

        for s in range(steps + 1):
            t = s / steps
            cx = x0 + dx * t
            cz = z0 + dz * t
            ix, iz = int(round(cx)), int(round(cz))
            if _in_skip(ix, iz):
                continue

            ground_y = hf.at(ix, iz) if hf is not None else base_y
            # Gently step wall top with terrain
            top_y = ground_y + wall_height
            is_merlon = (s % 3 != 1)
            is_lamp = (s % lamp_spacing == 0)

            for lat in range(-half_t, half_t + 1):
                bx = int(round(cx + rx * lat))
                bz = int(round(cz + rz * lat))
                if _in_skip(bx, bz):
                    continue
                col_ground = hf.at(bx, bz) if hf is not None else base_y
                is_face = abs(lat) == half_t

                # Core masonry shaft grounded below soil
                for y in range(col_ground - 2, top_y):
                    if y == col_ground:
                        blk = a_blk
                    elif y == top_y - 1 and is_face:
                        blk = t_blk
                    else:
                        blk = w_blk
                    build.set(bx, y, bz, blk)
                    placed += 1

                # Wall-walk deck
                build.set(bx, top_y, bz, wk_blk)
                placed += 1

            # Overhanging machicolations + crenellated battlements on both outer faces
            out_lat = half_t + (1 if machicolations else 0)
            for side in (-1, 1):
                bx = int(round(cx + rx * side * out_lat))
                bz = int(round(cz + rz * side * out_lat))
                if _in_skip(bx, bz):
                    continue
                if machicolations:
                    # Corbel bracket every other step
                    if s % 2 == 0:
                        build.set(bx, top_y - 1, bz, a_blk)
                        placed += 1
                    build.set(bx, top_y, bz, t_blk)
                    placed += 1
                # Parapet wall + alternating merlons
                build.set(bx, top_y + 1, bz, w_blk)
                placed += 1
                if is_merlon:
                    build.set(bx, top_y + 2, bz, t_blk if is_lamp else par_blk)
                    placed += 1
                    if is_lamp and side == 1:
                        build.set(bx, top_y + 3, bz, lamp_blk)
                        placed += 1

    return placed


# ---------------------------------------------------------------------------
# Watchtowers & Corner Bartizans
# ---------------------------------------------------------------------------

def build_watchtower(
    build: Build,
    cx: int,
    cz: int,
    *,
    hf: Optional[HeightField] = None,
    base_y: int = 0,
    radius: float = 4.2,
    height: int = 16,
    wall_block: str = "stone_brick",
    trim_block: str = "chiseled_stone_brick",
    accent_block: str = "deepslate_bricks",
    roof_block: str = "deepslate_bricks",
    roof_height: int = 8,
    lamp_block: str = "lantern",
) -> int:
    """Build a round flanking castle watchtower with corbeled parapet & conical spire."""
    w_blk = _pick(wall_block, "stone_brick")
    t_blk = _pick(trim_block, "stone_brick")
    a_blk = _pick(accent_block, "deepslate_bricks")
    r_blk = _pick(roof_block, "deepslate_bricks")
    lamp_blk = _pick(lamp_block, "glowstone")
    ground_y = hf.at(cx, cz) if hf is not None else base_y
    top_y = ground_y + height
    r_max = int(math.ceil(radius)) + 2
    placed = 0

    for dx in range(-r_max, r_max + 1):
        for dz in range(-r_max, r_max + 1):
            dist = math.hypot(dx, dz)
            bx, bz = cx + dx, cz + dz
            col_g = hf.at(bx, bz) if hf is not None else base_y

            # Battered stone plinth at base
            if dist <= radius + 0.9:
                for y in range(col_g - 2, ground_y + 3):
                    if dist >= radius - 1.2 or y == ground_y + 2:
                        build.set(bx, y, bz, a_blk if y == ground_y + 2 else w_blk)
                        placed += 1

            # Main hollow cylindrical shaft
            if radius - 1.15 <= dist <= radius + 0.25:
                for y in range(ground_y + 3, top_y):
                    # Cardinal arrow-slit embrasures mid-shaft
                    is_slit = (
                        (dx == 0 or dz == 0)
                        and (y in (ground_y + 7, ground_y + 8, ground_y + 12, ground_y + 13))
                    )
                    if is_slit:
                        build.set(bx, y, bz, "iron_bars")
                    elif y == top_y - 1:
                        build.set(bx, y, bz, t_blk)
                    else:
                        build.set(bx, y, bz, w_blk)
                    placed += 1
            elif dist < radius - 1.15:
                # Interior floors
                for fy in (ground_y + 3, ground_y + 9, top_y - 1):
                    if fy < top_y:
                        build.set(bx, fy, bz, "spruce_planks")
                        placed += 1

            # Overhanging corbeled parapet ring at top_y
            if radius - 0.3 <= dist <= radius + 1.1:
                angle = math.atan2(dz, dx)
                if (int(round(angle * 4.0)) % 2 == 0) or dist <= radius + 0.3:
                    build.set(bx, top_y, bz, a_blk)
                    placed += 1
                build.set(bx, top_y + 1, bz, t_blk)
                placed += 1
                if dist >= radius + 0.25:
                    merlon = int(round((angle + math.pi) / (math.pi / 6.0))) % 2 == 0
                    if merlon:
                        build.set(bx, top_y + 2, bz, w_blk)
                        placed += 1

    # Conical spire roof + iron finial
    if roof_height > 0:
        for dy in range(roof_height + 1):
            frac = dy / max(1, roof_height)
            rr = (radius + 0.9) * math.pow(max(0.0, 1.0 - frac), 1.25)
            rm = int(math.ceil(rr)) + 1
            for dx in range(-rm, rm + 1):
                for dz in range(-rm, rm + 1):
                    d = math.hypot(dx, dz)
                    if abs(d - rr) <= 0.78 or (rr < 0.8 and d <= 0.6):
                        build.set(cx + dx, top_y + 2 + dy, cz + dz, t_blk if dy == 0 else r_blk)
                        placed += 1
        build.set(cx, top_y + 3 + roof_height, cz, lamp_blk)
        build.set(cx, top_y + 4 + roof_height, cz, "iron_bars")
        build.set(cx, top_y + 5 + roof_height, cz, "iron_bars")
        placed += 3

    return placed


def build_bartizan(
    build: Build,
    cx: int,
    corbel_y: int,
    cz: int,
    *,
    radius: float = 2.4,
    height: int = 6,
    wall_block: str = "stone_brick",
    trim_block: str = "chiseled_stone_brick",
    roof_block: str = "deepslate_bricks",
) -> int:
    """Build a cantilevered corner turret (bartizan) corbeled outward from an upper corner."""
    placed = 0
    # 3-step inverted cone corbel beneath the turret
    for dy in range(3):
        r = radius * (0.45 + 0.25 * dy)
        rm = int(math.ceil(r))
        for dx in range(-rm, rm + 1):
            for dz in range(-rm, rm + 1):
                if math.hypot(dx, dz) <= r:
                    build.set(cx + dx, corbel_y + dy, cz + dz, trim_block if dy == 2 else wall_block)
                    placed += 1

    # Turret body + pointed conical cap
    placed += build_watchtower(
        build,
        cx,
        cz,
        base_y=corbel_y + 1,
        radius=radius,
        height=height,
        wall_block=wall_block,
        trim_block=trim_block,
        roof_block=roof_block,
        roof_height=5,
    )
    return placed


# ---------------------------------------------------------------------------
# Twin-Tower Grand Gatehouse with Portcullis
# ---------------------------------------------------------------------------

def build_gatehouse(
    build: Build,
    cx: int,
    cz: int,
    *,
    axis: str = "z",
    hf: Optional[HeightField] = None,
    base_y: int = 0,
    gate_width: int = 5,
    gate_height: int = 7,
    tower_radius: float = 3.8,
    tower_height: int = 16,
    wall_block: str = "stone_brick",
    trim_block: str = "chiseled_stone_brick",
    accent_block: str = "deepslate_bricks",
    roof_block: str = "deepslate_bricks",
    banner_wool: str = "purple_wool",
    banner_trim: str = "yellow_wool",
) -> int:
    """Build a fortified twin-tower gatehouse with pointed archway & raised iron portcullis.

    axis="z": road passes through along Z (north/south); twin towers flank +/-X.
    axis="x": road passes through along X (east/west); twin towers flank +/-Z.
    """
    ground_y = hf.at(cx, cz) if hf is not None else base_y
    half_g = gate_width // 2
    tower_off = half_g + int(math.ceil(tower_radius))
    placed = 0

    # 1. Twin flanking drum towers
    for sign in (-1, 1):
        tx = cx + (sign * tower_off if axis == "z" else 0)
        tz = cz + (sign * tower_off if axis == "x" else 0)
        placed += build_watchtower(
            build,
            tx,
            tz,
            hf=hf,
            base_y=ground_y,
            radius=tower_radius,
            height=tower_height,
            wall_block=wall_block,
            trim_block=trim_block,
            accent_block=accent_block,
            roof_block=roof_block,
            roof_height=7,
        )

    # 2. Central gatehouse bridge, vaulted passage, and raised iron-bar portcullis
    bridge_top = ground_y + gate_height + 4
    depth = 3  # half-depth of passage
    b_wool = _pick(banner_wool, "red_wool")
    bt_wool = _pick(banner_trim, "yellow_wool")

    for along in range(-depth, depth + 1):
        for lat in range(-half_g - 1, half_g + 2):
            px = cx + (lat if axis == "z" else along)
            pz = cz + (along if axis == "z" else lat)

            # Paving floor through the gatehouse
            build.set(px, ground_y, pz, _pick("cobblestone", wall_block))
            placed += 1

            # Pointed arch profile across the gate width
            norm = abs(lat) / max(1.0, half_g + 0.5)
            arch_h = int(round(gate_height * (1.0 - 0.35 * (norm ** 1.6))))

            for y in range(ground_y + 1, bridge_top + 1):
                is_jamb = abs(lat) == half_g + 1
                if not is_jamb and y <= ground_y + arch_h:
                    # Raised portcullis teeth near top of opening at center depth
                    if along == 0 and y >= ground_y + arch_h - 1:
                        build.set(px, y, pz, "iron_bars")
                        placed += 1
                    else:
                        if build.get(px, y, pz) is not None:
                            build.clear(px, y, pz, px, y, pz)
                else:
                    blk = accent_block if (abs(along) == depth and y == ground_y + arch_h + 1) else (
                        trim_block if y in (bridge_top, ground_y + arch_h + 2) else wall_block
                    )
                    build.set(px, y, pz, blk)
                    placed += 1

            # Crenellated battlement along outer faces of the gatehouse bridge
            if abs(along) == depth:
                build.set(px, bridge_top + 1, pz, wall_block)
                placed += 1
                if lat % 2 == 0:
                    build.set(px, bridge_top + 2, pz, trim_block)
                    placed += 1
                # Central heraldic banner draping down front face
                if lat == 0 and along == depth:
                    for bi in range(1, 4):
                        bx2 = px + (0 if axis == "z" else 1)
                        bz2 = pz + (1 if axis == "z" else 0)
                        build.set(bx2, bridge_top - bi, bz2, bt_wool if bi in (1, 3) else b_wool)
                        placed += 1

    return placed
