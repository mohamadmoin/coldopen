---
name: coldopen-verify
description: Covers checking a coldopen teaser without ears or eyes, rendering it and handing it over - how to read the output of check, sound, stills and asr-check, rendering each shape and a faster version, disk use, a final checklist, the hand-over report, and how to take the owner's feedback. Use it before every render and every time a version is shown to the owner.
---

# Verify, render and hand over

## Purpose

You cannot hear the mix and you cannot watch the video. The tool prints numbers and makes still frames instead. This
skill says what each command prints and how to read it, how to render, what to hand to the owner, and how to take
their notes.

Three things stay true through the whole job:

- A number or a still tells you that something is not broken. It does not tell you that it is good. Whether the music
  moves the listener, whether a stop feels right, whether a cut sounds clean, and anything in motion are for the owner.
- Every report says what was checked by machine, and what was not checked.
- Output is never patched. A change is made in `project.json` or the edit list, and the output is built again.

Other skills, by name: `coldopen-director` (the plan and the work with the owner), `coldopen-source`,
`coldopen-story`, `coldopen-edit` (the edit list and its format reference), `coldopen-voice`, `coldopen-music`,
`coldopen-picture`.

## When to skip

- Never skip steps 1 to 4 for a version the owner will see.
- Skip the full render (step 6) while the edit list still changes. Use a draft (step 5).
- Skip `asr-check` only when there is no local recogniser and the owner does not allow an upload. Say so in the report.

## Before you start

- Run commands inside the project folder, or pass `-C <folder>`. A file named to a command (for example the mix given
  to `asr-check`) is relative to the project folder either way.
- `work/audio48k.wav` exists (made by `coldopen ingest`). Without it, `check` cannot test cut points and says nothing
  about them.
- Free disk: a full render with the default settings keeps about 4 GB per shape for a 90-second cut.
- Time: a full render takes minutes. Give the command a long time limit, or run it in the background and wait for it.
- Know output times. The printed lines, `stills` and the recogniser use **output seconds** (time in the finished cut).
  The edit list uses source seconds. `coldopen timeline <cut>` prints every item with its start and end in the
  finished piece (as minutes:seconds), its source range and its view, then the total length and frame count. A source
  second `s` inside a shot is at that shot's start plus `(s - in) / speed`.

## Steps

### 1. Check the files

```
coldopen check teaser
```

```
warning  teaser.edl.json, item c4: the in point at 1204.31 falls inside a sound (-24 dB). Move it into the nearest pause, or check it by ear.
warning  teaser.edl.json, caption 7 ('and that is the part nobo'): 51 characters. Over 42 on a line is hard to read at speaking pace.
checked project.json and 1 edit list(s): 0 error(s), 2 warning(s)
```

An `ERROR` line must be fixed: `sound`, `stills`, `video` and `mux` refuse to run while there is one. A field name
that is not known is an error, and the message suggests the nearest name. A warning is a prompt to look or listen.

Read every warning. The table of warnings, with what to do about each, is in `coldopen-edit` (Stage 3) and in its
format reference. Fix each one there, or, when the thing warned about is meant (a cut placed inside a sound on
purpose), keep it, write a `note`, and put its output time on the owner's listening list.

### 2. Build the sound and read what it prints

```
coldopen sound teaser
```

```
noise between words: -52.3 dB -> -63.8 dB cleaned -> -68.1 dB final; speech level -21.4 -> -21.5 dB
  cue open    enters   0.21  bar lines 0.21..13.71  ends (ring)  13.71  music below speech: 21.3 dB under talk, 14.8 dB in the clear
  cue close   enters  58.40  bar lines 58.41..85.41  ends (button)  85.41  music below speech: 19.7 dB under talk, 12.1 dB in the clear
master -14.1 LUFS, peak -1.4 dBFS, 91.37 s -> out/teaser_mix.wav; stems in out/teaser_stems
```

| Part of the output | Meaning | What is right |
|---|---|---|
| `noise between words: A -> B cleaned -> C final` | The level between words in the source, after noise reduction, and in the final dialogue | C clearly lower than A. If they are close, noise reduction did nothing |
| `speech level X -> Y` | The level of the words before and after the clean-up | Within 0.5 dB of each other. It is matched on purpose, so a larger difference means something is wrong, not that the cleaner changed the speech (`coldopen-voice`) |
| `noise reduction: skipped` | `denoise` is `null` in `project.json` | Only if that was chosen |
| `room tone: none` | No `room_tone` range, so pauses fall to digital silence | Only when the source has no stretch of a second or more where nobody speaks. Otherwise set `room_tone`, taking the range about 0.2 s inside the pause at each end (`coldopen-source`, `coldopen-voice`) |
| `music: none` | The edit list has no `score` | Only if that was chosen |
| cue: `enters`, `bar lines first..last`, `ends (how)` | Output seconds of the cue's entrance, its first and last bar line, and its ending | Each entrance and ending lands on the first sound of a word, on a cut, or over black. Compare with the item times from `coldopen timeline <cut>` |
| cue: `under talk` | How many dB the music sits below the speech while someone speaks | About the size of the cue's `level` (18 to 25 is usual) |
| cue: `in the clear` | The same, where nobody has spoken for about a second | Usually smaller than `under talk`, by about the cue's `lift`. `None` means the cue has no such stretch |
| `master L LUFS` | Loudness of the finished mix | Within 0.3 LU of the target, `loudness` in `project.json` (default −14.0) |
| `peak P dBFS` | Highest peak | At or under −1.0 dBFS (the limiter aims at about −1.5). Above −1.0 is a fault: report it |
| `S s` | Length of the cut | The same length `video` prints later |

If `under talk` is much smaller than `level` asked for, the bars named in `ref` are quieter than the bars that play
under speech. Fix `ref` (`coldopen-music`).

The same cue facts are written to `out/<cut>_cue_sheet.md`. Read it once: it is what the owner will get.

What these numbers do not tell you, and the tool cannot measure: a click at a cut, complete silence over a black
pause, and whether the voices sound natural after the clean-up. Put them on the owner's listening list.

### 3. Transcribe the finished mix

If a recogniser can no longer hear a line under the music, a listener on a phone may not either.

```
coldopen asr-check out/teaser_mix.wav --cut teaser
```

```
  0.42  so what did you do when the first version failed
  4.10  we threw it away and started over from the question

captions against what was heard (a word counts when it was heard within 1.5 s of its caption):
    4.10 s  caption: we threw it away and started again
            heard:   we threw it away and started over
42 of 43 caption words were heard as written (98 %). A difference is often only spelling ...
```

Each transcript line starts with the output second of its first word. A new line starts after a gap of 0.9 s or after
12 words. The path is relative to the project folder, whether the command is run inside it or with `-C <folder>`.

With `--cut`, every caption of that cut is compared with what was heard within 1.5 s of its time. Each caption that
was not fully heard is printed with what was heard there, then the total. The heard words are saved to
`work/<cut>/asr.json` (each run replaces it). Without `--cut`, only the transcript is printed.

**The pass mark.** No caption line that is heard in the dialogue stem (`out/<cut>_stems/dialogue.wav`) may be lost in
the mix. For a language the recogniser handles weakly, the stem's result is the baseline: a line it cannot read even
on the stem is not counted against the mix, and goes on the owner's listening list instead. The stem check and the
table of causes are below.

**What leaves the machine.** By default nothing: the check runs on local Whisper, which needs the optional Whisper
package (`pip install faster-whisper`) and downloads a model on first use. `--model` chooses the Whisper size
(default `small`). Only with `--provider soniox` is the sound uploaded to `api.soniox.com` and deleted there when the
result is back. Ask the owner before the first upload. The Soniox key comes from an env file (see `coldopen-source`);
never ask the owner to paste it into the conversation.

Read every caption the comparison prints before treating it as a lost word. These differences are **not** failures: a
number as digits or as words, a borrowed word written in another script, vowel marks, the spelling of a name, words
joined or split, punctuation.

When a word is really missing or wrong, find the cause before changing anything. Transcribe the voice-only track too:

```
coldopen asr-check out/teaser_stems/dialogue.wav --cut teaser
```

| In the mix | In the dialogue stem | Cause | What to do |
|---|---|---|---|
| wrong | right | The music covers the word | Add the word's source range to `clarity` (`coldopen-music`) |
| wrong | wrong, and right in `work/transcript.txt` | The edit changed it: a cut clips the word, or the clean-up hurt it | Look at the `check` warning at that cut (`coldopen-edit`); see `coldopen-voice` |
| wrong | wrong, and wrong in the source transcript too | The source is soft or unclear there | Not the mix. Lift the piece with `gain_db` if it is soft (`coldopen-edit`), or leave it for the owner's ear |

To prove that the music is the cause, set `clarity` `db` very high once and run `sound` and `asr-check` again. If the
word comes back, lower `db` step by step to the mildest value that still works. `clarity` has one `db` and one
`low_hz` for all its ranges.

```json
"clarity": {"ranges": [[1278.75, 1280.02]], "db": 11.0, "low_hz": 300}
```

Know when the recogniser cannot judge. In a faster version (`speed` above 1) it may mishear a line even on the
dialogue stem, and stronger settings change nothing. Stop there. Name the times and ask the owner to listen.

### 4. Look at frames

```
coldopen stills teaser 16x9 0 6.5 14.2 31.0 91.3
coldopen strip teaser 16x9 41.2
```

`stills` writes finished frames at the given output seconds to `work/<cut>/stills_<shape>/`. Write the times with
spaces between them: commas are accepted too, but PowerShell splits an unquoted comma list. `strip` writes eight
frames a twelfth of a second apart, to see a moment of motion. Look at every view, every card, every overlay, the
first and last frame, and any shot near a banner of the source, in every shape you are going to render.
`coldopen-picture` has the full list and what to look for. These are frames, not motion.

Lip sync holds by construction (picture and sound of a shot come from the same source time). It was not watched.

### 5. Render a draft (optional)

```
coldopen video teaser 16x9 --draft
coldopen mux teaser 16x9
```

Half size, no upscaling. The draft the owner sees first has speech and captions, no music: it is for story, order and
length. A later draft lets them judge the music before the full render. Say the picture is not final.

**Which render `mux` joins.** Without a flag, `mux` joins the most recently rendered of the draft and the full render.
`--draft` and `--full` force one: `coldopen mux teaser 16x9 --draft`, `coldopen mux teaser 16x9 --full`. A draft is
written to `out/<cut>_<shape>_draft.mp4` and never replaces `out/<cut>_<shape>.mp4`.

### 6. Render each shape and join

```
coldopen video teaser 16x9
coldopen mux teaser 16x9
coldopen video teaser 9x16
coldopen mux teaser 9x16
```

- `video` renders the picture in pieces with several worker processes (`--workers N`, default 4). It ends with the
  size of the upscale cache and a line such as `picture rendered: 2191 frames, 91.37 s, 4 workers`. The length must
  equal the length `sound` printed. If the line says `(draft: half size, no upscaling)` or
  `(upscaling is off in project.json)`, the picture is not the final quality.
- `mux` joins the pieces with `out/<cut>_mix.wav` and prints the finished file, `out/<cut>_<shape>.mp4`. It copies
  the picture and encodes only the sound, so it takes seconds. It needs `video` and `sound` to have run first.
- Without a flag, `mux` joins the most recently rendered of the draft and the full render (step 5). When a draft was
  rendered after the full render, pass `--full` to join the full one: `coldopen mux teaser 16x9 --full`.
- `mux` stops when the length of the mix and the length the edit list now gives differ by more than 0.25 s: run
  `sound` again. It warns when the edit list file is newer than the rendered picture or than the mix; run the step
  it names unless the change did not touch that part.
- A new mix does not need a new render: run `sound`, then `mux` for each shape.
- If a worker fails, `video` prints the end of its log. The full logs are `work/<cut>/seg_<shape>/segNN.log`
  (`seg_<shape>_draft` for a draft).

Times measured on one machine (with a GPU, a 95-second cut, four workers). Expect the same order of size, not the
same numbers. `coldopen doctor` says which processor upscaling will use; on a processor without a supported GPU,
upscaling was about 12 times slower in one measurement.

| Step | Time |
|---|---|
| `sound` | about 25 s |
| `video`, first full render of a shape | about 8 min |
| `video` again with the upscale cache | about 2 min |
| `video` with `"upscale_cache": false` | 11 to 15 min, every time (measured while the machine did other work) |
| `mux` | seconds |

Disk: the upscale cache holds about 4 GB per shape for a 90-second cut, so about 8 GB for both. `coldopen clean`
deletes the upscaled frames, the text pictures, the rendered pieces, the stills, the frames saved by
`coldopen frame` and the enlarged logo, and prints how much it freed. It keeps the extracted sound, the transcript,
the face positions and everything in `out/`. After `clean`, the next
`video` is a first render again, and `mux` needs a new `video`.

### 7. Make the faster version (only if the owner asks)

Copy the edit list to a new name, for example `edit/teaser_fast.edl.json`. Add `speed` at the top level of the copy
and leave the rest as it is. Then run steps 1 to 6 with the cut name `teaser_fast`.

```json
{"format": 1, "speed": 1.14, "items": [{"id": "a1", "src": [812.40, 815.10], "show": "a"}]}
```

- Picture and speech run faster with no change of pitch. Cards shorten too. The music keeps its own speed.
- The cuts move in time, so the bars of the music no longer fit the same way. Read every cue line again and re-fit the
  cues (`coldopen-music`). The speed may have to be chosen so that the bars fit: on one job the owner asked for 20 %
  and 14 % was built for this reason.
- `1.14` is hardly noticed. Ask before going higher.
- A new cut name has its own folder in `work/` and its own files in `out/`. It reuses most of the upscale cache.

### 8. Final checklist before showing the owner

- `coldopen check <cut>`: 0 errors. Each warning is fixed, or is on the owner's list with its time.
- `sound` ran after the last change. Speech level before and after cleaning is within 0.5 dB, loudness is within
  0.3 LU of the target, the peak is at or under −1.0 dBFS, every cue line was read.
- `asr-check` with `--cut`: no caption line that is heard in the dialogue stem is lost in the mix, and each remaining
  difference is explained.
- Captions say what is said, word for word.
- Stills of every shape you are going to render were looked at after the last change.
- The length is the one agreed with the owner (the usual ranges are in `coldopen-story`).
- The files to hand over are `out/<cut>_<shape>.mp4`, not the `_draft` ones. `mux` ran after the last `sound` and the
  last `video`, and gave no warning that the edit list is newer than the picture or the mix.
- The lengths printed by `sound`, `video` and `coldopen timeline <cut>` agree.
- The cue sheet has a real credit line, not `None`.
- Nothing in `out/` was changed by hand.

### 9. Hand over

| File | What it is |
|---|---|
| `out/<cut>_16x9.mp4`, `out/<cut>_9x16.mp4` | The finished videos |
| `out/<cut>_mix.wav` | The finished sound |
| `out/<cut>_stems/` | `dialogue.wav`, `music.wav`, `room.wav`: the parts of the mix |
| `out/<cut>_cue_sheet.md` | Only when there is music: when it enters and ends, how far it sits under the speech, why, and the credit line |

Near the top of the cue sheet is the line `Credit line for the description:`. Tell the owner that this line must be
published with the video; most free music licences require it. Tell them too: "If a moment feels wrong, give me its
time from this list." That lets them point at one event instead of describing a feeling.

**Joining an opening highlight to the episode.** The output is 1920x1080 (or 1080x1920), H.264 with AAC sound, at the
source's frame rate. If the episode is another size, the owner's editing program scales it. Set `loudness` in
`project.json` to the episode's loudness if the owner knows it; otherwise keep the default, −14 LUFS. The music's last
half second fades, so nothing hangs over into the episode.

Write the report in the same parts every time:

```
What changed
- Three pauses removed inside the long answer. The music now enters on the first word.

Checked by machine
- check: 0 errors, 1 warning (the cut at 0:31.4, kept on purpose).
- Loudness -14.1 LUFS, peak -1.4 dBFS. The music sits 19 to 22 dB under the speech.
- The recogniser heard every caption line in the mix. Two spelling differences, no lost words.
- 14 stills of each shape looked at.

For your ears and eyes (I cannot judge these)
- 0:31.4  the answer starts inside a word. Does the cut sound clean?
- 0:44.0  the music stops here. Does the stop feel right?
- 0:58.3  vertical version, two panels. Is the order of the two people right?
- Whole piece: does the music suit the talk? Is any zoom too much? Do the voices sound natural?

Doubts
- At 1:12 the recogniser hears a different word from the caption, also on the voice-only track. The source is soft.

To publish
- Credit line: 'Track' by Composer, CC BY 4.0, composer.example
```

### 10. Take the owner's feedback

- Fix the edit list or `project.json` and build again. Never cut, re-encode or re-level a file in `out/` by hand.
- Before a large change, copy the edit list to a new cut name. The earlier version can then be built again, and the
  owner can compare two files instead of two descriptions.
- Turn a note about one moment into a rule and apply it to the whole cut. "The music came in late here" becomes
  "every music entrance lands on the first sound of a word, on a cut, or over black".
- After a rejection, fix the fault. Do not jump to the opposite style.
- If notes arrive while a render runs, stop the render, fold all the notes in, and render once.
- When a note changes the plan (the story, the length, the piece of music, a new shape or version), stop. Go back to
  the owner with options and what each costs (`coldopen-director`). Do not widen the job on your own.

| What changed | Build again |
|---|---|
| Caption, overlay or card text; grade; zoom; `show`; brand | `video` and `mux`, each shape |
| A music cue, `level`, `clarity`, `gain_db`, `fadein`, `mute_tail`, `denoise`, `room_tone`, `loudness` | `sound`, `asr-check`, then `mux`, each shape |
| A shot added, removed or its `src` changed; the length of a pause; `speed` | Everything: steps 1 to 6. Face positions of new and re-timed shots refresh by themselves |
| A speaker's `zone` | Delete `work/<cut>/faces.json`. Then `video` and `mux`, each shape |

## Options and how to choose

- **Recogniser.** Whisper (the default): local and free, can take a while. Soniox (`--provider soniox` only): good on
  many languages, paid, uploads the sound. Use the one the source transcript was made with, so the two can be
  compared.
- **Upscale cache.** Keep it (the default) when the disk has room and more rounds are likely. Set
  `"upscale_cache": false` in `project.json` when the disk is short; every render is then slow.
- **Short disk, both shapes.** Render and `mux` one shape, run `coldopen clean`, then render and `mux` the other.
  Always `mux` before `clean`.
- **Workers.** Keep 4. Use fewer if the machine runs out of memory.
- **Draft or full.** Draft for the cut, the timing and the music. Full for picture quality and for delivery.

## Check the result

What a machine can verify: `check` has 0 errors; loudness and peak; when each cue enters and ends; how far the music
sits under the speech; that a recogniser still hears each line; that the lengths of sound and picture agree. On
stills you can verify framing, text, cards and banners (`coldopen-picture`).

What only the owner's ears and eyes can judge: whether the music suits the talk and moves the listener; whether stops
and entrances feel right; whether a cut inside a sound is clean; whether the voices sound natural; silence over
black; everything in motion; colour and sharpness on their screen. Name each as a time in the report.

## Pitfalls

- **A draft is delivered.** What goes wrong: the half-size file is handed over as the finished one. A draft never
  replaces `out/<cut>_<shape>.mp4`, but without a flag `mux` joins the most recently rendered of the draft and the
  full render, so after a draft it joins the draft. Notice: the file name ends in `_draft`, and `mux` prints
  `(a draft: half size, no upscaling)`. Do: run the full `video`, then `mux`; or, when a full render already exists,
  `mux` with `--full`.
- **Sound and picture from different edits.** What goes wrong: the edit list changed after `sound` or `video` ran.
  Notice: `mux` stops when the mix and the edit list differ in length by more than 0.25 s, and warns when the edit
  list is newer than the picture or the mix. A change that keeps the length gives only the warning. Do: run the
  step the message names, then `mux`.
- **`clean` before `mux`.** What goes wrong: the rendered pieces are gone. Notice: `mux` says there is no rendered
  picture. Do: run `video` again.
- **Framing is wrong after a `zone` change.** What goes wrong: saved face positions refresh for new and re-timed
  shots, but not for a changed zone. Do: delete `work/<cut>/faces.json` and run again (`coldopen-picture`).
- **The disk fills.** Notice: a worker fails, or `video` reports a large cache. Do: `coldopen clean`.
- **A spelling difference is treated as a lost word.** What goes wrong: levels are changed for no reason. Do: compare
  with the dialogue stem first; change a setting only when the cause is proven.
- **An upload without asking.** What goes wrong: `--provider soniox` is passed before the owner agreed. Nothing is
  uploaded without that flag. Notice: it prints that it is sending the sound to Soniox. Do: ask first, or leave the
  flag out.
- **A long render is killed by a time limit.** Notice: no `picture rendered` line. Do: run `video` again with more
  time; it removes the old pieces first.

## Ask or tell the owner

Ask:

- May the sound be uploaded to Soniox for the check, or must it stay on this machine?
- Which shapes do they need, and do they want a faster version?
- Before a long render: is the time and disk use acceptable now?

Tell, every time: what changed; what was checked by machine, with numbers; what only they can judge, with times; what
was not checked; every doubt, even when the numbers look fine; and the credit line that must be published.
