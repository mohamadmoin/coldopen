---
name: coldopen-picture
description: Covers framing, picture quality and on-screen text for a coldopen teaser - choosing views (one speaker, two panels, wide shot), fixing face framing, designing the vertical shape, upscaling and colour grade, captions, big words and numbers, cards and logo, and checking finished frames with stills. Use it when setting or fixing how a cut looks, before a full render.
---

# Picture: framing, quality and text

## Purpose

Decide what is in the frame in every shot, keep the picture at least as good as the source, and put readable text on
it. You cannot watch video. You can look at single finished frames. This skill says which fields to set, which frames
to look at, and what to fix when a frame is wrong.

Limits to know first:

- There are two shapes: `16x9` (1920×1080) and `9x16` (1080×1920). Panel sizes, text sizes and text positions are
  designed for these two only and cannot be changed in the project files.
- At most two speakers can be shown side by side.
- Speakers are told apart by where they sit in the frame. This suits a fixed camera. It does not suit a camera that
  pans or a show that cuts between cameras.

## When to skip

- The edit list does not exist yet. Choose the lines first (`coldopen-story`, `coldopen-edit`).
- The owner asked for a change to sound only (`coldopen-voice`, `coldopen-music`).
- You only need a quick draft to judge timing. Give every shot a `show`, skip the rest, and render with `--draft`
  (`coldopen-verify`).

## Before you start

- `project.json` has `source` and a `zone` for every speaker (`coldopen-source`).
- `coldopen check <cut>` reports 0 errors.
- `coldopen setup` has been run once. It downloads the face model, the upscaler and the default font.
  `coldopen doctor` says what is missing.
- All field names are in the format reference (`format-reference.md` in the `coldopen-edit` skill). A field that is
  not listed there is an error.
- `stills` and `strip` take **output seconds** (time in the finished cut), not source seconds. `coldopen timeline <cut>`
  prints every item with its start and end in the finished piece, its source range and its view. It prints
  minutes:seconds, so `1:12.30` is output second 72.3. A source second `s` inside a shot is at that shot's start plus
  `(s - in) / speed`.

## Steps

### 1. Choose a view for every shot

`show` on each shot says who is in the picture.

| `show` | Picture | Use it when |
|---|---|---|
| `"a"` (a speaker id) | That speaker, full frame | One idea that needs room; a long thought; a reaction worth seeing alone |
| `["a", "b"]` | Two rounded panels: side by side in 16:9, stacked in 9:16 | Two people talking to each other: question and answer, a quick exchange |
| `"wide"` | The real wide shot | Rarely: the opening, or a moment when the thought opens up |
| `{"16x9": ..., "9x16": ...}` | A different view per shape | A view that works in one shape only. Always give both shapes; `check` reports an error otherwise |

```json
{"id": "q1", "src": [812.40, 815.10], "show": ["a", "b"], "zoom": [1.0, 1.02]},
{"id": "q2", "src": [815.10, 821.70], "show": "a", "zoom": [1.0, 1.03]},
{"id": "q3", "src": [823.05, 829.30], "show": "a", "zoom": [1.03, 1.06]},
{"id": "q4", "src": [829.30, 836.00], "show": {"16x9": "wide", "9x16": ["a", "b"]}, "zoom": [1.06, 1.0]}
```

- **Why panels and not fake camera moves.** Cutting deep into one frame to imitate several cameras enlarges the picture
  far more (2.4 to 3.9 times on one job) and looks worse than the source. Panels show both people at a moderate
  enlargement and do not pretend there was a second camera. Do not add letterbox bars.
- **One view per thought.** Do not change the view at every cut. Keep a view while one thought lasts; change it when
  the other person starts, or when the thought turns.
- **Change the view without cutting the sound.** Two shots whose source ranges touch (`q1` ends at 815.10 and `q2`
  starts at 815.10) share one continuous piece of sound. Split a shot this way when the answer starts inside a
  continuous stretch, or to open up to the wide shot. Put the split at the start of a sentence.
- `show` does not have to be the person speaking. A listener's face can be the picture.
- The order of the two ids in a list normally has no effect: panel order comes from `two_up` in `project.json`. Only speakers that `two_up` does not name take the order written in `show`.

### 2. Add a slow zoom

`zoom` is `[start, end]` magnification, linear over the shot. The crop shrinks around the face (or around
`wide.anchor` for the wide shot), so the face stays in place.

- Stay between 1.0 and 1.15. Move a few hundredths per shot: `[1.0, 1.03]`.
- Never go below 1.0: the picture has no pixels outside the crop and the edges smear.
- Inside one view, chain the zoom across jump cuts: each shot starts where the last one ended (`q2` and `q3` above).
  Start again at 1.0 when the view changes.
- A wide shot can pull out instead: `[1.06, 1.0]`.
- One small step up (for example from 1.01 to 1.06) at a cut can mark a key line. Use it once.
- Zoom enlarges the picture further, so it costs sharpness. `coldopen check` warns outside 0.9 to 1.6.

### 3. Look at one still of every view, in every shape you are going to render

```
coldopen stills teaser 16x9 1.0 6.5 14.2 22.8
coldopen stills teaser 9x16 1.0 6.5 14.2 22.8
```

Write the times with spaces between them. `stills` and `frame` accept commas too, but PowerShell splits an unquoted
comma list. The files are written to `work/<cut>/stills_<shape>/` as `t0006.50.jpg`. Open them and look. A still of the same time
replaces the earlier file, so look at the old one first if you want to compare. The first run also finds the faces
(step 4), so it takes longer.

### 4. Fix the framing

How faces are found: each shot is sampled three times a second. In each sample, the largest face whose centre lies in
a speaker's `zone` is that speaker. Faces narrower than about 4 % of the frame width are ignored (people in the
background). The median position and width over the shot are used, so the crop does not move during a shot. The crop
is sized from the face width, so a face has the same size on screen in every shot.

The result is kept in `work/<cut>/faces.json`. Each shot id holds the `src` it was measured on and, under `faces`,
`[centre x, centre y, width]` for each speaker, or `null` when no face was found:

```json
{"q2": {"src": [815.1, 821.7], "faces": {"a": [412.0, 301.5, 86.0], "b": null}}}
```

For `null`, the speaker's `face` from `project.json` is used, or else the middle of the zone. Read this file: every
`null` is a shot to look at.

**The file refreshes itself, with one exception.** A shot is looked at again when it is new, when its `src` changed,
or when the set of speakers changed. A changed `zone` of an existing speaker is not noticed: delete
`work/<cut>/faces.json` by hand after that. `coldopen clean` keeps the file.

```json
"speakers": {
  "a": {"role": "guest", "zone": [0, 640], "looks": "right"},
  "b": {"role": "host", "zone": [640, 1280], "looks": "left", "face": [900, 310, 80]}
},
"two_up": {"16x9": ["a", "b"], "9x16": ["b", "a"]},
"wide": {"crop": [40, 30, 1200, 675]},
"keep_clear": [{"from": 1510.0, "to": 1542.0, "max_y": 570}]
```

| What the still shows | Likely cause | Fix |
|---|---|---|
| The wrong person, or the same person in both panels | A zone is wrong or two zones overlap | Read the columns off `coldopen frame <time> --grid` (source seconds; saved in `work/frames/`). Fix `zone`. Delete `faces.json` |
| A poster, a screen or a person behind is framed | A larger face lies in the zone | Narrow the `zone`. Delete `faces.json` |
| Head cut off or face far from the middle, in one shot only | No face found (`null`); the fallback position is wrong | Set `face` to `[centre x, centre y, width]` read from a grid frame of that shot |
| The speaker is pressed against the side they look towards | `looks` is wrong | Set `looks` to the side they face. The crop leaves room on that side |
| Panels in the wrong order | `two_up` | Set it per shape: left to right for `16x9`, top to bottom for `9x16` |
| A banner or name strap of the source is in the frame | No `keep_clear` for those source seconds | Find the times (`coldopen region-changes`, see `coldopen-source`). Add `{"from", "to", "max_y"}` |
| Chin cut off in a shot that has `keep_clear` | The banner sits too high for this view | Use another view, or move the shot off the banner's time |
| The wide shot shows a frame edge, a black bar or clutter | Default wide crop is the largest centred 16:9 rectangle | Set `wide.crop` to a 16:9 rectangle `[x, y, width, height]` |
| A face is too small | Face size on screen is fixed by design | Hold a constant zoom, for example `[1.06, 1.06]`. A face cannot be made smaller |

Things `keep_clear` does not do: it only keeps crops above a row, so it cannot hide a graphic at the top or the side.
It applies to the whole of any shot that overlaps its time range. It does not apply to the wide shot, which shows the
whole frame; `coldopen check` warns when a wide shot falls in a range. For a banner during a wide shot, change
`wide.crop` or use another view there.

With three or more people in the room, show them alone or two at a time. `two_up` names exactly two people, but every
speaker named in `show` gets a panel: one that `two_up` does not name comes after the one it names. Leave `two_up` out
to have every pair go left to right by zone.

### 5. Design the vertical shape

The vertical shape is its own layout, not a crop of the horizontal one. Look at every view in `9x16` separately.

| | `16x9` | `9x16` |
|---|---|---|
| Two speakers | Two panels side by side | Two panels stacked. `two_up` decides who is on top |
| One speaker | Full frame | Full frame, from a narrow upright slice of the source. This is the largest enlargement in the whole cut: check sharpness here first |
| Wide shot | Full frame | A 16:9 band across the middle, over a blurred, darkened copy of the picture (`wide.fill`) |
| Captions | Low in the frame | Single view and wide shot: about two thirds down. Two panels: on the seam between the panels |
| Big words and numbers | Words left of centre, numbers right of centre | Both near the top, centred |
| Topic card | `topic` on one line | `topic_lines`: the topic broken into two lines |

- The band of the wide shot is small in the vertical shape. Where the wide shot carries a long stretch, use two panels
  there instead: `"show": {"16x9": "wide", "9x16": ["a", "b"]}`.
- Who is on top is a choice. On one job the host was on top and the guest below. Ask the owner.
- The last card can differ by shape: `"card": {"16x9": "end", "9x16": "out"}`.
- A two-line caption on the seam can touch the hair of the lower speaker. Look at a still of the longest caption.

### 6. Set the quality

Choose from the table under "Options and how to choose" below. Use drafts while the edit still changes (the owner
watches a draft first), and the default (upscaling with the cache) for the full render, if the disk has room.

### 7. Set the colour grade, carefully

All grade fields default to "no change". Leave them alone unless a still shows a problem.

1. Make stills of each speaker, the wide shot and the brightest shot. Look for three things: a bright area with no
   detail (a white shirt, a window), a colour cast on something that should be white or grey, a flat picture.
2. Change one field at a time, in small steps, and look at the same still again.
3. Stop when the picture looks natural. Do not grade for mood: a cool, desaturated look (saturation 0.72 on one job)
   was read by the owner as grey and worse than the source.

```json
"grade": {"highlight_knee": 0.74, "highlight_amount": 0.9, "saturation": 1.08, "gains": [0.975, 0.975, 1.0],
          "contrast": 1.09, "pivot": 0.42, "lift": 0.012, "warm_saturation": 0.05, "warm_gains": [-0.05, 0.0, 0.035]}
```

These values worked on one job (footage with a green cast and a white shirt close to clipping). Start near them only if
your stills show the same problems. `gains` and `warm_gains` are in the order **blue, green, red**.

`look.warmth` in the edit list moves the grade over time, between 0 and 1. It does nothing unless the grade has
`warm_saturation` or `warm_gains`. Keep it a small shift on top of natural colour:

```json
"look": {"warmth": {"start": 0.25, "steps": [{"at": "q3", "to": 1.0, "over": 3.0}]}}
```

You see colour only through JPEG stills. Tell the owner that colour is theirs to judge on their own screen.

### 8. Put text on screen

```json
"captions": [
  {"who": "b", "s": 812.52, "e": 814.90, "text": "so what changed your mind", "hi": ["changed"]}
],
"overlays": [
  {"type": "word_list", "items": ["m2"], "words": [["cost", 840.12], ["speed", 841.05], ["trust", 842.30]], "suffix": "?"},
  {"type": "numbers", "unit": "percent", "values": [{"n": "40", "s": 861.20, "e": 862.05, "hold": 0.4}]}
],
"cards": {"show": "The Example Show", "topic": "Why small teams win", "topic_lines": ["Why small", "teams win"],
          "episode": "Episode 12", "cta": "Watch the full episode", "where": "example.com/show"}
```

All times are source seconds.

- **Captions** appear word by word at speaking pace, so the piece can be followed with the sound off. Write the words
  that are said, not a summary. One short clause per caption, at most 42 characters. A caption takes one line, or two
  when it is too wide; there is no third line. It is cleared at the next sound cut and is not drawn over black.
- **Highlight** (`hi`) gives a word the accent colour. Highlight one or two words that carry the meaning. Each entry
  must equal one space-separated word of `text` exactly, with its punctuation.
- **`word_list`** shows a spoken list one big word at a time. Each word appears just before it is said and is replaced
  by the next; the last one stays until the last shot named in `items` ends. Use it for three or more parallel items.
- **`numbers`** shows a big numeral with a small unit while the number is spoken. Use it only when the number is the
  point of the line.
- **Cards** sit on black pauses: `{"id": "k1", "black": 1.9, "card": "topic"}`. `topic` (show name and topic) comes
  early, after the hook. `end` (show, topic, episode, logo) closes an opening highlight. `out` (call to action, where
  to watch, logo) closes a teaser posted elsewhere. Lines fade in during the first second and out in the last quarter
  second, so a card under about 1.5 s cannot be read. 1.9 s for the topic card and 3.2 s for the last card worked on
  one job. `speed` shortens cards too.
- **Logo** (`brand.logo`) appears on the `end` and `out` cards only, with rounded corners. It is drawn as a square:
  a non-square image is cropped to its centre square, so give a square image if its sides matter.
- **Direction.** `"direction": "rtl"` lays words out right to left and puts a numeral on the right of its unit. A word
  that mixes Latin and right-to-left letters is handled.
- **Fonts and colours.** `brand.fonts` names three fonts: `text` (small lines), `strong` (captions and titles) and
  `display` (big words and numbers). `dir` is a folder of font files in the project. The default font covers Latin,
  Persian and Arabic letters; for any other script, supply a font. `brand.colours` sets `text`, `accent`, `soft` and
  `background` as `"#RRGGBB"`. Use one accent colour and make sure it stands out from the footage.

```json
"direction": "ltr",
"brand": {"fonts": {"text": "Example Sans Medium", "strong": "Example Sans Bold", "display": "Example Sans Black", "dir": "fonts"},
          "colours": {"text": "#F7F7F7", "accent": "#FFC83D", "soft": "#D1D6CC", "background": "#0A0B09"},
          "logo": "brand/logo.png"}
```

What makes the text readable: short lines, big type (built in), one accent colour, text in the audience's own script,
and nothing behind it that matters. Text sizes and positions are fixed. To move text off a face, change the view.

When not to add text:

- No big words or numbers over a face. In a two-panel shot they land on a face in both shapes. Give the whole list or
  number to a shot of one speaker. In 16:9 the list sits left of centre and the number right of centre, so a list fits
  a speaker with `"looks": "left"` and a number fits a speaker with `"looks": "right"`.
- No name strap. The tool has none, and a modest teaser does not need one. If the owner wants names, the cards can
  carry them.
- No overlay for a list of two, or a number said in passing.
- No caption that repeats what a big word or number already shows at that moment. Check the still and keep one.

### 9. Check by eye

`coldopen strip <cut> <shape> <time>` makes eight frames, a twelfth of a second apart, from the given output second.
The files are in the same folder, named `s0041.20.jpg` and so on. Use it where something moves: a caption coming in,
each word of a list, a number, a card's lines, a change of view.

```
coldopen stills teaser 16x9 0 1.0 6.5 14.2 22.8 31.0 58.3 91.3
coldopen strip teaser 16x9 41.2
```

Always look at, in **every shape you are going to render**:

- every view once (each speaker alone, two panels, wide), and every shot whose face was `null`;
- the first frame (time 0) and the last frame (a little before the end of the cut; a time at or past the end fails);
- every card, about one second after it starts;
- every overlay: each word of a list, each number, and the longest caption;
- every shot that overlaps a `keep_clear` range, and the first frame after each change of view.

Look for: a head cut off at the top or a chin at the bottom; a banner of the source in frame; text over a face or
running off the frame; panels in the wrong order; the other person's shoulder or hand in a single view; eyes closed
or a blurred face on the first frame; a soft face, or skin that looks drawn; a logo with its sides cut off; words in
the wrong reading order.

## Options and how to choose

Quality against time and disk:

| Setting | What it does | Cost |
|---|---|---|
| `"upscale": true` (default) | Enlarges the part of each frame a panel needs with a learned model before framing | Slow first render (minutes per shape; much longer without a GPU) |
| `"upscale": false` | Plain enlargement with sharpening | Fast. Softer faces |
| `"upscale_cache": true` (default) | Keeps every upscaled region in `work/upscaled` | About 4 GB per shape for a 90-second cut. The next render is about four times as fast |
| `"upscale_cache": false` | Keeps nothing | No disk use. Every render is a first render |
| `coldopen video <cut> <shape> --draft` | Half size, no upscaling, low bitrate. `mux` writes it to its own file, `out/<cut>_<shape>_draft.mp4`, which never replaces `out/<cut>_<shape>.mp4`. Without a flag `mux` joins the most recently rendered of the draft and the full render; `--draft` and `--full` force one | Fast. For checking the edit, never for delivery |

- Changing text, zoom or the grade reuses the cache. Changing a view, a zone or a shot's source needs new upscaling.
- `coldopen clean` deletes the cache, the rendered pieces, the stills, the frames saved by `coldopen frame` and the
  enlarged logo, and prints how much it freed.
- `stills` have no draft mode. They follow `upscale` in `project.json`.
- The biggest gain is a better source. If the source is 720p or a download from a video site, ask the owner for the
  original recording. Nothing else changes; every close-up becomes sharper.
- A trace of film grain, a soft vignette and a darker bottom (under the captions) are built in and have no setting.

## Check the result

What a machine can verify:

- `coldopen check <cut>` reports 0 errors. Read its warnings about caption length, highlights and zoom.
- `work/<cut>/faces.json` has an entry for every shot, and you have looked at each `null`.
- A face position that jumps between shots of one speaker, when the camera did not move, means the wrong face was
  picked in one of them.

What you can verify on stills: framing, panel order, text placement, banners, card layout.

What only the owner's eyes can judge: anything in motion (the zoom, how text pops in, how a change of view feels),
colour on their screen, whether the picture is sharp enough, and taste. Name these with times when you hand over
(`coldopen-verify`).

## Pitfalls

- **Stale face positions.** What goes wrong: a shot is framed on the wrong person or on empty space. New and re-timed
  shots are measured again by themselves, but a changed `zone` is not. Notice: it began after an edit to a zone.
  Do: delete `work/<cut>/faces.json` and run `stills` again.
- **Disk fills during a render.** What goes wrong: the upscale cache takes about 4 GB per shape. Notice: `video`
  prints the cache size when it ends. Do: `coldopen clean`, or set `"upscale_cache": false`.
- **Card text runs off the frame.** What goes wrong: card lines are never wrapped and `check` does not measure them.
  Notice: `stills` prints a warning that the card text is wider than the frame (during `video` the warning goes to
  the worker logs), and a still of the card shows it. Do: shorten the text (roughly 22 Latin letters fit a topic line
  in 16:9 and 14 per line in 9:16; this is an estimate), and use `topic_lines` for the vertical shape.
- **The logo loses its sides.** What goes wrong: a non-square logo is cropped to its centre square. Notice: a still of
  the last card. Do: supply a square image. The enlarged copy (`work/logo_<size>_<time>.png`) follows the logo file,
  so a replaced logo shows at the next still, and `clean` removes old copies.
- **A font is ignored.** What goes wrong: a name in `brand.fonts` does not match a font in the folder and another
  font is used without a message. Notice: letter shapes on a still. Do: use the font's exact name.
- **A highlight does nothing.** Notice: `check` warns. Do: make the `hi` entry equal the word exactly.
- **Warmth does nothing.** Notice: two stills look the same. Do: set `warm_saturation` or `warm_gains` in the grade.
- **Braces or backslashes in text.** What goes wrong: the text renderer reads `{`, `}` and `\` as commands. Do: leave
  them out of captions, overlays and cards.
- **Judging motion from stills.** A strip shows eight frames, not movement. Do: say plainly that motion was not seen.

## Ask or tell the owner

Ask:

- Is there a higher-resolution original of the recording?
- Who goes on top in the vertical two-panel view?
- The exact show name, topic line, episode line, call to action and address for the cards; the logo file; brand fonts
  and colours if they have them.
- In which script and spelling should borrowed words appear in captions?

Tell:

- Which frames you looked at, and that you saw frames, not motion.
- Any shot where the framing is a compromise (a banner avoided, a face position set by hand).
- What the render will cost in time and disk before you start a full one.
