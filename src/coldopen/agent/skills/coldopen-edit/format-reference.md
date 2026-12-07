# The project file and the edit list (format 1)

Two JSON files describe a teaser. `project.json` holds what is true of the source video and the show, and is written
once. `edit/<cut>.edl.json` holds one cut. Everything that is built (sound, stills, video) is derived from these two
files, so a change is made here and never in the output.

Rules that hold everywhere:

- **Times are seconds in the source video**, unless a field says otherwise. A caption at `3184.9` appears when the
  source's second 3184.9 is on screen, wherever that lands in the cut. `coldopen timeline <cut>` prints where every
  item lands in the finished piece.
- **Pixels are source pixels**, measured from the top-left corner of the source frame.
- A field that is not listed here is an error, so that a typing mistake is caught. `coldopen check` suggests the
  nearest name.
- Free text for people is allowed anywhere under the names `comment`, `note`, `why`, `title`, or any name ending in
  `_note`. Use them: an edit list that records why each choice was made can be changed by someone else.
- Run `coldopen check <cut>` after every edit. It explains each mistake in a sentence.

## project.json

Only `format` and `source` are required. `coldopen ingest` writes `source` for you.

| Field | Meaning | Default |
|---|---|---|
| `format` | Always `1`. | required |
| `source.file` | The video, relative to the project folder (or a full path). | required |
| `source.width`, `height`, `fps`, `duration` | Facts about the video. `fps` is a fraction, for example `[24000, 1001]`. The output has the same frame rate. | measured by `ingest` |
| `source.audio_gain_db` | Gain applied when the sound was extracted. `ingest` brings the sound to −16 LUFS so that level thresholds mean the same in every project. | measured by `ingest` |
| `languages` | Language codes of the speech, most used first, for example `["fa", "en"]`. Used as hints for transcription. | none |
| `direction` | `"ltr"` or `"rtl"`: the reading direction of on-screen text. | `"ltr"` |
| `speakers` | The people who appear, by a short id of your choice. See below. | none |
| `two_up` | For each shape, the order of the two panels when two speakers are shown: left to right in `16x9`, top to bottom in `9x16`. Example: `{"16x9": ["g", "h"], "9x16": ["h", "g"]}`. A speaker it does not name still gets a panel, after the named one. | speakers from left to right |
| `wide.crop` | The rectangle `[x, y, width, height]` used for the wide shot. Give it the shape of the output (16:9). | the largest centred 16:9 rectangle |
| `wide.anchor` | The point `[x, y]` (0 to 1) the wide shot zooms towards. | `[0.5, 0.45]` |
| `wide.fill` | In the vertical shape the wide shot sits in a band; this rectangle of the source is blurred behind it. | the centred 9:16 rectangle |
| `keep_clear` | Times when something is burned into the bottom of the picture. Each entry `{"from", "to", "max_y"}` keeps every crop above row `max_y` during those source seconds. It limits only how far down a crop may reach, and it does not change `wide` shots, which show the whole frame (`coldopen check` warns about one in a range). Find the times with `coldopen region-changes`. | none |
| `room_tone` | `[start, end]`: at least a second of the source where nobody speaks. It is looped very quietly under the dialogue so that pauses do not fall to digital silence. Set it whenever the source has a stretch of a second or more where nobody speaks; leave it out only when there is none. Take the range about 0.2 s inside the pause at each end. | no room tone |
| `card_background` | `{"at": seconds, "crop": [x, y, width, height]}`: a piece of the footage that is blurred and darkened as the backdrop of text cards. The crop must lie inside the frame. | the background colour |
| `brand.fonts` | `{"text", "strong", "display"}`: font names for small text, captions and titles, and big words and numbers. `"dir"`: a folder of your own font files, relative to the project. | Vazirmatn Medium, ExtraBold and Black (downloaded by `setup`; it covers Latin, Persian and Arabic letters) |
| `brand.colours` | `{"text", "accent", "soft", "background"}` as `"#RRGGBB"`. `accent` is the colour of highlighted words and numbers. | off-white, warm yellow, grey-green, near-black |
| `brand.logo` | An image shown on the closing cards. It is drawn in a square: a non-square image is cropped to its centre square, not stretched. | no logo |
| `grade` | The colour grade. See below. | changes nothing |
| `loudness` | Target loudness of the mix in LUFS. | `-14.0` |
| `upscale` | `true` enlarges the source with the learned upscaler before framing; `false` uses plain enlargement (much faster). | `true` |
| `upscale_cache` | `true` keeps every upscaled frame region in `work/upscaled`, which makes a second render about four times as fast and costs about 4 GB per shape for a minute and a half of video. `false` keeps nothing. `coldopen clean` deletes the cache. | `true` |
| `denoise` | `{"keep": 0.03}`: background noise is removed from the voices, and this share of the untouched sound is mixed back so the voices do not sound processed. `null` switches noise reduction off. | `{"keep": 0.03}` |

### speakers

```json
"speakers": {
  "g": {"role": "guest", "zone": [0, 620], "looks": "right", "face": [320, 290, 88]},
  "h": {"role": "host", "zone": [620, 1280], "looks": "left"}
}
```

| Field | Meaning |
|---|---|
| `zone` | `[left, right]`: the columns of the source frame this person sits in. Faces are told apart by where they are, so this suits a camera that does not move. Required. |
| `looks` | `"left"`, `"right"` or `"centre"`: which way the person faces. The crop leaves room on that side. Default `"centre"`. |
| `face` | `[centre x, centre y, width]` of the face, used for a shot in which no face is found. Default: the middle of the zone. |
| `role`, `name`, `transcript_label` | For people reading the file. `transcript_label` records which speaker number the transcript gave this person. |

### grade

All numbers default to "no change". `gains` and `warm_gains` are in the order blue, green, red.

| Field | Meaning |
|---|---|
| `highlight_knee`, `highlight_amount` | Brightness above the knee (0 to 1) is pulled down, more the brighter it is. Protects skin and windows. |
| `saturation` | 1.0 is unchanged. |
| `gains` | A multiplier per channel, to remove a colour cast. |
| `contrast`, `pivot` | Contrast around a mid-point. |
| `lift` | Added to everything. |
| `warm_saturation`, `warm_gains` | Added to `saturation` and `gains` in proportion to the cut's warmth (0 to 1), which the edit list can change over time. |

## edit/&lt;cut&gt;.edl.json

Only `format` and `items` are required.

| Field | Meaning | Default |
|---|---|---|
| `format` | Always `1`. | required |
| `items` | The shots and black pauses, in order. See below. | required |
| `speed` | Picture and speech run this many times as fast, without a change of pitch; music keeps its own speed. `1.14` is hardly noticed. | `1.0` |
| `captions` | Words on screen while they are spoken. | none |
| `overlays` | Big words and numbers. | none |
| `cards` | The texts of the title cards. | none |
| `look.warmth` | How warm the grade is, over time. | 0 |
| `score` | The music and its cues. | no music |
| `clarity` | Soft words under which the music briefly steps back. | none |

### items

A shot:

```json
{"id": "b3", "beat": "B", "src": [3199.37, 3202.62], "show": ["g", "h"], "zoom": [1.0, 1.03]}
```

A black pause, optionally with a card:

```json
{"id": "k1", "black": 1.9, "card": "topic"}
```

| Field | Meaning | Default |
|---|---|---|
| `id` | A short unique name. Captions, cues and warmth steps refer to it. | required |
| `src` | `[in, out]` in source seconds. | required for a shot |
| `show` | Who is in the picture: a speaker id (that person, full frame), a list of two ids (two panels), or `"wide"` (the real wide shot). It may differ by shape, and must then name every shape: `{"16x9": "wide", "9x16": ["g", "h"]}`. | required for a shot |
| `beat` | A label for a group of shots that belong together. Each beat's speech is brought to the same level. | one group |
| `zoom` | `[start, end]` magnification over the shot. `[1.0, 1.04]` is a slow push in. | `[1.0, 1.0]` |
| `black` | Length of a black pause in seconds. An item has either `black` or `src`. | |
| `card` | On a black pause: `"topic"`, `"end"` or `"out"`. It may differ by shape, and must then name every shape. | no card |
| `fadein` | Fade-in of the sound in seconds, for a cut that has to start inside a sound. | 0.045 in a pause, 0.015 otherwise |
| `mute_tail` | Silence the last so many seconds of the shot's sound (the picture stays), to remove a word that starts too early. | 0 |
| `gain_db` | Lift or lower this piece of speech by hand. | 0 |
| `audio` | `false`: the shot is silent and is ignored when times are mapped. | `true` |

**Shots whose source ranges touch share one continuous piece of sound.** `[10.0, 12.5]` followed by `[12.5, 14.0]`
is a change of picture with no cut in the sound. Any other join is a sound cut, and its two edges should sit in pauses:
`coldopen check` warns when one falls inside a sound, and `coldopen silence <time>` gives the exact pause.

A run of touching shots takes its sound settings from its ends: `beat`, `fadein` and `gain_db` are read from the
**first** shot of the run, and `mute_tail` from the **last**. On any other shot of the run they are ignored, and
`coldopen check` warns about each one.

### captions

```json
{"who": "h", "s": 3193.35, "e": 3195.05, "text": "what about AI in all this", "hi": ["AI"]}
```

`s` and `e` are when the line is spoken. Words appear one after another at speaking pace. Words listed in `hi` take the
accent colour. `who` is for people reading the file. A caption is cleared at the next sound cut and never overlaps
the next caption. Keep a caption to one short clause; over about 42 characters it cannot be read at speaking pace.

### overlays

A list shown one big word at a time, each appearing as it is said and replaced by the next:

```json
{"type": "word_list", "items": ["b1"], "words": [["residency", 3184.86], ["PhD", 3186.03]], "suffix": "?"}
```

`items` names the shot or shots it runs over; the last word stays until the last of them ends.

Big numbers with a unit:

```json
{"type": "numbers", "unit": "years", "values": [{"n": "100", "s": 3276.62, "e": 3277.45}]}
```

Each value may add `"hold"` (seconds to stay after `e`).

### cards

```json
"cards": {"show": "The Show", "topic": "What the episode is about", "topic_lines": ["What the episode", "is about"],
          "episode": "Episode 12", "cta": "Watch the full episode", "where": "youtube.com/@theshow"}
```

| Card | Shows | Use |
|---|---|---|
| `topic` | `show` (small, accent) and `topic` | Early, after the hook, to say what this is. |
| `end` | `show`, `topic`, `episode`, and the logo | The last card of an opening highlight: it hands over to the episode. |
| `out` | `cta`, `where`, and the logo | The last card of a teaser posted elsewhere: it says where to watch. |

`topic_lines` gives the topic broken into two lines for the vertical shape.

### look.warmth

```json
"look": {"warmth": {"start": 0.25, "steps": [{"at": "e1", "to": 1.0, "over": 3.0}, {"at": "f1", "to": 0.8}]}}
```

Warmth starts at `start`. At the beginning of the item named by `at` it moves to `to`, over `over` seconds (at once
if `over` is left out). What warmth does to the picture is set by `warm_saturation` and `warm_gains` in the grade.

### score

```json
"score": {
  "file": "music/track.wav", "title": "Track", "by": "Composer", "credit": "'Track' by Composer, CC BY 4.0, composer.example",
  "bar": 3.375, "first_bar": 0.71,
  "cues": [
    {"id": "list", "from": 0, "to": 4, "sync": {"bar": 4, "item": "b4", "edge": "t0", "offset": -0.02},
     "end": "ring", "level": -20.0, "ref": [0, 4], "lift": 0.0, "why": "its fourth bar line is the cut to the silent face"}
  ]
}
```

One piece of music is used in its own order and cut only on its bar lines. Each cue is a run of whole bars with one bar
line pinned to a cut in the picture; everything else about its timing follows from the music.

| Field | Meaning |
|---|---|
| `file` | A 48 kHz stereo WAV in the project folder (16, 24 or 32 bits), named relative to that folder. `coldopen music-wav <file>` makes one from any audio file. |
| `title`, `by`, `credit` | Written into the cue sheet. `credit` is the line the licence asks you to publish. |
| `bar`, `first_bar` | Length of one bar in seconds, and the time of the first bar line in the file. Measure them with `coldopen music-map` and confirm them on a `coldopen music-spec` picture: tempo detection can settle on the wrong grid. |
| cue `from`, `to` | The bars played, counted from the first bar line. Half bars are allowed (`3.5`). |
| cue `sync` | Bar line number `bar` is placed at the start (`"edge": "t0"`) or end (`"t1"`) of item `item`, moved by `offset` seconds. |
| cue `end` | How the cue stops. `"ring"`: the bar line's note sounds, then only its reverberation is left. `"cut"`: the phrase ends just before the next bar line and its reverberation hangs over the pause. `"button"`: the last notes play out in the clear and die away, for the final card. |
| cue `level` | How loud the music is against the speech, in dB, measured over the bars named in `ref`. Under talk, −18 to −25 is usual. |
| cue `ref` | `[from, to]`: the bars whose loudness `level` refers to. Use the bars that play under speech. |
| cue `lift` | dB the music comes up where nobody has spoken for about a second. |
| cue `soft_in` | Seconds of ease-in before the first bar line, for an entrance heard in the clear. |

`coldopen sound` prints, for every cue, when it enters and ends and how far it really sits under the speech, and
writes the same into `out/<cut>_cue_sheet.md`.

### clarity

```json
"clarity": {"ranges": [[3278.75, 3280.02]], "db": 11.0, "low_hz": 300}
```

For a soft word that the music would cover: during each source range the music gives up `db` decibels, but only between
`low_hz` and 6.5 kHz, where consonants live, so the music does not seem to dip. Defaults: 9 dB, 700 Hz.

## Shapes

`16x9` is 1920×1080 and `9x16` is 1080×1920. Layout numbers (panel sizes, caption position, text sizes) are designed
for these two.

The finished file of a shape is `out/<cut>_<shape>.mp4`. A draft (`coldopen video <cut> <shape> --draft`, then
`coldopen mux <cut> <shape>`) is written to `out/<cut>_<shape>_draft.mp4` and never replaces the finished file.
Without a flag, `mux` joins the most recently rendered of the draft and the full render; `--draft` and `--full` force
one.

## What `check` warns about

| Warning | Why it matters |
|---|---|
| A shot under 0.4 s | It reads as a flash. |
| A caption over 42 characters | It cannot be read at speaking pace. |
| A sound cut that falls inside a sound | It will click or clip a word. Move it into the nearest pause, or accept it and check by ear. |
| A highlighted word that is not in the caption | Nothing will be highlighted. |
| `fadein`, `gain_db` or another `beat` on a shot that continues the sound of the shot before; `mute_tail` on a shot whose sound continues into the next | The field is ignored there. Put it on the first (or, for `mute_tail`, the last) shot of the run. |
| A `wide` shot in a `keep_clear` range | A wide shot shows the whole frame, so the burned-in graphic will be visible. |
| Music with no credit line | Most free music requires one. |
| A cue louder than −6 dB against speech | The music will fight the voices. |

Errors stop every build. Besides unknown fields and missing files, `check` gives an error for a per-shape `show` or
`card` that does not name every shape, a `card_background.crop` outside the frame, a music file that is not 48 kHz
stereo, and a cue whose last bar lies beyond the end of the track.
