"""Assemble a headless GTNH 2.9.2 (Java 17-26 / LWJGL3ify) runtime from an extracted MultiMC instance.

- Parses mmc-pack.json and patches/*.json
- Downloads Linux x86_64 libraries, Minecraft 1.7.10 client jar, and 1.7.10 assets in parallel
- Installs Complementary Unbound shaderpack and configures Angelica/Iris + options.txt
- Generates a superflat creative world (saves/render_studio/level.dat)
- Writes launch_spec.json with exact classpath, jvm_args, main_class, and game_args
"""

from __future__ import annotations

import concurrent.futures
import gzip
import io
import json
import os
import shutil
import struct
import sys
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


def _download_one(url: str, dest: Path) -> Tuple[str, bool, str]:
    import time
    if dest.exists() and dest.stat().st_size > 0:
        return (str(dest), True, "cached")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    urls = [url]
    if url.startswith("https://repo1.maven.org/maven2/"):
        urls.append(url.replace("https://repo1.maven.org/maven2/", "https://maven-central.storage-download.googleapis.com/maven2/", 1))
    last_err = ""
    for candidate_url in urls:
        for attempt in range(3):
            try:
                req = urllib.request.Request(candidate_url, headers={"User-Agent": "gtnh-base-designer/1.0"})
                with urllib.request.urlopen(req, timeout=60) as resp, open(tmp, "wb") as out:
                    shutil.copyfileobj(resp, out)
                tmp.replace(dest)
                return (str(dest), True, "downloaded")
            except Exception as e:
                last_err = f"{candidate_url} -> {e}"
                if tmp.exists():
                    tmp.unlink()
                if "429" in str(e):
                    break  # immediately try mirror
                if "503" in str(e) or "502" in str(e):
                    time.sleep(1.5 * (attempt + 1))
                    continue
                break
    return (str(dest), False, last_err)


def _rules_allow_linux(rules: Optional[List[Dict[str, Any]]]) -> bool:
    if not rules:
        return True
    allowed = False
    for r in rules:
        action = r.get("action", "allow")
        os_req = r.get("os")
        if os_req is None:
            matched = True
        else:
            name = os_req.get("name", "")
            matched = name in ("linux", "linux-x86_64")
        if matched:
            allowed = (action == "allow")
    return allowed


def _maven_path(coord: str, classifier: Optional[str] = None) -> str:
    parts = coord.split(":")
    group = parts[0].replace(".", "/")
    artifact = parts[1]
    version = parts[2]
    cls = classifier or (parts[3] if len(parts) > 3 else None)
    ext = "jar"
    if cls and "@" in cls:
        cls, ext = cls.split("@", 1)
    elif "@" in version:
        version, ext = version.split("@", 1)
    fname = f"{artifact}-{version}-{cls}.{ext}" if cls else f"{artifact}-{version}.{ext}"
    return f"{group}/{artifact}/{version}/{fname}"


def _write_superflat_level_dat(world_dir: Path) -> None:
    """Write a minimal valid 1.7.10 superflat creative level.dat."""
    world_dir.mkdir(parents=True, exist_ok=True)
    buf = io.BytesIO()

    def w_str(s: str) -> None:
        b = s.encode("utf-8")
        buf.write(struct.pack(">H", len(b)))
        buf.write(b)

    def hdr(t: int, name: str) -> None:
        buf.write(struct.pack(">B", t))
        w_str(name)

    def w_byte(name: str, v: int) -> None:
        hdr(1, name); buf.write(struct.pack(">b", v))

    def w_int(name: str, v: int) -> None:
        hdr(3, name); buf.write(struct.pack(">i", v))

    def w_long(name: str, v: int) -> None:
        hdr(4, name); buf.write(struct.pack(">q", v))

    def w_string(name: str, v: str) -> None:
        hdr(8, name); w_str(v)

    hdr(10, "")  # root compound
    hdr(10, "Data")
    w_int("version", 19133)
    w_byte("initialized", 1)
    w_string("LevelName", "render_studio")
    w_string("generatorName", "flat")
    w_int("generatorVersion", 0)
    w_string("generatorOptions", "2;7,2x3,2;1;")  # y=0 bedrock, y=1..2 dirt, y=3 grass, build at y=4
    w_long("RandomSeed", 42)
    w_byte("MapFeatures", 0)
    w_long("LastPlayed", 1700000000000)
    w_byte("allowCommands", 1)
    w_byte("hardcore", 0)
    w_int("GameType", 1)  # Creative
    w_long("Time", 6000)
    w_long("DayTime", 6000)
    w_int("SpawnX", 8)
    w_int("SpawnY", 5)
    w_int("SpawnZ", 22)
    w_byte("raining", 0)
    w_int("rainTime", 1000000)
    w_byte("thundering", 0)
    w_int("thunderTime", 1000000)

    hdr(10, "GameRules")
    w_string("doDaylightCycle", "false")
    w_string("doMobSpawning", "false")
    w_string("doFireTick", "false")
    w_string("mobGriefing", "false")
    w_string("keepInventory", "true")
    buf.write(b"\x00")  # end GameRules

    buf.write(b"\x00")  # end Data
    buf.write(b"\x00")  # end root

    with gzip.open(world_dir / "level.dat", "wb") as f:
        f.write(buf.getvalue())


def setup(runtime_dir: Path) -> Dict[str, Any]:
    inst_dir = runtime_dir / "instance" / "GT New Horizons 2.9.2"
    mc_dir = inst_dir / ".minecraft"
    patches_dir = inst_dir / "patches"
    libs_cache = runtime_dir / "libraries"
    assets_dir = runtime_dir / "assets"
    libs_cache.mkdir(parents=True, exist_ok=True)
    assets_dir.mkdir(parents=True, exist_ok=True)

    # Load patches in exact mmc-pack.json component order (critical so lwjgl3ify-forgePatches precedes forge!)
    mmc_pack = json.loads((inst_dir / "mmc-pack.json").read_text(encoding="utf-8"))
    patches: List[Dict[str, Any]] = []
    for comp in mmc_pack.get("components", []):
        pfile = patches_dir / f"{comp['uid']}.json"
        if pfile.exists():
            patches.append(json.loads(pfile.read_text(encoding="utf-8")))

    downloads: List[Tuple[str, Path]] = []
    cp_entries: List[Tuple[str, Path]] = []
    cp_index_by_key: Dict[str, int] = {}
    jvm_args: List[str] = []
    tweakers: List[str] = []
    main_class: str = ""
    asset_index_info: Optional[Dict[str, Any]] = None

    def add_cp(p: Path, maven_key: Optional[str] = None) -> None:
        key = maven_key or str(p)
        if key in cp_index_by_key:
            # Replace older version with later patch override (e.g. guava 15.0 -> 17.0)
            cp_entries[cp_index_by_key[key]] = (key, p)
        else:
            cp_index_by_key[key] = len(cp_entries)
            cp_entries.append((key, p))

    def coord_key(name: str, classifier: Optional[str] = None) -> str:
        parts = name.split(":")
        cls = classifier or (parts[3] if len(parts) > 3 else "")
        return f"{parts[0]}:{parts[1]}:{cls}"

    for patch in patches:
        if patch.get("mainClass"):
            main_class = patch["mainClass"]
        jvm_args.extend(patch.get("+jvmArgs", []))
        tweakers.extend(patch.get("+tweakers", []))
        if patch.get("assetIndex"):
            asset_index_info = patch["assetIndex"]

        # Main jar (Minecraft 1.7.10 client)
        mj = patch.get("mainJar")
        if mj:
            art = mj["downloads"]["artifact"]
            rel = _maven_path(mj["name"])
            dest = libs_cache / rel
            downloads.append((art["url"], dest))
            add_cp(dest, coord_key(mj["name"]))

        # Libraries
        for lib in patch.get("libraries", []):
            if not _rules_allow_linux(lib.get("rules")):
                continue
            if lib.get("MMC-hint") == "local":
                # Local jar inside inst_dir/libraries/
                parts = lib["name"].split(":")
                fname = f"{parts[1]}-{parts[2]}-{parts[3]}.jar" if len(parts) > 3 else f"{parts[1]}-{parts[2]}.jar"
                local_jar = inst_dir / "libraries" / fname
                if not local_jar.exists():
                    raise FileNotFoundError(f"Missing local library: {local_jar}")
                add_cp(local_jar, coord_key(lib["name"]))
                continue

            dl = lib.get("downloads", {})
            art = dl.get("artifact")
            if art and art.get("url"):
                rel = art.get("path") or _maven_path(lib["name"])
                dest = libs_cache / rel
                downloads.append((art["url"], dest))
                add_cp(dest, coord_key(lib["name"]))
            elif lib.get("url"):
                rel = _maven_path(lib["name"])
                url = lib["url"].rstrip("/") + "/" + rel
                dest = libs_cache / rel
                downloads.append((url, dest))
                add_cp(dest, coord_key(lib["name"]))

            # Linux x86_64 natives classifier (LWJGL3 puts natives-linux on classpath!)
            natives = lib.get("natives", {})
            if "linux" in natives:
                cls = natives["linux"].replace("${arch}", "64")
                cl_info = dl.get("classifiers", {}).get(cls)
                if cl_info and cl_info.get("url"):
                    rel = cl_info.get("path") or _maven_path(lib["name"], cls)
                    dest = libs_cache / rel
                    downloads.append((cl_info["url"], dest))
                    add_cp(dest, coord_key(lib["name"], cls))

    classpath: List[Path] = [p for _, p in cp_entries]

    print(f"Downloading {len(downloads)} jars...")
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        results = list(ex.map(lambda item: _download_one(item[0], item[1]), downloads))
    failed = [r for r in results if not r[1]]
    if failed:
        for f in failed:
            print("FAILED:", f[2], file=sys.stderr)
        raise RuntimeError(f"{len(failed)} library downloads failed")
    print(f"All {len(downloads)} jars ready.")

    # Download 1.7.10 asset index & objects
    asset_index_id = "1.7.10"
    if asset_index_info:
        asset_index_id = asset_index_info["id"]
        idx_dest = assets_dir / "indexes" / f"{asset_index_id}.json"
        _, ok, msg = _download_one(asset_index_info["url"], idx_dest)
        if not ok:
            raise RuntimeError(f"Asset index download failed: {msg}")
        idx_data = json.loads(idx_dest.read_text(encoding="utf-8"))
        objs = idx_data.get("objects", {})
        asset_dls: List[Tuple[str, Path]] = []
        seen_hashes: set[str] = set()
        for obj in objs.values():
            h = obj["hash"]
            if h in seen_hashes:
                continue
            seen_hashes.add(h)
            url = f"https://resources.download.minecraft.net/{h[:2]}/{h}"
            dest = assets_dir / "objects" / h[:2] / h
            asset_dls.append((url, dest))
        print(f"Downloading {len(asset_dls)} Minecraft 1.7.10 asset objects...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=24) as ex:
            ares = list(ex.map(lambda item: _download_one(item[0], item[1]), asset_dls))
        afail = [r for r in ares if not r[1]]
        if afail:
            print(f"Warning: {len(afail)} asset objects failed (non-fatal for visuals)", file=sys.stderr)
        else:
            print(f"All {len(asset_dls)} asset objects ready.")

    # Install Complementary Unbound shaderpack
    shader_zip = runtime_dir / "downloads" / "ComplementaryUnbound_r5.10.1.zip"
    shaderpacks_dir = mc_dir / "shaderpacks"
    shaderpacks_dir.mkdir(parents=True, exist_ok=True)
    if shader_zip.exists():
        shutil.copy2(shader_zip, shaderpacks_dir / shader_zip.name)

    # Configure Angelica / Iris shaders (Angelica 2.2+ reads config/shaders.properties)
    shaders_props = mc_dir / "config" / "shaders.properties"
    shaders_props.write_text(
        "\n".join([
            "allowUnknownShaders=false",
            "disableUpdateMessage=true",
            "enableDebugOptions=false",
            "enableShaders=true",
            "maxShadowRenderDistance=16",
            "saveCompiledShaders=false",
            f"shaderPack={shader_zip.name}",
        ]) + "\n",
        encoding="utf-8",
    )

    # Configure Angelica 2.2+ options for Mesa llvmpipe software OpenGL:
    # INDIRECT multi-draw and async/fog occlusion culling drop all terrain chunks to blank sky under llvmpipe.
    angelica_opts_path = mc_dir / "config" / "angelica-options.json"
    angelica_opts: Dict[str, Any] = {}
    if angelica_opts_path.exists():
        try:
            angelica_opts = json.loads(angelica_opts_path.read_text(encoding="utf-8"))
        except Exception:
            angelica_opts = {}
    angelica_opts.setdefault("advanced", {}).update({
        "multi_draw_mode": "DIRECT",
    })
    angelica_opts.setdefault("performance", {}).update({
        "chunk_builder_threads": 2,
        "always_defer_chunk_updates": False,
        "async_occlusion_mode": "NONE",
        "use_occlusion_culling": False,
        "use_fog_occlusion": False,
    })
    angelica_opts_path.write_text(json.dumps(angelica_opts, indent=2) + "\n", encoding="utf-8")

    # Configure Minecraft options.txt for clean headless rendering
    (mc_dir / "options.txt").write_text(
        "\n".join([
            "invertYMouse:false",
            "mouseSensitivity:0.5",
            "fov:0.0",
            "gamma:0.5",
            "renderDistance:6",
            "guiScale:2",
            "particles:0",
            "bobView:false",
            "anaglyph3d:false",
            "advancedOpengl:false",
            "maxFps:30",
            "fboEnable:true",
            "difficulty:0",
            "fancyGraphics:true",
            "ao:2",
            "clouds:true",
            "resourcePacks:[]",
            "lastServer:",
            "lang:en_US",
            "chatVisibility:0",
            "chatColors:true",
            "chatLinks:true",
            "chatLinksPrompt:true",
            "chatOpacity:1.0",
            "snooperEnabled:false",
            "fullscreen:false",
            "enableVsync:false",
            "hideServerAddress:false",
            "advancedItemTooltips:false",
            "pauseOnLostFocus:false",
            "showCape:false",
            "touchscreen:false",
            "overrideWidth:1280",
            "overrideHeight:720",
            "heldItemTooltips:false",
            "chatHeightFocused:1.0",
            "chatHeightUnfocused:0.44366196",
            "chatScale:1.0",
            "chatWidth:1.0",
            "showInventoryAchievementHint:false",
            "mipmapLevels:4",
            "anisotropicFiltering:1",
            "soundCategory_master:0.0",
        ]) + "\n",
        encoding="utf-8",
    )

    # Note: render_studio superflat creative world is created natively by RenderBridgeMod on first boot
    # so ChunkAPI / EndlessIDs initialize cleanly without a StartupQuery dialog.

    # Build launch_spec.json
    game_args = [
        "--username", "RenderBot",
        "--version", "1.7.10",
        "--gameDir", str(mc_dir),
        "--assetsDir", str(assets_dir),
        "--assetIndex", asset_index_id,
        "--uuid", "00000000-0000-0000-0000-000000000001",
        "--accessToken", "0",
        "--userProperties", "{}",
        "--userType", "legacy",
        "--width", "1280",
        "--height", "720",
    ]
    for tw in tweakers:
        game_args.extend(["--tweakClass", tw])

    spec = {
        "mc_dir": str(mc_dir),
        "main_class": main_class,
        "jvm_args": jvm_args,
        "classpath": [str(p) for p in classpath],
        "game_args": game_args,
    }
    spec_path = runtime_dir / "launch_spec.json"
    spec_path.write_text(json.dumps(spec, indent=2), encoding="utf-8")
    print(f"Wrote {spec_path} ({len(classpath)} classpath entries, mainClass={main_class})")

    # Compile and install RenderBridgeMod into .minecraft/mods/ so headless daemon signals ready
    bridge_src = Path(__file__).resolve().parent / "bridge_mod" / "RenderBridgeMod.java"
    mods_dir = mc_dir / "mods"
    if bridge_src.exists() and mods_dir.exists():
        import subprocess
        import tempfile
        jar_out = mods_dir / "RenderBridgeMod-1.0.0.jar"
        cp_str = os.pathsep.join(spec["classpath"])
        with tempfile.TemporaryDirectory() as tmpdir:
            subprocess.run(["javac", "--release", "8", "-cp", cp_str, "-d", tmpdir, str(bridge_src)], check=True)
            subprocess.run(["jar", "cf", str(jar_out), "-C", tmpdir, "."], check=True)
        print(f"Compiled and installed {jar_out} ({jar_out.stat().st_size} bytes)")

    return spec


if __name__ == "__main__":
    rt = Path("/home/antigravity/endobson-bot/gtnh-base-designer/.gtnh_runtime")
    setup(rt)
