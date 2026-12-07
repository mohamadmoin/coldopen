"""The compositor: where each speaker goes in the frame, how a source frame is cropped, enlarged and graded, and how a finished
frame is put together. Views: one speaker full frame, two speakers in two rounded panels, or the real wide shot."""
import numpy as np
import cv2
from . import media, text as X, tools
from .project import current

W = H = 0
WIDE = True
SHAPE = ""
DRAFT = False
ss = lambda u: (lambda q: q * q * (3 - 2 * q))(float(np.clip(u, 0, 1)))


def back(p):  # ease-out with a small overshoot
    p = float(np.clip(p, 0, 1)) - 1
    return 1 + 2.70158 * p ** 3 + 1.70158 * p ** 2


# ------------------------------------------------------------------ layout
def init(shape, size):
    """layout numbers for one output shape. They are design defaults for 1920x1080 and 1080x1920 frames."""
    global W, H, WIDE, GRAD, VIG, LAY, SHAPE
    SHAPE = shape
    W, H = size
    WIDE = W > H
    yy = np.arange(H, dtype=np.float32)[:, None, None]
    GRAD = 1 - 0.55 * np.clip((yy - 0.58 * H) / (0.42 * H), 0, 1) ** 1.6          # darker towards the bottom, where captions sit
    y2, x2 = np.mgrid[0:H, 0:W].astype(np.float32)
    r2 = ((x2 - W / 2) / (W / 2)) ** 2 + ((y2 - H / 2) / (H / 2)) ** 2
    VIG = np.clip(1 - 0.22 * np.clip(r2 - 0.45, 0, None), 0, 1)[..., None]
    if WIDE:
        m, g = 36, 20
        pw = (W - 2 * m - g) // 2
        LAY = dict(two=[(m, m, pw, H - 2 * m), (m + pw + g, m, pw, H - 2 * m)], radius=26,
                   cap_y=940, cap_y2=940, cap_fs=92, cap_w=0.84, list=(470, 450, 190), num=(1470, 400, 340),
                   single_frac=0.135, two_frac=0.205, ax=dict(right=0.42, left=0.58, centre=0.5), wide_y=0)
    else:
        m, g = 28, 18
        ph = 800
        LAY = dict(two=[(m, 118, W - 2 * m, ph), (m, 118 + ph + g, W - 2 * m, ph)], radius=30,
                   cap_y=1335, cap_y2=118 + ph + g // 2, cap_fs=104, cap_w=0.90, list=(540, 330, 170), num=(540, 350, 290),
                   single_frac=0.21, two_frac=0.17, ax=dict(right=0.45, left=0.55, centre=0.5), wide_y=620)
    LAY["order"] = current().order(shape)
    LAY["ax2"] = dict(right=0.47, left=0.53, centre=0.5)


def crop_for(face, aspect, frac, ax, ay, ymax):
    """source crop that makes the face `frac` of the crop's width and puts it at (ax, ay) inside the crop"""
    p = current()
    w = face[2] / frac
    h = w / aspect
    if h > ymax:
        h = float(ymax); w = h * aspect
    if w > p.SW:
        w = float(p.SW); h = w / aspect
    x = min(max(face[0] - ax * w, 0), p.SW - w)
    y = min(max(face[1] - ay * h, 0), ymax - h)
    return (x, y, w, h), ((face[0] - x) / w, (face[1] - y) / h)


def panels(it, track):
    """list of (dest rect, source crop, zoom anchor, corner radius) for one shot."""
    p = current()
    show, ymax = it["show"], it["max_y"]
    f = {who: (track[it["id"]].get(who) or p.default_face(who)) for who in p.speakers}
    looks = lambda who: p.speakers[who].get("looks", "centre")
    if show == "wide":
        crop, anchor = p.wide(16 / 9)
        if WIDE:
            return [((0, 0, W, H), crop, anchor, 0)]
        bh = int(W * 9 / 16)
        return [((0, LAY["wide_y"], W, bh), crop, anchor, 0)]
    if not isinstance(show, list):
        c, a = crop_for(f[show], W / H, LAY["single_frac"], LAY["ax"][looks(show)], 0.40, ymax)
        return [((0, 0, W, H), c, a, 0)]
    out = []
    for rect, who in zip(LAY["two"], [w for w in LAY["order"] if w in show] + [w for w in show if w not in LAY["order"]]):
        c, a = crop_for(f[who], rect[2] / rect[3], LAY["two_frac"], LAY["ax2"][looks(who)], 0.42, ymax)
        out.append((rect, c, a, LAY["radius"]))
    return out


_rm = {}


def round_mask(w, h, r):
    if (w, h, r) not in _rm:
        m = np.zeros((h, w), np.float32)
        cv2.rectangle(m, (r, 0), (w - r, h), 1.0, -1); cv2.rectangle(m, (0, r), (w, h - r), 1.0, -1)
        for cx, cy in ((r, r), (w - r, r), (r, h - r), (w - r, h - r)):
            cv2.circle(m, (cx, cy), r, 1.0, -1, cv2.LINE_AA)
        _rm[(w, h, r)] = cv2.GaussianBlur(m, (0, 0), 0.8)[..., None]
    return _rm[(w, h, r)]


# ------------------------------------------------------------------ picture
class Source:
    """raw frames of one shot, read in order."""
    def __init__(self, it, speed=1.0):
        self.it, self.gen, self.k, self.last, self.sp = it, None, -1, None, speed

    def get(self, k):
        k = int(round(k * self.sp))                      # at a higher speed some source frames are passed over
        if self.gen is None:
            self.gen = media.frames_idx(self.it["n0"] + k, int(self.it["n"] * self.sp) + 3 - k)
            self.k = k - 1
        while self.k < k:
            fr = next(self.gen, None)
            self.last = fr if fr is not None else self.last
            self.k += 1
        return self.last


def region(img, n_src, crop):
    """the part of a source frame a panel needs, upscaled 4x with the learned model (kept on disk), or left as it is when
    upscaling is off or in draft mode. Returns (image, scale, x0, y0)."""
    p = current()
    x, y, w, h = crop
    x0, y0 = max(0, int(x) - 6), max(0, int(y) - 6)
    x1, y1 = min(p.SW, int(np.ceil(x + w)) + 6), min(p.SH, int(np.ceil(y + h)) + 6)
    # grow to a multiple of 32 where the frame allows it: fewer distinct sizes, so fewer compiled upscaler sessions
    gw, gh = min(p.SW, -(-(x1 - x0) // 32) * 32), min(p.SH, -(-(y1 - y0) // 32) * 32)
    x0 = max(0, min(x0, p.SW - gw)); y0 = max(0, min(y0, p.SH - gh)); x1, y1 = x0 + gw, y0 + gh
    part = img[y0:y1, x0:x1]
    if DRAFT or not p.upscale:
        return part, 1.0, x0, y0
    cache = p.work / "upscaled"
    f = cache / f"f{n_src:06d}_{x0}_{y0}_{x1}_{y1}.jpg"
    if f.exists():
        return tools.imread(f), 4.0, x0, y0
    from . import upscale
    up = upscale.upscale4(part) if part.shape[0] * part.shape[1] <= 420000 else upscale.upscale4_tiled(part)
    soft = cv2.resize(part, (up.shape[1], up.shape[0]), interpolation=cv2.INTER_CUBIC)
    up = cv2.addWeighted(up, 0.85, soft, 0.15, 0)      # a little of the plain enlargement keeps skin from looking drawn
    ok, buf = cv2.imencode(".jpg", up, [cv2.IMWRITE_JPEG_QUALITY, 94])
    if p.upscale_cache:                                # about 1 MB a region: a minute and a half of video is several GB per shape
        cache.mkdir(parents=True, exist_ok=True)
        f.write_bytes(buf.tobytes())
    return cv2.imdecode(buf, cv2.IMREAD_COLOR), 4.0, x0, y0      # the same pixels a later run reads back, so a render never depends on what was cached


def sample(img, scale, crop, ow, oh, x0=0, y0=0):
    x, y, w, h = crop[0] - x0, crop[1] - y0, crop[2], crop[3]
    if w * scale / ow > 1.45:
        img = cv2.resize(img, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA); scale *= 0.5
    Mx = np.float32([[w * scale / ow, 0, x * scale], [0, h * scale / oh, y * scale]])
    out = cv2.warpAffine(img, Mx, (ow, oh), flags=(cv2.INTER_CUBIC if scale > 1.2 else cv2.INTER_LANCZOS4) | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
    if scale <= 1.2:  # plain enlargement needs sharpening
        out = cv2.addWeighted(out, 1.5, cv2.GaussianBlur(out, (0, 0), 1.5), -0.5, 0)
    return out


def grade(img, wm):
    """colour: protect highlights, saturation, a gain per channel (to remove a cast), contrast around a pivot, a lift.
    wm 0..1 adds warmth. All numbers come from `grade` in project.json; the defaults change nothing."""
    g = current().grade
    x = img.astype(np.float32) / 255
    hi = np.maximum(x - g["highlight_knee"], 0)
    x -= g["highlight_amount"] * hi * hi
    sat = g["saturation"] + g["warm_saturation"] * wm
    gains = np.array([g["gains"][0] + g["warm_gains"][0] * wm, g["gains"][1] + g["warm_gains"][1] * wm, g["gains"][2] + g["warm_gains"][2] * wm])
    lum = np.array([0.114, 0.587, 0.299])
    mat = (np.eye(3) * sat + (1 - sat) * lum[None, :]) * gains[:, None]
    x = cv2.transform(x, mat.astype(np.float32))
    return (x - g["pivot"]) * g["contrast"] + g["pivot"] + g["lift"]


def card_bg():
    """backdrop for text cards: a dark, heavily blurred piece of the footage if the project names one, else the background colour."""
    p = current()
    bg = np.float32(p.colours["background"])
    cb = p.card_background
    if not cb:
        out = np.empty((H, W, 3), np.float32); out[:] = bg
        return out * VIG * VIG
    x, y, w, h = (int(v) for v in cb["crop"])
    fr = next(media.frames(cb["at"], 0, n=1))[y:y + h, x:x + w]
    b = cv2.resize(fr, (W, H), interpolation=cv2.INTER_AREA)
    b = cv2.GaussianBlur(b, (0, 0), 46).astype(np.float32) / 255
    return (b * 0.30 + bg * 0.5) * VIG * VIG


def warmth(t, edl, T):
    """how warm the grade is at output time t: a start value, then steps that begin at named shots"""
    w = edl.get("look", {}).get("warmth")
    if not w:
        return 0.0
    v = w.get("start", 0.0)
    for st in w.get("steps", []):
        if t >= T[st["at"]]:
            v = v + (st["to"] - v) * ss((t - T[st["at"]]) / st["over"]) if st.get("over") else st["to"]
    return v


def compose(it, src, k, t, edl, T, track, texts, cardbg):
    p = current()
    if it["type"] == "black":
        canvas = cardbg.copy() if it.get("card") else np.zeros((H, W, 3), np.float32)
    else:
        img, n_src = src.get(k), it["n0"] + int(round(k * edl["speed"]))
        z = it["zoom"][0] + (it["zoom"][1] - it["zoom"][0]) * (k / max(1, it["n"] - 1))
        wm = warmth(t, edl, T)
        canvas = np.empty((H, W, 3), np.float32); canvas[:] = p.colours["background"]
        ps = panels(it, track)
        if it["show"] == "wide" and not WIDE:  # vertical: the wide shot sits in a band over its own blurred image
            fill = sample(img, 1.0, p.fill(W / H), W // 8, H // 8)
            fill = cv2.resize(cv2.GaussianBlur(fill, (0, 0), 6), (W, H), interpolation=cv2.INTER_LINEAR)
            canvas[:] = grade(fill, wm) * 0.42
        for (rx, ry, rw, rh), (x, y, w, h), (ax, ay), rad in ps:
            cw, ch = w / z, h / z
            crop = (x + ax * w - ax * cw, y + ay * h - ay * ch, cw, ch)
            big, scale, x0, y0 = region(img, n_src, (x, y, w, h))
            g = grade(sample(big, scale, crop, rw, rh, x0, y0), wm)
            if rad:
                m = round_mask(rw, rh, rad)
                canvas[ry:ry + rh, rx:rx + rw] = canvas[ry:ry + rh, rx:rx + rw] * (1 - m) + g * m
            else:
                canvas[ry:ry + rh, rx:rx + rw] = g
        canvas *= VIG
        canvas *= GRAD
    for fn in texts:
        fn(canvas, t, it)
    return (np.clip(canvas, 0, 1) * 255 + 0.5).astype(np.uint8)


_lg = {}


def logo(size):
    """the show's mark as a float picture of the given size; a small original is enlarged once with the same model as the footage."""
    p = current()
    if size not in _lg:
        st = p.logo.stat()
        big = p.work / f"logo_{st.st_size}_{int(st.st_mtime)}.png"       # a changed logo file gets a new cache
        if not big.exists():
            src = tools.imread(p.logo)
            h, w = src.shape[:2]
            if h != w:                                  # the mark is drawn in a square: keep the middle of a wider or taller image
                m = min(h, w)
                src = src[(h - m) // 2:(h - m) // 2 + m, (w - m) // 2:(w - m) // 2 + m]
            if p.upscale:
                from . import upscale
                src = upscale.upscale4(src)
            big.parent.mkdir(parents=True, exist_ok=True)
            tools.imwrite(big, src)
        _lg[size] = cv2.resize(tools.imread(big), (size, size), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    return _lg[size]
