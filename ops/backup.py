"""Encrypted application-data backups. Invoke with create, verify or restore."""
import argparse
from datetime import datetime, timezone
import os
from pathlib import Path
import secrets
import stat
import sys

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

PROJECT = "student-performance-system"
HEADER = b"APP-BACKUP-1/" + PROJECT.encode() + b"\n"
ROOT = Path(__file__).resolve().parents[1]
LIMIT = 128 * 1024 * 1024


def external(value):
    path = Path(value).expanduser()
    if not path.is_absolute() or path.is_symlink():
        raise ValueError("Absolute external path required")
    path = path.resolve()
    if path.is_relative_to(ROOT):
        raise ValueError("Keep data outside the checkout")
    return path


def private(path):
    if os.name == "posix" and stat.S_IMODE(path.stat().st_mode) & 0o077:
        raise PermissionError("Use owner-only permissions")


def write_new(path, content):
    with open(path, "xb", opener=lambda name, flags: os.open(name, flags, 0o600)) as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())


def read_archive(path, cipher):
    if path.stat().st_size > LIMIT + len(HEADER) + 28:
        raise ValueError("Archive exceeds application limit")
    data = path.read_bytes()
    if not data.startswith(HEADER):
        raise ValueError("Wrong application or backup version")
    payload = data[len(HEADER):]
    return cipher.decrypt(payload[:12], payload[12:], HEADER)


import sqlite3
from contextlib import closing

DB_SETTING = "STUDENT_DB_PATH"
REQUIRED_TABLE = "student"


def snapshot():
    # No fallback path. Temporary browser sessions are never archived.
    source = external(os.environ[DB_SETTING])
    with closing(sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)) as db:
        with closing(sqlite3.connect(":memory:")) as copy:
            db.backup(copy)
            return copy.serialize()


def validate(raw):
    with closing(sqlite3.connect(":memory:")) as db:
        db.deserialize(raw)
        db.execute("PRAGMA trusted_schema=OFF")
        if db.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite integrity check failed")
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                          (REQUIRED_TABLE,)).fetchone():
            raise ValueError("Unexpected SQLite schema")


def restore(raw):
    dest = external(os.environ["RESTORE_PATH"])
    private(dest.parent)
    if any(Path(str(dest) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
        raise ValueError("Destination has existing SQLite sidecars")
    write_new(dest, raw)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["create", "verify", "restore"])
    parser.add_argument("archive", nargs="?")
    args = parser.parse_args()
    if (args.action == "create") != (args.archive is None):
        parser.error("Provide the archive path only for verify and restore")
    key = external(os.environ["BACKUP_KEY_FILE"])
    private(key)
    material = bytes.fromhex(key.read_text(encoding="ascii").strip())
    if len(material) != 32:
        raise ValueError("Expected 32 bytes")
    cipher = AESGCM(material)
    if args.action == "create":
        folder = external(os.environ["BACKUP_DIR"])
        private(folder)
        if not folder.is_dir() or key.is_relative_to(folder):
            raise ValueError("Use separate storage for the key and backups")
        raw = snapshot()
        validate(raw)
        if len(raw) > LIMIT:
            raise ValueError("Dataset too large for this tool")
        nonce = secrets.token_bytes(12)
        sealed = HEADER + nonce + cipher.encrypt(nonce, raw, HEADER)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        dest = folder / f"{PROJECT}-{stamp}-{secrets.token_hex(6)}.enc"
        write_new(dest, sealed)
        if read_archive(dest, cipher) != raw:
            raise ValueError("Read-back check failed")
        print("Encrypted and verified", dest.name)
    else:
        raw = read_archive(external(args.archive), cipher)
        validate(raw)
        if args.action == "restore":
            restore(raw)
        print(args.action.capitalize(), "complete")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # Driver errors may contain connection strings, filenames or document values.
        sys.exit("Backup operation failed. Check permissions, storage, key, archive and target. See OPERATIONS.md.")
