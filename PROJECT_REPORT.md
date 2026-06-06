# ReleaseMesh Project Report

## Summary

ReleaseMesh was created from IdeaFirst `IDEA-007 Robot OS Release Ledger Autonomous
Compatibility Mesh (L9)`.

It is a local CLI MVP that treats a robot OS update like a regulated vehicle
software release. It consumes a JSON robot OS release, checks signature, version
monotonicity, rollback path, validation gate, and staged-rollout rules, builds an
append-ready content-hashed ledger entry, aggregates the controls into a single
verdict (`admit` / `staged` / `block`), and emits an auditor-readable Markdown
release ledger report with a named evidence trail.

## From Counterfactual to Beachhead

IDEA-007 sits on an `L9_Counterfactual` insight: if humanoid robots were regulated
as vehicles from the start, the software update pipeline would be more valuable
than the robot bodies. The forward reading is that the missing primitive is a
*release ledger* for robot OS updates, carrying the vehicle world's type-approval,
recall, signed-update, and staged-rollout discipline.

The full idea is a broad live compatibility mesh. Per its own risk mitigations
(R1: start with one narrow beachhead and publish adapter boundaries; R2: ship
evidence logs and audit exports as the first product surface), ReleaseMesh
implements a single deterministic release-admissibility node rather than the full
platform.

The lenses map onto exact evaluation, with the vehicle-regulation transplant as the
L11 core:

- `L11_DomainTransplant` → vehicle type-approval / recall / OTA rules onto robot OS.
- `L19_Aggregation` → aggregate independent release controls into one verdict.
- `L13_FrequencyShift` → every release re-runs the gate, building an append-only ledger.

## Implemented

- Python package under `src/releasemesh`.
- CLI commands: `sample`, `vet`, `report`.
- Typed domain models (robot OS release, release control, ledger entry).
- Deterministic validator with semantic-version parsing (no run-time `AI_` calls).
- Five-control release gate plus a SHA-256 content-hashed ledger entry.
- Verdict logic: `admit` / `staged` / `block` (most-severe-finding wins).
- Markdown release ledger report with evidence trail.
- Example release and report under `examples/`.
- Unit tests under `tests/` (19 tests).
- PGF artifacts under `.pgf/` (DESIGN, status, VERIFY).

## Verification

`passed` — see `.pgf/VERIFY-ReleaseMesh.md`.

- `python -m unittest discover -s tests -v` → 19 tests, OK
- `python -m releasemesh sample --output examples/release_sample.json`
- `python -m releasemesh vet --input examples/release_sample.json`
- `python -m releasemesh report --input examples/release_sample.json --output examples/release_report.md`

Control, ledger, and content-hash logic was checked across signature, version,
rollback, validation, rollout, severity aggregation, hash determinism, and
blocking-input cases.

## GitHub Preparation

- Repository target: `https://github.com/sadpig70/releasemesh`
- README top image added at `assets/releasemesh_infographic.svg`.
- GitHub Actions CI added at `.github/workflows/ci.yml`.
- MIT `LICENSE` added and package metadata aligned.

## MVP Scope Boundary

ReleaseMesh produces a release admissibility and rollout decision for one declared
release, not a homologation or certification, and it does not push software.

## Next Milestone

- Add a persistent append-only ledger store with hash-chained entries.
- Add fleet-state-aware rollout planning (current version distribution, contention).
- Add per-model release policies and signature-key registries.
- Add audit export formats (CSV / signed JSON) and a recall propagation view.
