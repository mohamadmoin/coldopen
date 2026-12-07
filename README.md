# coldopen

Make a teaser, or the opening highlight of an episode (a "cold open"), from a long talk video: a podcast, an interview,
a lecture. It is built to be driven by a coding agent such as Claude Code working with the person who owns the video:
the agent reads the transcript, proposes a story, writes an edit list, and builds picture and sound from it; the owner
decides what is good.

It came out of one real job, a 96-second opening highlight and an Instagram teaser cut from a 58-minute podcast episode,
which took a rejected first version and five soundtracks to get right. What was learned on the way is kept in
[docs/notes/know-how.md](docs/notes/know-how.md).

## Status

Early. Version 0.0.1 is the engine extracted from that job. It rebuilds that job's picture and sound exactly, and has
been run on one Mac (Apple Silicon) with one episode (Persian, two speakers, one fixed camera). Other machines, other
languages and other kinds of footage are written for but not yet tested. The step-by-step playbook and the agent
skills are the next pieces of work; see the plan in [docs/plan](docs/plan).

## What it does

Every stage is its own command. None of them calls another, so you can skip or replace any stage.

| Stage | Command | What you get |
|---|---|---|
| Check the machine | `coldopen doctor`, `coldopen setup` | A report of what is missing; the models and the default font, downloaded once and checked |
| Read the video | `coldopen ingest video.mp4` | `project.json` with the facts; the sound as a 48 kHz track; where the picture changes; a contact sheet |
| Transcribe | `coldopen transcribe` | Words with times and speakers, from Soniox, local Whisper, or subtitles you already have |
| Find exact cut points | `coldopen pauses`, `coldopen silence` | The silent stretches between words, to 5 ms |
| Find burned-in graphics | `coldopen region-changes x y w h` | Every time a banner or logo covers a spot of the picture |
| Check the edit | `coldopen check` | Mistakes in the project file and edit list, explained in plain words |
| Read the music | `coldopen music-map`, `coldopen music-spec` | Tempo, bar grid, a bar-by-bar table, a picture of the track with bar lines |
| Build the sound | `coldopen sound <cut>` | Levelled and cleaned dialogue, music cut on its own bar lines, mix, stems, cue sheet with the credit line |
| Look before rendering | `coldopen stills <cut> <shape> <times>` | Finished frames at chosen moments |
| Render | `coldopen video <cut> <shape>`, `coldopen mux <cut> <shape>` | The finished file in 16:9 or 9:16 |
| Check the result | `coldopen asr-check <mix.wav>` | The words a recogniser hears in the mix, to confirm every line is still understood |
| Free disk space | `coldopen clean` | The caches in `work/` deleted; upscaled frames alone take about 4 GB per shape for a 90-second cut |

The picture is framed from a single wide shot: faces are found, and each shot shows one speaker, two speakers in two
panels, or the real wide shot. Text (captions with highlighted words, a word list, big numbers, title cards) is laid out
right to left or left to right. The source can be enlarged with a learned upscaler.

## Install

Python 3.9 or newer.

```
git clone https://github.com/mohamadmoin/coldopen.git
cd coldopen
pip install -e .
coldopen setup      # downloads three models and a font, about 30 MB, to ~/.cache/coldopen
coldopen doctor
```

Local transcription with Whisper is optional: `pip install -e '.[whisper]'`.

## A project

Your work lives in a folder of its own, outside this repository:

```
my-teaser/
  project.json          the source video, the speakers, colours, fonts: written once
  edit/first.edl.json   one cut: shots, captions, overlays, music cues
  work/                 caches (safe to delete)
  out/                  finished files
```

Start one:

```
mkdir my-teaser && cd my-teaser
coldopen ingest /path/to/episode.mp4
coldopen transcribe
```

Then write `edit/<name>.edl.json`. The format is described in
[docs/reference/edit-list.md](docs/reference/edit-list.md), and [examples/medai](examples/medai) holds the complete
project file and edit lists of the job this came from (without its video, music or logo, which are not ours to share).

```
coldopen check first
coldopen stills first 16x9 1.0,12.5,40
coldopen sound first
coldopen video first 16x9
coldopen mux first 16x9
```

## What an agent cannot do

An agent cannot hear the mix or watch motion. Each stage therefore prints numbers (levels, loudness, where each music
cue enters, how far the music sits under the speech) and can produce stills, and `asr-check` tells whether a
recogniser still understands every line. That replaces a first listen, not the owner's judgement: the owner still has
to watch and listen.

## What leaves your machine

Nothing, unless you choose the Soniox provider for `transcribe` or `asr-check`. Those two commands upload the sound to
Soniox, say so before they do, and delete it there afterwards. Keys are read from the environment or from a file you
name; they are never written or printed.

Before you push your own fork, run `python3 scripts/leak_check.py`. It searches every file and the whole history for
keys, private paths and media, and can be installed as a pre-push check with `--install`.

## Licences

Code: MIT ([LICENSE](LICENSE)). Documentation, skills and examples: CC BY 4.0 ([LICENSE-docs.md](LICENSE-docs.md)).
Models, the default font and libraries have their own licences: [THIRD_PARTY.md](THIRD_PARTY.md). No music is included;
the music you use has its own licence and usually needs a credit line, which `coldopen sound` writes into the cue sheet.
