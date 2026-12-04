# Finance Checks

What the plugin does with a connected personal-finance app **before** and **during** a trip: an affordability check, a linked trip savings goal, and a spend-so-far check. After the trip, the wrap-up uses the same app (see `trip-wrapup.md`). The rules every use shares are in `capabilities.md` → Personal finance.

## Opt-in only

**Nothing reads the finance app unless the traveler accepts an offer or asks.** No check runs on its own, and none is pushed on the traveler.

| Moment | What happens | Without a yes or an ask |
|---|---|---|
| Intake, no budget given, a finance app connected | One clause in the existing budget question: *"Any budget in mind? If not, I can check what fits using Monarch."* No separate prompt. | No read. The budget stays unset, as before. |
| Intake, budget already given | No offer. | No read. |
| Later, before the trip | Only when asked: *"can I afford this trip?"* | Never offered again. Check-ins don't raise it. |
| Goal suggestion | One line at the end of an accepted check. | Never shown otherwise. |
| Goal progress | Only for a goal the traveler linked: one line at a check-in on a future trip, or when asked. | Nothing. |
| During the trip | Only when asked: *"how am I doing on budget?"* | `/today` and its scheduled runs never read the app. |
| No finance app connected | **No mention at all.** Don't suggest connecting one. | — |

## Affordability, before the trip

**When.** The traveler accepted the intake offer, or asked before departure (*"can I afford this trip?"*, *"how much should I set aside?"*). If more than one finance app is connected, ask which one and record it under the trip's `connectors: finance:` (see `sync-protocol.md`).

**Run the read-only `trip-affordability` agent in `affordability` mode. The main thread never reads the finance app itself.** Give it today's date, the departure date, the home currency, the figure the traveler has in mind if any, the app's name, and the linked goal if there is one.

**Present its digest in 2–4 lines:**

> *"From the last 6 months in Monarch: about $900–$2,900 is free by Apr 10 (leanest month → typical month). Your budget already plans $300 a month for Travel & Vacation ($1,500 by then), and $2,100 of past travel spending was left out of the monthly figures. Set aside $180–$580 a month to get there. An estimate from your connected data, not financial advice."*

- **The range comes from the traveler's own months:** the low end is the leanest recent month, the high end a typical one. The plugin applies no percentages of its own.
- **Name the caveats the digest raises,** in one line each: low-confidence history, household-wide figures, and that savings already in accounts aren't counted.
- **The traveler's own figure,** if they gave one: say whether it `fits` (at or under the low end), is `tight` (between the ends), or is `over` (above the high end), with its monthly set-aside.
- **No range** (spending at or above income): say so plainly, with no advice, and leave the budget to the traveler.
- **Always close with** *"An estimate from your connected data, not financial advice."*

**The traveler picks.** The figure the traveler picks or types becomes the spending file's Trip budget, written as at any intake. It's their answer, so there's no extra gate. Before departure, a later check changes the Trip budget only if the traveler says so.

**What stays in the conversation.** Income, surplus, goal, and travel-budget figures are **never** written to the plan, the spending file, the state file, or the itinerary artifact. The artifact is uploaded to claude.ai and can be shared. Only the picked budget is written.

**Then, one line, only if the app has goals:** the figures for a goal the traveler can create there, and an invitation to link it. Not a question. For example:

> *"If you'd like Monarch to track it, create a vacation goal there: $2,500 by Apr 10, about $500 a month. Tell me its name if you'd like its progress shown here."*

## Trip savings goal (linked, read-only)

**The plugin never creates, edits, links accounts to, or allocates to a goal.** The traveler creates it in their app. The plugin only reads its progress.

**Why.** The spending file is the one editable copy of the trip's money (`spending-integration.md`). A goal's target is a second copy of the budget that the plugin would then have to keep in step. Creating one would also be the plugin's first write to a finance app, which the read-only rule rules out (`capabilities.md`).

**Linking.** When the traveler names a goal:
1. Run `trip-affordability` in `goal-progress` mode with the traveler's words.
2. It returns only the goals whose names match those words. If several match, ask which in one line. If none match, say so.
3. Confirm the match in one line, then record it on the trip's state-file entry: `savings_goal: {app: Monarch, id: "…", name: "Tokyo 2027"}`. This is state-file bookkeeping, like `connectors: finance:`. It gets **no `## Sync State` row**, because nothing was written to the app.

**Progress line.** For example: *"Trip savings: $1,200 of $3,500, 1 month behind (Monarch)."*
- **If the goal's target differs from the Trip budget,** add: *"Your goal targets $3,000; the trip budget is $3,500. The plugin uses the spending file's figure."* The same for a target date that isn't the departure date.
- **Never change either figure on your own.** The traveler can change the Trip budget by saying so, or the goal in their app.

**Where it shows.** When asked (*"how's my trip savings?"*), and as one line at a check-in on a **future** trip whose state-file entry has `savings_goal`. Never in `/status`, which calls no connector, and never in `/today`.

**Goal not found** (deleted or renamed in the app): say so once and offer to unlink it, which removes `savings_goal` from the state file. Never reconcile it through Sync State.

**After the trip,** the wrap-up's close-out reminds the traveler they can close the goal in their app (`trip-wrapup.md` → `## 5. Close out`). The plugin doesn't.

## Spend so far, during the trip

**When.** Only when the traveler asks (*"how am I doing on budget?"*, *"what have I spent so far?"*) and today falls within the trip's dates. The daily brief never runs it, scheduled or not. If the trip has ended, offer the wrap-up instead.

**Run the read-only `spend-reconciler` agent in `spend-so-far` mode.** Give it the plan file, the spending file, the home currency, the trip dates, today's date in the trip's local time (as `daily-briefing.md` defines it), and the app's name. It returns totals only: road spend by bucket, split into posted and pending, plus booking charges seen in the window, a count of what it couldn't place, and the date of the latest posted transaction.

**Present it in 2–3 lines.** Take the booked total and the Trip budget from the spending file, as the daily brief does:

> *"$3,044 booked + $612 on the road ($48 still pending) = $3,656 of your $4,153 budget, so $497 left for 3 days (about $165 a day; you've averaged $102 a day on the road). Monarch's latest posted transaction is Sep 25, so the last day may be missing."*

- **Booking charges** in the window are already counted at their booked totals; never add them again. Mention them only if the traveler asks.
- **Pending** amounts can still change; say so if they're a large share.
- **Sync lag.** If the latest posted transaction is more than a day old, say the last day or two may be missing.
- **Charges it couldn't place** (`needsReview`) aren't in the total. Give their count and sum in one line, and say the wrap-up will ask about them.
- **Only the plugin's budget is compared.** Never compare against the app's own monthly travel budget.

**It writes nothing.** No Actuals rows, no payment status, no Charge verified, no `## Sync State` row, no plan change. The wrap-up stays the only writer of actuals, merging by key, so nothing is logged twice.

## What these checks write

| Check | Writes | Gate |
|---|---|---|
| Affordability | Only the Trip budget the traveler picks, to the spending file | the traveler's own answer |
| Goal link | `savings_goal` on the trip's state-file entry | bookkeeping, after the traveler confirms the match |
| Spend so far | Nothing | — |

Nothing is ever written to the finance app.
