import sqlite3
import tempfile
import unittest
from pathlib import Path
from tools.sqlite_recovery import snapshot

class RecoveryTests(unittest.TestCase):
    def test_wal_snapshot_and_restore(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            source=root/"source.sqlite"
            with sqlite3.connect(source) as c:
                c.execute("PRAGMA journal_mode=WAL")
                c.execute("CREATE TABLE demo (id INTEGER PRIMARY KEY, value TEXT)")
                c.execute("INSERT INTO demo VALUES (1,'fictional')")
                c.commit()
                backup=snapshot(source,root/"backup.sqlite")
                c.execute("INSERT INTO demo VALUES (2,'later')")
                c.commit()
                restored=snapshot(backup,root/"restored.sqlite")
                with sqlite3.connect(restored) as r:
                    self.assertEqual(r.execute("SELECT * FROM demo").fetchall(),[(1,"fictional")])
                self.assertEqual(c.execute("SELECT COUNT(*) FROM demo").fetchone()[0],2)
                with self.assertRaises(FileExistsError):
                    snapshot(backup,source)
                with self.assertRaises(FileExistsError):
                    snapshot(source,backup)
    def test_invalid_source_not_published(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            source=root/"broken.sqlite"
            source.write_bytes(b"not a database")
            with self.assertRaises(sqlite3.DatabaseError):
                snapshot(source,root/"restored.sqlite")
            self.assertFalse((root/"restored.sqlite").exists())
            self.assertFalse(list(root.glob(".vg-snapshot-*")))
