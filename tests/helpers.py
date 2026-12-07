"""A tiny project on disk for tests: no real media, only what the checks look at."""
import json, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

PROJECT = {
    "format": 1,
    "source": {"file": "talk.mp4", "width": 1280, "height": 720, "fps": [25, 1], "duration": 600.0},
    "languages": ["en"], "direction": "ltr",
    "speakers": {"ann": {"zone": [0, 640], "looks": "right"}, "bob": {"zone": [640, 1280], "looks": "left"}},
}
CUT = {
    "format": 1,
    "items": [
        {"id": "a", "beat": "A", "src": [10.0, 14.0], "show": "ann"},
        {"id": "b", "beat": "A", "src": [14.0, 16.0], "show": ["ann", "bob"]},
        {"id": "k", "black": 2.0, "card": "topic"},
        {"id": "c", "beat": "B", "src": [100.0, 104.0], "show": {"16x9": "wide", "9x16": "bob"}, "zoom": [1.0, 1.05]},
    ],
    "captions": [{"who": "ann", "s": 10.5, "e": 12.0, "text": "one clear line", "hi": ["clear"]}],
    "overlays": [{"type": "numbers", "unit": "years", "values": [{"n": "10", "s": 101.0, "e": 102.0}]}],
    "cards": {"show": "The Show", "topic": "What happens next"},
    "score": {"file": "music.wav", "title": "Tune", "by": "Someone", "credit": "Tune by Someone, CC BY 4.0", "bar": 2.0, "first_bar": 0.5,
              "cues": [{"id": "m1", "from": 0, "to": 4, "sync": {"bar": 4, "item": "k", "edge": "t0"}, "end": "ring", "level": -20.0, "ref": [0, 4], "lift": 0.0}]},
}


def make(project=None, cut=None):
    """a temporary project folder with the given (or the standard) project.json and edit list 'x'"""
    import copy
    root = Path(tempfile.mkdtemp(prefix="coldopen-test-"))
    (root / "edit").mkdir()
    (root / "talk.mp4").write_bytes(b"")
    (root / "music.wav").write_bytes(b"")
    (root / "project.json").write_text(json.dumps(copy.deepcopy(PROJECT) if project is None else project))
    (root / "edit" / "x.edl.json").write_text(json.dumps(copy.deepcopy(CUT) if cut is None else cut))
    return root
