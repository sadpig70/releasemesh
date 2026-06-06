"""Tests for the ReleaseMesh release gate."""

from __future__ import annotations

import unittest

from releasemesh.models import RobotOsRelease
from releasemesh.validate import has_errors
from releasemesh.vet import ADMIT, BLOCK, STAGED, content_hash, vet


def release(**overrides) -> RobotOsRelease:
    base = dict(
        release_id="rel-1",
        robot_model="HX-2",
        version="4.2.0",
        prev_version="4.1.3",
        change_class="routine",
        changes=["minor logging tweak"],
        signed=True,
        signer="vendor-key",
        rollback_version="4.1.3",
        affected_fleet_size=10,
        test_pass_rate=0.99,
        canary_completed=False,
        released_at_utc="2026-06-06T09:00:00+00:00",
    )
    base.update(overrides)
    return RobotOsRelease(**base)


class TestVerdicts(unittest.TestCase):
    def test_small_signed_routine_admits(self):
        result = vet(release())
        self.assertEqual(result.verdict, ADMIT)
        self.assertEqual(result.controls, [])

    def test_unsigned_blocks(self):
        result = vet(release(signed=False))
        self.assertEqual(result.verdict, BLOCK)
        self.assertTrue(any(c.control == "signature" for c in result.controls))

    def test_version_regression_blocks(self):
        result = vet(release(version="4.1.0", prev_version="4.1.3"))
        self.assertEqual(result.verdict, BLOCK)
        self.assertTrue(any(c.control == "version" for c in result.controls))

    def test_equal_version_blocks(self):
        result = vet(release(version="4.1.3", prev_version="4.1.3"))
        self.assertEqual(result.verdict, BLOCK)

    def test_safety_change_without_rollback_blocks(self):
        result = vet(release(change_class="safety_relevant", rollback_version=""))
        self.assertEqual(result.verdict, BLOCK)
        self.assertTrue(any(c.control == "rollback" for c in result.controls))

    def test_safety_change_low_test_rate_blocks(self):
        result = vet(release(change_class="safety_relevant", test_pass_rate=0.80))
        self.assertEqual(result.verdict, BLOCK)
        self.assertTrue(any(c.control == "validation" for c in result.controls))

    def test_recall_is_staged(self):
        result = vet(release(change_class="recall", affected_fleet_size=5))
        self.assertEqual(result.verdict, STAGED)

    def test_large_fleet_without_canary_is_staged(self):
        result = vet(release(affected_fleet_size=5000, canary_completed=False))
        self.assertEqual(result.verdict, STAGED)

    def test_large_fleet_with_canary_admits(self):
        result = vet(release(affected_fleet_size=5000, canary_completed=True))
        self.assertEqual(result.verdict, ADMIT)

    def test_block_dominates_staged(self):
        # large fleet (staged) + unsigned (block) -> block wins
        result = vet(release(affected_fleet_size=5000, signed=False))
        self.assertEqual(result.verdict, BLOCK)


class TestLedgerEntry(unittest.TestCase):
    def test_entry_always_present_with_hash(self):
        result = vet(release())
        self.assertEqual(result.ledger_entry.release_id, "rel-1")
        self.assertTrue(result.ledger_entry.content_hash.startswith("sha256:"))
        self.assertEqual(result.ledger_entry.verdict, result.verdict)

    def test_content_hash_is_deterministic(self):
        changes = ["a", "b", "c"]
        self.assertEqual(content_hash(changes), content_hash(changes))
        self.assertNotEqual(content_hash(changes), content_hash(["a", "b", "d"]))

    def test_entry_present_even_when_blocked(self):
        result = vet(release(signed=False))
        self.assertEqual(result.verdict, BLOCK)
        self.assertTrue(result.ledger_entry.content_hash.startswith("sha256:"))


class TestBlockingInputs(unittest.TestCase):
    def test_bad_version_blocks(self):
        result = vet(release(version="four.two"))
        self.assertEqual(result.verdict, BLOCK)
        self.assertTrue(has_errors(result.issues))
        self.assertEqual(result.controls, [])

    def test_unknown_change_class_blocks(self):
        result = vet(release(change_class="experimental"))
        self.assertEqual(result.verdict, BLOCK)
        self.assertTrue(any(i.code == "unknown_change_class" for i in result.issues))

    def test_no_changes_blocks(self):
        result = vet(release(changes=[]))
        self.assertEqual(result.verdict, BLOCK)
        self.assertTrue(any(i.code == "no_changes" for i in result.issues))


if __name__ == "__main__":
    unittest.main()
