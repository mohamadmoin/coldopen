"""Learned upscaling (Real-ESRGAN general x4v3) through ONNX Runtime, on the GPU where there is one.
Speed note: with a free input size the Apple GPU path takes about four times as long per region as with the size fixed per
session. So there is one session per input size, and callers keep the number of sizes small."""
import numpy as np, cv2, onnxruntime as ort
from . import models, tools

_s = {}
used = None      # name of the processor the last session runs on, for reports


def session(h, w):
    global used
    if (h, w) not in _s:
        so = ort.SessionOptions(); so.log_severity_level = 3
        so.add_free_dimension_override_by_name("height", h); so.add_free_dimension_override_by_name("width", w)
        _s[(h, w)] = ort.InferenceSession(str(models.path("upscale")), so, providers=tools.providers())
        used = tools.provider_name(_s[(h, w)])
    return _s[(h, w)]


def upscale4(bgr):
    """uint8 BGR (h, w) -> uint8 BGR (4h, 4w)."""
    x = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    y = session(*bgr.shape[:2]).run(None, {"input": np.ascontiguousarray(x.transpose(2, 0, 1)[None])})[0][0]
    y = np.clip(y.transpose(1, 2, 0), 0, 1)
    return cv2.cvtColor((y * 255 + 0.5).astype(np.uint8), cv2.COLOR_RGB2BGR)


def upscale4_tiled(bgr, tw=640, th=360, pad=16):
    """4x upscale of a large region in equal tiles (one input size); the padding hides the seams."""
    h, w = bgr.shape[:2]
    H, W = -(-h // th) * th, -(-w // tw) * tw
    src = cv2.copyMakeBorder(bgr, pad, pad + H - h, pad, pad + W - w, cv2.BORDER_REFLECT_101)
    out = np.empty((H * 4, W * 4, 3), np.uint8)
    for y in range(0, H, th):
        for x in range(0, W, tw):
            up = upscale4(src[y:y + th + 2 * pad, x:x + tw + 2 * pad])
            out[y * 4:(y + th) * 4, x * 4:(x + tw) * 4] = up[pad * 4:(pad + th) * 4, pad * 4:(pad + tw) * 4]
    return out[:h * 4, :w * 4]
