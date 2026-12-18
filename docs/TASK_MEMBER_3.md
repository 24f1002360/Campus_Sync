# Member 3 — Restaurant and Operations | assigned work order

**Branch:** feat/restaurant-operations  
**Goal:** build restaurant-facing Streamlit dashboard demonstrating real shared batch coordination of the simulated orders created by Member 1 and Member 2.  
**Dependencies:** read [PROJECT_SPEC.md](PROJECT_SPEC.md), [TECHNICAL_CONTRACT.md](TECHNICAL_CONTRACT.md), [GITHUB_WORKFLOW.md](GITHUB_WORKFLOW.md) before coding. If using an AI coding assistant, provide all four files.

## 1. Start and boundaries

Clone after lead merges scaffold, use own branch and project requirements. You own the dashboard, filters, batch management interaction and operations workflow; Member 2 owns all state mutations, validation, pricing, SQL and actual batch grouping. Member 1 owns student experience. Do not create a separate dashboard app, separate database or manual batch assignment. Restaurant role is a demo selector in app.py, not real login. Implement layout with test-only fake records while M2 develops engine, then connect actual shared service.

## 2. Exact file ownership

| Create | Responsibility |
|---|---|
| campussync/operations/ui.py | `show_restaurant(service)`; restaurant selector, filter, dashboard layout, counts, order/batch navigation |
| campussync/operations/orders.py | Individual order cards/table, order status, prep/ready, individual dispatch, cancellation/history/uncollected action |
| campussync/operations/batches.py | Shared batch list/details, member order summaries, size, pickup point, preparation target, readiness and common dispatch |
| tests/test_operations.py | Tests of display/filter helpers and action rules using fake records; manual integration documented |

Package markers already exist. Do not modify core, student, app.py or requirements. Ask owner for fixes. No SQL in this module. No direct assignment to status fields.

## 3. Detailed workflow and feature acceptance

### A. Restaurant dashboard (R01)

- Load catalog. Select restaurant by restaurant_id; one restaurant's orders/batches only. Scope every service action to current restaurant (even if widget is stale). Use stable keys prefixed `ops_` and include IDs in row-specific buttons. Restaurant changes clear stale selected order/batch.
- Refresh with `service.list_restaurant_orders(restaurant_id=...)` and `service.list_restaurant_batches(restaurant_id=...)`. These reads reconcile matching. Use periodic polling while active (e.g. Streamlit fragment every 3 seconds) plus refresh button; do not trigger mutation except on explicit operator action.
- Show counts derived from returned rows: matching/no-match pending (read-only), confirmed, preparing, ready, dispatched, collected, cancelled/uncollected. No invented data. Display empty state when no orders. Filter current order rows by campus/pickup/status; group by exact IDs, not labels. Use catalog maps for display names.
- Show order ID, authorized restaurant order contents and quantities, campus, hostel, pickup, order status, batch ID if present, and target prep time when known. Demo student ID optional; do not expose real personal information. Do not show unrelated restaurant data.

### B. Shared batch dashboard (R02)

- Render BatchView only; don't recompute membership from a time algorithm or manually assign batch.
- Batch card/table: batch_id, batch_size, exact pickup/campus and hostel, status, illustrative prep target (target_ready_at), member order IDs and separate item/quantity lists.
- Join batch order_ids against the restaurant-scoped OrderViews; show missing/stale record gracefully, refresh if inconsistent between reads. For dissolved batches, show history with no current members; no actions.
- Use derived BatchStatus from service; compute display progress count by counting statuses, not writing state. Show total comparison only if necessary, sourced from service; pricing logic not yours.
- Suggested rendering entry points:
  ```python
  def show_orders(service, *, restaurant_id: str, orders: list[OrderView], catalog: Catalog) -> None: ...
  def show_batches(service, *, restaurant_id: str, batches: list[BatchView],
                   orders: list[OrderView], catalog: Catalog) -> None: ...
  ```

### C. Prep and readiness (R03)

Map legal buttons to service actions:
| Visible action | Eligibility (UI hint; service authoritative) | Service |
|---|---|---|
| Start preparing order | CONFIRMED | mark_order_preparing(order_id, restaurant_id as keywords) |
| Mark order ready | PREPARING | mark_order_ready(...) |
| Start preparing batch | CONFIRMED or PREPARING batch with a CONFIRMED member | mark_batch_preparing(batch_id, restaurant_id) |
| Mark batch ready | every member PREPARING or READY, at least one PREPARING | mark_batch_ready(...) |

- Batch prep can be initiated as a group; individual orders can reach readiness separately. If any member still CONFIRMED, don't show enabled batch-ready button.
- No prep actions during MATCHING/NO_MATCH or terminal state. No auto-readiness based on target timestamp.
- On action, catch DomainError, show user-safe message, then refresh data from service. Never simulate successful status by changing local dict. Service handles stale/concurrent operations transactionally.
- Show partial progress (e.g. 2/3 ready). Inform operator shared batch becomes non-cancellable after any preparation starts.

### D. Dispatch and collection (R04/R05)

- Individual READY with delivery_mode INDIVIDUAL: Dispatch via service.dispatch_order. Shared readiness: dispatch only batch when all its members READY, via service.dispatch_batch. Never dispatch a shared member individually. If incomplete show reason (not all ready). Batch dispatch changes all member statuses together.
- After dispatch, show campus pickup point and each member's collection status. Student confirms collection through Member 1 workspace. For dispatched order, restaurant may use explicit "Mark uncollected" after confirmation prompt: service.mark_uncollected(order_id=..., restaurant_id=...). No automatic no-show timer, no refund/payment. No uncollected action on READY/COLLECTED.
- Show completed batch when all members terminal; show mixed collected/uncollected during dispatch. Show cancelled and dissolved batch history (including cancellations that caused repricing/dissolution). Cancellation is initiated by student before prep only; restaurant views cancelled rows and cannot override.
- Keep statuses and credit indicators factual: simulated only. Restaurant does not grant credits or change fee estimates. Read-only for terminal states.
- Provide orderly, legible Streamlit UI with neutral operations surfaces and CampusSync orange accent. Not exact Swiggy restaurant UI.

## 4. Exact service calls

get_catalog, list_restaurant_orders, list_restaurant_batches, mark_order_preparing, mark_order_ready, mark_batch_preparing, mark_batch_ready, dispatch_order, dispatch_batch, mark_uncollected. Optional now/advance_matching if needed; reads already reconcile. All method signatures named keyword args exactly as shared contract. Do not call student mutations (cancel/continue/collect), change internals or bypass state rules.

## 5. Verification and delivery

| Check | Expected |
|---|---|
| Select Pizza Corner vs Bowl House | Only current restaurant's orders |
| Pending matching or no-match | Read-only; not prepared |
| Three separate orders matched | One batch, size 3, same exact pickup; independent items |
| Different pickup/restaurant | No shared batch across them |
| Cancel one before prep | Batch size/revised rows refresh; cancelled visible |
| Dissolve after cancellation | DISSOLVED history; no batch actions |
| Start preparing batch | All confirmed members preparing |
| Mark one ready, attempt dispatch | Disabled/rejected until all ready |
| Mark batch ready and dispatch | One operation, all members updated |
| READY individual | Individual dispatch permitted; shared member dispatch not permitted |
| Student collects one | Same order becomes collected in restaurant dashboard |
| Flag other uncollected | DISPATCHED → UNCOLLECTED, no credit grant |
| All terminal | Batch COMPLETED; no further action |
| Stale/forbidden action | DomainError and refresh, no inconsistent data |

Implement tests/test_operations.py to cover filter/display/action enablement logic and fixture shapes (pure helpers and/or Streamlit AppTest). Test-only fake service allowed; actual integration uses M2 service. Record T18 and T19 manual UI steps/screenshots in PR. Run:
```bash
python -m pytest tests/test_operations.py -q
streamlit run app.py
```
After M2 merge, open two browser tabs same local server. Student tab places orders; restaurant tab views them, acts on statuses; student tab confirms collection. Do not manually insert DB rows to make demo appear to work.

## 6. Suggested commits

1. feat(ops): implement restaurant selection and scoped dashboard
2. feat(ops): display campus pickup and batch details
3. feat(ops): wire preparation and readiness controls
4. feat(ops): wire dispatch and uncollected actions
5. feat(ops): show cancellation history and collection progress
6. test(ops): verify operation states filters and action gating

Submit PR to main once M2 backend is merged and integrated; screenshots/test output plus requirement R01–R05 acceptance. Raise cross-module changes as issues, wait for lead and Member 2 agreement before changing contract.
