"""The models and the default font: where they come from, their checksums, and the cache they are downloaded to.
Nothing here is stored in the repository; `coldopen setup` fetches each file once and checks it. See THIRD_PARTY.md for licences."""
import hashlib, io, os, sys, tarfile, urllib.request, zipfile
from pathlib import Path
from . import tools

MODELS = {
    "faces": dict(
        use="finding faces, to frame each speaker", file="face_detection_yunet_2023mar.onnx", licence="MIT", size=232589,
        url="https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
        sha256="8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"),
    "upscale": dict(
        use="upscaling the picture (optional)", file="realesr-general-x4v3.onnx", licence="BSD-3-Clause", size=4866420,
        url="https://huggingface.co/vlad-grig/realesr-general-x4v3-onnx/resolve/main/onnx/model.onnx",
        sha256="7b10e80021ec3e0ff35017ae5022791879d93a799b2e201e1010a37510202266"),
    "denoise": dict(
        use="removing background noise under speech (optional)", file="deepfilternet3-streaming.onnx", licence="MIT or Apache-2.0", size=12911035,
        url="https://github.com/grazder/DeepFilterNet/raw/torchDF_main/models/DeepFilterNet3_torchDF_onnx.tar",
        member="denoiser_model.onnx",      # the file is taken out of this archive
        sha256="b758c49d6708a5b7979e3de185705a8a4915076c862fb17b1b304d9a72b75cdc"),
}
FONT = dict(
    use="default typeface (Persian, Arabic and Latin letters)", dir="vazirmatn-33.003", licence="OFL-1.1",
    url="https://github.com/rastikerdar/vazirmatn/releases/download/v33.003/vazirmatn-v33.003.zip",
    sha256="0a9afd41967e6f57096a56a181a23f81a2b999b62f1f2a4e4b26736580854fdb", member_dir="fonts/ttf/", expect="Vazirmatn-Regular.ttf")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def path(name):
    """the cached file of a model; raises tools.Missing with what to do if it is not there"""
    p = tools.cache_dir() / "models" / MODELS[name]["file"]
    if not p.is_file():
        raise tools.Missing(f"The model for {MODELS[name]['use']} is not on this machine. Run `coldopen setup` once to download it.")
    return p


def font_dir():
    p = tools.cache_dir() / "fonts" / FONT["dir"]
    if not (p / FONT["expect"]).is_file():
        raise tools.Missing("The default font is not on this machine. Run `coldopen setup`, or set brand.fonts.dir in project.json to a folder of your own fonts.")
    return p


def _download(url, dest, say=print):
    """download with resume; the caller checks the checksum"""
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    for attempt in range(6):
        have = part.stat().st_size if part.exists() else 0
        req = urllib.request.Request(url, headers={"User-Agent": "coldopen-setup", **({"Range": f"bytes={have}-"} if have else {})})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                if have and r.status != 206:      # the server ignored the range: start again
                    have = 0
                with open(part, "ab" if have else "wb") as f:
                    while True:
                        chunk = r.read(1 << 16)
                        if not chunk:
                            break
                        f.write(chunk)
            os.replace(part, dest)
            return
        except Exception as e:
            say(f"    interrupted ({e.__class__.__name__}); resuming, attempt {attempt + 2} of 6")
    raise tools.Missing(f"Could not download {url}. Check the connection and run `coldopen setup` again; it continues where it stopped.")


def setup(say=print):
    """download whatever is missing or damaged; returns True if everything is in place afterwards"""
    ok = True
    root = tools.cache_dir()
    for name, m in MODELS.items():
        dest = root / "models" / m["file"]
        if dest.is_file() and sha256(dest) == m["sha256"]:
            say(f"  ok        {name:8s} {m['file']}")
            continue
        say(f"  download  {name:8s} {m['size'] / 1e6:.1f} MB from {m['url']}")
        tmp = root / "downloads" / Path(m["url"]).name
        _download(m["url"], tmp, say)
        if "member" in m:
            with tarfile.open(tmp) as t:
                member = next(x for x in t.getmembers() if x.name.endswith(m["member"]))
                data = t.extractfile(member).read()
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
            tmp.unlink()
        else:
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.replace(tmp, dest)
        if sha256(dest) != m["sha256"]:
            dest.unlink()
            say(f"  FAILED    {name}: the downloaded file does not match the expected checksum, so it was removed")
            ok = False
    fd = root / "fonts" / FONT["dir"]
    if (fd / FONT["expect"]).is_file():
        say(f"  ok        font     {FONT['dir']}")
    else:
        say(f"  download  font     from {FONT['url']}")
        tmp = root / "downloads" / Path(FONT["url"]).name
        _download(FONT["url"], tmp, say)
        if sha256(tmp) != FONT["sha256"]:
            tmp.unlink()
            say("  FAILED    font: the downloaded archive does not match the expected checksum, so it was removed")
            ok = False
        else:
            fd.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(tmp) as z:
                for n in z.namelist():
                    if n.startswith(FONT["member_dir"]) and n.lower().endswith(".ttf"):
                        (fd / Path(n).name).write_bytes(z.read(n))
                (fd / "OFL.txt").write_bytes(z.read("OFL.txt"))
            tmp.unlink()
    return ok


def doctor(say=print):
    """report what this machine has; returns True if the required parts are all there"""
    ok = True
    say(f"python        {sys.version.split()[0]}")
    try:
        import subprocess
        exe = tools.ffmpeg()
        ver = subprocess.run([exe, "-version"], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.splitlines()[0]
        say(f"ffmpeg        ok   {exe}\n              {ver}")
    except tools.Missing as e:
        say(f"ffmpeg        MISSING  {e}"); ok = False
    for mod in ("numpy", "scipy", "cv2", "onnxruntime"):
        try:
            v = __import__(mod).__version__
            say(f"{mod:13s} ok   {v}")
        except Exception as e:
            say(f"{mod:13s} MISSING  ({e.__class__.__name__}) install the package's requirements again"); ok = False
    try:
        import onnxruntime as ort
        first = tools.providers()[0]
        first = (first[0] if isinstance(first, tuple) else first).replace("ExecutionProvider", "")
        say(f"processors    {', '.join(p.replace('ExecutionProvider', '') for p in ort.get_available_providers())}   (upscaling will use {first})")
    except Exception:
        pass
    say(f"cache         {tools.cache_dir()}")
    for name, m in MODELS.items():
        p = tools.cache_dir() / "models" / m["file"]
        need = "required" if name == "faces" else "optional"
        if not p.is_file():
            say(f"model {name:8s}MISSING ({need})  run `coldopen setup`"); ok = ok and name != "faces"
        elif sha256(p) != m["sha256"]:
            say(f"model {name:8s}DAMAGED ({need})  checksum differs; run `coldopen setup` to fetch it again"); ok = False
        else:
            say(f"model {name:8s}ok")
    try:
        say(f"font          ok   {font_dir()}")
    except tools.Missing:
        say("font          MISSING (needed for text unless your project names its own font folder)  run `coldopen setup`")
    from . import transcribe
    say(f"transcription Soniox key {'found' if transcribe.api_key() else 'not set'}; local Whisper {'installed' if _has('faster_whisper') else 'not installed'}; "
        "importing subtitles always works")
    return ok


def _has(mod):
    import importlib.util
    return importlib.util.find_spec(mod) is not None
