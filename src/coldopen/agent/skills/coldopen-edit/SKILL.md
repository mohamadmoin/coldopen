---
name: coldopen-edit
description: Writes a coldopen edit list (edit/<cut>.edl.json) from chosen lines and sets every cut point from the sound level instead of word times. Covers shots, beats, cards, views, zoom, captions, fadein, mute_tail, gain_db, splices inside a sentence, coldopen check warnings and a faster version with speed. Use when creating or changing a cut, or when a cut clicks, clips a word or looks static.
---

# coldopen-edit: write the edit list and set exact cut points

One file, `edit/<cut>.edl.json`, describes one cut. Sound, text and picture are all built from it. Never fix anything
in an output file: change the edit list and build again.

Every field is described in [format-reference.md](format-reference.md). Read it once. This skill is the method.

You cannot hear the sound or watch motion. Cut points come from level measurements, checks come from a recogniser and
still frames, and the last word on every sound cut belongs to the owner's ear.

Other skills: `coldopen-director` (the whole job, when to ask the owner), `coldopen-story` (which lines to select),
`coldopen-source` (the project file and transcript), `coldopen-picture`, `coldopen-voice`, `coldopen-music`,
`coldopen-verify`.

## The model

- **Source seconds everywhere.** `src`, captions, overlays and `clarity` ranges are times in the source video. When a
  pause is re-cut, captions still land on their words.
- **Items** play in the order listed. An item is a shot (`src` and `show`) or a black pause (`black`, in seconds, with
  an optional `card`: `"topic"`, `"end"` or `"out"`). Shots may come from anywhere in the source, in any order.
- **Touching ranges share one piece of sound.** `[10.0, 12.5]` followed by `[12.5, 14.0]` changes the picture with
  no cut in the sound. The two numbers must be identical. Any other join is a sound cut. Below, a "piece" is a run
  of touching shots.
- **Beats.** `beat` is a label for shots that belong together. The speech of each beat is brought to the same level
  (by at most about 7 dB up or down). Shots of one exchange share a beat, so the two voices keep their natural
  balance. A line from another part of the talk gets its own beat.
- **`show`** says who is in the picture: a speaker id (one person, full frame), a list of two ids (two panels), or
  `"wide"`. Ids come from `speakers` in `project.json`.
- **Per-shape choices.** `show` and `card` may differ by shape: `{"16x9": "wide", "9x16": ["g", "h"]}`. Name both
  shapes; leaving one out is an error in `coldopen check`.
- **`zoom`** is `[start, end]` magnification over the shot. `[1.0, 1.04]` is a slow push in. Stay within 1.0 to 1.15.
- **Captions** are words on screen while they are spoken. **Overlays** are a list shown one big word at a time
  (`word_list`) or big numbers with a unit (`numbers`).
- **`speed`** makes picture and speech run faster without a change of pitch.
- Per piece, `beat`, `fadein` and `gain_db` are read from its **first** shot and `mute_tail` from its **last** shot.
  On any other shot of the piece they do nothing, and `coldopen check` warns about each one it finds there.

```json
{
  "format": 1,
  "comment": "Cut A. Hook question, topic card, the answer, end card.",
  "items": [
    {"id": "a1", "beat": "A", "src": [754.24, 757.10], "show": "h", "zoom": [1.0, 1.04]},
    {"id": "a2", "beat": "A", "src": [757.10, 759.86], "show": ["g", "h"], "zoom": [1.0, 1.03],
     "note": "same piece of sound as a1; the picture opens to both when the guest reacts"},
    {"id": "k1", "black": 1.8, "card": "topic"},
    {"id": "b1", "beat": "B", "src": [1312.405, 1315.325], "show": "g", "zoom": [1.0, 1.03]},
    {"id": "b2", "beat": "B", "src": [1316.120, 1318.975], "show": "g", "zoom": [1.03, 1.06],
     "note": "jump cut: a filler word and a 0.8 s pause removed"},
    {"id": "k2", "black": 3.0, "card": "end"}
  ],
  "captions": [
    {"who": "h", "s": 754.40, "e": 756.90, "text": "so which path is still safe", "hi": ["safe"]}
  ],
  "cards": {"show": "The Show", "topic": "What the episode is about", "episode": "Episode 12"}
}
```

## Stage 1: Draft the edit list from the chosen lines

### Purpose

Turn the lines chosen with `coldopen-story` into items in order, with rough times, beats and views.

### Before you start

- `project.json` has `speakers`, and `coldopen check` reports no errors for it.
- `work/words.json`, `work/transcript.txt` and `work/audio48k.wav` exist (`coldopen-source`).
- You have the chosen lines, in order, each with its place in the transcript and the reason it was chosen.

### Steps

1. Find each line in `work/transcript.txt`. Its bracket gives minutes and seconds; source seconds are minutes times 60
   plus seconds.
2. Get the times of the line's first and last word. `work/words.json` is one long line, so do not open it whole.
   Print the words between two source seconds:

   ```
   coldopen words 1310 1320
   ```

   ```
     1311.62 -   1311.97  S2   right
     1312.49 -   1312.71  S1   so   (pause 0.52 s)
   ```

   Each line is a word with its start, its end and the speaker label (`-` when unknown). A gap of 0.25 s or more
   before a word is noted as a pause.

3. Create `edit/<cut>.edl.json` with `"format": 1` and one shot per line. Use the word times as rough `src` values for
   now. Give every item a short unique `id`. Group ids by beat (`a1`, `a2`, `b1`): they are easy to refer to.
4. Set `beat` and `show` on each shot. Add black pauses and cards where the story needs them, and the `cards` texts.
5. Go to Stage 2. Do not build anything from rough times.

### Options and how to choose

- **View.** Two people talking to each other: two panels. One idea that needs room: one person. The wide shot: a
  breath, or a moment where both react. `coldopen-picture` covers framing.
- **Cards.** `"topic"` early, after the hook. `"end"` as the last card of an opening highlight. `"out"` as the last
  card of a teaser posted elsewhere. Each needs its texts in `cards`; `coldopen check` names a missing one.
- **Black pause with no card.** A full stop between two parts of the story. Room tone is silent over black.
- **A silent shot.** `"audio": false` shows the picture with no sound of its own, for example a listening face.
- **Who speaks, when the transcript has no labels.** Local Whisper gives no speaker labels (`-` on every word). Work
  out who speaks each chosen line from the text (who asks, who answers), mark doubtful lines in the concept page for
  the owner to confirm, and prefer two panels or the wide shot where still unsure.

## Stage 2: Set exact cut points

### Purpose

Move every in and out point that is a sound cut into a pause, measured on the sound. Word times from a recogniser are
off by a few tenths of a second, and some word ends by more. A cut placed on them clips words.

In and out points are exact from the first draft: that is cheap, and a draft with clipped words cannot be judged.
What is provisional in the first draft is the length of the pauses between phrases. The draft the owner sees first
has speech and captions, no music. Music is agreed after that draft unless the owner already has a track, in which
case read the track before fixing pause lengths (`coldopen-music`). "Have the music before you lock the edit" means:
before pause lengths are final and before the full render.

### When to skip

Never for a sound cut. An edge that touches the next shot's range is not a sound cut and needs no pause.

### Steps

1. List the pauses around the line. Take two seconds more on each side than the word times say.

   ```
   coldopen pauses 1310 1321
   ```

   Each output line is a pause: start, end, length. A pause is a stretch under −37 dB that lasts 0.18 s or more.
   The pause before the line ends where the voice starts. The pause after the line starts where the voice ends.
2. Get both pauses exactly (to 5 ms). Give one time that lies inside each pause.

   ```
   coldopen silence 1312.2 1315.7
   ```

   ```
   around 1312.2: silent 1311.975 .. 1312.485  (0.51 s)
   around 1315.7: silent 1315.245 .. 1316.200  (0.95 s)
   ```

   The second number of a pause is "voice start". The first number is "voice end".
3. Set the in point a short lead before voice start, and the out point a short tail after voice end (values below).
   Here: in 1312.485 − 0.08 = 1312.405, out 1315.245 + 0.08 = 1315.325. Both must stay inside their pause.
4. To remove a filler word or a long pause inside a line, end one shot after the word before it and start the next
   shot before the word after it, each edge set as in step 3. That is a jump cut. Keep the same `show` on both sides.
5. Run `coldopen words <in> <out>` for each shot: every wanted word lies inside it, and no unwanted word does.
6. Run `coldopen check <cut>` (Stage 3).

### Options and how to choose

Leads and tails. These values worked on one job; start there and let the owner's ear correct them.

| Place | Value | Reason |
|---|---|---|
| Lead before the first sound of a line | 0.08 s | The sound fades in over the first 0.045 s; the word must start after that. |
| Tail after voice end | 0.08 s | The sound fades out over the last 0.10 s; the tail gives the fade room. |
| Tail after a soft last word | 0.115 s | A fading vowel or soft consonant sinks under the threshold before it ends. |
| Pause between phrases in a tightened speech | 0.165 s (about tail plus lead) | Equal, short pauses read as one thought. The speaker's own were 0.3 to 1.2 s on that job. |
| Pause before a word that is cut in mid-sentence | 0.22 s | The word has no lead-in of its own, so it gets a full stop before it. |
| Pause after a punchline | 0.6 s or more | Leave the speaker's own pause where it carries meaning. |

Breaths and unknown sounds. A sound between two pauses that no word in `work/words.json` covers is a breath, a filler
or a noise. You cannot tell which. If a pause separates it from the line, cut it out. If it runs into the first word,
keep it and tell the owner the place.

How tight. Ask the owner: natural pauses, or a fast multi-cut style. In a long speech, equal short pauses work well.
The pause length is the one value that stays provisional until the music is read (see Purpose above). When many cut
points depend on one value (the pause length), write a small script that produces the items from the list of voice
starts and ends, so that a new value rebuilds all of them without typing mistakes.

Three fields change the sound of one piece. Use each for its own problem:

| Problem | Do this | Not this |
|---|---|---|
| The piece must start inside a sound, or its first word begins less than 0.045 s after the in point | `"fadein": 0.014` on the first shot of the piece (0.012 to 0.014 worked) | Moving the in point into the previous word |
| Another voice overlaps the end of the line (an echo of the last word, an early "mm"), and it cannot be cut off because it lies over the speaker's own word or the picture should hold | `"mute_tail"` on the last shot of the piece: the seconds from where the other voice begins to the out point (0.05 to 0.33 worked) | Cutting the picture short |
| A stray word comes after the line, with a pause before it | Move the out point back into that pause | `mute_tail` |
| One piece is still soft after the automatic levelling (a word cut in mid-sentence, a murmured aside) | `"gain_db": 3` on the first shot of the piece | A large gain: it lifts the noise too |
| A whole line is louder or softer than its neighbours | Give it its own `beat` | `gain_db` |

Without `fadein`, the fade-in is 0.045 s when the in point lies in a pause and 0.015 s when it does not. The fade-out is
0.10 s in a pause and 0.03 s otherwise. `mute_tail` is in source seconds.

### Splicing inside a sentence

Sometimes one word must go from a phrase that is spoken as one continuous sound. No pause exists to cut in.

1. Look for short dips: `coldopen pauses 1410 1413 --min 0.03` lists even brief gaps, to 10 ms. If there is none
   where you need it, take candidate in points 0.02 s apart around the start of the wanted word.
2. For each candidate, write a small test edit list (`edit/try1.edl.json`) with only the shots around the splice, and
   `"fadein": 0.014` on the shot that cuts in.
3. Build its sound and let a recogniser hear it. `asr-check` prints the words it hears with their times in the cut.
   It uses local Whisper (`pip install faster-whisper`). `--provider soniox` uploads the mix; ask the owner before
   using it. The file name is relative to the project folder, whether the command is run inside it or with
   `-C <folder>`.

   ```
   coldopen sound try1
   coldopen asr-check out/try1_mix.wav
   ```

4. Choose the earliest candidate at which the wanted word is heard and the removed word is not. Too early: the removed
   word is still heard. Too late: the first consonant is lost and a different word is heard.
5. Leave 0.22 s of pause before the cut-in word. If it is still weak, add `"gain_db": 3`. Under music it may need more
   help; see `coldopen-music`.
6. Write a `note` on the shot with what you tried. Delete the test edit lists. Tell the owner the place: a recogniser
   that hears the word does not prove that the splice sounds natural.

A held filler vowel that runs into a word ("and-uhh") is the same problem. The tool has no command that finds held
vowels. Find it from the transcript, or write your own script (a held vowel has a spectrum that stays the same for
0.16 s or more). Some candidates are drawn-out word endings; leave those in.

### Check the result

- Machine: `coldopen silence <in point> <out point>` reports "silent" for every sound-cut edge you did not choose to
  place inside a sound.
- Machine: `coldopen check <cut>` gives no "falls inside a sound" warning that you cannot explain.
- Machine: after `coldopen sound <cut>`, `coldopen asr-check out/<cut>_mix.wav --cut <cut>` loses no caption line
  that is heard in the dialogue stem, and hears no stray word at the end of a shot. `coldopen-verify` covers this
  check and its pass mark.
- Owner only: whether each cut sounds natural, whether a breath or tail is clipped, whether the pace is right. Give
  them `out/<cut>_mix.wav` and a list of the cuts you are unsure of, with their times in the cut.

For times in the cut, run `coldopen timeline <cut>`. It prints every item with its start and end in the finished
piece (as minutes:seconds), its source range and its view, then the total length and frame count. A source second `s`
inside a shot is heard at that shot's start plus (s − in) / speed.

### Pitfalls

- `coldopen silence` answers "not silent (-23 dB); pick a time inside the pause". The time you gave lies in a sound.
  Take a time from the middle of a pause listed by `coldopen pauses`.
- `coldopen silence` looks 1.6 s each way. A longer pause is reported cut short at the far side. Notice: the interval
  ends exactly 1.6 s from your time. Do: give a time near the edge you need.
- `coldopen pauses` finds no pause where you can see a gap between words. There is noise or music under the speech,
  or the gap is shorter than 0.18 s. Try `--threshold -32`, then `--min 0.05`. `coldopen silence` takes `--threshold`
  too (its default is −36); give it the same value.
- An edge between −38 and −30 dB gets the short fade but no warning from `check`. Do not rely on a clean `check`
  alone; confirm edges with `coldopen silence`.
- The same source seconds are used twice in one cut. Captions and overlays there land on the first use only.
- You splice words into a sentence the speaker did not say. The tool will not stop you. Do not remove a word that
  changes the meaning unless the owner asked for it.

## Stage 3: Run check and treat each warning

```
coldopen check <cut>
```

Without a name it checks every edit list in `edit/`. An ERROR stops every build; fix it. The message names the item
and suggests the nearest name for a misspelled field. A warning is a prompt to look or listen, not an error.

| Warning | What to do |
|---|---|
| The in or out point "falls inside a sound" (above −30 dB) | Move it into the nearest pause with `coldopen silence`. If the cut is meant to be there (a mid-sentence splice, an out point with `mute_tail`), keep it, write a `note`, test it with the recogniser, and put it on the owner's listening list. |
| A shot lasts under 0.4 s (after `speed`) | It reads as a flash. Join it to a neighbour by making the ranges touch and using one `show`, or drop it. |
| Zoom "is unusual" | A value is outside 0.9 to 1.6, or mistyped. Use 1.0 to 1.15. |
| A caption is over 42 characters | Split it into two captions at a clause boundary. |
| A highlighted word "is not a word of the text" | An entry in `hi` must equal one space-separated word of `text` exactly, with any punctuation attached to it. |
| `fadein` or `gain_db` "is ignored here", or `beat` differs from the shot before | The shot continues the sound of the shot before it. Move the field to the first shot of the piece, or make a real sound cut there. |
| `mute_tail` "is ignored here" | The sound continues into the next shot. Move it to the last shot of the piece. |
| A wide shot "falls in a keep_clear range" | A wide shot shows the whole frame, so the burned-in graphic will be visible. Use another view there, or accept it after looking at a still. |
| The score has no `credit`, or a cue level is above −6 dB | See `coldopen-music`. |

The level warnings appear only when `work/audio48k.wav` exists. Errors you may meet beside misspelled fields: a
per-shape `show` or `card` that does not name every shape, a `card_background.crop` outside the frame, a music file
that is not 48 kHz stereo, and a cue whose last bar lies beyond the end of the track.

## Stage 4: Keep the picture alive without cutting the sound

### Purpose

A long line in one unchanged view looks static. Change the view inside the line while the sound runs on.

### Steps

1. Pick the moment: a clause boundary, the word the other person reacts to, or the start of the key phrase. A word
   time from `coldopen words` is exact enough here, because no sound is cut.
2. Split the shot there. The first shot's out and the second shot's in are the same number.
3. Give the two shots different `show` values. Keep `beat`, and keep `fadein` and `gain_db` on the first shot of the
   piece and `mute_tail` on the last; `check` warns when one is left where it is ignored.
4. Set `zoom`. To make a jump cut in one view read as one move, start each shot at the zoom where the last one ended
   (`[1.0, 1.02]`, then `[1.02, 1.04]`). To make it read as a deliberate punch-in, jump the value.

### Pitfalls

- A new view at every jump cut tires the eye. Notice: more view changes than sentences. Do: several jump cuts inside
  one view are fine; on one job, five changes of view over one long speech worked.
- The two numbers differ in the last digit, so the join becomes a sound cut with fades. Notice: `check` usually warns
  that both edges fall inside a sound. Do: copy the number.
- Face positions are kept per cut in `work/<cut>/faces.json` and refresh by themselves: a shot is looked at again
  when it is new, when its `src` changed, or when the set of speakers changed. A changed `zone` of an existing
  speaker is not noticed; delete the file after that (`coldopen-picture`).
- Motion cannot be judged from one still. `coldopen-picture` covers stills and strips; the owner judges the result.

## Stage 5: Captions

### Steps

1. Write one caption per short clause: what is said, in the language it is said in, without the fillers.
2. Take `s` from the first word's start and `e` from the last word's end, as `coldopen words` prints them.
3. Put the one word that carries the clause in `hi`: a number, a name, the word the sentence turns on. Many captions
   need no highlight. More than one weakens it.
4. Keep each caption inside one piece of sound. A caption is cleared at the next sound cut.

### Rules

- At most 42 characters. A longer one cannot be read at speaking pace. Layout into one or two lines is automatic; do
  not put a line break in `text`.
- Words appear one after another at speaking pace, so word order on screen must match the speech.
- A caption whose time is not inside any shot is an error. After a re-cut, a caption for a removed word must go too.
- For a list or for numbers that the speaker counts off, an overlay may serve better than captions; see
  [format-reference.md](format-reference.md).

### Ask or tell the owner

The recogniser mishears names and terms, and you may not know the language well. Ask the owner to read every caption.
Ask before translating captions into another language.

## Stage 6: A faster version

1. Copy the edit list to a new name, for example `edit/<cut>F.edl.json`.
2. Set `"speed"`. A value near `1.14` is hardly noticed and worked on one job; start there.
3. Change nothing else for the speech: all times stay in source seconds, and captions follow.
4. Black pauses and cards shorten too. Check that each card can still be read, and raise `black` where it cannot.
5. Music keeps its own speed, so its cues no longer fit the cuts. Re-fit them with `coldopen-music`.
6. Run `coldopen check`: the 0.4 s rule is applied after the speed-up. To save more time, remove pauses and fillers
   (Stage 2) before raising the speed further.

Only the owner can say whether the faster speech still sounds natural.

## Keep the reasons in the file

`comment`, `note`, `why`, `title` and any name ending in `_note` are allowed on every object. Write a `note` on every
value that is not a default: a `fadein`, a `mute_tail`, a `gain_db`, a long pause left in, a warning you accepted.
Keep notes that are already there when you change a cut. The next editor, human or agent, needs to see why a value is
what it is.

## Ask or tell the owner

- Ask: natural or tight pauses; whether a faster version is wanted; any word they want removed.
- Tell: every cut that falls inside a sound, every use of `fadein`, `mute_tail` and `gain_db`, and every word or
  filler you removed, each with its time in the cut (`coldopen timeline <cut>`), so they can listen to exactly those
  places.
