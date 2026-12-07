# coldopen

Make a teaser, or the opening highlight of an episode (a "cold open"), from a long talk video: a podcast, an interview,
a lecture.

coldopen is built to be driven by a **coding agent** such as Claude Code, working with the person who owns the video.
The agent reads the transcript, proposes a story, writes an edit list, and builds picture and sound from it. The owner
decides what is good. The repository holds three things:

- **an engine**: one command for each stage of the work, from reading the video to the finished file;
- **skills for the agent**: what to do at each stage, what to ask the owner, and what went wrong for us;
- **the notes of one real job**: a 96-second opening highlight and an Instagram teaser cut from a 58-minute podcast
  episode, which took a rejected first version and five soundtracks to get right.

You can also run the commands yourself, without an agent.

## What it suits

A recorded conversation or talk where the people are visible: one or two speakers, filmed by a camera that does not
move. That is the case it was made for and the only one it has been proven on. See [Limits](#limits).

## What it can do

| | |
|---|---|
| **Read the video** | Measure it, extract the sound at a standard level, list where the camera re-frames, make a contact sheet, save frames with a pixel grid for reading positions |
| **Transcribe** | Words with times and speakers, from the Soniox service, from local Whisper, or from subtitles you already have |
| **Cut precisely** | Find the silent gaps between words to 5 ms, so cuts fall in pauses and not inside a word |
| **Avoid burned-in graphics** | Find every time a banner or logo covers a spot of the picture, and keep crops clear of it |
| **Frame from one wide shot** | Find faces and show one speaker, two speakers in two panels, or the real wide shot; lay out 16:9 and 9:16 separately |
| **Improve the picture** | Learned upscaling (Real-ESRGAN), a colour grade, slow zooms |
| **Put text on screen** | Captions that appear word by word with highlighted words, a list shown one big word at a time, big numbers, title cards, a logo; right-to-left and left-to-right scripts |
| **Clean the voices** | Level each part of the conversation, remove background noise without touching the speech (DeepFilterNet), keep a whisper of room tone |
| **Read music without ears** | Tempo, bar grid, a bar-by-bar table, and a picture of the track with bar lines |
| **Cut music to the story** | Use a track on its own bar lines, pin a bar line to a cut, end a cue in one of three musical ways, hold the music a set distance under the speech |
| **Mix and master** | Limiter, loudness target, stems, a cue sheet with the music's credit line |
| **Check the result** | Explain mistakes in the edit list in plain sentences; let a speech recogniser listen to the finished mix and compare what it hears with the captions |
| **Render** | Stills for checking, fast drafts, the full video, a faster-speed version |

Every stage is a separate command and none calls another, so any stage can be skipped or replaced.

## Use it with a coding agent

This is the intended way. You need Python 3.9 or newer and a coding agent that can run commands and read files
(Claude Code, or another one that reads `AGENTS.md`).

**1. Install** (once):

```
git clone https://github.com/mohamadmoin/coldopen.git
cd coldopen
pip install -e .
coldopen setup
coldopen doctor
```

`setup` downloads three small models and a font, about 30 MB. `doctor` says what is missing. On Windows use
`py -m pip install -e .` and `py -m coldopen ...`; see
[setup and platforms](src/coldopen/agent/skills/coldopen-director/setup-and-platforms.md).

**2. Start your agent in the cloned repository and ask for what you want.** For example:

> Make an opening highlight for my podcast episode at /path/to/episode.mp4 with coldopen.

The agent finds its instructions by itself. In the repository, `AGENTS.md` tells it to create a project folder for your
video. When the video is read into that folder (`coldopen ingest`), the guide and eight skills are copied there too
(`AGENTS.md`, `CLAUDE.md`, `.claude/skills/`), so a later session started in the project folder has everything.
`coldopen agent-setup --force` refreshes them after you update coldopen.

The agent will first ask you a few questions (what the piece is for, how long, which shapes, anything that must or must
not be in, whether the sound may be sent to a transcription service). Then it works in this order and stops for you at
each point marked **you decide**:

1. reads the video and transcribes it;
2. proposes two to four concepts. **You decide** which story to tell;
3. writes the edit list and builds a fast draft without music. **You decide** whether the story, order and length work;
4. agrees on music with you, cuts it to the story. **You decide** by listening;
5. renders the final files and hands them over with the music credit line.

What to expect: the agent cannot hear the sound or watch the video in motion. It checks its work by measurements,
still frames and a speech recogniser, and tells you which moments to watch and listen to. Your eyes and ears are the
final check. Plan for a few rounds, most of them about music.

### The skills

| Skill | Covers |
|---|---|
| [coldopen-director](src/coldopen/agent/skills/coldopen-director/SKILL.md) | The whole job: order, when to ask the owner, what can be skipped, the working rules |
| [coldopen-source](src/coldopen/agent/skills/coldopen-source/SKILL.md) | Reading the video, filling the project file, burned-in graphics, transcription |
| [coldopen-story](src/coldopen/agent/skills/coldopen-story/SKILL.md) | Understanding the episode, finding the story, offering concepts |
| [coldopen-edit](src/coldopen/agent/skills/coldopen-edit/SKILL.md) | Writing the edit list, exact cut points, captions |
| [coldopen-picture](src/coldopen/agent/skills/coldopen-picture/SKILL.md) | Framing, picture quality, text on screen |
| [coldopen-voice](src/coldopen/agent/skills/coldopen-voice/SKILL.md) | Voice levels, noise reduction, the mix |
| [coldopen-music](src/coldopen/agent/skills/coldopen-music/SKILL.md) | Choosing, reading and cutting music |
| [coldopen-verify](src/coldopen/agent/skills/coldopen-verify/SKILL.md) | Checking, rendering, handing over |

They are plain Markdown and are worth reading as a guide even if you work without an agent.

## Use it by hand

```
mkdir my-teaser
cd my-teaser
coldopen ingest /path/to/episode.mp4
coldopen transcribe
```

Read `work/transcript.txt`, fill in the speakers in `project.json`, and write `edit/first.edl.json`. The
[format reference](src/coldopen/agent/skills/coldopen-edit/format-reference.md) describes every field, and
[examples/medai](examples/medai) holds the complete project file and edit lists of the job this came from (without its
video, music or logo, which are not ours to share). Then:

```
coldopen check first
coldopen stills first 16x9 1 12.5 40
coldopen sound first
coldopen video first 16x9 --draft
coldopen mux first 16x9
```

The draft is `out/first_16x9_draft.mp4`. Leave out `--draft` for the full-quality render, which goes to
`out/first_16x9.mp4`.

### Commands

| Stage | Command |
|---|---|
| Check the machine; download models | `coldopen doctor`, `coldopen setup` |
| Read the video (also puts the agent's guide into a new project) | `coldopen ingest <video>` |
| Refresh the agent's guide in a project | `coldopen agent-setup [--force]` |
| Look at the footage | `coldopen frame <times> [--grid]` |
| Transcribe | `coldopen transcribe [--provider soniox\|whisper\|import] [--file subs.srt]` |
| Read the transcript between two times | `coldopen words <from> <to>` |
| Find pauses for cut points | `coldopen pauses <from> <to>`, `coldopen silence <time>` |
| Find when a graphic covers a spot | `coldopen region-changes <x> <y> <width> <height>` |
| Check the project and edit list; see the shots' times | `coldopen check [<cut>]`, `coldopen timeline <cut>` |
| Prepare and read a music track | `coldopen music-wav <file>`, `coldopen music-map <track>`, `coldopen music-spec <track> <start> <end> <out.jpg>` |
| Build the sound | `coldopen sound <cut>` |
| Look at finished frames | `coldopen stills <cut> <shape> <times>`, `coldopen strip <cut> <shape> <time>` |
| Render and join | `coldopen video <cut> <shape> [--draft]`, `coldopen mux <cut> <shape>` |
| Have a recogniser listen to the mix | `coldopen asr-check <mix.wav> [--cut <cut>]` |
| Free disk space | `coldopen clean` |

Shapes are `16x9` (1920×1080) and `9x16` (1080×1920). `coldopen <command> --help` describes each.

### A project

```
my-teaser/
  project.json          the source video, the speakers, colours, fonts: written once
  edit/first.edl.json   one cut: shots, captions, overlays, music cues
  work/                 caches (safe to delete: coldopen clean)
  out/                  finished files, stems, cue sheet
```

Everything is built from the two JSON files. To change the result, change them and build again.

## What leaves your machine

Nothing, unless you pass `--provider soniox` to `transcribe` or `asr-check`. Those upload the sound to Soniox, say so
before they do, and delete it there afterwards. Nothing is ever uploaded by default. Local Whisper (`pip install faster-whisper`) and subtitle import keep
everything on your machine. Keys are read from the environment or from a file you name; they are never written or
printed.

## Time and disk

On a Mac with Apple Silicon, a 96-second cut renders in 8 to 15 minutes per shape with upscaling, and in a minute and a
half as a draft. Upscaling keeps a cache of about 4 GB per shape, which makes the next render about four times as fast;
`coldopen clean` deletes it and `"upscale_cache": false` in `project.json` stops it being written. On a machine without
a supported graphics card, upscaling runs on the CPU and is about twelve times slower: use drafts, or switch upscaling
off.

## Limits

- **Tested on one machine and one episode:** a Mac with Apple Silicon; a Persian-language episode with two speakers and
  a fixed camera. English text and one-speaker projects are covered by unit tests only.
- **Windows and Linux are written for but have not been run.** The setup guide lists the differences and a five-minute
  check. Please report what you find.
- **One camera file.** Sources with a separate file per camera are not supported.
- **A fixed camera.** Speakers are told apart by where they sit in the frame.
- **At most two speakers side by side**, and two output shapes.
- **The agent cannot hear or watch.** It replaces a first check, not your judgement.

## Background

- [docs/notes/know-how.md](docs/notes/know-how.md): what made the original job work, stage by stage, including the five
  soundtrack attempts and why four failed.
- [docs/plan](docs/plan): the plan of this project and the report of the first sprint.

## Licences

Code: MIT ([LICENSE](LICENSE)). Documentation, skills and examples: CC BY 4.0 ([LICENSE-docs.md](LICENSE-docs.md)).
Models, the default font and libraries have their own licences: [THIRD_PARTY.md](THIRD_PARTY.md). No music is included;
the music you use has its own licence and usually needs a credit line, which `coldopen sound` writes into the cue sheet.
