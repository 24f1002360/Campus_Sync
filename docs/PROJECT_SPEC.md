# CampusSync v1.0 — frozen product specification and repository blueprint

**Baseline date:** 18 December 2026  
**Audience:** all team members; read before coding.  
**Rule:** no feature additions/removals or business-rule changes without discussion and approval. This document preserves the agreed prototype. The technical contract fixes implementation conventions where the prior discussion did not specify them (stack, status names, exact edge-case behavior and test values); review these together at kickoff. Once accepted, do not alter them silently.

## 1. Objective and non-goals

Coordinate compatible, independent campus food orders for the same restaurant and pickup point, showing an illustrative individual/shared delivery comparison and proposed wallet credit. The restaurant gets operational visibility, not merged student carts.

One application, one SQLite database, one source of truth. Students and restaurant operators use two role workspaces of the same app. Three development modules do not mean three apps.

**Not v1.0:** discounts beyond the illustrated fee difference, real payment/order/refund/credit, actual delivery dispatch, GPS, chat, authentication/OTP, driver app, multi-restaurant batches, campus-wide grouping across pickup points, AI recommendations, live Swiggy API claims, separate microservices or production-grade hosting. Swiggy MCP is a possible authorized integration only where supported; the required demo is local and simulated. No team member should assume real external access.

## 2. Functional freeze

| ID | Frozen requirement | Primary owner |
|---|---|---|
| S01 | Demo student welcome, campus/hostel/pickup selection | 1 |
| S02 | Sample restaurant discovery, menu, quantities and independent cart | 1 |
| S03 | Simulated checkout and individual/shared preference | 1 + 2 |
| S04 | Five-minute countdown for shared matching | 1 + 2 |
| S05 | Match results, no-match fallback, fee comparison | 1 + 2 |
| S06 | Proposed wallet credit confirmation, tracking and collection | 1 + 2 |
| M01 | Start matching after simulated placement when shared preference selected | 2 |
| M02 | Exact same restaurant, campus and pickup ID, compatible time window | 2 |
| M03 | Batch compatible independent orders; no match and cancellation | 2 |
| M04 | Illustrative fee allocation and wallet credit; recalculate when batch changes | 2 |
| R01 | Restaurant order dashboard by restaurant, campus and pickup | 3 |
| R02 | Batch membership, size and illustrative prep-time target | 3 + 2 |
| R03 | Individual/batch preparation and readiness | 3 + 2 |
| R04 | Dispatch and shared pickup status | 3 + 2 |
| R05 | Cancelled/uncollected visibility and uncollected action | 3 + 2 |

### Agreed behavior and implementation conventions

- Shared is opt-in at checkout. Individual bypasses matching and never joins a batch.
- Window: five minutes from order placement; no artificial shorter timer in normal mode. Matching key: restaurant ID + campus ID + exact pickup-point ID. Never use student names, hostel text or restaurant text to match.
- Minimum shared batch size is 2. Process earliest expiring order first; at expiry group compatible active orders placed during its half-open five-minute window. Later orders may get a result sooner than their own deadline. Any orders after the cutoff remain in their own windows. See contract for deterministic details.
- No match: show Continue individually or Cancel. Do not auto-confirm individual.
- Independent orders keep separate line items, order identifiers, status and credit. Batch has a common destination and dispatch.
- ₹40 individual fee; demo shared group cost ₹60, split across confirmed batch members (three → ₹20 each). Demo assumptions only. Credit is a single equivalent saving, not both a discount and another credit. Display expected credit on matching and simulate confirmation upon collection.
- Before preparation starts, cancellation can adjust a batch's membership and fees; singleton becomes NO_MATCH and needs explicit fallback. After prep starts, batch membership is fixed and cancel is unavailable in this prototype. No real refunds.
- Restaurant sets preparation status. Prep target: illustrative 15 minutes from confirmation (not a guaranteed ETA). Individual readiness and batch readiness supported; dispatch a shared batch only when all active orders are ready.
- Collection status reflects student confirmation or restaurant uncollected flag; an uncollected order does not receive confirmed credit. No automatic no-show timer or real payment.
- Demo identities and simulated status events only. UI must clearly label estimates, proposed credit and simulated fulfillment.

If these conventions alter your intended product behavior, raise a change request **before development**. They are specified to prevent divergent implementations, not to expand the feature list.

## 3. Final repository tree and ownership

Use this exact tree. Label key: **L** = team lead/initial baseline, **1/2/3** = individual owner, **G** = generated locally (not committed). The lead may be one of the 3 members; L is not a fourth developer.

```text
CampusSync/
├── README.md                         [L, provided]
├── requirements.txt                  [L, provided]
├── .gitignore                        [L, provided]
├── app.py                            [L, provided entry scaffold]
├── docs/
│   ├── PROJECT_SPEC.md                [L, provided]
│   ├── TECHNICAL_CONTRACT.md          [L, provided]
│   ├── GITHUB_WORKFLOW.md             [L, provided]
│   ├── TASK_MEMBER_1.md               [L, provided]
│   ├── TASK_MEMBER_2.md               [L, provided]
│   └── TASK_MEMBER_3.md               [L, provided]
├── campussync/
│   ├── __init__.py                    [L, provided]
│   ├── core/
│   │   ├── __init__.py                [L, provided]
│   │   ├── config.py                  [2]
│   │   ├── models.py                  [2]
│   │   ├── schema.sql                 [2]
│   │   ├── db.py                      [2]
│   │   ├── seed.py                    [2]
│   │   ├── pricing.py                 [2]
│   │   ├── matching.py                [2]
│   │   └── service.py                 [2]
│   ├── student/
│   │   ├── __init__.py                [L, provided]
│   │   ├── ui.py                      [1]
│   │   ├── cart.py                    [1]
│   │   └── tracking.py                [1]
│   └── operations/
│       ├── __init__.py                [L, provided]
│       ├── ui.py                      [3]
│       ├── batches.py                 [3]
│       └── orders.py                  [3]
├── data/
│   ├── .gitkeep                      [L, provided]
│   └── campussync.db                 [G]
└── tests/
    ├── __init__.py                   [L, provided]
    ├── test_core_pricing.py           [2]
    ├── test_core_matching.py          [2]
    ├── test_core_service.py           [2]
    ├── test_student.py                [1]
    ├── test_operations.py             [3]
    └── test_end_to_end.py             [L, with members]
```

### Who creates what?

The lead copies the starter pack's contents into the repo root, commits the **provided** files and directories only, shares the repo, and approves the common baseline. If creating manually, add the listed package `__init__.py` files and `data/.gitkeep` because Git doesn't track empty directories. Do not create empty implementation files for all teammates. Each teammate creates their assigned Python/SQL/test files on their own branch. The lead creates the end-to-end test during integration. Member 2 implements/initializes the database through code; nobody creates or commits a database by hand.

### File boundaries

- Member 1 edits only `campussync/student/` implementation files and `tests/test_student.py`.
- Member 2 edits only `campussync/core/` implementation files and `tests/test_core_*.py`. Owns **all database writes, reads and lifecycle validation**.
- Member 3 edits only `campussync/operations/` implementation files and `tests/test_operations.py`. Does not write SQL.
- Lead owns root files, baseline docs, package markers and integration tests. Request shared edits via PR/comment; do not edit another member's files without agreement.
- No `app.py` duplication, `pages/` parallel app, alternate service, custom DB or conflicting dependencies.

## 4. Definition of done

- All S/M/R requirements above demonstrated with synthetic data.
- All service signatures and result shapes match contract; no duplicate status enums, fee rules or timer logic.
- Same DB and order/batch IDs visible in two browser sessions.
- Student cannot select another student's order through the service; restaurant actions scoped to the chosen restaurant (demo scoping, not real auth).
- Positive, negative and edge cases listed in contract pass tests, including concurrency/idempotency and boundary times.
- All commits pushed through reviewed feature branches, no private data/secrets/DB in Git.
- README accurately states implemented status, demo setup and limitations. Lead updates status only after verifying features.

## 5. Change control

Freeze is not a ban on bug fixes; a bug fix that restores this contract can proceed via PR. For a new feature, removal, API/model change, status transition, fee formula, integration, or dependency/architecture change:
1. Open GitHub issue `[CHANGE REQUEST] <title>`: current rule, proposed rule, rationale, affected modules/files, risks, demo/test changes.
2. Lead discusses with all three members (especially affected owners) and explicitly approves or rejects in the issue. No implementation until approved.
3. Core/lead updates this document + technical contract and any related task guide in a dedicated PR; notify all affected members.
4. Merge updated baseline, sync branches, implement. Record new spec revision/date in PR and README. No silent changes.

**Documentation precedence:** this product spec defines scope; TECHNICAL_CONTRACT defines exact interfaces/edge cases; task guides implement them. If a conflict is found, ask the lead rather than guessing.
