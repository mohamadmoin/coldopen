import tempfile, unittest
from pathlib import Path
import helpers
from coldopen import transcribe as T

WORDS = [{"w": "Hello", "s": 1000, "e": 1400, "spk": 1}, {"w": "there.", "s": 1450, "e": 1900, "spk": 1},
         {"w": "Yes,", "s": 2600, "e": 2900, "spk": 2}, {"w": "indeed.", "s": 2950, "e": 3500, "spk": 2}]


class Words(unittest.TestCase):
    def test_tokens_become_words(self):
        toks = [{"text": " Hel", "start_ms": 0, "end_ms": 100, "speaker": 1}, {"text": "lo", "start_ms": 100, "end_ms": 200, "speaker": 1},
                {"text": " you", "start_ms": 300, "end_ms": 400, "speaker": 1}, {"text": "Me", "start_ms": 500, "end_ms": 600, "speaker": 2}]
        w = T.words_from_tokens(toks)
        self.assertEqual([(x["w"], x["s"], x["e"], x["spk"]) for x in w], [("Hello", 0, 200, 1), ("you", 300, 400, 1), ("Me", 500, 600, 2)])

    def test_subtitles_round_trip_keeps_words_speakers_and_line_times(self):
        f = Path(tempfile.mkdtemp()) / "a.srt"
        f.write_text(T.to_srt(WORDS), encoding="utf-8")
        back = T.from_subtitles(f)
        self.assertEqual([w["w"] for w in back], [w["w"] for w in WORDS])
        self.assertEqual([w["spk"] for w in back], ["S1", "S1", "S2", "S2"])
        self.assertEqual((back[0]["s"], back[1]["e"], back[2]["s"], back[3]["e"]), (1000, 1900, 2600, 3500))   # line edges are exact; words inside a line are estimates

    def test_vtt(self):
        f = Path(tempfile.mkdtemp()) / "a.vtt"
        f.write_text("WEBVTT\n\n00:01.000 --> 00:03.000\nAnn: two words\n", encoding="utf-8")
        back = T.from_subtitles(f)
        self.assertEqual([(w["w"], w["spk"]) for w in back], [("two", "Ann"), ("words", "Ann")])
        self.assertEqual((back[0]["s"], back[-1]["e"]), (1000, 3000))


if __name__ == "__main__":
    unittest.main()
