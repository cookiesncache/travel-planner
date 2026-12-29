# Finance Checks

What the plugin does with a connected personal-finance app **before** and **during** a trip: an affordability check, the trip's savings (the travel budget category first, a goal otherwise), and a spend-so-far check. After the trip, the wrap-up uses the same app (see `trip-wrapup.md`). The rules every use shares are in `capabilities.md` → Personal finance.

## Opt-in only

**Nothing reads the finance app unless the traveler accepts an offer or asks.** No check runs on its own, and none is pushed on the traveler.

| Moment | What happens | Without a yes or an ask |
|---|---|---|
| Intake, no budget given, a finance app connected | One clause in the existing budget question: *"Any budget in mind? If not, I can check what fits using Monarch."* No separate prompt. | No read. The budget stays unset, as before. |
| Intake, budget already given | No offer. | No read. |
| Later, before the trip | Only when asked: *"can I afford this trip?"* | Never offered again. Check-ins don't raise it. |
| Savings suggestion | One line at the end of an accepted check: the travel budget category if there is one, otherwise a goal. | Never shown otherwise. |
| Savings progress | Only for a source the traveler said yes to: one line at a check-in on a future trip, or when asked. | Nothing. |
| During the trip | Only when asked: *"how am I doing on budget?"* | `/today` and its scheduled runs never read the app. |
| No finance app usable in this session (none connected, or connected to the account but switched off here) | **No mention at all.** Don't suggest connecting or switching one on, and leave it out of any list of apps to switch on. | — |

## Affordability, before the trip

**When.** The traveler accepted the intake offer, or asked before departure (*"can I afford this trip?"*, *"how much should I set aside?"*). If more than one finance app is connected, ask which one and record it under the trip's `connectors: finance:` (see `sync-protocol.md`).

**Run the read-only `trip-affordability` agent in `affordability` mode. The main thread never reads the finance app itself.** Give it today's date, the departure date, the home currency, the figure the traveler has in mind if any, the app's name, and the trip's linked savings source (`trip_savings`) if there is one.

**Present its digest in 2–4 lines:**

> *"From the last 6 months in Monarch: about $900–$2,900 is free by Apr 10 (leanest month → typical month). Your budget already plans $300 a month for Travel & Vacation ($1,500 by then), and $2,100 of past travel spending was left out of the monthly figures. Set aside $180–$580 a month to get there. An estimate from your connected data, not financial advice."*

- **The range comes from the traveler's own months:** the low end is the leanest recent month, the high end a typical one. The plugin applies no percentages of its own.
- **Name the caveats the digest raises,** in one line each: low-confidence history, household-wide figures, and that savings already in accounts aren't counted.
- **The traveler's own figure,** if they gave one: say whether it `fits` (at or under the low end), is `tight` (between the ends), or is `over` (above the high end), with its monthly set-aside.
- **Money already spoken for:** name it once as a total, e.g. *"after the $250 a month already going to savings or investments"*. It's whichever is larger: other goals' planned contributions, or the regular transfers to savings, investments or a loan that the agent found in recent months.
- **Transfers the agent couldn't place** (`unplacedTransfers`): one line with the amount and what it would change, e.g. *"About $100 a month also leaves by transfer, and I can't tell where it goes. If that's savings too, the range is $400–$2,400."* The second range is the digest's `rangeIfUnplacedCounts`; if its high end is 0, say that a typical month would leave nothing. When it's null, don't mention these transfers.
- **No range** (a typical month leaves nothing after that money and the bills before departure): say so plainly, with no advice, and leave the budget to the traveler.
- **Always close with** *"An estimate from your connected data, not financial advice."*

**The traveler picks.** The figure the traveler picks or types becomes the spending file's Trip budget, written as at any intake. It's their answer, so there's no extra gate. Before departure, a later check changes the Trip budget only if the traveler says so.

**What stays in the conversation.** Income, surplus, goal, and travel-budget figures are **never** written to the plan, the spending file, the state file, or the itinerary artifact. The artifact is uploaded to claude.ai and can be shared. Only the picked budget is written.

**Then, one line, not a question, only if the app can track it:**
- **A travel budget category** (the digest's `travelBudget`): the monthly amount to plan there, and an invitation to show its progress:

  > *"To get there, plan about $500 a month for Travel & Vacation in Monarch (it plans $300 now). Say so if you'd like its progress shown at check-ins."*
- **No travel category, but the app has goals:** the figures for a goal the traveler can create there:

  > *"If you'd like Monarch to track it, create a vacation goal there: $2,500 by Apr 10, about $500 a month. Tell me its name if you'd like its progress shown here."*
- **Neither:** nothing.

The plugin never sets or moves a budget amount and never creates a goal. The traveler does that in their app.

## Trip savings (travel category first)

**The trip's savings source in the finance app, in this order:**
1. **The traveler's travel budget category:** the enabled category they use for personal trips, such as Monarch's "Travel & Vacation". The agent judges it from the category's name and group rather than matching words. It never picks a disabled or budget-excluded category, or one for work travel. If more than one fits, ask which in one line.
2. **A savings goal the traveler created,** only when there's no travel category.

If the traveler asks by name to track a particular goal instead, use that goal; their word wins. Never offer a goal when a travel category exists.

**Read-only.** The plugin never sets, moves, or rolls over a budget amount, and never creates, edits, links accounts to, or allocates to a goal. Why: the spending file is the one editable copy of the trip's money (`spending-integration.md`). A category plan or a goal target that the plugin set would be a second copy it then had to keep in step, and it would be the plugin's first write to a finance app (`capabilities.md`).

**Linking,** only after the traveler says yes:
- **The travel category:** the affordability digest already carries its ID and name (`travelBudget`). If there was no check this session, run `trip-affordability` in `savings-progress` mode with `kind: category` to find it.
- **A goal:** run `savings-progress` with `kind: goal` and the traveler's words. It returns only the goals whose names match. If several match, ask which in one line. If none match, say so.
- Confirm the source in one line, then record it on the trip's state-file entry: `trip_savings: {app: Monarch, kind: category, id: "…", name: "Travel & Vacation"}`. This is state-file bookkeeping, like `connectors: finance:`. It gets **no `## Sync State` row**, because nothing was written to the app.
- **A legacy `savings_goal`** (written by v1.10.0) is read as `trip_savings` with `kind: goal`, and renamed on the next state-file write.

**Progress line,** from `savings-progress` mode:
- **Category:** *"Trip savings (Travel & Vacation): $1,200 carried over + $300 a month planned ≈ $2,400 by Apr 10, against a $2,500 trip budget."*
  - With no carried-over balance reported, give the planned amounts only: *"Travel & Vacation plans $300 a month: about $1,200 by Apr 10, against a $2,500 trip budget."*
  - With nothing planned and nothing carried over, say exactly that instead of a $0 projection: *"Travel & Vacation has nothing planned before Apr 10 and no balance carried over, so nothing is set aside there yet."* If the agent notes it draws on a shared flexible budget, add that in a few words.
  - The first time, add that the category may also pay for other trips.
- **Goal:** *"Trip savings: $1,200 of $3,500, 1 month behind (Monarch)."*
- **A gap.** If the projection or the goal's target differs from the Trip budget, say so in one line: *"That's $100 short of the $2,500 trip budget. The plugin uses the spending file's figure."* The same for a goal's target date that isn't the departure date.
- **Never change either figure on your own.** The traveler can change the Trip budget by saying so, or the category plan or goal in their app.

**Where it shows.** When asked (*"how are my trip savings doing?"*), and as one line at a check-in on a **future** trip whose state-file entry has `trip_savings`. Never in `/status`, which calls no connector, and never in `/today`.

**Not found** (the category or goal was deleted or renamed in the app): say so once and offer to unlink it, which removes `trip_savings` from the state file. Never reconcile it through Sync State.

**After the trip,** the wrap-up's close-out reminds the traveler they can adjust the category plan or close the goal in their app (`trip-wrapup.md` → `## 5. Close out`). The plugin doesn't.

## Spend so far, during the trip

**When.** Only when the traveler asks (*"how am I doing on budget?"*, *"what have I spent so far?"*) and today falls within the trip's dates. The daily brief never runs it, scheduled or not. If the trip has ended, offer the wrap-up instead.

**Run the read-only `spend-reconciler` agent in `spend-so-far` mode.** Give it the plan file, the spending file, the home currency, the trip dates, today's date in the trip's local time (as `daily-briefing.md` defines it), and the app's name. It returns totals only: road spend by bucket, split into posted and pending, plus booking charges seen in the window, a count of what it couldn't place, and the date of the latest posted transaction.

**Present it in 2–3 lines.** Take the booked total and the Trip budget from the spending file, as the daily brief does:

> *"$2,180 booked + $540 on the road ($45 still pending) = $2,720 of your $3,000 budget, so $280 left for 3 days (about $93 a day; you've averaged $90 a day on the road). Monarch's latest posted transaction is Jun 16, so the last day may be missing."*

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
| Savings link | `trip_savings` on the trip's state-file entry | bookkeeping, after the traveler says yes and confirms the source |
| Spend so far | Nothing | — |

Nothing is ever written to the finance app.
