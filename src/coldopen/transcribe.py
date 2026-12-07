"""Words with times and speakers, from one of three sources: the Soniox service, a local Whisper model, or a subtitle file you
already have. All give the same result: work/words.json ([{w, s, e, spk}], times in milliseconds) and a readable
work/transcript.txt. Word times from any recogniser can be off by a few tenths of a second: choose lines by the words, then set
the exact cut from the sound level (`coldopen pauses`)."""
import json, os, re, time, urllib.request
from pathlib import Path
from . import tools
from .project import current, Problem

API = "https://api.soniox.com/v1"


def api_key():
    """the Soniox key from the environment, or from an env file named by COLDOPEN_ENV_FILE (or ~/.config/coldopen/env).
    It is never printed or written anywhere."""
    k = os.environ.get("SONIOX_API_KEY")
    if k:
        return k
    f = Path(os.environ.get("COLDOPEN_ENV_FILE", Path.home() / ".config" / "coldopen" / "env")).expanduser()
    if f.is_file():
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            m = re.match(r"\s*(?:export\s+)?SONIOX_API_KEY\s*=\s*(.+?)\s*$", line)
            if m:
                return m.group(1).strip("\"'")
    return None


def _call(key, method, path, body=None, headers=None, raw=None):
    h = {"Authorization": f"Bearer {key}"}; h.update(headers or {})
    data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
    if body is not None:
        h["Content-Type"] = "application/json"
    with urllib.request.urlopen(urllib.request.Request(API + path, data=data, headers=h, method=method), timeout=600) as r:
        t = r.read()
        return json.loads(t) if t else {}


def soniox(audio, languages, say=print):
    """tokens from Soniox for an audio file. The audio is uploaded to api.soniox.com and deleted there afterwards."""
    key = api_key()
    if not key:
        raise Problem("No Soniox key found. Set SONIOX_API_KEY, or put it in an env file and set COLDOPEN_ENV_FILE to its path. "
                      "Or use `--provider whisper` (local) or `--provider import --file subtitles.srt`.")
    ogg = Path(str(audio) + ".upload.ogg")
    tools.ff("-y", "-i", audio, "-ac", "1", "-c:a", "libopus", "-b:a", "40k", ogg)
    say(f"Sending the sound ({ogg.stat().st_size / 1e6:.1f} MB) to Soniox (api.soniox.com) for transcription. It is deleted there when the result is back.")
    bd = "----coldopen" + str(int(time.time()))
    body = (f"--{bd}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"audio.ogg\"\r\nContent-Type: audio/ogg\r\n\r\n").encode() + ogg.read_bytes() + f"\r\n--{bd}--\r\n".encode()
    f = _call(key, "POST", "/files", raw=body, headers={"Content-Type": f"multipart/form-data; boundary={bd}"})
    ogg.unlink()
    job = _call(key, "POST", "/transcriptions", body={"file_id": f["id"], "model": "stt-async-v6", **({"language_hints": languages} if languages else {}),
                                                      "enable_speaker_diarization": True})
    try:
        while True:
            st = _call(key, "GET", f"/transcriptions/{job['id']}")
            if st["status"] in ("completed", "error"):
                break
            time.sleep(3)
        if st["status"] != "completed":
            raise Problem(f"Soniox could not transcribe the file: {st.get('error_message') or st['status']}")
        tr = _call(key, "GET", f"/transcriptions/{job['id']}/transcript")
    finally:
        try:
            _call(key, "DELETE", f"/transcriptions/{job['id']}"); _call(key, "DELETE", f"/files/{f['id']}")
        except Exception:
            say("warning: the uploaded file could not be deleted at Soniox; remove it in your Soniox console")
    return words_from_tokens(tr["tokens"])


def words_from_tokens(tokens):
    """merge sub-word tokens into words: a token that starts with a space, or a change of speaker, starts a new word"""
    words = []
    for t in tokens:
        tx = t.get("text")
        if not tx:
            continue
        if not words or tx.startswith(" ") or t.get("speaker") != words[-1]["spk"]:
            words.append({"w": tx.strip(), "s": t["start_ms"], "e": t["end_ms"], "spk": t.get("speaker")})
        else:
            words[-1]["w"] += tx; words[-1]["e"] = t["end_ms"]
    return [w for w in words if w["w"]]


def whisper(audio, languages, model="small", say=print):
    """words from a local Whisper model (the optional faster-whisper package). Nothing leaves the machine. No speakers."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        raise Problem("Local Whisper is not installed. Install it with `pip install faster-whisper`, or use another provider.")
    say(f"Transcribing on this machine with Whisper '{model}' (the model is downloaded on first use). This can take a while.")
    m = WhisperModel(model, device="auto", compute_type="int8")
    segs, _ = m.transcribe(str(audio), language=(languages[0] if languages else None), word_timestamps=True, vad_filter=True)
    return [{"w": w.word.strip(), "s": int(round(w.start * 1000)), "e": int(round(w.end * 1000)), "spk": None}
            for s in segs for w in (s.words or []) if w.word.strip()]


def _ms(h, m, s, frac):
    return ((int(h) * 60 + int(m)) * 60 + int(s)) * 1000 + int(frac.ljust(3, "0")[:3])


def from_subtitles(path):
    """words from an SRT or VTT file, or from a JSON list of {w, s, e, spk}. Subtitles time whole lines, so the time of each word
    inside a line is an estimate by its share of the letters."""
    path = Path(path)
    if not path.is_file():
        raise Problem(f"There is no file {path}.")
    text = path.read_text(encoding="utf-8-sig", errors="replace")
    if path.suffix.lower() == ".json":
        d = json.loads(text)
        d = d.get("tokens", d) if isinstance(d, dict) else d
        if d and "start_ms" in d[0]:
            return words_from_tokens(d)
        return [{"w": w["w"], "s": int(w["s"]), "e": int(w["e"]), "spk": w.get("spk")} for w in d]
    words = []
    rx = re.compile(r"(?:(\d+):)?(\d+):(\d+)[.,](\d+)\s*-->\s*(?:(\d+):)?(\d+):(\d+)[.,](\d+)")
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n")):
        lines = [x for x in block.split("\n") if x.strip()]
        i = next((k for k, x in enumerate(lines) if rx.search(x)), None)
        if i is None:
            continue
        g = rx.search(lines[i]).groups()
        a, b = _ms(g[0] or 0, g[1], g[2], g[3]), _ms(g[4] or 0, g[5], g[6], g[7])
        body = re.sub(r"<[^>]+>", "", " ".join(lines[i + 1:])).strip()
        spk = None
        m = re.match(r"^(?:\[([^\]]{1,24})\]|([^:]{1,24}):)\s+(.*)$", body)       # "[S1] text" or "Name: text"
        if m:
            spk, body = (m.group(1) or m.group(2)).strip(), m.group(3)
        ws = body.split()
        n = sum(len(w) for w in ws) or 1
        acc = 0
        for w in ws:
            s = a + (b - a) * acc // n
            acc += len(w)
            words.append({"w": w, "s": int(s), "e": int(a + (b - a) * acc // n), "spk": spk})
    if not words:
        raise Problem(f"No subtitle lines were found in {path.name}. It should be an SRT or VTT file, or a JSON list of words.")
    return words


def to_srt(words):
    """words as an SRT file, one line per sentence or breath, with the speaker in brackets"""
    out = []
    for n, s in enumerate(segments(words), 1):
        t = lambda ms: f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"
        spk = f"[S{s[0]['spk']}] " if s[0].get("spk") is not None else ""
        out.append(f"{n}\n{t(s[0]['s'])} --> {t(s[-1]['e'])}\n{spk}{' '.join(w['w'] for w in s)}\n")
    return "\n".join(out)


def segments(words):
    """lines for reading: split on a change of speaker, a pause over 0.7 s, the end of a sentence, or 40 words"""
    segs, cur = [], []
    for w in words:
        if cur and (w["spk"] != cur[-1]["spk"] or w["s"] - cur[-1]["e"] > 700 or re.search(r"[.?!؟]$", cur[-1]["w"]) or len(cur) >= 40):
            segs.append(cur); cur = []
        cur.append(w)
    if cur:
        segs.append(cur)
    return segs


def write(words, say=print):
    p = current()
    p.work.mkdir(parents=True, exist_ok=True)
    for name in ("words.json", "transcript.txt"):       # a transcript may have cost money: the previous one is kept once
        if (p.work / name).is_file():
            os.replace(p.work / name, p.work / (name + ".previous"))
    (p.work / "words.json").write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
    ts = lambda ms: f"{ms // 60000:02d}:{ms % 60000 / 1000:05.2f}"
    segs = segments(words)
    with open(p.work / "transcript.txt", "w", encoding="utf-8") as f:
        for s in segs:
            who = f"S{s[0]['spk']}" if s[0].get("spk") is not None else "-"
            f.write(f"[{ts(s[0]['s'])}-{ts(s[-1]['e'])}] {who}: {' '.join(w['w'] for w in s)}\n")
    talk = {}
    for s in segs:
        talk[s[0].get("spk")] = talk.get(s[0].get("spk"), 0) + s[-1]["e"] - s[0]["s"]
    say(f"{len(words)} words in {len(segs)} lines -> {p.work / 'words.json'} and {p.work / 'transcript.txt'}")
    say("minutes of talk per speaker: " + ", ".join(f"{'S' + str(k) if k is not None else 'unknown'} {v / 60000:.1f}" for k, v in sorted(talk.items(), key=lambda kv: str(kv[0]))))
    return segs


def _audio():
    f = current().audio
    if not f.is_file():
        raise Problem("The sound of the source has not been extracted yet. Run `coldopen ingest` first.")
    return f


def run(provider=None, file=None, model="small", say=print):
    p = current()
    langs = p.data.get("languages", [])
    if not langs and (provider or "") != "import" and not file:
        say("note: 'languages' is empty in project.json, so the recogniser will guess the language. Set it (for example [\"en\"]) for a better result.")
    if provider is None:      # what is available, in the order of least cost to the user
        provider = "import" if file else "whisper" if tools_has("faster_whisper") else None     # never a default that uploads
        if provider is None:
            raise Problem("Choose how to transcribe:\n"
                          "  --provider import --file subtitles.srt   use subtitles or a word list you already have\n"
                          "  --provider soniox                        needs SONIOX_API_KEY; sends the sound to Soniox (paid, labels the speakers)\n"
                          "  --provider whisper                       local and free, no speaker labels; needs `pip install faster-whisper`")
    if provider == "import":
        if not file:
            raise Problem("`--provider import` needs `--file` with an SRT, VTT or JSON file.")
        words = from_subtitles(file)
    elif provider == "soniox":
        words = soniox(_audio(), langs, say)
    elif provider == "whisper":
        words = whisper(_audio(), langs, model, say)
    else:
        raise Problem(f"Unknown provider '{provider}'. Providers are: soniox, whisper, import.")
    return write(words, say)


def _plain(t):
    return re.sub(r"[\W_]+", "", t, flags=re.UNICODE).lower()


def check_mix(wav, provider=None, model="small", cut=None, say=print):
    """transcribe a finished mix and print the words with times, to check by machine that every line can still be understood.
    With `cut`, each caption of that cut is compared with what was heard around its time."""
    p = current()
    langs = p.data.get("languages", [])
    provider = provider or "whisper"
    words = soniox(wav, langs, say) if provider == "soniox" else whisper(wav, langs, model, say)
    line, last = [], None
    for w in words:
        if last is not None and (w["s"] - last > 900 or len(line) > 11):
            say(f"{line[0]['s'] / 1000:6.2f}  " + " ".join(x["w"] for x in line)); line = []
        line.append(w); last = w["s"]
    if line:
        say(f"{line[0]['s'] / 1000:6.2f}  " + " ".join(x["w"] for x in line))
    if cut:
        from .project import out_time_near
        edl = p.load_cut(cut)
        (p.work / cut).mkdir(parents=True, exist_ok=True)
        (p.work / cut / "asr.json").write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
        say("")
        say("captions against what was heard (a word counts when it was heard within 1.5 s of its caption):")
        tot = hit = 0
        for c in edl["captions"]:
            t0, t1 = out_time_near(edl, c["s"]), out_time_near(edl, c["e"])
            near = [w for w in words if t0 - 1.5 <= w["s"] / 1000 <= t1 + 1.5]
            heard = "".join(_plain(w["w"]) for w in near)
            want = [x for x in c["text"].split() if _plain(x)]
            got = [x for x in want if _plain(x) in heard]
            tot += len(want); hit += len(got)
            if len(got) < len(want):
                say(f"  {t0:6.2f} s  caption: {c['text']}")
                say(f"            heard:   {' '.join(w['w'] for w in near if t0 - 0.3 <= w['s'] / 1000 <= t1 + 0.3)}")
        say(f"{hit} of {tot} caption words were heard as written ({100 * hit / max(1, tot):.0f} %). A difference is often only spelling (a digit for a "
            "number word, another script for a borrowed word): read the two lines above before treating it as a lost word.")
    return words


def tools_has(mod):
    import importlib.util
    return importlib.util.find_spec(mod) is not None
