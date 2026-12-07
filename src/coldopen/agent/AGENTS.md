# Making a teaser in this folder

This folder is a **coldopen project**. The job here is to make a teaser, or the opening highlight of an episode, from a
long talk video (a podcast, an interview, a lecture), together with the person who owns the video ("the owner").
You, the coding agent, are the editor. The owner is the director: they decide what is good.

`coldopen` is a command-line tool. Run `coldopen --help` for the list of commands; each stage of the work is one command.
If `coldopen` is not found (common on Windows), use `py -m coldopen` or `python -m coldopen` in its place everywhere.

## Read this first

1. **Start with the skill `coldopen-director`** (`.claude/skills/coldopen-director/SKILL.md`). It gives the order of work,
   the points where you must stop and ask the owner, and the rules below in full.
2. The other skills cover one part of the work each. Read the one for the stage you are in, when you get there:

| Skill | Covers |
|---|---|
| `coldopen-director` | The whole job: setup, order, when to ask the owner, what can be skipped, Windows/Linux/macOS notes |
| `coldopen-source` | Reading the video, looking at the footage, filling `project.json`, burned-in graphics, transcription |
| `coldopen-story` | Understanding the episode, finding the story, offering concepts to the owner |
| `coldopen-edit` | Writing the edit list, exact cut points, captions, the format reference |
| `coldopen-picture` | Framing, picture quality, text on screen, checking stills |
| `coldopen-voice` | Voice levels, noise reduction, room tone, the mix |
| `coldopen-music` | Choosing, reading and cutting music; fitting speech to bars |
| `coldopen-verify` | Checking the result, rendering, versions, handing over |

If your agent does not load skills by itself, open these files directly: they are plain Markdown.

## The rules, in short

- **The owner decides taste.** Offer options with a recommendation, then wait. Never build a full version on a guess about
  what the piece is, which story to tell, or which music to use.
- **Two files are the truth:** `project.json` and `edit/<cut>.edl.json`. Change those and rebuild. Never edit anything in
  `out/` or `work/` by hand.
- **You cannot hear or watch.** Check sound by the numbers the commands print and by `coldopen asr-check`; check picture on
  still frames. Then tell the owner exactly what they must judge by ear and eye, with times.
- **Say what you did not check.** A result is "built", not "good", until the owner has watched it.
- **Write down why.** Every unusual value in the edit list gets a `why` or a `note`.
- **Nothing leaves this machine** unless the owner chose Soniox and you pass `--provider soniox`; say so before the first
  upload.
- **Music has a licence.** Record the title, author and the credit line it requires, and hand the credit line to the owner.
- **Mind the disk.** Rendering with upscaling keeps about 4 GB of cache per shape. Run `coldopen clean` when done.

## The order of work

1. `coldopen doctor`, and `coldopen setup` if something is missing.
2. Ask the owner the opening questions (what the piece is, length, shapes, passages that must or must not be in).
3. `coldopen ingest <video>`; set `languages` in `project.json`; `coldopen transcribe`; fill the rest of `project.json`.
4. Read the transcript, propose two to four concepts, wait for the owner's choice.
5. Write the edit list; set cut points from the sound; `coldopen check`.
6. Draft: `coldopen sound <cut>`, `coldopen video <cut> 16x9 --draft`, `coldopen mux <cut> 16x9`. Show the owner
   `out/<cut>_16x9_draft.mp4`.
7. Music: choose with the owner, read it, cue it. Build, check, show the owner.
8. Final render in each shape, final checks, hand over with the credit line.
