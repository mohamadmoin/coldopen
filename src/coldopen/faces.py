"""Where each speaker's face is in a shot. Faces are found with YuNet and told apart by the part of the frame each speaker sits in
(their `zone` in project.json), so this suits a fixed camera; the largest face in a zone wins."""
import json
from pathlib import Path
import numpy as np
import cv2
from . import models, media
from .project import current

_det = None


def faces(img):
    """{speaker id: (centre x, centre y, width)} for the speakers found in one frame"""
    global _det
    p = current()
    if _det is None:
        _det = cv2.FaceDetectorYN.create(str(models.path("faces")), "", (p.SW, p.SH), 0.6, 0.3, 50)
    _, f = _det.detect(img)
    out = {}
    for x, y, w, hh, *rest in ([] if f is None else f):
        if w < p.SW * 50 / 1280:           # too small to be someone at the table
            continue
        c = (float(x + w / 2), float(y + hh / 2), float(w))
        for who, sp in p.speakers.items():
            lo, hi = sp["zone"]
            if (c[0] >= lo or lo <= 0) and (c[0] < hi or hi >= p.SW) and (who not in out or c[2] > out[who][2]):
                out[who] = c
    return out


def face_track(edl, cache):
    """median face position of every speaker in every shot, sampled three times a second. Kept in a file per cut; a shot is
    looked at again only when it is new or its source range has changed."""
    cache = Path(cache)
    p = current()
    old = json.loads(cache.read_text(encoding="utf-8")) if cache.exists() else {}
    kept, changed = {}, False
    for it in edl["items"]:
        if it["type"] != "clip":
            continue
        e = old.get(it["id"])
        if isinstance(e, dict) and e.get("src") == list(it["src"]) and set(e.get("faces", {})) == set(p.speakers):
            kept[it["id"]] = e
            continue
        seen = {who: [] for who in p.speakers}
        if p.speakers:
            for fr in media.frames(it["src"][0], it["src"][1], fps=3):
                for who, c in faces(fr).items():
                    seen[who].append(c)
        med = lambda a: [float(np.median([v[i] for v in a])) for i in range(3)] if a else None
        kept[it["id"]] = {"src": list(it["src"]), "faces": {who: med(a) for who, a in seen.items()}}
        changed = True
    if changed or set(kept) != set(old):
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(kept, indent=1), encoding="utf-8")
    return {k: v["faces"] for k, v in kept.items()}
