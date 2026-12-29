import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from psd_tools import PSDImage
from psd_to_spine import convert_psd, parse_layer_name, safe_name

class ConverterTests(unittest.TestCase):
    def test_parses_spine_tags(self):
        name, tags = parse_layer_name("Head [bone: torso] [slot: face] [skin: damaged]")
        self.assertEqual(name, "Head")
        self.assertEqual(tags, {"bone": "torso", "slot": "face", "skin": "damaged"})

    def test_ignore_tag(self):
        self.assertEqual(parse_layer_name("Hidden [ignore]")[1], {"ignore": ""})

    def test_sanitizes_paths(self):
        self.assertEqual(safe_name("../bad:name"), "bad_name")
        self.assertEqual(safe_name(r"..\\folder\\bad:name"), "bad_name")

    def test_empty_name(self):
        self.assertEqual(parse_layer_name("")[0], "layer")

    def test_real_psd_round_trip_exports_individual_layer_and_spine_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "fixture.psd"
            output = root / "package"
            psd = PSDImage.new(mode="RGB", size=(32, 24))
            pixels = Image.new("RGBA", (8, 6), (220, 40, 60, 128))
            psd.create_pixel_layer(pixels, name="arm [slot: arm_slot]", top=3, left=4)
            psd.save(source)

            manifest = convert_psd(source, output)

            exported = Image.open(output / "images" / "arm.png").convert("RGBA")
            self.assertEqual(exported.size, (8, 6))
            self.assertEqual(exported.getpixel((0, 0))[:3], (220, 40, 60))
            mask_file = manifest["layers"][0]["mask_png"]
            self.assertIsNotNone(mask_file)
            mask = Image.open(output / mask_file).convert("L")
            self.assertEqual(mask.getpixel((0, 0)), 128)
            skeleton = json.loads((output / "fixture.json").read_text(encoding="utf-8"))
            self.assertEqual(skeleton["skeleton"]["width"], 32)
            self.assertEqual(skeleton["skeleton"]["height"], 24)
            self.assertEqual(skeleton["slots"][0]["name"], "arm_slot")
            self.assertEqual(skeleton["slots"][0]["attachment"], "arm")
            self.assertEqual(skeleton["skins"][0]["name"], "default")
            self.assertEqual(manifest["exported_layers"], 1)
            self.assertEqual(manifest["layers"][0]["x"], 4)
            self.assertEqual(manifest["layers"][0]["y"], 3)

if __name__ == "__main__":
    unittest.main()
