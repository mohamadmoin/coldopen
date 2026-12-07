"""The guide and skills for a coding agent travel inside the package and are copied into a project folder, where agents look for
them: AGENTS.md (read by most coding agents), CLAUDE.md (read by Claude Code; it points at AGENTS.md) and .claude/skills/."""
import shutil
from pathlib import Path

HERE = Path(__file__).resolve().parent / "agent"


def install(root, force=False, say=print):
    root = Path(root).expanduser()
    root.mkdir(parents=True, exist_ok=True)
    done, kept = [], []
    pairs = [(HERE / "AGENTS.md", root / "AGENTS.md"), (HERE / "CLAUDE.md", root / "CLAUDE.md")]
    for skill in sorted((HERE / "skills").iterdir()):
        if skill.is_dir():
            pairs += [(f, root / ".claude" / "skills" / skill.name / f.relative_to(skill)) for f in sorted(skill.rglob("*")) if f.is_file()]
    for src, dst in pairs:
        if dst.exists() and not force and dst.read_bytes() != src.read_bytes():
            kept.append(dst); continue
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst); done.append(dst)
    say(f"{len(done)} files written to {root}: AGENTS.md, CLAUDE.md and the skills in .claude/skills/")
    for k in kept:
        say(f"  kept your changed copy of {k.relative_to(root)} (use --force to replace it)")
    say("Start your coding agent in this folder and ask it for a teaser of your video.")
    return done
