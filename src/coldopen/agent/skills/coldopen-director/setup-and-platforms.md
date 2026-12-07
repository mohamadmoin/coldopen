# Setup, and what differs between macOS, Linux and Windows

coldopen has been run and checked on one kind of machine so far: a Mac with Apple Silicon. It is written to work on
Linux and Windows too, and the parts most likely to differ were written with them in mind (paths, text drawing, console
and file encodings, graphics cards), but **nobody has yet run it on Linux or Windows**. Expect small problems there,
read the error, and use the notes below. `coldopen doctor` is always the first step.

## What it needs

| Need | Check | Notes |
|---|---|---|
| Python 3.9 or newer | `python --version` | On Windows the launcher is usually `py`; on macOS and Linux `python3` |
| The package | `coldopen --version` | Installed with `pip install -e .` inside the cloned repository, or `pip install git+https://github.com/mohamadmoin/coldopen.git` |
| ffmpeg with libass | `coldopen doctor` shows `ffmpeg ok` | libass is what draws text. The `imageio-ffmpeg` package, installed with coldopen, brings an ffmpeg of its own |
| Three models and a font | `coldopen setup`, then `coldopen doctor` | About 30 MB, downloaded once, checked against known checksums |
| Disk | | About 1 GB for a draft project; about 4 GB more per shape when upscaling with its cache on |

If the `coldopen` command is not found after installing, the scripts folder of Python is not on the PATH. Either add it,
or run the same thing as a module: `python -m coldopen ...` (`py -m coldopen ...` on Windows). Everything in the skills
that says `coldopen ...` works the same way as `python -m coldopen ...`.

## Installing

macOS and Linux:

```
git clone https://github.com/mohamadmoin/coldopen.git
cd coldopen
python3 -m pip install -e .
coldopen setup
coldopen doctor
```

Windows (PowerShell):

```
git clone https://github.com/mohamadmoin/coldopen.git
cd coldopen
py -m pip install -e .
py -m coldopen setup
py -m coldopen doctor
```

A virtual environment keeps it apart from other Python work: `python3 -m venv .venv` then `source .venv/bin/activate`
(macOS, Linux), or `py -m venv .venv` then `.venv\Scripts\Activate.ps1` (Windows).

## Local transcription

Whisper is optional and runs on this machine: `pip install faster-whisper` (Windows: `py -m pip install faster-whisper`).
It downloads its model on first use (the default, `small`, is about 500 MB) and can take as long as the recording itself
on a CPU. It does not label speakers.

## If a download or a long step is interrupted

`coldopen setup` continues where it stopped: run it again. A transcription that was interrupted is simply run again;
the previous transcript, if there was one, is kept as `work/words.json.previous`. `coldopen ingest` on an hour of video
takes a few minutes.

## ffmpeg

coldopen looks for ffmpeg in this order and uses the first one that can draw text:

1. the path in the environment variable `COLDOPEN_FFMPEG`;
2. `ffmpeg` on the PATH;
3. the one inside the `imageio-ffmpeg` package.

If `doctor` says no usable ffmpeg was found, install a full build and try again:

- macOS: `brew install ffmpeg`
- Linux: the distribution's `ffmpeg` package (Debian and Ubuntu: `sudo apt install ffmpeg`)
- Windows: `winget install Gyan.FFmpeg`, then open a new terminal

It needs ffmpeg 5.1 or newer.

## Graphics cards and speed

Upscaling is the only heavy step. `coldopen doctor` prints which processor it will use.

| Machine | What runs upscaling | To enable |
|---|---|---|
| Mac with Apple Silicon | The Apple GPU (CoreML) | Nothing; it is automatic. About 0.15 s per region |
| Windows with any recent GPU | DirectML | `py -m pip uninstall onnxruntime` then `py -m pip install onnxruntime-directml` |
| Windows or Linux with an NVIDIA card | CUDA | `pip uninstall onnxruntime` then `pip install onnxruntime-gpu` (needs matching CUDA libraries) |
| Anything else | The CPU | Nothing. It works, about 12 times slower: roughly 1.7 s per region |

On the CPU a full upscaled render of 90 seconds can take over an hour. Until a GPU path works, set `"upscale": false` in
`project.json` (plain enlargement, much faster), or render with `--draft`. Tell the owner which one was used.

`COLDOPEN_PROVIDER` forces a choice: `cpu`, `coreml`, `cuda` or `directml`. Use `cpu` to rule out a graphics driver when
a render fails.

Noise reduction and face finding always run on the CPU and are fast enough everywhere.

## Where things are kept

- Models and font: `~/.cache/coldopen` on macOS and Linux, `%LOCALAPPDATA%\coldopen` on Windows. Set `COLDOPEN_CACHE` to
  move it.
- A project's caches: its `work/` folder. Safe to delete at any time with `coldopen clean`.

## Keys

Only the Soniox transcription provider needs a key. coldopen reads `SONIOX_API_KEY` from the environment, or from an env
file whose path is in `COLDOPEN_ENV_FILE` (a line `SONIOX_API_KEY=...`). It never prints or stores the key.

- macOS, Linux: `export SONIOX_API_KEY=...` in the terminal that runs coldopen
- Windows PowerShell: `$env:SONIOX_API_KEY = "..."`
- Any system, and the reliable way when an agent runs the commands (a variable set in the owner's own terminal does not
  reach the agent's): a text file with the line `SONIOX_API_KEY=...`, at `.config/coldopen/env` under the user's home
  folder (`%USERPROFILE%\.config\coldopen\env` on Windows), or anywhere with `COLDOPEN_ENV_FILE` set to its path.

As an agent: never ask the owner to paste a key into the conversation. Ask them to set it in their terminal or to name
an env file, and check only that `coldopen doctor` reports the key as found.

## Windows: things to know

These are the differences the code was written around. If one of them still bites, the workaround is given.

| Topic | What to know | If it fails |
|---|---|---|
| Running commands | Use `py -m coldopen ...` if `coldopen` is not recognised. Use PowerShell or Windows Terminal | |
| Paths | Always put a Windows path in double quotes, with or without spaces: `py -m coldopen ingest "D:\videos\episode 12.mp4"`. Some shells (Git Bash) eat unquoted backslashes. Forward slashes work too: `"D:/videos/episode 12.mp4"` | |
| Lists of times | `frame` and `stills` take times separated by spaces or commas. In PowerShell write them with spaces (`frame 48 50 300`) or quote the comma list (`"48,50,300"`) | |
| Where the project lives | The video can stay where it is. Put the project folder near the root of a drive, and name files to commands relative to it | |
| Non-English letters in paths | Supported for the video, the project folder and all files coldopen writes | If a model fails to load and your user folder has non-English letters, set `COLDOPEN_CACHE` to a plain path such as `C:\coldopen-cache` and run `setup` again |
| Apostrophes in paths | A font folder whose path contains `'` cannot be passed to ffmpeg | Move the project or the font folder to a path without one |
| The console | Captions and transcripts in other alphabets print as UTF-8. Old consoles may show `?` for some letters; the files are still correct | Use Windows Terminal, or read the files instead of the console |
| Line of the video in `project.json` | Backslashes in JSON must be doubled (`"D:\\videos\\ep.mp4"`), or use forward slashes (`"D:/videos/ep.mp4"`), which work on Windows | Let `coldopen ingest` write it |
| Long paths | Keep the project near the root of a drive (for example `D:\teasers\ep12`) to stay under the 260-character limit | |
| Antivirus | Real-time scanning can slow a render that writes thousands of cache files | Exclude the project's `work` folder, or set `"upscale_cache": false` |
| Parallel rendering | `coldopen video` starts four worker processes | If workers fail to start, use `--workers 1` |

## Linux: things to know

- Install fonts are not needed: the default font is downloaded by `setup`.
- On a server without a display everything works; no window is ever opened.
- `opencv-python` needs the system library `libGL` on some minimal images: install `libgl1`, or install
  `opencv-python-headless` instead of `opencv-python`.

## A check that everything works

After `doctor` is clean, this exercises ingest, text, sound and render on the owner's own video in a few minutes, without
upscaling. Make a folder, then:

```
coldopen ingest path/to/video.mp4
```

Write `edit/smoke.edl.json` with one ten-second shot and one caption (take any ten seconds):

```json
{
  "format": 1,
  "items": [{"id": "a", "src": [60.0, 70.0], "show": "wide"}],
  "captions": [{"s": 61.0, "e": 64.0, "text": "a test caption"}]
}
```

```
coldopen check smoke
coldopen stills smoke 16x9 2.0
coldopen sound smoke
coldopen video smoke 16x9 --draft
coldopen mux smoke 16x9
```

Open `work/smoke/stills_16x9/` and look at the still: the picture is there and the caption is drawn in real letters.
`out/smoke_16x9_draft.mp4` should play with sound. If the caption is missing or shows empty boxes, ffmpeg cannot draw text or
the font lacks those letters (set `brand.fonts` in `project.json`). If any step fails on Windows or Linux, the error
message and the output of `coldopen doctor` are what to report at
https://github.com/mohamadmoin/coldopen/issues.
