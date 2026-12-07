"""Text over the picture: captions whose words pop in at speaking pace, a list shown one big word at a time, big numbers with a
unit, and three text cards (topic, end, out). Each is optional; times are source seconds, as everywhere in the edit list."""
import sys
from . import picture as V, text as X
from .project import current, item, out_time_near, runs


def build(edl, T):
    """one draw function per text element; each is called for every frame as fn(canvas, t, item)"""
    p = current()
    WHITE, ACCENT, SOFT = p.colours["text"], p.colours["accent"], p.colours["soft"]
    F_TEXT, F_STRONG, F_DISPLAY = p.fonts["text"], p.fonts["strong"], p.fonts["display"]
    W, LAY, back, ss = V.W, V.LAY, V.back, V.ss
    fns = []
    rs = runs(edl)
    two = lambda it: isinstance(it.get("show"), list)
    # captions: words pop in one after another, roughly at the pace they are spoken
    caps = []
    for c in edl["captions"]:
        a, e = out_time_near(edl, c["s"]) - 0.03, out_time_near(edl, c["e"])
        run_end = next(r[-1]["t1"] for r in rs if r[0]["t0"] - 0.05 <= e - 0.02 <= r[-1]["t1"] + 0.05)
        caps.append([a, e, min(e + 0.28, run_end - 0.02), c])       # a caption never lingers across a cut to other sound
    for i, cp in enumerate(caps):
        if i + 1 < len(caps):
            cp[2] = min(cp[2], caps[i + 1][0] - 0.01)
        cp[2] = max(cp[2], cp[0] + 0.3)
    fs = LAY["cap_fs"]
    for a, e, b, c in caps:
        words = [(w, ACCENT if w in c.get("hi", []) else WHITE) for w in c["text"].split(" ")]
        n = sum(len(w) for w, _ in words)
        acc, starts = 0, []
        for w, _ in words:
            starts.append(a + (acc / n) * max(0.0, (e - a) - 0.30)); acc += len(w)
        cache = {}
        def cap(canvas, t, it, a=a, b=b, words=words, starts=starts, cache=cache):
            if not (a <= t < b) or it["type"] == "black":
                return
            key = two(it)
            if key not in cache:
                cache[key] = X.lay_words(words, fs, W / 2, LAY["cap_y2"] if key else LAY["cap_y"], W * LAY["cap_w"], F_STRONG)
            for (m, col, x, y), t0 in zip(cache[key], starts):
                if t >= t0:
                    q = (t - t0) / 0.13
                    X.draw(canvas, m, col, x, y, 0.84 + 0.16 * back(q), min(1.0, q * 2.2) * min(1.0, (b - t) / 0.06), fs)
        fns.append(cap)
    for ov in edl["overlays"]:
        if ov["type"] == "word_list":       # the options, one big word at a time
            lw = ov["words"]
            ts = [out_time_near(edl, s) - 0.05 for _, s in lw] + [item(edl, ov["items"][-1])["t1"]]
            cx, cy, sz = LAY["list"]
            for i, (w, _) in enumerate(lw):
                def opt(canvas, t, it, a=ts[i], b=ts[i + 1], m=X.wmask(w + ov.get("suffix", ""), sz, F_DISPLAY), cx=cx, cy=cy, sz=sz):
                    if a <= t < b:
                        q = (t - a) / 0.14
                        X.draw(canvas, m, WHITE, cx, cy, 0.80 + 0.20 * back(q), min(1.0, q * 2.5) * min(1.0, (b - t) / 0.07), sz)
                fns.append(opt)
        elif ov["type"] == "numbers":       # big numeral, light unit
            cx, cy, sz = LAY["num"]
            unit = X.mask(ov["unit"], int(sz * 0.46), F_TEXT) if ov.get("unit") else None
            side = 1 if p.direction == "rtl" else -1      # the numeral sits on the side reading starts from
            for nmb in ov["values"]:
                a, b = out_time_near(edl, nmb["s"]), out_time_near(edl, nmb["e"]) + nmb.get("hold", 0)
                m = X.mask(nmb["n"], sz, F_DISPLAY)
                tot = m.shape[1] + unit.shape[1] + sz * 0.06 if unit is not None else m.shape[1]
                def num(canvas, t, it, a=a, b=b, m=m, tot=tot, cx=cx, cy=cy, sz=sz):
                    if a <= t < b and it["type"] != "black":
                        q = (t - a) / 0.16
                        s, al = 0.82 + 0.18 * back(q), min(1.0, q * 2.5) * min(1.0, (b - t) / 0.08)
                        X.draw(canvas, m, ACCENT, cx + side * (tot / 2 - m.shape[1] / 2) * s, cy, s, al, sz)
                        if unit is not None:
                            X.draw(canvas, unit, ACCENT, cx - side * (tot / 2 - unit.shape[1] / 2) * s, cy + sz * 0.14 * s, s, al, sz * 0.46)
                fns.append(num)
    # cards
    tx = edl.get("cards", {})
    used = {k["card"] for k in edl["items"] if k.get("card")}
    def line(text, size, font, col, y, delay):
        m = X.mask(text, size, font)
        if m.shape[1] > 0.94 * W:
            print(f"warning: the card text '{text[:40]}' is {m.shape[1]} pixels wide in a {W}-pixel frame and will be cut off. Shorten it"
                  + (", or give 'topic_lines' for the vertical shape." if V.SHAPE == "9x16" else "."), file=sys.stderr)
        return (m, col, y, delay, size)
    v = not V.WIDE
    cards = {}
    if used & {"topic", "end"}:
        tl = tx.get("topic_lines") if v and tx.get("topic_lines") else None
        topic = [line(t, 126 if v else 138, F_STRONG, WHITE, y, d) for t, y, d in
                 (zip(tl, (930, 1085), (0.15, 0.27)) if tl else [(tx["topic"], 1008 if v else 570, 0.15)])]
        cards["topic"] = [line(tx["show"], 60, F_TEXT, ACCENT, 790 if v else 430, 0.0)] + topic
        if "end" in used:
            cards["end"] = ([line(tx["show"], 60, F_TEXT, ACCENT, 740 if v else 380, 0.0)]
                            + [(m, c, y - 50, d, s) for m, c, y, d, s in topic]
                            + [line(tx["episode"], 62, F_TEXT, SOFT, 1200 if v else 670, 0.55)])
    if "out" in used:
        cards["out"] = [line(tx["cta"], 120 if v else 134, F_STRONG, WHITE, 880 if v else 470, 0.0),
                        line(tx["where"], 46 if v else 56, F_TEXT, ACCENT, 1030 if v else 620, 0.35)]
    # the show's own mark on the closing cards: (centre y, size)
    marks = {"end": (585, 190) if v else (240, 150), "out": (690, 190) if v else (290, 150)} if p.logo else {}
    for k in edl["items"]:
        if k.get("card"):
            def card(canvas, t, it, k=k, ls=cards[k["card"]], mark=marks.get(k["card"])):
                if it is k:
                    if mark:
                        y, size = mark
                        q = ss((t - k["t0"]) / 0.45) * min(1.0, (k["t1"] - t) / 0.25)
                        img, x0, y0 = V.logo(size), int(W / 2 - size / 2), int(y - size / 2 + 14 * (1 - ss((t - k["t0"]) / 0.45)))
                        a = V.round_mask(size, size, int(size * 0.22)) * q
                        canvas[y0:y0 + size, x0:x0 + size] = canvas[y0:y0 + size, x0:x0 + size] * (1 - a) + img * a
                    for m, col, y, d, size in ls:
                        q = ss((t - k["t0"] - d) / 0.45)
                        X.draw(canvas, m, col, W / 2, y + 14 * (1 - q), 1.0, q * min(1.0, (k["t1"] - t) / 0.25), size, shade=0.0)
            fns.append(card)
    return fns
