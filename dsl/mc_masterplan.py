"""Multi-building village, campus, and citadel master-planner.

Orchestrates an entire terraced compound on a shared HeightField:
  - DistrictPad: declarative terraced building/plaza pads with doorway anchors
    and either custom user builder callbacks or rich built-in generators
    ("keep", "hall", "workshop", "tower", "plaza", "garden").
  - RoadLink: automatically connects pad entrances via spline cobblestone
    roads, grand stairways, or multi-span arched bridges based on terrain delta.
  - PerimeterWall: wraps the compound in terrain-hugging curtain walls,
    corner watchtowers, and a twin-tower gatehouse.
  - SitePlan.compile(): flattens pads onto HeightField, stamps strata terrain,
    raises fortifications, grounds every building with fit_foundation, builds
    sightline plazas & roads, and returns a structured SiteReport.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence, Set, Tuple

from mc_atmosphere import add_brazier, add_levitating_obelisk
from mc_dsl import Build
from mc_fortress import build_bartizan, build_curtain_wall, build_gatehouse, build_watchtower
from mc_interiors import add_chimney, add_gothic_finial
from mc_landscape import build_formal_garden, build_spline_road, scatter_boulders_and_foliage
from mc_ornament import build_lancet_window, build_rose_window, inlay_compass_rose
from mc_roofs import build_onion_dome, build_pagoda_spire, rect_footprint, solve_hip_roof
from mc_terrain import (
    HeightField,
    build_arched_bridge,
    build_grand_stairway,
    fit_foundation,
    stamp_terrain,
)


@dataclass
class DistrictPad:
    """A terraced site pad within a SitePlan."""
    name: str
    cx: int
    cz: int
    rx: int
    rz: int
    elevation: int
    kind: str = "hall"  # keep | hall | workshop | tower | plaza | garden
    door_dir: str = "s"  # n | s | e | w
    blend_margin: float = 4.0
    builder: Optional[Callable[[Build, "DistrictPad", HeightField], None]] = None

    @property
    def bounds_xz(self) -> Tuple[int, int, int, int]:
        return (self.cx - self.rx, self.cz - self.rz, self.cx + self.rx, self.cz + self.rz)

    def door_anchor(self, offset: int = 1) -> Tuple[int, int, int]:
        """Return (x, y, z) just outside the pad's primary doorway."""
        y = self.elevation + 1
        if self.door_dir == "n":
            return (self.cx, y, self.cz - self.rz - offset)
        if self.door_dir == "s":
            return (self.cx, y, self.cz + self.rz + offset)
        if self.door_dir == "e":
            return (self.cx + self.rx + offset, y, self.cz)
        return (self.cx - self.rx - offset, y, self.cz)


@dataclass
class RoadLink:
    """Directed connection between two DistrictPads (or a pad and a world point)."""
    src: str
    dst: str
    style: str = "auto"  # auto | road | bridge | stairway
    width: int = 3


@dataclass
class PerimeterSpec:
    """Fortified curtain wall polygon wrapping the compound."""
    corners: List[Tuple[int, int]]
    gate_edge: int = 0  # index of edge (corners[i] -> corners[i+1]) for twin-tower gatehouse
    wall_height: int = 8
    tower_radius: float = 3.8
    tower_height: int = 14


@dataclass
class SiteReport:
    """Summary returned by SitePlan.compile()."""
    pad_doors: Dict[str, Tuple[int, int, int]]
    road_cells: Set[Tuple[int, int]]
    total_blocks: int


# ---------------------------------------------------------------------------
# Built-In Default Pad Generators
# ---------------------------------------------------------------------------

def _build_default_pad(build: Build, pad: DistrictPad, hf: HeightField) -> None:
    x0, z0, x1, z1 = pad.bounds_xz
    floor_y = pad.elevation + 1

    if pad.kind == "plaza":
        fit_foundation(build, hf, (x0, z0, x1, z1), floor_y=floor_y, style="retaining", pillar_spacing=5)
        build.fill(x0, floor_y, z0, x1, floor_y, z1, "stone_brick")
        rad = min(pad.rx, pad.rz) - 1
        if rad >= 3:
            inlay_compass_rose(build, pad.cx, floor_y, pad.cz, radius=rad)
        # Corner braziers
        for bx in (x0 + 1, x1 - 1):
            for bz in (z0 + 1, z1 - 1):
                add_brazier(build, bx, floor_y + 1, bz)
        return

    if pad.kind == "garden":
        fit_foundation(build, hf, (x0, z0, x1, z1), floor_y=floor_y, style="retaining", pillar_spacing=5)
        build_formal_garden(build, x0, floor_y, z0, x1, z1, fountain=(min(pad.rx, pad.rz) >= 5))
        return

    if pad.kind == "tower":
        rad = max(3.5, min(pad.rx, pad.rz) - 0.5)
        build_watchtower(
            build,
            pad.cx,
            pad.cz,
            hf=hf,
            base_y=pad.elevation,
            radius=rad,
            height=15,
            roof_height=8,
        )
        return

    # Architectural buildings: keep | hall | workshop
    wall_h = 13 if pad.kind == "keep" else (9 if pad.kind == "hall" else 7)
    eave_y = floor_y + wall_h

    fit_foundation(build, hf, (x0, z0, x1, z1), floor_y=floor_y, style="buttressed", pillar_spacing=5)
    build.fill(x0, floor_y, z0, x1, floor_y, z1, "chisel_marble" if pad.kind == "keep" else "spruce_planks")
    build.hollow_box(x0, floor_y + 1, z0, x1, eave_y - 1, z1, "stone_brick")

    # Corner deepslate pilasters & horizontal cornice trim
    for y in range(floor_y + 1, eave_y):
        for cx_p in (x0, x1):
            for cz_p in (z0, z1):
                build.set(cx_p, y, cz_p, "deepslate_bricks")
    for x in range(x0, x1 + 1):
        build.set(x, eave_y - 1, z0, "chiseled_stone_brick")
        build.set(x, eave_y - 1, z1, "chiseled_stone_brick")
    for z in range(z0, z1 + 1):
        build.set(x0, eave_y - 1, z, "chiseled_stone_brick")
        build.set(x1, eave_y - 1, z, "chiseled_stone_brick")

    # Carve doorway on door_dir
    if pad.door_dir == "s":
        build.clear(pad.cx - 1, floor_y + 1, z1, pad.cx + 1, floor_y + 4, z1)
    elif pad.door_dir == "n":
        build.clear(pad.cx - 1, floor_y + 1, z0, pad.cx + 1, floor_y + 4, z0)
    elif pad.door_dir == "e":
        build.clear(x1, floor_y + 1, pad.cz - 1, x1, floor_y + 4, pad.cz + 1)
    else:
        build.clear(x0, floor_y + 1, pad.cz - 1, x0, floor_y + 4, pad.cz + 1)

    # Roof & signature silhouette per kind
    fp = rect_footprint(x0, z0, x1, z1)
    if pad.kind == "keep":
        solve_hip_roof(build, fp, eave_y=eave_y, overhang=1, stair_base="spruce", fill_block="spruce_planks")
        # Corner bartizan turrets + grand rose window
        for bx in (x0, x1):
            for bz in (z0, z1):
                build_bartizan(build, bx, eave_y - 4, bz, radius=2.2, height=5)
        if pad.rx >= 6:
            build_rose_window(build, pad.cx, floor_y + 8, z1 if pad.door_dir == "s" else z0, radius=3, axis="z", with_stage2=True)
        add_gothic_finial(build, pad.cx, eave_y + min(pad.rx, pad.rz) + 2, pad.cz, height=5)
    elif pad.kind == "hall":
        solve_hip_roof(build, fp, eave_y=eave_y, overhang=1, stair_base="spruce", fill_block="spruce_planks")
        build_lancet_window(build, pad.cx, floor_y + 2, z0 if pad.door_dir == "s" else z1, width=3, height=6, axis="z")
        add_chimney(build, x0 + 2, eave_y + 2, z0 + 2, height=6, smoke_wisps=True)
    else:
        # Workshop: dark oak / deepslate hip roof + chimney
        solve_hip_roof(build, fp, eave_y=eave_y, overhang=1, stair_base="dark_oak", fill_block="dark_oak_planks")
        add_chimney(build, x1 - 2, eave_y + 2, z0 + 2, height=6, smoke_wisps=True)


# ---------------------------------------------------------------------------
# SitePlan Master-Planner
# ---------------------------------------------------------------------------

class SitePlan:
    """Declarative multi-building compound & citadel master-planner."""

    def __init__(self, name: str = "citadel_plan") -> None:
        self.name = name
        self.pads: Dict[str, DistrictPad] = {}
        self.links: List[RoadLink] = []
        self.perimeters: List[PerimeterSpec] = []

    def add_pad(
        self,
        name: str,
        cx: int,
        cz: int,
        rx: int,
        rz: int,
        elevation: int,
        *,
        kind: str = "hall",
        door_dir: str = "s",
        blend_margin: float = 4.0,
        builder: Optional[Callable[[Build, DistrictPad, HeightField], None]] = None,
    ) -> DistrictPad:
        pad = DistrictPad(
            name=name,
            cx=cx,
            cz=cz,
            rx=rx,
            rz=rz,
            elevation=elevation,
            kind=kind,
            door_dir=door_dir,
            blend_margin=blend_margin,
            builder=builder,
        )
        self.pads[name] = pad
        return pad

    def connect(
        self,
        src: str,
        dst: str,
        *,
        style: str = "auto",
        width: int = 3,
    ) -> None:
        """Connect two named pads with an auto-selected road, stairway, or arched bridge."""
        self.links.append(RoadLink(src=src, dst=dst, style=style, width=width))

    def add_perimeter_wall(
        self,
        corners: Sequence[Tuple[int, int]],
        *,
        gate_edge: int = 0,
        wall_height: int = 8,
        tower_radius: float = 3.8,
        tower_height: int = 14,
    ) -> None:
        """Wrap the compound in a fortified curtain wall with corner towers & a gatehouse."""
        self.perimeters.append(
            PerimeterSpec(
                corners=list(corners),
                gate_edge=gate_edge,
                wall_height=wall_height,
                tower_radius=tower_radius,
                tower_height=tower_height,
            )
        )

    def compile(
        self,
        build: Build,
        hf: HeightField,
        *,
        base_y: int = 0,
        water_level: Optional[int] = 1,
        scatter_foliage: bool = True,
        seed: int = 42,
    ) -> SiteReport:
        """Flatten pads, stamp terrain, raise walls, build districts, and route roads/bridges."""
        # 1. Flatten terraced pads onto the shared HeightField
        for pad in self.pads.values():
            hf.flatten_pad(
                pad.cx,
                pad.cz,
                pad.rx + 1.5,
                pad.rz + 1.5,
                target_y=pad.elevation,
                blend_margin=pad.blend_margin,
                rectangular=True,
            )

        # 2. Stamp geological strata terrain
        stamp_terrain(build, hf, base_y=base_y, water_level=water_level, moss_chance=0.20, seed=seed)

        # 3. Build fortified perimeter walls, corner watchtowers & gatehouses
        wall_keepout: Set[Tuple[int, int]] = set()
        for perim in self.perimeters:
            n_c = len(perim.corners)
            if n_c < 3:
                continue
            g_i = perim.gate_edge % n_c
            p_a = perim.corners[g_i]
            p_b = perim.corners[(g_i + 1) % n_c]
            gx, gz = (p_a[0] + p_b[0]) // 2, (p_a[1] + p_b[1]) // 2
            gate_axis = "z" if abs(p_b[0] - p_a[0]) >= abs(p_b[1] - p_a[1]) else "x"

            # Curtain wall with skip-zone around the gatehouse
            build_curtain_wall(
                build,
                perim.corners,
                hf=hf,
                base_y=base_y,
                wall_height=perim.wall_height,
                thickness=3,
                closed=True,
                machicolations=True,
                skip_zones=[(gx, gz, 8.5)],
            )
            # Corner flanking watchtowers
            for (tx, tz) in perim.corners:
                build_watchtower(
                    build,
                    tx,
                    tz,
                    hf=hf,
                    base_y=base_y,
                    radius=perim.tower_radius,
                    height=perim.tower_height,
                    roof_height=7,
                )
            # Twin-tower grand gatehouse
            build_gatehouse(
                build,
                gx,
                gz,
                axis=gate_axis,
                hf=hf,
                base_y=base_y,
                gate_width=5,
                gate_height=7,
                tower_radius=perim.tower_radius,
                tower_height=perim.tower_height + 2,
            )

        # 4. Build every DistrictPad
        pad_doors: Dict[str, Tuple[int, int, int]] = {}
        pad_keepout: Set[Tuple[int, int]] = set()
        for name, pad in self.pads.items():
            if pad.builder is not None:
                pad.builder(build, pad, hf)
            else:
                _build_default_pad(build, pad, hf)
            pad_doors[name] = pad.door_anchor(offset=1)
            x0, z0, x1, z1 = pad.bounds_xz
            for x in range(x0 - 2, x1 + 3):
                for z in range(z0 - 2, z1 + 3):
                    pad_keepout.add((x, z))

        # 5. Connect RoadLinks automatically based on elevation & chasm depth
        road_cells: Set[Tuple[int, int]] = set()
        for link in self.links:
            if link.src not in self.pads or link.dst not in self.pads:
                continue
            p0 = self.pads[link.src].door_anchor(offset=1)
            p1 = self.pads[link.dst].door_anchor(offset=1)
            # Sample midpoint terrain drop to detect chasms
            mid_x, mid_z = (p0[0] + p1[0]) // 2, (p0[2] + p1[2]) // 2
            mid_y = (p0[1] + p1[1]) // 2
            terrain_drop = mid_y - hf.at(mid_x, mid_z)
            elev_delta = abs(p1[1] - p0[1])

            chosen = link.style
            if chosen == "auto":
                if terrain_drop >= 5:
                    chosen = "bridge"
                elif elev_delta >= 4:
                    chosen = "stairway"
                else:
                    chosen = "road"

            if chosen == "bridge":
                build_arched_bridge(build, (p0[0], p0[1] - 1, p0[2]), (p1[0], p1[1] - 1, p1[2]), width=max(3, link.width), spans=2, arch_rise=4, hf=hf)
            elif chosen == "stairway":
                build_grand_stairway(build, (p0[0], p0[1] - 1, p0[2]), (p1[0], p1[1] - 1, p1[2]), width=max(3, link.width), hf=hf)
            else:
                cells = build_spline_road(
                    build,
                    hf,
                    [(p0[0], p0[2]), (mid_x, mid_z), (p1[0], p1[2])],
                    width=float(link.width),
                    lantern_spacing=10,
                )
                road_cells |= cells

        # 6. Natural foliage & boulder scatter outside pads & roads
        if scatter_foliage:
            scatter_boulders_and_foliage(
                build,
                hf,
                keepout=pad_keepout | road_cells | wall_keepout,
                boulder_density=0.015,
                shrub_density=0.03,
                seed=seed + 13,
            )

        return SiteReport(
            pad_doors=pad_doors,
            road_cells=road_cells,
            total_blocks=len(build.voxels),
        )
