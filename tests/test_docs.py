"""Every command and flag shown in the README and in the agent's guide and skills must exist."""
import re, unittest
from pathlib import Path
import helpers
from coldopen.cli import build_parser

ROOT = Path(__file__).resolve().parent.parent
DOCS = [ROOT / "README.md"] + sorted((ROOT / "src" / "coldopen" / "agent").rglob("*.md"))
CALL = re.compile(r"^(?:(?:py|python3?) -m )?coldopen ((?:-C \S+ )?[a-z][a-z-]*)(.*)$")


def code_pieces(text):
    """the text inside fenced blocks (line by line) and inside inline code spans"""
    out, fenced = [], False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            out.append(line.strip())
        else:
            out += [x.strip() for x in re.findall(r"`([^`]+)`", line)]
    return out


def commands():
    ap = build_parser()
    sub = next(a for a in ap._actions if a.__class__.__name__ == "_SubParsersAction")
    return {name: {o for a in p._actions for o in a.option_strings} for name, p in sub.choices.items()}


class Docs(unittest.TestCase):
    def test_commands_and_flags_exist(self):
        known = commands()
        bad = []
        for f in DOCS:
            for piece in code_pieces(f.read_text(encoding="utf-8")):
                m = CALL.match(piece)
                if not m:
                    continue
                name = m.group(1).split()[-1]
                if name not in known:
                    bad.append(f"{f.relative_to(ROOT)}: unknown command 'coldopen {name}'")
                    continue
                for flag in re.findall(r"(?<![\w-])(--[a-z][a-z-]*)", m.group(2)):
                    if flag not in known[name] and flag not in ("--help", "--version"):
                        bad.append(f"{f.relative_to(ROOT)}: 'coldopen {name}' has no flag {flag}")
        self.assertEqual(bad, [])

    def test_every_skill_has_a_name_and_description(self):
        skills = sorted((ROOT / "src" / "coldopen" / "agent" / "skills").iterdir())
        self.assertGreaterEqual(len(skills), 8)
        for s in skills:
            head = (s / "SKILL.md").read_text(encoding="utf-8").split("---")
            self.assertGreaterEqual(len(head), 3, s.name)
            self.assertIn(f"name: {s.name}", head[1])
            self.assertRegex(head[1], r"description: \S")

    def test_skills_do_not_point_outside_their_bundle(self):
        """skills are copied into a user's project, so a link into the repository would be dead there"""
        bad = []
        for f in sorted((ROOT / "src" / "coldopen" / "agent").rglob("*.md")):
            for target in re.findall(r"\]\(([^)#]+)", f.read_text(encoding="utf-8")):
                if target.startswith("http"):
                    continue
                if not (f.parent / target).exists():
                    bad.append(f"{f.relative_to(ROOT)} -> {target}")
            if re.search(r"(?<![\w/])(docs/notes|docs/plan|src/coldopen|examples/medai)", f.read_text(encoding="utf-8")):
                bad.append(f"{f.relative_to(ROOT)} mentions a path inside the repository")
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
