"""The planted secrets below are put together at run time, so that this file itself passes the check."""
import os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "leak_check.py"


def repo(files):
    root = Path(tempfile.mkdtemp(prefix="coldopen-leak-"))
    (root / "scripts").mkdir()
    shutil.copy(SCRIPT, root / "scripts" / "leak_check.py")
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@users.noreply.github.com", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@users.noreply.github.com", COLDOPEN_PRIVATE_TERMS=str(root / "terms.txt"), COLDOPEN_SECRET_FILES=str(root / "secret.env"),
               XDG_CONFIG_HOME=str(root / "cfg"))
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(text if isinstance(text, bytes) else text.encode())
    for cmd in (["git", "init", "-q", "-b", "main"], ["git", "add", "-f", "--all", "--", ":!terms.txt", ":!secret.env"], ["git", "commit", "-q", "-m", "test"]):
        subprocess.run(cmd, cwd=root, env=env, check=True, capture_output=True)
    r = subprocess.run([sys.executable, "scripts/leak_check.py"], cwd=root, env=env, capture_output=True, text=True)
    return r.returncode, r.stdout


class LeakCheck(unittest.TestCase):
    def test_a_clean_tree_passes(self):
        code, out = repo({"a.py": "x = 1\n", "terms.txt": "acme-internal\n", "secret.env": "API=s3cr3tvalue12345\n"})
        self.assertEqual(code, 0, out)

    def test_a_key_assignment_is_found(self):
        code, out = repo({"a.py": "API_" + "KEY = 'abcd1234efgh5678ijkl'\n"})
        self.assertEqual(code, 1); self.assertIn("secret assignment", out)

    def test_a_real_secret_value_is_found_and_not_printed(self):
        code, out = repo({"a.txt": "see s3cr3tvalue12345 here\n", "secret.env": "API=s3cr3tvalue12345\n"})
        self.assertEqual(code, 1); self.assertIn("one of your real secret values", out); self.assertNotIn("s3cr3tvalue12345", out)

    def test_a_private_term_is_found(self):
        code, out = repo({"a.txt": "built at Acme-Internal\n", "terms.txt": "acme-internal\n"})
        self.assertEqual(code, 1); self.assertIn("your private term", out)

    def test_a_home_path_is_found(self):
        code, out = repo({"a.py": "p = '/Us" + "ers/alice/work'\n"})
        self.assertEqual(code, 1); self.assertIn("home folder path", out)

    def test_media_is_found(self):
        code, out = repo({"clip.mp4": b"\x00\x01\x02"})
        self.assertEqual(code, 1); self.assertIn("must not be committed", out)

    def test_a_secret_removed_later_is_still_found_in_history(self):
        root = Path(tempfile.mkdtemp(prefix="coldopen-leak-"))
        (root / "scripts").mkdir(); shutil.copy(SCRIPT, root / "scripts" / "leak_check.py")
        env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@users.noreply.github.com", GIT_COMMITTER_NAME="t",
                   GIT_COMMITTER_EMAIL="t@users.noreply.github.com", XDG_CONFIG_HOME=str(root / "cfg"))
        git = lambda *a: subprocess.run(["git", *a], cwd=root, env=env, check=True, capture_output=True)
        git("init", "-q", "-b", "main")
        (root / "a.py").write_text("token = 'ghp_" + "a1B2" * 9 + "'\n"); git("add", "-A"); git("commit", "-q", "-m", "one")
        (root / "a.py").write_text("token = None\n"); git("add", "-A"); git("commit", "-q", "-m", "two")
        r = subprocess.run([sys.executable, "scripts/leak_check.py"], cwd=root, env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 1, r.stdout); self.assertIn("key format", r.stdout)


if __name__ == "__main__":
    unittest.main()
