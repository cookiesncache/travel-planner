# Trip Wrap-up

Closing out a trip that has ended. Four parts, each confirmed on its own:

1. what the trip actually cost;
2. the follow-ups that have deadlines;
3. what the cuts say about pace;
4. a short summary written into the plan.

Then the trip is marked `done`.

It runs from `/travel-planner:wrapup`, from a check-in on a trip whose dates have passed (`intake.md`), and when the traveler says *"I'm back, let's wrap up my trip"*.
- **Never wrapped up.** A plan with no `## Trip summary` hasn't been wrapped up, whatever its `status` says, so run every part, 1 through 5.
- **Re-running.** It can be re-run later, for example when a refund posts or a statement arrives. Run only the parts the traveler asks for. Actuals merge by key, so nothing is logged twice.

## 1. What the trip actually cost

**The source, in this order:**
1. **A connected personal-finance app** (see `capabilities.md`). If more than one is connected, ask which one and record it under the trip's `connectors: finance:` in the state file.
2. **A statement export.** Ask once for a CSV, XLSX or PDF export covering the trip, from whichever cards or accounts paid for it. Never ask for bank credentials, and never sign in anywhere on the traveler's behalf.
3. **Neither.** Close out on bookings alone, and say so in one line. Run `booking-intel`'s payments pass, so `unknown` payment statuses can still be settled from emailed receipts.

**The budget is the spending file's Trip budget.** If the plan's header or `## Spending` line shows a different figure, say so once, use the file's, and correct the plan's line in the part 1 write.

**Run the read-only `spend-reconciler` agent. Always use the agent; the main thread never reads the finance app or the statement itself.** Two reasons:
- **Privacy.** The agent sees every transaction in the window and hands back only the trip's. Read in the main thread, a rent payment or a transfer to a friend lands in the conversation.
- **Coverage.** The agent searches each booking by vendor back to the date it was paid, often months before the trip. A date sweep over the trip finds only the extras.

Give it the plan, the spending file, the home currency, the trip dates, the Trip budget and the source. Then present its digest on about one screen:

- **Headline.** *"The trip cost $3,420 against a $3,000 budget ($420 over): $2,180 booked, $1,240 beyond the bookings."* Then the biggest buckets in one line.
  - The trip cost is the charges found plus any booking with no charge in the source, counted at its booked total. That second group covers bookings paid on points, on another card, or by a companion.
  - Name how many bookings were counted that way, so the figure isn't read as fully observed.
- **Bookings that need a look.** List each booking that `differs`, is `not found`, is a `duplicate?`, or is `partial`, with both figures and the visible reason. Example: *"Example Harbor Inn: charged $300 against $150 booked. The charge covers both of you; $150 was your share."* Say "no reason visible" when there isn't one.
- **Money still expected.** List each refund or balance that hasn't posted, with what was promised and when.
- **Can't tell.** Put the `needsReview` items in one pick list: *"Which of these were part of the trip?"* (`sync-protocol.md` → `## How to ask`)

**Check the signs before writing.** Charges are positive and money back is negative (see `spending-integration.md` → `## Actuals`). A digest whose total is negative has its signs backwards, so flip them. The script refuses a negative trip total.

**Then write, under gate 1, in one confirmation:**

- **Actuals.** Pass every booking charge (with its Booking ID), refund, road-spend row, and accepted review item to `generate_spending_xlsx.py` as `actuals` (see `spending-integration.md` → `## Actuals`). Rows merge by key.
  - **A Booking ID goes only on a complete set of a booking's charges:** the base charge (the total, or deposit plus balance) and any extras.
  - **If the base charge wasn't found,** log that booking's extras (a drop-off fee, incidentals) **without** a Booking ID, noted *"extra on cst-bk4; base charge not in the source"*. The sheet then counts the booking at its booked total, and its Charged vs total column doesn't report a shortfall that isn't real.
- **Payment status.** Settle each status the evidence supports:
  - `unknown` becomes `paid in full` when the net charges match the booking's Total, with the date and amount in Charge verified.
  - `deposit paid` becomes `paid in full` once the balance has posted.

  The evidence rules in `spending-integration.md` still apply.
- **A booking charged a different amount keeps its booked Total.** The gap shows in the Spending sheet's *Charged vs total* column. Only the traveler can say the booking itself changed, for example an extra night. That is a user-directed booking update, not a reconciliation fix.
- **The `## Spending` line** is refreshed with actuals: *"Trip cost **$3,420** of **$3,000** budget ($420 over) · $2,180 booked + $1,240 beyond the bookings. Breakdown: `coast-road-trip-spending.xlsx` (Actuals sheet)."*

The agent never edits the finance app, and neither does the main thread. Recategorizing or splitting transactions there is the traveler's job.

## 2. Follow-ups with deadlines

Turn what's still open into Follow-up tasks with due dates. Then run **Steps 6 and 7 scoped to the Follow-up checklist**: gap-check against `task-checklist.md`, export tasks, and set reminders (gate 2).

- **A refund still expected.** Example: *"Check the $60 rental car refund posted"*. It's due 10 business days after the promised date, or 14 days after return if no date was given.
- **An unexplained difference, or a `duplicate?`.** Example: *"Query the $X charge from [vendor]"*. Most US credit cards allow about 60 days from the statement date to dispute a charge, so the task is due well inside that. Tell the traveler to check their issuer's terms. The plugin never files a dispute.
  - **If the charge posted more than about 50 days ago,** the window may already be closing or closed. Say so plainly, and frame the task as asking the vendor directly, which works with no deadline. Note that a card dispute may no longer be possible.
- **Insurance or trip-protection claims.** These apply when the plan records travel insurance or a card's trip protection, and the trip had an event that looks covered: a cancelled or delayed flight, a lost or delayed bag, a closure that forfeited a prepaid booking, or a medical visit. For each one, name:
  - what to claim;
  - the receipts it needs;
  - the deadline from the policy. Search email for the policy if email is connected; otherwise ask. **Never state a deadline you haven't seen.**
- **Reimbursements.** Ask once, before the agent runs, so it can tie the transfers to the trip: *"Is any of this reimbursable — work, or costs someone owes you?"*
  - **A repayment already received** (or the traveler's own payment to a companion for their share) is money that moved. It goes into Actuals against the booking it covers, so the trip cost is the traveler's own.
  - **A repayment still owed** gets a task, with the receipts to collect.
  - **Splitting costs is out of scope.** Record what the traveler says was paid or is owed, and by whom; never compute shares.
- **The shared copy.** If `shared_copy` holds a folder, offer to stop it (`shared-copy.md` → `## Stop it`).
- **The morning briefing.** If `daily_briefing` lists routines, turn off any that haven't run. If it holds a schedule that can't end on its own, add a task to delete it, or delete it after asking.

## 3. Learn from the cuts

Read the plan's `## Cut log` (see `itinerary-integration.md`). A plan with no `## Cut log` section recorded no cuts: say so in one line and move on. Don't reconstruct cuts from the itinerary's prose; stops dropped while planning aren't cuts. Otherwise, summarize it by reason code, e.g. *"6 stops cut: 4 for `time`, 2 for `backtrack`, plus 1 dinner downgraded"*.

If a pattern is clear, propose **one** pace adjustment for future trips, stated as a rule feasibility can apply:

- **3 or more `time` cuts:** lower the planned-stops-per-day ceiling (e.g. *"max 4 planned stops per day"*), or add a buffer per day.
- **2 or more `backtrack` cuts:** *"flag any backtrack over 20 min before the day starts"*.
- **Mostly `interest` cuts:** fewer discovery picks per day, weighted harder to stated interests.

Report `weather` cuts, but leave them out of the pattern: rain says nothing about pace. With fewer than 3 cuts, just report them; don't propose a change.

Present the proposal under **gate 1**. On approval, save it as `pace_adjustment` at the top level of `.claude/travel-planner.local.md` and say it will shape the next trip's pacing. It belongs to the traveler, not one trip (see `sync-protocol.md`), and it replaces any earlier value. A declined proposal saves nothing.

## 4. Trip summary

Ask once, optionally: *"Anything you want to remember from this trip — a highlight, or something to do differently?"* Then propose a `## Trip summary` section under **gate 1**, placed right after the plan's header so the itinerary page shows it first:

```markdown
## Trip summary

**Jun 12–20, 2026 · 9 days · 8 nights in 5 places · 2 travelers · round trip by rental car**

- **Cost:** $3,420 against a $3,000 budget ($420 over) — $2,180 booked, $1,240 beyond the bookings. Biggest: lodging $1,640, food $690, car $540, fuel $210. Breakdown: `coast-road-trip-spending.xlsx` (Actuals sheet).
- **Cut along the way:** 4 — 3 for `time`, 1 `closed`. Pace for next time: max 4 planned stops a day (saved).
- **Worth remembering:** a "Room Only" rate at Example Harbor Inn still included dinner — ask at every inn. The park lodge charges in two installments; the second isn't a double charge.
- **Still open:** $60 rental car refund (check by Jul 4).
```

- **Facts only, from the trip's own record:** the plan, the reconciliation, the Cut log, and the check-ins. "Worth remembering" holds lessons that would change the next trip, plus the traveler's own words if they gave any. **Never invent a highlight.**
- **Without actuals,** the Cost line gives the booked total and says actual spend wasn't reconciled.
- **The summary is a view.** Refresh its figures if a later re-run changes them. It never replaces the spending file.

## 5. Close out

- Set the trip's `status: done` in the state file. Open Follow-up tasks don't block this; they live in the task app or the plan.
- If the trip has a linked `trip_savings` source (or a legacy `savings_goal`), say in one line that they can adjust the travel category's plan or close the goal in their finance app. The plugin never changes either (see `finance-checks.md`).
- Refresh the itinerary artifact so the page shows the summary. The first-publish approval already covers a refresh.
- Say what's left in one line, e.g. *"Closed. One thing still open: the rental car refund — task due Jul 4."*

## What it writes

| Part | Writes | Gate |
|---|---|---|
| 1 | Spending file (Actuals rows, payment statuses, Charge verified) and the `## Spending` line | gate 1, one confirmation |
| 2 | Follow-up tasks in the plan; task-app and reminder exports | gate 1, then gate 2 |
| 3 | `pace_adjustment` in the state file | gate 1 |
| 4 | `## Trip summary` in the plan; artifact refresh | gate 1 |
| 5 | `status: done` in the state file | bookkeeping |

Nothing is ever written to the finance app.
