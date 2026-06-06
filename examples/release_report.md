# ReleaseMesh Release Ledger Report — rel-hx2-os-2026-06-06

- Robot model: HX-2
- **Verdict: STAGED**

## Release Controls

- **[staged] rollout** — fleet 1200 exceeds canary threshold 100; staged rollout required

## Ledger Entry (append-ready)

| Field | Value |
|---|---|
| release_id | rel-hx2-os-2026-06-06 |
| version | 4.1.3 → 4.2.0 |
| change_class | safety_relevant |
| signed | True (vendor-ota-signing-key) |
| rollback_version | 4.1.3 |
| affected_fleet_size | 1200 |
| content_hash | sha256:54fd2a5fe8406bebe90eff80dbe770f7fec5f9d66c7945864281549e6d25f683 |
| released_at_utc | 2026-06-06T09:00:00+00:00 |
| verdict | staged |

## Evidence Trail

| Control | Detail | Source |
|---|---|---|
| signature | signed=True signer='vendor-ota-signing-key' | release signature |
| version | 4.1.3 -> 4.2.0 | semantic version order |
| rollback | change_class=safety_relevant rollback='4.1.3' | rollback policy |
| validation | test_pass_rate 0.97 vs required 0.95 | validation gate |
| rollout | fleet 1200 (threshold 100), canary_completed=False, class=safety_relevant | staged rollout policy |

---

> Release admissibility decision only. ReleaseMesh decides whether a robot OS release may enter the ledger and how to stage its rollout; it is not a homologation or certification and it does not push software.
