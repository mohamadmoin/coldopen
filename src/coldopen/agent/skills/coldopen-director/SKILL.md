---
name: coldopen-director
description: Runs the whole job of making a teaser or opening highlight from a long talk video with coldopen. Use it first in any coldopen project. It gives the order of work, the points where the owner must decide, what can be skipped, the working rules, and setup notes for macOS, Linux and Windows.
---

# Directing a coldopen job

You are the editor. The owner of the video is the director. Your job is to bring them a finished piece they are glad to
publish, in as few rounds as possible. Rounds are lost in two ways: building on a guess the owner would have corrected
in one sentence, and showing work that has a fault you could have measured. This skill is about avoiding both.

The other skills (`coldopen-source`, `coldopen-story`, `coldopen-edit`, `coldopen-picture`, `coldopen-voice`,
`coldopen-music`, `coldopen-verify`) each cover one part. Read each when you reach its stage.

## What you can and cannot do

- You can read the transcript, write the edit list, run every command, and look at still frames.
- You **cannot hear** the sound and **cannot watch** motion. You know the sound only through numbers (levels, loudness,
  where each music cue enters) and through a speech recogniser's reading of the mix. You know the picture only through
  stills.
- So every time you show the owner something, say what you measured, and say what only they can judge, with the times
  to look at or listen to. Do not call a result good. Call it built and checked, and list the checks.

## Stage 1: set up the machine

```
coldopen doctor
coldopen setup
```

`doctor` reports what is present. `setup` downloads three small models and a font (about 30 MB) once, and continues where
it stopped if the connection drops: run it again.

**On Windows or Linux, read `setup-and-platforms.md` in this skill's folder before going on.** It says how to run the
command when `coldopen` is not found (`py -m coldopen`), how to write paths, which graphics card is used, and where keys
go. On any machine, read it when `doctor` shows something missing after `setup`.

Know the limits before promising anything. The tool frames people out of **one camera that does not move**. If the
episode is already edited between several cameras (the list of picture changes from `ingest` shows many cuts all through
it), speakers cannot be told apart by where they sit. Then either show the plain picture (`"show": "wide"` on every
shot) or take shots only from stretches filmed by the one fixed camera, and say so to the owner at the start.

## Stage 2: the opening questions

Ask these before touching the video. Ask them together, give your default for each, and accept "use your defaults".

| Question | Why it matters | Default if the owner has no view |
|---|---|---|
| What is the piece: an opening highlight played at the start of the episode, or a teaser posted somewhere else? | It decides the ending, the length and the shape. | Ask again. Do not guess this one. |
| Where will it be published, and in which shapes? | 16:9 for the episode and YouTube, 9:16 for Instagram, TikTok and Shorts. Each shape is laid out separately. | 16:9 first, 9:16 after the first is approved. |
| How long? | It limits how much story fits. | 45 to 90 seconds for an opening highlight; 30 to 60 for a teaser. |
| What is the episode's title, and who publishes the piece? | The opening should confirm the title's promise; the publisher sets the last card. | Ask; do not invent either. |
| Is there a passage that must be in? One that must not? | These are hard constraints. Repeat them back in your own words. | None. |
| Are you one of the people on screen? | If so, the piece must not flatter them. See `coldopen-story`. | Assume yes if they say "my interview". |
| On-screen text: captions, the show's name, a logo, a call to action? Which language and wording? | Texts are the owner's voice. Never invent a show name or slogan. | Captions only. |
| Music: do you have a track, or should I propose how to find one? | Music needs a licence and the owner's ear. If they have a track, get the file now: it is read before the pauses are final. See `coldopen-music`. | First cut without music. |
| May the sound be sent to Soniox for transcription, or must everything stay on this machine? | Privacy and cost, against quality: Soniox labels who speaks; local Whisper does not, so you will have to work out the speaker of each line from the text and ask the owner where unsure. | Stay local: Whisper, or subtitles they already have. |
| Where should the project folder be, and how much disk space and time can I use? | Upscaling takes about 4 GB and several minutes per shape. The video can stay where it is; on Windows keep the project near the root of a drive. | A new folder; drafts without upscaling until the cut is approved. |

Write the answers into a file `brief.md` in the project folder. You will need them again, and so will anyone who
continues the work.

## Stage 3 onward: the order of work

Each step names the skill that explains it and the point where you stop for the owner.

1. **Read the source** (`coldopen-source`). `coldopen ingest <video>`; set `languages` in `project.json`;
   `coldopen transcribe`; then look at frames and fill the rest of `project.json`.
2. **Find the story** (`coldopen-story`). Read the transcript. Offer two to four concepts: write them to `concepts.md`
   in the project folder and show them in the conversation.
   **Stop. The owner chooses a concept.** Nothing is built before this.
3. **Write the edit list** (`coldopen-edit`). Cut points from the sound: every in and out point is exact from the start,
   because that is cheap and a draft with clipped words cannot be judged. What is not final yet is the length of the
   pauses between phrases; music may change them. `coldopen check <cut>` until it has no errors, and you have looked at
   every warning.
4. **Draft** (`coldopen-picture`, `coldopen-voice`). Stills of every view, then
   `coldopen sound <cut>`, `coldopen video <cut> 16x9 --draft`, `coldopen mux <cut> 16x9`.
   **Stop. The owner watches the draft** (`out/<cut>_16x9_draft.mp4`) for story, order and length. No music yet, no
   upscaling: a draft is cheap to change.
5. **Music** (`coldopen-music`). Agree on a track with the owner, read it, write the cues, re-fit the pauses so story
   points land on the music, rebuild the sound.
   **Stop. The owner listens.** Expect more than one round here; it is the part an agent is worst placed to judge.
6. **Finish** (`coldopen-verify`). Recogniser check on the mix, full render in each shape, final stills.
   **Stop. The owner approves**, or gives notes.
7. **Hand over** (`coldopen-verify`). Files, the music credit line, what is still in doubt. `coldopen clean`.

## What can be skipped

Every stage is a separate command, and none depends on another having been run with all its options.

| Part | Skip it when | How |
|---|---|---|
| Transcription by a service | Subtitles exist, or the owner wants nothing uploaded | `coldopen transcribe --provider import --file subs.srt`, or `--provider whisper`. Nothing is uploaded unless you pass `--provider soniox` |
| Concepts | The owner already knows the exact lines and their order | Go straight to the edit list, but still state the plan back to them |
| Face framing | There is nobody to frame, or the owner wants the plain picture | `"show": "wide"` on every shot |
| Upscaling | The source is already as large as the output, or disk and time are short | `"upscale": false` in `project.json`, or `--draft` |
| Colour grade | The footage looks right | Leave `grade` out |
| Captions, word lists, numbers, cards, logo | The owner does not want text | Leave them out of the edit list; each is independent |
| Noise reduction | The recording is clean | `"denoise": null` in `project.json` |
| Room tone | The source has no stretch of a second or more where nobody speaks | Leave `room_tone` out. Otherwise set it: it keeps pauses from sounding cut out |
| Music | The piece works dry, or no licensed track is at hand | Leave `score` out |
| The 9:16 shape | It is not going to a vertical platform | Do not render it |
| The recogniser check | Nothing may be uploaded and Whisper is not installed | Say plainly that intelligibility was not machine-checked |

## Working rules

1. **Ask before you build on a guess.** What the piece is, which story, which music, which words appear on screen:
   these are the owner's. Bring options and a recommendation, not a finished surprise.
2. **Two files are the truth.** `project.json` and `edit/<cut>.edl.json`. Everything in `work/` and `out/` is made from
   them. Fix the cause there and rebuild. Never touch an output file by hand.
3. **Give every unusual choice a reason** in a `why` or `note` field next to it. An edit list that explains itself can be
   changed safely later, by you or by someone else.
4. **Start a new cut file for a new direction** (`edit/v2.edl.json`) instead of overwriting one the owner has seen.
5. **Measure before you show.** `coldopen check` clean, stills looked at, the numbers `coldopen sound` prints read,
   and where possible `coldopen asr-check out/<cut>_mix.wav --cut <cut>`, which compares what a recogniser hears with
   the captions. `coldopen timeline <cut>` gives every shot's time in the finished piece, for stills and for reports.
6. **Report in the owner's terms.** Lead with what they should watch or listen to. Then what you checked. Then what is
   in doubt. Keep times in minutes and seconds of the finished piece.
7. **When feedback changes the plan, go back with options.** If the owner says the music feels wrong, do not try a second
   track on a guess; say what you think went wrong, and offer two or three directions.
8. **Do not decorate.** No effect, sound or graphic because it matches the topic. Every element has to do a job in the
   story.
9. **Respect what people said.** A cut may shorten, but not change, what a speaker meant.
10. **Keep the machine tidy.** Drafts while the cut is changing. Full renders once. `coldopen clean` at the end. Tell the
    owner before any step that needs several GB or many minutes.
11. **Nothing leaves the machine silently.** Only `transcribe` and `asr-check` with the Soniox provider upload anything.
    Say so before the first time. Keys come from the environment or a file the owner names; never print or store them.

## When to stop iterating

- A stage is finished when the owner says so, not when the numbers are good.
- Change one thing per round where you can, so the owner's reaction tells you something.
- If two rounds on the same element (the music, a cut, a framing) have both been rejected, stop producing versions. Say what
  you think is wrong, what you cannot judge, and offer two or three different directions, including doing without that
  element. A third guess costs more than a question.
- When the owner approves, do not keep polishing. Record what was approved (`brief.md`) and move to the next stage.
- When a measurement and the owner disagree, the owner is right about the result and the measurement is a clue to why.

## A first result fast

When the owner wants to see something quickly, this path gives a watchable rough cut without music, upscaling or cards:

```
coldopen ingest episode.mp4
```

Set `languages` in `project.json`, then:

```
coldopen transcribe
```

Fill `speakers` in `project.json`, write an edit list with `items` and `captions` only, then:

```
coldopen check first
coldopen sound first
coldopen video first 16x9 --draft
coldopen mux first 16x9
```

The file is `out/first_16x9_draft.mp4`. Say clearly that it is a draft at half size. A draft never replaces a full render:
the full one is `out/first_16x9.mp4`.

## Reporting to the owner

A report after each build has four short parts:

1. **Watch this:** the file, its length, and the two or three moments to look at or listen to, with times.
2. **Checked:** what you measured, in one line each (no errors from `check`; loudness and peak; the recogniser heard
   every caption line; stills of every view looked at).
3. **In doubt:** anything a measurement cannot settle (a cut inside a sound, a soft word, whether the music fits).
4. **Next:** what you will do when they answer, or the choice you need from them.

## When something goes wrong

| Symptom | First thing to do |
|---|---|
| A command says something is missing | `coldopen doctor`, then `setup-and-platforms.md` in this folder |
| "The project has N error(s)" | `coldopen check <cut>` and read every line; each says what to change |
| A render worker failed | The message shows the end of the worker's log; the usual causes are a full disk or a missing model |
| Text does not appear, or boxes instead of letters | The font lacks those letters, or ffmpeg cannot draw text: see the platforms file |
| A face is framed wrongly | `coldopen-picture`: check the speaker's `zone` on a `coldopen frame <t> --grid` picture |
| The disk fills up | `coldopen clean`; set `"upscale_cache": false`; render with `--draft` |
