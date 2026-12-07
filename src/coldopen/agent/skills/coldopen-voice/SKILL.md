---
name: coldopen-voice
description: Explains what `coldopen sound` does to the voices and the final mix (levelling, noise reduction, room tone, limiter, loudness), which settings matter, and how to read the numbers it prints. Use when building or judging the sound of a cut, when voices are noisy, uneven or sound processed, or when the owner asks for a before/after.
---

# The voices and the mix

## Purpose

`coldopen sound <cut>` builds everything the audience hears: the dialogue, the music and the finished mix. This skill
covers the dialogue and the mix. Music (choosing a track, cues, levels against speech) is in `coldopen-music`.

You cannot hear. Every statement you make about the sound must rest on a number the tool printed, on a recogniser's
transcript, or on the owner's ears. Say which one each time.

The aim for the voices is modest: every line at the same level, less background noise, no clicks at cuts, no change to
the speech itself. A voice that sounds processed is a worse fault than a little noise.

## When to skip

- There is no edit list yet. Go to `coldopen-story` and `coldopen-edit` first.
- Only the picture changed (`show`, `zoom`, captions, overlays, card texts, `look`). The mix is still valid. Rebuild the
  sound only after a change to the items' `src`, `black`, order, `speed`, `beat`, `fadein`, `mute_tail`, `gain_db`,
  `audio`, to `score` or `clarity`, or to `denoise`, `room_tone` or `loudness` in `project.json`.
- The owner will mix the sound with their own tools. Still run `sound` once and hand over the stems.

## Before you start

- `coldopen check <cut>` reports no errors. `sound` refuses to run while there are errors. A warning that a cut
  "falls inside a sound" is about cut points: see `coldopen-edit`.
- The source's sound was extracted by `coldopen ingest` (see `coldopen-source`). Ingest brings it to a standard level,
  so the dB thresholds below mean the same in every project.
- The noise-reduction model was downloaded by `coldopen setup`. `coldopen doctor` says whether it is there.
- All settings live in `project.json` and `edit/<cut>.edl.json`. Their full list is in `format-reference.md` in the
  `coldopen-edit` skill. Never edit a file in `out/`: change the setting and build again.

## What `sound` does, in order

1. **Pieces.** Shots whose source ranges touch form one continuous piece of sound. Every other join is a sound cut.
2. **Levels.** For each `beat`, the tool measures the speech (only where someone is speaking, above -38 dB) and sets one
   gain so that it sits at -21 dB. The gain is limited to about 7 dB up or down. Shots with no `beat` form one group.
3. **Edges.** A piece that starts in a pause fades in over 45 ms, otherwise over 15 ms. A piece that ends in a pause
   fades out over 100 ms, otherwise over 30 ms. `fadein` replaces the fade-in. `mute_tail` silences the end.
4. **Speed.** With `speed` above 1 the speech is shortened without a change of pitch.
5. **Noise reduction.** A speech-enhancement model (DeepFilterNet3) cleans each piece. It is run from 1.5 s before the
   piece so that it has settled before the first word. The share `denoise.keep` of the untouched sound is mixed back.
6. **Tidy.** Rumble below 70 Hz is removed. The cleaned speech is brought back to the level it had before cleaning.
7. **Push-down.** What is left between words is lowered a little more, slowly: nothing above -47 dB is touched, the
   most is 8 dB at -55 dB and below, and never within 40 ms before or 140 ms after a louder sound.
8. **Room tone.** The `room_tone` range of the source is looped at -58 dB under everything, so pauses never fall to
   digital silence. Over black items it is switched off: there, silence is complete.
9. **Music.** The cues of `score` are added (see `coldopen-music`). The last half second of music always fades out, so
   nothing hangs over the end of the file.
10. **Master.** The mix goes through a look-ahead limiter that aims at about -1.5 dBFS. The gain into it is adjusted,
    up to four times, until the measured loudness is within 0.2 of the `loudness` target (the pass mark for the result
    is 0.3 LU).

Steps 2 to 5 are applied piece by piece, and the model always hears the untouched source. Steps 6 and 7 also run when
noise reduction is switched off.

It writes:

| File | What it is |
|---|---|
| `out/<cut>_mix.wav` | The finished mix. `coldopen mux` joins it to the picture (see `coldopen-verify`). |
| `out/<cut>_stems/dialogue.wav` | The voices alone, after all of the steps above. |
| `out/<cut>_stems/music.wav` | The music alone, at its final level. |
| `out/<cut>_stems/room.wav` | The room tone alone. |
| `out/<cut>_cue_sheet.md`, `.json` | What the music does and when (only when there is a `score`). |

The stems are at the same gain as the mix, before the limiter. They exist so that a person with ears can rebalance in
minutes, and so that you can test the voices without the music.

## Steps

1. Find a room tone range, once per project (`coldopen-source` does this; check that it is there). Set `room_tone`
   whenever the source has a stretch of a second or more where nobody speaks; leave it out only when there is none.
   List long pauses in a part of the source where the speakers sit quietly:

   ```
   coldopen pauses 1400 1500 --min 1.5
   ```

   Pick a pause with no breath, laugh, click or movement that you know of. Get its exact edges:

   ```
   coldopen silence 1434.0
   ```

   Take the range about 0.2 s inside the pause at each end and write it into `project.json`:

   ```json
   "room_tone": [1432.6, 1435.4]
   ```

   It must be at least 1 s long. About 3 s worked on one job. You cannot hear what is in the pause, so tell the owner
   which seconds you chose.

2. Give every shot a `beat` (see "Options" below for how to group).

3. Check, then build:

   ```
   coldopen check teaser
   coldopen sound teaser
   ```

4. Read the lines it prints (next section). Copy them into your report to the owner.

5. Run the recogniser on the mix. With `--cut` it compares what it heard with the captions and prints each caption
   that was not fully heard; read spoken lines that have no caption against the script yourself. It runs on local
   Whisper unless you ask for another provider. The method is in `coldopen-verify`; the command is:

   ```
   coldopen asr-check out/teaser_mix.wav --cut teaser
   ```

   When a word is wrong in the mix, run it on `out/teaser_stems/dialogue.wav` too. Wrong there as well: the cause is the
   source or the cut, not the music. Right there but wrong in the mix: the music covers it (see `coldopen-music`).

6. Ask the owner to listen, with the questions at the end of this skill.

## Reading what `sound` prints

```
noise between words: -51.2 dB -> -62.9 dB cleaned -> -65.4 dB final; speech level -21.4 -> -21.4 dB
  cue open    enters   6.11  bar lines 6.11..15.71  ends (ring)  15.71  music below speech: 20.3 dB under talk, None dB in the clear
master -14.0 LUFS, peak -1.4 dBFS, 92.40 s -> out/teaser_mix.wav; stems in out/teaser_stems
```

(The two paths are printed in full.)

| Number | What it measures | Healthy |
|---|---|---|
| noise between words, first | The untouched dialogue, in 20 ms frames between -75 and -42 dB. | A fact about the source. On one job the owner heard -51 dB as strong noise. |
| noise between words, cleaned | The same frames after noise reduction. | 10 dB or more below the first. |
| noise between words, final | The same frames after the push-down. | 2 to 3 dB below "cleaned". |
| speech level, before and after | Mean level of the frames where someone talks (above -30 dB). | Near -21 dB, and within 0.5 dB of each other. It is matched on purpose, so a larger difference means something is wrong, not that the cleaner changed the speech. |
| master LUFS | Loudness of the finished mix. | Within 0.3 LU of the `loudness` target. |
| master peak | Highest peak of the finished mix. | At or under -1.0 dBFS (the limiter aims at about -1.5). Above -1.0 is a fault: report it. |

Values from one job with `keep` 0.03: about -51 dB untouched, -63 dB cleaned, -65.5 dB final; speech -21.5 dB before and
after; master -14.0 LUFS with a peak of -1.4 dBFS. With `keep` 0.12 the cleaned figure was about -61 dB, and with 0.06
about -63 dB on that material.

Three things to know about these numbers:

- The two speech levels are equal by design, because step 6 re-matches them. Equal values show that the levelling
  worked. They do not prove that the words are intact. The recogniser does that.
- A speech level far from -21 dB means a beat hit the 7 dB limit: the source is very quiet or very loud there. Check
  the beat grouping, then see `coldopen-source` about the gain used at ingest.
- `nan` in place of a number means no frame fell into that range. The line then tells you nothing.

Other lines: `noise reduction: skipped (denoise is off in project.json)`, `room tone: none (no room_tone range in
project.json)` and `music: none (no score in the edit list)` each name a step that did not run. The `cue` lines are
explained in `coldopen-music`.

## Options and how to choose

| Setting | Where | Default | How to choose |
|---|---|---|---|
| `denoise.keep` | `project.json` | `0.03` | The share of untouched sound mixed back. More keeps more of the room and sounds less processed, and leaves more noise. Start at 0.03. If the owner says the voices sound thin, watery or cut out of their room, try 0.06, then 0.12. Do not use 0: the room vanishes. |
| `denoise` = `null` | `project.json` | on | Switches noise reduction off. Use it for a clean studio recording, or when the owner prefers the untouched voices. |
| `room_tone` | `project.json` | none | `[start, end]` in source seconds. Set it whenever the source has a stretch of a second or more where nobody speaks; leave it out only when there is none. Its level is fixed at -58 dB. |
| `loudness` | `project.json` | `-14.0` | Target in LUFS. -14 suits video platforms. For an opening highlight that is joined to the front of the episode, set it to the episode's loudness if the owner knows it, because a jump in loudness at the join is audible; otherwise keep the default. |
| `beat` | item | one group | Shots with the same label are levelled together. See below. |
| `gain_db` | item | 0 | Lifts or lowers one piece by hand, on top of its beat's gain. For a single soft word or line. 3 dB brought a soft cut-in word back on one job. Above about 4 dB, question the beat grouping instead. |
| `fadein` | item | 0.045 or 0.015 | Fade-in in seconds for a cut that must start inside a sound. 0.014 worked on one job. Where to put such a cut is in `coldopen-edit`. |
| `mute_tail` | item | 0 | Silences the last so many source seconds of the piece while the picture stays. For another person's word that starts over the end. See `coldopen-edit`. |
| `speed` | edit list | 1.0 | Speech and picture run faster; pitch and music do not change. See `coldopen-music` for choosing the value. |

**Grouping shots into beats.** A beat is one exchange: shots from the same minutes of the source that are heard as one
scene. Clips from different minutes have different levels, so one group for the whole cut leaves steps between scenes.
One group per clip is also wrong: it makes a quiet aside as loud as a raised voice and removes the natural difference
between two people in one exchange.

```json
{"id": "a1", "beat": "A", "src": [612.48, 615.02], "show": "h"},
{"id": "a2", "beat": "A", "src": [615.02, 617.9], "show": "g"},
{"id": "c4", "beat": "C", "src": [1310.2, 1310.95], "show": "g", "fadein": 0.014, "gain_db": 3.0},
{"id": "c5", "beat": "C", "src": [1312.1, 1316.4], "show": "wide", "mute_tail": 0.3}
```

Here `a1` and `a2` touch, so they are one piece of sound with a change of picture. `c4` is its own piece.

**These four fields are read once per piece, not per shot.** `beat`, `fadein` and `gain_db` are taken from the first
shot of a continuous piece and apply to the whole piece. `mute_tail` is taken from the last shot. On any other shot of
the piece they do nothing, and `coldopen check` warns that the field is ignored there. To lift one word, the word must
be a piece of its own.

There is no setting for the fade-out, for the speech level target, for the push-down or for the limiter.

## Why noise reduction must not change the speech

The owner of one job put it this way: more cleaning is welcome only if the speech is not harmed. Two earlier attempts
show what harm looks like in numbers. RNNoise models (ffmpeg's `arnndn`) at full strength lowered the noise by about
9 dB but also lowered the speech by 2.0 to 3.6 dB: they were removing voice. Blended with the untouched voice they
removed too little. A spectral filter (ffmpeg's `afftdn`) did not lower the noise at all. The model used now changed
the speech level by 0.3 to 0.8 dB on that job, before the level was re-matched (step 6), and the recogniser still
heard every key line.

So the evidence has three parts, and you can supply only the first two:

1. **Level.** Speech level before and after is within 0.5 dB, and the noise between words fell.
2. **Words.** The recogniser loses no caption line in the finished mix that it hears in the dialogue stem (the pass
   mark is in `coldopen-verify`).
3. **Naturalness.** Only the owner's ear can say whether the voices still sound like people in a room.

## Check the result

**A machine can verify:**

- The printed numbers are in the healthy ranges above.
- No caption line that the recogniser hears in the dialogue stem is lost in the mix, and no stray word appears at the
  end of a piece.
- Black pauses are silent by design, unless a music cue rings into them. Compare each cue's end time on the cue sheet
  with the times of the black items, which `coldopen timeline <cut>` prints. The tool has no command that measures
  the level of a stretch of the mix.
- `coldopen check <cut>` lists every sound cut that falls inside a sound. Each is a place to ask the owner about.

**Only the owner's ears can decide:**

- Whether the voices sound natural or processed.
- Whether a cut clicks, or clips the start or end of a word.
- Whether the room tone is a pleasant floor or an audible loop.
- Whether a lifted piece (`gain_db`) stands out.
- Whether sped-up speech still sounds like the speaker.

Always list in your report what was not checked by ear.

## A before/after for the owner

The tool has no before/after command. Offer one only if you are ready to build twice:

1. Build the cut as it is. Keep `out/teaser_stems/dialogue.wav`.
2. Copy `edit/teaser.edl.json` to `edit/teaser_raw.edl.json`. Set `"denoise": null` in `project.json`.
3. Run `coldopen sound teaser_raw`.
4. Put the old `denoise` value back in `project.json` and run `coldopen check`.
5. Give the owner `out/teaser_raw_stems/dialogue.wav` and `out/teaser_stems/dialogue.wav`, in that order.

The two files are close in level, because both go through the same levelling. Say plainly that "before" is not the raw
source: it still has the levelling, the 70 Hz filter and the push-down. For a short comparison, copy only one beat of
items into two small edit lists and build those. The same two-build method compares two values of `keep`.

## Pitfalls

- **Voices sound processed.** Goes wrong: `keep` is too low for this room, so the room vanishes. Notice: you cannot;
  the owner says thin, watery, underwater or "cut out". Do: raise `keep` to 0.06, then 0.12, and offer a before/after.
- **The noise figure looks fine but the owner hears noise.** Goes wrong: many sources are noise-gated, so their pauses
  are quieter than the noise that sits under the words. The tool measures between words only. Notice: not from the
  number; on one job a check of the pauses alone said light cleaning would do, and the owner heard strong noise. Do:
  trust the owner; keep noise reduction on; never call a source clean from a measurement of its pauses.
- **A word is lost after a change.** Goes wrong: a cut point, a fade or the music now covers it. Notice: the recogniser
  misses it. Do: run the recogniser on the dialogue stem to find which, before touching any setting. Prove the cause
  first, then choose the mildest fix.
- **A setting has no effect.** Goes wrong: `gain_db`, `fadein` or `mute_tail` sits on a shot in the middle of a
  continuous piece. Notice: `coldopen check` warns that it is ignored. Do: move it to the first or last shot, or make
  a sound cut there.
- **Steps in level between scenes, or a flat exchange.** Goes wrong: beats are too wide or too narrow. Notice: speech
  level far from -21 dB, or the owner's remark. Do: regroup as one beat per exchange.
- **A click or a clipped word at a cut.** Goes wrong: the cut is inside a sound and the fade is short. Notice:
  `coldopen check` warned about that point. Do: move the cut into the pause (`coldopen-edit`); use `fadein` only when the
  cut must stay.
- **Distortion that was in the source.** Goes wrong: the recording itself is clipped. Notice: ingest printed a source
  peak at or near 0 dBFS. Do: nothing here can repair it; tell the owner, and avoid the worst lines when choosing.
- **The recogniser cannot judge.** Goes wrong: at higher `speed`, or with a soft speaker, it mishears a word even on
  the dialogue stem, and stronger settings change nothing. Notice: same error with and without music. Do: stop turning
  knobs; give the owner the output times of those words and ask them to listen.
- **Room tone with something in it.** Goes wrong: the chosen pause holds a breath or a chair, and it repeats every few
  seconds. Notice: you cannot. Do: tell the owner the range you chose; pick another pause if they hear a pattern.

## Ask or tell the owner

Tell them, with every build:

- The printed noise, speech and master numbers, in one line each, and what the recogniser heard or missed.
- Which seconds of the source are the room tone.
- The output times (from `coldopen timeline <cut>`) of every sound cut that `check` warned about, and of every word
  you lifted or cut into.
- What you could not check: naturalness, clicks, the room tone loop.

Ask them:

- "Do the voices sound like the people in the room, or processed?" If processed, offer a higher `keep`.
- "Is the noise low enough?" If not, and `keep` is already 0.03, say that more cleaning risks the voices.
- "Is any word hard to catch?" Ask for the time; then test with the recogniser on the stem.
- "Should the teaser be as loud as the episode it leads into?" (for an opening highlight)
- "Do you want the stems?" Offer them whenever the owner or their editor works with sound.

How to run the review as a whole, and when to stop iterating, is in `coldopen-director`.
