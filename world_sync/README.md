# GTNH World Snapshot Sync (Zero-Mod, Read-Only)

This module gives the agent **strictly read-only** access to an existing GTNH 2.9.x server without installing any server mods, opening firewall ports, or exposing RCON.

## How It Works

1. **On your GTNH server host:** `server_snapshot.sh` copies `level.dat` (which holds Forge's `FML.ItemData` block ID → `modid:name` map) plus **only** the Anvil `.mca` region files covering your base, packs them into `latest.tar.gz` (typically 2–15 MB), and uploads it to a Google Drive folder using `rclone`.
2. **In this agent workspace:** `world_cli.py` pulls the latest snapshot via the connected `gdrive` plugin, decodes **EndlessIDs** 1.7.10 chunk NBT (`Blocks`/`Add`/`BlocksB2Hi`/`BlocksB3`, `Data`/`Data1High`/`Data2`, `Biomes16v2`, `BlockLight`/`SkyLight`, `TileEntities`), surveys terrain/biomes/lighting/chunk boundaries, and exports any bounding box directly into:
   - `gtnh-base-designer` JSON + Three.js 3D HTML viewer & contact sheet (`renderer/render_build.py`)
   - GTNH 1.7.10 Schematica `.schematic` (with automatic local ID remapping for EndlessIDs > 4095)

---

## One-Time Server Setup (Self-Hosted Linux / Docker)

### 1. Install & configure `rclone` for Google Drive
```bash
curl https://rclone.org/install.sh | sudo bash
rclone config
# Create a remote named "gdrive" of type "drive" (Google Drive)
# Tip: create a dedicated Drive folder, e.g. "gtnh-snapshots"
```

### 2. Run a manual snapshot (test it once)
Replace `/path/to/gtnh/World` and your base's approximate `X,Z` coordinates:
```bash
chmod +x world_sync/server_snapshot.sh
./world_sync/server_snapshot.sh \
  --world /path/to/gtnh/World \
  --center 120,-340 \
  --radius 256 \
  --dims 0 \
  --rclone-dest gdrive:gtnh-snapshots/latest.tar.gz
```
- **Multi-dimension bases** (e.g. Overworld + Personal Dimension): pass `--dims 0,180` (check your world's `DIM*` folder name).
- **Optional clean flush** if your server runs in `tmux`, `screen`, or `docker`: add `--tmux gtnh`, `--screen gtnh`, or `--docker gtnh-server` (runs `save-off` → `save-all` → copy → `save-on`).

### 3. (Optional) Schedule periodic snapshots via cron
```cron
# Every 30 minutes
*/30 * * * * /path/to/server_snapshot.sh --world /path/to/gtnh/World --center 120,-340 --radius 256 --dims 0 --rclone-dest gdrive:gtnh-snapshots/latest.tar.gz >/tmp/gtnh-snap.log 2>&1
```

### 4. Grant Drive access to the snapshot file
Google Drive's `drive.file` scope grants access per file (folder grants do not inherit to pre-existing files inside). Share/attach the `.zip` or `latest.tar.gz` **file itself** once — when `rclone copyto` overwrites that same filename in place, Google Drive keeps the same file ID so no re-granting is needed.

---

## Agent-Side Workflow

```bash
# 1. Fetch & extract a ServerUtilities .zip or server_snapshot.sh .tar.gz from Google Drive
python3 world_sync/world_cli.py fetch-gdrive \
  --file-id <FILE_ID> \
  --out-dir out/server_snapshot

# 2. Inspect world metadata, dimensions, player positions/bed spawns, and base hotspots
python3 world_sync/world_cli.py inspect out/server_snapshot/world --dim 0 --hotspots 0

# 3. Survey terrain elevation, biomes, lighting, and top blocks in a bounding box
python3 world_sync/world_cli.py survey out/server_snapshot/world \
  --box 16,88,48,79,115,95 --dim 0

# 4. Export an existing base section to gtnh-base-designer JSON, .schematic, and 3D viewer
python3 world_sync/world_cli.py export out/server_snapshot/world \
  --box 16,88,48,79,115,95 \
  --name existing_base \
  --out-dir out/existing_base \
  --schematic --render
```

---

## Single-Player Creative Preview World Builder (`preview_world.py`)

Build a lightweight (~4–15 MB) single-player Creative `.zip` from a full GTNH server backup by keeping only the Overworld chunks around your base + pasted designs (all other chunks regenerate naturally from the original seed), stamping one or more `.schematic` builds with full EndlessIDs (24-bit IDs, 16-bit metadata) and lossless TileEntity / Forge Microblocks NBT, and optionally uploading straight to Google Drive:

```bash
python3 world_sync/preview_world.py \
  --source /tmp/gtnh_backup.zip \
  --out /tmp/gtnh_base_preview.zip \
  --name "GTNH_Base_Preview" \
  --paste-meta designs/south_a_thaumcraft_citadel/paste_meta.json \
  --paste path/to/bee_design.schematic@X,Y,Z \
  --margin-chunks 8 \
  --spawn 120,68,76 \
  --upload-gdrive-folder <GDRIVE_FOLDER_ID>
```

You can also pass `--manifest preview_manifest.json` for repeatable multi-build specs:
```json
{
  "world_name": "GTNH_Base_Preview",
  "spawn": [120, 68, 76],
  "keep_boxes": [[-64, -64, 256, 256]],
  "pastes": [
    {"paste_meta": "designs/south_a_thaumcraft_citadel/paste_meta.json"},
    {"schematic": "designs/bee/schematics/bee_full.schematic", "origin": [0, 64, 0], "label": "bee"}
  ]
}
```
Unzip the output directly into your GTNH client's `saves/` folder and open it in Singleplayer.

