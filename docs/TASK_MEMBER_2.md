# Member 2 — Smart Matching Engine and Shared Service | assigned work order

**Branch:** chore/core-contract (small initial scaffold), then feat/matching-engine  
**Goal:** implement the only authoritative backend, catalog, SQLite schema, matching, illustrative pricing, batch and order lifecycle used by both other members.  
**Dependencies:** [PROJECT_SPEC.md](PROJECT_SPEC.md), [TECHNICAL_CONTRACT.md](TECHNICAL_CONTRACT.md), [GITHUB_WORKFLOW.md](GITHUB_WORKFLOW.md). Use contract verbatim for fields, return types, status strings, prices and eligibility. If using an AI coding assistant, provide all four files.

## 1. Priority and handoff

Your public service is on the critical path. Before doing complex matching, publish the exact model aliases/TypedDicts, config constants and method signatures in a small contract scaffold PR (explicit NotImplementedError for unfinished methods). Share sample records and reference contract seed IDs. Confirm both UI members have synced that PR. Then build backend on your own feature branch. Do not invent an HTTP API; this is one Python service called by two Streamlit workspaces. No Streamlit UI in core.

## 2. Exact file ownership

| File to create | Contents |
|---|---|
| campussync/core/config.py | Shared constants and default clock convention; no UI |
| campussync/core/models.py | All TypedDicts, Literal aliases as section B |
| campussync/core/schema.sql | Exact tables, PK/FK/UNIQUE/CHECK/indexes |
| campussync/core/db.py | Path, connection factory, transaction handling, schema initialization |
| campussync/core/seed.py | Idempotently seed canonical catalog only |
| campussync/core/pricing.py | split_shared_fee, credit_for_fee |
| campussync/core/matching.py | Deterministic matching reconciliation, atomic batch creation/repricing/dissolution helpers; no UI |
| campussync/core/service.py | CampusSyncService, DomainError, validation, scope, placement, reads, transitions, idempotency, wallet credit |
| tests/test_core_pricing.py | Fee, integer allocation, invalid args |
| tests/test_core_matching.py | Timing/key/boundary/no-match/cancel/concurrency tests |
| tests/test_core_service.py | Catalog, placement, actor validation, lifecycle, credit, restart |

Lead already created package markers. Do not modify student/operations UI, app.py, requirements, or shared docs without approved change. You are responsible for all SQL/DB writes including operations actions; Member 3 owns their presentation and workflow UX, not separate state logic.

## 3. Implementation order and detailed tasks

### Phase 0: early contract PR (unblock team)

- Create config.py and models.py; use exact types and fields from contract, no alternate aliases.
- Define full method signatures in service.py and DomainError with code + safe message; unfinished methods explicitly raise NotImplementedError. Stub methods are not complete.
- Add schema/seed plan per contract. Submit small reviewable PR and notify others. After merge sync main and create feat/matching-engine.
- Do not change public interface midstream without lead approval.

### Phase 1: persistent catalog and DB

- Implement eight tables and indexes in schema.sql exactly as contract, choose CHECK constraints for allowed state values.
- Initialize once and idempotently using file resolved relative to db.py for schema SQL; create parent dir, enable FK/WAL/busy timeout, parameterized statements. One connection per operation. Use explicit BEGIN IMMEDIATE for write operations; matching and mutations share same transaction/connection rather than nested writes. Ensure rollback and close on exceptions. Read/modify under same consistent snapshot.
- Seed exactly canonical campuses/students/pickups/restaurants/menu. No pre-created orders; test data synthetic. Repeated initialize() not destructive.
- Catalog function returns plain dicts/list, no sqlite Rows. Test seed and reopen. DB path configurable for tests; never commit actual runtime DB.

### Phase 2: placement and status data

- Generate unique immutable order_id/batch_id; store request_id uniqueness per student and immutable normalized payload via persisted inputs/items.
- Validate actor, campus/pickup, menu ownership, nonempty positive integer quantities, delivery preference; normalize duplicate lines. Never trust client price or campus field. Snapshot menu name and unit price in order_items.
- Price is server-calculated food total. INDIVIDUAL -> CONFIRMED/INDIVIDUAL with 4000 allocated fee; SHARED -> MATCHING/UNDECIDED with persisted created_at/deadline, no allocated fee.
- Use injected fake clock for tests, default UTC epoch time. Expose now().
- Same request_id + same input returns existing current record; changed payload conflict, no duplicate. Reconcile before service calls as defined; expose scoped list/get methods. Convert/order-sort response exact fields. Validate actor and known ID.
- Use DomainError codes only; handle stale/invalid states clearly.

### Phase 3: matching engine (M01/M02/M03)

- Implement deterministic earliest-expired-anchor grouping. Key restaurant_id/campus_id/pickup_point_id; SHARED preference and MATCHING status only. Half-open window [anchor.created_at, deadline); inclusive lower boundary, exclusive upper boundary.
- If eligible group >=2, generate one batch, assign members atomically as independent CONFIRMED shared orders; confirmed_at anchored to expiry; target prep +900. If one, mark anchor NO_MATCH, require explicit fallback. Reconcile all overdue anchors using stored timestamps even after restart/late polling. No background worker; triggers from service reads/writes or explicit advance_matching().
- Never merge carts, use names as identifiers, match across pickups/campuses, join after cutoff, or reset deadline on Streamlit reruns.
- Concurrent advance/placement safely serialized with write txn; no repeated batch creation; design tests using separate service instances on same temp file and thread barrier where useful.

### Phase 4: illustrative pricing and batch changes (M04)

- Implement split_shared_fee and credit_for_fee per section D: total 6000 paise, minimum 2, sorted deterministic remainder; baseline 4000. No float. Test n=2,3,7 and invalid/duplicate IDs.
- On shared match store allocated fee, pending credit; not a second discount. On cancellation before prep remove order, recalculate remaining if >=2, dissolve and revert singleton to NO_MATCH if 1; preserve historical row for dissolved batch. No cancel after any member prep started. No real refund/payment/wallet.
- continue_individually only NO_MATCH; set fee and prep estimate, no credit.
- Ensure batch_count derived from active/historical membership as specified, not stale stored duplicate.

### Phase 5: restaurant/collection lifecycle

- Implement the exact operations service methods from contract. Scope every action to restaurant ID; enforce transitions transactionally and validate all members before batch updates. Shared dispatch only via all-ready batch action. No direct individual dispatch of shared member.
- Support batch-level prep/ready and per-order prep/ready, derived status computation, pending matching/no-match read-only rows. Return BatchViews/order snapshots.
- confirm_collection verifies student and DISPATCHED, confirms pending shared credit exactly once; mark_uncollected verifies restaurant and DISPATCHED, sets no credit/VOID only when shared pending. Individual uncollected remains NOT_ELIGIBLE. Terminal states cannot progress further.
- Repeat exact target action idempotently, reject stale advanced state per contract. Do not add background GPS, notifications or live external dispatch.

## 4. Core acceptance/test cases

Implement T01–T16 and T20 from contract; lead runs T19 too. Include:
- same key A/B/C within window; no early match; expiry and half-open cutoff; late polling; 2+ groups across keys; cancellation before/after cutoff.
- different restaurant/pickup/campus never match, individual never matches.
- single no-match + both actions; 3→2 fee update, 2→1 dissolve, cancellation lock after prep starts.
- invalid actor/input/menu/campus, duplicate request retries with changed payload, concurrent poll uniqueness.
- invalid transitions/partial batch readiness atomicity; shared dispatch rejects per-order, dispatch only when ready.
- collected credit idempotent; uncollected no credit; mixed terminal batch COMPLETED.
- DB persistence/idempotent seeds; fee sum and sorted remainder. Inject clock, no sleep for five minutes. Test SQLite temporary path via tmp_path.
- Validate main test matrix with actual service across independent connections; no fake backend in production.

Example deterministic test setup:
```python
t = [1800000000]
service = CampusSyncService(db_path=tmp_path / "test.db", clock=lambda: t[0])
service.initialize()
# Place A at t[0], then B/C by incrementing t[0].
# Set t[0] = start + 300; service.advance_matching(); assert snapshots.
```

Run:
```bash
python -m pytest tests/test_core_pricing.py tests/test_core_matching.py tests/test_core_service.py -q
```
Share output with lead/Members 1 and 3. Provide tested examples of OrderView and BatchView and a short quick-start using public calls; never expose DB connection in UI.

## 5. Suggested commits

1. feat(core): publish model signatures and constants (contract PR)
2. feat(core): initialize schema and canonical catalog
3. feat(core): implement scoped placement and idempotency
4. feat(core): implement five-minute matching reconciliation
5. feat(core): calculate allocations and cancellation repricing
6. feat(core): implement batch readiness dispatch and collection
7. test(core): verify race conditions timing and lifecycle

Engine PR must merge before live student/ops wiring PRs. Mark M01–M04 complete only when tests pass and teammate integration succeeds. If actual MCP implementation is proposed, stop and seek approved scope change; baseline must work offline and must never fabricate API access.
