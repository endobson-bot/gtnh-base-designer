"""Stage 2: Manicured Botanical Gallery Garden, Climbing Ivy & Exterior Terraforming.

Exports:
1. Standalone Stage 2 Schematic: out/stone_lily_gallery/stone_lily_garden_stage2.schematic
   (Schematica origin: (-60, 64, -74), strictly outside the Stage 1 Gallery footprint so it
   layers cleanly as a second build stage after the Two-Story Geological Gallery.)
2. Full Terrain-Merged Preview JSON: out/stone_lily_gallery/stone_lily_gallery_garden_merged.json
   combining live Overworld NW valley terrain + Stage 1 Gallery + Stage 2 Manicured Garden & Ivy.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO_ROOT / "dsl"))
sys.path.insert(0, str(REPO_ROOT / "world_sync"))

from anvil_reader import WorldSave
from mc_blocks import BlockSpec, register_block
from mc_dsl import Build

# Stage 1 Gallery world bounds (Origin (-48, 57, -64), 32W x 30H x 48L)
GAL_X0, GAL_Y0, GAL_Z0 = -48, 57, -64
GAL_W, GAL_H, GAL_L = 32, 30, 48
GAL_X1, GAL_Y1, GAL_Z1 = GAL_X0 + GAL_W - 1, GAL_Y0 + GAL_H - 1, GAL_Z0 + GAL_L - 1  # -17, 86, -17
GROUND_Y = 67  # Gallery ground floor surface

# Stage 2 Garden + Climbing Ivy world bounds (Origin (-60, 64, -74), 56W x 16H x 73L, exact symmetry around X=-32.5)
G_X0, G_Y0, G_Z0 = -60, 64, -74
G_X1, G_Y1, G_Z1 = -5, 79, -2

# Terrain extraction box for merged preview (T_Y2=92 cleanly excludes high floating world build)
T_X1, T_Y1, T_Z1 = -68, 56, -80
T_X2, T_Y2, T_Z2 = 12, 92, 16


# =========================================================================
# DETERMINISTIC 2D / 3D VALUE NOISE FOR ORGANIC FLORA, PATH WEAR & IVY
# =========================================================================
def _hash3(x: int, y: int, z: int) -> float:
    n = (x * 374761393 + y * 668265263 + z * 2147483647) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFFFF) / float(0x1000000)


def fbm2(x: float, z: float, freq0: float = 0.18, octaves: int = 3, seed: int = 0) -> float:
    val, amp, freq, norm = 0.0, 1.0, freq0, 0.0
    for o in range(octaves):
        fx, fz = x * freq, z * freq
        ix, iz = int(fx // 1), int(fz // 1)
        tx, tz = fx - ix, fz - iz
        tx = tx * tx * (3.0 - 2.0 * tx)
        tz = tz * tz * (3.0 - 2.0 * tz)
        sy = seed + o * 31
        c00 = _hash3(ix, sy, iz)
        c10 = _hash3(ix + 1, sy, iz)
        c01 = _hash3(ix, sy, iz + 1)
        c11 = _hash3(ix + 1, sy, iz + 1)
        c0 = c00 + (c10 - c00) * tx
        c1 = c01 + (c11 - c01) * tx
        val += (c0 + (c1 - c0) * tz) * amp
        norm += amp
        amp *= 0.5
        freq *= 2.05
    return val / norm


def fbm3(x: float, y: float, z: float, freq0: float = 0.24, octaves: int = 2) -> float:
    val, amp, freq, norm = 0.0, 1.0, freq0, 0.0
    for _ in range(octaves):
        fx, fy, fz = x * freq, y * freq, z * freq
        ix, iy, iz = int(fx // 1), int(fy // 1), int(fz // 1)
        tx, ty, tz = fx - ix, fy - iy, fz - iz
        tx = tx * tx * (3.0 - 2.0 * tx)
        ty = ty * ty * (3.0 - 2.0 * ty)
        tz = tz * tz * (3.0 - 2.0 * tz)
        c000 = _hash3(ix, iy, iz);     c100 = _hash3(ix + 1, iy, iz)
        c010 = _hash3(ix, iy + 1, iz); c110 = _hash3(ix + 1, iy + 1, iz)
        c001 = _hash3(ix, iy, iz + 1); c101 = _hash3(ix + 1, iy, iz + 1)
        c011 = _hash3(ix, iy + 1, iz + 1); c111 = _hash3(ix + 1, iy + 1, iz + 1)
        c00 = c000 + (c100 - c000) * tx; c10 = c010 + (c110 - c010) * tx
        c01 = c001 + (c101 - c001) * tx; c11 = c011 + (c111 - c011) * tx
        c0 = c00 + (c10 - c00) * ty;     c1 = c01 + (c11 - c01) * ty
        val += (c0 + (c1 - c0) * tz) * amp
        norm += amp
        amp *= 0.5
        freq *= 2.1
    return val / norm


def register_garden_blocks() -> None:
    """Register water for the reflecting fountain (flowers are now in mc_blocks.py)."""
    register_block(BlockSpec("water_still", "minecraft:water", 9, 0, shape="full", occludes=False, tex_key="glass", color=(58, 126, 208), label="Water"))


def in_gallery_xz(wx: int, wz: int) -> bool:
    return GAL_X0 <= wx <= GAL_X1 and GAL_Z0 <= wz <= GAL_Z1


def build_garden() -> Build:
    register_garden_blocks()
    b = Build(
        "Stage 2: Manicured Botanical Gallery Garden & Thin Microblock Ivy",
        palette={
            "retaining": "deepslate_bricks",
            "coping": "stone_brick",
            "pave_a": "smooth_stone_double_slab",
            "pave_b": "stone_brick",
            "pave_dark": "deepslate_tiles",
            "gravel": "gravel",
            "lawn": "grass",
            "earth": "dirt",
            "hedge": "oak_leaves",
            "topiary": "spruce_leaves",
            "marble": "chisel_marble_brick",
            "marble_pillar": "chisel_marble_pillar",
            "water": "water_still",
            "post": "deepslate_brick_wall",
            "iron": "iron_bars",
            "lantern": "lantern",
            "light": "glowstone",
        },
    )

    def wset(wx: int, wy: int, wz: int, block: str) -> None:
        if in_gallery_xz(wx, wz):
            return
        if not (G_X0 <= wx <= G_X1 and G_Y0 <= wy <= G_Y1 and G_Z0 <= wz <= G_Z1):
            return
        b.set(wx - G_X0, wy - G_Y0, wz - G_Z0, block)

    def wmicro_ivy(wx: int, wy: int, wz: int, face: str, mat: str) -> None:
        if in_gallery_xz(wx, wz):
            return
        if not (G_X0 <= wx <= G_X1 and G_Y0 <= wy <= G_Y1 and G_Z0 <= wz <= G_Z1):
            return
        b.micro_cover(wx - G_X0, wy - G_Y0, wz - G_Z0, face, mat, thickness=1)

    def wfill(x1: int, y1: int, z1: int, x2: int, y2: int, z2: int, block: str) -> None:
        for wx in range(min(x1, x2), max(x1, x2) + 1):
            for wy in range(min(y1, y2), max(y1, y2) + 1):
                for wz in range(min(z1, z2), max(z1, z2) + 1):
                    wset(wx, wy, wz, block)

    def weathered_path_block(wx: int, wz: int) -> str:
        n = fbm2(wx, wz, freq0=0.28, octaves=2, seed=11)
        if n < 0.22:
            return "cobblestone"
        if n < 0.30:
            return "mossy_cobblestone"
        if n > 0.80:
            return "stone_brick"
        return "gravel"

    def weathered_retaining(wx: int, wy: int, wz: int) -> str:
        n = fbm3(wx, wy, wz, freq0=0.30)
        if n < 0.16:
            return "mossy_stone_brick"
        if n < 0.28:
            return "cobbled_deepslate"
        return "deepslate_bricks"

    # Full non-spreading GTNH botanical flower palette organized into harmonized color bands
    FLOWER_BANDS = [
        # Cool blues & lavenders (Cornflower, Bluebells, Hydrangea, Lavender, Botania Cyan/Blue)
        "efr_cornflower", "bop_bluebells", "bop_hydrangea", "flower_blue_orchid",
        "botania_flower_light_blue", "botania_shiny_flower_cyan", "bop_lavender", "bop_violet",
        # Soft whites & pinks (Lily of the Valley, Pink Petals, Anemone, Pink Tulip, Hibiscus, Botania Pink)
        "bop_lily_of_the_valley", "efr_pink_petals", "bop_anemone", "flower_white_tulip",
        "flower_pink_tulip", "bop_hibiscus", "flower_allium", "botania_shiny_flower_pink",
        # Warm sunset & botanical golds (Daffodil, Goldenrod, Cosmos, Orange Tulip, Poppy, Rose, Botania Yellow/Orange)
        "bop_daffodil", "bop_goldenrod", "bop_cosmos", "flower_orange_tulip",
        "flower_red_tulip", "efr_rose", "flower_poppy", "botania_shiny_flower_yellow",
        # Subtle foliage accents (Clover, Fern, Glowflower)
        "bop_clover", "fern", "bop_glowflower",
    ]

    def noise_flower(wx: int, wz: int, density: float = 0.58) -> str | None:
        """Organic flower drift using two noise fields across the full GTNH flower suite."""
        p = fbm2(wx, wz, freq0=0.25, octaves=2, seed=3)
        if p < (1.0 - density):
            return None
        s = fbm2(wx, wz, freq0=0.11, octaves=2, seed=19)
        idx = min(len(FLOWER_BANDS) - 1, max(0, int(s * len(FLOWER_BANDS))))
        return FLOWER_BANDS[idx]

    def place_lamppost(wx: int, wz: int) -> None:
        wset(wx, GROUND_Y + 1, wz, "@retaining")
        wset(wx, GROUND_Y + 2, wz, "@post")
        wset(wx, GROUND_Y + 3, wz, "@iron")
        wset(wx, GROUND_Y + 4, wz, "@lantern")

    def place_topiary(wx: int, wz: int) -> None:
        wset(wx, GROUND_Y + 1, wz, "@marble")
        wset(wx, GROUND_Y + 2, wz, "spruce_log_y")
        wfill(wx - 1, GROUND_Y + 2, wz - 1, wx + 1, GROUND_Y + 3, wz + 1, "@topiary")
        wset(wx, GROUND_Y + 4, wz, "@topiary")
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            wset(wx + dx, GROUND_Y + 4, wz + dz, "@topiary")
        wset(wx, GROUND_Y + 5, wz, "@topiary")

    # =========================================================================
    # 1. GRADED TERRACE FOUNDATION, LAWN & WEATHERED PERIMETER RETAINING WALL
    # =========================================================================
    wfill(G_X0, 64, G_Z0, G_X1, 66, G_Z1, "@earth")
    wfill(G_X0 + 1, GROUND_Y, G_Z0 + 1, G_X1 - 1, GROUND_Y, G_Z1 - 1, "@lawn")

    for wx in range(G_X0, G_X1 + 1):
        for wz in (G_Z0, G_Z1):
            for wy in range(64, GROUND_Y + 1):
                wset(wx, wy, wz, weathered_retaining(wx, wy, wz))
            if wx % 6 == 0 or wx in (G_X0, G_X1):
                wset(wx, GROUND_Y + 1, wz, "@retaining")
            else:
                b.place_slab(wx - G_X0, GROUND_Y + 1 - G_Y0, wz - G_Z0, "stone_brick", top=False)
    for wz in range(G_Z0, G_Z1 + 1):
        for wx in (G_X0, G_X1):
            for wy in range(64, GROUND_Y + 1):
                wset(wx, wy, wz, weathered_retaining(wx, wy, wz))
            if wz % 6 == 0 or wz in (G_Z0, G_Z1):
                wset(wx, GROUND_Y + 1, wz, "@retaining")
            else:
                b.place_slab(wx - G_X0, GROUND_Y + 1 - G_Y0, wz - G_Z0, "stone_brick", top=False)

    # =========================================================================
    # 2. GRAND SOUTH FORECOURT PLAZA & OCTAGONAL MARBLE FOUNTAIN (Z=-16..-2)
    # =========================================================================
    # Patterned 6-wide central boulevard (X=-35..-30, curbs at -36 and -29, Z=-16..-2)
    for wx in range(-36, -28):
        for wz in range(-16, -1):
            if wx in (-36, -29):
                wset(wx, GROUND_Y, wz, "@pave_dark")
            elif (wx + wz) % 2 == 0:
                wset(wx, GROUND_Y, wz, "@pave_a")
            else:
                wset(wx, GROUND_Y, wz, "@pave_b")
    for wx in range(-35, -29):
        b.clear(wx - G_X0, GROUND_Y + 1 - G_Y0, -2 - G_Z0, wx - G_X0, GROUND_Y + 3 - G_Y0, -2 - G_Z0)
        wset(wx, GROUND_Y, -2, "@pave_a")
    place_lamppost(-36, -2)
    place_lamppost(-29, -2)

    # Paved central fountain plaza (X=-38..-27, Z=-12..-4 — north curb aligns flush with parterres at Z=-12!)
    for wx in range(-38, -26):
        for wz in range(-12, -3):
            if wx in (-38, -27) or wz in (-12, -4):
                wset(wx, GROUND_Y, wz, "@pave_dark")
            else:
                wset(wx, GROUND_Y, wz, "@pave_a" if (wx + wz) % 2 == 0 else "@pave_b")
    # Keep central boulevard (X=-35..-30) continuous across the plaza's North & South edges (Z=-12, Z=-4)
    for wx in range(-35, -29):
        wset(wx, GROUND_Y, -12, "@pave_a" if (wx - 12) % 2 == 0 else "@pave_b")
        wset(wx, GROUND_Y, -4, "@pave_a" if (wx - 4) % 2 == 0 else "@pave_b")

    # =========================================================================
    # 3. CLEANLY MITERED PERIMETER LOOP + FULL 3-WIDE SOUTH CROSS-PROMENADE
    # =========================================================================
    for wz in range(-71, -11):
        wset(-55, GROUND_Y, wz, "@pave_dark")
        wset(-10, GROUND_Y, wz, "@pave_dark")
        if -67 <= wz <= -16:
            wset(-51, GROUND_Y, wz, "@pave_dark")
            wset(-14, GROUND_Y, wz, "@pave_dark")
    for wx in range(-55, -9):
        wset(wx, GROUND_Y, -71, "@pave_dark")
        if -51 <= wx <= -14:
            wset(wx, GROUND_Y, -67, "@pave_dark")
        if (-51 <= wx <= -37) or (-28 <= wx <= -14):
            wset(wx, GROUND_Y, -16, "@pave_dark")
        if (-55 <= wx <= -39) or (-26 <= wx <= -10):
            wset(wx, GROUND_Y, -12, "@pave_dark")

    # Continuous uninterrupted gravel turning all 4 corners cleanly AND opening full 3-wide (Z=-15..-13) into central boulevard!
    for wz in range(-70, -12):
        for wx in (-54, -53, -52, -13, -12, -11):
            wset(wx, GROUND_Y, wz, weathered_path_block(wx, wz))
    for wz in (-70, -69, -68):
        for wx in range(-54, -10):
            wset(wx, GROUND_Y, wz, weathered_path_block(wx, wz))
    for wz in (-15, -14, -13):
        for wx in range(-54, -36):
            wset(wx, GROUND_Y, wz, weathered_path_block(wx, wz))
        for wx in range(-28, -10):
            wset(wx, GROUND_Y, wz, weathered_path_block(wx, wz))
        wset(-36, GROUND_Y, wz, "@pave_a")
        wset(-29, GROUND_Y, wz, "@pave_a")

    # Octagonal Marble Reflecting Fountain (centered at X=-33..-32, Z=-9..-8 inside plaza Z=-12..-4)
    # Note: Inner fountain lampposts removed so 1-wide walkways around the basin stay 100% clear;
    # the 4 parterre inner-corner lampposts at (-39,-12), (-26,-12), (-39,-4), (-26,-4) frame the plaza!
    for wx in range(-36, -28):
        for wz in range(-11, -4):
            dx = min(abs(wx - (-33)), abs(wx - (-32)))
            dz = min(abs(wz - (-8)), abs(wz - (-8)))
            if dx + dz > 3:
                continue
            if dx == 2 or dz == 2 or dx + dz == 3:
                wset(wx, GROUND_Y + 1, wz, "@marble")
            else:
                wset(wx, GROUND_Y, wz, "@pave_dark")
                wset(wx, GROUND_Y + 1, wz, "@water")
    for wx in (-33, -32):
        wset(wx, GROUND_Y, -8, "@light")
        wset(wx, GROUND_Y + 1, -8, "@marble_pillar")
        wset(wx, GROUND_Y + 2, -8, "@marble_pillar")
        wset(wx, GROUND_Y + 3, -8, "@marble")
        wset(wx, GROUND_Y + 4, -8, "@water")

    # =========================================================================
    # 4. SYMMETRICAL ODD-DEPTH PARTERRE FLOWER BEDS (Z=-11..-5, CENTER Z=-8)
    # =========================================================================
    # West parterre: X=-54..-40 (center -47), East parterre: X=-25..-11 (center -18)
    # Odd depth Z=-11..-5 (7 deep, center Z=-8) -> exact 4-way symmetry around the central topiary!
    for bx0, bx1, side in ((-54, -40, "west"), (-25, -11, "east")):
        # Crisp stone curb around the parterre (Z=-12 north, Z=-4 south, bx0-1 west, bx1+1 east)
        wfill(bx0 - 1, GROUND_Y, -12, bx1 + 1, GROUND_Y, -4, "@pave_dark")
        wfill(bx0, GROUND_Y, -11, bx1, GROUND_Y, -5, "@lawn")
        mx = (bx0 + bx1) // 2
        # Low clipped boxwood hedge perimeter: open ONLY on North (Z=-11, mx) & Plaza-facing side (Z=-8)
        for wx in range(bx0, bx1 + 1):
            if wx != mx:
                wset(wx, GROUND_Y + 1, -11, "@hedge")
            wset(wx, GROUND_Y + 1, -5, "@hedge")  # closed South hedge (no dead-end into retaining wall)
        for wz in range(-11, -4):
            if side == "west":
                wset(bx0, GROUND_Y + 1, wz, "@hedge")  # closed outer West hedge
                if wz != -8:
                    wset(bx1, GROUND_Y + 1, wz, "@hedge")
            else:
                wset(bx1, GROUND_Y + 1, wz, "@hedge")  # closed outer East hedge
                if wz != -8:
                    wset(bx0, GROUND_Y + 1, wz, "@hedge")
        # Internal gravel walkways connecting North Cross-Promenade (Z=-12) and Fountain Plaza (Z=-8)
        for wz in range(-12, -5):
            wset(mx, GROUND_Y, wz, weathered_path_block(mx, wz))
        if side == "west":
            for wx in range(mx, -37):  # punches cleanly through X=-39 & X=-38 curbs into Fountain Plaza!
                wset(wx, GROUND_Y, -8, weathered_path_block(wx, -8))
        else:
            for wx in range(-27, mx + 1):  # punches cleanly through X=-27 & X=-26 curbs into Fountain Plaza!
                wset(wx, GROUND_Y, -8, weathered_path_block(wx, -8))
        place_topiary(mx, -8)
        # Organic multi-species flower drifts in all 4 symmetric parterre quadrants
        for wx in range(bx0 + 1, bx1):
            for wz in range(-10, -5):
                if wx == mx or wz == -8:
                    continue
                if abs(wx - mx) <= 1 and abs(wz - (-8)) <= 1:
                    continue
                fl = noise_flower(wx, wz, density=0.78)
                if fl:
                    wset(wx, GROUND_Y + 1, wz, fl)
        # 4 clean corner lampposts (inner two also frame the Fountain Plaza!)
        place_lamppost(bx0 - 1, -12)
        place_lamppost(bx1 + 1, -12)
        place_lamppost(bx0 - 1, -4)
        place_lamppost(bx1 + 1, -4)

    # Paved North Connector Apron aligned with North Portal (X=-35..-30, curbs at -36 and -29, Z=-74..-65)
    for wx in range(-36, -28):
        for wz in range(-74, -64):
            if wx in (-36, -29):
                if wz not in (-70, -69, -68):  # keep North gravel promenade open across X=-36, -29
                    wset(wx, GROUND_Y, wz, "@pave_dark")
            else:
                wset(wx, GROUND_Y, wz, "@pave_a" if (wx + wz) % 2 == 0 else "@pave_b")
    for wx in range(-35, -29):
        b.clear(wx - G_X0, GROUND_Y + 1 - G_Y0, G_Z0 - G_Z0, wx - G_X0, GROUND_Y + 3 - G_Y0, G_Z0 - G_Z0)
    place_lamppost(-36, -73)
    place_lamppost(-29, -73)

    # =========================================================================
    # 5. LUSH OUTER LAWN FLOWERBEDS, HEDGES, TOPIARIES & LAMPPOSTS (ALL 4 SIDES)
    # =========================================================================
    for idx, wz in enumerate(range(-62, -14, 8)):
        place_lamppost(-56, wz)
        place_lamppost(-9, wz)
        if idx % 2 == 0:
            place_topiary(-58, wz + 4)
            place_topiary(-7, wz + 4)

    # Noise-driven wildflower & shrub drifts across ALL outer & inner lawn strips (including SW & SE!)
    for wx in range(G_X0 + 1, G_X1):
        for wz in range(G_Z0 + 1, G_Z1):
            if in_gallery_xz(wx, wz):
                continue
            # Skip promenades, North apron, South forecourt plaza & parterres
            if (-55 <= wx <= -51 or -14 <= wx <= -10) and -71 <= wz <= -12:
                continue
            if -55 <= wx <= -10 and -71 <= wz <= -67:
                continue
            if -36 <= wx <= -29 and -74 <= wz <= -65:
                continue
            if -55 <= wx <= -10 and -16 <= wz <= -4:
                continue
            if -36 <= wx <= -29 and -4 <= wz <= -2:
                continue
            if b.voxels.get((wx - G_X0, GROUND_Y + 1 - G_Y0, wz - G_Z0)) is not None:
                continue
            n_bush = fbm2(wx, wz, freq0=0.22, octaves=2, seed=41)
            if n_bush > 0.74 and wx not in (-49, -16) and wz not in (-65, -16):
                wset(wx, GROUND_Y + 1, wz, "@hedge")
            else:
                fl = noise_flower(wx, wz, density=0.64)
                if fl:
                    wset(wx, GROUND_Y + 1, wz, fl)

    # =========================================================================
    # 6. 2px-THIN NON-SPREADING FORGE MICROBLOCK LEAF IVY (CAPPED AT Y<=79, WINDOW-MASKED)
    # =========================================================================
    # Gallery cornice tops out at world Y=79; cap ivy strictly at Y=68..79 and mask all windows!
    # West/East bay windows: bz in (-54, -46, -38, -30), Z in bz+1..bz+3, Y in (70..71, 76..77)
    def is_side_window(wz: int, wy: int) -> bool:
        if wy not in (70, 71, 76, 77):
            return False
        for bz in (-54, -46, -38, -30):
            if bz + 1 <= wz <= bz + 3:
                return True
        return False

    def is_end_window_or_portal(wx: int, wy: int) -> bool:
        if -36 <= wx <= -29:
            return True  # Portal & upper central clerestory
        if (-40 <= wx <= -38 or -27 <= wx <= -25) and (69 <= wy <= 71 or 75 <= wy <= 77):
            return True  # Flanking ground & mezzanine windows
        return False

    for x_ivy, face in ((-49, "e"), (-16, "w")):
        for wz in range(GAL_Z0, GAL_Z1 + 1):
            for wy in range(GROUND_Y + 1, 80):  # Strictly Y=68..79 (zero floating above cornice!)
                if is_side_window(wz, wy):
                    continue
                h = (wy - GROUND_Y) / 12.0
                ridge = fbm2(x_ivy * 0.5, wz, freq0=0.28, octaves=2, seed=91)
                detail = fbm3(x_ivy, wy * 0.65, wz, freq0=0.34, octaves=2)
                # Stronger grounding near base + organic upward taper so tendrils narrow naturally
                score = ridge * 0.52 + detail * 0.48 - h * 0.52 + (0.14 if h < 0.25 else 0.0)
                if score > 0.40:
                    b.voxels.pop((x_ivy - G_X0, wy - G_Y0, wz - G_Z0), None)
                    wmicro_ivy(x_ivy, wy, wz, face, "oak_leaves" if detail > 0.45 else "spruce_leaves")

    for z_ivy, face in ((-65, "s"), (-16, "n")):
        for wx in range(GAL_X0, GAL_X1 + 1):
            for wy in range(GROUND_Y + 1, 80):
                if is_end_window_or_portal(wx, wy):
                    continue
                h = (wy - GROUND_Y) / 12.0
                ridge = fbm2(wx, z_ivy * 0.5, freq0=0.26, octaves=2, seed=73)
                detail = fbm3(wx, wy * 0.65, z_ivy, freq0=0.34, octaves=2)
                score = ridge * 0.52 + detail * 0.48 - h * 0.55 + (0.14 if h < 0.25 else 0.0)
                if score > 0.42:
                    b.voxels.pop((wx - G_X0, wy - G_Y0, z_ivy - G_Z0), None)
                    wmicro_ivy(wx, wy, z_ivy, face, "oak_leaves" if detail > 0.45 else "spruce_leaves")

    return b


def main() -> None:
    out_dir = REPO_ROOT / "out" / "stone_lily_gallery"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Build & export standalone Stage 2 Garden + Thin Microblock Ivy schematic
    garden = build_garden()
    garden_json = out_dir / "stone_lily_garden_stage2.json"
    garden_schem = out_dir / "stone_lily_garden_stage2.schematic"
    garden.save_json(garden_json)
    garden.export_schematic(garden_schem)
    print(f"Stage 2 Garden & Thin Ivy: {len(garden.voxels)} blocks | Origin ({G_X0}, {G_Y0}, {G_Z0})")
    print(f"Saved: {garden_schem}")

    # 2. Merge live Overworld NW valley terrain + Stage 1 Gallery + Stage 2 Garden & Ivy
    world_dir = Path("/tmp/gtnh_world/World")
    ws = WorldSave(str(world_dir))
    region = ws.extract_region(T_X1, T_Y1, T_Z1, T_X2, T_Y2, T_Z2, name="nw_valley_garden_merged")

    trimmed = {}
    for pos, val in region.voxels.items():
        wx, wy, wz = pos
        if GAL_X0 <= wx <= GAL_X1 and GAL_Y0 <= wy <= GAL_Y1 and GAL_Z0 <= wz <= GAL_Z1:
            continue
        if G_X0 <= wx <= G_X1 and G_Y0 <= wy <= 95 and G_Z0 <= wz <= G_Z1:
            continue
        # Trim sliced overhanging tree canopies right outside the garden terrace edge
        if (G_X0 - 3 <= wx <= G_X1 + 3) and (G_Z0 - 3 <= wz <= G_Z1 + 3) and wy >= 72:
            mc_name = val[0] if isinstance(val, tuple) else ""
            if "leaves" in mc_name or "log" in mc_name:
                continue
        if -37 <= wx <= -28 and 68 <= wy <= 88 and -1 <= wz <= 4:
            continue
        if wy < 62:
            continue
        trimmed[pos] = val
    region.voxels = trimmed

    terrain_data = region.to_designer_dict()
    gal_data = json.loads((out_dir / "stone_lily_gallery.json").read_text())
    gar_data = json.loads(garden_json.read_text())

    palette = list(terrain_data["palette"])
    gal_offset = len(palette)
    palette.extend(gal_data["palette"])
    gar_offset = len(palette)
    palette.extend(gar_data["palette"])

    merged_voxels = list(terrain_data["voxels"])
    gdx, gdy, gdz = GAL_X0 - T_X1, GAL_Y0 - T_Y1, GAL_Z0 - T_Z1
    for vx, vy, vz, pidx in gal_data["voxels"]:
        merged_voxels.append([vx + gdx, vy + gdy, vz + gdz, pidx + gal_offset])
    rdx, rdy, rdz = G_X0 - T_X1, G_Y0 - T_Y1, G_Z0 - T_Z1
    for vx, vy, vz, pidx in gar_data["voxels"]:
        merged_voxels.append([vx + rdx, vy + rdy, vz + rdz, pidx + gar_offset])

    # Forward shifted Stage 2 Forge Microblock Leaf Ivy covers into merged scene
    merged_complex = list(terrain_data.get("complex") or [])
    for entry in (gar_data.get("complex") or []):
        ce = dict(entry)
        px, py, pz = ce["pos"]
        ce["pos"] = [px + rdx, py + rdy, pz + rdz]
        ce["parts"] = [
            {**p, "palette_idx": p["palette_idx"] + gar_offset}
            for p in (ce.get("parts") or [])
        ]
        merged_complex.append(ce)

    def loc(wx: float, wy: float, wz: float) -> list[float]:
        return [round(wx - T_X1, 2), round(wy - T_Y1, 2), round(wz - T_Z1, 2)]

    cameras = {
        "from_base_hill": {
            "pos": loc(4.0, 92.0, 12.0),
            "target": loc(-32.0, 71.0, -32.0),
            "fov": 52,
        },
        "garden_plaza": {
            "pos": loc(-32.5, 72.5, 2.0),
            "target": loc(-32.5, 72.0, -24.0),
            "fov": 64,
        },
        "nw_aerial": {
            "pos": loc(-66.0, 96.0, -76.0),
            "target": loc(-28.0, 70.0, -28.0),
            "fov": 54,
        },
        "east_promenade": {
            "pos": loc(-12.0, 72.0, -14.0),
            "target": loc(-18.0, 74.0, -48.0),
            "fov": 66,
        },
    }

    terrain_data["name"] = "Stone Lily Gallery + Stage 2 Botanical Garden & Thin Ivy @ (-48, 57, -64)"
    terrain_data["palette"] = palette
    terrain_data["voxels"] = merged_voxels
    terrain_data["complex"] = merged_complex
    terrain_data["cameras"] = cameras

    merged_json = out_dir / "stone_lily_gallery_garden_merged.json"
    merged_json.write_text(json.dumps(terrain_data))
    print(f"Merged terrain + Gallery + Stage 2 Garden: {len(merged_voxels)} voxels -> {merged_json}")


if __name__ == "__main__":
    main()
