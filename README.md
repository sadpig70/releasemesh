![ReleaseMesh infographic](assets/releasemesh_infographic.svg)

# ReleaseMesh

[![CI](https://github.com/sadpig70/releasemesh/actions/workflows/ci.yml/badge.svg)](https://github.com/sadpig70/releasemesh/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

ReleaseMesh treats a robot OS update the way the vehicle world treats a software
release — with type approval, recall handling, signed updates, and staged
rollout. For one robot OS release it answers:

> **May this release enter the ledger, and how should it roll out?**

It checks one release against five controls, builds an **append-ready,
content-hashed ledger entry**, and emits an auditable verdict: `admit`, `staged`,
or `block`.

## The Counterfactual

The source insight: *if humanoid robots were regulated as vehicles from the start,
the software update pipeline would be more valuable than the robot bodies.*
ReleaseMesh builds that missing primitive — a release ledger that makes every robot
OS update signed, versioned, reversible, validated, and staged.

## Quickstart

```powershell
python -m releasemesh sample --output examples/release_sample.json
python -m releasemesh vet --input examples/release_sample.json
python -m releasemesh report --input examples/release_sample.json --output examples/release_report.md
```

## Release Spec

```json
{
  "release_id": "rel-hx2-os-2026-06-06",
  "robot_model": "HX-2",
  "version": "4.2.0",
  "prev_version": "4.1.3",
  "change_class": "safety_relevant",
  "changes": ["Improve fall-recovery stability", "Update obstacle model to v7"],
  "signed": true,
  "signer": "vendor-ota-signing-key",
  "rollback_version": "4.1.3",
  "affected_fleet_size": 1200,
  "test_pass_rate": 0.97,
  "canary_completed": false,
  "released_at_utc": "2026-06-06T09:00:00+00:00"
}
```

## The Five Controls

| Control | `block` when… | `staged` when… |
|---|---|---|
| signature | release is not signed | — |
| version | version does not increase over prev | — |
| rollback | a safety/recall change has no rollback path | — |
| validation | a safety change's test pass rate < 0.95 | — |
| rollout | — | recall, or large fleet (>100) without canary |

The final verdict is the most severe finding (`block` > `staged` > `admit`). Each
result always includes an append-ready ledger entry whose `content_hash` is a
SHA-256 over the canonical change text. An unparseable version, an unknown change
class, or a bad rate is a blocking issue with a nonzero exit, never a stack trace.

### Change classes

`routine`, `safety_relevant`, `recall`

## MVP Scope

ReleaseMesh produces a **release admissibility and rollout decision for one
declared release, not a homologation or certification**, and it does not push
software. It decides whether a release may enter the ledger and how to stage it.

## Provenance

ReleaseMesh is the concrete beachhead of `IDEA-007` from the IdeaFirst pipeline
(Robot OS Release Ledger Autonomous Compatibility Mesh, origin layer
`L9_Counterfactual`). It is a sibling of
[RoboTrace](https://github.com/sadpig70/robotrace),
[InferMesh](https://github.com/sadpig70/infermesh),
[CertMesh](https://github.com/sadpig70/certmesh),
[SettleMesh](https://github.com/sadpig70/settlemesh), and
[SpendMesh](https://github.com/sadpig70/spendmesh).

## License

MIT — see [LICENSE](LICENSE).
