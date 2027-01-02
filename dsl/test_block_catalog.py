"""Unit tests for the GTNH block catalog builder, lookup, search, and TileEntity lint check."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build_catalog  # noqa: E402
import mc_blocks  # noqa: E402
from mc_dsl import Build  # noqa: E402


def _make_png(rgba: tuple[int, int, int, int], size: tuple[int, int] = (16, 16)) -> bytes:
    im = Image.new("RGBA", size, rgba)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


class TestBlockCatalog(unittest.TestCase):
    def tearDown(self) -> None:
        # Restore default catalog cache after tests using temp catalogs
        mc_blocks.load_catalog(mc_blocks.DEFAULT_CATALOG_PATH, force=True)

    def test_icon_name_to_relpath(self) -> None:
        self.assertEqual(build_catalog.icon_name_to_relpath("stone"), "minecraft/textures/blocks/stone.png")
        self.assertEqual(
            build_catalog.icon_name_to_relpath("chisel:tyrian/futuristic"),
            "chisel/textures/blocks/tyrian/futuristic.png",
        )
        self.assertEqual(
            build_catalog.icon_name_to_relpath("Botania:livingrock0.png"),
            "botania/textures/blocks/livingrock0.png",
        )
        self.assertIsNone(build_catalog.icon_name_to_relpath(""))
        self.assertIsNone(build_catalog.icon_name_to_relpath("missingno"))

    def test_build_catalog_and_resolve_and_search(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            jar_path = tmp / "fake_mod.jar"
            with zipfile.ZipFile(jar_path, "w") as zf:
                zf.writestr("assets/botania/textures/blocks/livingrock0.png", _make_png((215, 212, 200, 255)))
                zf.writestr("assets/projred/textures/blocks/lamp_cyan.png", _make_png((40, 210, 225, 255)))
                zf.writestr("assets/testmod/textures/blocks/te_chest.png", _make_png((120, 80, 40, 255)))

            dump_path = tmp / "dump.json"
            dump_doc = {
                "format": "gtnh_block_dump_v1",
                "entries": [
                    {
                        "mc_name": "Botania:livingrock",
                        "meta": 0,
                        "label": "Livingrock",
                        "shape": "full",
                        "occludes": True,
                        "light": 0,
                        "has_tile_entity": False,
                        "icon_side": "botania:livingrock0",
                    },
                    {
                        "mc_name": "Botania:livingrock0Stairs",
                        "meta": 0,
                        "label": "Livingrock Stairs",
                        "shape": "stair",
                        "occludes": False,
                        "light": 0,
                        "has_tile_entity": False,
                        "icon_side": "botania:livingrock0",
                    },
                    {
                        "mc_name": "Botania:livingrock0Slab",
                        "meta": 0,
                        "label": "Livingrock Slab",
                        "shape": "slab_bottom",
                        "occludes": False,
                        "light": 0,
                        "has_tile_entity": False,
                        "icon_side": "botania:livingrock0",
                    },
                    {
                        "mc_name": "ProjRed|Illumination:projectred.illumination.lamp",
                        "meta": 25,
                        "label": "Inverted Cyan Lamp",
                        "shape": "full",
                        "occludes": True,
                        "light": 15,
                        "has_tile_entity": False,
                        "icon_side": "projred:lamp_cyan",
                    },
                    {
                        "mc_name": "TestMod:fancy_chest",
                        "meta": 0,
                        "label": "Fancy Chest",
                        "shape": "full",
                        "occludes": False,
                        "light": 0,
                        "has_tile_entity": True,
                        "has_item": True,
                        "in_creative_tab": True,
                        "has_recipe": True,
                        "icon_side": "testmod:te_chest",
                    },
                    {
                        "mc_name": "TestMod:disabled_block",
                        "meta": 0,
                        "label": "Disabled Creative Block",
                        "shape": "full",
                        "occludes": True,
                        "light": 0,
                        "has_tile_entity": False,
                        "has_item": True,
                        "in_creative_tab": False,
                        "nei_hidden": True,
                        "has_recipe": False,
                        "icon_side": "botania:livingrock0",
                    },
                    {
                        "mc_name": "minecraft:bedrock",
                        "meta": 0,
                        "label": "Bedrock",
                        "shape": "full",
                        "occludes": True,
                        "light": 0,
                        "has_tile_entity": False,
                        "has_item": True,
                        "in_creative_tab": True,
                        "unbreakable": True,
                        "has_recipe": False,
                    },
                ],
            }
            # Mark livingrock and lamp as having recipes
            dump_doc["entries"][0]["has_recipe"] = True
            dump_doc["entries"][3]["has_recipe"] = True
            dump_path.write_text(json.dumps(dump_doc), encoding="utf-8")

            cat_path = tmp / "catalog.json"
            cat = build_catalog.build_catalog(dump_path, [jar_path], cat_path)
            self.assertEqual(cat["total_variants"], 7)
            self.assertEqual(cat["unusable_variants"], 2)
            self.assertEqual(cat["usable_variants"], 5)
            self.assertEqual(cat["craftable_variants"], 3)
            self.assertEqual(cat["tile_entity_variants"], 1)

            mc_blocks.load_catalog(cat_path, force=True)

            # Enriched full block resolution
            lr = mc_blocks.resolve_block("Botania:livingrock:0")
            self.assertEqual(lr.color, (215, 212, 200))
            self.assertEqual(lr.label, "Livingrock")
            self.assertFalse(lr.has_tile_entity)
            self.assertTrue(lr.usable)
            self.assertTrue(lr.has_recipe)

            # Enriched stair facing resolution
            st = mc_blocks.resolve_block("Botania:livingrock0Stairs:n_top")
            self.assertEqual(st.shape, "stair")
            self.assertEqual(st.facing, "n")
            self.assertTrue(st.upside_down)
            self.assertEqual(st.meta, 7)
            self.assertEqual(st.color, (215, 212, 200))

            # Enriched slab top resolution
            sl = mc_blocks.resolve_block("Botania:livingrock0Slab:top")
            self.assertEqual(sl.shape, "slab_top")
            self.assertEqual(sl.meta, 8)
            self.assertFalse(sl.occludes)

            # Light emission enrichment
            lamp = mc_blocks.resolve_block("ProjRed|Illumination:projectred.illumination.lamp:25")
            self.assertEqual(lamp.light, 15)
            self.assertEqual(lamp.color, (40, 210, 225))

            # Non-survival blocks are excluded by default in find_blocks
            self.assertEqual(len(mc_blocks.find_blocks(query="disabled")), 0)
            self.assertEqual(len(mc_blocks.find_blocks(query="bedrock")), 0)
            self.assertEqual(len(mc_blocks.find_blocks(query="disabled", allow_unusable=True)), 1)

            # craftable_only filters to blocks with verified recipes
            craftable = mc_blocks.find_blocks(craftable_only=True)
            self.assertEqual({r["key"] for r in craftable}, {
                "Botania:livingrock:0",
                "ProjRed|Illumination:projectred.illumination.lamp:25",
            })

            # Search API: TE excluded by default, included with allow_te=True
            non_te = mc_blocks.find_blocks(query="chest")
            self.assertEqual(len(non_te), 0)
            with_te = mc_blocks.find_blocks(query="chest", allow_te=True)
            self.assertEqual(len(with_te), 1)
            self.assertTrue(with_te[0]["has_tile_entity"])

            # Search by light & color
            lights = mc_blocks.find_blocks(light_min=14, color=(30, 200, 220))
            self.assertEqual(len(lights), 1)
            self.assertEqual(lights[0]["key"], "ProjRed|Illumination:projectred.illumination.lamp:25")

            # Build.lint warns for both TileEntity and non-survival blocks
            b = Build("te_lint_test")
            b.set(0, 0, 0, "TestMod:fancy_chest:0")
            b.set(1, 0, 0, "TestMod:disabled_block:0")
            report = b.lint()
            self.assertTrue(any("TileEntity" in w for w in report["warnings"]))
            self.assertTrue(any("non-survival" in w for w in report["warnings"]))


if __name__ == "__main__":
    unittest.main()
