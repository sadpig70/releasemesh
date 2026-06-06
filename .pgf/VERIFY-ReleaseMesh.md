# VERIFY — ReleaseMesh

> 3-perspective cross-verification of the ReleaseMesh MVP against `DESIGN-ReleaseMesh.md`.
> Verdict: **passed**. Date: 2026-06-06.

## 1. Acceptance Criteria

From the DESIGN project-level criteria:

| Criterion | Result |
|---|---|
| `sample` / `vet` / `report` smoke chain succeeds | pass — all three exit 0 on the sample release |
| `unittest discover -s tests` passes | pass — 19 tests, `OK` |
| unsigned / version-regression / missing-rollback / failed-validation → `block` + nonzero exit | pass — `test_unsigned_blocks`, `test_version_regression_blocks`, `test_safety_change_without_rollback_blocks`, `test_safety_change_low_test_rate_blocks`, CLI `test_vet_unsigned_exits_one` |
| large-fleet non-recall without canary, or any recall → `staged` | pass — `test_large_fleet_without_canary_is_staged`, `test_recall_is_staged` |
| every result includes an append-ready, content-hashed ledger entry | pass — `test_entry_always_present_with_hash`, `test_entry_present_even_when_blocked` |
| report has verdict + controls + ledger entry + named evidence + disclaimer | pass — verified in `examples/release_report.md` |
| unparseable version / unknown change_class / bad rate → blocking issue, no stack trace | pass — `bad_version`, `unknown_change_class`, `no_changes` return block, no traceback |

From the `vet()` PPR acceptance_criteria:

| Criterion | Result |
|---|---|
| unsigned / version-regression / missing-rollback / failed-validation → 'block', exit 1 | pass |
| large-fleet non-recall without canary, or any recall → 'staged' | pass |
| signed routine within limits → 'admit' | pass — `test_small_signed_routine_admits`, `test_large_fleet_with_canary_admits` |
| result always includes an append-ready, content-hashed LedgerEntry | pass |
| unparseable version / unknown change_class / bad rate is a blocking issue, not a crash | pass |

## 2. Code Quality

- Deterministic core: no `AI_` call at run time; every control is exact comparison
  or set membership, and the ledger content hash is a real SHA-256 over canonical
  change text (PG rule honored, hash determinism proven by `test_content_hash_is_deterministic`).
- Verdict bias is conservative: aggregation takes the most severe control
  (`block` > `staged` > `admit`), proven by `test_block_dominates_staged`.
- The ledger entry is built independently of the verdict, so it is present even on
  `block` — the release attempt is always recorded.
- Frozen dataclasses, typed `from_dict` / `to_dict`, mirrors the RoboTrace /
  InferMesh / CertMesh / SettleMesh / SpendMesh package idiom.
- Validation never raises on bad domain data; only I/O errors surface as exit 2.

## 3. Architecture

DESIGN Gantree ↔ implementation:

| DESIGN node | Implementation |
|---|---|
| Models | `models.py` (release, control, ledger entry, evidence) |
| Validate | `validate.py` (+ `parse_version`) |
| Vet (signature/version/rollback/validation/rollout/ledger/decide/evidence) | `vet.py::vet` + `_*_check`, `_build_ledger_entry`, `_decide_verdict`, `content_hash` |
| Report | `vet.py::render_markdown` |
| Cli | `cli.py` (sample/vet/report) |
| Packaging | `pyproject.toml`, `.github/workflows/ci.yml`, `LICENSE`, `.gitignore` |

Structure matches the design; the three lenses (L11/L19/L13) are each realized as a
distinct, commented step in `vet()`.

## Verification Commands

```powershell
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m releasemesh sample --output examples/release_sample.json
PYTHONPATH=src python -m releasemesh vet --input examples/release_sample.json
PYTHONPATH=src python -m releasemesh report --input examples/release_sample.json --output examples/release_report.md
```
