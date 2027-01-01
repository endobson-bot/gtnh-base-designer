"""Procedural interior furnishing and exterior architectural greebling engine.

Focuses on high-impact visual detailing for Minecraft 1.7.10 / GTNH builds:
  - RoomBox abstraction with automatic doorway detection so furniture never
    blocks entrances
  - Interior furnishers:
      * furnish_grand_hall (bordered carpet runners, tiered chandeliers,
        wall sconces, corner planters)
      * furnish_thaumcraft_study (runic altar centerpiece, framed bookshelf
        alcoves, study desks, astral chandelier)
      * furnish_machine_bay (glass-covered underfloor conduits, overhead
        industrial gantry crane, control consoles, catwalks)
  - Exterior architectural greeblers:
      * add_flying_buttresses (detached pier + pinnacle + leaping flyer arch)
      * add_dormer_window (gabled roof dormer with framed stained glass)
      * add_chimney (tapered corbeled chimney + drifting smoke wisps)
      * add_wall_lanterns (cantilevered hanging street/wall lanterns)
      * add_banner_flags (billowing swallowtail tapestries)
      * add_gothic_finial (ornate roof pinnacle / spirelet)
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Iterable, List, Optional, Sequence, Set, Tuple

from mc_blocks import REGISTRY
from mc_dsl import Build


def _pick(preferred: str, fallback: str) -> str:
    return preferred if preferred in REGISTRY else fallback


# ---------------------------------------------------------------------------
# RoomBox & Doorway Detection
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RoomBox:
    """Interior air cavity of a room.

    (x0..x1, z0..z1) are the walkable interior air coordinates (walls lie at
    x0-1, x1+1, z0-1, z1+1). y0 is the lowest air Y (floor is at y0-1), and
    y1 is the highest air Y (ceiling is at y1+1).
    """
    x0: int
    y0: int
    z0: int
    x1: int
    y1: int
    z1: int

    @property
    def width_x(self) -> int:
        return self.x1 - self.x0 + 1

    @property
    def width_z(self) -> int:
        return self.z1 - self.z0 + 1

    @property
    def height(self) -> int:
        return self.y1 - self.y0 + 1

    @property
    def center_x(self) -> int:
        return (self.x0 + self.x1) // 2

    @property
    def center_z(self) -> int:
        return (self.z0 + self.z1) // 2


def detect_doorways(build: Build, room: RoomBox) -> Set[Tuple[int, int]]:
    """Return interior (x, z) cells adjacent to an open 2-block-tall doorway in a wall."""
    door_cells: Set[Tuple[int, int]] = set()
    # West & East walls
    for z in range(room.z0, room.z1 + 1):
        if build.get(room.x0 - 1, room.y0, z) is None and build.get(room.x0 - 1, room.y0 + 1, z) is None:
            for dz in (-1, 0, 1):
                door_cells.add((room.x0, z + dz))
                door_cells.add((room.x0 + 1, z + dz))
        if build.get(room.x1 + 1, room.y0, z) is None and build.get(room.x1 + 1, room.y0 + 1, z) is None:
            for dz in (-1, 0, 1):
                door_cells.add((room.x1, z + dz))
                door_cells.add((room.x1 - 1, z + dz))
    # North & South walls
    for x in range(room.x0, room.x1 + 1):
        if build.get(x, room.y0, room.z0 - 1) is None and build.get(x, room.y0 + 1, room.z0 - 1) is None:
            for dx in (-1, 0, 1):
                door_cells.add((x + dx, room.z0))
                door_cells.add((x + dx, room.z0 + 1))
        if build.get(x, room.y0, room.z1 + 1) is None and build.get(x, room.y0 + 1, room.z1 + 1) is None:
            for dx in (-1, 0, 1):
                door_cells.add((x + dx, room.z1))
                door_cells.add((x + dx, room.z1 - 1))
    return door_cells


# ---------------------------------------------------------------------------
# Interior Furnishers
# ---------------------------------------------------------------------------

def add_chandelier(
    build: Build,
    cx: int,
    ceiling_y: int,
    cz: int,
    radius: int = 2,
    drop: int = 3,
    chain_block: str = "chain",
    ring_block: str = "oak_fence",
    lamp_block: str = "lantern_hanging",
    top_lamp: str = "lantern",
) -> int:
    """Hang a multi-arm wrought-iron / chain chandelier from ceiling_y."""
    chain_blk = _pick(chain_block, "iron_bars")
    ring_blk = _pick(ring_block, "iron_bars")
    hang_blk = _pick(lamp_block, "glowstone")
    up_blk = _pick(top_lamp, "glowstone")
    placed = 0

    hub_y = ceiling_y - drop
    # Central suspension chain
    for y in range(hub_y, ceiling_y + 1):
        build.set(cx, y, cz, chain_blk)
        placed += 1

    # Central glowing core
    build.set(cx, hub_y - 1, cz, hang_blk)
    placed += 1

    if radius <= 1:
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            build.set(cx + dx, hub_y, cz + dz, ring_blk)
            build.set(cx + dx, hub_y + 1, cz + dz, up_blk)
            placed += 2
        return placed

    # Multi-arm wheel chandelier
    for dx in range(-radius, radius + 1):
        for dz in range(-radius, radius + 1):
            dist = math.hypot(dx, dz)
            if abs(dist - radius) <= 0.55:
                build.set(cx + dx, hub_y, cz + dz, ring_blk)
                placed += 1
            elif (dx == 0 or dz == 0) and abs(dx) + abs(dz) < radius:
                build.set(cx + dx, hub_y, cz + dz, ring_blk)
                placed += 1

    # Cardinal & diagonal candles / hanging lanterns
    arm_pts = [
        (radius, 0), (-radius, 0), (0, radius), (0, -radius),
    ]
    if radius >= 3:
        d = max(2, int(round(radius * 0.707)))
        arm_pts.extend([(d, d), (-d, d), (d, -d), (-d, -d)])
    for dx, dz in arm_pts:
        build.set(cx + dx, hub_y + 1, cz + dz, up_blk)
        build.set(cx + dx, hub_y - 1, cz + dz, hang_blk)
        placed += 2

    return placed


def furnish_grand_hall(
    build: Build,
    room: RoomBox,
    carpet_color: str = "red",
    border_color: str = "yellow",
    wood_base: str = "dark_oak",
    chandelier: bool = True,
    wall_sconces: bool = True,
    planters: bool = True,
) -> int:
    """Furnish a grand hall with bordered carpet runner, chandelier, sconces, and planters."""
    placed = 0
    door_cells = detect_doorways(build, room)
    carpet_main = _pick(f"{carpet_color}_carpet", "red_carpet")
    carpet_edge = _pick(f"{border_color}_carpet", "yellow_carpet")
    log_blk = _pick(f"{wood_base}_log", "dark_oak_log")
    leaf_blk = _pick(f"{wood_base}_leaves", "oak_leaves")
    sconce_base = _pick("cobblestone_wall", "oak_fence")
    lamp_blk = _pick("lantern", "glowstone")

    # 1. Bordered carpet runner along the longer axis
    long_x = room.width_x >= room.width_z
    margin_long = 1
    if long_x and room.width_z >= 5:
        cz = room.center_z
        half_r = max(1, min(2, (room.width_z - 3) // 2))
        for x in range(room.x0 + margin_long, room.x1 - margin_long + 1):
            for z in range(cz - half_r, cz + half_r + 1):
                is_border = (
                    z in (cz - half_r, cz + half_r)
                    or x in (room.x0 + margin_long, room.x1 - margin_long)
                )
                build.set(x, room.y0, z, carpet_edge if is_border else carpet_main)
                placed += 1
    elif room.width_x >= 5:
        cx = room.center_x
        half_r = max(1, min(2, (room.width_x - 3) // 2))
        for z in range(room.z0 + margin_long, room.z1 - margin_long + 1):
            for x in range(cx - half_r, cx + half_r + 1):
                is_border = (
                    x in (cx - half_r, cx + half_r)
                    or z in (room.z0 + margin_long, room.z1 - margin_long)
                )
                build.set(x, room.y0, z, carpet_edge if is_border else carpet_main)
                placed += 1

    # 2. Corner decorative planters
    if planters and room.width_x >= 5 and room.width_z >= 5 and room.height >= 4:
        for (px, pz) in (
            (room.x0, room.z0),
            (room.x1, room.z0),
            (room.x0, room.z1),
            (room.x1, room.z1),
        ):
            if (px, pz) in door_cells:
                continue
            build.set(px, room.y0, pz, log_blk)
            build.set(px, room.y0 + 1, pz, leaf_blk)
            build.set(px, room.y0 + 2, pz, leaf_blk)
            placed += 3

    # 3. Wall sconces along solid wall bays
    if wall_sconces and room.height >= 4:
        sy = min(room.y0 + 2, room.y1 - 1)
        for x in range(room.x0 + 2, room.x1 - 1, 4):
            for z, wz in ((room.z0, room.z0 - 1), (room.z1, room.z1 + 1)):
                if (x, z) not in door_cells and build.get(x, sy, wz) is not None:
                    build.set(x, sy, z, sconce_base)
                    build.set(x, sy + 1, z, lamp_blk)
                    placed += 2
        for z in range(room.z0 + 2, room.z1 - 1, 4):
            for x, wx in ((room.x0, room.x0 - 1), (room.x1, room.x1 + 1)):
                if (x, z) not in door_cells and build.get(wx, sy, z) is not None:
                    build.set(x, sy, z, sconce_base)
                    build.set(x, sy + 1, z, lamp_blk)
                    placed += 2

    # 4. Suspended central chandelier(s)
    if chandelier and room.height >= 6:
        rad = 2 if min(room.width_x, room.width_z) >= 9 else 1
        drop = min(3, max(2, room.height // 3))
        if max(room.width_x, room.width_z) >= 16:
            # Twin chandeliers for long halls
            if long_x:
                q1 = room.x0 + room.width_x // 3
                q2 = room.x0 + (2 * room.width_x) // 3
                placed += add_chandelier(build, q1, room.y1, room.center_z, radius=rad, drop=drop)
                placed += add_chandelier(build, q2, room.y1, room.center_z, radius=rad, drop=drop)
            else:
                q1 = room.z0 + room.width_z // 3
                q2 = room.z0 + (2 * room.width_z) // 3
                placed += add_chandelier(build, room.center_x, room.y1, q1, radius=rad, drop=drop)
                placed += add_chandelier(build, room.center_x, room.y1, q2, radius=rad, drop=drop)
        else:
            placed += add_chandelier(build, room.center_x, room.y1, room.center_z, radius=rad, drop=drop)

    return placed


def furnish_thaumcraft_study(
    build: Build,
    room: RoomBox,
    stone_block: str = "chisel_arcane",
    rune_block: str = "chisel_arcane_rune",
    wood_base: str = "spruce",
    carpet_color: str = "purple",
    glow_block: str = "color_glowstone_purple",
) -> int:
    """Furnish an arcane Thaumcraft study with runic pedestal, bookshelf alcoves, and astral lights."""
    placed = 0
    door_cells = detect_doorways(build, room)
    arcane_blk = _pick(stone_block, "stone_brick")
    rune_blk = _pick(rune_block, "chiseled_stone_brick")
    glow_blk = _pick(glow_block, "glowstone")
    carpet_blk = _pick(f"{carpet_color}_carpet", "purple_carpet")
    pillar_blk = _pick(f"{wood_base}_log", "spruce_log")
    slab_top = _pick(f"{wood_base}_slab_top", "spruce_slab_top")
    soul_hang = _pick("soul_lantern_hanging", "lantern_hanging")
    if soul_hang not in REGISTRY:
        soul_hang = "glowstone"

    cx, cz = room.center_x, room.center_z

    # 1. Central runic floor inlay & arcane pedestal
    for dx in range(-2, 3):
        for dz in range(-2, 3):
            x, z = cx + dx, cz + dz
            if room.x0 <= x <= room.x1 and room.z0 <= z <= room.z1:
                dist = max(abs(dx), abs(dz))
                if dist == 2:
                    build.set(x, room.y0 - 1, z, rune_blk if (dx == 0 or dz == 0) else arcane_blk)
                    placed += 1
                elif dist == 1:
                    build.set(x, room.y0, z, carpet_blk)
                    placed += 1
    build.set(cx, room.y0, cz, rune_blk)
    build.set(cx, room.y0 + 1, cz, glow_blk)
    placed += 2

    # 2. Framed bookshelf alcoves along North/South/East/West walls (skipping doors)
    shelf_h = min(3, max(2, room.height - 2))
    # North & South walls
    for z, wall_z in ((room.z0, room.z0 - 1), (room.z1, room.z1 + 1)):
        for x in range(room.x0 + 1, room.x1):
            if (x, z) in door_cells or build.get(x, room.y0, wall_z) is None:
                continue
            is_frame = ((x - room.x0) % 4 == 0)
            for dy in range(shelf_h):
                build.set(x, room.y0 + dy, z, pillar_blk if is_frame else "bookshelf")
                placed += 1
            if room.y0 + shelf_h <= room.y1:
                build.set(x, room.y0 + shelf_h, z, slab_top)
                placed += 1

    # 3. Astral hanging chandelier
    if room.height >= 6:
        placed += add_chandelier(
            build,
            cx,
            room.y1,
            cz,
            radius=2 if min(room.width_x, room.width_z) >= 9 else 1,
            drop=min(3, room.height // 3),
            chain_block="chain",
            ring_block="nether_brick_fence",
            lamp_block=soul_hang,
            top_lamp=_pick("soul_lantern", "lantern"),
        )

    return placed


def furnish_machine_bay(
    build: Build,
    room: RoomBox,
    trench_glow: str = "chisel_glowstone_neon",
    trench_glass: str = "gray_stained_glass",
    beam_block: str = "chisel_tyrian_dark",
    trolley_block: str = "chisel_nether_brass",
    console_block: str = "chisel_futura_screen",
    console_base: str = "chisel_lab_panel",
    gantry: bool = True,
) -> int:
    """Furnish an industrial GTNH machine bay with floor cable trenches, gantry crane, and consoles."""
    placed = 0
    door_cells = detect_doorways(build, room)
    glow_blk = _pick(trench_glow, "glowstone")
    glass_blk = _pick(trench_glass, "glass")
    beam_blk = _pick(beam_block, "iron_block")
    trolley_blk = _pick(trolley_block, "gold_block")
    screen_blk = _pick(console_block, "redstone_lamp")
    base_blk = _pick(console_base, "iron_block")
    chain_blk = _pick("chain", "iron_bars")

    # 1. Underfloor glass-topped conduit trenches along centerlines
    cx, cz = room.center_x, room.center_z
    for x in range(room.x0, room.x1 + 1):
        build.set(x, room.y0 - 2, cz, glow_blk if x % 3 == 0 else beam_blk)
        build.set(x, room.y0 - 1, cz, glass_blk)
        placed += 2
    for z in range(room.z0, room.z1 + 1):
        build.set(cx, room.y0 - 2, z, glow_blk if z % 3 == 0 else beam_blk)
        build.set(cx, room.y0 - 1, z, glass_blk)
        placed += 2

    # 2. Wall-mounted control consoles along one wall (away from doors)
    z_console = room.z0
    for x in range(room.x0 + 2, room.x1 - 1):
        if (x, z_console) in door_cells:
            continue
        if (x - room.x0) % 5 in (1, 2, 3):
            build.set(x, room.y0, z_console, base_blk)
            build.set(x, room.y0 + 1, z_console, screen_blk)
            placed += 2

    # 3. Overhead industrial gantry crane
    if gantry and room.height >= 6:
        rail_y = room.y1 - 1
        # Longitudinal rails along North & South walls
        for x in range(room.x0, room.x1 + 1):
            build.set(x, rail_y, room.z0, beam_blk)
            build.set(x, rail_y, room.z1, beam_blk)
            placed += 2
        # Cross bridge girder at center X
        for z in range(room.z0, room.z1 + 1):
            build.set(cx, rail_y, z, trolley_blk)
            placed += 1
        # Hoist trolley & chain hook
        build.set(cx, rail_y - 1, cz, beam_blk)
        build.set(cx, rail_y - 2, cz, chain_blk)
        build.set(cx, rail_y - 3, cz, "iron_bars")
        placed += 3

    return placed


# ---------------------------------------------------------------------------
# Exterior Architectural Greeblers
# ---------------------------------------------------------------------------

def add_flying_buttresses(
    build: Build,
    wall_coord: int,
    positions: Sequence[int],
    base_y: int,
    top_y: int,
    axis: str = "x",
    outward_sign: int = 1,
    reach: int = 4,
    stone_block: str = "stone_brick",
    trim_block: str = "chiseled_stone_brick",
    stair_base: str = "stone_brick",
    pinnacle: bool = True,
    hf=None,
) -> int:
    """Attach Gothic flying buttresses (detached pier + pinnacle + leaping flyer arch).

    axis="x": wall lies at x = wall_coord; buttresses project along +/-X at each z in positions.
    axis="z": wall lies at z = wall_coord; buttresses project along +/-Z at each x in positions.
    If `hf` (HeightField) is supplied, outer piers automatically extend down into the terrain.
    """
    placed = 0
    pier_top = base_y + max(3, int((top_y - base_y) * 0.72))
    spring_y = base_y + max(2, int((top_y - base_y) * 0.50))
    wall_blk = _pick("cobblestone_wall", "stone_brick")
    lamp_blk = _pick("lantern", "glowstone")

    # Stair facing toward the main wall
    if axis == "x":
        inward_facing = "w" if outward_sign > 0 else "e"
    else:
        inward_facing = "n" if outward_sign > 0 else "s"
    has_stair = f"{stair_base}_stairs:{inward_facing}" in REGISTRY

    def _coord(offset: int, along: int) -> Tuple[int, int]:
        if axis == "x":
            return wall_coord + outward_sign * offset, along
        return along, wall_coord + outward_sign * offset

    def _set_pt(offset: int, y: int, along: int, blk: str) -> None:
        px, pz = _coord(offset, along)
        build.set(px, y, pz, blk)

    def _set_stair(offset: int, y: int, along: int, top: bool = False) -> None:
        px, pz = _coord(offset, along)
        build.place_stair(px, y, pz, stair_base, facing=inward_facing, upside_down=top)

    for pos in positions:
        # 1. Detached outer pier (grounded into terrain if hf is given)
        px0, pz0 = _coord(reach, pos)
        px1, pz1 = _coord(reach + 1, pos)
        pier_bot = min(base_y, hf.at(px0, pz0) - 2) if hf is not None else base_y
        foot_bot = min(base_y, hf.at(px1, pz1) - 2) if hf is not None else base_y
        for y in range(pier_bot, pier_top + 1):
            _set_pt(reach, y, pos, trim_block if y in (base_y, pier_top) else stone_block)
            placed += 1
        for y in range(foot_bot, base_y + 2):
            _set_pt(reach + 1, y, pos, stone_block)
            placed += 1
        if has_stair:
            _set_stair(reach + 1, base_y + 2, pos, top=False)
            placed += 1

        # 2. Crowning pinnacle spire on top of the outer pier
        if pinnacle:
            _set_pt(reach, pier_top + 1, pos, trim_block)
            _set_pt(reach, pier_top + 2, pos, wall_blk)
            _set_pt(reach, pier_top + 3, pos, wall_blk)
            _set_pt(reach, pier_top + 4, pos, lamp_blk)
            placed += 4

        # 3. Leaping flyer arch from pier (offset=reach-1) to main wall (offset=1)
        for step in range(1, reach):
            # t=0 at main wall (high), t=1 at outer pier (lower)
            t = (step - 1) / max(1, reach - 1)
            arch_y = int(round(top_y - (top_y - spring_y) * math.pow(t, 1.35)))
            _set_pt(step, arch_y, pos, stone_block)
            placed += 1
            if has_stair:
                _set_stair(step, arch_y + 1, pos, top=False)
                _set_stair(step, arch_y - 1, pos, top=True)
                placed += 2

    return placed


def add_dormer_window(
    build: Build,
    x: int,
    y: int,
    z: int,
    facing: str = "s",
    width: int = 5,
    height: int = 5,
    wall_block: str = "stone_brick",
    trim_block: str = "chiseled_stone_brick",
    roof_stair: str = "spruce",
    glass_block: str = "light_blue_stained_glass_pane",
    depth: int = 3,
) -> int:
    """Project a gabled dormer window out of a sloped roof.

    (x, y, z) is the bottom-center of the dormer's front face.
    facing: 'n' (-Z), 's' (+Z), 'e' (+X), 'w' (-X).
    """
    dirs = {
        "n": (0, -1, 1, 0, "e", "w"),
        "s": (0, 1, 1, 0, "e", "w"),
        "e": (1, 0, 0, 1, "s", "n"),
        "w": (-1, 0, 0, 1, "s", "n"),
    }
    fx, fz, rx, rz, right_f, left_f = dirs[facing]
    half_w = width // 2
    glass_blk = _pick(glass_block, "glass_pane")
    slab_blk = _pick(f"{roof_stair}_slab", "spruce_slab")
    has_r = f"{roof_stair}_stairs:{right_f}" in REGISTRY
    has_l = f"{roof_stair}_stairs:{left_f}" in REGISTRY
    placed = 0

    for d in range(0, depth + 1):
        # Back toward the roof: -d along forward vector
        bx0 = x - fx * d
        bz0 = z - fz * d
        for w in range(-half_w, half_w + 1):
            px = bx0 + rx * w
            pz = bz0 + rz * w
            is_side = abs(w) == half_w
            for h in range(0, height):
                py = y + h
                if d == 0:
                    # Front face: frame + stained glass + sill
                    if h == 0:
                        build.set(px, py, pz, trim_block)
                    elif is_side or h == height - 1:
                        build.set(px, py, pz, wall_block)
                    else:
                        build.set(px, py, pz, glass_blk)
                    placed += 1
                else:
                    # Side cheeks and clear interior
                    if is_side:
                        build.set(px, py, pz, wall_block)
                        placed += 1
                    elif h == 0:
                        build.set(px, py, pz, wall_block)
                        placed += 1
                    else:
                        if build.get(px, py, pz) is not None:
                            build.clear(px, py, pz, px, py, pz)

        # Pitched gable roof cap over the dormer
        for step in range(half_w + 2):
            ry = y + height - 1 + step
            if step <= half_w:
                for sign, st_f, has_st in ((1, left_f, has_l), (-1, right_f, has_r)):
                    lat = sign * (half_w + 1 - step)
                    px = bx0 + rx * lat
                    pz = bz0 + rz * lat
                    if has_st:
                        build.place_stair(px, ry, pz, roof_stair, facing=st_f)
                    else:
                        build.set(px, ry, pz, wall_block)
                    placed += 1
            else:
                build.set(bx0, ry, bz0, slab_blk)
                placed += 1

    return placed


def add_chimney(
    build: Build,
    x: int,
    y_base: int,
    z: int,
    height: int = 7,
    brick_block: str = "bricks",
    trim_block: str = "stone_brick",
    stair_base: str = "brick",
    smoke_wisps: bool = True,
) -> int:
    """Build a tapered masonry chimney with corbeled crown and optional drifting smoke wisps."""
    placed = 0
    # 2x2 lower shaft -> 1x1 upper stack
    split = max(2, height // 2)
    for dy in range(split):
        for dx in (0, 1):
            for dz in (0, 1):
                build.set(x + dx, y_base + dy, z + dz, brick_block)
                placed += 1

    for dy in range(split, height):
        build.set(x, y_base + dy, z, trim_block if dy == height - 1 else brick_block)
        placed += 1

    # Corbeled inverted-stair crown
    crown_y = y_base + height - 1
    for dx, dz, f in ((1, 0, "w"), (-1, 0, "e"), (0, 1, "n"), (0, -1, "s")):
        if f"{stair_base}_stairs:{f}_top" in REGISTRY:
            build.place_stair(x + dx, crown_y, z + dz, stair_base, facing=f, upside_down=True)
            placed += 1

    # Chimney pot
    pot_blk = _pick("cobblestone_wall", trim_block)
    build.set(x, y_base + height, z, pot_blk)
    placed += 1

    # Gentle drifting smoke wisps
    if smoke_wisps:
        wisp_blk = _pick("light_gray_stained_glass", "white_stained_glass")
        for i, (ox, oy, oz) in enumerate(((0, 2, 0), (1, 3, 0), (1, 5, 1), (2, 6, 1))):
            build.set(x + ox, y_base + height + oy, z + oz, wisp_blk)
            placed += 1

    return placed


def add_wall_lanterns(
    build: Build,
    coords: Sequence[Tuple[int, int, int]],
    outward_dx: int,
    outward_dz: int,
    bracket_block: str = "oak_fence",
    lantern_block: str = "lantern_hanging",
) -> int:
    """Attach cantilevered hanging wall lanterns at each (x, y, z) wall point."""
    bracket = _pick(bracket_block, "iron_bars")
    lamp = _pick(lantern_block, "lantern")
    if lamp not in REGISTRY:
        lamp = "glowstone"
    placed = 0
    for (x, y, z) in coords:
        bx, bz = x + outward_dx, z + outward_dz
        build.set(bx, y, bz, bracket)
        build.set(bx, y - 1, bz, lamp)
        placed += 2
    return placed


def add_banner_flags(
    build: Build,
    anchors: Sequence[Tuple[int, int, int]],
    outward_dx: int,
    outward_dz: int,
    primary_wool: str = "purple_wool",
    trim_wool: str = "yellow_wool",
    length: int = 4,
    pole_block: str = "oak_fence",
) -> int:
    """Hang medieval tapestry banners projecting from wall anchor points."""
    p_wool = _pick(primary_wool, "red_wool")
    t_wool = _pick(trim_wool, "yellow_wool")
    pole = _pick(pole_block, "iron_bars")
    placed = 0
    for (x, y, z) in anchors:
        px, pz = x + outward_dx, z + outward_dz
        build.set(px, y, pz, pole)
        placed += 1
        for i in range(1, length + 1):
            blk = t_wool if (i == 1 or i == length) else p_wool
            build.set(px, y - i, pz, blk)
            placed += 1
    return placed


def add_gothic_finial(
    build: Build,
    x: int,
    y: int,
    z: int,
    height: int = 4,
    base_block: str = "chiseled_stone_brick",
    shaft_block: str = "cobblestone_wall",
    tip_block: str = "iron_bars",
    glow_block: str = "lantern",
) -> int:
    """Place an ornate rooftop finial / spirelet."""
    shaft = _pick(shaft_block, "oak_fence")
    tip = _pick(tip_block, "iron_bars")
    glow = _pick(glow_block, "glowstone")
    build.set(x, y, z, base_block)
    placed = 1
    for dy in range(1, max(2, height - 1)):
        build.set(x, y + dy, z, shaft)
        placed += 1
    if height >= 3:
        build.set(x, y + height - 1, z, glow)
        build.set(x, y + height, z, tip)
        placed += 2
    return placed
