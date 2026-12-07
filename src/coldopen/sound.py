"""The sound of a cut: the dialogue rebuilt piece by piece and levelled, background noise removed, a whisper of room tone,
the music cut into cues on its own bar lines, a look-ahead limiter to the loudness target. Writes the mix, three stems and a
cue sheet, and prints the numbers a person cannot be asked to hear."""
import json, os, subprocess
import numpy as np
from scipy.io import wavfile
from scipy import signal
from . import media as A, cue, tools
from .project import current, runs

SR = A.SR
db = A.db


def faster(x, speed):
    """the same speech, shorter: tempo changed without changing the pitch (ffmpeg's atempo), cut to the exact new length."""
    if abs(speed - 1) < 1e-6:
        return x
    tmp = current().work / f"_tempo_{os.getpid()}"
    wavfile.write(f"{tmp}_in.wav", SR, np.concatenate([np.zeros(SR // 4, np.float32), x.astype(np.float32), np.zeros(SR // 4, np.float32)]))
    tools.ff("-y", "-i", f"{tmp}_in.wav", "-af", f"atempo={speed:.6f}", "-c:a", "pcm_f32le", f"{tmp}_out.wav")
    y = wavfile.read(f"{tmp}_out.wav")[1].astype(np.float32)
    os.remove(f"{tmp}_in.wav"); os.remove(f"{tmp}_out.wav")
    a, n = int(round(SR / 4 / speed)), int(round(len(x) / speed))
    return np.pad(y[a:a + n], (0, max(0, n - len(y[a:a + n]))))


def build(edl, say=print):
    p = current()
    name = edl["name"]
    work = p.work / name; work.mkdir(parents=True, exist_ok=True)
    p.out.mkdir(parents=True, exist_ok=True)
    n = int(edl["dur"] * SR) + 1
    rs = runs(edl)
    # every 'beat' (group of shots) is brought to the same speech level, measured only where someone is speaking
    act = {}
    for run in rs:
        x = A.seg(run[0]["src"][0], run[-1]["src"][1])
        k = np.repeat(A.env_db(x) > -38, int(0.010 * SR))
        act.setdefault(run[0].get("beat"), []).append(x[: len(k)][k])
    gain = {b: float(np.clip(10 ** ((-21 - db(np.concatenate(v))) / 20), 0.45, 2.2)) for b, v in act.items()}

    def place(get):
        out = np.zeros(n, np.float32)
        for run in rs:
            a, b = run[0]["src"][0], run[-1]["src"][1]
            x = faster(get(a, b), edl["speed"])
            quiet_in, quiet_out = A.env_db(A.seg(a, a + 0.02))[0] < -38, A.env_db(A.seg(b - 0.02, b))[0] < -38
            fi = int(run[0].get("fadein", 0.045 if quiet_in else 0.015) * SR)       # long, gentle edges wherever the cut sits in a pause
            fo, mt = int((0.10 if quiet_out else 0.03) * SR), int(run[-1].get("mute_tail", 0) / edl["speed"] * SR)
            if mt:
                x[-mt:] = 0
            x[len(x) - mt - fo:len(x) - mt] *= np.linspace(1, 0, fo) ** 1.5
            x[:fi] *= np.linspace(0, 1, fi)
            i = int(round(run[0]["t0"] * SR))
            out[i:i + len(x)] += x[: n - i] * gain[run[0].get("beat")] * 10 ** (run[0].get("gain_db", 0.0) / 20)   # gain_db: one piece lifted by hand
        return out

    raw = place(lambda a, b: A.seg(a, b).copy())
    hop = int(0.02 * SR)
    fr = lambda z: 20 * np.log10(np.sqrt((z[: len(z) // hop * hop].reshape(-1, hop) ** 2).mean(axis=1)) + 1e-9)
    e_raw = fr(raw)
    talking = e_raw > -30
    keep = p.denoise.get("keep") if p.denoise else None
    if keep is not None:
        # background noise removed with a speech-enhancement model (run with a lead-in so it has settled before the words start);
        # a few per cent of the original is kept so the voices do not sound processed
        from . import denoise

        def cleaned(a, b):
            y, _ = denoise.enhance(A.seg(a - 1.5, b + 0.3), keep=keep)
            return y[int(1.5 * SR):int(1.5 * SR) + int(round((b - a) * SR))].copy()
        clean = place(cleaned)
    else:
        say("noise reduction: skipped (denoise is off in project.json)")
        clean = raw.copy()
    clean = signal.sosfilt(signal.butter(2, 70, btype="high", fs=SR, output="sos"), clean).astype(np.float32)
    clean *= 10 ** ((e_raw[talking].mean() - fr(clean)[talking].mean()) / 20)
    # what is left between the words is pushed down a little further, only far below the level of speech, slowly
    e_cl = fr(clean)
    depth = np.clip((-47.0 - e_cl) / 8.0, 0, 1) * 8.0                         # dB of extra reduction: none above -47, 8 dB below -55
    depth = np.minimum.reduce([np.roll(depth, k) for k in range(-2, 8)])        # never inside 40 ms before or 140 ms after anything louder
    depth = np.convolve(depth, np.hanning(7) / np.hanning(7).sum(), mode="same")
    gcurve = np.interp(np.arange(len(clean)), (np.arange(len(depth)) + 0.5) * hop, 10 ** (-depth / 20)).astype(np.float32)
    dlg = clean * gcurve
    e_fin = fr(dlg)
    between = (e_raw < -42) & (e_raw > -75)
    say(f"noise between words: {e_raw[between].mean():.1f} dB -> {e_cl[between].mean():.1f} dB cleaned -> {e_fin[between].mean():.1f} dB final; "
        f"speech level {e_raw[talking].mean():.1f} -> {e_fin[talking].mean():.1f} dB")
    speech_rms = float(np.sqrt(np.mean(dlg[: len(e_fin) * hop].reshape(-1, hop)[e_fin > -32] ** 2)))
    # a whisper of room so nothing ever falls to digital silence
    if p.room_tone:
        tone = A.seg(*p.room_tone)
        xf = int(0.4 * SR)
        core = tone[xf:].copy(); core[-xf:] = core[-xf:] * np.linspace(1, 0, xf) + tone[:xf] * np.linspace(0, 1, xf)
        bed = np.tile(core, n // len(core) + 2)[:n]
        bed *= 10 ** (-58 / 20) / np.sqrt((bed ** 2).mean())
        blk = np.zeros(n, np.float32)                                              # ...except over black: there, silence is complete
        for it in edl["items"]:
            if it["type"] == "black":
                blk[int(it["t0"] * SR):int(it["t1"] * SR)] = 1
        k = int(0.06 * SR)
        bed *= 1 - np.convolve(blk, np.hanning(k) / np.hanning(k).sum(), mode="same")
    else:
        say("room tone: none (no room_tone range in project.json)")
        bed = np.zeros(n, np.float32)
    # the music
    music, sheet, pres = cue.build(edl, dlg, speech_rms)
    if not sheet:
        say("music: none (no score in the edit list)")
    tail = int(0.5 * SR)
    music[-tail:] *= np.linspace(1, 0, tail)[:, None] ** 2                        # nothing may hang over into whatever follows
    mix = music + (dlg + bed)[:, None]
    stems = p.out / f"{name}_stems"; stems.mkdir(exist_ok=True)
    out = p.out / f"{name}_mix.wav"
    target = p.loudness
    g = 10 ** ((target - (-19.0)) / 20)
    for _ in range(4):   # gain into a look-ahead limiter, adjusted until the programme sits at the loudness target
        wavfile.write(work / "premaster.wav", SR, np.clip(mix * g * 0.5, -1, 1).astype(np.float32))
        tools.ff("-y", "-i", work / "premaster.wav", "-af", "volume=2.0,alimiter=limit=0.84:attack=4:release=90:level=disabled", "-c:a", "pcm_s16le", out)
        i1, p1 = A.loudness(out)
        if abs(i1 - target) < 0.2:
            break
        g *= 10 ** ((target - i1) / 20)
    for nm, arr in (("dialogue", dlg[:, None].repeat(2, 1)), ("music", music), ("room", bed[:, None].repeat(2, 1))):
        wavfile.write(stems / f"{nm}.wav", SR, (np.clip(arr * g, -1, 1) * 32767).astype(np.int16))
    # cue sheet: what the music does, when, and how far it sits under the words
    if sheet:
        sc = edl["score"]
        mono = music.mean(axis=1)
        band = signal.sosfilt(signal.butter(2, [150, 8000], btype="band", fs=SR, output="sos"), mono)
        sp = pres > 0.9
        for c in sheet:
            a, b = int(c["enters"] * SR), int(min(c["ends"], edl["dur"]) * SR)
            m = np.zeros(n, bool); m[a:b] = True
            c["below_speech_db"] = round(20 * np.log10(speech_rms / (np.sqrt(np.mean(band[m & sp] ** 2)) + 1e-12)), 1) if (m & sp).any() else None
            c["below_speech_clear_db"] = round(20 * np.log10(speech_rms / (np.sqrt(np.mean(band[m & (pres < 0.2)] ** 2)) + 1e-12)), 1) if (m & (pres < 0.2)).any() else None
        (p.out / f"{name}_cue_sheet.json").write_text(json.dumps(dict(music=sc.get("title"), by=sc.get("by"), credit=sc.get("credit"),
                                                                    length=round(edl["dur"], 2), cues=sheet), ensure_ascii=False, indent=1), encoding="utf-8")
        md = [f"# Cue sheet: {name}", "", f"Music: {sc.get('title')} by {sc.get('by')}.", "", f"Credit line for the description: {sc.get('credit')}", "",
              "| Cue | Enters | Synced bar line | Ends | Ending | Bars | Under talk | In the clear | Why |", "|---|---|---|---|---|---|---|---|---|"]
        for c in sheet:
            md.append(f"| {c['id']} | {c['enters']:.2f} s | {c['sync']:.2f} s | {c['ends']:.2f} s | {c['end']} | {c['bars'][0]}–{c['bars'][1]} | "
                      f"{c['below_speech_db']} dB | {c['below_speech_clear_db']} dB | {c['why']} |")
            say(f"  cue {c['id']:7s} enters {c['enters']:6.2f}  bar lines {c['barlines'][0]:.2f}..{c['barlines'][-1]:.2f}  ends ({c['end']}) {c['ends']:6.2f}  "
                f"music below speech: {c['below_speech_db']} dB under talk, {c['below_speech_clear_db']} dB in the clear")
        (p.out / f"{name}_cue_sheet.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    say(f"master {i1:.1f} LUFS, peak {p1:.1f} dBFS, {len(dlg) / SR:.2f} s -> {out}; stems in {stems}")
    return dict(lufs=i1, peak=p1, seconds=len(dlg) / SR, mix=str(out))
