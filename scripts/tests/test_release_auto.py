"""Pruebas unitarias para scripts/release-auto.py."""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("release_auto", ROOT / "scripts/release-auto.py")
RA = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RA)


class ReleaseAutoTests(unittest.TestCase):
    def test_renovate_only_commits_trigger_patch_release(self):
        dec = RA.decide_release(
            current_version="1.2.3",
            commits=[{"sha": "a" * 40, "author": "renovate[bot]", "subject": "Update", "labels": ["seguridad"]}],
        )
        self.assertEqual(dec["result"], "release")
        self.assertEqual(dec["next_version"], "1.2.4")

    def test_manual_commit_blocks_unless_opt_in_label(self):
        blocked = RA.decide_release(
            current_version="1.2.3",
            commits=[{"sha": "b" * 40, "author": "Ulzuhan", "subject": "feat:wip", "labels": []}],
        )
        self.assertEqual(blocked["result"], "skip")

        allowed = RA.decide_release(
            current_version="1.2.3",
            commits=[{"sha": "b" * 40, "author": "Ulzuhan", "subject": "chore", "labels": ["release-auto-ok"]}],
        )
        self.assertEqual(allowed["result"], "release")
        self.assertEqual(allowed["next_version"], "1.2.4")

    def test_security_rebuild_with_zero_commits(self):
        ok = RA.decide_release(
            current_version="0.6.1",
            commits=[],
            security_rebuild=True,
            cve_count=3,
            rebuild_cve_count=0,
        )
        self.assertEqual(ok["result"], "release")
        self.assertEqual(ok["next_version"], "0.6.2")
        self.assertIn("security rebuild", ok["reason"])

        still_bad = RA.decide_release(
            current_version="0.6.1",
            commits=[],
            security_rebuild=True,
            cve_count=3,
            rebuild_cve_count=1,
        )
        self.assertEqual(still_bad["result"], "skip")

    def test_prepare_updates_version_and_changelog(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            (repo / "VERSION").write_text("0.6.1\n", encoding="utf-8")
            (repo / "CHANGELOG.md").write_text("# Changelog\n\n## 0.6.1 — 2026-12-10\n\n- Inicial.\n", encoding="utf-8")
            RA.prepare_files(repo, next_version="0.6.2", reason="security rebuild", release_day="2026-12-11")
            self.assertEqual((repo / "VERSION").read_text(encoding="utf-8").strip(), "0.6.2")
            chg = (repo / "CHANGELOG.md").read_text(encoding="utf-8")
            self.assertIn("## 0.6.2 — 2026-12-11", chg)
            self.assertLess(chg.index("0.6.2"), chg.index("0.6.1"))


if __name__ == "__main__":
    unittest.main()
