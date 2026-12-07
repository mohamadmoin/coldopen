"""Music editing: one piece of music, cut into cues on its own bar lines.

Each cue takes a run of whole bars from the track, pins one of its bar lines to a cut in the picture ('sync'), and ends in one of
three musical ways instead of a fade under speech:
  ring    the bar line's note is allowed to sound, then the music is gone and only its reverberation is left
  cut     the phrase ends just before the next bar line; its reverberation hangs over the pause that follows
  button  the bar line's notes play out in the clear (over the last card) and die away
The level is set once per cue against the speech, and comes up a few dB only where nobody speaks for about a second or more."""
import numpy as np
from scipy.io import wavfile
from scipy import signal
from .project import current, Problem

SR = 48000


def load(path):
    sr, d = wavfile.read(current().root / path)
    if sr != SR or d.ndim != 2:
        raise Problem(f"The music file {path} must be a 48 kHz stereo WAV (it is {sr} Hz, {'stereo' if d.ndim == 2 else 'mono'}). "
                      "Convert it, for example: ffmpeg -i track.mp3 -ar 48000 -ac 2 track.wav")
    return d.astype(np.float32) / 32768.0


def impulse(rt60, seed=7):
    """a plain, dark hall: decaying stereo noise, the top rolling off faster than the middle."""
    n = int(rt60 * 1.25 * SR)
    rng = np.random.default_rng(seed)
    t = np.arange(n) / SR
    h = rng.standard_normal((n, 2)).astype(np.float32) * np.exp(-6.91 * t / rt60)[:, None]
    dark = signal.sosfilt(signal.butter(2, 1800, fs=SR, output="sos"), h, axis=0)
    mixk = np.clip(t / (rt60 * 0.5), 0, 1)[:, None]
    h = h * (1 - mixk) + dark * mixk * 1.6
    h = signal.sosfilt(signal.butter(2, [180, 6000], btype="band", fs=SR, output="sos"), h, axis=0)
    h[: int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))[:, None]     # no slap at the very start
    return (h / np.sqrt((h ** 2).sum(axis=0, keepdims=True))).astype(np.float32)


def rms_band(x):
    """level of what a listener hears as 'the music' on ordinary speakers: 150 Hz to 8 kHz."""
    y = signal.sosfilt(signal.butter(2, [150, 8000], btype="band", fs=SR, output="sos"), x.mean(axis=1))
    return float(np.sqrt(np.mean(y ** 2)) + 1e-12)


ENDS = {  # hold after the bar line, fade length, how much of the ending feeds the hall, hall length, hall level
    "ring": dict(hold=0.34, fade=0.40, send=0.9, rt60=2.0, wet=0.55),
    "cut": dict(hold=-0.14, fade=0.12, send=1.6, rt60=1.5, wet=0.45),
    "button": dict(hold=0.95, fade=1.20, send=2.0, rt60=1.9, wet=0.50),
}


def cue(track, sc, c):
    """one cue as (samples, offset of its sync bar line inside them in seconds)."""
    bar, b0 = sc["bar"], sc["first_bar"]
    e = ENDS[c["end"]]
    lead = c.get("soft_in", 0.012)                    # soft_in: an entrance in the clear eases in from just before its bar line
    t_in = b0 + c["from"] * bar - lead
    if c["from"] == 0:
        t_in = max(0.0, b0 - 0.5)                      # the piece's own first breath
    t_end = b0 + c["to"] * bar + e["hold"]             # where the fade starts
    a, b = int(t_in * SR), int((t_end + e["fade"]) * SR)
    x = track[a:b].copy()
    fi = int(lead * SR) if c["from"] else int(0.25 * SR)
    x[:fi] *= np.linspace(0, 1, fi)[:, None] ** 2
    nf = int(e["fade"] * SR)
    x[-nf:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, nf)))[:, None]
    send = np.zeros(len(x), np.float32)
    ns = int(e["send"] * SR)
    s0 = max(0, len(x) - nf - ns)
    send[s0:len(x) - nf] = np.linspace(0, 1, len(x) - nf - s0) ** 1.5
    send[len(x) - nf:] = 1.0
    h = impulse(e["rt60"])
    wet = np.stack([signal.fftconvolve(x[s0:, ch] * send[s0:], h[:, ch]) for ch in (0, 1)], axis=1).astype(np.float32)
    out = np.zeros((s0 + len(wet), 2), np.float32)
    out[:len(x)] = x
    out[s0:] += wet * e["wet"]
    return out, (b0 + c["sync"]["bar"] * bar) - t_in


def presence(dlg, n):
    """1 where someone is speaking (with a little room before and after), 0 where nobody has spoken for about a second; moves slowly."""
    hop = int(0.010 * SR)
    m = len(dlg) // hop
    lv = 20 * np.log10(np.sqrt((dlg[: m * hop].reshape(m, hop) ** 2).mean(axis=1)) + 1e-9)
    on = lv > -40
    pre, post, fill = 30, 15, 90                        # 0.30 s before, 0.15 s after, pauses shorter than 0.9 s count as speech
    idx = np.flatnonzero(on)
    act = np.zeros(m, bool)
    for i in idx:
        act[max(0, i - pre):i + post + 1] = True
    gap_start = None
    for i in range(m):
        if not act[i] and gap_start is None:
            gap_start = i
        if act[i] and gap_start is not None:
            if i - gap_start < fill and gap_start > 0:
                act[gap_start:i] = True
            gap_start = None
    p = np.repeat(act.astype(np.float32), hop)
    p = np.pad(p, (0, max(0, n - len(p))))[:n]
    k = int(0.5 * SR)
    return np.convolve(p, np.hanning(k) / np.hanning(k).sum(), mode="same").astype(np.float32)


def build(edl, dlg, speech_rms):
    """the whole music stem at its final level relative to the dialogue, a cue sheet, and the speech-presence curve."""
    n = len(dlg)
    pres = presence(dlg, n)
    music = np.zeros((n, 2), np.float32)
    sc = edl.get("score")
    if not sc or not sc.get("cues"):
        return music, [], pres
    track = load(sc["file"])
    track = signal.sosfilt(signal.butter(2, 32, btype="high", fs=SR, output="sos"), track, axis=0).astype(np.float32)
    items = {i["id"]: i for i in edl["items"]}
    bar, b0 = sc["bar"], sc["first_bar"]
    sheet = []
    for c in sc["cues"]:
        x, off = cue(track, sc, c)
        t_sync = items[c["sync"]["item"]][c["sync"]["edge"]] + c["sync"].get("offset", 0.0)
        t0 = t_sync - off
        r0, r1 = c["ref"]
        ref = rms_band(track[int((b0 + r0 * bar) * SR):int((b0 + r1 * bar) * SR)])
        g = speech_rms * 10 ** (c["level"] / 20) / ref
        i0 = int(round(t0 * SR))
        j0, j1 = max(0, i0), min(n, i0 + len(x))
        seg = x[j0 - i0:j1 - i0] * g
        lift = 10 ** (c["lift"] * (1 - pres[j0:j1]) / 20)
        music[j0:j1] += seg * lift[:, None]
        tb = lambda k: t_sync + (k - c["sync"]["bar"]) * bar
        sheet.append(dict(id=c["id"], enters=round(max(t0, 0) if c["from"] else tb(0), 2), sync=round(t_sync, 2), ends=round(tb(c["to"]), 2),
                          end=c["end"], bars=[c["from"], c["to"]], gain_db=round(20 * np.log10(g), 1), why=c.get("why", ""),
                          barlines=[round(tb(k), 2) for k in range(int(np.ceil(c["from"])), int(np.floor(c["to"])) + 1)]))
    # soft words named in the edit list ('clarity'): only the band the consonants need is pulled back under them, briefly;
    # the bass and the air of the music carry on, so the music does not seem to dip
    cl = edl.get("clarity")
    if cl and cl.get("ranges"):
        sos = signal.butter(2, [cl.get("low_hz", 700), 6500], btype="band", fs=SR, output="sos")
        mid = signal.sosfiltfilt(sos, music, axis=0).astype(np.float32)
        g = np.ones(n, np.float32)
        for s0, s1 in cl["ranges"]:
            it = next(i for i in edl["items"] if i["type"] == "clip" and i["src"][0] < s1 and s0 < i["src"][1])
            sp = edl.get("speed", 1.0)
            a0, a1 = it["t0"] + (max(s0, it["src"][0]) - it["src"][0]) / sp, it["t0"] + (min(s1, it["src"][1]) - it["src"][0]) / sp
            g[int((a0 - 0.22) * SR):int((a1 + 0.05) * SR)] = 10 ** (-cl.get("db", 9.0) / 20)
        k = int(0.3 * SR)
        g = np.convolve(g, np.hanning(k) / np.hanning(k).sum(), mode="same").astype(np.float32)
        music = (music - mid) + mid * g[:, None]
    # a little room where consonants live, whether or not someone is speaking: one setting, no movement
    bq = signal.tf2sos(*signal.iirpeak(2300, 0.9, fs=SR))
    music = music - 0.3 * signal.sosfilt(bq, music, axis=0).astype(np.float32)
    return music, sheet, pres
