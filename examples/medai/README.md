# Worked example: the MedAI podcast opening highlight

The project file and the two edit lists of the job this toolkit came from: a 96-second opening highlight (16:9) and an
Instagram teaser (9:16) cut from a 58-minute Persian podcast episode with a host and a guest filmed by one fixed camera.

- `project.json`: the facts about that source: where each speaker sits, the wide-shot rectangle, the two times a banner
  is burned into the picture, the room-tone range, the colour grade for that footage.
- `edit/T2.edl.json`: the cut. 36 items, 51 captions, a word list, five numbers, three music cues.
- `edit/T2F.edl.json`: the same cut at 8/7 speed (82 seconds).

The video, the music and the logo are not here, because they are not ours to share. To run the example you need your
own copies, placed in a project folder as `episode.mp4`, `music/chasing-daylight.wav` (48 kHz stereo) and `logo.jpg`:

- The episode is public on the show's YouTube channel.
- The music is 'Chasing Daylight' by Scott Buckley, released under CC BY 4.0, www.scottbuckley.com.au.

Without them the files are still worth reading as a complete, real edit list: every cue and every unusual value carries
a `why` or a `note`. The story of how the cut got there, including what was rejected, is in
[docs/notes/know-how.md](../../docs/notes/know-how.md).
