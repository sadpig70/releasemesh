# DESIGN — ReleaseMesh

> Source idea: `IDEA-007` — Robot OS Release Ledger Autonomous Compatibility Mesh (L9)
> Origin layer: `L9_Counterfactual`. Round chain: `SDX v1.0-union -> TCX-20260602-001 -> IDX-20260602-002 -> CIX-20260602-003 -> EVX-20260605-001`.
> Built: 2026-06-06. Owner: 정욱님.

## 0. The Counterfactual and the Beachhead

IDEA-007 sits on an `L9_Counterfactual` insight: **if humanoid robots were
regulated as vehicles from the start, the software update pipeline would be more
valuable than the robot bodies.** Read forward, the missing primitive is a
*release ledger* for robot OS updates — the vehicle world's type-approval, recall,
signed-update, and staged-rollout discipline, transplanted onto robot software.

The full idea is a broad live compatibility mesh. Following the same risk
mitigations as its siblings (R1: start with one narrow beachhead and publish
adapter boundaries; R2: ship evidence logs and audit exports as the first product
surface), ReleaseMesh is a single deterministic adapter node:

**Given one robot OS release, decide whether it is admissible to the release
ledger and how it may roll out** — by checking signature, version monotonicity,
rollback path, validation gate, and staged-rollout rules, then emitting an
append-ready ledger entry and an auditable verdict.

The lenses map onto deterministic evaluation; the vehicle-regulation transplant is
the L11 core:

- `L11_DomainTransplant` → vehicle type-approval / recall / OTA rules onto robot OS.
- `L19_Aggregation` → aggregate independent release controls into one verdict.
- `L13_FrequencyShift` → every release re-runs the same admissibility gate, building
  an append-only ledger over time.

Scope discipline (mirrors the sibling MVPs): ReleaseMesh produces a **release
admissibility and rollout decision for one declared release, not a homologation,
certification, or an actual deployment action**. It decides whether a release may
enter the ledger and how to stage it; it does not push software.

## 1. Gantree

```text
ReleaseMesh // robot OS release ledger + rollout gate CLI (in-progress) @v:0.1
    Models // typed domain objects (designing)
        RobotOsRelease // version, change class, signing, rollback, fleet, tests (designing)
        ReleaseControl // severity-coded control outcome (designing)
        LedgerEntry // append-ready, content-hashed ledger record (designing)
        Verdict // admit | staged | block (designing)
    Validate // release spec validation (designing) @dep:Models
        # input: release: RobotOsRelease
        # process: versions parseable, change_class known, rates/sizes sane
        # output: list[ValidationIssue]
    Vet // the release admissibility gate (designing) @dep:Models,Validate
        SignatureCheck // unsigned release -> block (designing)
        VersionCheck // version must increase over prev (designing)
        RollbackCheck // safety/recall change needs a rollback path (designing)
        ValidationGate // safety change needs test pass rate >= required (designing)
        RolloutCheck // large fleet / recall -> staged rollout (designing)
        LedgerEntry // build content-hashed append-ready record (designing)
        DecideVerdict // aggregate controls -> verdict (designing)
        Evidence // emit per-control decision trail (designing)
    Report // markdown release ledger report (designing) @dep:Vet
    Cli // sample / vet / report subcommands (designing) @dep:Vet,Report
    Packaging // pyproject + CI + docs (designing) @dep:Cli
    Verify // tests + cross-verification (needs-verify) @dep:Cli,Packaging
```

## 2. PPR — Core Logic

```python
ChangeClass = Literal["routine", "safety_relevant", "recall"]

@dataclass(frozen=True)
class RobotOsRelease:
    release_id: str
    robot_model: str
    version: str               # semantic "major.minor.patch"
    prev_version: str
    change_class: ChangeClass
    changes: list[str]
    signed: bool
    signer: str
    rollback_version: str      # "" = none
    affected_fleet_size: int
    test_pass_rate: float      # 0..1
    canary_completed: bool
    released_at_utc: str

REQUIRED_TEST_PASS_RATE = 0.95   # for safety_relevant changes
CANARY_FLEET_THRESHOLD   = 100   # above this, large rollouts must stage

def vet(release: RobotOsRelease) -> ReleaseResult:
    """Robot OS release admissibility + rollout gate. Deterministic; no AI_ call."""
    # acceptance_criteria:
    #   - unsigned / version-regression / missing-rollback / failed-validation -> 'block', exit 1
    #   - large-fleet non-recall without canary, or any recall -> 'staged'
    #   - signed routine within limits -> 'admit'
    #   - result always includes an append-ready, content-hashed LedgerEntry
    #   - unparseable version / unknown change_class / bad rate is a blocking issue, not a crash
    issues = validate(release)
    controls  = signature_check(release)   # not signed -> block
    controls += version_check(release)     # version <= prev -> block
    controls += rollback_check(release)    # safety/recall w/o rollback -> block
    controls += validation_gate(release)   # safety & pass_rate < required -> block
    controls += rollout_check(release)     # big fleet / recall -> staged
    entry = build_ledger_entry(release, content_hash(release.changes))   # L13: append-only
    verdict = decide_verdict(controls, issues)   # block > staged > admit
    return ReleaseResult(verdict, controls, entry, evidence, issues)
```

Determinism rule (PG): every control is exact comparison or set membership, and
the ledger content hash is a real SHA-256 over canonical change text — **real
code, never `AI_`**. The decision and the ledger record are reproducible and
auditable.

## 3. CLI Surface (mirrors RoboTrace / InferMesh / CertMesh / SettleMesh / SpendMesh)

```text
releasemesh sample --output <json>               # write a sample robot OS release
releasemesh vet    --input <json>                # run the gate, print verdict + ledger entry JSON; exit 1 if block
releasemesh report --input <json> --output <md>  # write markdown release ledger report
```

## 4. Acceptance Criteria (project level)

- `python -m releasemesh sample|vet|report` smoke chain succeeds.
- `python -m unittest discover -s tests` passes on 3.10–3.12.
- An unsigned release, a version regression, a missing rollback path on a safety
  change, or a failed validation gate yields `block` and a nonzero exit.
- A large-fleet non-recall rollout without canary, or any recall, yields `staged`.
- Every result includes an append-ready, content-hashed ledger entry.
- Report contains: verdict, per-control findings, the ledger entry, and a named
  evidence trail with an explicit "admissibility decision, not deployment" disclaimer.
- Unparseable version / unknown change_class / bad rate is a blocking issue, never a stack trace.
```

