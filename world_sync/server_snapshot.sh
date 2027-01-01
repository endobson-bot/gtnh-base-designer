#!/usr/bin/env bash
# Zero-mod, strictly read-only GTNH world snapshot uploader.
#
# Runs on your GTNH server host (manually or via cron/systemd timer).
# Packages level.dat + ONLY the Anvil region (.mca) files covering your base
# so uploads stay small (typically a few MB instead of gigabytes), and uploads
# to Google Drive via rclone (or writes a local .tar.gz).
#
# Example (Overworld base around X=120, Z=-340, 256-block radius, upload to Drive):
#   ./server_snapshot.sh \
#     --world /path/to/gtnh/World \
#     --center 120,-340 \
#     --radius 256 \
#     --dims 0 \
#     --rclone-dest gdrive:gtnh-snapshots/latest.tar.gz
#
# Optional: flush in-memory chunks cleanly before copying (if using tmux/screen/docker):
#   --tmux gtnh        (or --screen gtnh  or  --docker gtnh-server)

set -euo pipefail

WORLD_DIR=""
CENTER=""
RADIUS=256
DIMS="0"
OUT_TAR="/tmp/gtnh-world-snapshot-latest.tar.gz"
RCLONE_DEST=""
TMUX_SESSION=""
SCREEN_SESSION=""
DOCKER_CONTAINER=""

usage() {
  sed -n '2,20p' "$0"
  exit 1
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --world) WORLD_DIR="$2"; shift 2 ;;
    --center) CENTER="$2"; shift 2 ;;
    --radius) RADIUS="$2"; shift 2 ;;
    --dims) DIMS="$2"; shift 2 ;;
    --out) OUT_TAR="$2"; shift 2 ;;
    --rclone-dest) RCLONE_DEST="$2"; shift 2 ;;
    --tmux) TMUX_SESSION="$2"; shift 2 ;;
    --screen) SCREEN_SESSION="$2"; shift 2 ;;
    --docker) DOCKER_CONTAINER="$2"; shift 2 ;;
    -h|--help) usage ;;
    *) echo "Unknown argument: $1" >&2; usage ;;
  esac
done

if [[ -z "$WORLD_DIR" || ! -f "$WORLD_DIR/level.dat" ]]; then
  echo "ERROR: --world must point to a GTNH world directory containing level.dat" >&2
  exit 1
fi

STAGE_DIR="$(mktemp -d /tmp/gtnh-snap.XXXXXX)"
cleanup() {
  rm -rf "$STAGE_DIR"
}
trap cleanup EXIT

send_mc_cmd() {
  local cmd="$1"
  if [[ -n "$TMUX_SESSION" ]]; then
    tmux send-keys -t "$TMUX_SESSION" "$cmd" C-m
  elif [[ -n "$SCREEN_SESSION" ]]; then
    screen -S "$SCREEN_SESSION" -p 0 -X stuff "${cmd}$(printf '\r')"
  elif [[ -n "$DOCKER_CONTAINER" ]]; then
    docker exec "$DOCKER_CONTAINER" rcon-cli "$cmd" >/dev/null 2>&1 || true
  fi
}

# Optional safe flush so copied .mca files are consistent
FLUSHED="false"
if [[ -n "$TMUX_SESSION" || -n "$SCREEN_SESSION" || -n "$DOCKER_CONTAINER" ]]; then
  echo "[snapshot] Flushing server world..."
  send_mc_cmd "save-off"
  send_mc_cmd "save-all"
  sleep 3
  FLUSHED="true"
fi

restore_save() {
  if [[ "$FLUSHED" == "true" ]]; then
    send_mc_cmd "save-on"
    FLUSHED="false"
  fi
}
trap 'restore_save; cleanup' EXIT

# Copy level.dat (contains FML.ItemData numeric block ID -> modid:name registry)
cp -p "$WORLD_DIR/level.dat" "$STAGE_DIR/level.dat"

# Compute region bounds if --center X,Z is provided; otherwise copy all .mca files in selected dims
MIN_RX="" MAX_RX="" MIN_RZ="" MAX_RZ=""
if [[ -n "$CENTER" ]]; then
  CX="${CENTER%,*}"
  CZ="${CENTER#*,}"
  # Floor division by 512 (each .mca region is 32x32 chunks = 512x512 blocks)
  read -r MIN_RX MAX_RX MIN_RZ MAX_RZ < <(python3 -c "
import math
cx, cz, r = int('$CX'), int('$CZ'), int('$RADIUS')
print(math.floor((cx - r) / 512), math.floor((cx + r) / 512),
      math.floor((cz - r) / 512), math.floor((cz + r) / 512))
")
  echo "[snapshot] Selecting regions rx=[$MIN_RX..$MAX_RX], rz=[$MIN_RZ..$MAX_RZ] around ($CX, $CZ) +/- $RADIUS"
fi

IFS=',' read -ra DIM_ARR <<< "$DIMS"
COPIED_REGIONS=0
for dim in "${DIM_ARR[@]}"; do
  dim="$(echo "$dim" | tr -d ' ')"
  if [[ "$dim" == "0" ]]; then
    SRC_RDIR="$WORLD_DIR/region"
    DST_RDIR="$STAGE_DIR/region"
  else
    SRC_RDIR="$WORLD_DIR/DIM${dim}/region"
    DST_RDIR="$STAGE_DIR/DIM${dim}/region"
  fi
  if [[ ! -d "$SRC_RDIR" ]]; then
    echo "[snapshot] Skipping dim $dim (not found: $SRC_RDIR)"
    continue
  fi
  mkdir -p "$DST_RDIR"
  if [[ -n "$MIN_RX" ]]; then
    for rx in $(seq "$MIN_RX" "$MAX_RX"); do
      for rz in $(seq "$MIN_RZ" "$MAX_RZ"); do
        f="$SRC_RDIR/r.${rx}.${rz}.mca"
        if [[ -f "$f" ]]; then
          cp -p "$f" "$DST_RDIR/"
          COPIED_REGIONS=$((COPIED_REGIONS + 1))
        fi
      done
    done
  else
    shopt -s nullglob
    for f in "$SRC_RDIR"/r.*.*.mca; do
      cp -p "$f" "$DST_RDIR/"
      COPIED_REGIONS=$((COPIED_REGIONS + 1))
    done
    shopt -u nullglob
  fi
done

restore_save

# Write snapshot metadata
cat > "$STAGE_DIR/snapshot_meta.json" <<EOF
{
  "created_utc": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "center": "${CENTER}",
  "radius_blocks": ${RADIUS},
  "dims": "${DIMS}",
  "copied_region_files": ${COPIED_REGIONS}
}
EOF

echo "[snapshot] Packing $COPIED_REGIONS region file(s) + level.dat -> $OUT_TAR"
tar -C "$STAGE_DIR" -czf "$OUT_TAR" .
SIZE_MB="$(du -m "$OUT_TAR" | cut -f1)"
echo "[snapshot] Archive size: ${SIZE_MB} MB"

if [[ -n "$RCLONE_DEST" ]]; then
  if ! command -v rclone >/dev/null 2>&1; then
    echo "ERROR: rclone is not installed. Install rclone or omit --rclone-dest." >&2
    exit 1
  fi
  echo "[snapshot] Uploading to $RCLONE_DEST via rclone..."
  rclone copyto "$OUT_TAR" "$RCLONE_DEST"
  echo "[snapshot] Upload complete."
fi
