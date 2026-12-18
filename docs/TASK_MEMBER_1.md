# Member 1 — Student Experience | assigned work order

**Branch:** feat/student-experience  
**Goal:** implement the complete student-facing Streamlit workspace for CampusSync v1.0.  
**Dependencies:** read [PROJECT_SPEC.md](PROJECT_SPEC.md), [TECHNICAL_CONTRACT.md](TECHNICAL_CONTRACT.md), [GITHUB_WORKFLOW.md](GITHUB_WORKFLOW.md). Those are mandatory, not optional. If using an AI coding assistant, provide all four documents and insist on identical paths/signatures/fields.

## 1. Start here

Clone after lead merges baseline; create your own branch per workflow. Install requirements. Your feature files are absent on purpose; create them yourself. Do not implement another app entry point or database; `app.py` is lead-owned. Member 2 supplies the service; Member 3 operates orders in the same DB. Build UI in parallel with test doubles in your test file, then wire actual service after M2's core PR merges.

## 2. Exact file ownership

| Create | Responsibility |
|---|---|
| campussync/student/ui.py | `show_student(service)`; page flow, identity/campus/hostel/pickup selection, restaurant browse, menu, checkout, navigation |
| campussync/student/cart.py | Pure cart helpers, quantities, restaurant lock, formatting display totals based on catalog |
| campussync/student/tracking.py | Matching timer/polling, results, fee/credit comparison, no-match/cancel actions, tracking, collection UI |
| tests/test_student.py | Helper/widget tests, fake responses only in tests; UI action/flow assertions |

`__init__.py` already exists. Only these paths. No SQL, fee formulas, status writes, schema, restaurant ops, app.py or requirements edits.

## 3. Feature sequence and screen acceptance

### A. Welcome and campus/pickup (S01)

- Load catalog with `service.get_catalog()`.
- Choose campus, demo student (filter student.campus_id), hostel (from pickup_points), exact pickup point (filter pickup_points by campus and hostel). Store selection with stable widget keys prefixed `student_`.
- A campus change clears incompatible student/pickup/cart selections when appropriate; changing restaurant with nonempty cart asks clear confirmation. Do not allow checkout until valid campus/student/pickup/restaurant/cart.
- Names and hostel are display, actual identity/destination calls use IDs. Warn demo only, no real identity.
- Show pickup context in subsequent screens.

### B. Restaurant discovery and independent cart (S02)

- Show synthetic restaurants and menu from catalog; filter menu by selected restaurant_id.
- Item name, unit price, quantity, subtotal. Provide add/remove/update quantity and empty-cart feedback.
- Cart belongs to the current student and restaurant only. Never combine with another student or restaurant; no items from other restaurant. One quantity per menu ID, positive integers.
- Pure helpers recommended signatures:
  - `cart_lines(cart: dict[str,int]) -> list[CartLine]` sorted by menu_item_id.
  - `food_total_paise(cart: dict[str,int], menu: list[MenuItem]) -> int` display only, not authoritative order price.
  - `format_inr(paise: int | None) -> str`; None displays "Not decided".
- Use menu snapshots from service for final order totals, no storage/wallet in cart module.

### C. Checkout and simulated placement (S03)

- Show independent item summary, food total, selected restaurant/campus/pickup; individual fee estimate ₹40 from agreed core constant, never invent fee.
- Explain choices "Individual delivery (no matching)" or "Shared delivery (search up to 5 minutes)". Explicit consent opt-in, individual default.
- Form generates one request_id (uuid4 string) per intended submission; retain during retries, regenerate only for new order. On submit call:
  ```python
  service.place_order(student_id=student_id, restaurant_id=restaurant_id,
      pickup_point_id=pickup_id, items=cart_lines(cart),
      delivery_preference=preference, request_id=request_id)
  ```
- On success store order_id, clear cart, open tracking; on DomainError display safe message, preserve cart/request_id.
- Disable empty checkout, guard duplicate submissions; service also idempotent. Do not mutate DB directly or claim real payment.

### D. Countdown and match results (S04/S05)

- View current order via service.get_order(...), use list_student_orders for history and selecting an active order. Identity changes cannot keep previous student's selected order.
- `tracking.py` function `show_tracking(service, *, student_id: str, order_id: str) -> None` reads the current OrderView.
- For MATCHING, show countdown max(0, matching_deadline_at - service.now()) in mm:ss and explicit refresh. Use `@st.fragment(run_every=1)` for active polling; don't block with sleep or maintain local timer decrements. Service reconciles at cutoff. Once status changes, automatically show appropriate result. If fragment layout causes stale controls, rerun whole app safely.
- For SHARED CONFIRMED (and subsequent active states): show order ID, own items, matching success, batch ID and batch_size only (no other student names/items); comparison individual_fee_paise vs allocated_fee_paise and potential_credit_paise. Display total without subtracting credit twice. Indicate pending credit and estimated prep target.
- For NO_MATCH: explain no compatible batch; two actions:
  `service.continue_individually(order_id=..., student_id=...)` or `service.cancel_order(...)`.
  Both refresh result; no automatic fallback.
- For INDIVIDUAL CONFIRMED: individual estimate only, no credit; skip timer.
- Before prep, show cancel for MATCHING/NO_MATCH/CONFIRMED when applicable. For shared CONFIRMED other members might already have started, so service can reject cancellation; handle DomainError instead of assuming legal. Ask for cancellation confirmation. For invalid/stale actions, re-fetch. Cancellation is simulated, no refund claims.

### E. Tracking, credit and collection (S06)

- Render lifecycle step based on exact status: confirmed → preparing → ready → dispatched → collected, or cancelled/uncollected. Pending/no-match separate.
- Track status from service only; no auto-ready from timer. Use target_ready_at as estimate not live ETA.
- When DISPATCHED, allow Confirm collection at selected pickup point (simulation) using service.confirm_collection; not before. Display confirmed_credit_paise only when wallet_status CONFIRMED.
- On uncollected/cancelled no confirmation; when batch cancellation changes membership or dissolves, refresh view and show revised fee or NO_MATCH. Credit may change until prep starts.
- History: list_student_orders scoped to selected student, status, destination, timestamp. Only own orders. No real login or payment UI.
- Original CampusSync styling: clear readable orange accent, neutral surfaces, simple responsive layout, not an exact reproduction of Swiggy UI. Show prototype disclaimers and sensible empty states.

## 4. Service calls you may use

`get_catalog`, `place_order`, `get_order`, `list_student_orders`, `now`, `advance_matching` (optional explicit poll), `continue_individually`, `cancel_order`, `confirm_collection`. Exact signatures/models in shared contract. Never call restaurant-only methods, private DB or private match/price helpers. Core constants/model imports read-only.

## 5. Verification and delivery

| Check | Expected |
|---|---|
| Campus switch and invalid pickup | Filter/select correct ID; no invalid placement |
| Restaurant switch | Cart clear confirmation; no cross-restaurant mix |
| Empty/zero/invalid qty | UI rejects; service remains authoritative |
| Retry placement | Same request key, no duplicate order |
| Shared status poll | Countdown derived from deadline, not reset by rerun |
| Three matched | 3 members, ₹40/₹20/₹20, pending credit |
| No match | Both fallback and cancel work |
| Batch shrinks/dissolves | Revised credit or NO_MATCH |
| Ops updates order | Student shows preparation/readiness/dispatch; collection only after dispatch |
| Collect twice | Same confirmed credit, no double credit |
| Switch demo student | No previous student's order or cart exposed |
| Uncollected/terminal | No eligible credit action |

Implement `tests/test_student.py` pure cart tests plus UI-focused fake-service tests where useful (Streamlit AppTest or isolated view/helper checks). Record manual UI scenarios T17/T19 in PR. Run:
```bash
python -m pytest tests/test_student.py -q
streamlit run app.py
```
Manual check real service after M2 merged. Test doubles live in tests only. Do not present placeholder UI as complete.

## 6. Suggested commits

1. feat(student): implement campus hostel and pickup selection
2. feat(student): add discovery menu and independent cart
3. feat(student): wire simulated checkout and idempotency
4. feat(student): implement matching countdown and result
5. feat(student): add tracking wallet and collection views
6. test(student): verify screens and edge cases

Push with normal Git workflow, PR to main. Include screenshot or short recording of each key state and test results. Mark S01–S06 complete only when demonstrated. If you need a change to model, backend, feature or root file, issue a change request to lead + Member 2, not a unilateral patch.
