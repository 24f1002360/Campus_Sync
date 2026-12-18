# CampusSync v1.0 — shared technical contract

This contract is the single source of truth for cross-module imports, field names, data types, matching, pricing and state transitions. Member 2 implements it; Members 1 and 3 call it. The starter does not yet contain these implementations. All examples below are specification snippets, not promises of a working backend.

## A. Runtime and imports

- Python 3.11; Streamlit >=1.37,<2; pytest >=8,<9; sqlite3 and other Python standard-library modules.
- One entry point: `streamlit run app.py`; lead's scaffold selects Student or Restaurant.
- From root, use absolute imports `from campussync.core.service import CampusSyncService, DomainError` and `from campussync.core.models import ...`. Do not modify sys.path.
- UI entry points: `campussync.student.ui.show_student(service: CampusSyncService) -> None` and `campussync.operations.ui.show_restaurant(service: CampusSyncService) -> None`.
- All money integer INR paise, formatted to two decimal rupees at presentation boundary. All times UTC Unix integer seconds; UI displays local IST or relative seconds. All IDs strings; never concatenate or derive IDs in the UI.
- Constructors do not perform business mutations; call `initialize()` once per app run (idempotent).
- SQLite default path is root-relative `data/campussync.db`; app passes absolute Path. One shared database per **running app deployment**, not synchronized across developers' laptops. Each test uses its own temporary DB.
- UI uses session_state for selected demo identity, cart and UI navigation only. It must retrieve persisted order/batch information through the service.

## B. Public model types (core/models.py)

Implement these as TypedDict records, using Literal aliases for exact values. Every returned key is present even if its value is None. Lists below contain plain dicts, never SQLite Row objects or JSON strings. Optional values use None, not sentinel strings.

```python
DeliveryPreference = Literal["INDIVIDUAL", "SHARED"]
DeliveryMode = Literal["UNDECIDED", "INDIVIDUAL", "SHARED"]
OrderStatus = Literal["MATCHING", "NO_MATCH", "CONFIRMED", "PREPARING",
                      "READY", "DISPATCHED", "COLLECTED", "CANCELLED", "UNCOLLECTED"]
BatchStatus = Literal["CONFIRMED", "PREPARING", "READY", "DISPATCHED",
                      "COMPLETED", "DISSOLVED"]
WalletStatus = Literal["NOT_ELIGIBLE", "PENDING", "CONFIRMED", "VOID"]
```

### Catalog response

| Model | Keys and types |
|---|---|
| Campus | campus_id:str, name:str |
| Student | student_id:str, name:str, campus_id:str |
| PickupPoint | pickup_point_id:str, campus_id:str, hostel:str, name:str |
| Restaurant | restaurant_id:str, name:str |
| MenuItem | menu_item_id:str, restaurant_id:str, name:str, price_paise:int |
| Catalog | campuses:list[Campus], students:list[Student], pickup_points:list[PickupPoint], restaurants:list[Restaurant], menu_items:list[MenuItem] |
| CartLine (input) | menu_item_id:str, quantity:int |
| OrderItem (snapshot) | menu_item_id:str, name:str, quantity:int, unit_price_paise:int, line_total_paise:int |

### OrderView

| Field | Type and meaning |
|---|---|
| order_id | str; server-generated |
| student_id, restaurant_id, campus_id, pickup_point_id | str; canonical IDs |
| items | list[OrderItem]; immutable order snapshot |
| status | OrderStatus |
| delivery_preference | DeliveryPreference; original checkout choice |
| delivery_mode | DeliveryMode; actual assigned option |
| batch_id | str or None; active or historical batch reference (clear only on cancellation before prep/dissolution) |
| created_at, updated_at | int |
| matching_deadline_at | int or None; set for shared at placement and retained for history |
| confirmed_at | int or None; set when individual/matched confirmed; clear if batch dissolves |
| target_ready_at | int or None; confirmed_at + 900 seconds, clear if dissolved |
| food_total_paise | int; line totals sum |
| individual_fee_paise | int; 4000 |
| allocated_fee_paise | int or None; actual chosen estimate; None if undecided or cancelled |
| potential_credit_paise | int; fee difference when SHARED, otherwise 0; 0 after cancellation/uncollected |
| wallet_status | WalletStatus |
| confirmed_credit_paise | int; 0 unless COLLECTED with shared credit |
| batch_size | int; active membership count if shared batch, else 0 |

Example at matching, assuming generated IDs and the canonical demo seed (times illustrative):
```python
{
 "order_id":"ORD-demo-A", "student_id":"STU001", "restaurant_id":"REST001",
 "campus_id":"CAMPUS001", "pickup_point_id":"PICK001",
 "items":[{"menu_item_id":"MENU001","name":"Margherita Pizza",
           "quantity":1,"unit_price_paise":19900,"line_total_paise":19900}],
 "status":"CONFIRMED", "delivery_preference":"SHARED", "delivery_mode":"SHARED",
 "batch_id":"BATCH-demo-1", "created_at":1800000000,"updated_at":1800000300,
 "matching_deadline_at":1800000300,"confirmed_at":1800000300,
 "target_ready_at":1800001200,"food_total_paise":19900,
 "individual_fee_paise":4000,"allocated_fee_paise":2000,
 "potential_credit_paise":2000,"wallet_status":"PENDING",
 "confirmed_credit_paise":0,"batch_size":3
}
```

### BatchView

| Field | Type and meaning |
|---|---|
| batch_id, restaurant_id, campus_id, pickup_point_id | str |
| status | BatchStatus (derived, section E) |
| order_ids | list[str]; current batch members sorted by order_id; excludes pre-prep cancellations; includes collected/uncollected members for history |
| batch_size | int; len(order_ids) |
| created_at, target_ready_at | int; confirmation time and +900s |
| total_shared_fee_paise | int; 6000 for an active shared batch; 0 if dissolved |

Restaurant names, campus names, hostel labels and pickup labels are resolved using catalog ID maps. Students must never see other students' items or names on matching results: OrderView exposes only their own data and batch_size, not the other orders.

## C. Public service interface (core/service.py)

Exact signatures. Member 2 owns the only service implementation. UI never calls private DB/matching/pricing functions; use returned records. All mutating methods return fresh persisted data. All methods take keyword arguments as shown where practical; use exact names.

```python
class DomainError(Exception):
    code: str
    # str(error) is a user-safe explanatory message.

class CampusSyncService:
    def __init__(self, db_path: str | Path, *,
                 clock: Callable[[], int] | None = None) -> None: ...
    def initialize(self) -> None: ...
    def now(self) -> int: ...
    def get_catalog(self) -> Catalog: ...

    def place_order(self, *, student_id: str, restaurant_id: str,
                    pickup_point_id: str, items: list[CartLine],
                    delivery_preference: DeliveryPreference,
                    request_id: str) -> OrderView: ...
    def advance_matching(self) -> None: ...
    def get_order(self, *, order_id: str, student_id: str) -> OrderView: ...
    def list_student_orders(self, *, student_id: str) -> list[OrderView]: ...
    def continue_individually(self, *, order_id: str, student_id: str) -> OrderView: ...
    def cancel_order(self, *, order_id: str, student_id: str) -> OrderView: ...
    def confirm_collection(self, *, order_id: str, student_id: str) -> OrderView: ...

    def list_restaurant_orders(self, *, restaurant_id: str) -> list[OrderView]: ...
    def list_restaurant_batches(self, *, restaurant_id: str) -> list[BatchView]: ...
    def mark_order_preparing(self, *, order_id: str, restaurant_id: str) -> OrderView: ...
    def mark_order_ready(self, *, order_id: str, restaurant_id: str) -> OrderView: ...
    def mark_batch_preparing(self, *, batch_id: str, restaurant_id: str) -> BatchView: ...
    def mark_batch_ready(self, *, batch_id: str, restaurant_id: str) -> BatchView: ...
    def dispatch_order(self, *, order_id: str, restaurant_id: str) -> OrderView: ...
    def dispatch_batch(self, *, batch_id: str, restaurant_id: str) -> BatchView: ...
    def mark_uncollected(self, *, order_id: str, restaurant_id: str) -> OrderView: ...
```

### Service rules

- Default clock `int(time.time())` using UTC epoch seconds; injected clock for tests only. UI displays max(0, deadline - service.now()). No decrement counter or sleep loops.
- On every order/batch read and mutation other than initialization/catalog/now, run matching reconciliation first. Process all overdue windows at stored deadlines using persisted order timestamps, not the delayed poll time. Public `advance_matching()` also supports explicit polling. No background worker needed: reconciliation occurs when a workspace polls or interacts. When nobody uses app, matching commits only on the next request; cutoff semantics still hold. One-second student tracking fragment and periodic restaurant refresh call read methods.
- Before every mutation, validate input and actor ownership (demo student/restaurant ID), then validate current state inside transaction. No trusting widget disabling as validation. Restaurant lists may show MATCHING/NO_MATCH rows as read-only; they cannot prepare them. Sort lists newest-first by created_at, order_id/batch_id tie-break.
- `place_order`: student campus determined by catalog; pickup must belong to it; items must belong to restaurant; positive int quantity (reject bool, zero, negative, fractional); nonempty items; combine duplicate menu IDs; snapshot menu prices/names; do not accept caller-supplied price/campus ID. request_id is a UUID-like opaque string generated once per checkout submission. Uniqueness (student_id, request_id): retry same normalized payload → return existing order, changed payload → CONFLICT; never duplicate an order on rerun. Compare original immutable payload, not resulting status.
- Error codes: `NOT_FOUND` (unknown ID), `FORBIDDEN` (actor mismatch), `INVALID_INPUT` (invalid menu/quantity/pickup etc.), `INVALID_STATE` (not a permitted transition), `CONFLICT` (changed request for an existing idempotency key). Raise DomainError, no raw SQL error to UI.
- Repeating an action at its exact target status returns current record without new credit, fee or status side-effects. If state has advanced beyond target, reject stale action with INVALID_STATE. Batch operations are all-or-nothing, with members already in requested target allowed (see E).
- `continue_individually` only NO_MATCH → CONFIRMED/INDIVIDUAL (repeat allowed for CONFIRMED individual with original SHARED preference). No automatic switching out of confirmed shared batches except cancellation or batch dissolution.
- Demo scoping is not authentication. UI picks demo person/restaurant; no real names, passwords or credentials. Do not expose other students' full records through student UI.

## D. Matching and financial contract

### Match rules

Key = (restaurant_id, campus_id, pickup_point_id). Only SHARED preference + MATCHING status. At placement set created_at = now(), matching_deadline_at = created_at+300, mode UNDECIDED. Individual placed directly CONFIRMED with allocated fee 4000, timestamps set to now.

Algorithm, serialized in one write transaction:
1. Find earliest unresolved, expired MATCHING anchor where deadline <= current now; order by created_at then order_id.
2. Let closing time be anchor.matching_deadline_at. Select all matching orders having anchor key with created_at >= anchor.created_at and created_at < closing time. Include anchor; all candidates must still be MATCHING. Sort candidate order IDs. No cancellations, individual orders, different destination or late orders.
3. If count >=2, create exactly one batch with a generated ID, created_at = actual closing time (historical if polled late), target_ready_at = closing time+900. Update all members to CONFIRMED, mode SHARED, batch_id, confirmed_at and target_ready_at; compute fees and pending credits. updated_at = current processing time.
4. If count ==1, set anchor NO_MATCH/UNDECIDED, no allocated fee/credit, no batch. No other order is modified.
5. Repeat until no expired matching orders. Orders starting at exactly closing time are excluded and retain their own windows. No late join to an existing batch. Rerun or concurrently poll safely; status changes prevent duplicates.

A student whose shared order joined an earlier anchor may finish ahead of their own five-minute deadline. Countdown is a maximum waiting window, not guarantee of exact wait.

Cancel rules:
- MATCHING, NO_MATCH or CONFIRMED individual: cancel directly.
- Confirmed shared batch before any member began preparation: remove cancelling order, status CANCELLED, mode stays historical SHARED, clear batch_id/allocated_fee, set credit 0 and wallet VOID if pending. If >=2 remain, split fee again and update pending credits; if exactly 1 remains, dissolve batch, clear its batch_id, confirmed_at, target_ready_at and set NO_MATCH/UNDECIDED, fee None, credit 0, wallet NOT_ELIGIBLE. Dissolved batch keeps own record and zero current members.
- Cancellation forbidden once any batch member entered PREPARING or later, or individual order is PREPARING or later. No refund simulation. Repeated cancellation returns same result.
- Cancel processed only after overdue matching is reconciled; cancellation at the exact cutoff may therefore be a pre-prep batch cancellation rather than a MATCHING cancellation.

### Fee rules (config.py, pricing.py)

Constants: MATCHING_WINDOW_SECONDS=300, PREPARATION_TARGET_SECONDS=900, INDIVIDUAL_FEE_PAISE=4000, SHARED_BATCH_FEE_PAISE=6000, MIN_BATCH_SIZE=2.

- `split_shared_fee(order_ids: list[str]) -> dict[str,int]`: require unique IDs, count >=2; sorted IDs, base=6000//n, remainder=6000%n, first remainder IDs get +1 paise. Sum exactly 6000. No floats or rounding leak.
- `credit_for_fee(allocated_fee_paise: int) -> int`: max(0, 4000 - allocated_fee_paise). Validate nonnegative fee. For n=2 each 3000, credit 1000; n=3 each 2000, credit 2000; n=7 remainder distributed deterministically.
- Show separate food total + baseline delivery estimate + estimated shared allocation + equivalent potential credit. If showing hypothetical effective total, food total + allocated fee = (food total + individual fee) - credit. Never subtract credit again from allocated fee.
- No real payment. Wallet status NOT_ELIGIBLE while matching/no-match/individual; PENDING after shared batch confirmation; CONFIRMED on collection for shared; VOID when a matched order is cancelled or marked uncollected; an individual remains NOT_ELIGIBLE. Confirm exactly once; confirmed_credit_paise = potential_credit_paise on shared collection. Uncollected/cancelled has no confirmed credit; potential credit zero. Historical allocated fee may remain on UNCOLLECTED; clearly no credit.
- A batch pricing freeze occurs once any member starts prep; no later membership adjustments.

## E. Lifecycle and action eligibility

```text
Individual placement ──────────────────────────► CONFIRMED (INDIVIDUAL)
Shared placement ► MATCHING ── compatible ─────► CONFIRMED (SHARED)
                      │
                      └── no match ► NO_MATCH ── continue individually ► CONFIRMED
                                 └── cancel ► CANCELLED

CONFIRMED ► PREPARING ► READY ► DISPATCHED ──► COLLECTED
                                    └────────► UNCOLLECTED
```

`CANCELLED`, `COLLECTED`, `UNCOLLECTED` are terminal; cancellation also permitted before prep as in D. NO_MATCH has no restaurant action. Shared CONFIRMED may revert to NO_MATCH only if pre-prep cancellation leaves it alone.

| Action | Required state | Effect |
|---|---|---|
| mark_order_preparing | CONFIRMED | PREPARING; shared batch locks membership |
| mark_order_ready | PREPARING | READY |
| mark_batch_preparing | batch CONFIRMED/PREPARING, all CONFIRMED/PREPARING/READY | all CONFIRMED → PREPARING; others unchanged; if all READY reject stale preparing |
| mark_batch_ready | all current members PREPARING or READY | all PREPARING → READY; if any CONFIRMED reject |
| dispatch_order | READY, mode INDIVIDUAL | DISPATCHED |
| dispatch_batch | all current shared members READY | all DISPATCHED atomically |
| confirm_collection | DISPATCHED | COLLECTED; simulated credit if eligible |
| mark_uncollected | DISPATCHED | UNCOLLECTED; no credit |

Repeating batch dispatch when all members DISPATCHED is idempotent; later partial collection is stale. Repeat batch-ready when all READY is no-op. Batch-preparing may be invoked on partly preparing batch as specified. Notes: individual readiness allowed for batch members, dispatch per member is **not** allowed for shared. Restaurant target prep time is a display estimate, not a state transition; timer never auto-marks ready. Uncollected is a manual demo action by restaurant after dispatch; ask for UI confirmation before irreversible flag.

Derive BatchStatus, never hand-maintain independently of member statuses:
- DISSOLVED if no current members after dissolution (persist original batch row with dissolved flag).
- COMPLETED if all current members COLLECTED/UNCOLLECTED.
- DISPATCHED if any DISPATCHED and other members DISPATCHED/COLLECTED/UNCOLLECTED.
- READY if all READY.
- PREPARING if any PREPARING/READY with remaining members CONFIRMED/PREPARING/READY.
- CONFIRMED if all CONFIRMED.

## F. SQLite design (core/schema.sql)

Member 2 creates schema programmatically in initialize(), no manual DB GUI. Use TEXT PK IDs unless noted, INTEGER money/time/quantity. NOT NULL for fields unless ? below; check enums, nonnegative monetary values, positive quantities and foreign keys. IDs immutable.

| Table | Columns |
|---|---|
| campuses | campus_id PK, name |
| students | student_id PK, name, campus_id FK→campuses |
| pickup_points | pickup_point_id PK, campus_id FK→campuses, hostel, name |
| restaurants | restaurant_id PK, name |
| menu_items | menu_item_id PK, restaurant_id FK→restaurants, name, price_paise |
| batches | batch_id PK, restaurant_id FK, campus_id FK, pickup_point_id FK, created_at, target_ready_at, dissolved INTEGER 0/1 |
| orders | order_id PK, request_id, student_id FK, restaurant_id FK, campus_id FK, pickup_point_id FK, batch_id? FK→batches, delivery_preference, delivery_mode, status, created_at, updated_at, matching_deadline_at?, confirmed_at?, target_ready_at?, food_total_paise, individual_fee_paise, allocated_fee_paise?, potential_credit_paise, wallet_status, confirmed_credit_paise |
| order_items | order_id FK→orders, menu_item_id FK→menu_items, name, quantity, unit_price_paise, line_total_paise; composite PK (order_id, menu_item_id) |

- UNIQUE(student_id, request_id). Index status+matching_deadline_at, restaurant_id+campus_id+pickup_point_id+status, orders.student_id, orders.batch_id and restaurants/menu foreign lookups.
- Compute batch_size from membership; batch status/total via derived rules; no duplicate state to maintain in batches. DISSOLVED flag distinguishes historical zero-member batch. OrderItems store price snapshots for immutable carts.
- In db.py use per-call sqlite3 connections, row_factory sqlite3.Row, PRAGMA foreign_keys=ON for **every** connection, busy_timeout (e.g. 5000 ms), WAL mode on initialization. Create parent dirs. Use parameterized SQL and explicit BEGIN IMMEDIATE around matching and mutations; commit/rollback; close connection. Avoid nested transactions: service orchestrates one transaction and passes connection to matching helper. Never use UI-held persistent connection. Use same timestamp snapshot for each operation.
- Validate cross-table ownership/constraints in service transaction (student campus, pickup campus, restaurant menu and batch compatibility). On initialization use CREATE TABLE IF NOT EXISTS and INSERT OR IGNORE seeds in safe transaction, no drop/reset. Handle SQLITE_BUSY errors gracefully as retryable CONFLICT; not a duplicate mutation.
- Wallet confirmation is recorded in order row; no real or separate wallet ledger needed. No generated DB committed.

## G. Canonical seed (core/seed.py)

Synthetic fixtures only; seed IDs fixed (orders and batches generated at placement).

| Type | ID | Display / attributes |
|---|---|---|
| Campus | CAMPUS001 | Demo Campus |
| Campus | CAMPUS002 | Second Demo Campus |
| Student | STU001, STU002, STU003 | Student A/B/C; CAMPUS001 |
| Student | STU004 | Student D; CAMPUS002 |
| Pickup | PICK001 | CAMPUS001, Hostel A, Main Gate |
| Pickup | PICK002 | CAMPUS001, Hostel B, Main Gate |
| Pickup | PICK003 | CAMPUS002, Hostel C, Main Gate |
| Restaurant | REST001 | Pizza Corner |
| Restaurant | REST002 | Bowl House |
| Menu | MENU001 | REST001, Margherita Pizza, 19900 |
| Menu | MENU002 | REST001, Farmhouse Pizza, 24900 |
| Menu | MENU003 | REST001, Garlic Bread, 9900 |
| Menu | MENU004 | REST002, Veg Rice Bowl, 15900 |
| Menu | MENU005 | REST002, Paneer Bowl, 18900 |

Welcome workspace filters campus/student and pickup by campus, then by hostel; no student selection outside campus. Do not seed orders into fresh initialized database; match demo created through UI or tests. All prices synthetic.

## H. Integration example

```python
from pathlib import Path
from campussync.core.service import CampusSyncService

service = CampusSyncService(db_path=Path("data") / "campussync.db")
service.initialize()
catalog = service.get_catalog()
order = service.place_order(student_id="STU001", restaurant_id="REST001",
    pickup_point_id="PICK001", items=[{"menu_item_id":"MENU001","quantity":1}],
    delivery_preference="SHARED", request_id="demo-checkout-A")
order = service.get_order(order_id=order["order_id"], student_id="STU001")
# UI shows matching_deadline_at - service.now(), then re-fetches.
# No SQL, price formula, or status mutation in either workspace.
```

## I. Required test matrix (all team members)

Use temp DB + fake mutable int clock for engine tests. Start t=1800000000; advance fake clock instead of sleeping 5 minutes. UI tests mock service responses matching record shape; final end-to-end uses real service and injected clock.

| ID | Scenario | Expected |
|---|---|---|
| T01 | A t=0, B t=60, C t=120, same key | At t=299 no match finalized; t=300 one batch, three independent orders; fee ₹20, potential ₹20 each |
| T02 | Same restaurant, different pickup and/or campus | No batch; distinct destinations |
| T03 | Same pickup, different restaurants or individual preference | Excluded; individual confirmed immediately |
| T04 | Order at t=300 vs anchor t=0 | Late order not in first batch |
| T05 | Single shared order t=300 | NO_MATCH; continue individually or cancel |
| T06 | Three matched, cancel one pre-prep | Two shared at ₹30/₹10; cancelled has no credit |
| T07 | Two matched, cancel one pre-prep | Batch dissolved; remaining NO_MATCH; no pending credit |
| T08 | One member preparing, cancellation attempted | INVALID_STATE; batch remains |
| T09 | Ready one shared order, try dispatch_batch/dispatch_order | Reject until all ready; cannot dispatch shared member individually |
| T10 | Batch preparing/ready/dispatch then A collection twice | No duplicate effects/credit |
| T11 | Mark B uncollected after dispatch; C collects | B no credit/VOID; batch COMPLETED only after all terminal |
| T12 | Two checkout calls same request ID and payload; changed payload | One order; changed payload CONFLICT |
| T13 | Wrong student, restaurant, menu, campus, quantity | DomainError; no illegal writes |
| T14 | Poll after multiple windows elapsed plus concurrent polls | Same deterministic cutoff; no duplicate batch/orders |
| T15 | Split 7 members, allocation sum/remainder | Exactly 6000 paise; deterministic integer split |
| T16 | Restart app or create second service instance on same path | Persisted status/catalog stable; seed not duplicated |
| T17 | Student workflow complete via UI; no-match paths | All screens/actions and correct labels; no raw errors |
| T18 | Restaurant dashboard filters, controls, status reload | Only scoped rows; correct enablement, same IDs/status |
| T19 | Orders created via service, ops marks statuses, student observes | Both views agree; independent carts intact |
| T20 | Batch ready attempt before all members preparing | Atomic rejection; no member silently changed |

## J. Development coordination

- Member 2 first publishes model/interface signatures and seed skeleton in a small reviewed baseline PR; UI authors can build layout using exact fixtures/test doubles meanwhile. Merge baseline and sync before wiring.
- Do not place fake business logic in production UI. Fixtures/test doubles belong in each member's test file. No alternative matching engine.
- UI can use Streamlit fragment `@st.fragment(run_every=1)` for polling while the session is active; do not write actions except on explicit button/form submission. Official reference: https://docs.streamlit.io/1.37.0/develop/api-reference/execution-flow/st.fragment
- If any shared field, method, constant, or status is missing or conflicts, stop and raise a change request. Do not invent a fallback field name or duplicate data.

**Review at kickoff:** the precise fee total, expiry grouping rule, credit confirmation point, cancellation cutoff, 15-minute target and single-app stack are engineering conventions chosen to make the earlier approved design unambiguous. The team lead should confirm these before coding; any disagreement needs a documented decision, not three different implementations.
