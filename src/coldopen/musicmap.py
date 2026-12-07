"""Reading a piece of music without ears: its tempo and bar grid, a bar-by-bar table (level, share of the band speech lives in,
bass, air, onsets, where sections change, a key estimate), and a spectrogram picture with bar lines.
Decision aids, not a substitute for listening. Tempo detection can lock onto the wrong grid; check the bar length on the picture."""
from pathlib import Path
import numpy as np, cv2
from scipy.io import wavfile
from scipy import signal
from . import tools

NOTE = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]
MAJ = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
MIN = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])


def grid(path, lo=85, hi=135):
    """beat grid of a track: the tempo between lo and hi beats per minute whose comb fits the onsets best"""
    from .media import read_wav
    sr, d = read_wav(path)
    x = d.mean(axis=1) if d.ndim == 2 else d
    f, t, S = signal.stft(x, sr, nperseg=1024, noverlap=768)
    mag = np.abs(S); fps = sr / 256
    flux = np.maximum(0, np.diff(np.log1p(mag * 50), axis=1)).sum(0)
    flux = np.maximum(flux - signal.medfilt(flux, int(fps) // 2 * 2 + 1), 0)
    best = (0, 0, 0)
    for bpm in np.arange(lo, hi, 0.02):
        per = 60 / bpm * fps
        for ph in np.linspace(0, per, 24, endpoint=False):
            idx = (ph + per * np.arange(int((len(flux) - ph) / per))).astype(int)
            sc = flux[idx].mean()
            if sc > best[0]:
                best = (sc, bpm, ph / fps)
    _, bpm, ph = best
    beat = 60 / bpm
    ph = max(np.arange(ph - 0.05, ph + 0.05, 0.002), key=lambda p: flux[((p + beat * np.arange(int((len(x) / sr - p) / beat) - 1)) * fps).astype(int)].mean())
    ph = ph % beat
    return x, sr, bpm, beat, ph, f, mag, fps


def analyse(path, lo=85, hi=135, beats_per_bar=4, bar=None, first=None):
    """bar-by-bar facts about a track. With `bar` (and `first`) the grid is the one you give, not the detected one."""
    x, sr, bpm, beat, ph, f, mag, fps = grid(path, lo, hi)
    if bar:
        beat, ph, bpm = bar / beats_per_bar, (first if first is not None else ph), 60 * beats_per_bar / bar
    bar = beats_per_bar * beat
    n = int((len(x) / sr - ph) / bar)
    flux = np.maximum(0, np.diff(np.log1p(mag * 50), axis=1)).sum(0)
    thr = np.percentile(flux, 90)
    pitch = 69 + 12 * np.log2(np.maximum(f, 1) / 440)
    ok = (f > 60) & (f < 2000)
    pc = (np.round(pitch).astype(int) % 12)
    rows = []
    for k in range(n):
        a, b = ph + k * bar, ph + (k + 1) * bar
        seg = x[int(a * sr):int(b * sr)]
        m = mag[:, int(a * fps):int(b * fps)]
        p = (m ** 2).sum(1)
        tot = p.sum() + 1e-12
        ch = np.array([p[ok & (pc == c)].sum() for c in range(12)])
        rows.append(dict(t=a, lv=10 * np.log10((seg ** 2).mean() + 1e-12),
                         sp=10 * np.log10(p[(f > 1000) & (f < 4000)].sum() / tot + 1e-12),
                         bass=10 * np.log10(p[f < 150].sum() / tot + 1e-12),
                         hi=10 * np.log10(p[f > 6000].sum() / tot + 1e-12),
                         on=(flux[int(a * fps):int(b * fps)] > thr).sum() / bar,
                         ch=ch / (ch.sum() + 1e-12), spec=np.log1p(m.mean(1) * 50)))
    allch = sum(r["ch"] for r in rows)
    best = max(((np.corrcoef(np.roll(prof, c), allch)[0, 1], NOTE[c] + (" major" if prof is MAJ else " minor"))
                for c in range(12) for prof in (MAJ, MIN)))
    nov = [0] + [float(np.linalg.norm(rows[k]["spec"] - rows[k - 1]["spec"])) for k in range(1, n)]
    return dict(bpm=bpm, beat=beat, ph=ph, bar=bar, n=n, rows=rows, key=best[1], nov=nov, dur=len(x) / sr)


def report(path, lo=85, hi=135, beats_per_bar=4, bar=None, first=None, say=print):
    A = analyse(path, lo, hi, beats_per_bar, bar, first)
    say(f"{Path(path).name}: {A['dur']:.1f} s, {A['bpm']:.2f} bpm, beat {A['beat']:.4f} s, "
        f"bar {A['bar']:.3f} s ({beats_per_bar} beats), first bar line {'given' if bar else 'detected'} at {A['ph']:.3f} s, {A['n']} bars, key about {A['key']}")
    if not bar:
        say("The grid is a detection and can be wrong (half, double, or the wrong first beat). Confirm it on a `coldopen music-spec` picture; "
            "then repeat with --bar and --first to get this table on the true grid.")
    nv = np.array(A["nov"]); cut = np.percentile(nv, 85)
    say(" bar   time   level  speech-band  bass   air   onsets/s  change")
    for k, r in enumerate(A["rows"]):
        mark = " <== section" if nv[k] > cut else ""
        say(f" {k:3d} {r['t']:6.1f}  {r['lv']:6.1f}   {r['sp']:6.1f}   {r['bass']:6.1f} {r['hi']:6.1f}   {r['on']:5.1f}   {nv[k]:5.1f}{mark}")
    return A


def spec(path, a, b, out, beat=None, ph=0.0, per_bar=4, width=2400, height=900):
    """log-frequency spectrogram picture of seconds a..b of a track, with beat ticks and numbered bar lines"""
    from .media import read_wav
    sr, d = read_wav(path)
    d = d[int(a * sr):int(b * sr)]
    x = d.mean(axis=1) if d.ndim == 2 else d
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    f, t, S = signal.stft(x, sr, nperseg=4096, noverlap=4096 - 480)
    mag = 20 * np.log10(np.abs(S) + 1e-7)
    fl = np.geomspace(40, 12000, height)
    idx = np.clip(np.searchsorted(f, fl), 0, len(f) - 1)
    img = mag[idx][::-1]
    img = np.clip((img + 95) / 70, 0, 1)
    img = cv2.resize((img * 255).astype(np.uint8), (width, height), interpolation=cv2.INTER_AREA)
    img = cv2.applyColorMap(img, cv2.COLORMAP_MAGMA)
    y_of = lambda hz: int(height - 1 - np.searchsorted(fl, hz))
    for hz in (100, 250, 500, 1000, 2000, 4000, 8000):
        cv2.line(img, (0, y_of(hz)), (width, y_of(hz)), (90, 90, 90), 1)
        cv2.putText(img, f"{hz}", (4, y_of(hz) - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (200, 200, 200), 1)
    if beat:
        k = int(np.ceil((a - ph) / beat))
        while ph + k * beat < b:
            tx = int((ph + k * beat - a) / (b - a) * width)
            bar = k % per_bar == 0
            cv2.line(img, (tx, 0), (tx, height if bar else 18), (255, 255, 255) if bar else (160, 160, 160), 1)
            if bar:
                cv2.putText(img, f"{k // per_bar} ({ph + k * beat:.1f})", (tx + 3, 34), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
            k += 1
    tools.imwrite(out, img, [cv2.IMWRITE_JPEG_QUALITY, 80])
    return out
