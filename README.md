# GTNH Base Designer

Parametric decorative base layout designer for **GregTech: New Horizons (GTNH 2.9.2 / Minecraft 1.7.10)** with a 3-stage visual iteration pipeline:

1. **Parametric Voxel DSL & Schematica I/O (`dsl/`)**
   - Composable Python primitives (`Build`, palette tokens, pillars, arches, pitched gable roofs, mirroring, stairs/slabs/panes/fences).
   - Vanilla 1.7.10 block registry (`dsl/mc_blocks.py`), extensible to modded GTNH blocks.
   - Structural & gameplay linter (16×16 chunk alignment, floating blocks, multiblock clearance zones, interior mob-spawn light checks) + Bill of Materials.
   - Pure-Python 1.7.10 **Schematica `.schematic` exporter & importer** (`dsl/mc_schematic.py`), verified against `GTNewHorizons/Schematica`.

2. **Fast Three.js Voxel Renderer & Interactive 3D Viewer (`renderer/`)**
   - Headless multi-angle PNG contact sheets (`iso_front`, `iso_back`, elevations, cutaway floorplan, interior eye-level) in ~3 seconds via Playwright + SwiftShader WebGL.
   - Self-contained interactive 3D `.html` viewer with orbit/pan/zoom, Y-layer slicer, 16×16 chunk grid overlay, Day/Dusk lighting, block hover inspector, and live BOM.

3. **Warm Headless GTNH 2.9.2 + Complementary Unbound Beauty-Shot Daemon (`gtnh_render/`)**
   - Boots full **GTNH 2.9.2** (Java 21 + LWJGL3ify + Angelica + **Complementary Shaders Unbound**) under `Xvfb` + Mesa `llvmpipe` into a superflat creative studio world (`render_studio`).
   - Uses a lightweight Forge 1.7.10 client mod (`gtnh_render/bridge_mod/RenderBridgeMod.java`) to auto-launch the studio world, stay parked at 5 FPS while idle, and hot-reload `.schematic` builds + capture 1280×720 HUD-free day/sunset beauty shots in ~16 seconds per shot.

## Demo Output (1-Chunk Vanilla 1.7.10 Workshop Module in GTNH 2.9.2 + Complementary Unbound)

![Workshop Demo Beauty Shots](docs/workshop_demo_unbound.png)

## Quick Start

```bash
# 1. Generate blueprint JSON + .schematic
python3 examples/workshop_demo.py

# 2. Fast Three.js multi-angle PNGs + interactive 3D HTML viewer (~3s)
python3 renderer/render_build.py out/workshop_demo/workshop_demo.json \
  --out-dir out/workshop_demo/three_renders \
  --html out/workshop_demo/viewer.html

# 3. (One-time) Assemble GTNH 2.9.2 runtime & compile RenderBridgeMod
python3 gtnh_render/setup_gtnh.py

# 4. Boot warm headless GTNH 2.9.2 daemon (~4 min once, then stays warm)
python3 gtnh_render/daemon.py run-daemon &
python3 gtnh_render/daemon.py wait-ready

# 5. Render in-game Complementary Unbound beauty shots (~16s/shot)
python3 gtnh_render/daemon.py render \
  out/workshop_demo/workshop_demo.json \
  out/workshop_demo/workshop_demo.schematic \
  --out-dir out/workshop_demo/gtnh_unbound
```
