"""tools/backup_progress.py: copy-only, verified, never overwrites; temp directories only."""
import os as _os; _os.environ.pop("SPE_DATA_DIR", None)  # CS-03/FV-03: never write into a pre-set learner data dir
from datetime import datetime, timezone
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import backup_progress as bp  # noqa: E402


class BackupTests(unittest.TestCase):
    def test_copies_verifies_and_leaves_source_untouched(self):
        with tempfile.TemporaryDirectory() as d:
            src, dst = Path(d) / "user", Path(d) / "backups"
            src.mkdir()
            (src / "study_history.json").write_text('[{"question_id": "Q0001"}]')
            (src / ".study_history.lock").write_text("")
            before = {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in src.iterdir()}
            now = datetime(2027, 1, 1, tzinfo=timezone.utc)
            dest, manifest = bp.backup(src, dst, now)
            self.assertEqual(list(manifest["files"]), ["study_history.json"], "locks and hidden files skipped")
            self.assertTrue(all(bp.verify(dest).values()))
            self.assertEqual({p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in src.iterdir()}, before)
            with self.assertRaises(FileExistsError):
                bp.backup(src, dst, now)
            (dest / "study_history.json").write_text("tampered")
            self.assertFalse(bp.verify(dest)["study_history.json"])
            (dest / "unexpected.json").write_text("[]")
            self.assertFalse(bp.verify(dest)["unexpected.json"], "extra files are flagged")
            (src / "manifest.json").write_text("{}")  # a learner file with that name is copied, never clobbered
            dest2, _ = bp.backup(src, dst, datetime(2027, 1, 2, tzinfo=timezone.utc))
            self.assertEqual((dest2 / "manifest.json").read_text(), "{}")

    def test_default_destination_is_git_ignored(self):
        self.assertIn("data/backups/", (ROOT / ".gitignore").read_text())


if __name__ == "__main__":
    unittest.main()
