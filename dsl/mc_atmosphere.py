"""Atmospheric VFX, stained-glass god-rays, arcane rings, and hearth props.

Adds dramatic visual storytelling and luminous magic/mood to interiors & skies:
  - add_god_rays: projects slanted translucent stained-glass light shafts
    diagonally from high windows down onto interior floors.
  - add_orbiting_rune_ring: tilted glowing arcane/sci-fi ring of runes and
    stained glass orbiting a spire, monument, or ritual core.
  - add_levitating_obelisk: floating fractured crystal/obsidian monolith
    hovering above a glowing pedestal with trailing energy shards.
  - add_energy_beam: luminous multi-layered conduit arc (straight or parabolic)
    linking two 3D points (e.g. spire-to-spire arcane power beam).
  - add_sky_lantern_trail: gently ascending ribbon of warm floating lanterns
    leading the eye toward a landmark or citadel entrance.
  - add_brazier: ornate iron-and-stone courtyard fire brazier with glowing
    ember core and flame/smoke glass wisps.
  - add_grand_hearth: recessed roaring fireplace with carved stone mantel,
    glowing ember bed, iron grate, and chimney breast.
"""

from __future__ import annotations

import math
from typing import Optional, Sequence, Tuple

from mc_blocks import REGISTRY
from mc_dsl import Build


def _pick(preferred: str, fallback: str) -> str:
    return preferred if preferred in REGISTRY else fallback


# ---------------------------------------------------------------------------
# Stained-Glass Volumetric God-Rays
# ---------------------------------------------------------------------------

def add_god_rays(
    build: Build,
    window_points: Sequence[Tuple[int, int, int]],
    *,
    ray_dir: Tuple[float, float, float] = (0.55, -0.75, 0.35),
    length: int = 10,
    glass_block: str = "yellow_stained_glass",
    accent_glass: str = "white_stained_glass",
    stop_on_solid: bool = True,
) -> int:
    """Project slanted translucent stained-glass light shafts through interior windows."""
    g_main = _pick(glass_block, "yellow_stained_glass")
    g_acc = _pick(accent_glass, "white_stained_glass")
    rl = math.hypot(*ray_dir)
    if rl < 1e-6:
        return 0
    dx, dy, dz = ray_dir[0] / rl, ray_dir[1] / rl, ray_dir[2] / rl
    placed = 0

    for (wx, wy, wz) in window_points:
        for step in range(1, length + 1):
            px = int(round(wx + dx * step))
            py = int(round(wy + dy * step))
            pz = int(round(wz + dz * step))
            existing = build.voxels.get((px, py, pz))
            if existing is not None:
                if stop_on_solid and "glass" not in existing:
                    break
                continue
            build.set(px, py, pz, g_acc if (step % 4 == 0) else g_main)
            placed += 1

    return placed


# ---------------------------------------------------------------------------
# Arcane & Sci-Fi Magical VFX
# ---------------------------------------------------------------------------

def add_orbiting_rune_ring(
    build: Build,
    cx: int,
    cy: int,
    cz: int,
    *,
    radius: float = 8.0,
    tilt_x_deg: float = 18.0,
    tilt_z_deg: float = -12.0,
    ring_block: str = "purple_stained_glass",
    rune_block: str = "chisel_voidstone_runic_purple",
    glow_block: str = "color_glowstone_purple",
    node_count: int = 8,
) -> int:
    """Place a tilted luminous rune & glass ring orbiting a spire or sanctum."""
    r_blk = _pick(ring_block, "purple_stained_glass")
    rn_blk = _pick(rune_block, "chiseled_stone_brick")
    gl_blk = _pick(glow_block, "glowstone")
    tx = math.radians(tilt_x_deg)
    tz = math.radians(tilt_z_deg)
    cx_t, sx_t = math.cos(tx), math.sin(tx)
    cz_t, sz_t = math.cos(tz), math.sin(tz)

    steps = max(24, int(math.ceil(2.0 * math.pi * radius * 2.2)))
    node_step = max(1, steps // max(1, node_count))
    placed = 0

    for i in range(steps):
        ang = (2.0 * math.pi * i) / steps
        # Circle in XZ plane
        x0 = radius * math.cos(ang)
        y0 = 0.0
        z0 = radius * math.sin(ang)
        # Tilt around X then Z
        y1 = y0 * cx_t - z0 * sx_t
        z1 = y0 * sx_t + z0 * cx_t
        x2 = x0 * cz_t - y1 * sz_t
        y2 = x0 * sz_t + y1 * cz_t

        px, py, pz = int(round(cx + x2)), int(round(cy + y2)), int(round(cz + z1))
        if i % node_step == 0:
            build.set(px, py, pz, gl_blk)
            build.set(px, py + 1, pz, rn_blk)
            placed += 2
        else:
            build.set(px, py, pz, r_blk)
            placed += 1

    return placed


def add_levitating_obelisk(
    build: Build,
    cx: int,
    base_y: int,
    cz: int,
    *,
    hover_gap: int = 3,
    height: int = 9,
    core_block: str = "chisel_voidstone_brick",
    rune_block: str = "chisel_voidstone_runic_cyan",
    glow_block: str = "botania_sea_lamp",
    aura_glass: str = "cyan_stained_glass",
) -> int:
    """Place a floating fractured crystal/voidstone obelisk hovering over a glowing altar."""
    core = _pick(core_block, "obsidian")
    rune = _pick(rune_block, "chiseled_stone_brick")
    glow = _pick(glow_block, "glowstone")
    aura = _pick(aura_glass, "light_blue_stained_glass")
    placed = 0

    # Grounded pedestal base
    for dx in (-1, 0, 1):
        for dz in (-1, 0, 1):
            build.set(cx + dx, base_y, cz + dz, rune if (dx == 0 or dz == 0) else core)
            placed += 1
    build.set(cx, base_y + 1, cz, glow)
    placed += 1

    # Rising energy wisp between pedestal and obelisk
    for gy in range(2, hover_gap + 1):
        build.set(cx, base_y + gy, cz, aura)
        placed += 1

    # Tapered floating obelisk body (diamond cross-section in middle, pointed ends)
    y_start = base_y + hover_gap + 1
    mid = height // 2
    for dy in range(height):
        y = y_start + dy
        dist_mid = abs(dy - mid) / max(1.0, mid)
        r = 1 if dist_mid < 0.65 else 0
        for dx in range(-r, r + 1):
            for dz in range(-r, r + 1):
                if abs(dx) + abs(dz) <= r:
                    if dx == 0 and dz == 0 and dy in (mid - 1, mid, mid + 1):
                        blk = glow
                    elif dy == mid:
                        blk = rune
                    else:
                        blk = core
                    build.set(cx + dx, y, cz + dz, blk)
                    placed += 1

    # Orbiting mini floating shards
    for (ox, oy, oz) in ((2, mid - 1, 1), (-2, mid + 1, -1), (1, mid + 2, -2), (-1, mid - 2, 2)):
        build.set(cx + ox, y_start + oy, cz + oz, aura)
        placed += 1

    return placed


def add_energy_beam(
    build: Build,
    p0: Tuple[int, int, int],
    p1: Tuple[int, int, int],
    *,
    arc_height: float = 4.0,
    core_block: str = "botania_bifrost",
    sheath_block: str = "light_blue_stained_glass",
    thick: bool = False,
) -> int:
    """Connect two 3D points with a glowing arcane or sci-fi energy arc."""
    core = _pick(core_block, "botania_sea_lamp")
    if core not in REGISTRY:
        core = "glowstone"
    sheath = _pick(sheath_block, "cyan_stained_glass")

    dist = math.hypot(p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2])
    steps = max(4, int(math.ceil(dist * 2.0)))
    placed = 0

    for i in range(steps + 1):
        t = i / steps
        x = p0[0] + (p1[0] - p0[0]) * t
        z = p0[2] + (p1[2] - p0[2]) * t
        y = p0[1] + (p1[1] - p0[1]) * t + arc_height * 4.0 * t * (1.0 - t)
        ix, iy, iz = int(round(x)), int(round(y)), int(round(z))
        build.set(ix, iy, iz, core if i % 2 == 0 else sheath)
        placed += 1
        if thick and i % 3 == 0:
            build.set(ix, iy + 1, iz, sheath)
            placed += 1

    return placed


def add_sky_lantern_trail(
    build: Build,
    p0: Tuple[int, int, int],
    p1: Tuple[int, int, int],
    *,
    count: int = 8,
    sway: float = 2.0,
    lantern_block: str = "lantern",
    glow_halo: str = "yellow_stained_glass",
) -> int:
    """Float a graceful ascending ribbon of glowing sky lanterns between two 3D points."""
    lamp = _pick(lantern_block, "glowstone")
    halo = _pick(glow_halo, "yellow_stained_glass")
    placed = 0

    for i in range(max(1, count)):
        t = i / max(1, count - 1)
        x = p0[0] + (p1[0] - p0[0]) * t + math.sin(t * math.pi * 2.5) * sway
        y = p0[1] + (p1[1] - p0[1]) * t + math.sin(t * math.pi) * 2.0
        z = p0[2] + (p1[2] - p0[2]) * t + math.cos(t * math.pi * 2.0) * sway * 0.6
        ix, iy, iz = int(round(x)), int(round(y)), int(round(z))
        build.set(ix, iy, iz, lamp)
        if i % 2 == 0:
            build.set(ix, iy + 1, iz, halo)
            placed += 1
        placed += 1

    return placed


# ---------------------------------------------------------------------------
# Dramatic Fire, Courtyard Braziers & Grand Hearths
# ---------------------------------------------------------------------------

def add_brazier(
    build: Build,
    cx: int,
    base_y: int,
    cz: int,
    *,
    pedestal_block: str = "deepslate_bricks",
    trim_block: str = "chisel_nether_brass",
    ember_block: str = "color_glowstone_orange",
    flame_glass: str = "orange_stained_glass",
) -> int:
    """Place an ornate courtyard fire brazier with glowing embers and flame wisps."""
    ped = _pick(pedestal_block, "stone_brick")
    trim = _pick(trim_block, "chiseled_stone_brick")
    ember = _pick(ember_block, "glowstone")
    flame = _pick(flame_glass, "orange_stained_glass")
    placed = 0

    build.set(cx, base_y, cz, ped)
    build.set(cx, base_y + 1, cz, trim)
    build.set(cx, base_y + 2, cz, ember)
    build.set(cx, base_y + 3, cz, flame)
    placed += 4
    for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        build.set(cx + dx, base_y + 1, cz + dz, "iron_bars")
        build.set(cx + dx, base_y + 2, cz + dz, "iron_bars")
        placed += 2
    return placed


def add_grand_hearth(
    build: Build,
    cx: int,
    floor_y: int,
    cz: int,
    *,
    facing: str = "s",
    stone_block: str = "stone_brick",
    trim_block: str = "chiseled_stone_brick",
    ember_block: str = "color_glowstone_orange",
    flame_glass: str = "orange_stained_glass",
) -> int:
    """Build a grand recessed stone fireplace with mantel, iron grate, and roaring embers."""
    dirs = {
        "s": (0, 1, 1, 0),
        "n": (0, -1, 1, 0),
        "e": (1, 0, 0, 1),
        "w": (-1, 0, 0, 1),
    }
    fx, fz, rx, rz = dirs[facing]
    ember = _pick(ember_block, "glowstone")
    flame = _pick(flame_glass, "orange_stained_glass")
    placed = 0

    # Back wall & side cheeks (depth 0 = back, depth 1 = firebox, depth 2 = front mantel)
    for w in range(-2, 3):
        for h in range(0, 5):
            # Back wall
            bx, bz = cx + rx * w, cz + rz * w
            build.set(bx, floor_y + h, bz, stone_block)
            placed += 1
            # Firebox & surround (1 block forward)
            mx, mz = cx + fx + rx * w, cz + fz + rz * w
            is_opening = abs(w) <= 1 and h in (1, 2)
            if h == 0:
                build.set(mx, floor_y, mz, ember if abs(w) <= 1 else trim_block)
            elif is_opening:
                build.set(mx, floor_y + h, mz, flame if (w == 0 and h == 1) else "iron_bars")
            elif h == 3:
                build.set(mx, floor_y + h, mz, trim_block)
            else:
                build.set(mx, floor_y + h, mz, stone_block)
            placed += 1

        # Projecting mantel shelf (2 blocks forward at h=3)
        sx, sz = cx + fx * 2 + rx * w, cz + fz * 2 + rz * w
        build.set(sx, floor_y + 3, sz, trim_block)
        placed += 1

    return placed
