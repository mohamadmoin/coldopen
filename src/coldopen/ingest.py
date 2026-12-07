"""First look at a source video: its size, frame rate and length; its sound as a 48 kHz mono track at a standard level;
where the picture changes (cuts and re-framings); and a contact sheet. (`region_changes` finds when a graphic covers a given spot.)
Creates project.json if there is none, and fills in the facts about the source."""
import json, os, re, subprocess
from fractions import Fraction
from pathlib import Path
import numpy as np
import cv2
from . import tools
from .project import FORMAT, Problem

SPEECH_LUFS = -16.0     # the extracted track is brought to this loudness, so level thresholds mean the same in every project


def probe(video):
    err = subprocess.run([tools.ffmpeg(), "-hide_banner", "-i", str(video)], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    cap = cv2.VideoCapture(str(video))
    if cap.isOpened():
        w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fr = Fraction(cap.get(cv2.CAP_PROP_FPS)).limit_denominator(1001)
        cap.release()
    else:       # OpenCV cannot open some paths (non-English letters on Windows): read the same facts from ffmpeg's description
        v = re.search(r"Video: [^\n]*?(\d{2,5})x(\d{2,5})[^\n]*?([\d.]+) fps", err)
        if not v:
            raise Problem(f"Could not read {video} as a video.")
        w, h = int(v.group(1)), int(v.group(2))
        fr = {"23.98": Fraction(24000, 1001), "29.97": Fraction(30000, 1001), "59.94": Fraction(60000, 1001)}.get(v.group(3), Fraction(v.group(3)).limit_denominator(1001))
    m = re.search(r"Duration: (\d+):(\d+):([\d.]+)", err)
    if not m:
        raise Problem(f"ffmpeg could not read the length of {video}.")
    dur = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))
    am = re.search(r"Audio: [^\n]*?(\d+) Hz, ([a-z0-9.()]+)", err)
    return dict(width=w, height=h, fps=[fr.numerator, fr.denominator], duration=round(dur, 2)), (am.group(2) if am else None)


def extract_audio(video, out, layout, gain_db=None, say=print):
    """the sound as 48 kHz mono 16-bit. Returns the gain applied in dB."""
    mono = "pan=mono|c0=0.5*c0+0.5*c1" if layout == "stereo" else "aformat=channel_layouts=mono"
    if gain_db is None:
        r = subprocess.run([tools.ffmpeg(), "-hide_banner", "-nostats", "-i", str(video), "-vn", "-af", f"{mono},ebur128=peak=sample", "-f", "null", "-"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
        tail = r[r.rfind("Summary:"):]
        loud, peak = float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail).group(1))
        gain_db = round(min(SPEECH_LUFS - loud, -0.5 - peak), 1)        # to the standard level, but never into clipping
        say(f"sound: {loud:.1f} LUFS, peak {peak:.1f} dBFS in the source; gain {gain_db:+.1f} dB")
    out.parent.mkdir(parents=True, exist_ok=True)
    tools.ff("-y", "-i", video, "-vn", "-af", f"{mono},volume={gain_db}dB", "-ar", "48000", "-c:a", "pcm_s16le", out)
    return gain_db


def shot_changes(video, low=0.08):
    """times where the picture changes, with ffmpeg's scene score: about 0.3 and up is a cut, lower values are re-framings or graphics"""
    r = subprocess.run([tools.ffmpeg(), "-hide_banner", "-nostats", "-loglevel", "error", "-i", str(video), "-an", "-vf",
                        f"scale=320:-1,select='gt(scene,{low})',metadata=print:file=-", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    ev = re.findall(r"pts_time:([0-9.]+)\n.*?scene_score=([0-9.]+)", r.stdout)
    return [dict(t=round(float(a), 2), score=round(float(b), 3)) for a, b in ev]


def cluster(shots, gap=2.0):
    """picture changes that belong together (several detections within `gap` seconds) as one event with the highest score"""
    out = []
    for s in shots:
        if out and s["t"] - out[-1]["to"] <= gap:
            out[-1]["to"] = s["t"]; out[-1]["score"] = max(out[-1]["score"], s["score"])
        else:
            out.append({"t": s["t"], "to": s["t"], "score": s["score"]})
    for o in out:
        o["kind"] = "cut" if o["score"] >= 0.30 else "smaller change"
    return out


def region_changes(video, box, delta=25.0, min_len=2, window=60, darker_only=False):
    """when one rectangle of the picture looks different from usual: the way to find every time a banner, title or logo is laid
    over a known spot. `box` is (x, y, width, height) in source pixels: look at a still that shows the graphic and box it.
    The mean brightness of the box is read once a second and compared with its median over the surrounding two minutes.
    Returns (start, end) in whole seconds."""
    x, y, w, h = (int(v) for v in box)
    raw = subprocess.run([tools.ffmpeg(), "-hide_banner", "-loglevel", "error", "-i", str(video), "-an", "-vf",
                          f"fps=1,crop={w}:{h}:{x}:{y},scale=1:1:flags=area,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    v = np.frombuffer(raw, np.uint8).astype(np.float32)
    n = len(v)
    out, i = [], 0
    low = np.zeros(n, bool)
    for k in range(n):
        d = v[k] - np.median(v[max(0, k - window):k + window])
        low[k] = d < -delta if darker_only else abs(d) > delta
    while i < n:
        if low[i]:
            j = i
            while j < n and low[j]:
                j += 1
            if j - i >= min_len:
                out.append((i, j))
            i = j
        else:
            i += 1
    return out


def contact_sheet(video, out, duration, cols=6):
    """one small frame a minute (or more often for short videos), tiled"""
    step = 60 if duration > 20 * 60 else max(5, int(duration / 60))
    rows = int(np.ceil(duration / step / cols))
    tools.ff("-y", "-i", video, "-vf", f"fps=1/{step},scale=480:-1,tile={cols}x{rows}", "-frames:v", "1", "-q:v", "4", out)
    return step


def run(root, video=None, gain_db=None, quick=False, say=print):
    root = Path(os.path.abspath(Path(root).expanduser()))       # not resolved: a project may reach its video through a link
    pj = root / "project.json"
    data = json.loads(pj.read_text(encoding="utf-8")) if pj.is_file() else {"format": FORMAT, "source": {}, "languages": [], "direction": "ltr", "speakers": {}}
    if video is None:
        if not data["source"].get("file"):
            raise Problem("Name the video: `coldopen ingest path/to/video.mp4`.")
        video = root / data["source"]["file"]
    video = Path(os.path.abspath(Path(video).expanduser()))
    if not video.is_file():
        raise Problem(f"There is no file {video}.")
    facts, layout = probe(video)
    try:
        rel = str(video.relative_to(root))
    except ValueError:
        rel = str(video)                                   # outside the project folder: kept as a full path
    if gain_db is None:
        gain_db = data["source"].get("audio_gain_db")      # a gain already chosen for this project is kept
    work = root / "work"
    say(f"source: {facts['width']}x{facts['height']}, {facts['fps'][0]}/{facts['fps'][1]} frames per second, {facts['duration']:.1f} s")
    if layout is None:
        raise Problem("The video has no sound track.")
    gain = extract_audio(video, work / "audio48k.wav", layout, gain_db, say)
    data["source"] = dict(file=rel, **facts, audio_gain_db=gain)
    pj.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    say(f"project.json written; sound in {work / 'audio48k.wav'}")
    if not (root / "AGENTS.md").exists():                # a new project gets the guide and skills for a coding agent
        from . import agent
        agent.install(root, say=lambda *_: None)
        say("guide for a coding agent written: AGENTS.md, CLAUDE.md and .claude/skills/ (refresh them later with `coldopen agent-setup --force`)")
    if quick:
        return data
    ing = work / "ingest"; ing.mkdir(parents=True, exist_ok=True)
    shots = cluster(shot_changes(video))
    (ing / "shots.json").write_text(json.dumps(shots, indent=1), encoding="utf-8")
    cuts = [s for s in shots if s["kind"] == "cut"]
    say(f"picture changes: {len(cuts)} cuts, {len(shots) - len(cuts)} smaller changes (re-framings, fades, large graphics) -> {ing / 'shots.json'}")
    for s in shots[:60]:
        say(f"   {s['t']:9.2f} s  score {s['score']:.2f}  {s['kind']}")
    step = contact_sheet(video, ing / "contact.jpg", facts["duration"])
    say(f"contact sheet: one frame every {step} s -> {ing / 'contact.jpg'}")
    return data
