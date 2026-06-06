"""ReleaseMesh: admissibility + rollout gate for robot OS releases.

ReleaseMesh is the narrow beachhead adapter node of the Robot OS Release Ledger
Autonomous Compatibility Mesh (IDEA-007). It transplants the vehicle world's
type-approval, recall, signed-update, and staged-rollout discipline onto robot
software: given one robot OS release, it deterministically checks signature,
version monotonicity, rollback path, validation gate, and staged-rollout rules,
emits an append-ready content-hashed ledger entry, and returns an auditable verdict.

It produces a release admissibility and rollout decision for one declared release,
not a homologation, certification, or an actual deployment action. It decides
whether a release may enter the ledger and how to stage it; it does not push software.
"""

from __future__ import annotations

__version__ = "0.1.0"

__all__ = ["__version__"]
