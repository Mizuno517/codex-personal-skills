#!/usr/bin/env python3
"""Exercise the state CLI against an isolated Vault, never the user's notes."""

import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "ingest_state.py"
spec = importlib.util.spec_from_file_location("ingest_state", SCRIPT)
module = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True
spec.loader.exec_module(module)
SOURCE = "KnowledgeBase/raw/素材.md"
TARGET = "KnowledgeBase/wiki/論点.md"
SECOND = "KnowledgeBase/wiki/比較.md"


class IngestStateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.vault = Path(self.temp.name).resolve()
        self.write(SOURCE, "# 素材\n\n論点A。比較B。\n")
        self.write(TARGET, "---\nupdated: 2026-10-01\n---\n# 論点\n論点A。\n")
        self.write("KnowledgeBase/wiki/index.md", "# 目次\n[[論点]]\n")
        self.write("KnowledgeBase/wiki/log.md", "# 履歴\n素材.md → 論点.md（論点A）\n")

    def write(self, relative, content):
        path = self.vault / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def cli(self, *args, success=True):
        result = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "--vault", str(self.vault)] + list(args),
            capture_output=True, text=True)
        if success:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)
        self.assertNotEqual(result.returncode, 0)
        return result.stderr

    def status(self):
        return self.cli("status", SOURCE)

    def record(self, state="complete", sha256=None, targets=None, remaining=""):
        args = ["record", SOURCE, "--sha256", sha256 or self.status()["sha256"],
                "--status", state]
        for target in (targets if targets is not None else [TARGET]):
            args.extend(["--target", target])
        if state == "complete":
            args.append("--verified")
        if remaining:
            args.extend(["--remaining", remaining])
        return self.cli(*args)

    def snapshot(self):
        return {str(p.relative_to(self.vault)): (p.read_bytes(), p.stat().st_mtime_ns)
                for p in self.vault.rglob("*") if p.is_file()}

    def test_second_run_has_no_file_or_mtime_changes(self):
        self.record()
        before = self.snapshot()
        self.assertEqual(self.status()["action"], "skip")
        self.assertFalse(self.record()["written"])
        self.assertEqual(self.snapshot(), before)

    def test_source_mtime_alone_does_not_trigger_ingestion(self):
        self.record()
        path = self.vault / SOURCE
        os.utime(str(path), (1, 1))
        before = self.snapshot()
        self.assertEqual(self.status()["action"], "skip")
        self.assertEqual(self.snapshot(), before)

    def test_content_change_returns_previous_targets_for_review(self):
        self.record()
        self.write(SOURCE, "# 素材\n論点Aの条件変更。比較B。\n")
        before = self.snapshot()
        result = self.status()
        self.assertEqual(result["action"], "review-changed")
        self.assertNotEqual(result["sha256"], result["record"]["sha256"])
        self.assertEqual(result["record"]["targets"], [TARGET])
        self.assertEqual(self.snapshot(), before)

    def test_metadata_only_change_can_record_without_wiki_changes(self):
        self.record()
        self.write(SOURCE, "# 素材\n\n論点A。比較B。\n\n")
        before = self.snapshot()
        self.assertEqual(self.status()["action"], "review-changed")
        self.record()  # Caller has compared the content and confirmed no wiki update.
        after = self.snapshot()
        for name, value in before.items():
            if name != module.STATE_PATH:
                self.assertEqual(after[name], value)
        self.assertEqual(self.status()["action"], "skip")

    def test_partial_failure_resumes_only_missing_topic(self):
        self.record("partial", remaining="比較Bを比較.mdへ統合。index・log検証が残る")
        before = self.snapshot()[TARGET]
        result = self.status()
        self.assertEqual(result["action"], "resume")
        self.assertIn("比較B", result["record"]["remaining"])
        # Fixture follows the workflow: existing A stays intact; only B is added.
        self.write(SECOND, "# 比較\n比較B。\n")
        self.write("KnowledgeBase/wiki/index.md", "# 目次\n[[論点]]\n[[比較]]\n")
        self.write("KnowledgeBase/wiki/log.md", "# 履歴\n素材.md → 論点.md（論点A）\n継続: 比較B → 比較.md\n")
        self.record(targets=[TARGET, SECOND])
        self.assertEqual(self.snapshot()[TARGET], before)
        finished = self.snapshot()
        self.assertEqual(self.status()["action"], "skip")
        self.assertEqual(self.snapshot(), finished)

    def test_failure_after_wiki_write_before_checkpoint_is_not_complete(self):
        self.record("partial", targets=[], remaining="論点Aの本文照合とindex・log検証")
        # A already exists on disk, although the interrupted checkpoint has no target.
        result = self.status()
        self.assertEqual(result["action"], "resume")
        self.assertEqual(result["record"]["targets"], [])
        before = self.snapshot()[TARGET]
        self.record()  # Inspect existing A instead of writing A again.
        self.assertEqual(self.snapshot()[TARGET], before)

    def test_legacy_migration_does_not_regenerate_existing_wiki(self):
        before = self.snapshot()
        self.assertEqual(self.status()["action"], "review-existing")
        self.assertEqual(self.snapshot(), before)
        # Existing log and source/body were inspected; only add the baseline state.
        self.record()
        after = self.snapshot()
        self.assertEqual(set(after) - set(before), {module.STATE_PATH})
        for name, value in before.items():
            self.assertEqual(after[name], value)
        self.assertEqual(self.status()["action"], "skip")

    def test_legacy_partial_migration_retains_remaining_work(self):
        before = self.snapshot()
        self.record("partial", remaining="旧logはAのみ。比較Bは未反映")
        result = self.status()
        self.assertEqual(result["action"], "resume")
        for name, value in before.items():
            self.assertEqual(self.snapshot()[name], value)

    def test_changed_source_during_ingestion_rejects_stale_completion(self):
        self.record("partial", remaining="検証が残る")
        original = self.status()["sha256"]
        self.write(SOURCE, "処理中に変更された本文\n")
        before = self.snapshot()
        error = self.cli("record", SOURCE, "--sha256", original,
                         "--status", "complete", "--target", TARGET, "--verified",
                         success=False)
        self.assertIn("source changed", error)
        self.assertEqual(self.snapshot(), before)

    def test_completion_and_partial_require_evidence(self):
        sha = self.status()["sha256"]
        before = self.snapshot()
        for options in (
            ["--status", "complete", "--target", TARGET],
            ["--status", "complete", "--verified"],
            ["--status", "complete", "--target", SECOND, "--verified"],
            ["--status", "partial"],
            ["--status", "complete", "--target", TARGET, "--verified", "--remaining", "未検証"],
        ):
            self.cli("record", SOURCE, "--sha256", sha, *options, success=False)
            self.assertEqual(self.snapshot(), before)

    def test_missing_target_requires_review(self):
        self.record()
        (self.vault / TARGET).unlink()
        result = self.status()
        self.assertEqual(result["action"], "review-missing-targets")
        self.assertEqual(result["missing_targets"], [TARGET])

    def test_corrupt_state_is_never_overwritten(self):
        self.write(module.STATE_PATH, '{"version": 99, "sources": {}}\n')
        before = self.snapshot()
        self.cli("status", SOURCE, success=False)
        self.cli("record", SOURCE, "--sha256", "0" * 64,
                 "--status", "partial", "--remaining", "確認", success=False)
        self.assertEqual(self.snapshot(), before)

    def test_outside_paths_are_rejected(self):
        self.cli("status", "KnowledgeBase/raw/../wiki/論点.md", success=False)
        self.cli("status", str(self.vault / SOURCE), success=False)
        with tempfile.TemporaryDirectory() as outside:
            external = Path(outside) / "outside.md"
            external.write_text("outside", encoding="utf-8")
            (self.vault / "KnowledgeBase/raw/link.md").symlink_to(external)
            self.cli("status", "KnowledgeBase/raw/link.md", success=False)

    def test_failed_atomic_replace_preserves_previous_record(self):
        self.record("partial", remaining="未検証")
        before = self.snapshot()
        state = module.load_state(self.vault)
        state["sources"][SOURCE]["remaining"] = "新しい残作業"
        with patch.object(module.os, "replace", side_effect=OSError("write failed")):
            with self.assertRaises(OSError):
                module.save_state(self.vault, state)
        self.assertEqual(self.snapshot(), before)


if __name__ == "__main__":
    unittest.main(verbosity=2)
