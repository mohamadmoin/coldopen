"""Access to the source: picture frames through ffmpeg, sound from the extracted 48 kHz mono track, and level measurements."""
import subprocess
import numpy as np
from scipy.io import wavfile
from . import tools
from .project import current, Problem

SR = 48000


# ---------------------------------------------------------------- picture
def frames(a, b, fps=None, n=None, exact=False):
    """decode source frames for [a,b) as BGR arrays. With `exact`, the frames come out one for one as they are in the file;
    without it ffmpeg fits them to a constant frame rate and may repeat the first one."""
    p = current()
    cmd = [tools.ffmpeg(), "-hide_banner", "-loglevel", "error", "-ss", f"{a:.6f}" if exact else f"{a:.3f}", "-i", str(p.source)]
    cmd += ["-t", f"{b - a:.3f}"] if n is None else ["-frames:v", str(n)]
    if exact:
        cmd += ["-fps_mode", "passthrough"]
    if fps:
        cmd += ["-vf", f"fps={fps}"]
    cmd += ["-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    size = p.SW * p.SH * 3
    while True:
        buf = proc.stdout.read(size)
        if len(buf) < size:
            break
        yield np.frombuffer(buf, np.uint8).reshape(p.SH, p.SW, 3)
    proc.wait()


def frames_idx(n0, count):
    """source frames number n0 .. n0+count-1 (frame k has timestamp k/fps). The seek point lies a quarter of a frame before
    frame n0, and the frames are passed through one for one: seeking half a frame before and letting ffmpeg fit the frames to a
    constant rate repeated the first frame of about every second shot, which put the rest of that shot one frame late."""
    return frames((n0 - 0.25) / current().fpsf, 0, n=count, exact=True)


def source_frame(t, grid=False):
    """the source frame at second t as an image. With `grid`, lines every 160 pixels with their coordinates are drawn on it, so that
    positions (where a speaker sits, where a banner is) can be read off the picture."""
    import cv2
    img = next(frames(t, 0, n=1), None)
    if img is None:
        raise Problem(f"There is no frame at {t} s; the source is {current().duration:.1f} s long.")
    img = img.copy()
    if grid:
        h, w = img.shape[:2]
        for x in range(0, w, 160):
            cv2.line(img, (x, 0), (x, h), (0, 255, 255), 1); cv2.putText(img, str(x), (x + 4, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)
        for y in range(0, h, 160):
            cv2.line(img, (0, y), (w, y), (0, 255, 255), 1); cv2.putText(img, str(y), (4, y + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 255), 2)
    return img


# ---------------------------------------------------------------- sound
_src = None


def src():
    global _src
    if _src is None:
        f = current().audio
        if not f.is_file():
            raise Problem(f"The sound of the source has not been extracted yet ({f.name} is missing). Run `coldopen ingest` first.")
        sr, d = wavfile.read(f, mmap=True)
        assert sr == SR
        _src = d
    return _src


def seg(a, b):
    """float32 mono samples for source seconds [a, b)."""
    return src()[int(round(a * SR)):int(round(b * SR))].astype(np.float32) / 32768.0


def env_db(x, win=0.010):
    n = int(win * SR)
    m = len(x) // n
    r = np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(axis=1) + 1e-12)
    return 20 * np.log10(r)


def level_at(t):
    """sound level in dB in the 20 ms around a source time"""
    return float(env_db(seg(max(0.0, t - 0.01), t + 0.01), 0.02)[0])


def pauses(a, b, thr=-37.0, min_len=0.18):
    """silent runs inside [a,b] as (start, end) in source seconds."""
    e = env_db(seg(a, b))
    quiet = e < thr
    out, i = [], 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]:
                j += 1
            if (j - i) * 0.010 >= min_len:
                out.append((round(a + i * 0.010, 2), round(a + j * 0.010, 2)))
            i = j
        else:
            i += 1
    return out


def quietest(t, radius=0.04):
    """the quietest 10 ms centre within +-radius of t."""
    a = t - radius - 0.005
    e = env_db(seg(a, t + radius + 0.005), win=0.005)
    k = np.convolve(e, np.ones(2) / 2, mode="valid")
    return round(a + (int(np.argmin(k)) + 1) * 0.005, 3)


def silence(center, thr=-36.0, reach=1.6):
    """the whole silent interval around a time that lies in a pause, to 5 ms; None if that time is not silent."""
    a = max(0.0, center - reach)
    e = env_db(seg(a, center + reach), 0.005)
    i = min(len(e) - 1, int((center - a) / 0.005))
    if e[i] >= thr:
        return None
    lo = i
    while lo > 0 and e[lo - 1] < thr:
        lo -= 1
    hi = i
    while hi < len(e) - 1 and e[hi + 1] < thr:
        hi += 1
    return round(a + lo * 0.005, 3), round(a + (hi + 1) * 0.005, 3)


def read_wav(path):
    """(sample rate, float32 samples in -1..1) of a WAV file with 16, 24 or 32-bit integer or float samples"""
    sr, d = wavfile.read(path)
    if d.dtype == np.int16:
        x = d.astype(np.float32) / 32768.0
    elif d.dtype == np.int32:
        x = d.astype(np.float32) / 2147483648.0
    elif d.dtype == np.uint8:
        x = (d.astype(np.float32) - 128.0) / 128.0
    else:
        x = d.astype(np.float32)
    return sr, x


def loudness(path):
    """(integrated loudness in LUFS, peak in dBFS) of a file, measured by ffmpeg"""
    import re
    r = subprocess.run([tools.ffmpeg(), "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    tail = r[r.rfind("Summary:"):]
    return float(re.search(r"I:\s+(-?[\d.]+) LUFS", tail).group(1)), float(re.search(r"Peak:\s+(-?[\d.]+) dBFS", tail).group(1))


def db(x):
    return 20 * np.log10(np.sqrt(np.mean(np.square(x, dtype=np.float64))) + 1e-9)
