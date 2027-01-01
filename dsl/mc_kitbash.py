"""Reusable, stampable architectural kitbash components for GTNH base design.

Every factory returns a self-contained `Build` anchored around local origin `(0, 0, 0)`
so it can be composed with `parent.stamp(..., rot_y=0|90|180|270, palette_override=...)`
or `parent.radial_array(..., count=4|8)`.
"""

from __future__ import annotations

import math
from typing import Dict, Optional

from mc_dsl import Build
from mc_geo import dome, groin_vault, pointed_arch, polygon_extrude, spiral_stair

DEFAULT_KITBASH_PALETTE: Dict[str, str] = {
    "foundation": "deepslate_bricks",
    "wall": "chisel_marble",
    "frame": "polished_blackstone_bricks",
    "trim": "chiseled_blackstone",
    "accent": "chisel_nether_brass",
    "floor": "smooth_stone_double_slab",
    "glass": "cyan_stained_glass_pane",
    "glass_block": "cyan_stained_glass",
    "stair": "polished_blackstone_brick",
    "slab": "deepslate_brick",
    "light": "lantern",
}


def _merged_palette(palette: Optional[Dict[str, str]]) -> Dict[str, str]:
    p = dict(DEFAULT_KITBASH_PALETTE)
    if palette:
        p.update(palette)
    return p


def make_gothic_buttress(
    *,
    height: int = 10,
    depth: int = 4,
    palette: Optional[Dict[str, str]] = None,
    with_stage2: bool = True,
) -> Build:
    """Stepped exterior Gothic buttress protruding along +Z (z=0..depth), centered on x=0."""
    b = Build("kitbash_gothic_buttress", palette=_merged_palette(palette))
    # Main pier at z=0..1, stepping down toward z=depth
    for z in range(depth + 1):
        step_h = max(2, int(round(height * (1.0 - 0.19 * z))))
        b.pillar(0, z, 0, step_h, "@frame", base="@foundation", cap="@trim")
        if z > 0:
            if with_stage2:
                b.carpenter_slope(0, step_h + 1, z, "wedge_n", "@frame")
            else:
                b.place_stair(0, step_h + 1, z, "@stair", "n")
    # Decorative pinnacle spire on top of outer pier
    pin_z = max(1, depth - 1)
    pin_y = max(3, int(round(height * (1.0 - 0.19 * pin_z)))) + 2
    b.set(0, pin_y, pin_z, "@trim")
    b.set(0, pin_y + 1, pin_z, "@light")
    if with_stage2:
        b.micro_strip(0, height - 1, 1, "top_s", "@accent", thickness=1)
    return b


def make_rose_window(
    *,
    radius: int = 3,
    palette: Optional[Dict[str, str]] = None,
    with_stage2: bool = True,
) -> Build:
    """Circular stained-glass rose window in the XY plane (z=0), centered at (0, radius, 0)."""
    b = Build("kitbash_rose_window", palette=_merged_palette(palette))
    cy = radius
    for dx in range(-radius - 1, radius + 2):
        for dy in range(-radius - 1, radius + 2):
            dist = math.hypot(dx, dy)
            y = cy + dy
            if radius - 0.4 <= dist <= radius + 0.65:
                b.set(dx, y, 0, "@frame")
            elif dist < radius - 0.4:
                if dx == 0 or dy == 0 or abs(dx) == abs(dy):
                    b.set(dx, y, 0, "@trim" if dist < 1.2 else "@glass")
                else:
                    b.set(dx, y, 0, "@glass_block")
    if with_stage2:
        b.micro_post(0, cy, 1, "z", "@accent", thickness=2)
    return b


def make_grand_portal(
    *,
    width: int = 6,
    height: int = 7,
    palette: Optional[Dict[str, str]] = None,
    with_stage2: bool = True,
) -> Build:
    """Multi-depth Gothic/classical entrance portal centered on x=0, facing +Z (z=0..2)."""
    b = Build("kitbash_grand_portal", palette=_merged_palette(palette))
    half = width // 2
    # Deep jamb pillars (z=0..1)
    for sx in (-half, half):
        b.pillar(sx, 0, 0, height, "@frame", base="@foundation", cap="@trim")
        b.pillar(sx, 1, 0, height - 1, "@foundation", cap="@trim")
    # Pointed arch over doorway at z=0 and recessed z=1
    pointed_arch(b, -half, half, height - 3, height + 1, 0, "@frame", axis="x", spandrel_fill="@wall")
    pointed_arch(b, -half + 1, half - 1, height - 3, height, 1, "@trim", axis="x")
    # Threshold floor
    b.fill(-half, 0, 0, half, 0, 2, "@floor")
    if with_stage2:
        # ArchitectureCraft classical flanking columns at z=2
        for sx in (-half, half):
            b.arch_shape(sx, 1, 2, "pillar_base", "@wall")
            for py in range(2, height - 2):
                b.arch_shape(sx, py, 2, "pillar", "@wall")
            b.arch_shape(sx, height - 2, 2, "doric_capital", "@wall")
            b.set(sx, height - 1, 2, "@light")
        # Brass microblock header trim
        for x in range(-half + 1, half):
            b.micro_strip(x, height - 1, 2, "top_n", "@accent", thickness=1)
    return b


def make_ribbed_bay(
    *,
    width: int = 8,
    depth: int = 8,
    height: int = 9,
    palette: Optional[Dict[str, str]] = None,
    with_stage2: bool = True,
) -> Build:
    """Repeatable vaulted hall bay (0..width, 0..height, 0..depth) with groin vault, corner piers & windows."""
    b = Build("kitbash_ribbed_bay", palette=_merged_palette(palette))
    # Floor
    b.fill(0, 0, 0, width, 0, depth, "@floor")
    b.hollow_box(0, 0, 0, width, 0, depth, "@foundation", floor=False, ceiling=False)
    # 4 corner piers
    for cx in (0, width):
        for cz in (0, depth):
            b.pillar(cx, cz, 1, height - 2, "@frame", base="@foundation", cap="@trim")
    # Groin vault ceiling spanning the entire bay
    groin_vault(b, 0, width, 0, depth, y_spring=height - 3, y_peak=height, vault_material="@wall", rib_material="@frame")
    # Pointed side wall arches on N/S/E/W
    pointed_arch(b, 0, width, height - 3, height, 0, "@frame", axis="x")
    pointed_arch(b, 0, width, height - 3, height, depth, "@frame", axis="x")
    pointed_arch(b, 0, depth, height - 3, height, 0, "@frame", axis="z")
    pointed_arch(b, 0, depth, height - 3, height, width, "@frame", axis="z")
    if with_stage2:
        # Crown molding accents at pier capitals + flush floor center light
        for cx in (1, width - 1):
            for cz in (1, depth - 1):
                b.micro_corner(cx, height - 3, cz, "top_nw" if (cx == 1 and cz == 1) else ("top_ne" if cz == 1 else ("top_sw" if cx == 1 else "top_se")), "@accent", thickness=2)
        b.enderio_painted(width // 2, 0, depth // 2, "glowstone", "@floor")
    return b


def make_watch_turret(
    *,
    radius: int = 3,
    height: int = 12,
    palette: Optional[Dict[str, str]] = None,
    with_stage2: bool = True,
) -> Build:
    """Octagonal corner turret centered at (0, 0..height, 0) with spiral staircase and ribbed dome cap."""
    b = Build("kitbash_watch_turret", palette=_merged_palette(palette))
    polygon_extrude(b, 0, 0, radius=radius + 0.3, sides=8, y1=0, y2=height - 3, material="@wall", hollow=True, floor="@floor")
    # Foundation ring & cornice band
    polygon_extrude(b, 0, 0, radius=radius + 0.4, sides=8, y1=0, y2=1, material="@foundation", hollow=True)
    polygon_extrude(b, 0, 0, radius=radius + 0.6, sides=8, y1=height - 3, y2=height - 2, material="@frame", hollow=True)
    # Ribbed dome cap
    dome(b, 0, height - 2, 0, radius=radius + 0.5, height=radius + 1, material="@wall", rib_material="@frame", rib_count=8)
    # Interior spiral staircase
    spiral_stair(b, 0, 0, 1, height - 4, radius=max(1, radius - 1), slab_material="@slab", center_pillar="@frame")
    # Tall arrow-slit windows on 4 cardinal faces
    for dx, dz in ((radius, 0), (-radius, 0), (0, radius), (0, -radius)):
        for y in range(3, height - 4):
            b.set(dx, y, dz, "@glass")
            if with_stage2 and y == height - 5:
                b.micro_post(dx, y, dz, "y", "@accent", thickness=2)
    return b
