import unittest
from psd_to_spine import parse_layer_name, safe_name

class ConverterTests(unittest.TestCase):
    def test_parses_spine_tags(self):
        name, tags = parse_layer_name("Head [bone: torso] [slot: face] [skin: damaged]")
        self.assertEqual(name, "Head")
        self.assertEqual(tags, {"bone": "torso", "slot": "face", "skin": "damaged"})
    def test_ignore_tag(self):
        self.assertEqual(parse_layer_name("Hidden [ignore]")[1], {"ignore": ""})
    def test_sanitizes_paths(self):
        self.assertEqual(safe_name("../bad:name"), "bad_name")
    def test_empty_name(self):
        self.assertEqual(parse_layer_name("")[0], "layer")
if __name__ == "__main__":
    unittest.main()
