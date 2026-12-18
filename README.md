# CampusSync — Swiggy Food for Thought 2.0

A campus-based shared delivery prototype where students ordering from the same restaurant to the same hostel/campus pickup point can opt into a 5-minute post-checkout matching window and receive eligible delivery-fee savings as Swiggy Wallet credit.

> **Note:** Delivery fees, wait times, and Swiggy Wallet credits shown in this prototype are illustrative simulation estimates, not live Swiggy pricing.

## Member 1 — Student Ordering Experience (`index.html`)

Interactive 9-screen student-facing prototype covering:
1. Welcome and campus selection
2. Hostel and shared pickup-point selection (no room numbers or personal contact details exposed to restaurants)
3. Restaurant discovery
4. Restaurant menu and individual cart (scoped to one restaurant per order)
5. Checkout and opt-in delivery preference (Shared vs. Individual)
6. 5-minute post-checkout matching countdown
7. Match result and side-by-side fee comparison (with no-match fallback to Individual Delivery or Cancel)
8. Swiggy Wallet credit confirmation (not refunded to bank account)
9. Order tracking and pickup verification PIN

## How to Run Locally
1. Clone or download this repository.
2. Open `index.html` directly in any web browser (or run via VS Code Live Server).
3. Walk through both demo paths:
   - **Match Found:** Select campus & pickup → Add items → Shared Delivery → Place Order → *Simulate Match Found* → confirm Swiggy Wallet credit → advance tracking stages.
   - **No Match Fallback:** Place a Shared order → *Simulate No Match* → switch to Individual Delivery or cancel.

## Shared Team Rules
- **Eligibility:** Same restaurant + same campus pickup point + placed within 5 minutes of checkout.
- **Opt-in:** Individual delivery remains available at every step.
- **Savings:** Credited to Swiggy Wallet, not a bank account.
- **Privacy:** Restaurants only receive the batch ID and shared pickup-point label.
