"""Speech enhancement with DeepFilterNet3 (48 kHz, streaming ONNX export). Removes steady and changing background noise under speech.
The result is blended with a little of the original so the room does not vanish completely (which sounds processed)."""
import numpy as np, onnxruntime as ort
from scipy import signal
from . import models

HOP = 512
_s = None


def _session():
    global _s
    if _s is None:
        so = ort.SessionOptions(); so.log_severity_level = 3; so.intra_op_num_threads = 2
        _s = ort.InferenceSession(str(models.path("denoise")), so, providers=["CPUExecutionProvider"])
    return _s


def enhance(x, keep=0.06):
    """x: float32 mono at 48 kHz. Returns the cleaned signal, time-aligned with x, with `keep` of the original mixed back in."""
    s = _session()
    state = {i.name: np.zeros([d if isinstance(d, int) else 1 for d in i.shape], np.float32) for i in s.get_inputs() if i.name != "input_frame"}
    state["erb_norm_state"] = np.linspace(-60.0, -90.0, 32, dtype=np.float32)
    state["band_unit_norm_state"] = np.linspace(0.001, 0.0001, 96, dtype=np.float32).reshape(1, 96, 1)
    names = [o.name for o in s.get_outputs()]
    n = len(x)
    xp = np.pad(x.astype(np.float32), (0, (-n) % HOP + 4 * HOP))
    out = np.zeros_like(xp)
    for i in range(0, len(xp), HOP):
        res = s.run(names, {"input_frame": xp[i:i + HOP], **state})
        out[i:i + HOP] = res[0]
        for nm, v in zip(names[1:], res[1:]):
            state[nm[4:]] = v
    k = min(len(xp), 48000 * 12)
    lag = int(np.argmax(signal.correlate(out[:k], xp[:k], mode="full")) - (k - 1))     # the model answers a few frames late
    y = out[lag:lag + n] if 0 <= lag < 6 * HOP else out[:n]
    y = np.pad(y, (0, n - len(y)))
    return ((1 - keep) * y + keep * x).astype(np.float32), lag
