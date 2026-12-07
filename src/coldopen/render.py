"""Rendering: single stills for checking, the full picture in parallel pieces, and the join with the sound."""
import subprocess, sys
import cv2
from . import faces, media, overlays, picture as V, tools
from .project import current, SHAPES, Problem


def setup(name, shape):
    p = current()
    if shape not in SHAPES:
        raise Problem(f"'{shape}' is not a shape. Shapes are: {', '.join(SHAPES)}.")
    edl = p.load_cut(name, shape)
    V.init(shape, SHAPES[shape])
    T = {i["id"]: i["t0"] for i in edl["items"]}
    track = faces.face_track(edl, p.work / name / "faces.json")
    return edl, T, track, overlays.build(edl, T), V.card_bg()


def frame_at(env, t):
    edl, T, track, texts, cardbg = env
    it = next(i for i in edl["items"] if i["t0"] <= t < i["t1"])
    k = min(it["n"] - 1, int(round((t - it["t0"]) * edl["fpsf"])))
    if it["type"] == "black":
        return V.compose(it, None, k, t, edl, T, track, texts, cardbg)
    img = next(media.frames_idx(it["n0"] + int(round(k * edl["speed"])), 1))

    class S:
        def get(self, _):
            return img
    return V.compose(it, S(), k, t, edl, T, track, texts, cardbg)


def stills(name, shape, ts, tag="t", say=print):
    """finished frames at the given output times, as JPEG files, for checking framing and text by eye"""
    env = setup(name, shape)
    out = current().work / name / f"stills_{shape}"; out.mkdir(parents=True, exist_ok=True)
    for t in ts:
        tools.imwrite(out / f"{tag}{t:07.2f}.jpg", frame_at(env, t), [cv2.IMWRITE_JPEG_QUALITY, 90])
    say(f"{len(ts)} stills in {out}")
    return out


def encoder(out, draft):
    p = current()
    W, H = V.W, V.H
    vf = "noise=alls=2:allf=t,format=yuv420p" + (f",scale={W // 2}:{H // 2}:flags=lanczos" if draft else "")   # a trace of grain hides banding
    cmd = [tools.ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", f"{p.fps[0]}/{p.fps[1]}", "-i", "-"]
    cmd += ["-vf", vf, "-c:v", "libx264", "-preset", "medium", "-crf", "22" if draft else "15", "-maxrate", "4M" if draft else "24M",
            "-bufsize", "8M" if draft else "48M", "-x264-params", "colorprim=bt709:transfer=bt709:colormatrix=bt709", "-an"]
    return subprocess.Popen(cmd + ["-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)


def segment(name, shape, i0, i1, out, draft=False):
    """render shots i0..i1-1 (picture only) to one file."""
    V.DRAFT = draft
    edl, T, track, texts, cardbg = setup(name, shape)
    enc = encoder(out, draft)
    for it in edl["items"][i0:i1]:
        src = None if it["type"] == "black" else V.Source(it, edl["speed"])
        for k in range(it["n"]):
            enc.stdin.write(V.compose(it, src, k, (it["f0"] + k) / edl["fpsf"], edl, T, track, texts, cardbg).tobytes())
    enc.stdin.close(); enc.wait()


def video(name, shape, draft=False, workers=4, say=print):
    """the whole picture, rendered by several worker processes into pieces that `mux` joins. A draft has its own pieces."""
    p = current()
    edl = p.load_cut(name, shape)
    faces.face_track(edl, p.work / name / "faces.json")  # make sure the face cache is up to date before the workers start
    tmp = p.work / name / f"seg_{shape}{'_draft' if draft else ''}"; tmp.mkdir(parents=True, exist_ok=True)
    for old in tmp.glob("seg*.mp4"):
        old.unlink()
    # split the shots into runs of roughly equal frame counts
    items, bounds, acc = edl["items"], [0], 0
    per = edl["frames"] / workers
    for i, it in enumerate(items):
        acc += it["n"]
        if acc >= per * len(bounds) and len(bounds) < workers and i + 1 < len(items):
            bounds.append(i + 1)
    bounds.append(len(items))
    procs, files = [], []
    for j in range(len(bounds) - 1):
        f = tmp / f"seg{j:02d}.mp4"; files.append(f)
        procs.append(subprocess.Popen([sys.executable, "-m", "coldopen", "-C", str(p.root), "seg", name, shape, str(bounds[j]), str(bounds[j + 1]), str(f)]
                                      + (["--draft"] if draft else []), stderr=open(tmp / f"seg{j:02d}.log", "w")))
    codes = [q.wait() for q in procs]
    if any(codes):
        logs = "\n".join(f"--- {tmp / f'seg{j:02d}.log'}\n" + (tmp / f"seg{j:02d}.log").read_text(errors="replace")[-1500:] for j, c in enumerate(codes) if c)
        raise Problem(f"A render worker failed:\n{logs}")
    up = p.work / "upscaled"
    if up.is_dir():
        gb = sum(x.stat().st_size for x in up.iterdir()) / 1e9
        say(f"the cache of upscaled frames now holds {gb:.1f} GB. It makes the next render about four times as fast; "
            "`coldopen clean` deletes it, and \"upscale_cache\": false in project.json stops it being written.")
    say(f"picture rendered: {edl['frames']} frames, {edl['dur']:.2f} s, {len(files)} workers"
        + (" (draft: half size, no upscaling)" if draft else "" if p.upscale else " (upscaling is off in project.json)"))


def mux(name, shape, draft=None, say=print):
    """join the rendered picture pieces and the mix into a finished file; nothing is re-encoded but the sound.
    A draft goes to its own file, so it never replaces a full render. With draft=None the most recent render is joined."""
    p = current()
    full, dr = p.work / name / f"seg_{shape}", p.work / name / f"seg_{shape}_draft"
    if draft is None:
        newest = lambda d: max((f.stat().st_mtime for f in d.glob("seg*.mp4")), default=0)
        draft = newest(dr) > newest(full)
    tmp = dr if draft else full
    files = sorted(tmp.glob("seg*.mp4"))
    mix = p.out / f"{name}_mix.wav"
    if not files:
        raise Problem(f"There is no rendered picture for {name} {shape}. Run `coldopen video {name} {shape}` first.")
    if not mix.is_file():
        raise Problem(f"There is no mix for {name}. Run `coldopen sound {name}` first.")
    edl = p.load_cut(name, shape)
    from scipy.io import wavfile
    sr, d = wavfile.read(mix, mmap=True)
    if abs(len(d) / sr - edl["dur"]) > 0.25:
        raise Problem(f"The mix is {len(d) / sr:.2f} s long but the edit list now gives {edl['dur']:.2f} s. The edit changed after the sound was built: "
                      f"run `coldopen sound {name}` again.")
    changed = p.cut_file(name).stat().st_mtime
    if min(f.stat().st_mtime for f in files) < changed:
        say(f"warning: the edit list was changed after this picture was rendered. If shots or text changed, run `coldopen video {name} {shape}"
            f"{' --draft' if draft else ''}` again.")
    if mix.stat().st_mtime < changed:
        say(f"warning: the edit list was changed after the sound was built. If cuts, levels or music changed, run `coldopen sound {name}` again.")
    lst = tmp / "list.txt"; lst.write_text("".join(f"file '{f.as_posix()}'\n" for f in files), encoding="utf-8")
    out = p.out / f"{name}_{shape}{'_draft' if draft else ''}.mp4"
    tools.ff("-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "320k",
             "-shortest", "-movflags", "+faststart", out)
    say(f"{out}" + ("   (a draft: half size, no upscaling)" if draft else ""))
    return out


def clean(say=print):
    """delete everything in work/ that is rebuilt on demand: upscaled frames, text pictures, rendered pieces, stills"""
    import shutil
    p = current()
    freed = 0
    targets = [p.work / "upscaled", p.work / "text", p.work / "frames"] + list(p.work.glob("logo_*.png")) + [d for c in p.work.glob("*") if c.is_dir() for d in c.glob("seg_*")] \
        + [d for c in p.work.glob("*") if c.is_dir() for d in c.glob("stills_*")] + list(p.work.glob("*/premaster.wav"))
    for t in targets:
        if t.is_dir():
            freed += sum(x.stat().st_size for x in t.rglob("*") if x.is_file()); shutil.rmtree(t)
        elif t.is_file():
            freed += t.stat().st_size; t.unlink()
    say(f"freed {freed / 1e9:.2f} GB in {p.work}. The sound track, transcript and face positions were kept.")
    return freed
