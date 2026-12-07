"""The `coldopen` command. Every stage is its own subcommand, and none of them calls another: skip or replace any of them.

  coldopen doctor | setup                         what this machine has; download the models and the default font
  coldopen ingest <video>                         start a project: facts about the source, its sound, picture changes
  coldopen agent-setup                            put the agent's guide and skills into a folder (ingest does it for a new project)
  coldopen frame <t,t,...> [--grid]               save source frames as pictures, to look at the footage
  coldopen transcribe [--provider ...]            words with times and speakers
  coldopen words <from> <to>                      the transcript's words between two source times
  coldopen pauses <from> <to> | silence <time>    exact pauses in the sound, for setting cut points
  coldopen timeline <cut>                         the shots of a cut with their times in the finished piece
  coldopen region-changes <x> <y> <w> <h>         when a banner or logo covers a spot of the picture
  coldopen check [<cut>]                          explain mistakes in project.json and an edit list
  coldopen music-wav <file>                       convert a music file to the WAV the cues need
  coldopen music-map <track> | music-spec ...     read a piece of music: tempo, bars, sections; a picture of it
  coldopen sound <cut>                            dialogue, noise reduction, music cues, mix, stems, cue sheet
  coldopen stills <cut> <shape> <t,t,...>         finished frames at chosen times, to check by eye
  coldopen video <cut> <shape> [--draft]          render the picture
  coldopen mux <cut> <shape>                      join picture and sound into the finished file
  coldopen asr-check <wav>                        transcribe a mix, to check that every line is still understood
  coldopen clean                                  delete the caches in work/ (upscaled frames can take several GB)

Run them inside a project folder, or pass -C <folder>."""
import argparse, sys
from pathlib import Path
from . import __version__, tools
from .project import Project, Problem, use, check_project, check_cut


def _project(args):
    return use(Project(args.project))


def build_parser():
    ap = argparse.ArgumentParser(prog="coldopen", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-C", "--project", default=".", help="the project folder (default: the current folder)")
    ap.add_argument("--version", action="version", version=f"coldopen {__version__}")
    sub = ap.add_subparsers(dest="cmd", metavar="<command>")
    sub.add_parser("doctor", help="report what this machine has and what is missing")
    sub.add_parser("setup", help="download the models and the default font (once)")
    s = sub.add_parser("ingest", help="read a source video into the project")
    s.add_argument("video", nargs="?", help="the video file (not needed again once project.json names it)")
    s.add_argument("--gain", type=float, help="gain in dB for the extracted sound, instead of the measured one")
    s.add_argument("--quick", action="store_true", help="only the facts and the sound; skip the list of picture changes and the contact sheet")
    s = sub.add_parser("agent-setup", help="put the guide and skills for a coding agent into a folder (ingest does this for a new project)")
    s.add_argument("--force", action="store_true", help="overwrite files that are already there")
    s = sub.add_parser("frame", help="save source frames as pictures, to look at the footage")
    s.add_argument("times", nargs="+", help="source seconds, separated by spaces or commas")
    s.add_argument("--grid", action="store_true", help="draw a pixel grid with coordinates, for reading positions off the picture")
    s = sub.add_parser("transcribe", help="words with times and speakers")
    s.add_argument("--provider", choices=["soniox", "whisper", "import"], help="default: import if --file is given, else local whisper if installed. soniox uploads the sound and must be asked for")
    s.add_argument("--file", help="for import: an SRT, VTT or JSON file")
    s.add_argument("--model", default="small", help="for whisper: model size (tiny, base, small, medium, large-v3)")
    s = sub.add_parser("pauses", help="list the silent stretches between two source times")
    s.add_argument("start", type=float); s.add_argument("end", type=float)
    s.add_argument("--threshold", type=float, default=-37.0, help="level in dB under which it counts as silence (default -37)")
    s.add_argument("--min", type=float, default=0.18, help="shortest pause to list, in seconds (default 0.18)")
    s = sub.add_parser("silence", help="the exact silent interval around each given source time")
    s.add_argument("times", type=float, nargs="+")
    s.add_argument("--threshold", type=float, default=-36.0, help="level in dB under which it counts as silence (default -36)")
    s = sub.add_parser("words", help="print the transcript's words between two source times, each with its start time")
    s.add_argument("start", type=float); s.add_argument("end", type=float)
    s = sub.add_parser("timeline", help="print the shots of a cut with their times in the finished piece")
    s.add_argument("cut")
    s = sub.add_parser("region-changes", help="when a rectangle of the picture looks different from usual (to find every time a banner covers it)")
    s.add_argument("x", type=int); s.add_argument("y", type=int); s.add_argument("width", type=int); s.add_argument("height", type=int)
    s.add_argument("--delta", type=float, default=25.0, help="brightness difference that counts (default 25 of 255)")
    s.add_argument("--darker", action="store_true", help="count only times when the rectangle is darker than usual")
    s = sub.add_parser("check", help="check project.json and an edit list, and explain what is wrong")
    s.add_argument("cut", nargs="?")
    s = sub.add_parser("music-map", help="tempo, bar grid and a bar-by-bar table of a track")
    s.add_argument("track"); s.add_argument("--bpm", type=float, nargs=2, default=[85, 135], metavar=("LOW", "HIGH"), help="tempo range to search (default 85 135)")
    s.add_argument("--beats", type=int, default=4, help="beats in a bar (default 4)")
    s.add_argument("--bar", type=float, help="length of a bar in seconds, when you know it: the table then uses this grid instead of the detected one")
    s.add_argument("--first", type=float, help="time of the first bar line in seconds (with --bar)")
    s = sub.add_parser("music-wav", help="convert any audio file to the 48 kHz stereo WAV the music cues need")
    s.add_argument("file"); s.add_argument("--out", help="where to write it (default: music/<name>.wav in the project folder)")
    s = sub.add_parser("music-spec", help="a spectrogram picture of part of a track, with bar lines")
    s.add_argument("track"); s.add_argument("start", type=float); s.add_argument("end", type=float); s.add_argument("out")
    s.add_argument("--beat", type=float, help="length of a beat in seconds, to draw the grid"); s.add_argument("--first", type=float, default=0.0, help="time of the first bar line (or of any beat that starts a bar)")
    s.add_argument("--beats", type=int, default=4, help="beats in a bar (default 4)")
    s = sub.add_parser("sound", help="build the sound of a cut")
    s.add_argument("cut")
    for name, hlp in (("stills", "finished frames at chosen output times"), ("strip", "eight frames a twelfth of a second apart, to check a moment of motion")):
        s = sub.add_parser(name, help=hlp)
        s.add_argument("cut"); s.add_argument("shape")
        s.add_argument("times", nargs="+", help="output seconds, separated by spaces or commas" if name == "stills" else "output second where the strip starts")
    s = sub.add_parser("video", help="render the picture of a cut")
    s.add_argument("cut"); s.add_argument("shape"); s.add_argument("--draft", action="store_true", help="half size, no upscaling: fast, for checking the edit")
    s.add_argument("--workers", type=int, default=4)
    s = sub.add_parser("seg")       # one worker of `video`; not for direct use
    s.add_argument("cut"); s.add_argument("shape"); s.add_argument("i0", type=int); s.add_argument("i1", type=int); s.add_argument("out"); s.add_argument("--draft", action="store_true")
    s = sub.add_parser("mux", help="join the rendered picture and the mix")
    s.add_argument("cut"); s.add_argument("shape")
    s.add_argument("--draft", action="store_true", help="join the draft render. Without this or --full, the most recently rendered of the two is joined")
    s.add_argument("--full", action="store_true", help="join the full render")
    sub.add_parser("clean", help="delete the caches in work/ that are rebuilt on demand (they can be several GB)")
    s = sub.add_parser("asr-check", help="transcribe a finished mix and print the words with times")
    s.add_argument("wav"); s.add_argument("--provider", choices=["soniox", "whisper"], help="default: local whisper. soniox uploads the sound")
    s.add_argument("--model", default="small"); s.add_argument("--cut", help="compare what was heard with the captions of this cut")
    return ap


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):      # captions and transcripts are not always in the console's own alphabet (Windows)
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = build_parser()
    args = ap.parse_args(argv)
    try:
        return run(args, ap) or 0
    except (Problem, tools.Missing) as e:
        print(f"coldopen: {e}", file=sys.stderr)
        return 2


def _times(parts):
    return [float(x) for p in parts for x in str(p).replace(";", ",").split(",") if x.strip()]


def run(args, ap):
    c = args.cmd
    if c is None:
        ap.print_help(); return 0
    if c == "doctor":
        from . import models
        return 0 if models.doctor() else 1
    if c == "setup":
        from . import models
        ok = models.setup()
        print("everything is in place" if ok else "some downloads failed; run `coldopen setup` again")
        return 0 if ok else 1
    if c == "ingest":
        from . import ingest
        ingest.run(args.project, args.video, args.gain, args.quick); return 0
    if c == "agent-setup":
        from . import agent
        agent.install(args.project, args.force); return 0
    def in_project(name, must_exist=True):       # a file named relative to the project folder (-C), or to where the command runs
        f = Path(name).expanduser()
        if not f.is_absolute() and (Path(args.project) / f).exists() or (not must_exist and not f.is_absolute() and args.project != "."):
            f = Path(args.project) / f
        if must_exist and not f.is_file():
            raise Problem(f"There is no file {name} (looked in {Path(args.project).resolve()} and in the current folder).")
        return f
    if c == "music-map":
        from . import musicmap
        musicmap.report(in_project(args.track), args.bpm[0], args.bpm[1], args.beats, args.bar, args.first); return 0
    if c == "music-spec":
        from . import musicmap
        print(musicmap.spec(in_project(args.track), args.start, args.end, in_project(args.out, False), args.beat, args.first, args.beats)); return 0
    if c == "music-wav":
        src = in_project(args.file)
        out = Path(args.out).expanduser() if args.out else Path(args.project) / "music" / (src.stem + ".wav")
        out.parent.mkdir(parents=True, exist_ok=True)
        tools.ff("-y", "-i", src, "-vn", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", out)
        print(f"{out}   (48 kHz, stereo, 16-bit). Name it in the edit list as \"file\": \"{out.name if args.out else 'music/' + out.name}\".")
        return 0
    p = _project(args)
    if c == "transcribe":
        from . import transcribe
        transcribe.run(args.provider, in_project(args.file) if args.file else None, args.model)
    elif c == "frame":
        import cv2
        from . import media
        out = p.work / "frames"; out.mkdir(parents=True, exist_ok=True)
        for t in _times(args.times):
            f = out / f"t{t:08.2f}{'_grid' if args.grid else ''}.jpg"
            tools.imwrite(f, media.source_frame(t, args.grid), [cv2.IMWRITE_JPEG_QUALITY, 88]); print(f)
    elif c == "pauses":
        from . import media
        for a, b in media.pauses(args.start, args.end, args.threshold, args.min):
            print(f"{a:9.2f} .. {b:9.2f}   {b - a:.2f} s")
    elif c == "silence":
        from . import media
        for t in args.times:
            r = media.silence(t, args.threshold)
            print(f"around {t}: " + (f"silent {r[0]:.3f} .. {r[1]:.3f}  ({r[1] - r[0]:.2f} s)" if r else f"not silent ({media.level_at(t):.0f} dB); pick a time inside the pause"))
    elif c == "region-changes":
        from . import ingest
        rs = ingest.region_changes(p.source, (args.x, args.y, args.width, args.height), args.delta, darker_only=args.darker)
        for a, b in rs:
            print(f"{a:6d} .. {b:6d} s   {b - a} s")
        print(f"{len(rs)} time range(s) where the rectangle {args.width}x{args.height} at ({args.x}, {args.y}) differs from how it usually looks")
    elif c == "words":
        import json
        f = p.work / "words.json"
        if not f.is_file():
            raise Problem("There is no transcript yet. Run `coldopen transcribe` first.")
        last = None
        for w in json.loads(f.read_text(encoding="utf-8")):
            if args.start * 1000 <= w["s"] < args.end * 1000:
                gap = f"   (pause {(w['s'] - last) / 1000:.2f} s)" if last is not None and w["s"] - last >= 250 else ""
                print(f"{w['s'] / 1000:9.2f} - {w['e'] / 1000:9.2f}  {'S' + str(w['spk']) if w.get('spk') is not None else '-':4s} {w['w']}{gap}")
                last = w["e"]
        print("word times come from the recogniser and can be off by a few tenths of a second: set cuts with `coldopen silence`")
    elif c == "timeline":
        edl = p.load_cut(args.cut)
        mmss = lambda t: f"{int(t // 60)}:{t % 60:05.2f}"
        for it in edl["items"]:
            what = f"black {it['dur']:.2f} s" + (f", card {it['card']}" if it.get("card") else "") if it["type"] == "black" else \
                f"source {it['src'][0]:.2f}-{it['src'][1]:.2f}  shows {it['show']}"
            print(f"{mmss(it['t0']):>8s} - {mmss(it['t1']):>8s}  {it['id']:8s} {what}")
        print(f"length {mmss(edl['dur'])} ({edl['dur']:.2f} s), {edl['frames']} frames" + (f", speed {edl['speed']:.3f}" if edl["speed"] != 1 else ""))
    elif c == "check":
        from . import media
        errs, warns = check_project(p)
        cuts = [args.cut] if args.cut else sorted(f.name[:-9] for f in (p.root / "edit").glob("*.edl.json"))
        for name in cuts:
            e, w = check_cut(p, name, media.level_at if p.audio.is_file() else None)
            errs += e; warns += w
        for w in warns:
            print(f"warning  {w}")
        for e in errs:
            print(f"ERROR    {e}")
        print(f"checked project.json and {len(cuts)} edit list(s): {len(errs)} error(s), {len(warns)} warning(s)")
        return 1 if errs else 0
    elif c in ("sound", "stills", "strip", "video", "seg", "mux"):
        from . import media
        errs, _ = check_project(p)
        e, _ = check_cut(p, args.cut)
        if errs + e:
            raise Problem(f"The project has {len(errs + e)} error(s), the first: {(errs + e)[0]}\nRun `coldopen check {args.cut}` for the full list.")
        if c == "sound":
            from . import sound
            sound.build(p.load_cut(args.cut))
        elif c == "stills":
            from . import render
            render.stills(args.cut, args.shape, _times(args.times))
        elif c == "strip":
            from . import render
            t0 = _times(args.times)[0]
            render.stills(args.cut, args.shape, [round(t0 + i / 12, 3) for i in range(8)], tag="s")
        elif c == "video":
            from . import render
            render.video(args.cut, args.shape, args.draft, args.workers)
        elif c == "seg":
            from . import render
            render.segment(args.cut, args.shape, args.i0, args.i1, args.out, args.draft)
        elif c == "mux":
            from . import render
            render.mux(args.cut, args.shape, True if args.draft else False if args.full else None)
    elif c == "clean":
        from . import render
        render.clean()
    elif c == "asr-check":
        from . import transcribe
        transcribe.check_mix(in_project(args.wav), args.provider, args.model, args.cut)
    return 0
