"""Text as alpha masks. libass does the shaping (so joined scripts such as Persian come out right); colour, shadow and motion
are applied by the compositor."""
import hashlib, os, re, subprocess
import numpy as np, cv2
from . import models, tools
from .project import current

_mem = {}


def mask(text, size, font):
    """float32 alpha mask of one run of text. Every mask of a given size has the same height and baseline."""
    key = hashlib.md5(f"{text}|{size}|{font}".encode()).hexdigest()
    if key in _mem:
        return _mem[key]
    p = current()
    cache = p.work / "text"
    cache.mkdir(parents=True, exist_ok=True)
    png = cache / f"{key}.png"
    if not png.exists():
        fonts = p.fonts_dir or models.font_dir()
        w, h = int(min(3800, max(300, len(text) * size * 0.9 + 200))), int(size * 2.0)
        ass, tmp = cache / f"{key}.{os.getpid()}.ass", cache / f"{key}.{os.getpid()}.png"   # parallel workers may want the same word at once
        ass.write_text("\n".join([
            "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {w}", f"PlayResY: {h}", "WrapStyle: 2", "", "[V4+ Styles]",
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
            f"Style: T,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,2,0,0,0,-1", "", "[Events]",
            "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
            f"Dialogue: 0,0:00:00.00,0:00:05.00,T,,0,0,0,,{{\\pos({w // 2},{int(h - size * 0.5)})}}{text}"]) + "\n", encoding="utf-8")
        # ffmpeg runs inside the cache folder and is given bare file names, so no path has to survive filter quoting except the font folder
        subprocess.run([tools.ffmpeg(), "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"color=c=black:s={w}x{h}:r=1", "-frames:v", "1",
                        "-vf", f"ass='{ass.name}':fontsdir='{tools.filter_path(fonts)}',format=gray", tmp.name], check=True, stderr=subprocess.DEVNULL, cwd=cache)
        ass.unlink()
        os.replace(tmp, png)
    m = tools.imread(png, cv2.IMREAD_GRAYSCALE).astype(np.float32) / 255.0
    cols = np.where(m.max(axis=0) > 0.02)[0]
    m = m[:, max(0, cols[0] - 6):cols[-1] + 7] if len(cols) else m[:, :10]
    _mem[key] = m
    return m


_wm = {}


def wmask(text, size, font):
    """mask of one word. In right-to-left text a word may mix Latin and right-to-left letters; each script is then shaped by
    itself and the pieces are set right to left, first piece rightmost, so the reading order is right whatever libass decides
    about direction."""
    if current().direction != "rtl":
        return mask(text, size, font)
    runs = [r for r in re.split(r"([A-Za-z][A-Za-z0-9'.-]*)", text) if r]
    if len(runs) == 1:
        return mask(text, size, font)
    key = (text, size, font)
    if key not in _wm:
        ms = [mask(r, size, font) for r in runs][::-1]                      # visual order, left to right
        _wm[key] = np.ascontiguousarray(np.hstack([m[:, (4 if i else 0):m.shape[1] - (5 if i < len(ms) - 1 else 0)] for i, m in enumerate(ms)]))
    return _wm[key]


def lay_words(words, size, cx, cy, maxw, font):
    """word layout on one or two lines, in the project's reading direction; returns (mask, colour, x centre, y centre) per word."""
    ms = [(wmask(w, size, font), c) for w, c in words]
    gap = size * 0.12
    width = lambda seq: sum(m.shape[1] for m, _ in seq) + gap * (len(seq) - 1)
    lines = [ms]
    if width(ms) > maxw and len(ms) > 1:
        best = min(range(1, len(ms)), key=lambda i: abs(width(ms[:i]) - width(ms[i:])))
        lines = [ms[:best], ms[best:]]
    rtl = current().direction == "rtl"
    out = []
    for li, line in enumerate(lines):
        y = cy + (li - (len(lines) - 1) / 2) * size * 1.22
        x = cx + width(line) / 2 if rtl else cx - width(line) / 2
        for m, c in line:
            if rtl:
                out.append((m, c, x - m.shape[1] / 2, y)); x -= m.shape[1] + gap
            else:
                out.append((m, c, x + m.shape[1] / 2, y)); x += m.shape[1] + gap
    return out


_sh = {}


def shadow(m, size):
    k = id(m)
    if k not in _sh:
        _sh[k] = cv2.GaussianBlur(m, (0, 0), size * 0.07)
    return _sh[k]


def draw(canvas, m, color, cx, cy, scale=1.0, alpha=1.0, size=80, shade=0.6):
    """paint mask m centred at (cx, cy) on a float32 BGR canvas, with a soft shadow underneath."""
    if alpha <= 0.003:
        return
    layers = [(shadow(m, size), (0, 0, 0), alpha * shade, size * 0.045)] if shade else []
    layers.append((m, color, alpha, 0))
    for mm, col, a, dy in layers:
        if abs(scale - 1) > 1e-3:
            mm = cv2.resize(mm, None, fx=scale, fy=scale, interpolation=cv2.INTER_LINEAR)
        h, w = mm.shape
        x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2 + dy))
        xa, ya, xb, yb = max(x0, 0), max(y0, 0), min(x0 + w, canvas.shape[1]), min(y0 + h, canvas.shape[0])
        if xa >= xb or ya >= yb:
            continue
        mk = (mm[ya - y0:yb - y0, xa - x0:xb - x0] * a)[..., None]
        canvas[ya:yb, xa:xb] = canvas[ya:yb, xa:xb] * (1 - mk) + np.float32(col) * mk
