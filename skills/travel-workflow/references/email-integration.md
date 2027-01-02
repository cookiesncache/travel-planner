# Email Integration

Only use this if an email app is connected. Email booking discovery is handled by the **`booking-intel` agent** (read-only) — it scans the inbox and returns a structured digest; this file describes that digest and how the **main thread** acts on it. The agent never writes; the main thread proposes, the user confirms (gate 1), and all writes/exports go through the usual gates.

## The agent's digest

`booking-intel` returns four lists, cross-referenced against the plan (email confirmations deduped by confirmation number against the plan's `## Bookings` list — not Sync State Remote IDs; `declined`/`untracked`/`cancelled`/`orphaned` items skipped):

- `missing` — valid confirmations not yet in the plan.
- `flagged` — structurally incomplete (missing return leg, no confirmation number) or payment-rejected.
- `cancelled` — cancellations or material changes to items in the plan.
- `payments` — new payment evidence (receipt, balance charge, "due on arrival" notice) for bookings already in the plan.

It extracts only booking type, vendor, date(s), confirmation number, the money fields (booking **total**, deposit, balance due and its date, evidence-based payment status, and a charge date/amount only when a receipt or statement shows one), and a light source reference — never full email bodies. See `sync-protocol.md` for statuses.

## Inboxes and attachments

- **Every connected inbox is searched.** Unlike a calendar or task app, you don't ask which one to use, because reading several can't create duplicates.
- **The traveler can leave one out,** such as a work account. Pass that to the agent, and record it in the state file as `email_skip` (see `sync-protocol.md`) so that later scans skip it too. Don't offer this on every scan: say once, with the first results, which inboxes were searched.
- **The digest's `inboxes` list says what was covered.** If one is `failed`, tell the traveler which and why, and never say that nothing was found without that caveat. If its sign-in has expired, they can reconnect it in their connector settings.
- **The agent opens a PDF or calendar file** when a trip email's own text lacks a booking detail. It returns only the same booking fields.
- **`unreadAttachments`:** name each file and its email, and ask the traveler to paste the details or attach the file here. If it's locked, don't ask for the password.

## Money rules

The spending file holds the **booking total** in Total, never the deposit, and records payment status only on evidence. The full rules are in `spending-integration.md` → `## Totals, deposits, and payment status`. In short:

- Write the digest's `amount` (the total) into Total, and `deposit`, `balanceDueDate`, and the verified charge into their own columns.
- Take `paymentStatus` as given. Never upgrade `unknown` to `paid in full` because a rate label says "Prepaid" or a confirmation says a charge "will be" made.
- **`deposit paid`** → in the same write, add a task to the plan: *"Verify the [vendor] balance of [amount] posts on [balanceDueDate]"* (The Trip or Follow-up category by date — see `task-checklist.md`), so a second installment is recognised, not mistaken for a double charge.
- **`unknown`** → mention it once when presenting the capture (*"no charge found for this one yet — I've marked it unverified"*), and let a later `payments` finding or the user settle it.

**What a lodging includes is not in this digest, by design.** Confirmations are unreliable about it — a small inn's "Room Only" rate can include a nightly light dinner — and the agent doesn't read bodies anyway. That lookup belongs to the brand table (`lodging-brands.md`) and, for everything else, the `lodging-intel` agent (web sources). It's triggered on capture, below.

## Handling each result (main thread)

- **`missing` — valid confirmation:** offer to add it to the plan (gate 1; user-directed additions act directly). Once captured, add its `## Bookings` row, its spending-file row, and its Sync State row in the same write (use the digest's `amount` — the booking total — and its deposit, balance date, and payment status per `## Money rules` above; with no total, the unknown-amount handling in `spending-integration.md`). If the user declines, record a `declined` row so it's never re-surfaced. If the confirmation fulfills an open task (e.g. a flight fulfills "Book flights"), follow the completion-sync rule in `task-integration.md` — ask, then call the app's completion action. **If it's a lodging booking**, fill Includes from `lodging-brands.md`, or run `lodging-intel` if the brand isn't in the table, before (or alongside) the write so the row lands with its Includes value and the day-body meal lines in the same write; then run the included-meal overlap check (`feasibility-integration.md`). If the lookup can't finish in time, capture the row with Includes blank — backfill picks it up.
- **`payments` — new payment evidence for an existing booking:** propose the update (gate 1): set the booking's payment status, fill Charge verified, deposit, and balance date, regenerate the spending file, and refresh the `## Spending` summary. A balance charge that settles a `deposit paid` booking moves it to `paid in full` and closes its verify-the-balance task (completion-sync rule in `task-integration.md`). A "due on arrival" notice for a booking whose charge was already verified is a vendor message, not a new debt: show the verified charge alongside it rather than changing the status.
- **`flagged` — structurally incomplete:** flag the gap before adding; do not add silently.
- **`flagged` — payment rejected:** confirm with the user, then flag the corresponding plan item `needs-attention` and create a task to resolve it; do not add as a confirmed booking and do not add a `## Bookings` or spending-file row. If no matching item is found, surface it and ask whether to add a placeholder task to investigate.
- **`cancelled`:** surface it and confirm before changing anything. **If it has no matching plan item (empty `planItem`)** — e.g. booked-and-cancelled entirely outside the workflow, or a previously `declined` item — treat it as informational: tell the user and change nothing in the plan, the spending file, or connectors (optionally, only on the user's ask, seed a `cancelled` row to suppress future surfacing). **If it matches a plan item**, set that item's Sync State row to `cancelled`, remove or flag it in the plan body, update the spending file (drop or relabel the row; totals recalc automatically) and refresh the `## Spending` summary, and make any connector cleanup (delete the leftover calendar event, close the task) after gate-2 confirmation. See the **Cancellation & orphan** rule in `sync-protocol.md`.

All of the above is additive/subtractive *email* reconciliation. The matching *connector-side* subtractive check (a `synced` row whose remote item was deleted → `orphaned`) is done by the main thread during Step 1 reconcile — also per `sync-protocol.md`.
