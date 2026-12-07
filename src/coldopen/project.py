"""A user's project: `project.json` (the source and the show, written once) and `edit/<cut>.edl.json` (one cut).
Loading computes the timeline; `check` explains mistakes in plain words. The format is described in src/coldopen/agent/skills/coldopen-edit/format-reference.md."""
import difflib, json
from pathlib import Path

FORMAT = 1
SHAPES = {"16x9": (1920, 1080), "9x16": (1080, 1920)}
ENDS = ("ring", "cut", "button")
CARDS = ("topic", "end", "out")
NOTES = ("comment", "note", "why", "title")          # free text for people, allowed anywhere

# colours are blue, green, red in 0..1, the order the compositor works in
COLOURS = dict(text=(0.97, 0.97, 0.97), accent=(0.24, 0.78, 1.0), soft=(0.80, 0.84, 0.82), background=(0.035, 0.042, 0.040))
FONTS = dict(text="Vazirmatn Medium", strong="Vazirmatn ExtraBold", display="Vazirmatn Black")
GRADE = dict(highlight_knee=1.0, highlight_amount=0.0, saturation=1.0, gains=[1.0, 1.0, 1.0], contrast=1.0, pivot=0.42, lift=0.0,
             warm_saturation=0.0, warm_gains=[0.0, 0.0, 0.0])

_current = None


def use(project):
    global _current
    _current = project
    return project


def current():
    if _current is None:
        raise RuntimeError("no project is open")
    return _current


class Problem(Exception):
    pass


def _hex(c):
    c = c.lstrip("#")
    r, g, b = (int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return (b, g, r)


class Project:
    def __init__(self, root):
        self.root = Path(root).expanduser().resolve()
        self.file = self.root / "project.json"
        if not self.file.is_file():
            raise Problem(f"There is no project.json in {self.root}. Make one with `coldopen ingest <video>`, or point -C at a project folder.")
        try:
            self.data = d = json.loads(self.file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise Problem(f"project.json is not valid JSON: line {e.lineno}, column {e.colno}: {e.msg}")
        s = d.get("source", {})
        self.source = self.root / s.get("file", "")
        self.SW, self.SH = int(s.get("width", 0)), int(s.get("height", 0))
        f = s.get("fps", [0, 1])
        self.fps = (int(f[0]), int(f[1]))
        self.fpsf = self.fps[0] / self.fps[1] if self.fps[1] else 0.0
        self.duration = float(s.get("duration", 0))
        self.work, self.out = self.root / "work", self.root / "out"
        self.audio = self.work / "audio48k.wav"
        self.speakers = d.get("speakers", {})
        self.direction = d.get("direction", "ltr")
        b = d.get("brand", {})
        self.colours = dict(COLOURS, **{k: _hex(v) for k, v in b.get("colours", {}).items()})
        self.fonts = dict(FONTS, **{k: v for k, v in b.get("fonts", {}).items() if k != "dir"})
        self.fonts_dir = (self.root / b["fonts"]["dir"]) if b.get("fonts", {}).get("dir") else None
        self.logo = (self.root / b["logo"]) if b.get("logo") else None
        self.grade = dict(GRADE, **d.get("grade", {}))
        self.loudness = float(d.get("loudness", -14.0))
        self.room_tone = d.get("room_tone")
        self.card_background = d.get("card_background")
        self.keep_clear = d.get("keep_clear", [])
        self.upscale = bool(d.get("upscale", True))
        self.upscale_cache = bool(d.get("upscale_cache", True))
        self.denoise = d.get("denoise", {"keep": 0.03})

    # ---- framing facts
    def wide(self, aspect):
        """(crop, zoom anchor) of the wide shot for a frame of the given aspect ratio"""
        w = self.data.get("wide", {})
        return tuple(float(v) for v in (w.get("crop") or self._centred(aspect))), tuple(w.get("anchor", (0.5, 0.45)))

    def fill(self, aspect):
        """source region blurred behind a wide shot that does not fill the frame"""
        w = self.data.get("wide", {})
        return tuple(float(v) for v in (w.get("fill") or self._centred(aspect)))

    def _centred(self, aspect):
        w = min(self.SW, self.SH * aspect)
        h = w / aspect
        return ((self.SW - w) / 2, (self.SH - h) / 2, w, h)

    def order(self, shape):
        """speakers of a two-up view in panel order (left to right, or top to bottom)"""
        o = self.data.get("two_up", {}).get(shape)
        return list(o) if o else sorted(self.speakers, key=lambda k: self.speakers[k].get("zone", [0, 0])[0])

    def default_face(self, who):
        sp = self.speakers[who]
        if sp.get("face"):
            return [float(v) for v in sp["face"]]
        z = sp.get("zone", [0, self.SW])
        return [(z[0] + z[1]) / 2, 0.40 * self.SH, 0.07 * self.SW]

    def max_y(self, a, b):
        """lowest row a crop may reach during source seconds [a, b] (burned-in graphics below it are kept out)"""
        return min([float(k["max_y"]) for k in self.keep_clear if k["from"] < b and a < k["to"]] + [float(self.SH)])

    # ---- cuts
    def cut_file(self, name):
        return self.root / "edit" / f"{name}.edl.json"

    def load_cut(self, name, shape=None):
        """the edit list with its timeline worked out. With `shape`, per-shape choices are resolved."""
        f = self.cut_file(name)
        if not f.is_file():
            have = ", ".join(sorted(p.name[:-9] for p in (self.root / "edit").glob("*.edl.json"))) or "none"
            raise Problem(f"There is no edit list '{name}' in {self.root / 'edit'}. Found: {have}.")
        try:
            edl = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise Problem(f"{f.name} is not valid JSON: line {e.lineno}, column {e.colno}: {e.msg}")
        edl["name"] = name
        fps = self.fpsf
        sp = edl["speed"] = float(edl.get("speed", 1.0))      # picture and speech run this many times as fast; cards shorten with them
        t = 0.0
        for it in edl["items"]:
            it["type"] = "black" if "black" in it else "clip"
            it["dur"] = (it["black"] if it["type"] == "black" else it["src"][1] - it["src"][0]) / sp
            it["t0"] = t
            it["f0"] = int(round(t * fps))
            t += it["dur"]
            it["t1"] = t
            it["f1"] = int(round(t * fps))
            it["n"] = it["f1"] - it["f0"]
            it.setdefault("zoom", [1.0, 1.0])
            if it["type"] == "clip":
                it["n0"] = int(round(it["src"][0] * fps))     # first source frame, so cached frames can be found again
                it["max_y"] = self.max_y(*it["src"])
            if shape:                                         # a view or a card may be chosen per shape
                for k in ("show", "card"):
                    if isinstance(it.get(k), dict):
                        it[k] = it[k][shape]
        edl["dur"] = t
        edl["frames"] = edl["items"][-1]["f1"]
        edl["fpsf"] = fps
        edl.setdefault("captions", [])
        edl.setdefault("overlays", [])
        return edl


# ---------------------------------------------------------------- timeline helpers
def item(edl, iid):
    return next(i for i in edl["items"] if i["id"] == iid)


def out_time(edl, s):
    """output time of a source time (items that carry sound only); None if it is not in the edit."""
    for it in edl["items"]:
        if it["type"] == "clip" and it.get("audio", True) and it["src"][0] - 1e-6 <= s <= it["src"][1] + 1e-6:
            return it["t0"] + (s - it["src"][0]) / edl.get("speed", 1.0)
    return None


def out_time_near(edl, s):
    """like out_time, but a time that falls in a removed pause snaps to the next kept clip."""
    t = out_time(edl, s)
    if t is not None:
        return t
    best = None
    for it in edl["items"]:
        if it["type"] == "clip" and it.get("audio", True):
            d = min(abs(s - it["src"][0]), abs(s - it["src"][1]))
            if best is None or d < best[0]:
                best = (d, it["t0"] if abs(s - it["src"][0]) <= abs(s - it["src"][1]) else it["t1"])
    return best[1]


def runs(edl):
    """continuous pieces of sound: lists of consecutive items whose source ranges touch."""
    out, cur = [], []
    for it in edl["items"]:
        ok = it["type"] == "clip" and it.get("audio", True)
        if ok and cur and abs(cur[-1]["src"][1] - it["src"][0]) < 1e-6:
            cur.append(it)
        else:
            if cur:
                out.append(cur)
            cur = [it] if ok else []
    if cur:
        out.append(cur)
    return out


# ---------------------------------------------------------------- checking
P_KEYS = {"format", "source", "languages", "direction", "speakers", "two_up", "wide", "keep_clear", "room_tone", "card_background",
          "brand", "grade", "loudness", "upscale", "upscale_cache", "denoise"}
P_SUB = {"source": {"file", "width", "height", "fps", "duration", "audio_gain_db"}, "wide": {"crop", "anchor", "fill"},
         "brand": {"fonts", "colours", "logo"}, "card_background": {"at", "crop"}, "denoise": {"keep"}, "grade": set(GRADE)}
SPK_KEYS = {"role", "name", "zone", "face", "looks", "transcript_label"}
E_KEYS = {"format", "name", "speed", "look", "items", "captions", "overlays", "cards", "score", "clarity"}
I_KEYS = {"id", "beat", "src", "show", "zoom", "black", "card", "fadein", "mute_tail", "gain_db", "audio"}
C_KEYS = {"who", "s", "e", "text", "hi"}
S_KEYS = {"file", "title", "by", "credit", "bar", "first_bar", "cues"}
Q_KEYS = {"id", "from", "to", "sync", "end", "level", "ref", "lift", "soft_in"}
CARD_KEYS = {"show", "topic", "topic_lines", "episode", "cta", "where"}


def _unknown(d, allowed, where, errs):
    for k in d:
        if k not in allowed and k not in NOTES and not k.endswith("_note"):
            near = difflib.get_close_matches(k, sorted(allowed), n=1, cutoff=0.6)
            errs.append(f"{where}: unknown field '{k}'" + (f" (did you mean '{near[0]}'?)" if near else "") + ". Remove it or fix the spelling.")


def check_project(p):
    """(errors, warnings) for project.json"""
    errs, warns, d = [], [], p.data
    if d.get("format") != FORMAT:
        errs.append(f"project.json: 'format' is {d.get('format')!r}; this version of coldopen reads format {FORMAT}.")
    _unknown(d, P_KEYS, "project.json", errs)
    for k, allowed in P_SUB.items():
        if isinstance(d.get(k), dict):
            _unknown(d[k], allowed, f"project.json, {k}", errs)
    if not d.get("source", {}).get("file"):
        errs.append("project.json: source.file is missing. It is the path of your video, relative to the project folder.")
    elif not p.source.is_file():
        errs.append(f"project.json: the source video '{d['source']['file']}' is not in the project folder ({p.root}).")
    if not (p.SW and p.SH and p.fpsf and p.duration):
        errs.append("project.json: source width, height, fps and duration must be filled in. `coldopen ingest` measures them.")
    if p.direction not in ("ltr", "rtl"):
        errs.append(f"project.json: direction is '{p.direction}'; use 'ltr' (left to right) or 'rtl' (right to left).")
    for name, sp in p.speakers.items():
        _unknown(sp, SPK_KEYS, f"project.json, speaker '{name}'", errs)
        z = sp.get("zone")
        if not (isinstance(z, list) and len(z) == 2 and 0 <= z[0] < z[1] <= p.SW):
            errs.append(f"project.json, speaker '{name}': 'zone' must be [left, right] in source pixels, inside 0..{p.SW}. It is the part of the frame this person sits in.")
        if sp.get("looks", "centre") not in ("left", "right", "centre"):
            errs.append(f"project.json, speaker '{name}': 'looks' must be 'left', 'right' or 'centre'.")
    for shape, o in d.get("two_up", {}).items():
        if shape not in SHAPES or len(o) != 2 or any(s not in p.speakers for s in o):
            errs.append(f"project.json, two_up '{shape}': give two speaker ids from 'speakers', for one of the shapes {', '.join(SHAPES)}.")
    for k in p.keep_clear:
        if not ({"from", "to", "max_y"} <= set(k) and k["from"] < k["to"] and 0 < k["max_y"] <= p.SH):
            errs.append(f"project.json, keep_clear {k}: needs 'from' < 'to' (source seconds) and 'max_y' between 1 and {p.SH}.")
    if p.room_tone and not (len(p.room_tone) == 2 and 1.0 <= p.room_tone[1] - p.room_tone[0] and p.room_tone[1] <= p.duration):
        errs.append("project.json: room_tone must be [start, end] in source seconds, at least 1 s long, where nobody speaks.")
    cb = p.card_background
    if cb and not ({"at", "crop"} <= set(cb) and len(cb["crop"]) == 4 and 0 <= cb["at"] <= p.duration and cb["crop"][0] >= 0 and cb["crop"][1] >= 0
                   and cb["crop"][2] > 0 and cb["crop"][3] > 0 and cb["crop"][0] + cb["crop"][2] <= p.SW and cb["crop"][1] + cb["crop"][3] <= p.SH):
        errs.append(f"project.json: card_background needs 'at' (a source second) and 'crop' [x, y, width, height] inside the {p.SW}x{p.SH} frame.")
    if p.logo and not p.logo.is_file():
        errs.append(f"project.json: the logo '{d['brand']['logo']}' is not in the project folder.")
    if p.fonts_dir and not p.fonts_dir.is_dir():
        errs.append(f"project.json: the font folder '{d['brand']['fonts']['dir']}' is not in the project folder.")
    return errs, warns


def check_cut(p, name, level_at=None):
    """(errors, warnings) for one edit list. level_at(t) gives the sound level in dB at a source time, if the audio is there."""
    errs, warns = [], []
    f = p.cut_file(name)
    try:
        raw = json.loads(f.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return [f"There is no edit list '{name}' in {p.root / 'edit'}."], warns
    except json.JSONDecodeError as e:
        return [f"{f.name} is not valid JSON: line {e.lineno}, column {e.colno}: {e.msg}"], warns
    W = f.name
    if raw.get("format") != FORMAT:
        errs.append(f"{W}: 'format' is {raw.get('format')!r}; this version of coldopen reads format {FORMAT}.")
    _unknown(raw, E_KEYS, W, errs)
    items = raw.get("items")
    if not isinstance(items, list) or not items:
        return errs + [f"{W}: 'items' is missing or empty. It is the list of shots, in order."], warns
    ids, clips = set(), []
    for n, it in enumerate(items):
        w = f"{W}, item {it.get('id', '#' + str(n + 1))}"
        _unknown(it, I_KEYS, w, errs)
        if "id" not in it:
            errs.append(f"{w}: every item needs an 'id'.")
        elif it["id"] in ids:
            errs.append(f"{w}: the id is used twice. Ids must be unique.")
        ids.add(it.get("id"))
        if "black" in it:
            if not (isinstance(it["black"], (int, float)) and it["black"] > 0):
                errs.append(f"{w}: 'black' is the length of a black pause in seconds and must be above 0.")
            if "src" in it or "show" in it:
                errs.append(f"{w}: an item is either a black pause ('black') or a shot ('src' and 'show'), not both.")
            cards = it.get("card")
            if isinstance(cards, dict) and set(cards) != set(SHAPES):
                errs.append(f"{w}: a 'card' that differs by shape must name every shape ({', '.join(SHAPES)}).")
            for c in (cards.values() if isinstance(cards, dict) else [cards] if cards else []):
                if c not in CARDS:
                    errs.append(f"{w}: card '{c}' is not known. Use one of: {', '.join(CARDS)}.")
            continue
        if "card" in it:
            errs.append(f"{w}: a card can only sit on a black pause.")
        s = it.get("src")
        if not (isinstance(s, list) and len(s) == 2 and all(isinstance(v, (int, float)) for v in s)):
            errs.append(f"{w}: 'src' must be [in, out] in seconds of the source video.")
            continue
        if s[0] >= s[1]:
            errs.append(f"{w}: the in point ({s[0]}) is not before the out point ({s[1]}).")
            continue
        if s[0] < 0 or s[1] > p.duration + 0.05:
            errs.append(f"{w}: {s} is outside the source video, which is {p.duration:.1f} s long.")
        clips.append(it)
        if (s[1] - s[0]) / float(raw.get("speed", 1.0)) < 0.4:
            warns.append(f"{w}: the shot lasts {s[1] - s[0]:.2f} s. Under 0.4 s reads as a flash.")
        shows = it.get("show")
        if shows is None:
            errs.append(f"{w}: 'show' is missing. It says who is in the picture: a speaker id, two ids in a list, or 'wide'.")
        for shape, sh in (shows.items() if isinstance(shows, dict) else [(None, shows)] if shows is not None else []):
            if shape is not None and shape not in SHAPES:
                errs.append(f"{w}: '{shape}' is not a shape. Shapes are {', '.join(SHAPES)}.")
            who = sh if isinstance(sh, list) else [] if sh == "wide" else [sh]
            for x in who:
                if x not in p.speakers:
                    errs.append(f"{w}: '{x}' is not a speaker in project.json (speakers: {', '.join(p.speakers) or 'none'}). Use a speaker id or 'wide'.")
            if isinstance(sh, list) and len(sh) != 2:
                errs.append(f"{w}: a list in 'show' puts speakers side by side and must name exactly two.")
        z = it.get("zoom", [1, 1])
        if not (isinstance(z, list) and len(z) == 2 and all(0.9 <= v <= 1.6 for v in z)):
            warns.append(f"{w}: zoom {z} is unusual. It is [start, end] magnification; 1.0 to 1.15 is a gentle push.")
        if level_at:
            for edge, t in (("in", s[0]), ("out", s[1])):
                touching = any(abs(o["src"][1 if edge == "in" else 0] - t) < 1e-6 for o in items if "src" in o and o is not it)
                if not touching and level_at(t) > -30:
                    warns.append(f"{w}: the {edge} point at {t} falls inside a sound ({level_at(t):.0f} dB). Move it into the nearest pause, or check it by ear.")
    for n, it in enumerate(clips):          # shots whose ranges touch share one piece of sound, which takes its settings from its ends
        prev = clips[n - 1] if n and abs(clips[n - 1]["src"][1] - it["src"][0]) < 1e-6 and items.index(clips[n - 1]) == items.index(it) - 1 else None
        nxt = clips[n + 1] if n + 1 < len(clips) and abs(it["src"][1] - clips[n + 1]["src"][0]) < 1e-6 and items.index(clips[n + 1]) == items.index(it) + 1 else None
        w = f"{W}, item {it.get('id')}"
        if prev is not None:
            for k in ("fadein", "gain_db"):
                if k in it:
                    warns.append(f"{w}: '{k}' is ignored here, because this shot continues the sound of '{prev.get('id')}'. Put it on the first shot of the run.")
            if it.get("beat") != prev.get("beat"):
                warns.append(f"{w}: 'beat' differs from '{prev.get('id')}', but the two share one piece of sound and are levelled as the beat of the first.")
        if nxt is not None and "mute_tail" in it:
            warns.append(f"{w}: 'mute_tail' is ignored here, because the sound continues into '{nxt.get('id')}'. Put it on the last shot of the run.")
        sh = it.get("show")
        if isinstance(sh, dict) and set(sh) != set(SHAPES):
            errs.append(f"{w}: a 'show' that differs by shape must name every shape ({', '.join(SHAPES)}); it has {', '.join(sh) or 'none'}.")
        wide = sh == "wide" or (isinstance(sh, dict) and "wide" in sh.values())
        if wide and p.max_y(*it["src"]) < p.SH:
            warns.append(f"{w}: this wide shot falls in a keep_clear range. A wide shot shows the whole frame, so the graphic burned in there will be visible.")
    overlap = lambda a, b: any(c["src"][0] < b and a < c["src"][1] for c in clips)
    for n, c in enumerate(raw.get("captions", [])):
        w = f"{W}, caption {n + 1} ('{str(c.get('text', ''))[:24]}')"
        _unknown(c, C_KEYS, w, errs)
        if not {"s", "e", "text"} <= set(c):
            errs.append(f"{w}: a caption needs 's', 'e' (source seconds) and 'text'.")
            continue
        if c["s"] >= c["e"]:
            errs.append(f"{w}: start {c['s']} is not before end {c['e']}.")
        elif not overlap(c["s"], c["e"]):
            errs.append(f"{w}: {c['s']}–{c['e']} s is not inside any shot, so it would never show. Captions use source times.")
        if c.get("who") and c["who"] not in p.speakers:
            errs.append(f"{w}: 'who' is '{c['who']}', which is not a speaker in project.json.")
        for h in c.get("hi", []):
            if h not in c["text"].split(" "):
                warns.append(f"{w}: highlighted word '{h}' is not a word of the text, so nothing will be highlighted.")
        if max((len(x) for x in c["text"].split("\n")), default=0) > 42:
            warns.append(f"{w}: {len(c['text'])} characters. Over 42 on a line is hard to read at speaking pace.")
    for n, o in enumerate(raw.get("overlays", [])):
        w = f"{W}, overlay {n + 1}"
        if o.get("type") == "word_list":
            _unknown(o, {"type", "items", "words", "suffix"}, w, errs)
            for i in o.get("items", []):
                if i not in ids:
                    errs.append(f"{w}: item '{i}' does not exist.")
            if not o.get("items") or not o.get("words"):
                errs.append(f"{w}: a word_list needs 'items' (the shots it runs over) and 'words' ([word, source time] pairs).")
        elif o.get("type") == "numbers":
            _unknown(o, {"type", "unit", "values"}, w, errs)
            for v in o.get("values", []):
                if not {"n", "s", "e"} <= set(v) or v["s"] >= v["e"]:
                    errs.append(f"{w}: each value needs 'n' (the text), and 's' before 'e' in source seconds. Got {v}.")
                elif not overlap(v["s"], v["e"]):
                    errs.append(f"{w}: number '{v['n']}' at {v['s']}–{v['e']} s is not inside any shot.")
        else:
            errs.append(f"{w}: type '{o.get('type')}' is not known. Types are 'word_list' and 'numbers'.")
    used_cards = {c for it in items for c in ((it.get("card") or {}).values() if isinstance(it.get("card"), dict) else [it.get("card")]) if c}
    if used_cards:
        cards = raw.get("cards", {})
        _unknown(cards, CARD_KEYS, f"{W}, cards", errs)
        need = {"topic": ["show", "topic"], "end": ["show", "topic", "episode"], "out": ["cta", "where"]}
        for c in sorted(used_cards & set(need)):
            for k in need[c]:
                if not cards.get(k):
                    errs.append(f"{W}: the '{c}' card needs the text 'cards.{k}'.")
    look = raw.get("look", {})
    _unknown(look, {"warmth"}, f"{W}, look", errs)
    for st in look.get("warmth", {}).get("steps", []):
        if st.get("at") not in ids:
            errs.append(f"{W}, look.warmth: step at '{st.get('at')}' names an item that does not exist.")
    sc = raw.get("score")
    if sc:
        _unknown(sc, S_KEYS, f"{W}, score", errs)
        mf = p.root / sc.get("file", "")
        if not sc.get("file") or not mf.is_file():
            errs.append(f"{W}, score: the music file '{sc.get('file')}' is not in the project folder. It must be a 48 kHz stereo WAV.")
        if not (isinstance(sc.get("bar"), (int, float)) and sc["bar"] > 0 and isinstance(sc.get("first_bar"), (int, float))):
            errs.append(f"{W}, score: 'bar' (length of one bar in seconds) and 'first_bar' (time of the first bar line) are needed. `coldopen music-map` measures them.")
        if sc.get("file") and not sc.get("credit"):
            warns.append(f"{W}, score: no 'credit'. Most free music requires a credit line in the video description.")
        track_len = None
        if mf.is_file() and mf.stat().st_size > 44:
            try:
                import wave
                with wave.open(str(mf)) as wv:
                    track_len = wv.getnframes() / wv.getframerate()
                    if wv.getframerate() != 48000 or wv.getnchannels() != 2:
                        errs.append(f"{W}, score: the music file is {wv.getframerate()} Hz with {wv.getnchannels()} channel(s); it must be 48 kHz stereo. Convert it with `coldopen music-wav`.")
            except Exception:
                warns.append(f"{W}, score: the music file could not be read as a plain WAV. If `coldopen sound` fails, convert it with `coldopen music-wav`.")
        for q in sc.get("cues", []):
            w = f"{W}, cue '{q.get('id')}'"
            if track_len and isinstance(q.get("to"), (int, float)) and isinstance(sc.get("bar"), (int, float)) and sc.get("first_bar", 0) + q["to"] * sc["bar"] > track_len:
                errs.append(f"{w}: bar {q['to']} is at {sc.get('first_bar', 0) + q['to'] * sc['bar']:.1f} s, but the track is only {track_len:.1f} s long.")
            _unknown(q, Q_KEYS, w, errs)
            if not {"id", "from", "to", "sync", "end", "level", "ref", "lift"} <= set(q):
                errs.append(f"{w}: a cue needs id, from, to, sync, end, level, ref and lift.")
                continue
            if q["from"] >= q["to"]:
                errs.append(f"{w}: 'from' bar {q['from']} is not before 'to' bar {q['to']}.")
            if q["end"] not in ENDS:
                errs.append(f"{w}: end '{q['end']}' is not known. Endings are: {', '.join(ENDS)}.")
            sy = q["sync"]
            if sy.get("item") not in ids:
                errs.append(f"{w}: sync names item '{sy.get('item')}', which does not exist.")
            if sy.get("edge") not in ("t0", "t1"):
                errs.append(f"{w}: sync edge must be 't0' (start of the item) or 't1' (its end).")
            if q["level"] > -6:
                warns.append(f"{w}: level {q['level']} dB puts the music close to the speech. Under talk, −18 to −25 dB is usual.")
    cl = raw.get("clarity")
    if cl:
        _unknown(cl, {"ranges", "db", "low_hz"}, f"{W}, clarity", errs)
        for a, b in cl.get("ranges", []):
            if not overlap(a, b):
                errs.append(f"{W}, clarity: {a}–{b} s is not inside any shot.")
    return errs, warns
