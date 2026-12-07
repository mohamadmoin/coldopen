# Fitting speech to bars without splicing the music

The music is never cut inside a phrase to make it fit. The speech is fitted instead: you size the pauses between
phrases, or choose a speed, so that two story points are a whole number of bars apart. Then one bar line is pinned to
the first point with `sync`, and the second point lands on its bar line with no splice.

Use this when two events of the story should each fall on a musical event: for example, the first word of a passage on
the bar where the theme starts, and its key word on the bar where the track itself drops.

The tool has no command for this arithmetic. Do it by hand, or write a short script of your own for the project.
`coldopen timeline <cut>` gives the output times it needs: where every item starts and ends in the finished piece.

## Terms

| Term | Meaning |
|---|---|
| `bar` | `score.bar`: the length of one bar in seconds. |
| `speed` | The edit list's `speed` (1.0 if not set). |
| A, B | The two story points. Each is the first sound of a word, as a source time. |
| N | Whole bars wanted from A to B. |
| phrase | A stretch of speech between two pauses that becomes one shot. |
| voice start, voice end | The first and last moment of sound of a phrase, in source seconds. |
| lead | Source seconds kept before a voice start. tail: source seconds kept after a voice end. |
| `g` | The pause between two ordinary phrases. Each side gets `g / 2`. |

Two rules of the timeline are used all the time (`coldopen timeline <cut>` prints their result for a written cut):

- An item's length in the cut is its source length (or its `black` length) divided by `speed`. Black pauses are
  divided by `speed` too.
- An item starts at the sum of the lengths of all items before it. A source time `s` inside a shot is heard at
  `start of the shot + (s - in point) / speed`.

## A. Size the pauses

**Step 1. Measure the phrases.** For every pause between A and B, and a little beyond, get its exact edges:

```
coldopen pauses 1300 1340
coldopen silence 1306.4 1309.9 1313.2
```

`pauses` lists the pauses in a range. `silence` gives the exact interval around a time that lies in a pause. The start
of that interval is the voice end of the phrase before. Its end is the voice start of the phrase after.

**Step 2. Decide what is dropped.** A filler word at the start of a phrase is dropped by using the next word's voice
start. A long "eh" is dropped by ending one shot before it and starting the next at the next word. Each drop is a
change to the speaker's words: list them for the owner. How to choose cut points is in `coldopen-edit`.

**Step 3. Mark the sides that must not move.** Most sides of most pauses are free. Some are fixed:

- A cut into the middle of continuous speech: the in point is where it is.
- A word that has no lead-in of its own gets a full stop before it: a fixed tail on the phrase before. 0.22 s worked on
  one job.
- A soft last word keeps a slightly longer tail. 0.115 s worked on one job.
- A small fixed lead before the first word of a passage (0.08 s on one job) and before the key word (0.12 s).
- A pause that is the speaker's own and carries meaning stays whole. Keep it inside one shot; it then counts as part
  of that phrase's voiced length.

**Step 4. Solve for `g`.** Between A and B, add up:

- `S`: the voiced length (voice end minus voice start) of every phrase from A's phrase to the phrase before B's.
  When A is not at a voice start, count A's phrase from A.
- `F`: all fixed leads and tails between A and B, including the lead before B. Add the source length of any black
  pause between them.
- `n`: the number of free sides. Every pause has two sides; do not count the fixed ones.

Then:

```
target = N x bar x speed            (source seconds from A to B)
g      = 2 x (target - S - F) / n
```

**Step 5. Judge `g`.** It must sound like a breath, not like a splice and not like a hesitation.

- On one job, 0.165 s was kept and gave a fast, tight passage. 0.10 s was judged too short. Pauses had been 0.3 to
  0.45 s before the fit.
- `g` too small: make room. Drop one more filler, shorten a fixed tail or lead a little, or use N + 1 bars.
- `g` too large (above about 0.45 s): use N - 1 bars. If the music allows, start the cue one bar into its phrase.
- Try N - 1, N and N + 1 and compare the three values before choosing.

**Step 6. Write the shots.** For each phrase:

```
in point  = the fixed in point, or voice start - g / 2
out point = the fixed out point, or voice end + the fixed tail, or voice end + g / 2
```

Round to 0.001 s. Two ordinary phrases are then exactly `g` apart. Rounding leaves an error of a few milliseconds over
the whole span; on one job it was 5 ms over eight bars.

**Step 7. Pin what follows B.** To put the final cut M whole bars after B:

```
needed    = M x bar x speed                     (source seconds from B to the final cut)
fixed     = the source lengths of every piece after B that cannot change, counted from B
last shot = needed - fixed                      (the length of the one shot you may adjust)
```

Set that shot's in point so that it has this length. Then check the breath it leaves before its first word. On one job
this gave 0.64 s, which was fine.

**Step 8. Pin the music.** In the cue, set `sync.item` to the shot that holds A, `sync.edge` to `"t0"`, `sync.bar` to
the bar that A should fall on, and `sync.offset` to that shot's lead divided by `speed`. The bar line then sounds on
the first sound of the word, not on the cut just before it.

**Step 9. Update what depends on the times.** Captions of dropped words go. Captions on either side of a removed sound
are split so that each lies inside a shot. `clarity` ranges must still lie inside a shot. Run `coldopen check <cut>`.

### A small example

`bar` is 2.4 s, `speed` is 1.0, and the track's theme starts at bar 24 and drops at bar 32, so N = 8 and the target is
19.2 s. There are six phrases from A to the phrase before B: six pauses, twelve sides. Two sides are fixed: a 0.22 s
tail before a cut-in word and a 0.12 s lead before B. So `F` = 0.34 and `n` = 10. The voiced lengths add up to
`S` = 17.30 s.

```
g = 2 x (19.2 - 17.30 - 0.34) / 10 = 0.312 s
```

That is a relaxed pace. With N = 7 the target is 16.8 s and `g` would be negative: it does not fit. So N = 8 it is,
or drop a phrase and try N = 7 again.

## B. Choose a speed that keeps the fit

Picture and speech can run faster while the music keeps its tempo. Choose the speed from the bars, not from a
percentage.

**Step 1. Choose the speed.** A stretch that lasts N bars at normal speed lasts `N / speed` bars. So:

```
speed = N / (N - k)        for a small whole number k
```

With N = 8 and k = 1 the speed is 8/7 = 1.142857, and each eight-bar stretch becomes exactly seven bars. An owner who
asks for "about 20 % faster" gets the nearest speed that keeps the fit; say so. Copy the edit list to a new name (for
example `edit/teaser_fast.edl.json`) and write `"speed": 1.142857` into the copy.

**Step 2. Re-pin every cue by dropping bars.** Each N-bar stretch is now k bars shorter. Take the bars out where the
music allows:

- Start the cue k bars into its phrase: add k to `from` and to `sync.bar`.
- Or end it earlier: lower `to`. A half bar (`3.5`) is allowed where the half bar is a strong beat of the metre.
- Keep `ref` inside the bars that still play.
- Divide every `sync.offset` by the speed. A lead of 0.08 s becomes 0.070 s.

Check each choice on the spectrogram picture: the new first bar must still be a clear entrance.

**Step 3. Re-time the stretches that were not N bars.** A stretch of 3 bars becomes 3 x 7/8 = 2.625 bars: no bar line.
Bring it to a whole number K:

```
needed = K x bar x speed                               (source seconds)
breath = needed - (every fixed piece in the stretch)
```

Trim fixed pieces first (a filler, a long pause inside a line). The one pause you leave free takes what remains. Guard
it: on one job the breath had to be between 0.2 and 0.6 s, and came out at 0.39 s. Outside the guard, change what is
trimmed, or change K.

**Step 4. Remove captions of dropped words, then check.** `coldopen check teaser_fast`.

## Check the fit

After `coldopen sound <cut>`:

1. Run `coldopen timeline <cut>` and read the start of the shot that holds A and of the shot that holds B. For a
   point inside a shot, add `(s - in point) / speed`.
2. Open `out/<cut>_cue_sheet.json`. Each cue lists `barlines`: the output time of every whole bar line it plays.
3. A and B must each be within about 0.01 s of their bar line. On one job the three pinned events matched to 5 ms.
4. Run the recogniser on the mix (`coldopen-verify`). Shorter pauses and a faster speed both make words harder to
   catch.

What this cannot tell you:

- The tool has no command that measures where a word starts in the finished mix. The times hold by construction. On
  one job, sped-up words were measured within 5 ms of where the timeline put them.
- At a higher speed the recogniser may mishear a word even on the dialogue stem. It then cannot judge that spot. Give
  the owner the output time and ask them to listen.
- Whether the pauses feel natural, and whether the events feel in time with the music, is for the owner's ears.

## Tell the owner

- Which words and pauses were removed to make the fit, with source times.
- The pause length you ended with, and that it came from the music, not from taste.
- The speed you chose and why it is not a round number.
- The two or three output times where speech meets a musical event, so that they can listen there first.
