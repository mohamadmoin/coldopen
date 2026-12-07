#!/usr/bin/env python3
"""Stop a push that would publish a secret, a private detail or a file that is not ours to share.

It searches every tracked file and every line ever added in the history of all branches for:
  - assignments of keys, tokens, secrets and passwords, and well-known key formats;
  - long random-looking strings (model checksums in the documented tables are allowed);
  - e-mail addresses and home-folder paths;
  - media, model, font and archive files, and any file over 1 MB;
  - your own private words, and the real values of your own secrets (see below).

Your own private words and secrets are not written in this file, because this file is public:
  COLDOPEN_PRIVATE_TERMS   path of a text file, one word or phrase per line, that must never appear
                           (your company, host names, folder names). Default: ~/.config/coldopen/private_terms.txt
  COLDOPEN_SECRET_FILES    paths of env files, separated by ':'. Every value in them (KEY=value lines) is searched
                           for as an exact string. Values are held in memory only and are never printed.
                           Default: ~/.config/coldopen/secret_files.txt (one path per line), if it exists.

Usage: python3 scripts/leak_check.py            exit code 0 = clean, 1 = something found
       python3 scripts/leak_check.py --install  also run it automatically before every `git push`
"""
import os, re, subprocess, sys
from pathlib import Path

ROOT = Path(subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True).stdout.strip())
CONF = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "coldopen"

BAD_EXT = {".mp4", ".mov", ".mkv", ".webm", ".avi", ".m4v", ".wav", ".mp3", ".flac", ".ogg", ".m4a", ".aac", ".jpg", ".jpeg",
           ".png", ".gif", ".webp", ".onnx", ".ort", ".rnnn", ".pt", ".pth", ".bin", ".safetensors", ".ttf", ".otf", ".woff",
           ".woff2", ".tar", ".zip", ".gz", ".pem", ".key", ".p12", ".env", ".local"}
BAD_NAME = re.compile(r"(^|/)(\.env(\..*)?|id_rsa|id_ed25519|credentials(\.json)?|secrets?\.(json|ya?ml|toml))$")
MAX_BYTES = 1_000_000

RULES = [
    ("key format", re.compile(r"(sk-[A-Za-z0-9_\-]{20,}|ghp_[A-Za-z0-9]{30,}|gho_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|"
                              r"AKIA[0-9A-Z]{16}|AIza[0-9A-Za-z_\-]{30,}|xox[abprs]-[A-Za-z0-9\-]{10,}|hf_[A-Za-z0-9]{30,}|"
                              r"-----BEGIN [A-Z ]*PRIVATE KEY-----)")),
    ("secret assignment", re.compile(r"(?i)\b[\w\-]*(api[_\-]?key|secret|token|passwd|password|credential|auth(?!or))[\w\-]*\s*[:=]\s*[\"']([^\"'\s$<>{}]{12,})[\"']")),
    ("bearer token", re.compile(r"(?i)\bbearer\s+[A-Za-z0-9_\-\.=]{20,}")),
    ("url with password", re.compile(r"[a-z][a-z0-9+.\-]*://[^/\s:@]+:[^/\s:@]{3,}@")),
    ("home folder path", re.compile(r"(/Users/|/home/|C:\\Users\\)(?!you\b|me\b|name\b|user\b|USER\b|<)[A-Za-z0-9._\-]+")),
    ("e-mail address", re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")),
    ("long random string", re.compile(r"(?<![A-Za-z0-9+/_\-])[A-Za-z0-9+/_\-]{40,}={0,2}(?![A-Za-z0-9+/_\-])")),
]
OK_EMAIL = re.compile(r"(?i)(@users\.noreply\.github\.com|noreply@anthropic\.com|@example\.(com|org))$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def git(*a):
    return subprocess.run(["git", *a], cwd=ROOT, capture_output=True, text=True, errors="replace").stdout


def mask(s):
    return s[:4] + "…" + f"({len(s)} characters)"


def own_terms():
    f = Path(os.environ.get("COLDOPEN_PRIVATE_TERMS", CONF / "private_terms.txt"))
    return [t.strip() for t in f.read_text(encoding="utf-8").splitlines() if t.strip() and not t.startswith("#")] if f.exists() else []


def own_secrets():
    paths = [p for p in os.environ.get("COLDOPEN_SECRET_FILES", "").split(":") if p]
    lst = CONF / "secret_files.txt"
    if not paths and lst.exists():
        paths = [p.strip() for p in lst.read_text(encoding="utf-8").splitlines() if p.strip() and not p.startswith("#")]
    vals, missing = [], []
    for p in paths:
        f = Path(p).expanduser()
        if not f.exists():
            missing.append(p); continue
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                v = line.split("=", 1)[1].strip().strip("\"'")
                if len(v) >= 8:
                    vals.append(v)
    return vals, len(paths), missing


def allowed_hashes():
    """checksums that are meant to be public: the model table in the code and in THIRD_PARTY.md"""
    out = set()
    for rel in ("src/coldopen/models.py", "THIRD_PARTY.md"):
        f = ROOT / rel
        if f.exists():
            out |= set(re.findall(r"\b[0-9a-f]{64}\b", f.read_text(encoding="utf-8")))
    return out


def scan_line(line, terms, secrets, hashes):
    hits = []
    low = line.lower()
    for v in secrets:
        if v in line:
            hits.append(("one of your real secret values", "(hidden)"))
    for t in terms:
        if t.lower() in low:
            hits.append(("your private term", mask(t)))
    for name, rx in RULES:
        for m in rx.finditer(line):
            s = m.group(0)
            if name == "e-mail address" and OK_EMAIL.search(s):
                continue
            if name == "long random string":
                if HEX64.match(s) and s in hashes:
                    continue
                if re.fullmatch(r"[A-Za-z_\-/]+", s) or s.count("/") >= 2 or s.count("-") >= 3 or s.count("_") >= 3:
                    continue  # words, paths and identifiers, not random strings
                if len(set(s)) < 12:
                    continue
            hits.append((name, mask(s)))
    return hits


def main():
    if "--install" in sys.argv:
        hook = ROOT / ".git/hooks/pre-push"
        hook.write_text("#!/bin/sh\nexec python3 \"$(git rev-parse --show-toplevel)/scripts/leak_check.py\"\n")
        hook.chmod(0o755)
        print("installed: the check now runs before every push from this clone")
    terms = own_terms()
    secrets, n_files, missing = own_secrets()
    hashes = allowed_hashes()
    found = []

    files = [f for f in git("ls-files").splitlines() if f]
    for rel in files:
        p = ROOT / rel
        if p.suffix.lower() in BAD_EXT or BAD_NAME.search(rel):
            found.append((rel, 0, "file type that must not be committed", p.suffix or p.name))
        if p.exists() and p.stat().st_size > MAX_BYTES:
            found.append((rel, 0, "file over 1 MB", f"{p.stat().st_size} bytes"))
        try:
            text = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, FileNotFoundError, IsADirectoryError):
            if p.exists():
                found.append((rel, 0, "binary file", ""))
            continue
        for i, line in enumerate(text.splitlines(), 1):
            for name, what in scan_line(line, terms, secrets, hashes):
                found.append((rel, i, name, what))

    # everything ever added, on every branch: a secret removed in a later commit is still published
    commit, path = "", ""
    for line in git("log", "--all", "-p", "--no-color", "--format=commit %H%nauthor %ae%ncommitter %ce%nsubject %s%n%b").splitlines():
        if line.startswith("commit ") and len(line) == 47:
            commit = line[7:15]; path = ""
        elif line.startswith(("author ", "committer ")):
            mail = line.split(" ", 1)[1]
            if not OK_EMAIL.search(mail):
                found.append((f"commit {commit}", 0, "commit made with a real e-mail address", mask(mail)))
        elif line.startswith("+++ b/"):
            path = line[6:]
            if Path(path).suffix.lower() in BAD_EXT or BAD_NAME.search(path):
                found.append((f"commit {commit}: {path}", 0, "file type that must not be committed (in history)", ""))
        elif line.startswith("Binary files "):
            found.append((f"commit {commit}", 0, "binary file in history", line[13:80]))
        elif (line.startswith("+") and not line.startswith("+++")) or line.startswith("subject ") or (not path and line and not line.startswith(("diff ", "index ", "---", "@@"))):
            for name, what in scan_line(line[1:] if line.startswith("+") else line, terms, secrets, hashes):
                found.append((f"commit {commit}: {path or 'message'}", 0, name, what))

    n_commits = len(git("rev-list", "--all").split())
    print(f"leak check: {len(files)} tracked files, {n_commits} commits; {len(terms)} private terms, "
          f"{len(secrets)} secret values from {n_files} file(s)")
    for p in missing:
        print(f"  warning: secret file not found, so its values were not searched for: {p}")
    if not terms and not n_files:
        print("  note: no private terms or secret files configured; only the general rules were applied (see the top of this file)")
    seen = set()
    for where, ln, name, what in found:
        key = (where, ln, name, what)
        if key in seen:
            continue
        seen.add(key)
        print(f"  FOUND  {where}{':' + str(ln) if ln else ''}  {name}  {what}")
    if seen:
        print(f"leak check FAILED: {len(seen)} finding(s). Nothing should be pushed until each is removed from the history.")
        return 1
    print("leak check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
