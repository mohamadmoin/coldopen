"""The `coldopen` command. Every stage is its own subcommand, and none of them calls another: skip or replace any of them.

  coldopen doctor | setup                         what this machine has; download the models and the default font
  coldopen ingest <video>                         start a project: facts about the source, its sound, picture changes
  coldopen transcribe [--provider ...]            words with times and speakers
  coldopen pauses <from> <to> | silence <time>    exact pauses in the sound, for setting cut points
  coldopen region-changes <x> <y> <w> <h>         when a banner or logo covers a spot of the picture
  coldopen check [<cut>]                          explain mistakes in project.json and an edit list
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


def main(argv=None):
    ap = argparse.ArgumentParser(prog="coldopen", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("-C", "--project", default=".", help="the project folder (default: the current folder)")
    ap.add_argument("--version", action="version", version=f"coldopen {__version__}")
    sub = ap.add_subparsers(dest="cmd", metavar="<command>")
    sub.add_parser("doctor", help="report what this machine has and what is missing")
    sub.add_parser("setup", help="download the models and the default font (once)")
    s = sub.add_parser("ingest", help="read a source video into the project")
    s.add_argument("video", nargs="?", help="the video file (not needed again once project.json names it)")
    s.add_argument("--gain", type=float, help="gain in dB for the extracted sound, instead of the measured one")
    s.add_argument("--quick", action="store_true", help="only the facts and the sound; skip picture changes, graphics and the contact sheet")
    s = sub.add_parser("transcribe", help="words with times and speakers")
    s.add_argument("--provider", choices=["soniox", "whisper", "import"], help="default: import if --file is given, else soniox if a key is set, else whisper")
    s.add_argument("--file", help="for import: an SRT, VTT or JSON file")
    s.add_argument("--model", default="small", help="for whisper: model size (tiny, base, small, medium, large-v3)")
    s = sub.add_parser("pauses", help="list the silent stretches between two source times")
    s.add_argument("start", type=float); s.add_argument("end", type=float)
    s.add_argument("--threshold", type=float, default=-37.0, help="level in dB under which it counts as silence (default -37)")
    s.add_argument("--min", type=float, default=0.18, help="shortest pause to list, in seconds (default 0.18)")
    s = sub.add_parser("silence", help="the exact silent interval around each given source time")
    s.add_argument("times", type=float, nargs="+")
    s = sub.add_parser("region-changes", help="when a rectangle of the picture looks different from usual (to find every time a banner covers it)")
    s.add_argument("x", type=int); s.add_argument("y", type=int); s.add_argument("width", type=int); s.add_argument("height", type=int)
    s.add_argument("--delta", type=float, default=25.0, help="brightness difference that counts (default 25 of 255)")
    s.add_argument("--darker", action="store_true", help="count only times when the rectangle is darker than usual")
    s = sub.add_parser("check", help="check project.json and an edit list, and explain what is wrong")
    s.add_argument("cut", nargs="?")
    s = sub.add_parser("music-map", help="tempo, bar grid and a bar-by-bar table of a track")
    s.add_argument("track"); s.add_argument("--bpm", type=float, nargs=2, default=[85, 135], metavar=("LOW", "HIGH"), help="tempo range to search (default 85 135)")
    s.add_argument("--beats", type=int, default=4, help="beats in a bar (default 4)")
    s = sub.add_parser("music-spec", help="a spectrogram picture of part of a track, with bar lines")
    s.add_argument("track"); s.add_argument("start", type=float); s.add_argument("end", type=float); s.add_argument("out")
    s.add_argument("--beat", type=float, help="length of a beat in seconds, to draw the grid"); s.add_argument("--first", type=float, default=0.0, help="time of the first beat")
    s.add_argument("--beats", type=int, default=4, help="beats in a bar (default 4)")
    s = sub.add_parser("sound", help="build the sound of a cut")
    s.add_argument("cut")
    for name, hlp in (("stills", "finished frames at chosen output times"), ("strip", "eight frames a twelfth of a second apart, to check a moment of motion")):
        s = sub.add_parser(name, help=hlp)
        s.add_argument("cut"); s.add_argument("shape"); s.add_argument("times", help="output seconds, separated by commas" if name == "stills" else "output second where the strip starts")
    s = sub.add_parser("video", help="render the picture of a cut")
    s.add_argument("cut"); s.add_argument("shape"); s.add_argument("--draft", action="store_true", help="half size, no upscaling: fast, for checking the edit")
    s.add_argument("--workers", type=int, default=4)
    s = sub.add_parser("seg")       # one worker of `video`; not for direct use
    s.add_argument("cut"); s.add_argument("shape"); s.add_argument("i0", type=int); s.add_argument("i1", type=int); s.add_argument("out"); s.add_argument("--draft", action="store_true")
    s = sub.add_parser("mux", help="join the rendered picture and the mix")
    s.add_argument("cut"); s.add_argument("shape")
    sub.add_parser("clean", help="delete the caches in work/ that are rebuilt on demand (they can be several GB)")
    s = sub.add_parser("asr-check", help="transcribe a finished mix and print the words with times")
    s.add_argument("wav"); s.add_argument("--provider", choices=["soniox", "whisper"]); s.add_argument("--model", default="small")
    args = ap.parse_args(argv)
    try:
        return run(args, ap) or 0
    except (Problem, tools.Missing) as e:
        print(f"coldopen: {e}", file=sys.stderr)
        return 2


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
    if c == "music-map":
        from . import musicmap
        musicmap.report(args.track, args.bpm[0], args.bpm[1], args.beats); return 0
    if c == "music-spec":
        from . import musicmap
        print(musicmap.spec(args.track, args.start, args.end, args.out, args.beat, args.first, args.beats)); return 0
    p = _project(args)
    if c == "transcribe":
        from . import transcribe
        transcribe.run(args.provider, args.file, args.model)
    elif c == "pauses":
        from . import media
        for a, b in media.pauses(args.start, args.end, args.threshold, args.min):
            print(f"{a:9.2f} .. {b:9.2f}   {b - a:.2f} s")
    elif c == "silence":
        from . import media
        for t in args.times:
            r = media.silence(t)
            print(f"around {t}: " + (f"silent {r[0]:.3f} .. {r[1]:.3f}  ({r[1] - r[0]:.2f} s)" if r else f"not silent ({media.level_at(t):.0f} dB); pick a time inside the pause"))
    elif c == "region-changes":
        from . import ingest
        rs = ingest.region_changes(p.source, (args.x, args.y, args.width, args.height), args.delta, darker_only=args.darker)
        for a, b in rs:
            print(f"{a:6d} .. {b:6d} s   {b - a} s")
        print(f"{len(rs)} time range(s) where the rectangle {args.width}x{args.height} at ({args.x}, {args.y}) differs from how it usually looks")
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
            render.stills(args.cut, args.shape, [float(x) for x in args.times.split(",")])
        elif c == "strip":
            from . import render
            t0 = float(args.times)
            render.stills(args.cut, args.shape, [round(t0 + i / 12, 3) for i in range(8)], tag="s")
        elif c == "video":
            from . import render
            render.video(args.cut, args.shape, args.draft, args.workers)
        elif c == "seg":
            from . import render
            render.segment(args.cut, args.shape, args.i0, args.i1, args.out, args.draft)
        elif c == "mux":
            from . import render
            render.mux(args.cut, args.shape)
    elif c == "clean":
        from . import render
        render.clean()
    elif c == "asr-check":
        from . import transcribe
        transcribe.check_mix(Path(args.wav), args.provider, args.model)
    return 0
