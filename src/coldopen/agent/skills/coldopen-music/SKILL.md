---
name: coldopen-music
description: Covers music for a teaser - judging a track for use under a voice, reading it without ears with `coldopen music-map` and `music-spec`, writing `score` cues on its bar lines, fitting speech to bars, and reading the cue sheet. Use before the edit is locked whenever a cut will have music, and when the owner says the music feels late, too big, too loud or like wallpaper.
---

# Music: choose it, read it, cut it to the story

## Purpose

Music is the largest source of failure in this work. Four soundtracks were rejected on one job before one was
accepted, and the cause was the same each time: the edit was locked first and a track was laid behind it. This skill
gives the principle, a way to read a track by measurement and pictures, the cue format, and the lessons of those
failures.

You cannot hear. You can measure a track, see its structure and place it exactly. You cannot tell whether it suits
the show or moves a listener. That is the owner's part, and you must ask for it.

## When to skip

- The owner wants no music. Leave `score` out. A teaser of dry speech with good pauses is a valid choice.
- The chosen lines already have music under them in the source (see `coldopen-source`). A second piece on top will
  clash. Ask the owner before going on.
- A person will score the teaser. Give them the stems (see `coldopen-voice`) and stop here.

## Before you start

- The story points are known (see `coldopen-story`): the hook, the turn, the key line, the ending.
- The edit is not locked: pause lengths are not final and the full render has not been made. If it is locked, expect
  to reopen it: the lengths of the pauses will move to meet the music.
- The owner has seen the first draft, which has speech and captions, no music. Music is agreed after that draft unless
  the owner already has a track, in which case read the track before fixing pause lengths.
- The owner has named or supplied the track or tracks. Where free music is found is their choice. Do not pick a track
  from a genre label, do not write music yourself, and do not add sound effects.
- The format of `score` and `clarity` is in `format-reference.md` in the `coldopen-edit` skill.

## The principle: music is cut, not laid

- **Have the music before you lock the edit.** Trailer editors map a track's sections and put the picture on it.
  Each change in the music lands after a piece of information. (Derek Lieu, "How to prepare music for editing";
  No Film School / Oliveira; Rowney & Gonzales and Chaisson, via Jonny Elwyn) Here it means: before pause lengths are
  final and before the full render. In and out points are exact from the first draft (a draft with clipped words
  cannot be judged); what is provisional in the first draft is the length of the pauses between phrases.
- **Story points land on musical events.** "A moment can fail because of its music placement, not its content."
  (Chris Macdonald, via Jonny Elwyn)
- **Never a wall-to-wall bed.** Music points at what matters; it is not mood. Leave room to breathe between cues.
- **Silence and dry speech are tools.** To underline a line, pull the music out just before it. No music under the
  pivotal revelation. (This American Life on Transom; Descript)
- **Do not start strong.** Open on the quiet bars and keep the full theme for the passage that earns it. Simple,
  neutral music keeps a dramatic moment from turning melodramatic. (This American Life on Transom)
- **Enter at a chosen spot.** "Don't slowly fade up music. Choose a spot and start it there." (Jonathan Menjivar,
  This American Life, on Transom) Enter on the first sound of a line, on a cut, or before the line over black.
  Never a second into a sentence: the owner of one job heard that as late and out of sync.
- **End on the music's own ending.** A stop falls on a beat of the piece and rings out. Never "slap on a crossfade".
  (Film Editing Pro; Frame.io)
- **Few moves.** Three entrances and three endings in a minute and a half worked on one job. Too many stops break the
  build (Film Editing Pro); more editing is not better editing (Derek Lieu).
- **Nothing added.** No risers, booms or whooshes. "You don't need the boom sound effects." (Anthony Smith, in Inside
  Audio Marketing) The tool adds none.

## Steps

### 1. Judge each candidate track

Judge the arrangement, not the genre label. Under a voice you need an open mid-range, a restrained melody, a steady
pulse and controlled dynamics. Bright lead lines (piano, guitar, synth, violin, trumpet, a singer) and sudden drops
fight speech. Busier textures belong where nobody talks. (Audio Network; Pippit) Score for speech should be "the
opposite of memorable". (Descript)

- Read the composer's own description. Words like "epic" or "builds to a huge finish" describe a piece that will sound
  like a film trailer under a conversation.
- Record the licence before any work: its name, where the track came from, and the credit line it asks for. Licences
  differ on credit, on commercial use and on whether the music may be edited. If any of these is unclear, ask the
  owner; do not decide it yourself.

### 2. Put the file in the project

The cues need a 48 kHz stereo WAV inside the project folder. Convert any audio file with (the file name is relative to
the project folder):

```
coldopen music-wav track.mp3
```

It writes `music/track.wav` in the project (48 kHz, stereo, 16-bit; `--out` gives another path) and prints the value
to use as `"file"` in `score`. A WAV of 16, 24 or 32 bits is read as it is; convert one that is mono or at another
sample rate the same way. `coldopen check` gives an error for a music file that is not 48 kHz stereo.

### 3. Map the track

The track path is relative to the project folder, whether the command is run inside it or with `-C <folder>`:

```
coldopen music-map music/track.wav
```

```
track.wav: 172.8 s, 100.00 bpm, beat 0.6000 s, bar 2.400 s (4 beats), first bar line detected at 0.520 s, 71 bars, key about D minor
The grid is a detection and can be wrong (half, double, or the wrong first beat). Confirm it on a `coldopen music-spec` picture; then repeat with --bar and --first to get this table on the true grid.
 bar   time   level  speech-band  bass   air   onsets/s  change
   0    0.5   -31.2    -14.8    -6.1  -38.0     1.2     0.0
   8   19.7   -26.5    -16.2    -3.9  -35.1     2.9    11.4 <== section
```

| Column | Meaning | Use |
|---|---|---|
| `time` | Start of the bar, in seconds of the file. | The link to every other tool. |
| `level` | Loudness of the bar in dB. | Quiet bars for the opening; where it builds; the composer's own drops. |
| `speech-band` | Share of the bar's energy between 1 and 4 kHz, in dB. | Higher (nearer 0) means more fight with a voice. |
| `bass`, `air` | Share below 150 Hz and above 6 kHz. | A jump in `bass` is often the bass entering. |
| `onsets/s` | How busy the bar is. | Calm bars under exposition. |
| `change`, `<== section` | How far the bar differs from the one before; the top 15 % are marked. | Section starts. |

Compare bars of one track with each other; the columns have no absolute pass mark. The key estimate matters only when
comparing tracks. The table is not saved: paste it into a notes file in the project.

### 4. Confirm the grid on pictures. Do not skip this.

Tempo detection always returns an answer inside its search range (85 to 135 beats a minute unless you pass `--bpm`),
and it assumes four beats in a bar unless you pass `--beats`. It can be wrong in four ways:

- Half or double tempo: the bar is half or twice its true length.
- A compound or triple metre (6/8, 3/4): no four-beat bar fits. On one job the detector gave a 3.0 s bar; the true
  bar was 3.375 s, six beats.
- The detected first bar line is not the true one. `first bar line detected at` is only where the beat grid sits;
  the true first bar line may be one or more beats later.
- No steady tempo (played freely). The cue format needs a fixed bar length; tell the owner the track does not fit.

Draw the track with the grid you believe, in windows of 30 to 40 seconds, then look at each picture:

```
coldopen music-spec music/track.wav 0 40 work/spec_000.jpg --beat 0.6 --first 0.52 --beats 4
```

Low notes are at the bottom, time runs left to right. Short ticks are beats. Full-height lines are bar lines, each
labelled with its bar number and its time. Pass the first bar line as `--first`: the labels then match the bar
numbers used in `score`. The output folder is created if it is missing. The grid is right when:

- Chord changes (the low bands step to a new height) and entrances (new bands appear) sit on bar lines.
- Sections are 4, 8 or 16 bars long. Sections of 3, 6 or 12 "bars" point to a wrong bar length.
- Notes start on the lines in a narrow window near the start and one near the end:

```
coldopen music-spec music/track.wav 0 8 work/spec_start.jpg --beat 0.6 --first 0.52 --beats 4
coldopen music-spec music/track.wav 160 172 work/spec_end.jpg --beat 0.6 --first 0.52 --beats 4
```

If the lines drift late or early towards the end, the beat is slightly off: correct it by the drift divided by the
number of beats between the two windows. If the grid is wrong, search again (for example
`coldopen music-map music/track.wav --bpm 60 90 --beats 3`) and draw again. A narrow picture places a line to about
two hundredths of a second, not better. Then write `bar` (beats in a bar times the beat) and `first_bar` into `score`,
and print the table once more on the confirmed grid, so that its bar numbers are the ones `score` uses:

```
coldopen music-map music/track.wav --bar 2.4 --first 0.52
```

With `--bar` (and `--first`) the table uses the grid you give instead of the detected one, and the first line reads
`first bar line given at`. Pass `--beats` too when a bar does not have four beats.

### 5. Write down the structure in bars

From the map and the pictures, note the quiet opening, each entrance (bass, pulse, theme), each drop the composer
wrote, and the real ending. Keep it inside `score` in the edit list, where the next person will find it:

```json
"structure_note": "0-8 quiet figure; 8 bass enters; 16 pulse; 24 full theme; 32 composer's drop; 36-40 ending"
```

### 6. Place story points on musical events

With the story's points and the track's structure side by side, decide which event meets which point. Typical pairs:
the cut to a silent face on a bar line where a phrase ends; the topic card on an entrance; the first word of the main
passage on the theme; the key word on the composer's own drop, so that the last clause stands in the clear.

When two points must both land, fit the speech to the bars: size the pauses, or choose the speed. The procedure and
its formulas are in [fitting-speech-to-bars.md](fitting-speech-to-bars.md). Never splice inside the track to fit.

### 7. Write the cues

```json
"score": {
  "file": "music/track.wav", "title": "Quiet Morning", "by": "A. Composer",
  "credit": "'Quiet Morning' by A. Composer, CC BY 4.0, composer.example",
  "licence_note": "CC BY 4.0; downloaded from the composer's site; credit goes in the video description",
  "bar": 2.4, "first_bar": 0.52,
  "cues": [
    {"id": "open", "from": 0, "to": 4, "sync": {"bar": 4, "item": "a5", "edge": "t0"},
     "end": "ring", "level": -20.0, "ref": [0, 4], "lift": 0.0,
     "why": "quiet figure under the question; its fourth bar line is the cut to the silent face"},
    {"id": "build", "from": 8, "to": 16, "sync": {"bar": 8, "item": "k1", "edge": "t0"},
     "end": "cut", "level": -20.0, "ref": [8, 16], "lift": 6.0,
     "why": "bass enters on the topic card; the phrase ends just before the answer, which plays dry"},
    {"id": "theme", "from": 24, "to": 35, "sync": {"bar": 24, "item": "e1", "edge": "t0", "offset": 0.08},
     "end": "button", "level": -20.0, "ref": [24, 32], "lift": 7.0,
     "why": "theme on the first word; the track's own drop at bar 32 on the key word; button on the end card"}
  ]
}
```

Always write a `why`. A cue with no reason from the story should not exist.

### 8. Build, read, check

```
coldopen check teaser
coldopen sound teaser
```

Read the `cue` lines and `out/teaser_cue_sheet.md` (see "Check the result"). Then run the recogniser check on the mix
(see `coldopen-verify`). Then ask the owner to listen.

## Options and how to choose

| Field | Meaning | How to choose |
|---|---|---|
| `from`, `to` | Bars played, counted from the first bar line. Half bars are allowed. | Whole phrases of the piece, in its own order. A cue with `from` 0 opens with the piece's own first breath, half a second before the bar line. |
| `sync.bar`, `item`, `edge` | That bar line sounds at the start (`"t0"`) or end (`"t1"`) of that item. | Pin the bar line that matters to the story: often the last of the cue, or the first. |
| `sync.offset` | Seconds added to that time. | When a shot starts a little before its first word, use that lead (divided by `speed`), so the bar line meets the word. |
| `end` | `ring`, `cut` or `button`. | See below. |
| `level` | Music against speech in dB, over the `ref` bars. | Start at -20: it worked on one job after -18 and -16 were too loud. Published starting points are 18 to 25 dB under the voice (ProSoundWeb; Pro Moviemaker); there is no agreed standard (Salford loudness study). |
| `ref` | The bars that `level` is measured over. | The bars that play under speech. If they include bars louder than those under the talk, the music ends up quieter than asked, and the reverse. |
| `lift` | dB the music rises where nobody has spoken for about a second. | 0 for a cue that sits wholly under talk. 6 to 7 for a cue with stretches in the clear. It moves slowly and ignores pauses under 0.9 s. |
| `soft_in` | Seconds of ease-in before the first bar line (the default is a 12 ms start on the line). | Only for an entrance in the clear, for example over black. No value is proven; the owner judges. Ignored when `from` is 0. |

**The three endings.** `ends` on the cue sheet is the time of the `to` bar line. What happens around it:

| `end` | What is heard | Fits |
|---|---|---|
| `ring` | The bar line's note sounds for a third of a second, fades in 0.4 s, and its reverberation is left. | A stop on a cut: the note lands on the cut and rings into a dry line or a silent face. |
| `cut` | The phrase fades out just before the bar line (it never sounds); the reverberation hangs over the pause. | Pulling the music out just before a key line, so the line starts in the clear. |
| `button` | The bar line's notes play for about a second, then die away over 1.2 s. | The last card. It needs over 2 s in the clear. Use the piece's real ending or a bar that resolves. |

There is no fade under speech and no automatic ducking. Level moves only by `lift` and `clarity`. An earlier build made
the music follow the speech envelope, and it swelled in every gap between words. Two things have no setting: a small
fixed cut in the music around 2.3 kHz, where consonants live, and a fade of the music over the cut's last half second.

**Dry lines and black.** The hook plays dry. A short key answer plays dry: on one job the music stopped 1.6 s before
it. A black pause before the main passage is silent: 2.0 s worked on one job (1.0 s was too short for the owner), with
the theme starting on the first sound of the first word. Black pauses are in `coldopen-picture` and `coldopen-edit`.

**The post.** After a line that must land, let the music play alone for 2 to 7 seconds, with a change in the music
arriving exactly as the voice ends (This American Life on Transom). Pin a bar line where something changes to the end
of the line's shot (`"edge": "t1"`), follow it with a card or a silent shot, and give the cue a `lift`.

**`clarity` for a soft word.** When the recogniser loses a word under music, name its source range:

```json
"clarity": {"ranges": [[1310.2, 1310.95]], "db": 11.0, "low_hz": 300}
```

The music gives up `db` decibels between `low_hz` and 6.5 kHz only, from just before the range to just after it. Bass
and air carry on, so it does not seem to dip. Keep each range inside one shot. Work in this order:

1. Run the recogniser on `out/<cut>_stems/dialogue.wav`. If the word is wrong there too, the music is not the cause:
   see `coldopen-voice` and `coldopen-edit`.
2. Prove the mask: set `"db": 40, "low_hz": 40` once. If the word comes back, the music was covering it.
3. Find the mildest setting that works. The default (9 dB from 700 Hz) failed on one job; 10 dB from 300 Hz worked and
   11 was kept as a margin.
4. If no dip is enough, the word needs help of its own: a full stop before it and `gain_db` of about 3 on its shot.

## Check the result

`sound` prints one line per cue and writes the same to `out/<cut>_cue_sheet.md` and `.json`:

```
  cue build   enters  22.39  bar lines 22.40..41.60  ends (cut)  41.60  music below speech: 20.1 dB under talk, 14.6 dB in the clear
```

**A machine can verify:**

- **Times.** `enters` is where the cue starts in the cut, `bar lines` the first and last whole bar line, `ends` the
  `to` bar line. The `.json` sheet lists every bar line. Compare them with the output times of the story points:
  `coldopen timeline <cut>` prints where every item starts and ends in the cut. They should agree within 0.01 s.
  A cue with `from` 0 is heard from up to half a second before its `enters` time.
- **Level.** "Under talk" should be near your `level` with the sign dropped (20.1, 20.1 and 21.7 on one job for -20).
  "In the clear" should be smaller by about the `lift`; 10 to 14 is a published starting point for music alone.
  `None` means the cue never plays under talk, or never in the clear.
- **The track is long enough.** `coldopen check` gives an error when a cue's `to` bar line lies beyond the end of the
  track. It does not test the room an ending needs after that line: keep `first_bar + to x bar`, plus about two
  seconds, below the track's length (the first line of `music-map`).
- **Words.** The recogniser loses no caption line in the mix that it hears in the dialogue stem (the pass mark is in
  `coldopen-verify`).
- **Credit.** The cue sheet carries the credit line. `coldopen check` warns when it is missing.

**Only the owner's ears can decide.** Give them the cue sheet's times and ask them to listen there first:

- Does the music suit the show: its size, its character?
- Does each entrance feel on time, and does each stop feel like an ending and not like a switch?
- Is the music too loud or too quiet under the voices, on a phone speaker and on headphones?
- Does the ending land? Is any word hard to catch?

To offer an alternative, copy the edit list to a second name, change the cue there, and run `coldopen sound` on both.
The owner compares two mix files on the same picture. A second option is a second cut, never a second bed.

## Pitfalls

- **A cinematic track as a bed.** Goes wrong: one orchestral piece under almost everything, starting strong, its
  climax under the long passage. The owner heard an epic film, too big for a conversation. Notice: one cue covers most
  of the cut; the composer's description says "epic"; `level` in the map climbs under talk. Do: start from the story
  points, use the quiet bars, keep the theme for one passage.
- **Upbeat stock tracks spliced by arithmetic.** Goes wrong: tracks chosen by genre label, spliced on computed bar
  lines, with a fixed beat unrelated to the speech, a level that pumped in every gap, and a stop, restart, jump, fade
  and build in 100 seconds. The owner called the sound edit bad. Notice: you are computing splice points inside a
  track, or counting more than three or four moves. Do: one piece, in its own order, cut only between its phrases.
- **A score written without ears.** Goes wrong: an agent composed short cues note by note. The owner did not like the
  music itself. Notice: you are about to generate notes or sounds. Do: stop. Use a real piece by a composer. "Never
  use a library track" was the wrong lesson; music treated as wallpaper is what owners reject.
- **Auditioning songs behind one clip.** Goes wrong: ten candidates laid behind the same lines. The owner rejected all
  of them and the method: it is not about choosing a song and putting it behind the video. Notice: you are making a
  menu. Do: propose one track with a cue plan that follows the story.
- **What finally worked.** One piece the owner had named, chosen by its measured structure, used in its own order with
  three entrances and three endings and nothing added. Then two refinements from the owner's ear: the theme moved
  from a second into the sentence to the first sound of its first word, after a silent black; and the composer's own
  drop was placed on the key word, eight bars later, by sizing the pauses.
- **The wrong grid.** Goes wrong: `bar` or `first_bar` comes straight from `music-map`. Notice: on the picture, chord
  changes fall between the lines, or drift. Do: step 4 again.
- **An entrance inside a sentence.** Goes wrong: a bar line is pinned to a cut that sits mid-sentence, or to the cut
  when the word starts later. Notice: compare `enters` with the first sound of the line. Do: pin to the first word
  with `offset`, or move the entrance to a black before the line.
- **Level set on the wrong bars.** Goes wrong: `ref` covers the loud theme while the talk lies over quiet bars.
  Notice: "under talk" is far from `level`. Do: set `ref` to the bars under the talk.

## Ask or tell the owner

Ask, before any work:

- Which tracks do you have in mind, and may they be used (licence, credit, commercial use)?
- What should the music do: where should it be absent?

Tell, with every build:

- The plan in one line per cue: where it enters, why there, how it ends.
- The measured levels, and what the recogniser heard or missed.
- The credit line they must publish, from the cue sheet.
- What you could not judge: whether the music suits the show, whether entrances feel in time, whether stops feel
  right. Give the times to listen at.

How to run the review as a whole is in `coldopen-director`.
