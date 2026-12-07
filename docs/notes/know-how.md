# Know-how notes: cold open and teaser from a long talk video

Working notes, not a guide. They record every detail that made one result good: an opening highlight (16:9) and an
Instagram teaser (9:16) cut from a 58-minute, two-person podcast video. A playbook and agent skills will be written
from these notes later. Nobody may remove a value from the code unless these notes explain it.

How to read an entry:

- **Title line** and **Detail**: what to do, or what value.
- **Used**: the number or setting, and where it lives today. Paths such as `build/v2.py sound()` point into the
  original episode project, before the code was generalised.
- **Why**: the reason, when it was recorded.
- **Found**: how we know. *Measured* means a script or tool gave the number. *Owner's ear* or *owner's eye* means the
  owner judged it. *Agent's eye* means the agent looked at still frames or spectrogram pictures.
- **Failed before**: what was tried first and did not work.

Standing limit: the agent could not hear audio and could not watch motion. Everything about sound was checked by
level measurements, spectrogram pictures and by running a speech recogniser on the result. Everything about picture
was checked on still frames. Each entry says which.

Terms: *source seconds* are positions in the episode file. *Output seconds* are positions in the finished cut. A
*run* is a stretch of continuous source sound. A *cue* is one use of the music. The *long passage* is the guest's
long speech near the end of the cut (31 s on screen). Persian cut-point words are not written in the stage sections; they are
called "the first word", "the cut-in word", "the drop word" and "the last-cut word", and are listed once in the last
section.

When a number has no recorded reason, the entry says "reason not recorded". Do not guess one.

---

## 1. Set up and check the machine

**1.1 Check the ffmpeg build before planning anything.**
- Used: ffmpeg 7.1 from the `imageio-ffmpeg` Python package, as an absolute path in the constant `FF`
  (`build/tzplan.py`, `build/tztext.py`, `build/asr_check.py`). It was not on PATH. There was no ffprobe.
- Needed features: libx264, libass with HarfBuzz, the filters `ebur128`, `alimiter`, `atempo`, `noise`, and the concat
  demuxer.
- Why: every stage shells out to it. A missing filter changes the design (no `alimiter` means no real limiter).
- Found: listed encoders and filters at the start of the session.
- Failed before: assuming ffprobe exists (stream facts were read from `ffmpeg -i` instead); `drawtext` needs an
  explicit `fontfile=`.

**1.2 Check the Python stack and what each library can really do.**
- Used: system Python 3.9 with numpy, scipy, OpenCV, onnxruntime 1.19 (CoreML provider for the Mac's GPU).
- Found: the OpenCV build had no `CascadeClassifier`, so classic Haar face detection was not available; it did have
  `FaceDetectorYN` (see 8.2). The imaging library had no raqm, fribidi or HarfBuzz, so it could not shape Persian
  text; libass inside ffmpeg could (see 10.1).
- Why it matters: both findings decided which tool does face detection and text.

**1.3 Models and font to fetch once.**
- Used: YuNet face detector, 2023mar ONNX, about 0.2 MB (`work/models/yunet.onnx`, loaded in `build/tzplan.py faces()`).
  Real-ESRGAN "general x4v3" ONNX, about 4.9 MB, BSD-3 (`work/models/sr/general_x4v3.onnx`, `build/tzsr.py`).
  DeepFilterNet3 streaming ("torchDF") ONNX export, about 26 MB (`work/models/df/...`, `build/tzdenoise.py`).
  Font Vazirmatn v33.003, open licence (`work/fonts/vz/fonts/ttf`, `build/tztext.py FONTS`).
- Why: face-based crops, upscaling before cropping, voice clean-up, Persian type.

**1.4 Expect large downloads to fail.**
- Detail: files of about 80 MB and more stalled or failed. Small files worked. `curl -C -` in a retry loop resumed
  them.
- Failed before: installing a local Whisper recogniser (a large package download kept failing). A cloud recogniser
  was used instead (3.1).

**1.5 Measure the machine's speed on the heavy steps before promising render times.**
- Used: a small benchmark of the upscaler per input size and provider (see 16.1). Speech clean-up ran about 0.5 s
  for 18 s of audio on the CPU.
- Why: the first full render was planned on a slow path that was four times slower than needed.

**1.6 Two coding traps that cost time.**
- zsh does not split an unquoted variable into words; pass arguments explicitly.
- Python closures made in a loop must bind loop variables as default arguments. A later reassignment once moved
  every list word to the position of the year numbers (`build/v2.py build_texts()`: note the `cx=cx, cy=cy, sz=sz`
  defaults).

**1.7 Keys.**
- Detail: the recogniser key is read from the environment variable `SONIOX_API_KEY` and never printed
  (`build/asr_check.py`). Keep it out of the repository.

---

## 2. Read the source video

**2.1 Record the container facts first.**
- Used: 58:39.9, 1280x720, 23.976 fps (24000/1001), H.264 at 1.9 Mbit/s, AAC stereo 128 kbit/s at 44.1 kHz.
  Hard-coded as `SW, SH = 1280, 720` in `build/tzplan.py`, `"fps": [24000, 1001]` in the edit list, and the default
  `fps` in `tzplan.frames_idx()`.
- Why: 720p means every close-up is an enlargement. Frame-index maths needs the exact frame rate.
- Found: measured with `ffmpeg -i`.

**2.2 Find the real camera angles and every re-zoom.**
- Detail: run scene detection twice. A threshold of 0.30 found only hard cuts (7 events). A threshold of 0.08 found
  40 events, among them 10 moments where the wide shot was re-zoomed. Frames around each event were tiled into a
  sheet and looked at.
- Result: two real angles only. The host alone for the first 49 s, then one wide two-shot. There is no shot of the
  guest alone.
- Why: every "angle" must be made from the wide shot, and face positions change after each re-zoom, so crops must be
  computed per clip (8.2).
- Found: measured (scene scores), then agent's eye on the sheets.

**2.3 One frame per minute as a contact sheet.**
- Why: a quick map of setting, light and anything burned into the picture before reading the transcript.

**2.4 Map burned-in graphics.**
- Detail: sample two regions in the bottom fifth of the frame once per second and take their mean brightness. Flag a
  second when the value is more than 25 below the local median (window of plus/minus 60 s). Keep runs of 2 s or more.
- Result: 14 short banners and one long banner over the last 2.5 minutes.
- Used downstream: `maxbottom` on a clip in the edit list stops a crop from reaching the banner (8.9). Ours: 566
  for a banner at 549 to 557 s, 584 under the closing banner from 3365 s.
- Found: measured, then checked on frames.

**2.5 Measure source loudness and peaks.**
- Result: -12.0 LUFS integrated, true peak +2.4 dBFS, so the source is clipped in places.
- Used: working audio extracted once as mono, 48 kHz, 4 dB down (`work/src48k.wav`, read by `tzaudio.src()`,
  `SR = 48000`). Final master at -14 LUFS (14.2).
- Why: headroom for processing; the source is too hot for platforms.

**2.6 Measure the noise floor, and do not trust it.**
- Result: the quietest windows in pauses sat at -42 to -45 dB, about 25 to 30 dB under the voices. The first plan
  said "light denoising is enough".
- Later finding: the source audio is noise-gated, so pauses understate the noise that sits under speech. The owner
  heard strong noise. See 11.7.

**2.7 Check whether the source already has music under it.**
- Detail: compare the low percentiles of short-window level in different parts. Under the host's intro the 2nd and
  10th percentiles were -33.6 and -26.8 dB; in the interview they were about -43 and -41 dB.
- Result: music only under the intro. The interview is dry, so a new score can be added freely.

**2.8 List room-tone candidates.**
- Detail: list the longest pauses (2 s and more). Ours: 3.2 s at source 2460.0 (used in 11.11).

**2.9 State the limits of the source and of the agent at the start.**
- Detail: tell the owner the enlargement factors (2.4x for a medium shot, 2.7x for a vertical crop, 3x and more for
  the host alone at 720p), that the agent judges picture from sampled frames, and that it cannot hear.
- Why: the owner then knows what only they can judge. Ask early whether the original recording exists (9.14).

**2.10 Make sure the builder reads the episode, not a finished cut.**
- Used: `SRC` in `build/tzplan.py` picks the largest `*.mp4` in the project root.
- Why: the owner copied finished cuts into the same folder. The first version took "the first mp4 found".
- Note: this is a convenience of our project. It should become a setting.

---

## 3. Transcribe

**3.1 Use a recogniser that returns per-word times and speakers.**
- Used: Soniox asynchronous API, model `stt-async-v6`, `language_hints ["fa","en"]`, speaker diarization on. The whole
  episode was sent as one mono Opus file at 40 kbit/s made from a 16 kHz extraction.
- Result: 7,871 words, each with start, end and speaker. Quality on conversational Persian was very good.
- Why: the paper edit needs word times; the views need to know who speaks.
- Failed before: local Whisper (1.4).

**3.2 Join tokens into words by the leading space.**
- Used: a token whose text starts with a space begins a new word; other tokens are appended
  (`build/asr_check.py`, main block; the same rule built `work/words.json`).

**3.3 Word times find lines; they do not set cuts.**
- Detail: recogniser word times were off by up to 0.3 to 0.5 s against the sound, and some word ends were wrong by
  seconds. Cut points come from level analysis (7.1).
- Found: measured, by comparing word times with the level envelope.

**3.4 Keep a readable transcript.**
- Used: `work/transcript.txt`, one line per phrase with time range and speaker. The agent read all of it before
  choosing anything.

**3.5 Delete uploads after use.**
- Used: `asr_check.py transcribe()` deletes the job and the uploaded file after reading the result.
- Note: the first full-episode upload was left on the service; the owner was told and asked.

**3.6 The recogniser is also the measuring tool for intelligibility later.**
- See 15.1 to 15.3 and 15.11.

---

## 4. Understand the episode and find the story

**4.1 Draw a segment map of the whole talk.**
- Used: topic segments with start and end and a strength mark, kept in `docs/plan/teaser/plan_data.json`
  (`source.segments`).
- Why: the story is built from across the conversation, so the whole of it must be in view.

**4.2 Write a selects list with reasons.**
- Used: 18 candidate lines, each with timecode, who speaks, the text, and one line on what it is good for
  (`source.selects`). Notes also say when a banner is on screen or the camera re-zooms mid-line.

**4.3 Know what a cold open is for.**
- Detail: it keeps the viewer inside the episode. Confirm the promise of the title in the first seconds, open a loop
  the episode closes, then hand over. A "continue in the full episode" card is wrong there. (lenspov, air.io,
  alanspicer; vendor blogs)
- Start mid-sentence on the strongest line; no logo or greeting first. (same; joyspace; vendor blogs)
- Length: The Diary of a CEO lists "00:00 Cold open, 00:55 Guest intro". Audio-only guides say 10 to 30 s; video
  podcasts in this style run 45 to 90 s. (resound, goldcast; vendor blogs)

**4.4 Build the spine from the audience's question, not from the guest.**
- Used in version 2: the host's question (which path is still safe?), the guest's short "I don't know", then stakes,
  then an open question, then the long passage, and it ends on a new question cut before its answer.
- Failed before: version 1 was one hook plus the requested passage played in full (39 s). It answered its own
  question. The owner found that it gave no reason to watch the episode and asked for a story drawn from the whole
  conversation.

**4.5 Connect clips into one story with bridges.**
- Detail: not "a clip and another clip"; think like a documentary maker; start from how the show should make people
  feel. (Anthony Smith, who made the Diary of a CEO trailers, in Inside Audio Marketing)

**4.6 Play questions without their answers.**
- Used: the last line is cut on the first word of the answer.
- Why: an open loop is the reason to keep watching.

**4.7 Stay true to the speaker.**
- Detail: no sentence is assembled from words of different sentences. The one removed word was removed at the
  owner's request (7.3). Fillers and held vowels were removed (7.8); meaning was not changed.

**4.8 Keep the subject modest when the subject is the publisher.**
- Used: no name strap, no title, no honorific on screen. Cards carry the topic and the podcast.
- Failed before: version 1 had a name strap and a title about the guest. The owner, who publishes it himself, found
  it self-centred.

**4.9 Do not use the first symbol the topic suggests.**
- Failed before: version 1 drew a heartbeat line that went flat and then bent into a rising curve, because the topic
  was medicine. The owner found this superficial and asked for the thinking of a film director, with its own feeling.
- Used in version 2: no drawn lines, no monitors. Only people, words and numbers.

**4.10 Length.**
- Used: the owner asked for 1 to 2 minutes. Version 2 ran 1:42, then 1:40, then 1:36 after tightening; the faster
  version 1:22.

**4.11 Estimate tightened lengths with care.**
- Detail: the requested passage was 43.1 s as spoken. The plan estimated 31 s once pauses were tightened. Version 1
  reached only 39 s, because tightening pauses without cutting words saves less than expected. The final passage is
  31.4 s, after fillers and held vowels were also removed and pauses were set to 0.165 s (7.7, 7.8).
- Found: measured.

**4.12 Prefer lines with numbers.**
- Why: a number can take over the frame for a moment (10.12) and is understood with the sound off.

---

## 5. Offer concepts and let the owner choose

**5.1 Offer several concepts as storyboards made from real frames.**
- Used: four concepts (cliffhanger and thesis; character portrait; question montage; single idea for vertical), each
  with length, how much of the requested passage it uses, and graded thumbnails with the planned crops. A comparison
  table (hook strength, emotional arc, risk of misreading the speaker, softness at 720p, work to build) and a
  recommendation.
- Kept in: `docs/plan/teaser/plan_data.json` (`concepts`, `compare`).

**5.2 Say which approaches are rejected and why.**
- Used: a highlight reel was rejected because it summarises, so nobody needs the episode. A narrated trailer was
  rejected because it needs a new recording and loses the feel of a talk. Stock or generated cutaways were rejected
  because they weaken the feeling that this is a real talk.

**5.3 Put the owner's decisions in one list.**
- Used: eight questions with options and a recommendation: which concept, whether a better source file exists, which
  shapes, where the music comes from, caption language, who publishes (this sets the end card), how the name reads on
  screen, target length.

**5.4 Approval of a written plan is not approval of taste.**
- What happened: the owner approved the recommended concept and the plan. The finished version 1 was rejected on
  every front: editing, picture quality, voice and music, creativity, message.
- Lesson: show stills and a rough cut early and ask for a verdict on the feeling. Version 1 skipped the planned
  rough-cut review and built picture and sound in one pass.

**5.5 Ask what the owner means by "teaser".**
- What happened: after four soundtrack attempts the owner said that it means the opening highlight played at the
  start of the episode. That changed the ending: the 16:9 file ends on the episode title and hands over; only the
  9:16 Instagram file keeps a call-to-action card (10.13).

**5.6 Do not offer these as defaults again.**
- Rejected by the owner in version 1: the drawn heartbeat motif, letterbox bars that open, a cool-to-warm grade over
  grey footage, a name strap, a synthesised score, designed sounds (heartbeat, monitor beep, riser, low hits).

---

## 6. Write the edit list

**6.1 One edit list is the source of truth.**
- Used: `edit/<name>.edl.json`, read by `tzplan.load()`. Sound, text and picture are all derived from it. Nothing is
  fixed by hand in an output file, so every render can be repeated.

**6.2 What an item holds.**
- Used: a clip has `id`, `beat`, `src` (in and out in source seconds), `lay` (view), `zoom` (start and end), and
  optionally `maxbottom`, `fadein`, `gain_db`, `mute_tail`. A black item has `dur` and optionally `card`.
- `load()` adds output times `t0`, `t1`, frame numbers `f0`, `f1`, the frame count `n`, and `n0`, the first source
  frame of a clip. Frame numbers are rounded at each boundary, so counts always sum to the total.

**6.3 Clips whose source ranges touch share one piece of sound.**
- Used: `tzplan.runs()` joins consecutive clips when one ends where the next begins (tolerance 1e-6 s).
- Why: the picture can change view in mid-sentence with no sound edit. Fades and gains are applied per run, not per
  clip.

**6.4 The `beat` label groups runs for level matching.**
- Used: one gain per beat (11.1). Clips of the same exchange keep their natural balance.

**6.5 Everything else is written in source time.**
- Used: captions (`s`, `e`), list words, year numbers and `clarity` ranges are all in source seconds.
  `tzplan.out_time_near()` maps them to output time; a time that falls in a removed pause snaps to the nearest kept
  clip edge.
- Why: when pauses are re-cut, captions and numbers still land on their words.

**6.6 A value may differ by shape.**
- Used: `lay` and `card` may be an object keyed by `16x9` and `9x16` (`v2.py setup()` and `build_texts()`).
- Why: the wide shot is a small band in the vertical frame (8.8), and the last card differs (10.13).

**6.7 Reasons are kept inside the list.**
- Used: `comment`, a `why` on every music cue, `clarity_note`, `score_note`.
- Why: the next editor, human or agent, sees why a value is what it is.

**6.8 A part that must satisfy a constraint is generated, not typed.**
- Used: `edit/T2_before_tighten.edl.json` -> `build/passage_fit.py` -> `edit/T2.edl.json`, and `T2` ->
  `build/fast_fit.py` -> `T2F`. Each text replacement asserts that the old text occurs exactly once.
- Why: when one pause changes, all later times change; a script keeps the bar fit exact. See the method section.

**6.9 Speed is a field.**
- Used: `"speed"` (8/7 in the faster list). `load()` divides clip and black durations by it, so cards shorten too.
  `out_time()` divides offsets by it.

**6.10 Fields in the code that are no longer used.**
- `warm` on a clip, `turn`, `pulse` and `musics` are read or written by code but have no effect on the final cut.
  They belong to version 1 and to soundtrack attempts 2 and 3. See 10.19 and 13.4.

---

## 7. Set exact cut points

**7.1 Cut on the level envelope, not on word times.**
- Used: `tzaudio.env_db()` gives RMS level in 10 ms windows (5 ms for fine work). `tzaudio.pauses()` lists silent runs
  below -37 dB that last 0.18 s or more. `tzaudio.quietest()` finds the quietest 10 ms within plus/minus 40 ms of a
  time. `tighten.silence()` returns the exact silent interval around a time (below -36 dB, searched 1.6 s each way, 5
  ms steps); its two ends are "voice end" and "voice start".
- Why: see 3.3.
- Note: the thresholds differ slightly between helpers (-36, -37, -38 in 11.1, -40 in 13.16). The reasons for the
  exact values are not recorded.

**7.2 Print the level at each sound cut.**
- Used: the earlier sound builder printed, for every run, the level in the first and last 20 ms and the gain
  (`v2.py audio()`, "sound cuts"). The current builder uses the same test (below -38 dB) to choose fade lengths (11.2).
- Why: a cut at -45 dB is safe; a cut at -11 dB is inside a word and needs a reason.

**7.3 Cutting into the middle of continuous speech.**
- Case: the owner asked to drop one word of a two-word phrase spoken as one continuous sound.
- Used: candidate cut points 20 ms apart, each with a 12 to 14 ms fade-in, each re-transcribed. At the earliest
  point the recogniser still heard the cut-in word. 20 and 40 ms later the first consonant was lost and it heard a
  different word. Final: `"fadein": 0.014` on that clip.
- Later: under music the word sat on the recogniser's edge. It needed a full stop before it (7.4), a 3 dB lift
  (11.12) and a dip in the music (13.17).
- Found: measured by recogniser. The owner's ear has the last word; this was still open at the end.

**7.4 Give a word with no lead-in a full stop before it.**
- Used: 0.22 s of the previous phrase's tail instead of the normal half pause (`passage_fit.py`, phrase `e3`,
  `"tail": 0.22`). It was 0.30 s first and was shortened to make room for the bar fit.
- Why (from the script's comment): the cut-in word has no lead-in of its own, so it gets a full stop before it.

**7.5 Keep the tail of a soft last word.**
- Used: 0.115 s after the voice end instead of the normal 0.083 s (`passage_fit.py`, phrase `e2`, `"tail": 0.115`).

**7.6 End the sound a little before the shot when someone else speaks over the tail.**
- Used: `mute_tail` on the last clip of a run: 0.05 s and 0.33 s in the normal cut, 0.10 s in the faster one
  (`v2.py sound()` `place()`).
- Why: the host softly echoed the guest's last word, twice. The echo overlapped the guest's own word, so it could not
  be cut out; ending the sound early and letting the picture hold removed most of it.
- Found: the recogniser heard the echo in the mix; level profile showed where it began.

**7.7 In a long speech, make the pauses between phrases equal and short.**
- Used: 0.165 s between phrases (the cue sheet rounds it to 0.17). They had been 0.3 to 0.45 s, up to 0.5 s inside
  sentences, with natural pauses up to 1.2 s.
- The exact value came from the bar fit (see the method section), not from taste.
- Exception: the pause after the drop word is the speaker's own 0.9 s, left in because the music has just dropped
  there.
- Owner's ear: asked for the pauses to go; liked a fast multi-cut podcast style.

**7.8 Find and remove held filler vowels.**
- Detail: a held "eh" has a spectrum that does not change. Take an STFT (1024 samples, 10 ms hop), keep 100 to 4000
  Hz, and compare each frame with the frame 50 ms earlier (cosine similarity). A run of 0.16 s or more with
  similarity above 0.93 and level above the floor is a candidate. Then look at a spectrogram of the speech with word
  markers before cutting.
- Used: two held vowels removed (one after a word in the long passage, one in the last question) by ending one clip
  before the vowel and starting the next at the next word. Two filler words were also dropped to make room.
- Found: measured, then agent's eye on spectrograms. Owner's request.
- Note: some candidates were drawn-out word endings, not fillers; those were left.

**7.9 Do not change the view at every jump cut.**
- Used: the long passage has five changes of view (close, wide, close, both panels, close, wide). Cuts inside a view
  are plain jump cuts.
- Failed before: a new view at every cut. The owner found it tiring to the eye and said several cuts inside one
  view are fine.

**7.10 Small fixed leads before a first word.**
- Used: the first clip of the long passage starts 0.08 s before the first sound of its first word; the clip after
  the drop starts 0.12 s before its word (`passage_fit.py`). Reasons for the exact values are not recorded (0.12 was
  0.40, then 0.20, shortened to make room).

**7.11 Re-transcribe the mix to catch stray words at clip ends.**
- Case: a stray word after one line was heard in the mix; the clip end was moved 0.4 s earlier in two steps.

**7.12 Pause guidance from the first plan.**
- Used in version 1: inside a phrase at most 0.35 s; after a punchline at least 0.6 s.
- Status: starting points only. 7.7 replaced them for the long passage.

---

## 8. Frame the picture

**8.1 Use panels and honest views, not fake camera angles.**
- Used: four views, set per clip by `lay` (`v2.py panels()`): `G` guest alone full-frame, `H` host alone full-frame,
  `GH` both people, each in a rounded panel (side by side in 16:9, stacked in 9:16), `W` the real wide shot.
- Why: when two people talk to each other, both are seen. One idea that needs room gets one person. The wide shot
  appears only twice, when the thought opens up.
- Failed before: version 1 cut into the 720p frame to imitate several cameras, with enlargements of 2.4 to 3.9
  times, and added letterbox bars. The owner saw a picture worse than the source.

**8.2 Track faces per clip and crop from the face.**
- Used: YuNet through `cv2.FaceDetectorYN` with score threshold 0.6, NMS 0.3, top 50 (`tzplan.faces()`). Faces
  narrower than 50 px are ignored (background people). A face left of x = 620 is the guest, right of it the host;
  the widest on each side wins. `tzplan.face_track()` samples each clip at 3 frames per second and keeps the median
  of centre x, centre y and width. The result is cached in `work/<name>/faces.json`.
- Fallback when no face is found: guest (320, 290, 88), host (850, 320, 72) (`v2.py panels()`).
- Why: the camera was re-zoomed ten times (2.2), so fixed crop boxes would be wrong. The median makes the crop
  steady for the whole clip.
- Found: measured on 13 reference frames; both faces found in all, plus small background faces (hence the 50 px
  rule). The first test used score 0.5; the reason for 0.6 is not recorded.
- Note: the 620 split and the fallback positions are facts of our footage. Delete the cache when clips change.

**8.3 Size the crop from the face width.**
- Used: crop width = face width / `frac` (`v2.py crop_for()`), with `single_frac` 0.135 and `two_frac` 0.205 in 16:9,
  0.21 and 0.17 in 9:16 (`init()`, `LAY`). With faces about 88 px wide this gives enlargements of about 2.9x (single,
  16:9), 2.1x (panel, 16:9), 2.7x (single, 9:16, limited by frame height) and 2.0x (panel, 9:16).
- Why: the same face size on screen in every clip, whatever the camera zoom was.
- Found: agent's eye on contact sheets of every shot. Reasons for the exact fractions are not recorded.

**8.4 Place the face off-centre, towards the other person.**
- Used: horizontal position of the face in the crop: single view, guest 0.42 and host 0.58 (16:9), 0.45 and 0.55
  (9:16); panels, 0.47 and 0.53. Vertical position: 0.40 of the height in single views, 0.42 in panels
  (`init()` `ax`, `panels()`).
- Why: reason not recorded (it reads as looking room towards the other person). Values tuned by agent's eye on
  stills.

**8.5 A slow push-in anchored on the face.**
- Used: `zoom: [start, end]` per clip, linear over the clip (`v2.py compose()`), between 1.0 and 1.14. The crop
  shrinks around the face position, so the face stays put.
- Inside one view the zoom is chained across jump cuts: each clip starts where the last ended (for example 1.06 to
  1.09, then 1.09 to 1.11; 1.0 to 1.02, 1.02 to 1.04, 1.04 to 1.07). One step up, 1.01 to 1.06, falls on the cut
  into the line with the numbers. The wide shot zooms out (1.08 to 1.0).
- Why: the first plan says a slow push-in adds life to a locked camera, and lists a snap zoom on numbers. The reason
  for chaining is not recorded (it avoids a jump in scale at a jump cut).
- Found: values chosen by the agent; checked on stills only, never in motion.

**8.6 The wide shot is a trimmed copy of the full frame.**
- Used: source crop x 30, y 50, width 1180, height 663.75 (16:9), zoom anchor (0.5, 0.45) (`panels()`).
- Why: reason not recorded (it trims the frame edges and leaves room to zoom).

**8.7 Design the vertical frame; do not crop the horizontal one.**
- Used (`init()`, 1080x1920): two stacked panels 1024 x 800 with an 18 px gap, top at y 118, side margin 28, corner
  radius 30; host on top, guest below (`order=("h","g")`). In two-panel shots the caption sits on the seam between
  the panels (`cap_y2` = 927); in single shots at y 1335.
- Used (16:9, 1920x1080): two panels side by side, margin 36, gap 20, radius 26, guest left.
- Why: the owner asked for an Instagram version made for that shape.

**8.8 The wide shot in the vertical frame.**
- Used: the wide shot sits in a band (full width, 16:9, top at y 620) over its own blurred, darkened picture: source
  crop (437, 0, 405, 720) rendered at one-eighth size, blurred (sigma 6), multiplied by 0.42 (`compose()`).
- Also: where the wide shot carries a long stretch, the vertical version uses the two panels instead
  (`"lay": {"16x9": "W", "9x16": "GH"}`), because the band is small.

**8.9 Keep crops above burned-in graphics.**
- Used: `maxbottom` on a clip (566 and 584 source pixels) limits the lower edge of the crop (`crop_for()` `ymax`).

**8.10 Panel look.**
- Used: panels on a near-black, slightly green background `BG` = (0.035, 0.042, 0.040); rounded-corner mask with a
  0.8 px soft edge (`round_mask()`).
- Why: reason for the exact colour not recorded (it sits with the plants in the footage).

**8.11 Do not put big text over a face.**
- Case: the list of options (10.11) covered the guest's face in a two-panel shot. The whole list is now one shot of
  the host alone.
- Found: agent's eye on stills.

**8.12 Leftovers of version 1 in the code.**
- `tzplan.CAMS`, `tzplan.camera()` and `tzplan.BAR = 138` (letterbox bar height at 1080p for 2.39:1) are the "virtual
  camera" crops of version 1. Nothing in the current builder calls them. They can go.

---

## 9. Improve picture quality

**9.1 Never lower quality; enlarge with a learned model before cropping.**
- Used: Real-ESRGAN general x4v3 through ONNX Runtime (`build/tzsr.py upscale4()`), applied to the part of each
  source frame that a panel needs (`v2.py region()`), then resampled to the panel.
- Why: the owner saw version 1 as a downgrade and asked for the quality to go up.
- Failed before: version 1 enlarged with Lanczos plus sharpening, then a grey grade and grain, at a lower bitrate.

**9.2 Compare on real face crops before adopting a model.**
- Used: three face crops, each as plain Lanczos with unsharp mask, as model output, and as a blend, side by side.
- Found: agent's eye on stills: the model output was clearly sharper than the source. The first plan had said "an
  AI upscaler only if a test shows a real gain"; the test showed it.

**9.3 Mix a little of the plain enlargement back in.**
- Used: 85 % model output + 15 % bicubic enlargement of the original (`region()`: `addWeighted(up, 0.85, soft, 0.15)`).
- Why: reason for the exact ratio not recorded. The comparison sheet tested 75/25; the builder used 85/15 from its
  first version.

**9.4 Give the model a little margin and few distinct sizes.**
- Used: the region is the crop plus 6 px on each side, then grown to a multiple of 32 px where the frame allows
  (`region()`).
- Why: fewer distinct sizes means fewer compiled model sessions (16.1; code comment). Reason for the 6 px margin is
  not recorded.

**9.5 Keep upscaled regions on disk.**
- Used: JPEG quality 94, named by source frame number and region box (`work/srcache2/`).
- Why: re-renders after text, sound or timing changes take about 2 minutes instead of 8 (16.4). Reason for 94 not
  recorded.

**9.6 Resample with care.**
- Used (`v2.py sample()`): if the upscaled region has more than 1.45 times the pixels needed across, halve it first
  with an area filter; then one bicubic warp to the panel. In draft mode (no model) use Lanczos and an unsharp mask
  (amount 0.5, sigma 1.5).
- Why: the 1.45 rule reads as protection against aliasing; the reason is not recorded.

**9.7 Natural colour.**
- Used (`v2.py grade()`): compress highlights above 0.74 (subtract 0.9 x excess squared); saturation 1.08; gains
  blue 0.975, green 0.975, red 1.0; contrast 1.09 around 0.42 plus 0.012 lift. Warmth `wm` (0 to 1) adds: saturation
  +0.05, blue -0.05, red +0.035.
- Why: the footage had a green cast from plants and a white shirt close to clipping. "Remove the green cast, protect
  highlights, a little more depth."
- Failed before: version 1 used a cool grade with saturation 0.72 for the first half. The owner read it as grey and
  worse than the source.
- Found: agent's eye on stills. Exact values not otherwise justified.

**9.8 A small warmth ramp.**
- Used (`v2.py warmth()`): warmth 0.25 until the long passage starts, rising to 1.0 over 3 s, then 0.8 from the last
  question on.
- Why (first plan): colour follows the feeling, cooler for the fear and warmer for the vision. Version 2 kept only
  this small shift on top of natural colour (9.7).
- Note: the function names two clip ids of our cut (`e1`, `f1a`). It must become a setting.

**9.9 Vignette and a darker bottom.**
- Used (`v2.py init()`): vignette `1 - 0.22 x max(r2 - 0.45, 0)` where r2 is the squared, normalised distance from
  the centre. Bottom gradient: from 58 % of the height down, darken by up to 55 %, curve power 1.6. Both on footage
  only, not on cards.
- Why: reasons not recorded (the gradient lies where the captions are).

**9.10 Very light grain.**
- Used: ffmpeg `noise=alls=2:allf=t` at encode (`v2.py encoder()`).
- Failed before: version 1 used strength 4 to 5 with a uniform pattern too. Heavy grain on enlarged footage was part
  of what looked degraded.

**9.11 Export at a high bitrate.**
- Used: libx264, preset medium, CRF 15, maxrate 24 Mbit/s, buffer 48 Mbit, BT.709 tags, yuv420p. The finished files
  came out at about 16 Mbit/s (18 on a test segment). Draft: CRF 22, 4 Mbit/s, half size.
- Failed before: version 1 used CRF 18 with a 12 Mbit/s cap.

**9.12 Card background taken from the footage.**
- Used (`v2.py card_bg()`): one source frame (ours: 3297.0 s, rows 60 to 560, columns 620 to 1260, a wall of plants),
  blurred with sigma 46, mixed 0.30 picture + 0.5 `BG`, multiplied twice by the vignette.
- Why: cards belong to the same place as the talk. The frame time and box are ours only.

**9.13 Enlarge the logo once with the same model.**
- Used: `v2.py logo()` writes `work/logo_x4.png` and scales it down with an area filter to the size needed.

**9.14 Ask for the original recording.**
- Detail: everything above works around a 720p copy. A 1080p or 4K original would make every close-up sharp with no
  other change. An automated download of a higher-resolution copy was refused by the video site and was not worked
  around; the owner was asked for the file.

---

## 10. Put text on screen

**10.1 Let libass shape the letters; compose in code.**
- Used: each word is rendered by ffmpeg's `ass` filter into a grey picture and kept as an alpha mask
  (`build/tztext.py mask()`): canvas height 2 x font size, baseline at height - 0.5 x size, width from the text
  length; columns below 0.02 are trimmed with a 6 px margin. Masks are cached as PNG under an MD5 name.
- Why: correct Persian shaping, with full control of colour, shadow and motion. Every mask of one size has the same
  height and baseline, so words line up.

**10.2 The libass right-to-left fix.**
- Used: the last field of the ASS style (Encoding) is -1.
- Failed before: with the default, a line split by colour tags came out in left-to-right word order.

**10.3 Lay the words out right to left yourself.**
- Used (`v2.py lay_words()`): gap between words 0.12 x size; one line, or two when wider than the allowed width,
  split where the two lines are most equal; line pitch 1.22 x size.

**10.4 Words that mix Latin and Persian letters.**
- Used (`v2.py wmask()`): split the word into Latin and non-Latin pieces, shape each alone, and join them right to
  left (trim 4 and 5 px at the joins).
- Failed before: a mixed phrase in one mask came out in the wrong order.

**10.5 Captions appear word by word, at about the pace of speech.**
- Used (`v2.py build_texts()`): a caption starts 0.03 s before its first word. Word start times are spread over the
  caption's length minus 0.30 s, in proportion to letter counts.
- Why: readable with the sound off; the eye follows the voice.

**10.6 A caption may not outlive its sound.**
- Used: it stays 0.28 s after its last word, but never past 0.02 s before the end of its run, never into the next
  caption (0.01 s gap), and at least 0.3 s in all. Captions are not drawn on black.
- Failed before: captions lingered across a cut into the next shot.

**10.7 Pop-in motion.**
- Used: each word scales from 0.84 to 1.0 in 0.13 s with a small overshoot (`back()`, the standard "back" ease with
  constants 1.70158 and 2.70158), fades in over the first 45 % of that, and fades out in 0.06 s. Cards use a plain
  smoothstep (`ss`).

**10.8 Big type.**
- Used: caption size 92 px at 1080p wide and 104 px vertical; caption centre y 940 (wide), 1335 (vertical); maximum
  width 0.84 and 0.90 of the frame. Font Vazirmatn ExtraBold.
- Failed before: version 1 captions were enlarged twice after looking at stills at phone size; version 2 sizes were
  raised once more (84 to 92, 98 to 104).

**10.9 One accent colour.**
- Used: white (0.97) and one warm yellow, in BGR (0.24, 0.78, 1.0). Words listed in a caption's `hi` are yellow.
  `SOFT` (0.80, 0.84, 0.82) is used for the episode line on the end card.

**10.10 Soft shadow under footage text, none on cards.**
- Used (`tztext.py draw()`): the mask blurred by 0.07 x size, 0.045 x size lower, at 0.6 opacity.

**10.11 A list becomes one big word at a time.**
- Used: when the host lists six options, each appears alone, large (size 190 wide, 170 vertical, font Vazirmatn
  Black, with a question mark), 0.05 s before the spoken word, and is replaced by the next. Pop 0.14 s from scale
  0.80. Position `LAY["list"]`.

**10.12 Numbers share one treatment.**
- Used: numeral in Vazirmatn Black (size 340 wide, 290 vertical), the unit word at 0.46 of that size in Medium, both
  yellow, shown from the spoken number to its end (plus an optional `hold`). Pop 0.16 s from scale 0.82.
  Position `LAY["num"]`.

**10.13 Cards.**
- Used: three cards. `topic` after the hook: the podcast's name small in yellow (size 60) over the topic (138 wide;
  two lines of 126 vertical). `end` (16:9 last card): the same plus the episode title (size 62). `out` (9:16 last
  card): call to action (134 wide, 120 vertical) over the channel address (56 and 46). Lines fade in over 0.45 s
  while rising 14 px, with small delays (0.15, 0.27, 0.35, 0.55 s), and fade out in the last 0.25 s.
- Durations in the edit list: topic 1.9 s, last card 3.2 s (it was 2.4 s; reasons for the exact values not recorded).
- Why two endings: see 5.5.

**10.14 The podcast's own mark on the closing cards.**
- Used: the logo with rounded corners (radius 0.22 x size), 150 px wide / 190 px vertical, above the text, with the
  same fade and rise (`marks` in `build_texts()`).
- Owner's request, with the channel address for the Instagram card.

**10.15 Captions in the audience's script.**
- Used: borrowed English words that the speakers say are written as their plain Persian equivalents in the captions.
  The voice is unchanged.
- History: the owner first asked for such words in Latin letters (10.4 was built for that), then asked for Persian
  equivalents instead. The second request stands.

**10.16 Captions must match what is said.**
- Case: one caption paraphrased the host; it was split and corrected to the spoken words after reading the
  recogniser's transcript of the mix.

**10.17 Text cache and parallel workers.**
- Used: each worker writes a mask under a name that includes its process id and then renames it into place
  (`tztext.py mask()`).
- Failed before: two workers wrote the same word at once and a vertical render worker died.

**10.18 No name strap.**
- See 4.8.

**10.19 Dormant: list words snapped to a musical pulse.**
- `build_texts()` can move each list word to the nearest eighth note of a `pulse` (never more than 0.15 s from the
  word). It was made for soundtrack attempt 3 (13.5). The final edit list has no `pulse`, so it does nothing.

---

## 11. Clean and level the voices

**11.1 Match levels per exchange, not per clip.**
- Used (`v2.py sound()`): for each `beat`, take the samples whose 10 ms level is above -38 dB, and set one gain so
  their RMS is -21 dB. The gain is limited to 0.45 to 2.2 (about -7 to +7 dB).
- Why: clips come from different minutes with different levels.
- Reasons for -21 and the limits are not recorded.

**11.2 Long, gentle edges where a cut sits in a pause.**
- Used: fade-in 45 ms if the first 20 ms of the run are below -38 dB, else 15 ms. Fade-out 100 ms if the last 20 ms
  are quiet, else 30 ms, with a power 1.5 curve. A clip may set its own `fadein`.
- Failed before: 20 ms in and 35 ms out everywhere. In the agent's own review of the "bad" sound edit, short fades
  on tightly cut pauses were one of the faults.

**11.3 Remove background noise with a speech-enhancement model, and keep a little of the original.**
- Used: DeepFilterNet3, 48 kHz streaming ONNX export, on the CPU (`build/tzdenoise.py enhance()`); the output is
  mixed as 97 % cleaned + 3 % original (`sound(keep=0.03)`; the function's own default is 0.06).
- Why keep some: with none, the room vanishes and voices sound processed.
- Measured: with 12 % kept, noise between words fell from -50.6 to -60.9 dB. With 6 %, to -63.1 dB. With 3 %, about 2
  dB further (-62.7 to -64.7 dB on the same material). Speech level changed by 0.3 to 0.8 dB before re-matching.
  The recogniser still heard every key line.
- Owner's ear: heard a before/after file at 6 % and found it much better, with a little further to go, but only if
  speech is not harmed. 3 % plus 11.9 was the answer.

**11.4 Run the model with a lead-in.**
- Used: each run is processed from 1.5 s before to 0.3 s after, and the extra is cut off (`sound()` `cleaned()`).
- Why: the model needs time to settle before the first word.

**11.5 Model details that are easy to get wrong.**
- Used: frames of 512 samples. All state tensors start at zero except `erb_norm_state` (a line from -60 to -90 over
  32 bands) and `band_unit_norm_state` (a line from 0.001 to 0.0001 over 96 bands). The output is late by a few
  frames: the lag is found by cross-correlation over the first 12 s and removed (accepted if under 6 frames).
- Measured: lag 1536 samples (3 frames). Reason for the two start values is not recorded.

**11.6 What failed first: RNNoise and spectral denoise.**
- Measured: three RNNoise models (ffmpeg `arnndn`, full strength) lowered the noise floor by about 9 dB but lowered
  speech by 2.0 to 3.6 dB. ffmpeg `afftdn` did not lower the floor at all. RNNoise was then blended 60/40 with the
  untouched voice: only 4.5 dB of noise reduction.
- Owner's ear: the noise was still strong.

**11.7 Measure noise in frames, split into "between words" and "talking".**
- Used: 20 ms frames of the placed, uncleaned dialogue. "Between words" = level between -75 and -42 dB. "Talking" =
  above -30 dB. `sound()` prints both before and after cleaning.
- Failed before: the first check looked only at pauses, where the source is already gated (2.6), and understated the
  noise under speech. An early version of the metric also used a wrong sample mask.

**11.8 Re-match speech level after cleaning.**
- Used: the cleaned dialogue is scaled so its mean level in talking frames equals the raw one. Printed: speech level
  -21.5 to -21.5 dB.

**11.9 Push what is left between words down a little, slowly, only far below speech.**
- Used: a gentle downward expander on 20 ms frames: no extra reduction above -47 dB, rising to 8 dB at -55 dB and
  below; never within 40 ms before or 140 ms after anything louder; smoothed with a 7-frame Hann window.
- Measured: -64.6 dB cleaned to -67.2 dB final on the first build; -63.3 to -65.5 dB on the final cut.
- Why so careful: the owner allowed more cleaning only if speech is not harmed.

**11.10 High-pass the dialogue.**
- Used: second-order Butterworth high-pass at 70 Hz on the cleaned dialogue.

**11.11 A whisper of room, and none over black.**
- Used: a 3.1 s pause from the source (ours: 2460.0 to 2463.1 s) looped with a 0.4 s crossfade, at -58 dB RMS, under
  everything, but switched off over black items with 60 ms edges.
- Why: voices should not fall to digital silence between words. Over a black screen the owner asked for complete
  silence.
- History: the earlier builder laid the tone at -49 dB under clips only. Reason for -58 is not recorded.

**11.12 Lift one piece by hand when needed.**
- Used: `gain_db` on a clip (3.0 on the cut-in word).
- Found: with the music dip alone the recogniser missed the word; with +3 dB and the dip it heard it (13.17).

**11.13 Give the owner a before/after file.**
- Used: about 22 s of original voices, a short gap, then the same 22 s cleaned, level-matched.

**11.14 What the source audio is like.**
- Gated, clipped in places, -12 LUFS. The first builder controlled peaks with a soft clipper on audio that was
  already clipped; that was one of the faults (14.3).

---

## 12. Choose and read the music

**12.1 Judge the arrangement, not the genre.**
- Detail: under a voice you need an open mid-range, a restrained melody, a steady pulse and controlled dynamics.
  Bright lead piano, guitar or synth lines and sudden drops fight speech. Busier textures belong where nobody talks.
  Always audition against the actual dialogue. (Audio Network; Pippit; vendor blogs)
- Failed before: tracks picked by genre label (13.3, 13.4).

**12.2 Score for speech should not be memorable.**
- Detail: "the opposite of memorable"; no music under the pivotal revelation; lead instruments (violin, trumpet,
  voice) fight speech. (Descript)

**12.3 Read the composer's own description.**
- Case: two of the four tracks the owner named are described by their composer as building to an "epic" finish. That
  is what had felt like an epic film. The chosen piece is described as contemplative, with piano, strings and synth.

**12.4 Make a per-bar map of the track.**
- Used: `build/music_map.py` prints, for every bar: level, share of energy in the speech band (1 to 4 kHz), bass
  (below 150 Hz), air (above 6 kHz), onsets per second, and how much the spectrum changed from the bar before.
  Bars whose change is above the 85th percentile are marked as section starts. An onset is a frame whose spectral
  flux is above the 90th percentile.
- Why: steady sections sit under exposition; new sections mark escalation; the speech-band share says where the
  music will fight a voice. (Derek Lieu, "How to prepare music for editing"; No Film School / Oliveira)
- It is a decision aid, not a substitute for ears.

**12.5 Beat grid, and its trap.**
- Used: `build/music_grid.py grid()`: onset strength from a 1024/256 STFT, median-filtered over about 1 s; the best
  tempo between 85 and 135 bpm in steps of 0.02 with 24 phases; then a fine phase search (plus/minus 50 ms in 2 ms
  steps). A bar is taken as four beats.
- Failed: on our track it locked to 80 bpm and a 3.0 s bar. The real bar is 3.375 s, six beats of 0.5625 s (6/8).
  The search range and the four-beats rule were both wrong for this piece.

**12.6 Look at a spectrogram with bar lines.**
- Used: `build/music_spec.py`: log-frequency picture, 40 Hz to 12 kHz, 2400 x 900, STFT 4096 with 10 ms hop, 70 dB
  range, beat ticks and a full line every `per_bar` beats (6 for our track).
- Why: chord changes, entrances and drops are visible; section lengths give the true bar. This is how the wrong grid
  in 12.5 was noticed.
- Found: agent's eye.

**12.7 Fit the true bar length.**
- Used (a scratch script, not in `build/`): onset flux from an STFT (2048, 5 ms hop), median-filtered; for each
  candidate period in a range (3.30 to 3.45 s in 0.5 ms steps) and each phase (10 ms steps), average the flux at the
  grid points and their neighbours; take the best. Repeat for the beat.
- Result: bar 3.375 s, first bar line at 0.70 to 0.71 s. Stored as `score.bar` and `score.first_bar` in the edit
  list.

**12.8 Check the onsets at the bar lines you plan to use.**
- Used: for each planned bar, the strongest onset within plus/minus 0.25 s of the grid time. If the note is not on
  the line, the cue will not feel in time.

**12.9 Write down the piece's structure in bars.**
- Used: quiet opening figure; where the bass enters; where the arpeggio starts; where the full theme arrives; the
  composer's own drop to near silence; the real ending. Ours is in the last section.
- Why: entrances, stops and the ending are then chosen from the music, not laid on it.

**12.10 Prepare the file.**
- Used: 48 kHz stereo 16-bit WAV (`tzcue.load()` asserts this). The builder high-passes the track at 32 Hz
  (`tzcue.build()`); reason for 32 Hz not recorded.

**12.11 Licence and credit.**
- Used: 'Chasing Daylight' by Scott Buckley, CC BY 4.0. The credit line must be in the video description. It is
  stored in `score.credit` and printed on the cue sheet.

**12.12 A shortlist behind one clip is not a way to choose.**
- See 13.6.

**12.13 Key estimate.**
- Used: `music_map.py` correlates the track's pitch-class energy (60 to 2000 Hz) with the Krumhansl major and minor
  profiles. Two of the owner's candidate tracks measured in the same key, so one was kept as a fallback.

---

## 13. Cut the music to the story

**13.1 Music is cut, not laid.**
- Detail: trailer editors have the music before they cut. They map its sections and put the picture on it. Music must
  keep progressing, and each change lands after a piece of information. Do not start too strong; build to the finish.
  (Derek Lieu, "How to prepare music for editing"; No Film School / Oliveira; Rowney & Gonzales and Chaisson, via
  Jonny Elwyn)
- "A moment can fail because of its music placement, not its content." (Chris Macdonald, via Jonny Elwyn)
- The common fault of our first four soundtracks: the picture was locked first and music fitted afterwards, so no
  musical event could land on a story event; and music was treated as mood.

**13.2 Attempt 1: one cinematic track as a bed. Rejected.**
- What: an orchestral library track ('Emergent', by the composer of the final piece) under almost everything,
  stopping dead for one short line, its climax under the long passage. Speech sat 16.5 dB above the music in the first half and 12.3 dB in the passage (measured).
- Owner's ear: it felt like an epic film, too big for a conversation; the owner asked for something livelier, current, a
  little playful but still fairly formal.
- What it broke: wall to wall, started strong, the climax of an "epic" piece under talk.

**13.3 Attempt 2: three upbeat stock tracks, spliced on computed bar lines. Rejected.**
- What: three library tracks ('Werq', 'Loopster', 'Talent in the Air') at 108 to 125 bpm, each edited by a
  bar-accurate editor (`v2.py audio()`, kept in the code for
  reference): opening phrase, stop, restart after the card, jump to a stripped-down section, fade, build, full
  section, last phrase. Splices on computed bar lines with 8 ms crossfades; a synthetic reverb tail at each stop;
  music level following the speech envelope (9 dB down under speech).
- Owner's ear: the sound edit was bad. The owner told the agent to forget the brief and decide.
- The agent's own review, seven faults: tracks picked without hearing them, by genre label; a bed under nearly
  everything; a fixed beat unrelated to the speech; level control that pumped (music swelling in every gap);
  splices inside the tracks placed by calculation; too many moves (stop, restart, jump, fade, build, return, stop in
  100 s); voices assembled as a patchwork with short fades and a soft clipper.

**13.4 What survives of attempt 2 in the code.**
- `v2.py audio()` and the `musics` block it reads are dormant. Its constants are listed in the index as legacy.
  Do not ship them as a method.

**13.5 Attempt 3: a score written by the agent. Rejected.**
- What: three short cues and three silences, written note by note against the words, played on sampled
  public-domain grand piano (soft layers) with pads made by stretching the same piano; a light pulse at 100 bpm
  under the host's list, with each list word moved onto a note of the pulse; no library track.
- Owner's ear: the owner did not like the music itself.
- Lesson: an agent that cannot hear should not write the music. The earlier lesson "never use a library track" was
  an over-correction; see 13.7.

**13.6 Attempt 4: a ten-track shortlist behind the same clip. Rejected.**
- What: one file with ten candidates, 21 s each: 6.5 s alone, then under the host's list, then under the long
  passage; number, title and source on screen.
- Owner's ear: none of them; the approach was biased; it is not about choosing a song and putting it behind the
  video. The owner asked for research into successful cases and principles, and named four tracks by one composer that
  could be good.
- What it broke: it was "choose a song and put it behind the video" in its purest form.

**13.7 Attempt 5: one piece, cut into cues on its own bar lines. Accepted, then refined.**
- What: one of the four tracks the owner named, chosen by its measured structure (12.9). Used in its own order, never
  spliced inside a phrase: three entrances, three endings. Nothing added: no whooshes, no hits.
- Owner's ear: much better. The notes that followed then led to 5b and 5c:
  - 5a: the third cue entered with one rising bar about a second into the speaker's sentence, and the full theme
    arrived on the next cut. The owner heard the music as late and out of sync.
  - 5b: a 3.5 s black with the rising bar over it, the theme on the second phrase; plus an alternative mix with the
    black silent. The owner preferred music over the black to a silent black, but said that best of all would be the
    music beginning when the first word of the passage begins.
  - 5c (final): a 2.0 s black in complete silence; the theme starts on the first sound of the first word; eight bars
    later the composer's own drop falls on the first sound of the drop word.
- Real library pieces are fine. What the owner rejects is music treated as wallpaper.

**13.8 The cue model.**
- Used (`build/tzcue.py`, `score.cues` in the edit list): a cue takes whole bars `from`..`to` of the track, pins one
  bar line to a cut (`sync`), ends in one of three musical ways (`end`), has one level against speech (`level`, over
  reference bars `ref`) and a `lift` for places where nobody speaks, and carries a `why`.
- Why: every entrance, stop and change is then a musical event at a story event.

**13.9 Pin a bar line to a cut.**
- Used: `sync: {bar, item, edge, offset}`: the bar line `bar` sounds at the item's `t0` or `t1` plus `offset`
  seconds. Ours: bar 4 at the cut to the guest's silent face (offset -0.02); bar 8 at the start of the topic card
  (0.0); bar 40 at the first clip of the long passage (+0.08, because that clip starts 0.08 s before the first
  sound).
- Reason for -0.02 not recorded.

**13.10 Where music may enter.**
- Rule from the owner's notes: on the first sound of a line, on a cut, or before it over black. Never a second into a
  sentence.
- From research: it starts at a chosen spot, not with a slow fade-up. "Don't slowly fade up music. Choose a spot and
  start it there." (Jonathan Menjivar, This American Life, on Transom)
- Used (`tzcue.cue()`): a cue starts 12 ms before its first bar line with a 12 ms squared fade-in. A cue that starts
  at bar 0 starts 0.5 s before the first bar line with a 0.25 s fade-in: "the piece's own first breath".

**13.11 Three ways to end, never a fade under speech.**
- Used (`tzcue.ENDS`; hold after the bar line, fade length, how long the ending feeds a reverb, reverb RT60, reverb
  level):
  - `ring`: 0.34 s, 0.40 s, 0.9 s, 2.0 s, 0.55. The bar line's note sounds, then only its reverberation is left.
  - `cut`: -0.14 s, 0.12 s, 1.6 s, 1.5 s, 0.45. The phrase ends just before the next bar line; its reverberation
    hangs over the pause.
  - `button`: 0.95 s, 1.20 s, 2.0 s, 1.9 s, 0.50. The bar line's notes play out in the clear, over the last card.
- The reverb is made in code (`tzcue.impulse()`): decaying stereo noise, darker in its tail (low-pass 1800 Hz mixed
  in over the first half), band-limited 180 Hz to 6 kHz, with a 12 ms soft start. The send ramps up (power 1.5)
  before the fade.
- From research: a stop falls on a natural beat of the song, with a ring-out added so it does not sound clipped; end
  on the music's real ending or make a sting from a hit plus a reverb tail; never "slap on a crossfade". (Film
  Editing Pro; Frame.io)
- Reasons for the exact numbers are not recorded. `button` was first 1.05, 1.50, 2.2, 2.6 and was shortened.

**13.12 Key lines play dry.**
- Used: the hook has no music. The guest's short answer has none (the music stops 1.6 s before it). The open
  question and the black after it have none (about 7 s).
- From research: to underline a line, pull the music out just before it; let stark moments play dry; no music under
  the pivotal revelation. (This American Life on Transom; Descript)

**13.13 Let the music's own drop clear the key clause.**
- Used: the composer's own breakdown (bar 48 of ours) falls on the first sound of the drop word, so the last clause of
  the passage stands in the clear.
- Related idea from research, the "post": music alone for 2 to 7 s after a line so it can land, with a change in the
  music hitting exactly as the voice ends. (This American Life on Transom)

**13.14 Silence over black is digital silence.**
- Used: a 2.0 s black before the long passage with no music and no room tone (11.11). It was 1.0 s; the owner asked
  for a longer pause. Measured: peak 0 in the finished mix.

**13.15 Size the pauses so story events fall on bar lines with no splice.**
- Used: the pauses between phrases of the long passage (0.165 s) are the value that makes "first word to drop word"
  exactly eight bars; the last clip's start is set so the last cut is exactly three bars after the drop.
- See "The two one-off fitting scripts as a method".
- Luck: in 5a the track's 27-second phrases happened to match existing cut points. Later this was made exact on
  purpose.

**13.16 One level per cue, set against the speech.**
- Used (`tzcue.build()`): gain = speech RMS x 10^(level/20) / music RMS over the cue's reference bars, where music RMS
  is taken between 150 Hz and 8 kHz ("what a listener hears as the music on ordinary speakers") and speech RMS over
  dialogue frames above -32 dB. `level` is -20 dB on all three cues.
- Measured in the finished mix: music 20.1, 20.1 and 21.7 dB under speech while someone talks.
- History: -18, -18, -16 at first; the owner asked for lower music (2 dB lower in the first two parts, 4 dB lower
  under the passage).
- From research (starting points, not rules): music 18 to 25 dB under the voice, about 10 to 14 dB under when it
  plays alone. (ProSoundWeb; Pro Moviemaker; Salford loudness study: no agreed standard)

**13.17 Come up a few dB only where nobody speaks, slowly.**
- Used: `lift` 0, 6 and 7 dB on the three cues, applied as lift x (1 - presence). Presence (`tzcue.presence()`) is 1
  where the dialogue is above -40 dB, extended 0.30 s before and 0.15 s after; pauses shorter than 0.9 s count as
  speech; the curve is smoothed with a 0.5 s Hann window.
- Measured: 14.8 dB under speech level in the clear on the second cue.
- Why: the first editor made the music follow every gap between words and it pumped (13.3). Lifts were raised (5 to
  6, 4 to 7) when levels were lowered, so the music "still comes up where nobody speaks".

**13.18 Pull back only the consonant band under a soft word.**
- Used: `clarity` ranges in the edit list (two in ours: the soft end of one phrase, and the cut-in word). Under them
  the music loses `clarity_db` = 11 dB between `clarity_lo` = 300 Hz and 6.5 kHz only, from 0.22 s before the range to
  0.05 s after, smoothed with a 0.3 s Hann window (`tzcue.build()`). Bass and air carry on, so the music does not
  seem to dip.
- Found by a ladder of tests, each judged by the recogniser:
  - 9 dB from 700 Hz: one phrase still misheard.
  - 10 dB from 300 Hz: both phrases heard right. 11 dB was kept as a margin.
  - After the passage was re-cut, the cut-in word was lost again; 10, 14 and 18 dB did not bring it back.
  - With the music almost fully out there, it was heard. So the music was the mask.
  - Starting the dip 0.22 s early (it had been 0.05 s) so it is fully open when the word begins: still lost.
  - A full stop before the word (7.4) plus a 3 dB lift of the word (11.12) plus 11 dB from 300 Hz: heard. Lift 3.5 dB
    with 13 dB also worked. No lift with 14 dB from 150 Hz did not.
- From research: cut the music 2 to 4 dB where the voice lives rather than only turning it down. (ProSoundWeb; Pro
  Moviemaker)

**13.19 A small permanent cut where consonants live.**
- Used: the whole music stem minus 0.3 x a band-pass at 2300 Hz, Q 0.9 (`tzcue.build()`): "one setting, no movement".
- Reasons for 2300, 0.9 and 0.3 are not recorded.

**13.20 No added effects.**
- Used: no risers, booms or whooshes.
- From research: copying the booms and risers of another show is the mistake; "You don't need the boom sound
  effects". (Anthony Smith in Inside Audio Marketing). Effects must be in the key and on the beat of the music;
  silence has to be planned in the picture edit. (Bryan Jerden, Designing Sound)
- Owner: rejected the designed sounds of version 1 and asked for music stops that feel mature, not childish.

**13.21 Few moves.**
- Used: three entrances, three endings in 96 s.
- From research: too many stops break the build (Film Editing Pro); more editing is not better editing (Derek Lieu);
  leave room to breathe between cues; reuse a theme rather than adding new cues (This American Life on Transom).

**13.22 Offer an alternative as a second mix on the same picture.**
- Used: `alt_from` and `soft_in` on a cue and `v2.py sound(alt=True)` built a second mix (music entering later and
  straight on its bar line) for the owner to compare. The final edit list no longer has these fields; the code path
  remains.

**13.23 Simple, neutral music keeps a dramatic moment from turning melodramatic.**
- From research: This American Life on Transom.
- Used: the quiet early bars of the piece sit under the tense middle of the story; the full theme is kept for the
  hopeful passage.

---

## 14. Mix and master

**14.1 No automatic ducking.**
- Used: music level is set once per cue (13.16) and moves only by the slow lift (13.17) and the short clarity dips
  (13.18).
- Failed before: the earlier editor multiplied the music by a curve that followed the speech envelope (low-pass at
  4 Hz, 9 dB range). It swelled in every gap between words.
- From research: automation by hand over auto-ducking. (ProSoundWeb; Pro Moviemaker)

**14.2 Master to -14 LUFS by measuring, not by formula.**
- Used (`v2.py sound()`): mix = music + dialogue + room. Start with +5 dB of gain (assumes a premaster near -19
  LUFS), run the limiter, measure integrated loudness with ffmpeg `ebur128`, correct the gain, repeat up to four
  times, stop within 0.2 LU of -14.
- Result: -14.0 LUFS, true peak -1.4 dBFS.

**14.3 A real look-ahead limiter.**
- Used: ffmpeg `alimiter=limit=0.84:attack=4:release=90:level=disabled` (0.84 is about -1.5 dBFS).
- Failed before: a tanh soft clipper in a loop (ceiling from -2.0 dB down in 0.8 dB steps until the true peak was
  under -1.0). On a source that is already clipped this was one of the faults in 13.3.
- Reasons for 4 ms and 90 ms are not recorded.

**14.4 Keep headroom in the file that feeds the limiter.**
- Used: the premaster is written at half level and ffmpeg applies `volume=2.0` before the limiter.
- Why: reason not recorded in a comment; it keeps peaks above full scale from being clipped by the file before the
  limiter sees them.

**14.5 Nothing may hang over the end.**
- Used: the last 0.5 s of the music stem fades out with a squared curve.
- Why: the 16:9 file is followed directly by the episode.

**14.6 Deliver stems.**
- Used: `out/<name>_stems/dialogue.wav`, `music.wav`, `room.wav`, at the master gain.
- Why: someone with ears can rebalance in minutes.

**14.7 Audio codec.**
- Used: AAC at 320 kbit/s in the final files (`v2.py mux()`).

---

## 15. Check without ears or eyes

**15.1 Transcribe the finished mix and read it against the script.**
- Used: `build/asr_check.py <wav>`: converts to mono Vorbis, sends it to the recogniser (same model and language
  hints as 3.1), prints words with times in lines (a new line after a 0.9 s gap or 12 words).
- Why: if a machine can no longer hear a line under the music, a listener on a phone may not either.

**15.2 Transcribe the dialogue stem too, to tell masking from a source problem.**
- Case: one word was written wrongly by the recogniser in the mix and also on the voice-only track. That sound is
  untouched source; the mix is not at fault.
- Case: the cut-in word was right on the voice-only track and wrong in the mix: masking, fixed in 13.18.

**15.3 Prove the cause before turning knobs.**
- Used: take the music almost fully out under the problem word (40 dB from 40 Hz) as a test. If the word comes back,
  the music is the mask; then search for the mildest setting that still works.

**15.4 Check sync by measuring word onsets against bar lines.**
- Used: onset = first 5 ms window above -34 dB in the dialogue stem near the expected time; bar-line times from the
  cue sheet.
- Measured, normal cut: first word and bar line both at 55.53 s; drop word 82.525 s, drop 82.53 s; last cut and the
  button's bar line both 92.65 s. Faster cut: 48.59, 72.21, 78.96 s. Speeded words sat within 5 ms of where the
  timeline says.

**15.5 Check silence as a number.**
- Used: peak of the finished mix over the black before the long passage: 0.

**15.6 Print level tables around every entrance and ending, and look for clicks.**
- Used: music and dialogue level in 0.1 s steps (0.05 s at entrances) around each event; the five largest
  sample-to-sample jumps in the music stem.

**15.7 Put "music below speech" on the cue sheet.**
- Used (`v2.py sound()`): per cue, speech RMS against music RMS (150 Hz to 8 kHz) where presence is above 0.9 ("under
  talk") and where it is below 0.2 ("in the clear").

**15.8 Stills, strips and contact sheets.**
- Used: `v2.py stills <shape> t1,t2,...` renders finished frames at chosen times; `strip <shape> t` renders 8 frames
  at 1/12 s steps to see a text animation; frames pulled from the finished file at key moments are tiled into one
  sheet with times written on them.
- Limit: frames, not motion.

**15.9 Look for burned-in graphics in the finished file.**
- Used in version 1: 34 frames of the main file and 22 of the vertical one, none with a banner.

**15.10 Lip sync by construction.**
- Speaking shots use picture and sound from the same source time, so lips match. This was not watched.

**15.11 Know when the recogniser cannot judge.**
- Case: at 8/7 speed the recogniser misheard the host's first line and the cut-in word even on the voice-only track.
  Stronger settings (+5 dB / 14 dB, +6 dB / 18 dB) changed nothing. It cannot say whether those spots are clear, so
  the owner was asked to listen to two named times.

**15.12 Always say what was not checked.**
- Used in every report: whether the music moves the listener, whether the stops feel right, whether a splice sounds
  clean, and anything in motion, are the owner's to judge.

**15.13 Keep worker error output.**
- Used: each render worker writes stderr to `work/<name>/seg_<shape>/segNN.log`.
- Failed before: stderr was thrown away and a failed vertical render gave no reason.

**15.14 A sound map picture.**
- Used once: dialogue and music levels over time with cue markers, as one image, to read the whole mix at a glance.
  Agent's eye.

---

## 16. Render and make versions

**16.1 Give the upscaler a fixed input size per session.**
- Used (`build/tzsr.py session()`): one ONNX Runtime session per input height and width, with the free dimensions
  overridden, on the CoreML provider with flag 16 (ML Program format).
- Measured: about 0.56 s per 640x360 region with a free input size against 0.14 s with a fixed one. A later benchmark
  at 672x392: 3.49 s free, 0.19 s fixed with default flags, 0.141 s fixed with flag 16. CPU: 1.65 s.
- Found: the owner asked whether the render was as fast as the machine allows. It was not.

**16.2 Upscale only what a panel needs.**
- Used: per-panel regions (9.4). A region of up to 420,000 pixels goes through in one call; larger ones in 640x360
  tiles with 16 px of mirrored padding (`tzsr.upscale4_tiled()`).
- Failed before: whole 1280x720 frames in one call took minutes each; then whole frames in tiles (2,279 frames, far
  more pixels than the panels show).
- Scale: 2,828 regions for 2,435 frames in 16:9.

**16.3 Render shots in parallel processes and join without re-encoding.**
- Used (`v2.py video()`): 4 workers, each given a run of whole shots with roughly equal frame counts; each writes one
  segment file; the segments are joined with the concat demuxer and `-c copy` (`mux()`).
- Why: colour, layout and text work was single-threaded.
- Note: a second upscaling worker on the same GPU was no faster than one.

**16.4 Render times we measured.**
- 16:9 from an empty cache, four workers: 7 min 40 s (the slow path was heading for about 28 min).
- 9:16 with a partly warm cache: 4 min 08 s. Both shapes with a partly warm cache: about 9 min 20 s.
- Re-render with a warm cache (text, sound or timing changed): about 2 min per shape.
- Sound stage alone: about 23 s. Speed-up over the first path: about 4 to 5 times, not 10.

**16.5 Draft mode.**
- Used: `--draft` skips the model (plain enlargement with sharpening), halves the size and lowers the bitrate.

**16.6 Sound and picture are joined last.**
- Used: `v2.py mux <shape> <key>` copies the picture and encodes only the sound. A new mix does not need a new
  render.

**16.7 Two shapes from one edit list.**
- Used: 1920x1080 and 1080x1920 (`v2.py setup()`), the same cut, different layout (8.7), per-shape views (6.6) and
  last card (10.13).

**16.8 Read exact source frames.**
- Used (`tzplan.frames_idx()`): seek to (n - 0.5) / fps so the first decoded frame is frame n. The cache (9.5) is
  keyed by frame number.

**16.9 A faster version: speed up picture and speech, not the music.**
- Used: `speed` in the edit list (8/7). Picture: output frame k shows source frame round(k x speed), so some frames
  are passed over, with no blending (`v2.py Source.get()`). Speech: ffmpeg `atempo` (tempo without pitch change),
  with 0.25 s of silence padded on each side and the result cut to the exact new length (`v2.py faster()`). Cards
  shorten too. Music plays at its own speed and is re-pinned (see the method section).
- Owner asked for about 20 % faster with the music not sped up. 14 % was built because of the bar fit.

**16.10 After a clean-up, know what rebuilds.**
- The upscale cache, render segments and text masks rebuild on the next render (about 8 min per shape again). Mixes
  and stems come back from one `sound` run, which must be run before `mux`.

---

## 17. Review with the owner and iterate

**17.1 The rounds, in order.**
1. Design board with four concepts: approved.
2. Version 1 (75 s wide, 41 s vertical): rejected on all fronts. Asked for a story that draws people to the full
   episode, no surface symbolism, higher picture quality, real music and clean voices, modest titles, 1 to 2
   minutes, and a separate Instagram version.
3. Version 2 picture and story: not criticised again. Asked whether the render could be ten times faster (16.1).
4. Soundtrack 1: too epic (13.2). A note during the work: be thoughtful about every part; the music may need stops
   and special moments, but mature, not childish.
5. Soundtrack 2: bad; decide yourself (13.3). A side note: remove voice noise if it can be done reliably and with no
   harm to the conversation.
6. Soundtrack 3: disliked the music itself, and the noise (13.5, 11.6).
7. Shortlist: none; biased approach; do research (13.6). Voice clean-up: much better (11.3).
8. Clarified that "teaser" means opening highlight (5.5).
9. Soundtrack 5: much better. Asked for jump cuts to remove pauses in the long talk, for the music not to enter
   late, for a longer pause before the long talk, and to try that stretch with the music silent. A short insert such
   as a laugh was welcome but optional (not done).
10. Follow-up notes: remove the filler sounds; lower the music; do not change the view at every cut; silent black;
    music should begin with the first word; Persian words in captions; logo and channel address; also a version
    about 20 % faster with the music not sped up.
11. Final files accepted for now; the owner asked to clean the project and keep only what is needed.

**17.2 Report in three parts every time.**
- What changed; what was checked by machine (with numbers); what only the owner can judge, as named times.

**17.3 Give a cue sheet.**
- Used: `out/<name>_cue_sheet.md`: a table of times and what the sound does at each, the pause and level facts, and
  the credit line. "If a moment feels wrong, tell me its time from this list."
- Why: the owner can point at one event instead of describing a feeling.

**17.4 Let the owner compare by ear with files, not descriptions.**
- Used: a before/after voice file (11.13); two mixes on the same picture (13.22).
- Not this way: a shortlist of songs behind one clip (13.6).

**17.5 After a rejection, fix the craft; do not jump to the opposite style.**
- What happened: epic, then upbeat stock, then a home-made piano score. Each swing kept the real fault (13.1).

**17.6 When taste is questioned, do research and write it down with sources.**
- Used: `docs/research/soundtrack_and_open_highlight.md`. The design that followed was accepted.

**17.7 Turn a note about one moment into a rule.**
- Example: "the music came in late here" became "music events land on the first sound of a word, on a cut, or over
  black" (13.10). "Too many view changes here" became "one view per thought" (7.9).

**17.8 Notes arrive while a render runs.**
- What happened: three follow-up notes came during renders. The render was stopped, the notes were folded in, and
  one render followed. Cheap re-renders (16.4, 16.6) make this possible.

**17.9 Keep a review board, but remember 5.4.**
- Used: a private page with the analysis, concepts, plan and a report after each round, built from
  `docs/plan/teaser/plan_data.json`.

**17.10 What was still open at the end.**
- The owner's verdict by ear on the refined cut, on the faster version, and on the cut-in word; whether a
  higher-resolution original exists.

---

## The two one-off fitting scripts as a method

Two scripts in the episode project will not be shipped: `build/passage_fit.py` and `build/fast_fit.py`. Both rewrite
an edit list so that story events fall on bar lines of the music without splicing the music. Below, each is written
as a procedure that can be redone by hand or re-coded for another episode and track. Every number from the scripts
appears and is marked **(ours)**: it is our episode's value, not a rule. All times are source seconds unless stated.

### A. Fit a long passage to the bars by sizing its pauses (`passage_fit.py`)

Goal: event A (first sound of the first word) and event B (first sound of the drop word) are exactly N bars apart;
the final cut is exactly M bars after B.

Inputs:

- Bar length `B` of the track: 3.375 s **(ours)**. N = 8, M = 3 **(ours)**, so the targets are 27.0 s and 10.125 s.
- A base edit list: `edit/T2_before_tighten.edl.json` **(ours)**. Output: `edit/T2.edl.json`.
- For every phrase of the passage, its voice start and voice end. Measure them with the silence finder (7.1): the
  voice start is the end of the silence before the phrase; the voice end is the start of the silence after it.

Step 1. List the phrases and decide what is dropped.

- A filler word at the start of a phrase is dropped by using the next word's voice start. **(ours)**: two fillers;
  one phrase starts at 3293.460 instead of 3292.750, another at 3302.070 instead of 3301.640.
- A held filler vowel (7.8) is dropped by ending a clip before it and starting the next clip at the next word.
  **(ours)**: clip ends at 3311.80 and 3381.92; next clips start at 3312.29 and 3382.78.

Step 2. Mark the edges that must not move, and the special tails. **(ours)**, as in the script's phrase table:

| Phrase | Voice start | Voice end | View | Zoom | Fixed edges and options |
|---|---|---|---|---|---|
| e1 | 3275.175 | 3276.145 | G | 1.0 to 1.01 | start = voice start - 0.08; flag `warm` (unused) |
| e2 | 3276.555 | 3279.885 | G | 1.06 to 1.09 | tail 0.115 (soft last word) |
| e3 | 3281.090 | 3283.280 | G | 1.09 to 1.11 | tail 0.22 (full stop before the cut-in word) |
| e4 | fixed | 3284.865 | W in 16:9, GH in 9:16 | 1.06 to 1.05 | start 3284.04 (the splice); `fadein` 0.014; `gain_db` 3.0 |
| e5 | 3286.090 | fixed | W in 16:9, GH in 9:16 | 1.05 to 1.0 | end 3291.70; `mute_tail` 0.05 |
| e7 | 3293.460 | 3294.875 | G | 1.0 to 1.02 | filler before it dropped |
| e8 | 3295.775 | 3297.680 | G | 1.02 to 1.04 | |
| e9 | 3298.470 | 3301.295 | G | 1.04 to 1.07 | |
| e10 | 3302.070 | 3303.495 | GH | 1.0 to 1.01 | filler before it dropped |
| e11a | 3303.845 | 3304.175 | GH | 1.01 to 1.015 | |
| e11b | 3304.475 | 3305.655 | GH | 1.015 to 1.03 | |
| e12 | 3306.190 | 3309.160 | GH | 1.03 to 1.05 | |
| e13 | fixed | fixed | G | 1.10 to 1.14 | start 3309.84 - 0.12; end 3311.80 (drop word, the speaker's own pause, two more words) |
| e14 | fixed | fixed | W | 1.08 to 1.0 | start 3312.29; end 3314.63; `mute_tail` 0.33 |

The last question, after the passage **(ours)**: its second piece is fixed at 3382.78 to 3384.08; its first piece
ends at 3381.92 (before a held vowel) and its start is solved in step 5. Both use view G, `maxbottom` 584, zoom 1.0
to 1.05 and 1.05 to 1.07.

Step 3. Clip edges for a trial pause `g`.

- start = the fixed start if there is one, else voice start - g/2
- end = the fixed end if there is one, else voice end + (the special tail if there is one, else g/2)
- Round to 1 ms. Between two ordinary phrases the pause is therefore exactly `g`.

Step 4. Solve for `g`.

- span(g) = output time from event A to event B. Walk the clips in order, adding their lengths. At A's clip note
  t_A = time so far + (A's voice start - clip start). At B's clip note t_B = time so far + (B's voice start - clip
  start). span = t_B - t_A. **(ours)**: A's voice start 3275.175 in e1, B's 3309.84 in e13.
- Bisection: lower bound 0.04 s, upper bound 0.9 s, 40 halvings **(ours)**. If span(g) is above N x B, lower the
  upper bound, else raise the lower bound.
- Result **(ours)**: g = 0.165 s; span 26.995 s (5 ms short of 27.0 because clip edges are rounded); passage 31.38 s.
- If `g` comes out too small to sound natural, make room and solve again. **(ours)**: when A was moved to the first
  word, g came out at 0.103 s. One more filler word was dropped, the tail before the cut-in word went from 0.30 to
  0.22 s and the lead before the drop word from 0.20 to 0.12 s; then g = 0.165 s.

Step 5. Pin the final cut M bars after B.

- after = output time from B to the end of the last clip, leaving out the one adjustable clip.
  **(ours)**: (3311.80 - 3309.84) + (3314.63 - 3312.29) + (3384.08 - 3382.78) = 1.96 + 2.34 + 1.30 = 5.60 s.
- The adjustable clip must last M x B - after. **(ours)**: 10.125 - 5.60 = 4.525 s, so it starts at
  3381.92 - 4.525 = 3377.395.
- Check the breath this leaves before its first word. **(ours)**: first word at 3378.03, breath 0.64 s.

Step 6. Write the new clips over the old ones and patch the rest of the list. Assert that every replaced text occurs
exactly once. **(ours)**:

- Black before the passage: 1.0 s becomes 2.0 s.
- Third music cue: `from` 39 becomes 40; `sync` moves from the third phrase's clip to the first clip with offset
  0.0 becoming 0.08 (the lead of e1); `to` 51 and `end` "button" stay; the `why` text is rewritten.
- Levels: first cue -18.0 becomes -20.0 (reference bars 0 to 4, lift 0.0 unchanged). Second cue -18.0 becomes -20.0
  and lift 5.0 becomes 6.0 (reference bars 8 to 16). Third cue -16.0 becomes -20.0 and lift 4.0 becomes 7.0
  (reference bars 40 to 48).
- Captions re-split where a held vowel was cut: 3311.19-3312.2 and 3312.25-3314.25 become 3311.26-3311.78,
  3312.36-3312.92 and 3312.93-3314.2; 3380.67-3383.4 becomes 3380.67-3381.85 and 3382.84-3383.38.
- Captions that lost a filler start later: 3292.74 becomes 3293.46; 3301.41 becomes 3302.07.
- Four captions and one list word get the Persian equivalent of a borrowed English word (10.15).
- The channel line of the last card and a `logo` field are set.

Step 7. Parse the result as JSON, write it, print `g`, the span, the passage length and the breath.

Step 8. Rebuild the sound and check: recogniser on the mix (15.1) and onsets against bar lines (15.4).
**(ours)**: 55.53 s and 55.53 s; 82.525 s and 82.53 s; 92.65 s and 92.65 s.

### B. Make a faster version without changing the music's speed (`fast_fit.py`)

Goal: picture and speech run faster; the music keeps its tempo; every entrance and ending still falls on a bar
line, with no splice.

Inputs: the fitted edit list (`edit/T2.edl.json` **(ours)**), bar length 3.375 s **(ours)**. Output:
`edit/T2F.edl.json`.

Step 1. Choose the speed from the bars, not from a percentage.

- A stretch that lasts N bars at normal speed lasts N / speed bars. Choose speed = N / (N - k) for a small whole k.
- **(ours)**: both pinned stretches are 8 bars (27 s): topic card to the open question, and first word to drop word.
  Speed 8/7 = 1.142857 makes each exactly 7 bars. The owner had asked for about 20 %; 14 % was the nearest speed that
  keeps the fit.
- Write `"speed": 1.142857` and a new name into the list.

Step 2. Re-pin each cue by dropping whole or half bars. **(ours)**:

- First cue (4 bars before the cut to the guest's face): `to` 4 becomes 3.5, `sync.bar` 4 becomes 3.5, reference
  bars 0 to 4 become 0 to 3. It stops on the half bar, a strong beat in 6/8.
- Second cue: `from` 8 becomes 9 and `sync.bar` 8 becomes 9. It starts one bar into its phrase and still ends where
  the phrase ends (bar 16).
- Third cue: `from` 40 becomes 41, `to` 51 becomes 50, `sync.bar` 41. Its offset is divided by the speed: 0.08
  becomes 0.070. The theme starts one bar in, on the first word; the drop (bar 48) still falls on the drop word.

Step 3. Re-time everything after B so the final cut is a whole number of bars after B.

- need = K x B x speed source seconds between B and the final cut. **(ours)**: K = 2, need = 2 x 3.375 x 8/7 =
  7.714 s. (At normal speed it was 3 bars; 3 bars at 8/7 would be 2.625 bars, which is no bar line.)
- Trim fixed pieces first. **(ours)**: the wide shot becomes 3312.29 to 3314.36 with `mute_tail` 0.1 (it was 3314.63
  and 0.33). The last question becomes three pieces: 3378.72 to 3379.415 + 0.08; 3379.865 - 0.09 to 3381.92; 3382.78
  to 3384.08. That drops its two opening filler words and shortens a 0.45 s pause to 0.17 s.
- fixed = the lengths of those pieces. **(ours)**: 2.07 + 0.775 + 2.145 + 1.30 = 6.29 s.
- The breath after the drop word takes what is left: p = need - fixed - (length of the drop word) - (length of the
  words between the breath and the next cut). **(ours)**: 7.714 - 6.29 - 0.49 - (3311.80 - 3311.26 = 0.54) = 0.394 s.
- Guard: p must be a natural breath. **(ours)**: assert 0.2 < p < 0.6. If not, change what is trimmed.
- Split the breath over the cut: 40 % after the drop word, 60 % before the next word **(ours)**: tail 0.158, lead
  0.237. Clips: 3309.84 - 0.12 to 3310.33 + 0.158, zoom 1.10 to 1.12; then 3311.26 - 0.237 to 3311.8, zoom 1.12 to
  1.14. The other zooms **(ours)**: wide 1.08 to 1.0; the three last pieces 1.0 to 1.02, 1.02 to 1.05, 1.05 to 1.07,
  `maxbottom` 584.
- Remove the caption of the dropped words (3378.05 to 3378.66 **(ours)**).

Step 4. Parse, write, print the speed, the breath and the drop-to-cut time. **(ours)**: 1.1429; 0.39 s of source
(0.34 s on screen); 6.750 s = 2 bars.

Step 5. Build and check. **(ours)**: first word and bar line 48.59 s; drop word and drop 72.21 s; last cut and
button 78.96 s; black is digital silence. The recogniser could not judge two spots at this speed (15.11).

---

## Index of constants

Every number in `build/*.py` that affects the result. "Entry" is the numbered entry above that explains it. "n.r."
in the meaning column means the reason for the exact value is not recorded. Pure plumbing is left out.
`build/to_coldopen.py`, a format converter added on 2026-12-07 for the new repository, has no values of its own; it
restates values listed here.

### Current pipeline

| File | Function | Name or expression | Value | Meaning | Entry |
|---|---|---|---|---|---|
| `tzplan.py` | module | `SW, SH` | 1280, 720 | source frame size | 2.1 |
| `tzplan.py` | module | `SRC` | largest `*.mp4` in the project root | which file is the episode | 2.10 |
| `tzplan.py` | `load` | `speed` default | 1.0 | speed of picture and speech | 6.9 |
| `tzplan.py` | `runs` | touch tolerance | 1e-6 s | clips this close share one run of sound | 6.3 |
| `tzplan.py` | `out_time_near` | snap | nearest kept clip edge | where a time in a removed pause lands | 6.5 |
| `tzplan.py` | `frames_idx` | `fps`; seek | 24000/1001; (n - 0.5)/fps | exact source frame read | 16.8 |
| `tzplan.py` | `faces` | detector thresholds | 0.6, 0.3, 50 | YuNet score, NMS, top-k; 0.6 n.r. | 8.2 |
| `tzplan.py` | `faces` | minimum face width | 50 px | ignore background faces | 8.2 |
| `tzplan.py` | `faces` | left/right split | x = 620 | guest left of it, host right | 8.2 |
| `tzplan.py` | `face_track` | sampling | 3 fps, median | one steady face position per clip | 8.2 |
| `tzaudio.py` | module | `SR` | 48000 | working sample rate | 2.5 |
| `tzaudio.py` | `env_db` | `win` | 0.010 s | level window | 7.1 |
| `tzaudio.py` | `pauses` | `thr`, `min_len` | -37 dB, 0.18 s | what counts as a pause; n.r. | 7.1 |
| `tzaudio.py` | `quietest` | `radius`; window | 0.04 s; 5 ms, averaged in pairs | quietest point near a time | 7.1 |
| `tighten.py` | `silence` | `thr`, `reach`, step | -36 dB, 1.6 s, 5 ms | exact silent interval; n.r. | 7.1 |
| `tzdenoise.py` | module | `HOP` | 512 samples | model frame | 11.5 |
| `tzdenoise.py` | `enhance` | `keep` default | 0.06 (called with 0.03) | share of the original mixed back | 11.3 |
| `tzdenoise.py` | `enhance` | `erb_norm_state` start | line from -60 to -90, 32 values | model state start; n.r. | 11.5 |
| `tzdenoise.py` | `enhance` | `band_unit_norm_state` start | line from 0.001 to 0.0001, 96 values | model state start; n.r. | 11.5 |
| `tzdenoise.py` | `enhance` | end padding; lag search; lag limit | 4 frames; first 12 s; under 6 frames | time alignment of the output | 11.5 |
| `tzsr.py` | `session` | `coreml_flags` | "16" | ML Program format with fixed input size | 16.1 |
| `tzsr.py` | `upscale4` | scale | 4 | the model enlarges four times | 9.1 |
| `tzsr.py` | `upscale4_tiled` | `tw, th, pad` | 640, 360, 16 | tile size and mirrored padding | 16.2 |
| `tztext.py` | `mask` | canvas | width min(3800, max(300, letters x size x 0.9 + 200)); height 2.0 x size; baseline at height - 0.5 x size | room for one word; same baseline for all | 10.1 |
| `tztext.py` | `mask` | ASS style Encoding | -1 | right-to-left fix | 10.2 |
| `tztext.py` | `mask` | trim | columns above 0.02; margins 6 and 7 px | tight word box | 10.1 |
| `tztext.py` | `mask` | default font | Vazirmatn ExtraBold | caption face | 10.8 |
| `tztext.py` | `shadow` | blur | 0.07 x size | soft shadow | 10.10 |
| `tztext.py` | `draw` | `shade`; offset; alpha cut-off | 0.6; 0.045 x size down; 0.003 | shadow strength and place | 10.10 |
| `v2.py` | module | `WHITE`, `YELLOW`, `SOFT`, `GREY` (BGR) | (0.97, 0.97, 0.97), (0.24, 0.78, 1.0), (0.80, 0.84, 0.82), (0.55, 0.57, 0.56) | text colours; `GREY` is unused | 10.9 |
| `v2.py` | module | `BG` (BGR) | (0.035, 0.042, 0.040) | background behind panels and cards | 8.10 |
| `v2.py` | `back` | overshoot constants | 2.70158, 1.70158 | standard "back" ease | 10.7 |
| `v2.py` | `init` | `GRAD` | 1 - 0.55 x clip((y - 0.58H)/(0.42H))^1.6 | darker bottom under captions; n.r. | 9.9 |
| `v2.py` | `init` | `VIG` | 1 - 0.22 x max(r2 - 0.45, 0) | vignette; n.r. | 9.9 |
| `v2.py` | `init` (16:9) | `m`, `g`, `radius` | 36, 20, 26 px | panel margin, gap, corner radius | 8.7 |
| `v2.py` | `init` (16:9) | `cap_y`, `cap_y2`, `cap_fs`, `cap_w` | 940, 940, 92, 0.84 | caption centre, size, maximum width | 10.8 |
| `v2.py` | `init` (16:9) | `list`; `num` | (470, 450, 190); (1470, 400, 340) | centre x, centre y, size of list words and year numbers | 10.11, 10.12 |
| `v2.py` | `init` (16:9) | `single_frac`, `two_frac` | 0.135, 0.205 | face width as a share of crop width | 8.3 |
| `v2.py` | `init` (16:9) | `ax` | guest 0.42, host 0.58 | face position across a single view | 8.4 |
| `v2.py` | `init` (16:9) | `order` | guest, host | left to right | 8.7 |
| `v2.py` | `init` (9:16) | `m`, `g`, `ph`, top, `radius` | 28, 18, 800, 118, 30 px | stacked panels | 8.7 |
| `v2.py` | `init` (9:16) | `cap_y`, `cap_y2`, `cap_fs`, `cap_w` | 1335, 927, 104, 0.90 | caption centre (single; on the seam), size, width | 10.8, 8.7 |
| `v2.py` | `init` (9:16) | `list`; `num` | (540, 330, 170); (540, 350, 290) | list words and year numbers | 10.11, 10.12 |
| `v2.py` | `init` (9:16) | `single_frac`, `two_frac` | 0.21, 0.17 | face width as a share of crop width | 8.3 |
| `v2.py` | `init` (9:16) | `ax`; `order` | guest 0.45, host 0.55; host on top | face position; stacking order | 8.4, 8.7 |
| `v2.py` | `panels` | fallback faces | guest (320, 290, 88), host (850, 320, 72) | used when no face is found | 8.2 |
| `v2.py` | `panels` | wide crop; anchor | (30, 50, 1180, 663.75); (0.5, 0.45) | the wide shot; n.r. | 8.6 |
| `v2.py` | `panels` | vertical wide band | top y 620, height = width x 9/16 | wide shot in the vertical frame | 8.8 |
| `v2.py` | `panels` | single `ay`; panel `ax`, `ay` | 0.40; 0.47 guest, 0.53 host, 0.42 | face position in the crop | 8.4 |
| `v2.py` | `round_mask` | edge blur | 0.8 px | soft panel corners | 8.10 |
| `v2.py` | `compose` | zoom | linear from `zoom[0]` to `zoom[1]`, anchored on the face | slow push-in | 8.5 |
| `v2.py` | `compose` | vertical fill | crop (437, 0, 405, 720); 1/8 size; blur 6; x 0.42 | blurred backdrop behind the wide band | 8.8 |
| `v2.py` | `region` | margin; size step | 6 px; multiple of 32 | region given to the upscaler | 9.4 |
| `v2.py` | `region` | single-call limit | 420,000 px | larger regions are tiled | 16.2 |
| `v2.py` | `region` | blend | 0.85 model + 0.15 bicubic | n.r. | 9.3 |
| `v2.py` | `region` | cache JPEG quality | 94 | n.r. | 9.5 |
| `v2.py` | `sample` | pre-shrink rule | above 1.45: halve with area filter | n.r. | 9.6 |
| `v2.py` | `sample` | filter choice; draft sharpen | bicubic above scale 1.2, else Lanczos; 1.5 / -0.5, sigma 1.5 | resampling | 9.6 |
| `v2.py` | `grade` | highlight knee | above 0.74, minus 0.9 x excess squared | protect highlights | 9.7 |
| `v2.py` | `grade` | saturation; luma weights (B, G, R) | 1.08 + 0.05 x warmth; 0.114, 0.587, 0.299 | natural colour | 9.7 |
| `v2.py` | `grade` | gains B, G, R | 0.975 - 0.05 x warmth, 0.975, 1.0 + 0.035 x warmth | remove green cast; warmth | 9.7 |
| `v2.py` | `grade` | contrast | (x - 0.42) x 1.09 + 0.42 + 0.012 | a little more depth | 9.7 |
| `v2.py` | `card_bg` | frame; box; blur; mix | 3297.0 s; rows 60-560, columns 620-1260; sigma 46; 0.30 picture + 0.5 `BG`; vignette twice | card backdrop | 9.12 |
| `v2.py` | `warmth` | ramp | 0.25, then + 0.75 over 3.0 s from clip `e1`; 0.8 from clip `f1a` | warmth over time | 9.8 |
| `v2.py` | `logo` | enlarge; resize | 4x model once; area filter | sharp logo | 9.13 |
| `v2.py` | `wmask` | join trim | 4 px and 5 px | mixed-script words | 10.4 |
| `v2.py` | `lay_words` | gap; line pitch | 0.12 x size; 1.22 x size | word layout | 10.3 |
| `v2.py` | `build_texts` captions | lead; hold; run guard; next guard; minimum | -0.03 s; +0.28 s; run end - 0.02 s; next - 0.01 s; 0.3 s | when a caption is on; n.r. | 10.5, 10.6 |
| `v2.py` | `build_texts` captions | word spread | over (length - 0.30 s) by letter count | word-by-word timing | 10.5 |
| `v2.py` | `build_texts` captions | pop; scale; fade-in; fade-out | 0.13 s; 0.84 + 0.16; x 2.2; 0.06 s | caption motion | 10.7 |
| `v2.py` | `build_texts` list | lead; pop; scale; fade-in; fade-out; font | -0.05 s; 0.14 s; 0.80 + 0.20; x 2.5; 0.07 s; Vazirmatn Black | list words | 10.11 |
| `v2.py` | `build_texts` list | pulse snap | nearest eighth note of `pulse.bpm` from `pulse.offset` | dormant | 10.19 |
| `v2.py` | `build_texts` numbers | unit size; gap; unit drop; pop; scale; fade-in; fade-out | 0.46; 0.06 x size; 0.14 x size; 0.16 s; 0.82 + 0.18; x 2.5; 0.08 s | year numbers | 10.12 |
| `v2.py` | `build_texts` cards | topic size; y; delays | 138 wide, 126 vertical; 570 wide, 930 and 1085 vertical; 0.15, 0.27 s | topic line | 10.13 |
| `v2.py` | `build_texts` cards | show line | size 60; y 430 wide, 790 vertical (380 and 740 on the end card) | podcast name | 10.13 |
| `v2.py` | `build_texts` cards | end card | topic 50 px higher; episode line size 62 at y 670 wide, 1200 vertical, delay 0.55 s | 16:9 last card | 10.13 |
| `v2.py` | `build_texts` cards | out card | call to action 134 wide, 120 vertical at y 470, 880; address 56, 46 at y 620, 1030, delay 0.35 s | 9:16 last card | 10.13 |
| `v2.py` | `build_texts` cards | motion | fade-in 0.45 s, rise 14 px, fade-out 0.25 s, no shadow | card lines | 10.13 |
| `v2.py` | `build_texts` marks | logo centre y, size; corner | end: 240, 150 wide and 585, 190 vertical; out: 290, 150 and 690, 190; 0.22 x size | logo on closing cards | 10.14 |
| `v2.py` | `sound` | `keep` | 0.03 | share of original voice kept | 11.3 |
| `v2.py` | `sound` | activity test | above -38 dB in 10 ms windows | which samples count as speech for levelling | 11.1 |
| `v2.py` | `sound` | level target; gain limits | -21 dB RMS; 0.45 to 2.2 | per-exchange level match; n.r. | 11.1 |
| `v2.py` | `sound` `place` | fade-in | 0.045 s in a pause, else 0.015 s | soft edges | 11.2 |
| `v2.py` | `sound` `place` | fade-out; curve | 0.10 s in a pause, else 0.03 s; power 1.5 | soft edges | 11.2 |
| `v2.py` | `sound` `place` | pause test | first or last 20 ms below -38 dB | chooses the fade length | 11.2 |
| `v2.py` | `sound` `place` | `mute_tail`, `gain_db`, `fadein` | per clip, from the edit list | hand controls | 7.6, 11.12, 7.3 |
| `v2.py` | `sound` `cleaned` | lead-in; tail | 1.5 s; 0.3 s | let the model settle | 11.4 |
| `v2.py` | `sound` | dialogue high-pass | 70 Hz, order 2 | low-frequency clean-up; n.r. | 11.10 |
| `v2.py` | `sound` | frame; talking test | 20 ms; above -30 dB | level re-match after cleaning | 11.8 |
| `v2.py` | `sound` | expander | none above -47 dB, 8 dB at -55 dB; guard 40 ms before, 140 ms after; 7-frame Hann | extra reduction between words; n.r. | 11.9 |
| `v2.py` | `sound` | "between words" test | between -75 and -42 dB | noise metric | 11.7 |
| `v2.py` | `sound` | speech RMS frames | above -32 dB | reference for music level | 13.16 |
| `v2.py` | `sound` | room tone | source 2460.0-2463.1 s; 0.4 s loop crossfade; -58 dB RMS | bed under everything; -58 n.r. | 11.11 |
| `v2.py` | `sound` | black mask | 0.06 s Hann | no room tone over black | 11.11 |
| `v2.py` | `sound` | music tail | last 0.5 s, squared fade | nothing hangs over the end | 14.5 |
| `v2.py` | `sound` | loudness target; first gain; tolerance; passes | -14.0 LUFS; +5 dB (assumes -19); 0.2 LU; 4 | master loudness | 14.2 |
| `v2.py` | `sound` | premaster scale; `volume` | 0.5; 2.0 | headroom into the limiter | 14.4 |
| `v2.py` | `sound` | `alimiter` | limit 0.84, attack 4 ms, release 90 ms, level off | peak control; times n.r. | 14.3 |
| `v2.py` | `sound` | cue-sheet band; presence tests | 150-8000 Hz; above 0.9, below 0.2 | "music below speech" numbers | 15.7 |
| `v2.py` | `faster` | padding | 0.25 s each side | clean edges through `atempo` | 16.9 |
| `v2.py` | `Source.get` | frame pick; extra frames | round(k x speed); 3 | faster picture | 16.9 |
| `v2.py` | `encoder` | grain | `noise=alls=2:allf=t` | very light grain | 9.10 |
| `v2.py` | `encoder` | x264 | preset medium; CRF 15 (draft 22); maxrate 24M (4M); buffer 48M (8M); BT.709 | export quality; n.r. for exact values | 9.11 |
| `v2.py` | `encoder`, `mux` | audio | AAC 320 kbit/s | final sound codec | 14.7 |
| `v2.py` | `encoder` | draft scale | half width and height | fast preview | 16.5 |
| `v2.py` | `video` | `workers` | 4 | parallel render processes; n.r. | 16.3 |
| `v2.py` | `stills`, main | JPEG quality; strip | 90; 8 frames, 1/12 s apart | check frames | 15.8 |
| `v2.py` | `setup` | output sizes | 1920x1080, 1080x1920 | the two shapes | 16.7 |
| `tzcue.py` | `impulse` | length; decay; dark part; band; soft start; seed | 1.25 x RT60; exp(-6.91 t / RT60); low-pass 1800 Hz mixed in over 0.5 x RT60, x 1.6; 180-6000 Hz; 12 ms; 7 | reverb for cue endings; n.r. | 13.11 |
| `tzcue.py` | `rms_band` | band | 150-8000 Hz | what counts as "the music" for level | 13.16 |
| `tzcue.py` | `ENDS` ring | hold, fade, send, RT60, wet | 0.34, 0.40, 0.9, 2.0, 0.55 | ending; n.r. | 13.11 |
| `tzcue.py` | `ENDS` cut | hold, fade, send, RT60, wet | -0.14, 0.12, 1.6, 1.5, 0.45 | ending; n.r. | 13.11 |
| `tzcue.py` | `ENDS` button | hold, fade, send, RT60, wet | 0.95, 1.20, 2.0, 1.9, 0.50 | ending; n.r. | 13.11 |
| `tzcue.py` | `cue` | lead (`soft_in` default) | 0.012 s | entrance just before the bar line | 13.10 |
| `tzcue.py` | `cue` | start at bar 0 | 0.5 s before the first bar line; 0.25 s fade-in | the piece's own first breath | 13.10 |
| `tzcue.py` | `cue` | curves | fade-in squared; cosine fade-out; send power 1.5 | shape of edges | 13.10, 13.11 |
| `tzcue.py` | `presence` | hop; on-level; before; after; fill; smoothing | 10 ms; -40 dB; 0.30 s; 0.15 s; 0.9 s; 0.5 s Hann | where "someone is speaking"; n.r. | 13.17 |
| `tzcue.py` | `build` | track high-pass | 32 Hz, order 2 | n.r. | 12.10 |
| `tzcue.py` | `build` | cue gain | speech RMS x 10^(level/20) / music RMS over `ref` bars | level per cue | 13.16 |
| `tzcue.py` | `build` | lift | 10^(lift x (1 - presence) / 20) | music up where nobody speaks | 13.17 |
| `tzcue.py` | `build` | clarity band; depth; window; smoothing | `clarity_lo` (default 700) to 6500 Hz; `clarity_db` (default 9.0); 0.22 s before to 0.05 s after; 0.3 s Hann | dip under soft words | 13.18 |
| `tzcue.py` | `build` | static cut | minus 0.3 x band-pass at 2300 Hz, Q 0.9 | room for consonants; n.r. | 13.19 |
| `tzcue.py` | `build` | `alt_from`, `soft_in` | from the edit list | alternative mix | 13.22 |
| `music_grid.py` | `grid` | `lo`, `hi` | 85, 135 bpm | tempo search range | 12.5 |
| `music_grid.py` | `grid` | STFT; flux; median | 1024 / hop 256; log(1 + 50 x magnitude); about 1 s | onset strength | 12.5 |
| `music_grid.py` | `grid` | search steps | 0.02 bpm; 24 phases; fine phase 50 ms each way in 2 ms | tempo and phase | 12.5 |
| `music_grid.py` | main, `music_map.py` | bar | 4 x beat | wrong for 6/8 pieces | 12.5 |
| `music_map.py` | module | `MAJ`; `MIN` | 6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88; 6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17 | Krumhansl key profiles, C to B | 12.13 |
| `music_map.py` | `analyse` | chroma band | 60-2000 Hz | key estimate | 12.13 |
| `music_map.py` | `analyse` | bands | speech 1000-4000 Hz; bass below 150 Hz; air above 6000 Hz | per-bar shares | 12.4 |
| `music_map.py` | `analyse`, main | onset level; section mark | 90th percentile of flux; 85th percentile of bar-to-bar change | onsets per second; section starts | 12.4 |
| `music_spec.py` | `spec` | STFT; range; size; dynamic range; `per_bar`; guide lines; JPEG | 4096 / hop 480; 40-12000 Hz; 2400x900; (dB + 95) / 70; 6; 100, 250, 500, 1000, 2000, 4000, 8000 Hz; 80 | spectrogram picture | 12.6 |
| `asr_check.py` | `transcribe` | audio; model; hints | mono Vorbis quality 6; `stt-async-v6`; fa and en; speakers on | recogniser check | 15.1 |
| `asr_check.py` | main | line break | gap above 0.9 s or 12 words | readable print-out | 15.1 |
| `passage_fit.py` | module | `BAR` | 3.375 s | bar length of our track | method A |
| `passage_fit.py` | module | `PH` | phrase table (voice edges, views, zooms, options) | the long passage | method A, step 2 |
| `passage_fit.py` | `PH` | leads and tails | 0.08, 0.115, 0.22, 0.12 s | fixed edges | 7.4, 7.5, 7.10 |
| `passage_fit.py` | main | bisection | 0.04 to 0.9 s, 40 halvings, target 8 x `BAR` | solve the pause | method A, step 4 |
| `passage_fit.py` | main | end pin | 3 x `BAR`; `F1B`, `F1A_END` | last cut on a bar line | method A, step 5 |
| `passage_fit.py` | main | patches | black 1.0 to 2.0 s; levels -18/-18/-16 to -20; lifts 0/5/4 to 0/6/7; cue from 39 to 40, offset 0.08 | rest of the list | method A, step 6 |
| `fast_fit.py` | module | `SPEED`, `BAR` | 8/7, 3.375 s | speed from the bar fit | method B, step 1 |
| `fast_fit.py` | main | cue re-pins | 4 to 3.5 bars; from 8 to 9; from 40 to 41, to 51 to 50; offset / speed | bar lines at the new speed | method B, step 2 |
| `fast_fit.py` | main | tail re-time | 2 x `BAR` x `SPEED`; trims 0.08 and 0.09 s; 0.49 s; guard 0.2 to 0.6 s; split 0.4 / 0.6 | last cut on a bar line | method B, step 3 |

### Values that live in the edit lists (not in `build/*.py`)

| Field | Value | Meaning | Entry |
|---|---|---|---|
| `fps` | [24000, 1001] | frame rate | 2.1 |
| `score.bar`, `score.first_bar` | 3.375 s, 0.71 s | bar length and first bar line of the track | 12.7 |
| cue `from`/`to` | 0-4, 8-16, 40-51 (faster: 0-3.5, 9-16, 41-50) | bars used | 13.8, method B |
| cue `sync.offset` | -0.02, 0.0, 0.08 (faster: 0.070) | bar line against the cut | 13.9 |
| cue `level`, `lift`, `ref` | -20 dB each; 0, 6, 7 dB; bars 0-4, 8-16, 40-48 | music against speech | 13.16, 13.17 |
| `clarity`, `clarity_db`, `clarity_lo` | two source ranges; 11.0 dB; 300 Hz | dip under soft words | 13.18 |
| black `dur` | 1.9 s (topic card), 2.0 s (before the passage), 3.2 s (last card) | cards and silence | 10.13, 13.14 |
| `fadein`, `gain_db` | 0.014 s, 3.0 dB on the cut-in clip | splice and lift | 7.3, 11.12 |
| `mute_tail` | 0.05 s, 0.33 s (faster: 0.10 s) | end the sound before the shot | 7.6 |
| `maxbottom` | 566, 584 | keep crops above banners | 8.9 |
| `zoom` | 1.0 to 1.14 | push-in per clip | 8.5 |
| `speed` | 1.142857 (faster list only) | 8/7 | 16.9, method B |

### Legacy constants (rejected paths; they do not affect the shipped result)

| File | Function | Name or expression | Value | Belongs to | Entry |
|---|---|---|---|---|---|
| `tzplan.py` | module | `BAR` | 138 px | version 1 letterbox bars (2.39:1 at 1080p) | 8.12 |
| `tzplan.py` | `CAMS`, `camera` | virtual cameras | GM (7.6, 620, 760, 0.40); GC (6.2, 540, 600, 0.43); MW (9.8, 800, 920, 0.35); HR (7.6, 560, 680, 0.60); wide (30, 50, 1180, 663.75) with anchor (0.5, 0.42); vertical widths 405 and 330 with face at 0.40 and 0.47, 0.36; `ay` 0.43 boxed, 0.38 open, -0.07 for MW | version 1 fake camera angles | 8.12 |
| `tzplan.py` | `load` | `turn`, `t_turn` | item flag | version 1 "bars open" moment | 6.10 |
| `v2.py` | module | `CACHE` | `work/srcache` | first whole-frame upscale cache | 16.2 |
| `v2.py` | `audio` | level match and edges | -38 dB, -21 dB, 0.45 to 2.2; fade-in 0.020 s, fade-out 0.035 s; high-pass 70 Hz | attempt 2 dialogue (short fades were a fault) | 13.3, 11.2 |
| `v2.py` | `audio` | room tone | -49 dB RMS under clips, 0.15 s mask | attempt 2 | 11.11 |
| `v2.py` | `audio` | bar editor | bar = 4 x 60 / bpm; 8 bars of build; jump at the first bar line after a line - 0.10 s; question silence from 0.30 s before it (source 2827.30); build not before the question end (source 2830.75) + 0.35 s; 3207.36 in a print | attempt 2 splicing by arithmetic | 13.3 |
| `v2.py` | `audio` | section shapes | fade 1.8 s (power 1.5); build ramp 3.0 s (power 1.5) x (0.4 + 0.6 x ramp squared from +2.0 s); splice crossfade 0.008 s; -30 % around the last line (0.3 s and 0.2 s ramps, 0.25 to 0.05 s before the card) | attempt 2 | 13.3 |
| `v2.py` | `audio` | ring-outs | last 0.7 s into a reverb (tau 0.8, length 2.2), x 0.45 | attempt 2 synthetic tails | 13.3 |
| `v2.py` | `audio` | ducking | envelope low-pass 4 Hz; 85th percentile; music at speech - 19.5 + 9.0 dB, 9.0 dB down under speech | attempt 2; pumped | 14.1 |
| `v2.py` | `audio` | clarity | x (1 - 0.86), 0.15 s in, 0.2 s out, full band | attempt 2 (was 0.5, then 0.68) | 13.18 |
| `v2.py` | `audio` | master | -14.0 LUFS; tanh soft clip above 0.75 of the ceiling; ceiling -2.0 dB, down 0.8 dB per pass, 5 passes, until peak is under -1.0 dB | attempt 2; replaced by a limiter | 14.3 |
| `tzmusic.py` | module | `BEAT`, seed, `NOTE` | 60/66 s ("a resting heartbeat"); 7; note table | version 1 synthesised score | 5.6 |
| `tzmusic.py` | `pad`, `pluck`, `ramp` | synth voices | detune -7/0/+5 and -5/0/+7 cents; 10 partials under 5200 Hz; tremolo 6 % at 0.19 Hz; attack 1.2 s, release 1.5 s; pluck 8 partials under 7000 Hz, decay 1.5 s | version 1 | 5.6 |
| `tzmusic.py` | `thump`, `heartbeat`, `beep`, `subhit`, `riser` | designed sounds | heart 62 to 42 Hz and 74 to 50 Hz, 0.27 s apart; beep 932 Hz, 0.09 s; sub hit 38 Hz + 60 Hz sweep, 1.6 s; riser 2.0 s | version 1 effects, rejected | 5.6 |
| `tzmusic.py` | `reverb` | noise reverb | tau 0.75 s, length 2.8 s, wet 0.3, low-pass 4500 Hz, 12 ms pre-delay | version 1; reused by `audio()` | 13.3 |
| `tzmusic.py` | `score`, `part1_and_question`, `part3` | arrangement | chord list, levels 0.20 to 0.48, gains 0.04 to 0.5, 4.0 s fade, x 4.5 lift after speech | version 1 | 5.6 |

---

## Specific to our episode only

Do not turn these into general advice.

**Words (written once, here only).** The first word of the long passage is «رشدِ». The cut-in word is «هستی»; the
word removed before it at the owner's request is «دنیای». The drop word is «شاید». The last-cut word is «به نظرم…».

**The source.**
- 58:39.9, 1280x720, 23.976 fps; two real angles; ten re-zooms of the wide shot; 14 short banners and one long one in
  the bottom fifth; -12.0 LUFS with clipped peaks; gated audio; music only under the first 49 s.
- Guest sits left, host right, a post between them: hence the split at x = 620 and the fallback face positions.
- The wide-shot crop (30, 50, 1180, 663.75), the vertical fill crop (437, 0, 405, 720), `maxbottom` 566 and 584.
- The card backdrop frame (3297.0 s, a wall of plants) and its box.
- The room-tone pause at 2460.0 to 2463.1 s.
- "The largest mp4 in the folder is the episode."

**The cut.**
- Every source time in the edit lists and in the two fit scripts, including the splice point 3284.04 and its 14 ms
  fade-in and 3 dB lift.
- The story spine (the host's question about which path is still safe) and the choice of lines.
- Five views for the passage; two uses of the wide shot; the list of six options; the year numbers.
- Clip ids named in code: `e1` and `f1a` in `warmth()`.
- Black lengths 1.9, 2.0 and 3.2 s. Length 1:36 (1:22 faster).

**The music.**
- 'Chasing Daylight' by Scott Buckley, CC BY 4.0: bar 3.375 s, in 6/8 (six beats of 0.5625 s), first bar line at 0.71
  s. Eight-bar sections of 27 s. Bass enters at bar 8 (27.7 s); next section at bar 16 (54.7 s); arpeggio at bar 32
  (108.7 s); full theme at bar 40 (135.7 s); the composer's drop at bar 48 (162.7 s); piano notes at bars 50 and 51.
- Our cues: bars 0 to 4, 8 to 16, 40 to 51. `per_bar` 6 in the spectrogram tool.
- That the 27-second phrases matched our existing cut points at first was luck.
- The pause of 0.165 s, the speed 8/7, the 2-bar and 3-bar tails: results of the fit for this track and this speech.
- The tempo detector's wrong answer (80 bpm, 3.0 s bars) is about this piece; the lesson in 12.5 is general.

**The mix.**
- Level -20 dB, lifts 0, 6, 7 dB, clarity 11 dB from 300 Hz on two ranges: found for these voices under this piece.
  Start from the research ranges in 13.16 and test.
- Which words the recogniser misheard, and that it failed at 8/7 speed, are facts of this speech and this
  recogniser.
- `keep` 0.03 and the expander thresholds suit this recording's noise.

**Language and look.**
- Persian, right to left, Vazirmatn; recogniser hints for Persian and English; the unit word for "year"; Persian
  equivalents for borrowed English words (the owner's choice); the card texts, the logo file and the channel address.
- Type sizes and positions were tuned on this footage at 1080p.
- The grade removes a green cast that comes from plants in this room.

**The machine.**
- Apple GPU through CoreML with flag 16; the measured times in 16.1 and 16.4; four workers; the ffmpeg path.

**The owner's taste (theirs, not everyone's).**
- No name strap; music lower rather than higher; complete silence over black; one view per thought; captions only
  in Persian; a faster version at all; no laugh insert in the end.

---

## Found while extracting the engine (2026-12-07)

These came out of rebuilding the same cut with the generalised code and comparing it with the original files.

**X.1 A shot could start with its first frame shown twice.**
- Detail: the renderer read each shot's frames in sequence after seeking half a frame before the first one, with the seek time
  rounded to a millisecond. ffmpeg fits decoded frames to a constant frame rate; when the rounding left the first frame a hair
  more than half a frame after the seek point, it filled the first slot by repeating that frame. Every later frame of the shot
  was then one frame (42 ms) late against the sound.
- Measured: 14 of the 33 shots of our cut were affected. Single frames fetched by seeking (stills) were never affected, so
  stills and video disagreed by one frame in those shots.
- Fix: seek a quarter of a frame before the first frame, with microsecond precision, and pass frames through one for one
  (`-fps_mode passthrough`). After the fix, 66 frames checked across all shots line up with the frame found by time.
- How it was found: one sampled frame of the rebuilt vertical video matched the original at 28.6 dB instead of 41; sliding
  one file by one frame brought it back to 42.

**X.2 A first render and a re-render were not the same pixels.**
- Detail: the old builder returned the freshly upscaled region the first time and the JPEG copy from its cache afterwards.
  The two differ slightly (about 45 dB), so a render made partly from cache was a mix of both.
- Fix: the freshly upscaled region goes through the same JPEG step before use, whether or not the cache is kept.

**X.3 The upscale cache is large.**
- Measured: about 4 GB per shape for a 96-second cut (one JPEG of about 1 MB for every region of every frame).
  It filled the disk during a rebuild. With the cache, a re-render takes about a quarter of the time.
- Now: the render reports the cache size, `coldopen clean` deletes it, and `"upscale_cache": false` renders without
  keeping it (16:9 took 11 minutes and 9:16 took 15 minutes that way, on a machine that was also doing other work).

**X.4 Finding burned-in graphics without being told where to look did not work.**
- Tried: one brightness value per cell of a 32 by 18 grid, once a second, compared with how each cell usually looks; then
  wide blocks of changed cells that stay for two seconds or more.
- Measured: 14 of the 15 known banners found, with 141 false ranges (people moving, light changing in the windows).
- What works: look at a still that shows the banner, box it, and ask when that rectangle differs from usual
  (`coldopen region-changes`). Both boxes used in the original session reproduce all 15 ranges. A graphic that stays
  longer than about a minute shows only where it starts, because "usual" is the median of the surrounding two minutes.

**X.5 The checker finds the cut the owner already knew about.**
- `coldopen check` warns when a sound cut falls where the level is above -30 dB. On our cut it gives seven warnings, and
  the cut-in word of the long passage is one of them (-23 dB at the in point). A warning is a prompt to listen, not an error.

**X.6 Recogniser check on the finished mix.**
- Measured: 213 words heard; 91 % of the caption words found as written near their time. The misses are spelling variants
  (digits, an English word for a Persian one, vowel marks), not lost words. In one soft phrase the recogniser hears a negation
  that is not in the caption; the mix is sample-identical to the original builder's, so this was always so. For the owner's ear.

**X.7 Writing the guide found gaps in the tool.**
- Detail: four writers turned these notes into skills, each reading the code for one part of the work, and a fifth read
  the finished guide as a newcomer's agent on Windows would. Between them they reported about thirty places where the
  tool was missing something or where two documents disagreed.
- Fixed as a result: an error message that named a command that does not exist; face positions that were never
  refreshed when shots changed (a new shot crashed the render); `silence` failing near the start of a source; a default
  that uploaded the sound whenever a key was set; settings silently ignored on the wrong shot of a continuous piece
  (`check` now says so); a draft render that overwrote the full one; a mix or picture left over from an earlier edit being
  joined without notice; a non-square logo stretched; no way to print the transcript between two times, a cut's
  timeline, or a caption-by-caption comparison with what a recogniser heard; no command to convert music; music files
  that were not 16-bit read at the wrong level; time lists that a Windows shell would split.
- Lesson: have someone who was not there read the guide and the tool together before giving it to anyone.
