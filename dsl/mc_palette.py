"""Perceptual CIELAB GTNH Palette Solver & Texture Noise Analyzer.

Computes perceptual CIELAB (L*, a*, b*) colors and visual noise/busyness scores
across the GTNH 2.9.x block catalog (using real extracted 16x16 JAR textures from
`renderer/assets/gtnh_textures.json` when available, with seamless fallback to
`mc_blocks.REGISTRY`).

Provides:
- `rgb_to_lab`, `lab_distance`, `parse_color`
- `nearest_blocks(target, k=5, max_noise=..., opaque_only=..., emissive=...)`
- `solve_gradient(start, end, stops=5, max_noise=...)`
- `suggest_60_30_10_palette(primary, accent_color=..., mood=...)`
"""

from __future__ import annotations

import base64
import io
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple, Union

from mc_blocks import BlockSpec, REGISTRY

ColorLike = Union[str, Tuple[int, int, int]]

_DEFAULT_ATLAS = Path(__file__).resolve().parent.parent / "renderer" / "assets" / "gtnh_textures.json"

# Heuristic visual busyness (0.0 = ultra smooth, 1.0 = very noisy) when real PNG atlas isn't extracted
_TEX_NOISE_HINT: Dict[str, float] = {
    "quartz_block": 0.08,
    "hardened_clay": 0.10,
    "smooth_stone": 0.12,
    "iron_block": 0.14,
    "wool": 0.18,
    "sandstone": 0.20,
    "stone": 0.24,
    "obsidian": 0.26,
    "nether_brick": 0.28,
    "stone_brick": 0.30,
    "chiseled_stone_brick": 0.36,
    "bricks": 0.38,
    "oak_planks": 0.30,
    "spruce_planks": 0.30,
    "birch_planks": 0.28,
    "dark_oak_planks": 0.30,
    "cobblestone": 0.55,
    "mossy_cobblestone": 0.62,
    "glowstone": 0.52,
    "bookshelf": 0.72,
    "bedrock": 0.85,
}


# ---------------------------------------------------------------------------
# sRGB <-> CIELAB (D65) perceptual color math
# ---------------------------------------------------------------------------
def _srgb_to_linear(c: float) -> float:
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb_to_lab(rgb: Tuple[int, int, int]) -> Tuple[float, float, float]:
    r, g, b = _srgb_to_linear(rgb[0]), _srgb_to_linear(rgb[1]), _srgb_to_linear(rgb[2])
    # Linear sRGB -> XYZ (D65)
    x = (r * 0.4124564 + g * 0.3575761 + b * 0.1804375) / 0.95047
    y = (r * 0.2126729 + g * 0.7151522 + b * 0.0721750) / 1.00000
    z = (r * 0.0193339 + g * 0.1191920 + b * 0.9503041) / 1.08883

    def f(t: float) -> float:
        return t ** (1.0 / 3.0) if t > 0.008856 else (7.787 * t + 16.0 / 116.0)

    fx, fy, fz = f(x), f(y), f(z)
    L = 116.0 * fy - 16.0
    a = 500.0 * (fx - fy)
    b_ = 200.0 * (fy - fz)
    return (L, a, b_)


def lab_distance(c1: Tuple[float, float, float], c2: Tuple[float, float, float]) -> float:
    return math.sqrt((c1[0] - c2[0]) ** 2 + (c1[1] - c2[1]) ** 2 + (c1[2] - c2[2]) ** 2)


@dataclass(frozen=True)
class BlockColorProfile:
    alias: str
    spec: BlockSpec
    rgb: Tuple[int, int, int]
    lab: Tuple[float, float, float]
    noise: float  # 0.0 (smooth) .. 1.0 (busy)
    from_atlas: bool = False


_PROFILE_CACHE: Optional[Dict[str, BlockColorProfile]] = None


def _analyze_png_data_uri(uri: str) -> Optional[Tuple[Tuple[int, int, int], float]]:
    if not uri.startswith("data:image/png;base64,"):
        return None
    try:
        from PIL import Image

        raw = base64.b64decode(uri.split(",", 1)[1])
        im = Image.open(io.BytesIO(raw)).convert("RGBA")
        pixels = [p for p in im.getdata() if p[3] >= 32]
        if not pixels:
            return None
        n = len(pixels)
        mr = sum(p[0] for p in pixels) / n
        mg = sum(p[1] for p in pixels) / n
        mb = sum(p[2] for p in pixels) / n
        # Luminance std-dev normalized to [0..1]
        lums = [0.299 * p[0] + 0.587 * p[1] + 0.114 * p[2] for p in pixels]
        ml = sum(lums) / n
        var = sum((lv - ml) ** 2 for lv in lums) / n
        noise = min(1.0, math.sqrt(var) / 64.0)
        return ((int(round(mr)), int(round(mg)), int(round(mb))), noise)
    except Exception:
        return None


def load_profiles(atlas_path: Optional[Path] = None, *, force_reload: bool = False) -> Dict[str, BlockColorProfile]:
    """Compute (and cache) CIELAB color + noise profiles for all blocks in mc_blocks.REGISTRY."""
    global _PROFILE_CACHE
    if _PROFILE_CACHE is not None and not force_reload and atlas_path is None:
        return _PROFILE_CACHE

    ap = atlas_path or _DEFAULT_ATLAS
    atlas: Dict[str, str] = {}
    if ap.exists():
        try:
            atlas = json.loads(ap.read_text(encoding="utf-8"))
        except Exception:
            atlas = {}

    profiles: Dict[str, BlockColorProfile] = {}
    for alias, spec in REGISTRY.items():
        if spec.shape == "air":
            continue
        uri = atlas.get(alias) or atlas.get(spec.mc_name)
        analyzed = _analyze_png_data_uri(uri) if uri else None
        if analyzed is not None:
            rgb, noise = analyzed
            from_atlas = True
        else:
            rgb = spec.color
            noise = _TEX_NOISE_HINT.get(spec.tex_key, 0.32)
            from_atlas = False
        profiles[alias] = BlockColorProfile(
            alias=alias, spec=spec, rgb=rgb, lab=rgb_to_lab(rgb), noise=noise, from_atlas=from_atlas
        )

    if atlas_path is None:
        _PROFILE_CACHE = profiles
    return profiles


def parse_color(color_or_alias: ColorLike) -> Tuple[float, float, float]:
    """Convert an RGB tuple, '#RRGGBB' hex string, or block alias into CIELAB."""
    if isinstance(color_or_alias, tuple):
        return rgb_to_lab(color_or_alias)
    s = color_or_alias.strip()
    if s.startswith("#") and len(s) == 7:
        r = int(s[1:3], 16)
        g = int(s[3:5], 16)
        b = int(s[5:7], 16)
        return rgb_to_lab((r, g, b))
    profs = load_profiles()
    if s in profs:
        return profs[s].lab
    raise KeyError(f"Unknown color or block alias '{color_or_alias}'. Use '#RRGGBB', (r,g,b), or a mc_blocks alias.")


def nearest_blocks(
    target: ColorLike,
    *,
    k: int = 5,
    max_noise: Optional[float] = None,
    opaque_only: bool = True,
    emissive: Optional[bool] = None,
    full_cube_only: bool = True,
    exclude: Optional[Iterable[str]] = None,
) -> List[Tuple[str, float]]:
    """Return top-k `(alias, delta_e)` GTNH blocks closest in perceptual CIELAB space to `target`."""
    t_lab = parse_color(target)
    excl: Set[str] = set(exclude or ())
    profs = load_profiles()

    scored: List[Tuple[float, str]] = []
    seen_mc: Set[Tuple[str, int]] = set()
    for alias, prof in profs.items():
        if alias in excl:
            continue
        sp = prof.spec
        if opaque_only and not sp.occludes:
            continue
        if full_cube_only and sp.shape != "full":
            continue
        if max_noise is not None and prof.noise > max_noise:
            continue
        if emissive is True and sp.light <= 0:
            continue
        if emissive is False and sp.light > 0:
            continue
        # Deduplicate aliases pointing to identical (mc_name, meta)
        mkey = (sp.mc_name, sp.meta)
        if mkey in seen_mc:
            continue
        seen_mc.add(mkey)
        scored.append((lab_distance(t_lab, prof.lab), alias))

    scored.sort()
    return [(alias, round(de, 2)) for de, alias in scored[:k]]


def solve_gradient(
    start: ColorLike,
    end: ColorLike,
    *,
    stops: int = 5,
    max_noise: float = 0.45,
    opaque_only: bool = True,
    emissive: Optional[bool] = False,
    exclude: Optional[Iterable[str]] = None,
) -> List[str]:
    """Synthesize a perceptually smooth multi-stop GTNH masonry gradient in CIELAB space."""
    if stops < 2:
        raise ValueError("solve_gradient requires stops >= 2.")
    lab0 = parse_color(start)
    lab1 = parse_color(end)
    used: Set[str] = set(exclude or ())
    result: List[str] = []

    for i in range(stops):
        t = i / (stops - 1)
        target_lab = (
            lab0[0] + (lab1[0] - lab0[0]) * t,
            lab0[1] + (lab1[1] - lab0[1]) * t,
            lab0[2] + (lab1[2] - lab0[2]) * t,
        )
        # Search directly in Lab space
        profs = load_profiles()
        best_alias: Optional[str] = None
        best_de = 1e9
        for alias, prof in profs.items():
            if alias in used:
                continue
            sp = prof.spec
            if opaque_only and not sp.occludes:
                continue
            if sp.shape != "full":
                continue
            if prof.noise > max_noise:
                continue
            if emissive is False and sp.light > 0:
                continue
            if emissive is True and sp.light <= 0:
                continue
            de = lab_distance(target_lab, prof.lab)
            if de < best_de:
                best_de = de
                best_alias = alias
        if best_alias is not None:
            used.add(best_alias)
            result.append(best_alias)
    return result


def suggest_60_30_10_palette(
    primary_wall: ColorLike,
    *,
    accent_color: Optional[ColorLike] = None,
    mood: str = "dark",  # "dark" | "light" | "arcane"
) -> Dict[str, str]:
    """Generate a harmonious 60/30/10 GTNH palette dict with guaranteed value contrast."""
    profs = load_profiles()
    wall_lab = parse_color(primary_wall)
    wall_alias = primary_wall if isinstance(primary_wall, str) and primary_wall in profs else nearest_blocks(primary_wall, k=1, max_noise=0.35, emissive=False)[0][0]

    # Pick a contrasting 30% frame (darker if wall is light, lighter/richer if wall is very dark)
    if wall_lab[0] > 55.0:
        frame_target = (max(12.0, wall_lab[0] - 38.0), wall_lab[1] * 0.6, wall_lab[2] * 0.6)
    else:
        frame_target = (min(78.0, wall_lab[0] + 24.0), wall_lab[1] * 0.8, wall_lab[2] * 0.8)

    def _pick_lab(tlab: Tuple[float, float, float], excl: Set[str], emissive: bool = False, max_noise: float = 0.40) -> str:
        best = wall_alias
        bde = 1e9
        for a, p in profs.items():
            if a in excl or not p.spec.occludes or p.spec.shape != "full":
                continue
            if p.noise > max_noise:
                continue
            if emissive and p.spec.light <= 0:
                continue
            if not emissive and p.spec.light > 0:
                continue
            de = lab_distance(tlab, p.lab)
            if de < bde:
                bde = de
                best = a
        return best

    used = {wall_alias}
    frame_alias = _pick_lab(frame_target, used, emissive=False)
    used.add(frame_alias)
    found_target = (max(10.0, min(wall_lab[0], frame_target[0]) - 8.0), frame_target[1], frame_target[2])
    found_alias = _pick_lab(found_target, used, emissive=False)
    used.add(found_alias)
    floor_target = (max(18.0, min(88.0, (wall_lab[0] + frame_target[0]) * 0.5)), 0.0, 0.0)
    floor_alias = _pick_lab(floor_target, used, emissive=False, max_noise=0.35)
    used.add(floor_alias)

    if accent_color is not None:
        acc_lab = parse_color(accent_color)
        accent_alias = _pick_lab(acc_lab, used, emissive=False, max_noise=0.55)
        light_alias = _pick_lab(acc_lab, set(), emissive=True, max_noise=0.65)
    elif mood == "arcane":
        accent_alias = "chisel_voidstone_runic_purple"
        light_alias = "color_glowstone_purple"
    elif mood == "light":
        accent_alias = "chisel_nether_brass"
        light_alias = "lit_redstone_lamp"
    else:
        accent_alias = "chisel_nether_brass"
        light_alias = "lantern"

    glass_alias = "purple_stained_glass_pane" if mood == "arcane" else "cyan_stained_glass_pane"
    return {
        "wall": wall_alias,
        "frame": frame_alias,
        "foundation": found_alias,
        "trim": frame_alias,
        "floor": floor_alias,
        "accent": accent_alias,
        "light": light_alias,
        "glass": glass_alias,
    }
