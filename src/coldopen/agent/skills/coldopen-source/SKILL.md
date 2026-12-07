---
name: coldopen-source
description: Prepares a coldopen project from a long talk video. Covers ingest, looking at the footage on gridded frames, filling project.json by hand (speakers, framing, room tone, brand), mapping burned-in graphics, and transcribing. Use at the start of a teaser or cold-open job, before any line is chosen, or when project.json or the transcript is missing or wrong.
---

# coldopen-source: get to know the source and prepare the project

This skill takes a long talk video (fixed camera, one or two speakers) and leaves a project that the later stages can
build from. It has four stages: ingest, fill `project.json`, map burned-in graphics, transcribe.

The order at the start is: `coldopen ingest <video>`; set `languages` (and `direction`) in `project.json`;
`coldopen transcribe`; then fill the rest of `project.json`. So after Stage 1, do step 6 of Stage 2 and then Stage 4,
and come back for the rest of Stage 2 and for Stage 3. `transcribe` prints a note when `languages` is empty.

You cannot hear the sound or watch motion. You work from measurements and still pictures. Say so to the owner at the
start, so they know what only they can judge.

Other skills cover the rest of the job: `coldopen-director` (the whole job and when to ask the owner),
`coldopen-story` (what to select), `coldopen-edit` (the edit list and cut points), `coldopen-picture`,
`coldopen-voice`, `coldopen-music`, `coldopen-verify`.

All commands run inside the project folder. From elsewhere, add `-C <folder>` after `coldopen`. A file named to
`transcribe --file`, `asr-check`, `music-wav`, `music-map` or `music-spec` is relative to the project folder either way.

| File at the end | Made by | Holds |
|---|---|---|
| `project.json` | `ingest`, then you | Facts about the source and the show |
| `work/audio48k.wav` | `ingest` | The sound: 48 kHz, mono, brought to −16 LUFS |
| `work/ingest/shots.json`, `work/ingest/contact.jpg` | `ingest` | Picture changes; a contact sheet |
| `work/frames/*.jpg` | `frame` | Source frames you asked for (`coldopen clean` deletes them) |
| `work/words.json`, `work/transcript.txt` | `transcribe` | Words with times and speakers; a readable transcript |

## Stage 1: Ingest

### Purpose

Record the facts about the video, extract its sound at a standard level, and list where the picture changes.

### When to skip

Skip it when `project.json` has `source` filled and `work/audio48k.wav` exists. Run it again if the video file changed.

### Before you start

- Run `coldopen doctor`. If it reports something missing, run `coldopen setup` and follow what it prints.
- Ask the owner which file is the full episode. Folders often hold finished cuts as well.
- The video can stay where it is; `ingest` records its path.

### Steps

1. Ingest the video. Scene detection reads the whole file, so this can take several minutes.

   ```
   coldopen ingest episode.mp4
   ```

2. Read what it prints: size, frame rate, length; the loudness and peak of the source and the gain applied; the
   number of cuts and smaller changes, with the first 60 listed.
3. Open `work/ingest/contact.jpg`. It tiles one small frame a minute, six to a row (one every few seconds for a video
   under 20 minutes; the step is printed). Tile number n, counted from 0, is near n times the step.
4. Open `project.json` and confirm that `source` is filled.

### Options and how to choose

- `--quick`: only the facts and the sound. Use it when you already have the picture changes and the contact sheet.
- `--gain <dB>`: sets the gain of the extracted sound yourself. Leave it out. The measured gain brings the sound to
  −16 LUFS, or as close as the peaks allow, so that level thresholds mean the same in every project.
- A second `ingest` keeps the `audio_gain_db` already in `project.json` and keeps everything you added by hand.

### What the picture-change list means

Each entry in `work/ingest/shots.json` looks like this:

```json
{"t": 49.13, "to": 49.13, "score": 0.412, "kind": "cut"}
```

- `kind: "cut"` (score 0.30 or more): a hard cut, usually to another camera or another scene.
- `kind: "smaller change"` (score 0.08 to 0.30): a re-framing (the camera zoomed or moved), a fade, or a large graphic.
- Detections less than two seconds apart are one entry, from `t` to `to`.

The list says that something changed, not what. Look at a frame from before and after each entry (Stage 2).
Re-framings matter because the faces sit elsewhere afterwards.

### Does the tool suit this footage?

Read `work/ingest/shots.json` before going on. A recording from one fixed camera has few or no entries of kind `cut`
after its opening. Many cuts all through the episode mean it was already edited between cameras: speakers can then
not be told apart by `zone`. Say so to the owner now and give them two options:

- show the plain picture: `"show": "wide"` on every shot;
- take shots only from stretches filmed by the fixed wide camera, and confirm each on a `coldopen frame` picture.

### Check the result

- Machine: `coldopen check` reports no errors for `project.json`. The length matches what the owner expects.
- Owner only: nothing at this stage.

### Pitfalls

- The wrong file was ingested (a finished cut, not the episode). Notice: the length is minutes, not close to an hour,
  or the contact sheet shows text cards. Fix: ingest the right file.
- A printed peak of 0 dBFS or more means the source is clipped in places. Nothing fixes that here. Tell the owner and
  ask whether a cleaner recording exists.
- "The video has no sound track": the tool cannot work with it. Ask the owner for a file with sound.

### Ask or tell the owner

Tell them the size, the frame rate, and that the output keeps the source's frame rate. Tell them every close-up is an
enlargement of the wide shot. A rough factor for one speaker in 16:9 is 260 divided by the width of the face in source
pixels. Ask whether a higher-resolution original exists.

## Stage 2: Look at the footage and fill project.json

### Purpose

Learn how many real camera angles there are, where each speaker sits, and what the room looks like. Write that into
`project.json`. Every view in the teaser is cropped from these facts.

### Steps

1. Save gridded frames. Times are source seconds, separated by spaces (commas are accepted too, but PowerShell splits
   an unquoted comma list). Take a frame from before and after every entry of the picture-change list, and three or
   more spread over the talk.

   ```
   coldopen frame 48 50 300 1500 2700 --grid
   ```

   The pictures go to `work/frames/` (the paths are printed). Open them. Grid lines are 160 pixels apart and carry
   their coordinates. Read positions between the lines by eye; expect to be right within about 20 pixels.
2. Decide what each picture change is: another angle, a re-framing, a graphic, or nothing that matters. Write down the
   stretches of source time that share one framing.
3. Fill `speakers`. Choose a short id for each person.
   - `zone`: `[left, right]` columns this person sits in. Put the border halfway between the two people. Zones must
     not overlap. Faces are told apart only by zone, so the zones must hold in every framing you will use.
   - `looks`: `"left"`, `"right"` or `"centre"`, the way the person faces. The crop leaves room on that side.
   - `face`: `[centre x, centre y, width]` of the face, read from the grid. It is used only for a shot in which no
     face is found. Take it from the framing that covers most of the talk.
   - `role`, `name`: for people reading the file.
4. Fill `two_up`: the order of the two panels, left to right in `16x9` and top to bottom in `9x16`. Side by side,
   keep the real seating order so the speakers face each other. Stacked, ask the owner who goes on top.
5. Set `wide.crop` only if the edges of the frame show something unwanted (a light stand, a permanent corner logo).
   It is `[x, y, width, height]` and must be 16:9: height equals width times 9, divided by 16. Leave out `wide.anchor`
   and `wide.fill` unless a still shows a problem; `coldopen-picture` covers them.
6. Fill `languages` (codes of the speech, most used first) and `direction` (`"ltr"` or `"rtl"`, the reading direction
   of the text that will be put on screen). Do this straight after `ingest`, before `transcribe`.
7. Set `room_tone` whenever the source has a stretch of a second or more where nobody speaks (two or three seconds are
   better); leave it out only when there is none. List long pauses ten minutes at a time:

   ```
   coldopen pauses 600 1200 --min 1.5
   coldopen pauses 600 1200 --min 1.5 --threshold -43
   ```

   The second command lowers the level that counts as silence. Lower it in steps of 3 dB until only a few pauses are
   left: those are the cleanest. Pick one and set `room_tone` to `[start, end]`: take the range about 0.2 s inside the
   pause at each end.
8. Set `card_background` if text cards should sit on a blurred piece of the room instead of a plain colour:
   `{"at": seconds, "crop": [x, y, width, height]}`. Choose a calm area with no face in it, inside the frame.
9. Set `brand` only with what the owner gives you: `colours` (`text`, `accent`, `soft`, `background` as `"#RRGGBB"`),
   `fonts` (`text`, `strong`, `display`, and `dir` for a folder of font files), `logo` (an image file in the project).
10. Leave `grade` out. See below.
11. Run the check and fix every error. It names the field and says what is wrong.

    ```
    coldopen check
    ```

```json
{
  "format": 1,
  "source": {"file": "episode.mp4", "width": 1920, "height": 1080, "fps": [25, 1], "duration": 2712.4,
             "audio_gain_db": 3.5},
  "languages": ["en"],
  "direction": "ltr",
  "speakers": {
    "g": {"role": "guest", "name": "Guest Name", "zone": [0, 930], "looks": "right", "face": [480, 430, 130]},
    "h": {"role": "host", "zone": [930, 1920], "looks": "left", "face": [1290, 470, 110]}
  },
  "two_up": {"16x9": ["g", "h"], "9x16": ["h", "g"]},
  "wide": {"crop": [60, 40, 1800, 1012.5], "note": "trims a light stand at the left edge"},
  "room_tone": [1630.3, 1632.9],
  "card_background": {"at": 1200.0, "crop": [1000, 80, 800, 600], "note": "the bookshelf behind the host"},
  "brand": {"colours": {"accent": "#FFC83D"}, "logo": "logo.png"}
}
```

### Options and how to choose

- **Grade.** Start with none: the default changes nothing. Add one only to correct a cast that is visible on frames
  (a wall or shirt that should be white is not) or that the owner points out. Then change little: `gains` are
  multipliers in the order blue, green, red, and values such as `[0.975, 0.975, 1.0]` are already a visible
  correction. Finished frames show the result; `coldopen-picture` covers the grade and how to check it.
- **`loudness`, `upscale`, `upscale_cache`, `denoise`.** Leave the defaults. `coldopen-voice` and `coldopen-picture`
  say when to change them.
- **Notes.** Any object may carry `note`, `comment`, `why` or a name ending in `_note`. Write why a value is what it is.

### Check the result

- Machine: `coldopen check` reports no errors. Zones and the `card_background` crop lie inside the frame, `room_tone`
  is at least a second long, the logo and font folder exist.
- Your eyes on stills: on a gridded frame from each framing, each face lies inside its own zone and nobody else's.
- Owner only: that the room tone range holds nothing but the room (no breath, click or laugh). Give them the two
  source times so they can listen. That names are spelled right. That brand colours and logo are the current ones.

### Pitfalls

- A stretch is filmed from another angle (for example one person alone). The zones do not fit it. Notice: a
  gridded frame from that stretch shows a face in the other person's zone. Do: record the stretch in a `note`, and for
  shots from it show `"wide"`, or the id whose zone the face falls in.
- `coldopen pauses` lists almost nothing over minutes of normal talk. There is music or steady noise under the speech
  there. Lines from that stretch cannot be cut cleanly. Try `--threshold -30`, and tell the owner.
- The logo is not square. It is drawn in a square with rounded corners, so only its centre square is shown and the
  sides are lost. Ask for a square image.
- The measured pauses look very quiet. Some recordings are gated, so pauses understate the noise under the speech. Do
  not promise the owner that the sound is clean; `coldopen-voice` deals with noise.

### Ask or tell the owner

Ask for: the names and roles of the speakers, the show's logo, colours and fonts if it has them, who goes on top in
the vertical shape. Tell them how many real angles exist and that every other view is a crop of the wide shot.

## Stage 3: Burned-in graphics

### Purpose

Find every time a banner or title is laid over the bottom of the picture, so that no crop shows a piece of it.

### When to skip

Skip it when the contact sheet and the picture-change frames show no graphics. Come back if a later still shows one.

### Steps

1. Find one frame that shows the graphic (the contact sheet, or a "smaller change" in the picture-change list). Save
   it with the grid and read a box that lies inside the graphic, over a part of the picture where nothing moves.

   ```
   coldopen frame 552 --grid
   ```

2. Ask when that box differs from how it usually looks. The arguments are x, y, width, height in source pixels. The
   command reads the whole video once.

   ```
   coldopen region-changes 100 880 500 60 --darker
   ```

   It prints one line per range, in whole seconds, and a count.
3. Save a frame from the middle of every range and from two seconds before it. Keep the ranges that show the graphic.
4. Write each kept range into `keep_clear`. Widen it by a second at each end, because graphics fade in and the times
   are whole seconds. Set `max_y` a few pixels above the top edge of the graphic.

   ```json
   "keep_clear": [
     {"from": 547, "to": 558, "max_y": 850, "note": "lower-third banner with the guest's name"}
   ]
   ```

5. If graphics appear in a second place, repeat with a second box.

### Options and how to choose

- `--darker`: count only times when the box is darker than usual. Use it for a dark graphic over a lighter picture;
  it removes false ranges from changing light. There is no flag for "lighter only": for a light graphic leave it out.
- `--delta <n>`: the brightness difference that counts (default 25 of 255). Lower it for a faint graphic and expect
  more false ranges. Raise it if moving hands or sleeves trigger ranges.

### Pitfalls

- A graphic that stays longer than about a minute shows only where it starts. "Usual" is the middle value of the
  surrounding two minutes, so a long graphic becomes the usual look. Notice: a range that ends while the frame still
  shows the graphic. Do: find the real end with frames (try a time, then halve the distance) and write it by hand.
- A graphic that is always there (a channel logo) never shows up at all. Find it by eye on the frames.
- False ranges: a person moves into the box, or the light changes. That is why step 3 looks at every range.
- `keep_clear` limits only how low a crop may reach. It cannot keep out a graphic at the top or the side, and it does
  not change the `"wide"` view, which shows the whole frame (`coldopen check <cut>` warns about a wide shot in a
  range). For those, avoid `"wide"` during the range, or set `wide.crop` (for the whole video).

### Ask or tell the owner

Tell them how many graphics you found and that lines spoken under them will be framed tighter. Ask whether a clean
recording without graphics exists.

## Stage 4: Transcribe

### Purpose

Get every word with its time and speaker, so that lines can be found, and a transcript you can read from end to end.

### When to skip

Skip it when `work/words.json` and `work/transcript.txt` exist and belong to this video.

### Before you start

- `languages` in `project.json` is filled (Stage 2, step 6). It is sent to the recogniser as a hint; `transcribe`
  prints a note when it is empty. The rest of `project.json` can wait until after the transcript.
- The owner has chosen a provider (below). Nothing is uploaded by default: with no `--provider`, the tool uses
  `import` when `--file` is given, else local Whisper if it is installed, else it stops and lists the choices. Soniox
  runs only with `--provider soniox`.
- A second run keeps the previous outputs once, as `work/words.json.previous` and `work/transcript.txt.previous`. A
  third run replaces those, so copy them first if you compare more than two runs.

### Options and how to choose

| Provider | What leaves the machine | Speakers | Needs | Choose it when |
|---|---|---|---|---|
| `soniox` | The whole sound, as a small mono file, goes to api.soniox.com. It is deleted there when the result is back. | Yes | A paid key | The owner agrees to the upload. Strong on many languages. |
| `whisper` | Nothing | No | `pip install faster-whisper`; a model download on first use | The sound must stay on the machine. |
| `import` | Nothing | Only if lines start with `[S1]` or `Name:` | An SRT, VTT or JSON file | The owner already has good subtitles. |

- The Soniox key is read from the environment variable `SONIOX_API_KEY`, or from an env file. When an agent runs the
  commands, the env file is the reliable route: a line `SONIOX_API_KEY=...` in `.config/coldopen/env` under the user's
  home folder, or in any file named by `COLDOPEN_ENV_FILE`. A variable set in the owner's own terminal does not reach
  the agent's shell. Have the owner put the key in that file. Never ask them to paste a key into the conversation,
  never print it, and never write it into the project folder. Platform detail is in `setup-and-platforms.md` in the
  `coldopen-director` skill.
- Local Whisper gives no speaker labels. You then work out who speaks each chosen line from the text (who asks, who
  answers), mark doubtful lines in the concept page for the owner to confirm, and prefer two panels or the wide shot
  where still unsure. Say this trade-off when the owner chooses a provider.
- Whisper takes `--model` (`tiny`, `base`, `small`, `medium`, `large-v3`). `small` is the default; `medium` and
  `large-v3` are more accurate, slower and larger downloads. On a CPU expect up to the length of the recording, or
  more. It uses only the first language in `languages`.
- Imported subtitles time whole lines. The time of each word inside a line is an estimate.

### Steps

1. Run the provider the owner chose.

   ```
   coldopen transcribe --provider soniox
   coldopen transcribe --provider whisper --model medium
   coldopen transcribe --provider import --file subtitles.srt
   ```

2. Read what it prints: the number of words and lines, and the minutes of talk per speaker.
3. Read `work/transcript.txt`. One line per phrase:

   ```
   [12:34.20-12:39.85] S1: so which path is still safe
   ```

   Times are minutes and seconds; minutes keep counting past 59. Source seconds are minutes times 60 plus seconds
   (here 754.20). `S1` is the provider's speaker number; `-` means it does not know.
4. Map speaker numbers to your speaker ids. Use the content: the host opens, asks the questions and says the guest's
   name; the guest usually has more minutes. Record it as `"transcript_label": 1` on each speaker in `project.json`.
5. Know the word file. `work/words.json` is one long line: a list of `{"w": "safe", "s": 759410, "e": 759850,
   "spk": "1"}`. `s` and `e` are milliseconds in the source. Do not open it whole: `coldopen words <from> <to>` prints
   the words between two source seconds, each with its start, end and speaker.

### Check the result

- Machine: the last word ends near the end of the video. Talk runs at roughly 100 to 200 words a minute; far fewer
  means stretches were missed. The number of speakers equals the number of people.
- Machine: take three lines and run `coldopen pauses` around each. A word should start a little after a pause ends.
  A steady offset of more than half a second means the transcript belongs to another file or version.
- Owner only: whether names, technical terms and words in a second language are right, and whether your speaker
  mapping is right. Show them a few lines per speaker.

### Pitfalls

- Word times are off by a few tenths of a second, and some word ends by more. Use them to find lines. Never use them
  as cut points; `coldopen-edit` sets those from the sound level.
- More speaker numbers than people. The extra ones are usually short stretches given to the wrong person. Short
  interjections are often given to the wrong speaker too. Do not trust the label of a one-word line.
- Whisper gives no speakers (every label is `-`). Work out who speaks each chosen line from the text, mark doubtful
  lines in the concept page for the owner to confirm, and prefer two panels or the wide shot where still unsure.
- A warning says the upload could not be deleted at Soniox. Tell the owner; they remove it in their Soniox console.
- The recogniser drops soft words and mishears names. Text taken from it for captions needs the owner's read.

### Ask or tell the owner

Ask before the first run: which provider, and whether the sound may be uploaded. Say the trade-off when they choose:
Soniox labels who speaks; local Whisper does not, so you will work out the speaker of each line from the text and ask
them where unsure. Tell them afterwards what was sent and that it was deleted. Then fill the rest of `project.json`
(Stages 2 and 3) if you have not yet, and go on to `coldopen-story`.
