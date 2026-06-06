"""ReleaseMesh release-spec validation.

Validation is deterministic and never raises on bad domain data: it returns a
list of severity-coded issues so the CLI can exit cleanly with evidence.
"""

from __future__ import annotations

from .models import CHANGE_CLASSES, RobotOsRelease, ValidationIssue


def parse_version(text: str) -> tuple[int, int, int] | None:
    """Parse 'major.minor.patch' into a comparable tuple, or None if malformed."""
    parts = text.split(".")
    if len(parts) != 3:
        return None
    try:
        return (int(parts[0]), int(parts[1]), int(parts[2]))
    except ValueError:
        return None


def validate(release: RobotOsRelease) -> list[ValidationIssue]:
    issues: list[ValidationIssue] = []

    if parse_version(release.version) is None:
        issues.append(ValidationIssue("bad_version", "error", f"version '{release.version}' is not major.minor.patch", "version"))
    if parse_version(release.prev_version) is None:
        issues.append(ValidationIssue("bad_prev_version", "error", f"prev_version '{release.prev_version}' is not major.minor.patch", "prev_version"))

    if release.change_class not in CHANGE_CLASSES:
        issues.append(
            ValidationIssue(
                "unknown_change_class",
                "error",
                f"change_class '{release.change_class}' not in {sorted(CHANGE_CLASSES)}",
                "change_class",
            )
        )

    if not 0.0 <= release.test_pass_rate <= 1.0:
        issues.append(ValidationIssue("test_rate_out_of_range", "error", f"test_pass_rate {release.test_pass_rate} not in [0, 1]", "test_pass_rate"))

    if release.affected_fleet_size < 0:
        issues.append(ValidationIssue("negative_fleet_size", "error", f"affected_fleet_size {release.affected_fleet_size} < 0", "affected_fleet_size"))

    if not release.changes:
        issues.append(ValidationIssue("no_changes", "error", "release has no change entries", "changes"))

    return issues


def has_errors(issues: list[ValidationIssue]) -> bool:
    return any(issue.severity == "error" for issue in issues)
