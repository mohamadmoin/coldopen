"""The code must hold nothing that belongs to one episode or one machine. Ordinary defaults are fine; these are not."""
import re, unittest
from pathlib import Path

SRC = Path(__file__).resolve().parent.parent / "src" / "coldopen"
RULES = {
    "a home-folder path": re.compile(r"/Users/|/home/[a-z]|C:\\\\Users"),
    "text in Arabic or Persian script": re.compile(r"[\u0600-\u061E\u0620-\u06FF]"),       # U+061F, the question mark, is allowed: it ends sentences
    "the name of the example show or its music": re.compile(r"(?i)medai|chasing.?daylight|buckley"),
}


def findings(text):
    return [(name, m.group(0)) for name, rx in RULES.items() for m in rx.finditer(text)]


class NothingFromTheExample(unittest.TestCase):
    def test_the_package_is_clean(self):
        bad = [(f.name, n, s) for f in sorted(SRC.glob("*.py")) for n, s in findings(f.read_text(encoding="utf-8"))]
        self.assertEqual(bad, [])

    def test_the_search_can_fail(self):
        self.assertTrue(findings("FF = '/Us" + "ers/someone/bin/ffmpeg'"))
        self.assertTrue(findings("title = 'سلام'"))
        self.assertTrue(findings("show = 'MedAI podcast'"))


if __name__ == "__main__":
    unittest.main()
