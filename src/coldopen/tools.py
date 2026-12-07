"""Facts about this machine: where ffmpeg is, where downloaded models are kept, which processor runs the models."""
import os, shutil, subprocess
from pathlib import Path


class Missing(RuntimeError):
    """something the machine lacks; the message says what to do about it"""


def cache_dir():
    d = os.environ.get("COLDOPEN_CACHE")
    if d:
        return Path(d).expanduser()
    if os.name == "nt" and os.environ.get("LOCALAPPDATA"):
        return Path(os.environ["LOCALAPPDATA"]) / "coldopen"
    return Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")).expanduser() / "coldopen"


def imread(path, flags=None):
    """cv2.imread that also works when the path has non-English letters on Windows"""
    import cv2, numpy as np
    return cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_COLOR if flags is None else flags)


def imwrite(path, img, params=()):
    """cv2.imwrite that also works when the path has non-English letters on Windows"""
    import cv2
    ok, buf = cv2.imencode(Path(path).suffix, img, list(params))
    if not ok:
        raise RuntimeError(f"could not encode {path}")
    buf.tofile(str(path))


def filter_path(path):
    """a path written so that it can sit inside single quotes in an ffmpeg filter: forward slashes, and the colon of a Windows
    drive letter (or any other colon) escaped"""
    p = Path(path).as_posix()
    if "'" in p:
        raise Missing(f"The folder {p} has an apostrophe in its name, which ffmpeg's filter syntax cannot take. Move or rename it.")
    return p.replace(":", "\\:")


def _has_libass(exe):
    try:
        out = subprocess.run([exe, "-hide_banner", "-filters"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return any(line.split()[1:2] == ["ass"] for line in out.splitlines() if len(line.split()) > 2)


_ff = None


def ffmpeg():
    """path of an ffmpeg that can draw text (built with libass). Order: the COLDOPEN_FFMPEG variable, `ffmpeg` on the PATH,
    the binary that comes with the imageio-ffmpeg package."""
    global _ff
    if _ff:
        return _ff
    env = os.environ.get("COLDOPEN_FFMPEG")
    if env:
        if not Path(env).is_file():
            raise Missing(f"COLDOPEN_FFMPEG points to '{env}', which is not a file. Unset it or point it to an ffmpeg program.")
        _ff = env
        return _ff
    tried = []
    on_path = shutil.which("ffmpeg")
    if on_path:
        if _has_libass(on_path):
            _ff = on_path
            return _ff
        tried.append(f"{on_path} (no libass, so it cannot draw text)")
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if _has_libass(exe):
            _ff = exe
            return _ff
        tried.append(f"{exe} (no libass)")
    except Exception as e:  # the package is missing or has no binary for this machine
        tried.append(f"imageio-ffmpeg ({e.__class__.__name__})")
    raise Missing("No usable ffmpeg found. Install one built with libass (for example `brew install ffmpeg`, or `pip install imageio-ffmpeg`), "
                  "or set COLDOPEN_FFMPEG to its path. Tried: " + "; ".join(tried or ["nothing on the PATH"]))


def ff(*args, **kw):
    """run ffmpeg quietly; raises if it fails"""
    return subprocess.run([ffmpeg(), "-hide_banner", "-loglevel", "error", *map(str, args)], check=True, **kw)


def providers(prefer_gpu=True):
    """ONNX Runtime execution providers to try, best first. COLDOPEN_PROVIDER = cpu | coreml | cuda | directml forces one."""
    import onnxruntime as ort
    have = ort.get_available_providers()
    want = os.environ.get("COLDOPEN_PROVIDER", "auto").lower()
    out = []
    if prefer_gpu and want in ("auto", "coreml") and "CoreMLExecutionProvider" in have:
        out.append(("CoreMLExecutionProvider", {"coreml_flags": "16"}))   # 16: compile as an ML Program, the fast path on Apple GPUs
    if prefer_gpu and want in ("auto", "cuda") and "CUDAExecutionProvider" in have:
        out.append("CUDAExecutionProvider")
    if prefer_gpu and want in ("auto", "directml") and "DmlExecutionProvider" in have:
        out.append("DmlExecutionProvider")                                # any GPU on Windows, with the onnxruntime-directml package
    if want not in ("auto", "cpu") and not out:
        raise Missing(f"COLDOPEN_PROVIDER={want}, but ONNX Runtime on this machine offers only: {', '.join(have)}")
    out.append("CPUExecutionProvider")
    return out


def provider_name(session):
    return session.get_providers()[0].replace("ExecutionProvider", "")
