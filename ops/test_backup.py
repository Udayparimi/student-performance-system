"""Local recovery drill using only synthetic records and a fresh destination."""
from pathlib import Path
import os
import secrets
import subprocess
import sys
import tempfile
import unittest

BACKUP = Path(__file__).with_name("backup.py")


class Recovery(unittest.TestCase):
    def command(self, *args, success=True, **changes):
        result = subprocess.run(
            [sys.executable, str(BACKUP), *map(str, args)], capture_output=True,
            env={**self.settings, **changes}, timeout=60,
        )
        self.assertEqual(result.returncode == 0, success)
        self.assertNotIn(b"PRIVATE_FIXTURE", result.stdout + result.stderr)

    def test_recovery(self):
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        folder = Path(scratch.name).resolve()
        archives = folder / "archives"
        archives.mkdir(mode=0o700)
        key = folder / "key"
        key.write_text(secrets.token_hex(32))
        key.chmod(0o600)
        self.settings = {k: v for k, v in os.environ.items()
                         if k.upper() in {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP",
                                          "PYTHONPATH", "USERPROFILE", "HOME", "LOCALAPPDATA"}}
        self.settings.update(BACKUP_DIR=str(archives), BACKUP_KEY_FILE=str(key))
        import sqlite3
        from contextlib import closing
        src = folder / "source.sqlite"
        dest = folder / "new.sqlite"
        with closing(sqlite3.connect(src)) as db:
            db.execute("CREATE TABLE student (example TEXT)")
            db.execute("INSERT INTO student VALUES ('PRIVATE_FIXTURE')")
            db.commit()
        self.settings.update(STUDENT_DB_PATH=str(src), RESTORE_PATH=str(dest))
        self.command("create")
        [archive] = archives.glob("*.enc")
        self.assertNotIn(b"PRIVATE_FIXTURE", archive.read_bytes())
        self.command("verify", archive)
        broken = archives / "broken.enc"
        broken.write_bytes(archive.read_bytes()[:-1])
        self.command("restore", broken, success=False)
        wrong = folder / "wrong"
        wrong.write_text(secrets.token_hex(32))
        wrong.chmod(0o600)
        self.command("restore", archive, BACKUP_KEY_FILE=str(wrong), success=False)
        self.command("restore", archive)
        self.command("restore", archive, success=False)
        with closing(sqlite3.connect(dest)) as db:
            self.assertEqual(db.execute("SELECT example FROM student").fetchone()[0], "PRIVATE_FIXTURE")


if __name__ == "__main__":
    unittest.main()
