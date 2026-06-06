"""ReleaseMesh data models.

A robot OS release is vetted like a regulated vehicle software update. The gate is
deterministic and produces an append-ready, content-hashed ledger entry so the
release history is reproducible and auditable.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


# Vehicle-style change classification, from routine to recall.
CHANGE_CLASSES = {"routine", "safety_relevant", "recall"}

# Gate thresholds (planning constants).
REQUIRED_TEST_PASS_RATE = 0.95   # for safety_relevant changes
CANARY_FLEET_THRESHOLD = 100     # above this, large non-recall rollouts must stage


@dataclass(frozen=True)
class RobotOsRelease:
    release_id: str
    robot_model: str
    version: str
    prev_version: str
    change_class: str
    changes: list[str]
    signed: bool
    signer: str
    rollback_version: str
    affected_fleet_size: int
    test_pass_rate: float
    canary_completed: bool
    released_at_utc: str
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "RobotOsRelease":
        return cls(
            release_id=str(data["release_id"]),
            robot_model=str(data.get("robot_model", "")),
            version=str(data["version"]),
            prev_version=str(data.get("prev_version", "0.0.0")),
            change_class=str(data.get("change_class", "routine")).lower(),
            changes=[str(c) for c in data.get("changes", [])],
            signed=bool(data.get("signed", False)),
            signer=str(data.get("signer", "")),
            rollback_version=str(data.get("rollback_version", "")),
            affected_fleet_size=int(data.get("affected_fleet_size", 0)),
            test_pass_rate=float(data.get("test_pass_rate", 0.0)),
            canary_completed=bool(data.get("canary_completed", False)),
            released_at_utc=str(data.get("released_at_utc", "")),
            metadata=dict(data.get("metadata", {})),
        )


@dataclass(frozen=True)
class ValidationIssue:
    code: str
    severity: str  # "error" | "warning" | "info"
    message: str
    field: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "severity": self.severity, "message": self.message, "field": self.field}


@dataclass(frozen=True)
class ReleaseControl:
    """One release control outcome."""

    control: str       # "signature" | "version" | "rollback" | "validation" | "rollout"
    outcome: str       # "admit" | "staged" | "block"
    message: str

    def to_dict(self) -> dict[str, Any]:
        return {"control": self.control, "outcome": self.outcome, "message": self.message}


@dataclass(frozen=True)
class LedgerEntry:
    """An append-ready, content-hashed release ledger record."""

    release_id: str
    robot_model: str
    version: str
    prev_version: str
    change_class: str
    signed: bool
    signer: str
    rollback_version: str
    affected_fleet_size: int
    content_hash: str
    released_at_utc: str
    verdict: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "release_id": self.release_id,
            "robot_model": self.robot_model,
            "version": self.version,
            "prev_version": self.prev_version,
            "change_class": self.change_class,
            "signed": self.signed,
            "signer": self.signer,
            "rollback_version": self.rollback_version,
            "affected_fleet_size": self.affected_fleet_size,
            "content_hash": self.content_hash,
            "released_at_utc": self.released_at_utc,
            "verdict": self.verdict,
        }


@dataclass(frozen=True)
class EvidenceItem:
    """One control evaluation with its threshold and basis."""

    control: str
    detail: str
    source: str

    def to_dict(self) -> dict[str, Any]:
        return {"control": self.control, "detail": self.detail, "source": self.source}
