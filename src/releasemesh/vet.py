"""ReleaseMesh release admissibility gate.

Vets one robot OS release against five vehicle-style controls, builds an
append-ready content-hashed ledger entry, and aggregates the controls into a
single verdict. Maps the source lenses onto exact logic:

- L11 DomainTransplant : vehicle type-approval / recall / OTA rules onto robot OS
- L19 Aggregation      : aggregate independent release controls into one verdict
- L13 FrequencyShift   : every release re-runs the gate, building an append-only ledger

Everything here is exact comparison or set membership, and the ledger content hash
is a real SHA-256 over canonical change text. No value is judged at run time; every
control is recorded in `evidence`.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from .models import (
    CANARY_FLEET_THRESHOLD,
    REQUIRED_TEST_PASS_RATE,
    EvidenceItem,
    LedgerEntry,
    ReleaseControl,
    RobotOsRelease,
    ValidationIssue,
)
from .validate import has_errors, parse_version, validate

DISCLAIMER = (
    "Release admissibility decision only. ReleaseMesh decides whether a robot OS "
    "release may enter the ledger and how to stage its rollout; it is not a "
    "homologation or certification and it does not push software."
)

ADMIT = "admit"
STAGED = "staged"
BLOCK = "block"

_RANK = {ADMIT: 0, STAGED: 1, BLOCK: 2}


@dataclass(frozen=True)
class ReleaseResult:
    release_id: str
    robot_model: str
    verdict: str
    controls: list[ReleaseControl]
    ledger_entry: LedgerEntry
    evidence: list[EvidenceItem]
    issues: list[ValidationIssue]

    def summary_dict(self) -> dict:
        return {
            "release_id": self.release_id,
            "robot_model": self.robot_model,
            "verdict": self.verdict,
            "controls": [c.to_dict() for c in self.controls],
            "ledger_entry": self.ledger_entry.to_dict(),
            "evidence": [e.to_dict() for e in self.evidence],
            "issues": [i.to_dict() for i in self.issues],
            "disclaimer": DISCLAIMER,
        }


def content_hash(changes: list[str]) -> str:
    """Deterministic SHA-256 over canonical change text."""
    canonical = "\n".join(changes).encode("utf-8")
    return "sha256:" + hashlib.sha256(canonical).hexdigest()


def vet(release: RobotOsRelease) -> ReleaseResult:
    """Robot OS release admissibility + rollout gate."""
    issues = validate(release)
    entry = _build_ledger_entry(release, BLOCK if has_errors(issues) else None)

    if has_errors(issues):
        return ReleaseResult(release.release_id, release.robot_model, BLOCK, [], entry, [], issues)

    controls: list[ReleaseControl] = []
    evidence: list[EvidenceItem] = []

    controls += _signature_check(release, evidence)
    controls += _version_check(release, evidence)
    controls += _rollback_check(release, evidence)
    controls += _validation_gate(release, evidence)
    controls += _rollout_check(release, evidence)

    verdict = _decide_verdict(controls)
    entry = _build_ledger_entry(release, verdict)
    return ReleaseResult(release.release_id, release.robot_model, verdict, controls, entry, evidence, issues)


def _signature_check(release: RobotOsRelease, evidence: list[EvidenceItem]) -> list[ReleaseControl]:
    evidence.append(EvidenceItem("signature", f"signed={release.signed} signer='{release.signer}'", "release signature"))
    if not release.signed:
        return [ReleaseControl("signature", BLOCK, "release is not signed; unsigned releases cannot enter the ledger")]
    return []


def _version_check(release: RobotOsRelease, evidence: list[EvidenceItem]) -> list[ReleaseControl]:
    cur = parse_version(release.version)
    prev = parse_version(release.prev_version)
    evidence.append(EvidenceItem("version", f"{release.prev_version} -> {release.version}", "semantic version order"))
    if cur is not None and prev is not None and cur <= prev:
        return [ReleaseControl("version", BLOCK, f"version {release.version} does not increase over prev {release.prev_version}")]
    return []


def _rollback_check(release: RobotOsRelease, evidence: list[EvidenceItem]) -> list[ReleaseControl]:
    needs_rollback = release.change_class in {"safety_relevant", "recall"}
    evidence.append(EvidenceItem("rollback", f"change_class={release.change_class} rollback='{release.rollback_version}'", "rollback policy"))
    if needs_rollback and not release.rollback_version:
        return [ReleaseControl("rollback", BLOCK, f"{release.change_class} change requires a rollback_version")]
    return []


def _validation_gate(release: RobotOsRelease, evidence: list[EvidenceItem]) -> list[ReleaseControl]:
    if release.change_class != "safety_relevant":
        return []
    evidence.append(EvidenceItem("validation", f"test_pass_rate {release.test_pass_rate} vs required {REQUIRED_TEST_PASS_RATE}", "validation gate"))
    if release.test_pass_rate < REQUIRED_TEST_PASS_RATE:
        return [ReleaseControl("validation", BLOCK, f"test_pass_rate {release.test_pass_rate} below required {REQUIRED_TEST_PASS_RATE} for safety change")]
    return []


def _rollout_check(release: RobotOsRelease, evidence: list[EvidenceItem]) -> list[ReleaseControl]:
    evidence.append(
        EvidenceItem("rollout", f"fleet {release.affected_fleet_size} (threshold {CANARY_FLEET_THRESHOLD}), canary_completed={release.canary_completed}, class={release.change_class}", "staged rollout policy")
    )
    if release.change_class == "recall":
        return [ReleaseControl("rollout", STAGED, "recall must roll out staged with monitoring even when expedited")]
    if release.affected_fleet_size > CANARY_FLEET_THRESHOLD and not release.canary_completed:
        return [
            ReleaseControl(
                "rollout",
                STAGED,
                f"fleet {release.affected_fleet_size} exceeds canary threshold {CANARY_FLEET_THRESHOLD}; staged rollout required",
            )
        ]
    return []


def _build_ledger_entry(release: RobotOsRelease, verdict: str | None) -> LedgerEntry:
    return LedgerEntry(
        release_id=release.release_id,
        robot_model=release.robot_model,
        version=release.version,
        prev_version=release.prev_version,
        change_class=release.change_class,
        signed=release.signed,
        signer=release.signer,
        rollback_version=release.rollback_version,
        affected_fleet_size=release.affected_fleet_size,
        content_hash=content_hash(release.changes),
        released_at_utc=release.released_at_utc,
        verdict=verdict or "pending",
    )


def _decide_verdict(controls: list[ReleaseControl]) -> str:
    if not controls:
        return ADMIT
    return max((c.outcome for c in controls), key=lambda o: _RANK[o])


def render_markdown(result: ReleaseResult) -> str:
    lines: list[str] = []
    lines.append(f"# ReleaseMesh Release Ledger Report — {result.release_id}")
    lines.append("")
    lines.append(f"- Robot model: {result.robot_model or 'n/a'}")
    lines.append(f"- **Verdict: {result.verdict.upper()}**")

    if result.issues:
        lines.append("")
        lines.append("## Blocking Issues")
        lines.append("")
        for issue in result.issues:
            scope = f" ({issue.field})" if issue.field else ""
            lines.append(f"- **[{issue.severity}] {issue.code}**{scope} — {issue.message}")

    lines.append("")
    lines.append("## Release Controls")
    lines.append("")
    if result.controls:
        for c in result.controls:
            lines.append(f"- **[{c.outcome}] {c.control}** — {c.message}")
    else:
        lines.append("- All controls clear.")

    e = result.ledger_entry
    lines.append("")
    lines.append("## Ledger Entry (append-ready)")
    lines.append("")
    lines.append("| Field | Value |")
    lines.append("|---|---|")
    lines.append(f"| release_id | {e.release_id} |")
    lines.append(f"| version | {e.prev_version} → {e.version} |")
    lines.append(f"| change_class | {e.change_class} |")
    lines.append(f"| signed | {e.signed} ({e.signer or 'n/a'}) |")
    lines.append(f"| rollback_version | {e.rollback_version or 'none'} |")
    lines.append(f"| affected_fleet_size | {e.affected_fleet_size} |")
    lines.append(f"| content_hash | {e.content_hash} |")
    lines.append(f"| released_at_utc | {e.released_at_utc or 'n/a'} |")
    lines.append(f"| verdict | {e.verdict} |")

    lines.append("")
    lines.append("## Evidence Trail")
    lines.append("")
    lines.append("| Control | Detail | Source |")
    lines.append("|---|---|---|")
    for ev in result.evidence:
        lines.append(f"| {ev.control} | {ev.detail} | {ev.source} |")

    lines.append("")
    lines.append("---")
    lines.append("")
    lines.append(f"> {DISCLAIMER}")
    lines.append("")
    return "\n".join(lines)
