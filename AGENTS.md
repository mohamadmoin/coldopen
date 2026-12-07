# For coding agents working in this repository

This is the source of **coldopen**, a tool for making a teaser or opening highlight from a long talk video with a coding
agent as the editor. What you should do depends on why you were started here.

## If you were asked to make a teaser

Do not work inside this repository. A teaser is made in a project folder of its own.

1. Check the tool is installed: `coldopen --version`. On Windows, if that is not found, try `py -m coldopen --version`:
   the tool may be installed but not on the PATH, and then you write `py -m coldopen` wherever the guidance says
   `coldopen`. If neither works, install it from this folder with `pip install -e .` (Windows: `py -m pip install -e .`).
   Then run `coldopen setup` and `coldopen doctor`. On Windows or Linux, read
   [setup and platforms](src/coldopen/agent/skills/coldopen-director/setup-and-platforms.md) now, not later.
2. Read the guide for this job: [src/coldopen/agent/AGENTS.md](src/coldopen/agent/AGENTS.md), then the skill
   [coldopen-director](src/coldopen/agent/skills/coldopen-director/SKILL.md). The director skill starts with questions
   to ask the owner before anything is built.
3. Create the project folder outside this repository and read the video into it:
   `coldopen -C <project folder> ingest <video>`. That also copies the guide and all skills into the project
   (`AGENTS.md`, `CLAUDE.md`, `.claude/skills/`), so everything you need travels with it.
4. Do all further work in that folder: start there, or pass `-C <project folder>` to every command. A file you name to a
   command (a mix, a music track, a subtitle file) may be given relative to the project folder.

The skills, one per part of the work, are in [src/coldopen/agent/skills](src/coldopen/agent/skills): `coldopen-director`,
`coldopen-source`, `coldopen-story`, `coldopen-edit`, `coldopen-picture`, `coldopen-voice`, `coldopen-music`,
`coldopen-verify`. Read each when you reach its stage.

## If you were asked to change the tool

- The engine is `src/coldopen/`, one module per concern, one command per stage (`cli.py`).
- Nothing that belongs to one episode or one machine goes into the code; `tests/test_nothing_from_the_example.py` checks.
- The guide and skills in `src/coldopen/agent/` are part of the product. When a command, flag or field changes, change
  them too; `tests/test_docs.py` fails if they name something that does not exist.
- Run the tests: `python -m unittest discover -s tests -t tests`.
- `docs/notes/know-how.md` records why things are the way they are. Read the relevant section before changing a number.
- Never commit media, models, fonts or keys. `.gitignore` blocks the usual file types.
