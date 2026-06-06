"""ReleaseMesh command line interface."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .models import RobotOsRelease
from .vet import BLOCK, render_markdown, vet


def load_release(path: Path) -> RobotOsRelease:
    return RobotOsRelease.from_dict(json.loads(path.read_text(encoding="utf-8")))


def sample_release() -> dict:
    return {
        "release_id": "rel-hx2-os-2026-06-06",
        "robot_model": "HX-2",
        "version": "4.2.0",
        "prev_version": "4.1.3",
        "change_class": "safety_relevant",
        "changes": [
            "Improve fall-recovery controller stability margin",
            "Update obstacle-detection model to v7",
        ],
        "signed": True,
        "signer": "vendor-ota-signing-key",
        "rollback_version": "4.1.3",
        "affected_fleet_size": 1200,
        "test_pass_rate": 0.97,
        "canary_completed": False,
        "released_at_utc": "2026-06-06T09:00:00+00:00",
        "metadata": {"schema_version": "releasemesh.release.v0.1"},
    }


def cmd_sample(args: argparse.Namespace) -> int:
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(sample_release(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {path}")
    return 0


def cmd_vet(args: argparse.Namespace) -> int:
    release = load_release(Path(args.input))
    result = vet(release)
    print(json.dumps(result.summary_dict(), ensure_ascii=False, indent=2))
    return 1 if result.verdict == BLOCK else 0


def cmd_report(args: argparse.Namespace) -> int:
    release = load_release(Path(args.input))
    result = vet(release)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(render_markdown(result), encoding="utf-8")
    print(f"wrote {output}")
    return 1 if result.verdict == BLOCK else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="releasemesh")
    sub = parser.add_subparsers(dest="command", required=True)

    sample = sub.add_parser("sample", help="write a sample robot OS release JSON")
    sample.add_argument("--output", required=True)
    sample.set_defaults(func=cmd_sample)

    v = sub.add_parser("vet", help="run the release gate and print a verdict + ledger entry (JSON)")
    v.add_argument("--input", required=True)
    v.set_defaults(func=cmd_vet)

    report = sub.add_parser("report", help="write a markdown release ledger report")
    report.add_argument("--input", required=True)
    report.add_argument("--output", required=True)
    report.set_defaults(func=cmd_report)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:  # noqa: BLE001 - concise CLI failure.
        print(f"releasemesh error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
