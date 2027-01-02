# GTNH Base Designer

Parametric decorative base layout designer for **GregTech: New Horizons (GTNH 2.9.2 / Minecraft 1.7.10)** with a 3-stage visual iteration pipeline:

1. **Parametric Voxel DSL, Complex TileEntities & Two-Stage Schematica I/O (`dsl/`)**
   - Composable Python primitives (`Build`, palette tokens, pillars, arches, pitched gable roofs, mirroring, stairs/slabs/panes/fences).
   - **Two-Stage Complex Block Support (`dsl/mc_complex.py`)**:
     - **Stage 1 (Structural Shell):** Standard block+meta voxels (`*_stage1_shell.schematic`), 100% Schematica-printer safe.
     - **Stage 2A (Schematica-printable TileEntities):** **Forge Microblocks** (`micro_cover`, `micro_hollow`, `micro_strip`, `micro_corner`, `micro_post`, `micro_wainscot`, `micro_cornice_ring` with multi-part cell merging), **ArchitectureCraft** (`arch_shape`), and **Carpenter's Blocks** (`carpenter_slope` with EndlessIDs-portable `cbUniqueId`).
     - **Stage 2B (Manual / Guide TEs & Entities):** **EnderIO Painted Blocks** (`enderio_painted`), GregTech machine mockups, Thaumcraft/BiblioCraft/Vanilla TileEntities (`tile_entity`), and entities (`add_entity`).
   - Structural & gameplay linter (16×16 chunk alignment, floating blocks, multiblock clearance zones, interior mob-spawn light checks including luminous microblocks/painted glowstone) + **Stage-split Bill of Materials**.
   - Pure-Python 1.7.10 **Schematica `.schematic` exporter & importer** (`dsl/mc_schematic.py`) with full typed NBT `TileEntities`/`Entities`, `DataHigh`/`AddBlocksHigh`, and `export_two_stage()`.

2. **Fast Three.js Voxel Renderer & Interactive 3D Viewer (`renderer/`)**
   - Headless multi-angle PNG contact sheets (`iso_front`, `iso_back`, elevations, cutaway floorplan, interior eye-level) + `--compare-stages` (`stage1_vs_stage2.png`) in ~3 seconds via Playwright + SwiftShader WebGL.
   - Sub-voxel meshing for boxes, sloped wedges, and cylinders; **Stage toggle (`All` / `Stage 1` / `Stage 2 Focus` ghosted shell)**; multi-part microblock/TE hover inspector; and **Stage-split BOM tabs**.

3. **Warm Headless GTNH 2.9.2 + Complementary Unbound Beauty-Shot Daemon (`gtnh_render/`)**
   - Boots full **GTNH 2.9.2** (Java 21 + LWJGL3ify + Angelica + **Complementary Shaders Unbound**) under `Xvfb` + Mesa `llvmpipe` into a superflat creative studio world (`render_studio`).
   - `RenderBridgeMod.java` pastes both blocks and **TileEntities** (including `TileMultipart.createFromNBT` + `MultipartHelper.sendDescPacket` for Forge Microblocks and `cbUniqueId` item remapping for Carpenter's Blocks), and `daemon.py compare-stages` renders side-by-side Stage 1 vs. Full beauty comparisons.

## Two-Stage Complex Blocks Demo (Stage 1 Shell vs. Combined vs. Stage 2 Focus)

![Two-Stage Pavilion Comparison](docs/two_stage_pavilion_comparison.png)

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

## Survival Staging & Drag-and-Drop Schematica Export

For large survival builds, the pipeline splits designs into a verified **100% disjoint partition** of tight-bounding-box stage schematics (shape-first, underwater-once, accents-last, real Stage 2B functional blocks, and progression-gated late stages) so Schematica's `Materials = 0` works as a per-stage checksum:

- **In-Game Base Building & Progression Tracker:** [`TASKS.md`](TASKS.md)
- **Active Roadmap & Checklists:** [`designs/SURVIVAL_BUILD_ROADMAP.md`](designs/SURVIVAL_BUILD_ROADMAP.md)
- **Ready-to-Drop `schematics/` Folder (with `Coordinates.json`):** [`designs/schematics/`](designs/schematics/)
- **Stage Slicer & Drop-In Builder:**
  ```bash
  # Re-slice South A Citadel into 15 tight stage schematics + refresh bundle
  python3 examples/export_south_a_stages.py --refresh-bundle

  # Rebuild ready-to-drag-and-drop designs/schematics/ + Coordinates.json
  python3 examples/export_schematica_dropin.py --worlds Reizor GTNH_Base_Preview_Bee_And_Thaumcraft
  ```

