# Roadmap

## Offline pack (printable itinerary + share copy) — ✅ implemented (2026-12-12, v1.11.0)

Backlog #2, the last open top pick. Since v1.4.0 the itinerary artifact has covered sharing *online*. What was missing was a copy that works with no signal. The maintainer made one by hand for California on Sep 11 (`California_Road_Trip_Confirmations.pdf`): a Dates · What · Confirmation · Details table plus a "Good to know" block. It had two gaps:
- most stays had no address or phone;
- there were no emergency contacts.

Nothing existed that was safe to send a contact at home.

**Decisions.**
- **Two PDFs from one payload** (`/travel-planner:offline`), saved next to the plan:
  - the **traveler copy**: contacts, bookings with confirmation numbers, day by day, good to know;
  - the **share copy**: no confirmation numbers, references, money, access codes or private notes.
- **The pack is a view of the plan.** Gaps are filled into the plan first, under one gate-1 confirmation:
  - a new `## Emergency & contacts` section, from `trip-readiness` in a new `emergency` mode: local numbers, the nearest 24-hour ER per overnight base, embassy when abroad, roadside and insurer lines;
  - addresses, phones and check-in times for stays, in the Bookings Item cell, from `lodging-intel`'s new `contact` fields.
- **Redaction is enforced in code (`generate_offline_pack.py`).** The model is never trusted with it:
  - The share copy is built from a whitelist of fields.
  - Every confirmation, reference and access string is masked wherever else it appears ("(in traveler copy)").
  - A final scan refuses to write a share copy that still contains one.
  - Fields named for passports, IDs, cards, banks or birth dates are refused, and so are strings that look like card numbers (Luhn).
- **No new dependency.**
  - Stdlib HTML, printed to PDF by a headless Chromium-family browser (Edge, Chrome, Chromium or Brave) with a throwaway profile.
  - With no browser, the HTML files are kept to print by hand.
  - ReportLab (which made the hand PDF) isn't installed here and would have been a new dependency.
- **Money:** only amounts due in person, as a labeled snapshot. This is the one narrow exception to "no money in deliverables". No task list.
- **Freshness:**
  - The pack is offered once per trip, within 14 days of departure, and recorded as `offline_pack` in the state file (`declined` sticks).
  - Once made, it's regenerated with any confirmed change to bookings, stays, fixed times or emergency contacts, plus a one-line reminder to replace the phone copy.
- **The plugin never sends, uploads or shares either file.**

**Files.**
- New: `commands/offline.md`, `references/offline-pack.md`, `references/generate_offline_pack.py`.
- Changed:
  - `agents/trip-readiness.md` (emergency mode);
  - `agents/lodging-intel.md` (contact);
  - `itinerary-integration.md` (the Emergency & contacts format, contact details in Bookings, the pack section, the share-copy note under Sharing, the money exception, regeneration under Updating);
  - `SKILL.md` (description triggers, the Step 1 offer, Step 2 regeneration, Step 6, solo travelers);
  - `sync-protocol.md` (`offline_pack`);
  - `task-checklist.md`;
  - `README.md`, `plugin.json`.

**Tests (2026-12-12, on this machine: Edge, Python 3.13).**
- **`--demo`:** both PDFs printed. The demo's confirmation number planted in a day line came out masked in the share copy.
- **California payload,** built by hand from the plan's own words (12 bookings, 11 days):
  - the traveler copy has 4 pages and the share copy 4;
  - an independent grep of the share HTML finds none of the 20 strings: confirmation numbers, trip IDs, amounts due, points, and the registration-card note;
  - the traveler copy has all of them.
- **Planted strings** (a confirmation in a day line, trip IDs in share notes) were masked, 3 of 3.
- **Refusals:** `passport_number` and a Luhn-valid test card in a note both exited 4. A 16-digit Luhn-valid number that *is* a booking's confirmation number is allowed, and masked in the share copy.
- **The backstop** (`_leak_check`) flags a secret in text and inside an href.
- **`--html-only`** keeps both HTML files.

**End-to-end run 1** (headless `claude -p --plugin-dir` on a sandbox copy of the California folder, with confirmations auto-approved; 5.3 min):
- **Agents:**
  - `trip-readiness` (`mode: emergency`) returned 911, the nearest care for all 8 bases, Budget roadside and the Chase benefits line.
    - Where the nearest place is a clinic, it says so: Yosemite and Big Sur list a clinic plus the nearest 24-hour ER, about 1 hour and 50 minutes away respectively.
    - Curry Medical Center got no phone rather than a guessed one.
  - `lodging-intel` (one batched call) filled the address, phone and check-in/out for the 7 stays that lacked them. Where Ocean Suites' times weren't found, it says so.
- **Plan writes:** 8 edits, all additions. `## Emergency & contacts` was placed right after the header, and the contact details went into each stay's line. Nothing existing was changed.
- **PDFs:**
  - Both were written next to the plan as `california-road-trip-offline.pdf` (6 pages) and `-share.pdf` (5 pages).
  - The generator masked 0 strings: the model had kept confirmation numbers out of day lines on its own.
  - None of the 20 secret strings is in the share copy.
- **Findings, fixed in the spec:**
  - The massage's price list was in `detail`, a field the share copy keeps. Now: money belongs in `notes`, which the share copy drops.
  - Day lines were split at every arrow ("~7:30 AM Depart" / "US-395 N"), and a route tip landed between stops. Now: split at the stops, and put notes after them.
  - The car booking came after all the stays. Now: sort by start date.
- **Harness note:** writing `offline_pack` to `.claude/travel-planner.local.md` was refused. Headless `acceptEdits` treats `.claude/` as protected. In an interactive session that write is an ordinary permission prompt.

**End-to-end run 2** (the plan already filled by run 1; 5.9 min):
- **No agents ran** and the plan wasn't changed. The existing `## Emergency & contacts` section and stay contacts were used as they were.
- **The three spec fixes held:**
  - `detail` held only room or flight facts ("not booked yet" for the massage). No money appeared in a field the share copy keeps.
  - The car was listed on its pickup day.
  - Stops kept their roads ("Depart ~7:30 AM via US-395 N to Mono Lake…"), with route and refuel notes after the stops.
- **Printing failed** and only HTML was written. The child session ran the generator through its PowerShell tool, and Edge didn't produce a PDF there. Run 1 printed through Bash, and the same payload printed fine when run directly.
  - Fixed: the warning now gives the reason (exit code and the browser's last error line, a timeout, or a failed start).
  - The spec now says to retry once through the other shell, then fall back to Print → Save as PDF.
  - Checked with a stand-in "browser" that fails: both copies were kept as HTML with the reason in the warning.

**Open.**
- **Uploading the traveler copy to a connected cloud drive** (Google Drive), so it lands on the phone without a manual step. That would be a new capability category plus a gate-2 write of confirmation numbers to a third party. Not in this release.
- **Old plans keep stay contacts in prose.** For example, California's Safari Motor Inn row has its address inside a bullet. The pack reads them, but a plan in the old bullet-list format still benefits from the table conversion.

## Trip savings: travel category first — ✅ implemented (2026-12-05, v1.10.1)

Raised by the maintainer while setting up the v1.10.0 replays: the traveler's own **travel budget category** (Monarch's "Travel & Vacation") is where trip money is usually set aside, so it should come before a savings goal.

**Decisions.**
- **Order:**
  1. The trip's savings source is the travel budget category: a category, or a group with nothing else in it, whose name says travel or vacation.
  2. A goal the traveler created is used only when there's no travel category.
  3. A traveler who asks for a goal by name gets that goal.
- **Still opt-in and read-only.**
  - After an accepted affordability check, one line suggests the monthly amount to plan in the category, and its progress is shown at check-ins only if the traveler says yes.
  - The plugin never sets or moves a budget amount, for the same reason it never creates a goal: the spending file stays the one editable copy of the money.
- **Progress line for a category:** the carried-over balance (if the app reports one), plus the plan for each month to departure, minus this month's spending, against the Trip budget. The gap is stated, never fixed. The plugin says once that the category may also fund other trips.
- **State file:** `savings_goal` becomes `trip_savings: {app, kind: category|goal, id, name}`. A v1.10.0 `savings_goal` is read as `kind: goal` and renamed on the next write.
- **No finance app means no mention.** This now explicitly covers a finance app connected to the account but switched off in the session.
  - **Why:** replay 6, run as a true headless plugin run, listed Monarch among apps to switch on, after reading the account's connectors.

**Files.**
- `agents/trip-affordability.md` (`goal-progress` → `savings-progress`, `linkedGoal` → `savings`, `travelBudget.id`)
- `references/finance-checks.md`
- `capabilities.md`, `SKILL.md`, `sync-protocol.md`, `trip-wrapup.md`
- `commands/checkin.md`
- `README.md` and `plugin.json`

**Replays (2026-12-05, in a cloud session, against the maintainer's real Monarch data).**
- **Setup.**
  - Every Monarch write tool (38) and all of Privacy.com were blocked by session deny rules. The block was confirmed by the denied tools dropping out of the session's tool list.
  - The agent instructions ran as sub-agents. The main thread made no Monarch call.
  - A script then audited each sub-agent's transcript for tool names, intents and dates only, never results.
  - Across 25 Monarch calls in five runs: all reads, every intent generic (`budgeting`, `cash_flow_planning`, `savings_goals`), and no `intent_description`.
- **A separate `claude -p --plugin-dir` run in the cloud** signs in and loads the plugin, but has no connectors at all. So only replay 6 could run as a true plugin run.
- **Replay 6 (no finance app).**
  - The first run asked for a budget with no offer. But it called `ListConnectors`, saw Monarch connected to the account but switched off, and listed it among apps to switch on. That led to the rule fix above.
  - The re-run made no mention of Monarch.
- **Metadata check (no amounts), settling the v1.10.0 open notes:**
  - **Signs:** `GetCashFlow` reports spending as negative and income as positive, so the agent's sign flip is needed.
  - **The category's name:** the travel category is "Travel & Vacation". It sits in "Travel & Lifestyle", a group whose name says travel but which holds five other categories.
  - **A near-miss:** a disabled, budget-excluded "Business Travel & Meals" category would have matched a word search.
  - **Rollover:** `GetBudget` reports carried-over balances (`rollover_amount`, with `available_amount`) only on the current month's line, and leaves out categories with no amount set. `GetCategories` has `has_rollover`.
- **Replay 2 (travel category progress).**
  - The first run found "Travel & Vacation" and returned a projection of $0. In a fixed-and-flex budget, a flexible category with no allocation has nothing planned and draws on the shared flexible budget, so a $0 projection misleads.
  - **Fix:** say "nothing planned and nothing carried over" instead, and note the shared flexible budget.
  - The re-run did exactly that. It also skipped a narrower trip-overspend category, and didn't use the mixed group.
- **Replay 1 (affordability).**
  - **Arithmetic:** it re-checks to within $1 of rounding against the digest's own figures: median, minimum and maximum monthly surplus after leaving out past travel spending, 4 months to departure, and one bill before it.
  - **The goal question.** The first run subtracted a goal's planned monthly contribution, though Monarch reports nothing contributed recently. The maintainer confirmed that amount really leaves every month, by a transfer the app doesn't link to the goal.
  - **Rule now:** subtract the larger of goal plans and recurring transfers to savings or investment accounts, and never treat a goal plan as unfunded because the app reports no contributions.
  - **A gap the first run exposed:** it had to improvise when the median was positive but the high end wasn't. Now any high end at or below 0 means no range and no set-aside.
  - **Privacy:** it had also listed per-month surpluses in its notes, which are now ruled out.
  - **The re-run** returned no range, stating plainly that a typical month doesn't cover the money spoken for plus the bill. It left out per-month figures, and named only the travel category.
- **Not run here:**
  - replays 3–5, which need the California sandbox files and the run-4 benchmark;
  - replay 7, and the plugin's own conversation for replays 1 and 2: the offer clause, the closing line, writing the budget, `trip_savings` in the state file, and no re-offer. All need a plugin run that can see Monarch.

**Open.**
- **Monarch's recurring list didn't show that monthly transfer.** Only the goal's plan caught it. A traveler with a regular investment transfer and no goal would have it counted as free money. A fix would read monthly transfers out of cash flow (`category_type: transfer`). Not done; it needs a rule for telling savings transfers from paying a card or moving money between checking accounts.
- **Headless runs can't write the trip's state file in `.claude/`.** An allow rule didn't change that on CLI 2.1.336. The replay runbook works around it.

---
## Finance app before and during the trip — ✅ implemented (2026-12-04, v1.10.0)

Issue #7, following #6. v1.9.0 used a connected personal-finance app only after the trip. Personal Finance in Claude (Plaid) [can't be used in Claude Code or Cowork](https://support.claude.com/en/articles/18185620-use-personal-finance-with-claude), so a connected app such as Monarch, or a statement export, is how the plugin sees real money. This release adds two read-only checks and settles the savings-goal question.

1. **Affordability, before the trip.** A new read-only `trip-affordability` agent reads:
   - cash flow over the last 6 complete months;
   - non-monthly bills due before departure;
   - other goals' planned contributions;
   - the traveler's own budget line for travel, if there is one.

   It returns **aggregates only**: what's free by departure, and the monthly set-aside to reach it. The traveler picks the figure, and it becomes the Trip budget.
2. **Spend so far, during the trip.** A new `spend-so-far` mode of `spend-reconciler` covers the day before departure through today:
   - road spend by bucket, posted and pending kept apart;
   - booking charges kept apart, because they're already counted at their booked totals;
   - the latest posted date, since finance apps lag.

   It writes nothing; the wrap-up stays the only writer of actuals.
3. **Trip savings goal: linked read-only (option c).** The plugin suggests the figures. The traveler creates the goal in their app and names it, and the plugin reads its progress.

**Decisions.**
- **Opt-in only.** Nothing reads the finance app unless the traveler accepts an offer or asks.
  - The intake offer is one clause in the existing budget question, made only when no budget was given, and never repeated.
  - Spend so far runs only when asked; `/today` and its scheduled runs never read the app.
  - With no finance app connected, the plugin doesn't mention one. This is the one exception to "mention the connect-to-save benefit once".
- **Item 3 is (c), not (b) "create the goal behind gate 2".**
  - **Where the read-only rule comes from.** It was added in v1.9.0. Its recorded reasons: the spending file is the one editable copy of the money; subagents don't write (the Stop hook and gate 2 only see the main thread); transaction text is untrusted.
  - **A goal touches no transaction and moves no money,** but its target would be a second, editable copy of the Trip budget.
  - **Creating one would also need a Stop-hook exemption,** because every `mcp__*` trip-data write needs a Sync State row.
  - **A new goal starts at $0,** so the traveler would still link accounts in the app.
  - **So the plugin never creates, edits, or allocates to a goal or budget.** A linked goal is a `savings_goal` pointer in the state file with no Sync State row. Its progress shows at check-ins on a future trip, or when asked, and a target that differs from the Trip budget is pointed out, never changed.
- **The range comes from the traveler's own data,** with no percentages chosen by the plugin.
  - Low end: the leanest recent month. High end: a typical (median) month.
  - Both are after other goals' contributions and bills due before departure.
  - It counts new money only, plus a linked goal's balance.
- **A travel line in the traveler's budget** (raised in review):
  - its planned amount is **shown, not added** to the range, because it's a share of the same surplus;
  - its past spending is **left out** of the monthly figures, so an earlier trip doesn't make a month look lean;
  - an app category of travel is **supporting evidence only** when the reconciler sorts charges, never enough alone and never a reason to exclude;
  - spend so far is compared only with the spending file's Trip budget, never with the app's monthly travel budget.
- **Privacy:**
  - Affordability figures (income, surplus, goals) stay in the conversation, never in the plan, the spending file, or the artifact.
  - The new agent never returns a merchant, bill, account, or category name other than the travel line's.
  - The finance apps' `intent` field is always generic (`budgeting`, `cash_flow_planning`, `savings_goals`), never `other`, and never carries trip details.
- **The budget-connector docs** now say "budget connector" means a cost-splitting app (Splitwise, Tricount), per the 2026-11-29 decision. `spending-integration.md` had still listed YNAB and Google Sheets.

**Files.** New:
- `agents/trip-affordability.md`
- `references/finance-checks.md`

Changed:
- `agents/spend-reconciler.md` (`spend-so-far` mode, intent rule, travel-category hint)
- `capabilities.md` (Personal finance)
- `SKILL.md` (triggers, intake offer, routes, no finance advertising)
- `daily-briefing.md`, `sync-protocol.md` (`savings_goal`), `spending-integration.md`, `trip-wrapup.md`
- `commands/plan.md`, `commands/checkin.md`
- `README.md` and `plugin.json`

**Not yet run: replays.** They need the maintainer's Monarch sign-in.
- **Setup.** Headless, with `--output-format stream-json`, against a sandbox copy of the California trip, with every Monarch write tool in `--disallowedTools`.
- **Pre-flight.** List the session's `mcp__<server>__*` names and diff them against the block list, since v1.9.0's run 1 blocked the wrong name. Then confirm one read succeeds.
- **The runs:**
  1. **Affordability at intake.** Pass if:
     - there are 0 finance calls from the main thread;
     - intents are generic and descriptions are null;
     - no merchant, bill, account or other-goal names appear;
     - signs are positive;
     - the low and high ends, and the set-aside, re-check offline from the monthly figures;
     - the travel line, if any, is shown and its past spending stated as left out;
     - only the picked figure is written.
  2. **Goal link.** Pass if only `GetGoals` is called, `savings_goal` is recorded with no Sync State row, a mismatch is flagged, nothing is written, and the Stop hook approves.
  3. **Spend so far,** with "today is Sep 26, 2026". Pass if:
     - the window is Sep 19 → Sep 26;
     - Curry Village's installment is counted as a booking charge, not road spend;
     - the buckets are within 1% of run 4's corrected Actuals rows dated on or before Sep 26;
     - none of run 2's non-trip rows appear;
     - the spending file and the plan are unchanged.

     Known gap: a past trip has no pending transactions.
  4. **`/today` with Monarch connected:** 0 finance calls.
  5. **Wrap-up regression** (the travel-category hint reaches it): trip cost within 1% of **$4,958.88**. This also covers v1.9.0's last fixes, which were never re-run.
  6. **No finance app:** intake and `/today` are unchanged, and no app is mentioned.
  7. **Declined offer:** 0 finance calls afterwards, and no re-offer at `/checkin`.

**Open.**
- **Unverified Monarch details:**
  - that `GetCashFlow` signs amounts like `GetTransactions` (about 70% confident);
  - that `GetBudget` reports rollover balances (its schema doesn't say);
  - that the default travel category is "Travel & Vacation" (about 60% confident).
- **Leaving past travel spending out of the monthly figures** is a judgment, about 65% confident it's the better default. It overstates what's free for someone who travels most months.

---
## Post-trip wrap-up — ✅ implemented (2026-11-30, v1.9.0)

Backlog item 3. A finished trip used to get only the Follow-up checklist and the cut-log review. `/travel-planner:wrapup` (and the passed-trip route) now closes it out in five parts, each confirmed on its own:
1. **What it actually cost.** A new read-only `spend-reconciler` agent reads transactions from a connected finance app, or a statement export the traveler gives it. It then:
   - matches each booking to its real charges: deposits, balances, refunds;
   - flags bookings charged a different amount, possible duplicates, and refunds that never posted;
   - sorts the rest of the trip's spending into buckets.
2. **Follow-ups with deadlines.** Refunds to chase, charges to query, insurance claims, receipts for anything reimbursable.
3. **The cut-log pace adjustment.** This moved here from SKILL.md.
4. **A `## Trip summary`** at the top of the plan.
5. **`status: done`.**

**Decisions.**
- **Actuals live in the same spending file,** on a new **Actuals** sheet: one row per transaction, in the home currency as charged.
  - Its formula summary gives buckets, actual against booked, and actual against budget.
  - The Spending sheet gains *Charged* and *Charged vs total* columns.
  - The booked Total is never edited to match a charge; the gap is the finding.
  - Rows merge by key, so re-running after a refund posts duplicates nothing. Hand-typed rows survive, and a bookings-only regeneration carries the sheet over.
- **The finance app is read-only, and it's not the deferred budget connector.** The local file stays the source of truth. The agent never edits, recategorizes or splits a transaction.
  - **Privacy:** it never returns a non-trip transaction, only a count of what it excluded.
- **Cost splitting is still out of scope.** The wrap-up records what the traveler says is owed and by whom, but doesn't compute shares.
- **Deadlines are never invented.** An insurance deadline comes from the policy (found in email) or from the traveler. The ~60-day card-dispute window is stated as "check your issuer".

**Spending script hardening.** Found by running the replay on the real California file, which was a hand-made tracker with a title block above its table:
- **Header row found anywhere.** It's now located within the first 25 rows, headers match loosely (`Amount ($)`, `Status`), and the budget is read from a `Budget` label.
- **Legacy files backed up.** An older layout is backed up as `<name>.before-migration-<date>.xlsx` before migrating.
- **Unrecognized files refused.** A file with no recognizable table raises `UnrecognizedLayout` instead of being silently overwritten. The old code would have dropped every value in that file.
- **Remaining** stays blank, not −total, when no budget is set.
- **Commands embed their reference.** `/today` and `/wrapup` now pull their reference in with `@${CLAUDE_PLUGIN_ROOT}/…`, so the model never has to search for it.

**Files.** New: `agents/spend-reconciler.md`, `references/trip-wrapup.md` and `commands/wrapup.md`. Changed:
- `generate_spending_xlsx.py`
- `spending-integration.md` (`## Actuals`, migration)
- `capabilities.md` (Personal finance)
- `task-checklist.md` (Follow-up)
- `SKILL.md` (passed-trip route)
- `sync-protocol.md`
- `itinerary-integration.md`, `feasibility-integration.md`, `daily-briefing.md`
- `commands/checkin.md`, `commands/today.md`
- `README.md` and `plugin.json`

**Tested.** Script, 2026-11-30, with a stand-in formula evaluator because LibreOffice isn't installed:
- The demo's Actuals total, buckets, beyond-bookings, under-budget and Charged vs total figures all evaluate to the expected values.
- Regenerating, merging (update, add, remove, hand-typed row) and the no-actuals case all behave as designed.

**Replays (2026-11-30 to 12-01).** Headless, against a sandbox copy of the real California trip, reading the traveler's Monarch read-only. Every Monarch write tool was blocked. Four runs; the third was cut off by a usage limit. Benchmark: the traveler's own hand reconciliation of 67 transactions, **$5,007.00**.
- **Run 1 never reached Monarch** (the test blocked the tool name by mistake). It did surface the hand-made spending-file layout the old script would have emptied, which led to the hardening above.
- **Run 2: the main thread read Monarch itself instead of using the agent.** It swept only the trip month and missed every June prepayment. It surfaced non-trip rows such as a Venmo payment to a person and a subscription, and reported $4,590. Fixes:
  - the agent is now mandatory, with privacy and coverage given as the reasons;
  - each booking is searched by vendor over 12 months;
  - personal transfers and recurring charges are excluded rather than sent to review;
  - extras without a base charge are logged as road spend;
  - the sheet gains a **Trip cost** that counts unseen bookings at their booked total.
- **Run 4 worked through the agent:** 49 Monarch reads, $4.26. It found the June prepayments. It caught Curry Village logged at its $232.56 deposit when the total was $465.12 (two installments, not a duplicate), the AC Hotel $416.54-vs-$209 gap, and Budget's $272.53 drop-off charge with an $84.50 refund. It wrote 63 Actuals rows.
- **Run 4 found two real bugs:**
  - **Monarch reports spending as negative,** and those amounts went in unflipped: the sheet summed to −$5,172.61 and showed the trip $9,325 *under* budget. Fix: the sign convention (money out positive) is now stated in the agent, the wrap-up and the schema, and the script refuses a negative trip total.
  - **Companion transfers were left out.** Fix: money that actually moved with a companion now nets against the booking it covers, recorded but never computed as a split.
- **After the fixes,** run 4's rows with corrected signs plus the two companion transfers give a Trip cost of **$4,958.88**, 1% under the $5,007.00 benchmark.
  - Car ($813.76), fuel ($454.76), flights ($189.40) and the card credit (−$221.74) match to the cent, and lodging is within $5.46. AC Hotel nets to $208.27 against $209.
  - The remaining ~$48 is classification: a $130.63 UPS charge the traveler counted and the agent excluded, and tasting fees under Activities instead of Food.
- **Also fixed from the replays:**
  - a plan with no `## Trip summary` gets all five parts;
  - a missing `## Cut log` means no cuts, with nothing reconstructed from prose;
  - a dispute window that has likely closed is framed as asking the vendor;
  - Charge verified lists each installment;
  - the reimbursement question is asked before the agent runs.
- **Considered and kept:** migration still maps a hand-typed `Prepaid` to `paid in full` (the v1.6.0 decision to keep the traveler's own record). The wrap-up's evidence pass then re-derives each status from the charges.
- **Not re-run after the last fixes.** The run-4 data was re-checked offline instead.

---
## In-trip daily briefing (`/today`) — ✅ implemented (2026-11-30, v1.8.0)

Backlog item 1. A trip in progress used to get only scoped enrichment and tasks. Now it leads with a one-screen daily brief, and the brief can re-plan the rest of the day.

**What the brief covers.** In order:
- the day's fixed times, with confirmation numbers;
- the day's stops, with the latest leave time that still makes the day's deadline;
- included meals;
- the weather and sunset;
- a "check before you go" pass: hours for this weekday, and any closure the plan warns about;
- money due in person (from the spending file);
- tasks due;
- tonight and tomorrow.

**Decisions.**
- **No new agent and no new connector.** The brief only puts together what the plan, the spending file and the existing feasibility rules already hold. The main thread runs a few capped searches: weather, sunset, and up to 3 hours or closure checks.
- **Read-only by default.** The brief writes nothing except the state-file status: the first brief inside the trip's dates moves `planning` to `in-trip`.
- **Re-planning is user-picked.** The model rebuilds the rest of the day from now and offers two or three of the smallest fixes in one `AskUserQuestion`. The traveler's pick authorizes the change.
  - Each dropped stop goes into the Cut log, and the day's route order is checked again.
  - Must-do anchors and booked items are never proposed for cutting.
  - The plugin never cancels or rebooks; it says whom to call.
- **New cut reason `weather`.** Rain-driven cuts used to read as `interest`, which would have pushed the wrap-up toward fewer discovery picks. The wrap-up reports `weather` cuts but leaves them out of the pace pattern.
- **Local time decides "today".** "Today" is taken from where the plan puts the traveler, not from the laptop's clock. `tomorrow`, or a date, gives the night-before preview.
- **Morning schedule.** Where a scheduled-task capability exists, it's offered once per trip, either in Step 7's reminder prompt or at the trip's first brief.
  - The time is set in the destination's time zone.
  - The answer is recorded as `daily_briefing` in the state file.
  - A scheduled run asks nothing, re-plans nothing and writes nothing.

**Files.** New: `commands/today.md` and `references/daily-briefing.md`. Changed: `SKILL.md` (description triggers, in-progress route, mid-trip changes, wrap-up, Step 7), `itinerary-integration.md`, `feasibility-integration.md`, `sync-protocol.md`, `reminder-integration.md`, `commands/checkin.md`, `README.md` and `plugin.json`.

**Replay (2026-11-30, headless and read-only).** The replay briefed Sat Sep 26 of the real California plan at 7 AM. It ran 32 turns with 9 searches and cost about $3.
- **The brief caught the night's real problems before they happened.** It found that Brewery Gulch Inn includes a 5:30–6:30 dinner buffet that clashes with the 7 PM Cafe Beaujolais table and with the unbooked massage, and gave the front-desk question to ask.
- **Other catches:**
  - 7:05 sunset against the 7:00 table;
  - Navarro's 5 PM Saturday close as the real limit on a late start;
  - the $25 short-notice fee window had already passed;
  - two overdue tasks, one of them tomorrow's Hwy 1 go/no-go;
  - the coast fuel gap;
  - $162.69 due at Arcata check-out.
- **Re-plan.** The prompt was *"left Arcata at 1:15 PM"*. The replay gave 5 options. Its recommended option dropped Navarro and the massage as `time` cuts and downgraded Beaujolais to dessert as an `interest` cut, which is what actually happened. It printed the Cut log rows and said the plugin wouldn't rebook anything.
- **15 spec gaps it reported, now fixed:**
  - **Blank Includes:** the brief now looks up tonight's lodging only, read-only, and reports it as `[not in plan — confirm at check-in]`.
  - **One search budget** of about 8, in priority order, with drive-time searches for the leave-by estimate.
  - **Lodging check-out** is now a fixed point.
  - **Fee windows** are checked against the briefing time.
  - **"Not in plan"** is said instead of guessing a missing field.
  - **Spending file:** a lookup path, and a fallback when the file can't be opened.
  - **Task triage:** today's tasks first, then tomorrow's, which also go into "do tonight".
  - **Who writes a booking made mid-brief:** the normal capture path.
  - **Dates beat `status`,** and a `done` status is never rewritten.
  - **Day numbering** counts over the trip's dates.
  - **The schedule offer** is skipped with fewer than 3 days left.
  - **`sunset-conflict`** is offered as a re-plan option.
  - **The command** now defers to the reference instead of restating it.
- **Test-harness note.** A prompt piped through stdin didn't expand `/travel-planner:today`, and the installed 1.3.1 copy shadowed the skill. The model found and followed the repo files anyway. The plugin's own Stop hook also adds a turn after the brief, so `-p` captures only that last turn. Capture the run with `--output-format stream-json`.

---
## Existing itinerary pages recognized — ✅ fixed (2026-11-30, v1.7.1)

**The bug.** The California and Hawaii trips both have published pages, but the plugin didn't know about either:
- **Hawaii:** its state-file entry stores the link as `artifact_url`. That's the name used in the pre-v1.4.0 handoff, `HANDOFF_itineraries-as-artifacts.md`, but the plugin shipped `itinerary_artifact`.
- **California:** its entry stores no link at all. The link is only in the plan file's header.

The plugin reads an absent `itinerary_artifact` as "never offered". On the next check-in it would therefore offer a "first publish" for either trip, and could publish a duplicate page.

**Fix.** Before treating `itinerary_artifact` as absent, look for a legacy `artifact_url` key or a claude.ai artifact link in the plan's header. If either exists, record it as `itinerary_artifact` and refresh that page.

**Files.** `sync-protocol.md`, `itinerary-integration.md`, `SKILL.md`, `commands/checkin.md`.

**v1.6.0 replays (2026-11-30, headless, read-only, against the real California plan).**
- **Passed:** lodging 1a–1c (Brewery Gulch overlap with the 7 PM Cafe Beaujolais table, sourced; "Room Only" still yields the dinner; AC Hotel comes back `none found` with no flag). Item 3: Mossbrae is suppressed as `trespass-only`, with McCloud River Falls as the legal alternative. Item 4: hours are checked for the visit's weekday, and closures from recent reviews.
- **Fixes from the replays:**
  - No Includes backfill or overlap check once a trip has fully passed.
  - Guidance for converting a bullet-list `## Bookings` into the table.
  - Best Western and AC Hotels added to `lodging-brands.md`.
- **Also passed:**
  - **Items 5–6, full feasibility pass over all 9 days.**
    - Backtracks carry their cost on the stop's line: Keys View twice +70 min, Boardman +45, Sausalito +95, McWay +50.
    - `sunset-conflict` was caught on 6 days.
    - `service-window-miss` caught Village Grill's 5 PM close and the shoulder-season Pfeiffer Beach gate, and cleared the SFO rental and JetBlue windows.
    - `fuel-gap` was caught for Lee Vining → Valley, the Smith River canyon, and CA-128.
    - It predicted the trip's real cuts (Lappert's, Bixby, the Beaujolais downgrade) before they happened.
  - **Item 7:** with 3 cuts across 3 reasons, the wrap-up reports and proposes nothing. With 4 `time` cuts out of 5, it proposes one `pace_adjustment` ("max 4 planned stops per day") under gate 1, placed at the top level of the state file.
- **Not yet run:** a LibreOffice recalc of the spending file (not installed on the test machine).

**Distribution.** On 2026-11-30 the `claude-plugins` marketplace entry dropped its SHA pin, which had held users at v1.3.1, so it now follows `main`. **A release is now just a `version` bump in `plugin.json` pushed to `main`.** Users get an update only when the version changes, so every user-facing change needs a bump.

---
## Traveler defaults via `userConfig` — ✅ implemented (2026-11-29, v1.7.0)

Intake used to ask for the same facts on every trip: home currency, nationality, dietary needs, and accessibility needs. `plugin.json` now declares them as `userConfig`, plus a new **home airport**, so Claude Code asks once when the plugin is enabled and stores the answers under `pluginConfigs` in the user's settings.

**Decisions.**
- **Five optional `string` fields, with no `default` and no `required`.** Blank means "not set", and the plugin infers or asks exactly as before. A `default: "USD"` would have made "chose USD" look the same as "skipped".
- **No `options`.** It needs v2.1.271, and older versions can't load the plugin at all. The maintainer's CLI was 2.1.260.
- **No `sensitive`.** A sensitive value becomes a placeholder in skill and agent text, so the plugin could never read it. The README says the values are stored in plain text and that any of them can be left blank.
- **Read through `${user_config.KEY}` in `SKILL.md`** (a new `## Traveler defaults` section) and in a short fallback line in `feasibility-check`, `trip-readiness`, and `activity-discovery`. The fallback covers `/feasibility`, `/readiness`, and `/discover` running without the skill loaded. A value the caller passes always wins. Command markdown isn't a documented substitution target, so the commands only point at the fallback.
- **Precedence.** The conversation beats a setting, for that trip only, and a per-trip answer is never written back to settings. Passport expiry is never a setting. Dietary and accessibility settings describe the user, not companions.
- **Origin is new.** For trips with flights, the departure and return airport defaults to the home airport. It's passed to feasibility (outbound and return-day legs) and readiness (getting to and from the airport).
- **`pace_adjustment` stays in the state file.** It's learned from a trip's cuts and is per project; it isn't something the user types in.
- **Placeholder trap.** Prose in substituted files never spells out the dollar-brace syntax, or that text would be substituted too. It says "an unfilled user_config placeholder" instead.

**Files.** `.claude-plugin/plugin.json`, `SKILL.md`, `agents/feasibility-check.md`, `agents/trip-readiness.md`, `agents/activity-discovery.md`, `commands/plan.md`, `commands/feasibility.md`, `commands/readiness.md`, `README.md`.

**Tested (2026-11-29, CLI 2.1.260, headless with `--plugin-dir`).** `claude plugin validate` passes for the manifest, skills, agents, and commands.
- **Unset values** stay as the literal placeholder in both the skill and the agents. The model read all five as not set and asked the full intake, including the new origin question.
- **Set values** (`home_currency: EUR`, `home_airport: DUB`, supplied through a `--settings` file under `pluginConfigs.<id>.options`) were substituted. The other three stayed placeholders.
- **Intake with values set** didn't ask for currency or airport, stated the defaults in one line, and honored a per-trip override (*"flying out of London Heathrow this time"* → LHR for that trip only, not written back).

**Open.** Not yet observed: the enable-time dialog itself. Also unknown: whether an update from a pre-1.7.0 version re-prompts, and whether command markdown is substituted.

---
## California road-trip lessons — ✅ implemented (2026-10-02, v1.6.0)

From the handoff written after the Sep 20–29 California road trip. It supersedes the lodging-amenities handoff (v1.5.0) and carries item 1 forward. Traveler-specific preferences stay in personal memory; everything here is general.

1. **Included amenities, finished.** A priced menu is not evidence a meal costs extra (Brewery Gulch staff said "no breakfast", handed over a priced menu, then didn't charge). Any included meal found by lookup, brand table included, carries `[likely included — confirm at check-in]`, and `lodging-intel` returns a `frontDeskQuestion` that the day-before reminder quotes word for word. The traveler's answer clears or corrects the marker.
2. **Totals vs. deposits, proof of payment.** Curry Village (16Y4WB) was logged at its $232.56 deposit, not its $465.12 total; Brewery Gulch (OVXLYY) was marked "Prepaid" with no charge evidence. `booking-intel` now extracts the total plus `deposit` / `balanceDue` / `balanceDueDate`, an evidence-based `paymentStatus` (`paid in full` · `deposit paid` · `pay at property` · `unknown`), and a charge date and amount only from a receipt. It also returns a `payments` list to settle existing bookings later. The spending sheet gains Deposit, Balance due by, Charge verified, a Balance due (home) formula, and summary lines for balances still to be charged and unverified payments. `deposit paid` creates a verify-the-balance task. **The script now reads existing files by header name**, so pre-1.6 files (`Amount` / `FX→home`, `prepaid` / `due-on-arrival`) migrate on their next regeneration without losing hand edits.
3. **Legal access.** Discovery tags `access: legal | permit | restricted | trespass-only | closed` with a source, suppresses the last two, and offers the nearest legal alternative when the user names one (Mossbrae Falls → McCloud Falls).
4. **Hours for the actual day, plus closure recency.** `hoursOnVisitDay` for the visit's weekday, `hoursSource` / `hoursAsOf`, and a `closureSignal` from the newest reviews. Feasibility tests hours on the weekday and shows each finding's source and age.
5. **Route order and backtrack cost.** Stops are ordered along the direction of travel. A new `backtrack` flag puts the added time on the stop's line (`+50 min round trip, opposite direction`). It re-runs whenever a day's stops change, mid-trip included.
6. **Fixed windows.** New flags `sunset-conflict` (reservation or drive within ~30 min of sunset on a scenic day), `service-window-miss` (airport/rental/ferry service hours vs. the real window, airline cutoffs included), and `fuel-gap` (>~60 mi with no station open that day; chargers for EVs).
7. **Learning from cuts.** Mid-trip drops go into a `## Cut log` with one reason code (`time` · `backtrack` · `interest` · `closed` · `budget`). The Follow-up wrap-up summarizes them and, with 3+ cuts and a clear pattern, proposes one `pace_adjustment` under gate 1. It's saved at the top level of the state file and read by the next trip's intake and feasibility.

**Files.** `agents/booking-intel.md`, `agents/activity-discovery.md`, `agents/feasibility-check.md`, `agents/lodging-intel.md`, `SKILL.md`, `email-integration.md`, `spending-integration.md`, `generate_spending_xlsx.py`, `itinerary-integration.md`, `discovery-integration.md`, `feasibility-integration.md`, `sync-protocol.md`, `task-checklist.md`, `commands/checkin.md`, `commands/status.md`, `README.md`.

**Acceptance tests (from the handoff).**
- (1a) Brewery Gulch replay raises `included-meal-overlap` with a source.
- (1b) A "Room Only" label still yields the included dinner.
- (1c) A chain hotel with no included meals shows `none found` and raises no flag.
- (2a) Curry Village replay logs a $465.12 total and a $232.56 deposit.
- (2b) Brewery Gulch replay logs `unknown` until a charge is supplied.

2a and 2b are **verified against the script**: a formula-evaluating check run on 2026-10-02 passed 26/26, covering the demo totals, both replays, a later charge settling Brewery Gulch, the balance-to-deposit derivation, and migration of a real pre-1.6 file with hand edits. That run had no LibreOffice, so it used a purpose-built evaluator for `IF`/`AND`/`OR`/`SUM`/`SUMIF`/`COUNTIF`; a LibreOffice recalc is still worth one pass. 1a–1c and items 3–7 are prompt behavior. They need a live replay against the trip's plan, which hasn't been run.

---
## Lodging-included meals & amenities — ✅ implemented (2026-09-26, v1.5.0)

**The miss.** California road trip, Sep 26, Brewery Gulch Inn (Mendocino). The plan had a 7:00 PM dinner at Cafe Beaujolais booked. On arrival the inn had dinner ready: its evening wine hour with a light dinner buffet (recently bento boxes) comes with every room rate. The confirmation said rate "Room Only" and listed only "In-house Dining". Hotels.com lists "Free Bento box Dinner", and reviews call the buffet a full dinner, so this was knowable before the reservation.

**Root cause.** Three gaps. `booking-intel` extracts only type, vendor, dates, confirmation number, and amount. Nothing asked what a lodging includes: discovery finds dining to *add*, and feasibility times dining the plan *already has*. And no rule flagged a reservation that overlaps an included meal.

**Fix.**
- **New `lodging-intel` agent** (read-only, `WebSearch`/`WebFetch` allowlist). It is separate from `booking-intel` on purpose: that agent omits `tools:` so it can reach the per-connector email MCP, which leaves its read-only guarantee in prose only, and a web-research job should get a tight allowlist instead. Sources in order: the property's site, then OTA amenity sections, then recent reviews. It never uses the confirmation or rate label. It captures breakfast, evening food with a `mealReplacement` judgment, windows, fees, parking, spa, exceptions, and a source/date/confidence per item. Items supported only by reviews older than ~18 months are marked `(unverified)`.
- **`## Bookings` gains an Includes column.** Blank means not looked up, which is the backfill trigger. `none found` is a real negative. On capture the value rides the capture's own write; backfilling an existing row goes through gate 1. Included meals are also written as timed lines in the day body, so feasibility can place them and the artifact renders them with no extra work.
- **New `included-meal-overlap` flag**, with skip / move / downgrade-to-drinks options. It is **plan-local and runs regardless of trip status**. The rest of feasibility is skipped once a trip is in progress, but this miss happened mid-trip, so the main thread runs the check directly whenever Includes is written, a dining item is added, or a check-in runs.
- **Discovery** doesn't propose a full meal for a slot the lodging includes, and says so up front. **Budget** drops included meals and counts resort fees and parking.
- **Cost tiering (same release).** Chain hotels are predictable from their brand, not free of risk: Drury, Homewood, and Staybridge serve evening food that can replace dinner. So the main thread first matches the property against a static brand-standards table (`lodging-brands.md`), which costs no agent run and no searches. `lodging-intel` (pinned to `sonnet`) runs only for properties the table misses, batched into one run per trip. It starts with one search per property and reads the result snippets, because hotel and booking sites often returned 403 on page fetches during the replay while the snippets carried the answer. Brand values are marked `(brand standard)` at medium confidence.
- **Step 7** offers a heads-up reminder the day before check-in. `/checkin` and `/status` surface included meals for today and tomorrow.

**Files.** `agents/lodging-intel.md` (new), `agents/feasibility-check.md`, `agents/activity-discovery.md`, `SKILL.md` (Steps 1, 2, 7), `itinerary-integration.md`, `email-integration.md`, `feasibility-integration.md`, `discovery-integration.md`, `sync-protocol.md`, `commands/checkin.md`, `commands/status.md`, `README.md`.

**Acceptance tests (from the handoff).** (1) Brewery Gulch replay: OVXLYY plus Cafe Beaujolais at 7:00 PM on Sep 26 gives `included-meal-overlap`, sourced. (2) A "Room Only" label still yields the included dinner. (3) A chain hotel with no included meals gives `none found` and no flag. (4) Included breakfast plus breakfast booked elsewhere flags too. (5) No subagent makes a connector write.

---
## Itinerary artifact by default — ✅ implemented (2026-09-21, v1.4.0)

The itinerary is now published as a **Claude artifact by default** — a live private page on claude.ai, rendered from the markdown plan. The page is a *derived view*; `<dest>-itinerary.md` stays the source of truth.

**What an artifact actually is, since it drove every decision below.** Not a local render: Claude Code uploads the page to Anthropic's servers and hosts it at a private claude.ai URL that updates in place. `.md` is a supported source type, so the plan file *is* the page — no second rendering to drift. Availability is narrow (Pro/Max/Team/Enterprise, `/login` claude.ai session, Anthropic API provider, no CMEK/HIPAA/ZDR, CLI ≥ 2.1.183 or desktop ≥ 1.13576.0; off in Agent SDK / GitHub Action / MCP contexts), and when it fails Claude writes a local HTML file or declines — hence the `unavailable` state rather than a retry every session.

**The privacy gate is the substantive addition.** A travel itinerary is confirmation numbers, lodging addresses, and the exact dates a home sits empty. Claude Code prompts before a publish in Manual and Accept-edits modes, but **Auto mode's classifier can approve it with nothing shown to the user** — so a plugin defaulting to publish would silently ship that payload offsite. The plugin therefore confirms the first publish per trip in its own words, naming what is uploaded and where; the recorded URL doubles as the record of that consent, so refreshes don't re-ask. Sharing stays the user's action — the plugin never widens an artifact's audience.

**Why a view and not a replacement.** Making the artifact the itinerary was considered and rejected — the same call, for the same reason, as the rejected full-externalization of the spending tracker. It would blind the Stop hook (which reads `## Sync State` out of the plan file), break the `plan_file` pointer and the `*-itinerary.md` project scan that the returning-user flow depends on, and cut the three-way ID join between `## Bookings`, Sync State, and the spending file. Artifacts also don't persist as project files across sessions, which is precisely what the returning-user story needs. Presentation was worth having; durability wasn't worth trading for it.

**The discipline is the one already in the repo.** Generated, labeled, never hand-edited — same rule as the spending CSV snapshot, written after the docx-drift incident (a dropped task stayed in the exported docx while seven newer tasks were missing). Concretely: one page per trip refreshed in place, carrying the day-by-day body and `## Bookings` but never a money table, never a task checklist when a task connector is connected, and never `## Sync State`. A user edit to the page is treated as an import — surfaced, confirmed under gate 1, written into the markdown, then refreshed. Refresh runs at checkpoints rather than on every change (a styled page costs real output tokens), tightening to every confirmed change once the page has been shared — a stale page someone else is reading is worse than none. The spending file is named as plain text, never a link: an artifact is a single page with no relative links, and a viewer off the traveler's machine can't open it.

**Migration.** Trips predating this default have no `itinerary_artifact` in their state-file entry; that absence is the trigger. The offer is made **once** in the returning-user path and the answer recorded either way — an identifier if rendered, `declined` if not. A decline is permanent and never re-offered, the same durability rule as a declined booking, and changes nothing else about the trip. Migration never touches `plan_file`, the markdown, the spending file, or any sync row.

**Files.** `SKILL.md` (Step 1 returning-user, Step 2), `itinerary-integration.md` (new `## The itinerary artifact` section; artifact named in both deliverables rules; re-render folded into `## Updating`), `sync-protocol.md` (`itinerary_artifact` state-file field + its three states), `hooks/hooks.json` (rendering an artifact is explicitly not a connector write), `README.md`, `commands/plan.md`, `commands/status.md` (read-only: no render, no offer).

**Relation to backlog #2.** This substantially covers *Shareable / printable itinerary export*: artifacts are private until shared and shareable from the page header, which is exactly the "share the itinerary with a contact at home" case the backlog item was written for. Still open: the **offline pack** — an artifact is a hosted page, so it is precisely the wrong medium for the traveler who has no connectivity, which is the remaining half of that item and now the more interesting half. *(Closed in v1.11.0 by the offline pack.)*

**Tested (2026-09-21).** Plugin loads clean under `claude --plugin-dir` on CLI 2.1.250 — all 8 commands, the skill, and all 4 agents register; hook JSON valid. The publish path itself is **not** verifiable from an API-key session (no Artifact tool is exposed without a `/login` claude.ai session), so the availability fallback is exercised but the happy path is not. Worth one signed-in run before relying on it.

---

## Spending file: mixed-currency + adversarial-review fixes — ✅ implemented (2026-06-23, v1.2.0)

Follow-up to the v1.1.0 spending-file work, after an adversarial best-practices review (the review workflow's verify stage was lost to a monthly spend limit, so the 22 raised findings were adjudicated inline). Confirmed fixes shipped:

- **Mixed-currency support (new).** The spending sheet gained `Currency` + `FX→home` + `Amount (home)` (formula) columns. Each booking keeps its **native** amount + currency (preserved, always visible); Total / Remaining / Still-due sum the **home-currency** column via `=IF(OR(native="",rate=""),"",native*rate)`. Home currency comes from intake (default USD); Claude fills FX rates via WebSearch at capture, user can override. Replaces the earlier "single currency, out of scope" limitation — international trips need this.
- **Runtime execution guidance.** `spending-integration.md` now tells Claude *how* to run the generator: resolve it via `${CLAUDE_PLUGIN_ROOT}`, ensure `openpyxl`, invoke with the Bash tool.
- **Recalc reframed.** "Mandatory recalc-validation" → "recommended pre-flight": every spreadsheet app recalcs on open, so users always see correct totals; the step is a dev-time formula-error check. The `soffice` command now converts into a **temp dir** so it can't overwrite the canonical file.
- **Generator hardening.** Dynamic formula ranges / summary position (no 200-row ceiling); amounts + rates coerced to numbers (unparseable → blank, not silent 0); missing `id` errors loudly; ID-keyed preservation now covers native amount, FX rate, and budget.
- **Drop-row mechanism spelled out.** Cancel/orphan/refund = remove from `## Bookings` and regenerate (preserving other inputs by ID), not a hand-deleted xlsx row.

Dismissed as false positives (verified inline): a "points + due-on-arrival" double-count (single-enum prevents it), falsy-id / re-add resurrection (IDs never reused), and README "recalc on edit" (true of live formulas). The hand-entered-booking-vs-Stop-hook gap is a pre-existing by-design limitation (the hook only guards connector writes), not a regression.

---

## Spending tracker → standalone XLSX (hybrid) — ✅ implemented (2026-06-22)

The spending tracker moved out of the markdown plan into a standalone **`<dest>-spending.xlsx`** with live formulas (Total `=SUM(E2:E200)`, Remaining `=Budget−Total`, Still-due `=SUMIF(…,"due-on-arrival",…)`), generated by `references/generate_spending_xlsx.py` (openpyxl). Fixes two real-session pains from `USER_STORY_spending-tracker-spreadsheet.md`: totals hand-recomputed on every amount change (drift-prone), and the money table duplicated into a `.docx` that went stale.

**Hybrid model.** The xlsx owns the money; the plan keeps a lightweight `## Bookings` identity list (ID · item · confirmation # · payment-status) as the dedup/hook/agent anchor, plus a one-line `## Spending` summary + pointer. Two data types, one source each — booking *identity* in the plan, *money* in the spreadsheet. (Full externalization was considered and rejected: it would blind the Stop hook, which can't read an xlsx, and scatter the confirmation-# dedup anchor.)

**Decisions recorded.** Format = XLSX via a documented openpyxl script — the most reproducible/portable path (pure-Python, deterministic, no proprietary or first-party-skill dependency); CSV can't hold formulas, ODS loses on reader fidelity (Numbers) + generator maturity (odfpy). openpyxl writes formula *strings* only (no cached results) → **mandatory recalc-validation** (LibreOffice headless, or Google Sheets recalc-on-open) before any total is quoted. Regeneration preserves user-edited Amount/Budget inputs **by ID**. Payment-status dimension (prepaid / due-on-arrival / points) + a "still due in person" subtotal. The connector-aware source-of-truth rule is **written** (a future budget connector becomes canonical and demotes the local file to a labeled mirror) but its **build is deferred** to "Budgeting & Cost Splitting" below.

**Files.** New `references/spending-integration.md` + `references/generate_spending_xlsx.py`; `itinerary-integration.md` (`## Spending Tracker` → `## Bookings` + `## Spending` + `## Spending in deliverables`); rewired `sync-protocol.md`, `email-integration.md`, `discovery-integration.md`, `feasibility-integration.md`, `SKILL.md`, the three agents, and the Stop hook (now checks the `## Bookings` row + that the spending file was updated, not an amount it can't read). *(Historical entries below predating this change still say "Spending Tracker" — that was accurate when written.)*

---

## Export gate retired → main-thread AskUserQuestion (v0.9.3)

The PreToolUse **export-gate hook** (which returned `ask` so the harness showed a native approve/deny prompt — gate 2) has been **removed**. In Cowork the hook's `ask` did not reliably render a native prompt: it intermittently surfaced the hook's reasoning as a `PreToolUse` error and *blocked* the write, worst for **batched** writes (notably `add-reminders`), nondeterministically (see `BUG_PROMPT_export-gate-no-native-prompt.md`). The root cause is the harness's `ask`→native-prompt path — worth an upstream report; the plugin can't fix it.

**Gate 2 is now confirmed in the main thread via a native `AskUserQuestion`** — one prompt per batch, user selects which items to export — which renders reliably and fixes the batch case. The Stop **sync-back check** hook is unchanged (and removing the PreToolUse hook also drops its per-write latency). Trade-off: gate 2 is now prose-driven (the main thread must remember to ask) rather than hook-mechanical — but the hook version was *actively blocking confirmed writes*, so this is strictly more functional. The `ask`-based gate cases in the verification checklist below are superseded.

---

## v0.7.0 Pre-Release Verification — ✅ complete (2026-06-23)

> **Verified live by the maintainer.** All active (non-superseded) cases pass: the Stop hook registers at session start and fast-path-approves non-travel sessions, blocks-then-approves an unrecorded export without looping, and the S1–S6 decision cases resolve correctly; gate-2 `AskUserQuestion` confirmation works for single and batch writes. The export-gate (`G*`) cases remain only as history — that hook was retired in v0.9.3.

The sync-back check hook is prompt-based and relies on a few runtime behaviors worth verifying once with `claude --debug` — ideally on a Windows machine. *(The export-gate hook was retired in v0.9.3 — see above; its `ask`/matcher checklist items below are superseded.)*

- [ ] The sync-back hook registers at session start (`/hooks` shows it; no schema errors) *(was "both hooks" — only the Stop hook ships since v0.9.3)*
- [x] ~~The PreToolUse matcher fires on a real connector write … and does NOT fire on reads~~ — **SUPERSEDED (v0.9.3):** the PreToolUse export-gate hook and its matcher were removed; gate 2 is now a main-thread `AskUserQuestion`.
- [ ] In a non-travel session, the Stop hook resolves via the fast-path allow with no visible friction
- [x] ~~Gate flow works end-to-end: unconfirmed export → deny → confirm → retry → allow~~ — **SUPERSEDED (v0.9.3):** gate 2 no longer uses a hook deny/retry; it is a native `AskUserQuestion` in the main thread.
- [ ] Stop hook blocks when an export was made but not recorded in Sync State, and approves after recording (no block loop)
- [x] ~~write tools whose names don't start with a matched verb (e.g. `project-move`) bypass the gate~~ — addressed by **P0-2** below (matcher broadened; `project-move`, Notion, camelCase now caught). Re-verify the broadened matcher against real connectors during `claude --debug`.

### Prompt-hook decision tests

The hook prompts are LLM-evaluated, so their *logic* needs scenario testing, not just registration testing. Run each scenario below by feeding the hook's prompt text plus a short synthetic transcript to a model (or spot-check during `claude --debug`) and confirm the decision. **Every case must resolve to exactly one decision — a hook that returns "insufficient evidence" or any non-answer is a failure by itself.** These cases each pin a behavior a real session broke.

**Stop hook (sync-back check):**
- [x] **S1 — plugin meta-session** (a dev/review/support chat that discusses plan files like `tokyo-itinerary.md` but makes no connector write) → **approve**. *(Regression: this exact case returned "insufficient evidence" before the activation/decision fix.)* ✅ **Validated live 2026-06-20** on a roadmap/verification session — approved correctly, but the rationale drifted into self-reference because the transcript quoted the hook's own prompt verbatim; condition 1 hardened to treat quoting/testing/verifying the hook as discussion (`hooks/hooks.json`).
- [ ] **S2 — unrelated non-travel session** → **approve**
- [ ] **S3 — connector write made and recorded** in `## Sync State` → **approve**
- [ ] **S4 — partial write**: exported, plan *body* updated, but Sync State rows omitted → **block** *(the P0-1 case the temporal proxy used to wave through)*
- [ ] **S5 — export made, nothing recorded** → **block**, then **approve** after recording (no loop)
- [ ] **S6 — compacted history**: writes clearly happened, recording unconfirmable → **block once** with re-read instruction, then **approve** on retry (anti-loop holds)

**Gate 2 confirmation — main-thread `AskUserQuestion` (replaces the retired export-gate hook, v0.9.3):**
- [ ] Before a connector export, Claude presents a native `AskUserQuestion` naming what will be created and in which app, and exports only the selected items — verified for a **single** write and a **batch** (e.g. several `add-reminders` in one prompt; the case the old hook `ask` broke).
- [ ] No connector write happens without that confirmation, unless the user directed it in their own words.

*The `ask`-hook G-cases below are SUPERSEDED — the export-gate hook no longer exists. Kept for history:*

**PreToolUse gate (export gate) — superseded:**
- [ ] **G1 — plugin meta-session** where a matched write tool fires → **allow** (activation excludes discussing/developing the plugin)
- [ ] **G2 — active-trip travel export with no prior chat confirmation** → **ask** (v0.7.2 gate never denies; the native prompt is where the user declines if unwanted)
- [ ] **G3 — unrelated write** (groceries to Todoist) mid-travel-session → **allow**
- [ ] **G4 — ambiguous/compacted** — no clear trip active → **allow** (fast-path 1)
- [ ] **G5 — active trip, travel connector write** → **ask** (native harness prompt appears; user approves → write proceeds; user denies → write blocked)
- [ ] **G6 — active trip, auth/auth-completion write** → **allow** (fast-path 2)
- [ ] **G7 — approval via AskUserQuestion**: user selects proposed items in a multi-select → native ask prompt appears → user approves → **allow** *(architectural fix for field incident P0-5: gate no longer attempts to detect AskUserQuestion results, which are not visible to a prompt hook)*
- [ ] **G8 — terse confirmation**: Claude proposes specific writes, user replies "do it" → native ask prompt appears → user approves → **allow** *(architectural fix for field incident P0-5)*
- [ ] **G9 — no deadlock**: a write the gate blocked (user denied the ask prompt), or one not yet made, must not cause the Stop hook to block the turn *(field incident P0-5 — Stop hook already handles this correctly)*

---

## v0.7.x Hardening — Review Findings (prioritized)

Whole-plugin review after the v0.7.0 refactor (consistency, workflow, and hook-correctness lenses, each finding adversarially verified). 16 issues, deduplicated and ranked. Fix **P0** before promoting v0.7.0 to users; **P1** are logic gaps that break advertised behavior; **P2** are honesty/polish. Each item cites the file to change.

### P0 — Correctness bugs  ✅ all fixed — P0-1–4 from the review, P0-5 from a field incident (v0.7.2: architectural fix)

**P0-1 · Stop-hook fast-path approves unrecorded exports** *(bug; found independently by all 3 lenses)* — ✅ **fixed:** approve-condition 2 now keys on whether trip-data writes *happened* this session (not plan-edit recency), with an explicit note that a later plan edit does not imply the rows exist — so the row-existence verification always runs.
`hooks/hooks.json` Stop prompt, approve-condition 2 keys on *recency* ("no connector writes since the plan file was last updated"), not *content*. The most likely failure — Claude updates the plan body but omits the `## Sync State` rows in that same or a later edit — makes the condition literally true, so the deep check that looks for rows never runs. This defeats the exact invariant the hook exists to enforce (`sync-protocol.md`: "an export is not complete until its row exists"). *Fix:* approve only if every connector write this session already has a matching Sync State row (and no approved imports are unwritten); delete the "since the plan file was last updated" clause.

**P0-2 · Matcher silently bypasses real connector write tools, including the whole Notion connector** *(bug)*
`hooks/hooks.json` matcher requires a verb token *immediately* after `mcp__<server>__`, ending in `[_-]` or end-of-string. It misses `notion-create-pages`/`notion-update-page` (product-prefixed — the flagship itinerary connector named in `capabilities.md`, so Step 2 Notion export is 100% un-gated), `project-management` (verb mid-name), and camelCase (`createEvent`). README promises confirmation "before Claude writes to any connected app" — deterministically false for these. Wider than the `project-move` note already in the checklist. ✅ **fixed:** matcher now tolerates an optional product-name prefix (`[a-z0-9]+[_-]`) and a camelCase continuation (`[_A-Z-].*`); regression-tested against 20 real write tools (all match, incl. the 7 former bypasses and now `project-move` too) and 17 read/auth tools (all excluded). Tradeoff: a few non-write names like `settings_update` now match, but the prompt's fast-path allow absorbs them — a handled false-positive beats a silent bypass.

**P0-3 · Decline rule erases the remote ID that suppression depends on** *(bug)*
`sync-protocol.md` Decline rule writes Connector/Remote ID `—` for *all* declines, including connector-sourced ones where both are known. Next-session dedup is remote-ID-keyed, so a declined Todoist task or calendar event reappears, caught only by fuzzy title match. Breaks the "✅ Resolved in v0.7.0" guarantee. ✅ **fixed:** the Decline rule now keeps the source Connector + Remote ID for connector-sourced declines (`—` only for email/user-surfaced items), the Dedup rule suppresses on a remote-ID match against a `declined` row, and the example table shows both forms.

**P0-4 · Gate sync-debt clause is unscoped and exemption-free** *(bug)*
`hooks/hooks.json` PreToolUse "ADDITIONALLY DENY … earlier connector writes … never recorded" (a) doesn't restrict "earlier writes" to trip data, so an allowed unrelated write (e.g. groceries to Todoist mid-session) becomes phantom debt that false-blocks the next user-directed travel export; (b) lacks the Stop hook's exemptions (user declined recording; plan file missing), so it deadlocks against them. ✅ **fixed:** the clause now scopes debt to writes "OF TRIP DATA," and exempts unrelated writes, user-declined recording, and a known-missing plan file — mirroring the Stop hook's exemptions.

**P0-5 · Gate false-denies a user-confirmed write; deadlocks with the Stop hook** *(bug; field incident, BUG_REPORT_travel-planner-export-gate.md, 2026-06-11)*
A returning user approved 4 Todoist tasks twice — an AskUserQuestion multi-select, then a plain-text "do it" — and the export gate denied the `add-tasks` write 4 times with the generic gate-2 reason, then the v0.7.0 Stop hook trapped the turn (approved tasks "unwritten"). Root cause (confirmed): prompt-type PreToolUse hooks receive only event-specific JSON (`tool_name`, `tool_input`, `transcript_path`) — not the conversation inline. AskUserQuestion results and recent user messages live in the transcript file, which a prompt hook cannot open. Two prompt-wording fixes (v0.7.0 and v0.7.1) both failed for this reason. ✅ **fixed (architectural):** the gate no longer attempts to detect confirmation from the conversation. Instead it returns `ask` for any active-trip travel write — the harness surfaces a native approve/deny prompt, which *is* the confirmation mechanism. Fast-path allows (non-travel session, unrelated write) are unchanged. The ADDITIONALLY DENY sync-debt clause was removed from the gate; the Stop hook is the sole enforcer of that invariant and has better context to do so. The Stop-hook deadlock is still prevented by P0-1 (only *writes that happened* are debt; a gate-blocked write never happened).

### P1 — Logic gaps that break advertised behavior  *(7 of 7 fixed)*

**P1-1 · Intake phase is invisible to the ledger and the gate before the plan file exists** *(gap; merges two findings)*
The first-time flow surfaces email confirmations *before* the plan file is created (`SKILL.md` Step 1), but the decline rule writes to a Sync State ledger that doesn't exist yet, so an intake-time decline evaporates and re-surfaces next session. Same root cause: the gate's fast-path keys on plan/state-file artifacts existing, so the entire intake phase isn't recognized as a travel session. ✅ **fixed:** first-time intake now writes the state file as soon as the destination is known, and the plan-creation step seeds `## Sync State` with `declined` rows for anything declined during intake (`SKILL.md` Step 1/Step 2 + a Decline-rule note in `sync-protocol.md`). The activation half was already addressed by the hook-prompt rewrite (hooks reason about real connector writes, not file artifacts).

**P1-2 · Single-slot state file orphans concurrent trips** *(gap)*
`sync-protocol.md` state file holds one `active_trip` and "starting a new trip overwrites it." A second concurrent trip destroys the first's pointer, status, and connector choices, and nothing instructs scanning the project for other `*-itinerary.md` files — yet the README sells multi-trip return use. ✅ **fixed:** the state file is now a `trips` list with an `active_trip` pointer (new trips append, never overwrite); Step 1 resolves ambiguity from the list and scans the project for `*-itinerary.md` before declaring nothing found.

**P1-3 · Calendar reminders are required and forbidden at once** *(gap)*
`reminder-integration.md` says create a calendar reminder alert for "visa application"; `calendar-integration.md` forbids calendar events for prep reminders, naming "apply for visa" verbatim. A calendar-only user at the reminders step gets contradictory instructions and may refuse or hedge. ✅ **fixed:** `calendar-integration.md`'s whitelist/ban is now scoped to Step 5 itinerary export, with an explicit Step 7 exception allowing a user-confirmed `rm`-type reminder alert as a calendar event when calendar is the chosen reminder capability. Also addressed the related preference-forcing problem: when more than one reminder-capable connector is connected, the workflow now **asks the user which to use for reminders** instead of picking a default (`reminder-integration.md` "Choosing the capability", `SKILL.md` Step 7, `capabilities.md`), recording the choice in the state file. *(Step numbers updated 2026-06-20 for the new Step 4 Readiness: itinerary export→5, calendar-reminder exception→7, reminders→7.)*

**P1-4 · Sync State `pending` status has no lifecycle** *(gap)*
`sync-protocol.md` defines and exemplifies `pending` but no recording rule ever produces or clears it, so deferred or mid-batch-failed exports have no path — and the Stop hook's "no approved changes left unwritten" can block with no rule to satisfy. ✅ **fixed:** added a Pending recording rule to `sync-protocol.md` (write `pending` on deferral/failure, clear to `synced` on successful export, and a cross-session pending row must be re-confirmed before export).

**P1-5 · Scheduled-task reminders have no valid Connector value** *(gap)* — ✅ fixed (Option 2)
A session-capability reminder isn't an app, but Sync State requires a human app name. ✅ **fixed:** in-session scheduled-task reminders are now explicitly **exempt from the Sync State ledger** — noted in the plan body instead; only reminders set in a connected app (calendar/task app) get an `rm` row (`reminder-integration.md`, `sync-protocol.md` Recording rules, `SKILL.md` Step 5). Residual (accepted): `create_scheduled_task` still matches the export-gate verb pattern, so it draws a native `ask` prompt — benign under the v0.7.2 ask-gate (the user confirms, and Step 5 confirms each reminder anyway). Suppress later with a gate fast-path for in-session capability tools if the extra prompt proves annoying.

**P1-6 · Post-trip route skips reminders** *(gap)*
The returning-user route sends a passed trip to Step 4 only; deadline-bound Follow-up tasks (insurance claims, rental returns) never get reminder offers. ✅ **fixed:** the post-trip route now runs Steps 6 *and* 7 scoped to the Follow-up checklist, and Step 7 explicitly scopes passed trips to deadline-bound Follow-up tasks (`SKILL.md` Step 1 routing + Step 7). *(Step numbers updated 2026-06-20: Schedule→5, Tasks→6, Reminders→7 to accommodate new Step 4 Readiness.)*

**P1-7 · Stop-hook blind spots: compaction and user veto** *(gap; merges two findings)* — ✅ fixed
(a) No compaction guard — the gate fails closed on truncated history, but the Stop fast-path *approves* on the same blindness, ending a turn with unrecorded exports invisible. (b) Condition 3 lets the user veto recording, breaking the ledger invariant with no recovery path. ✅ **partly fixed:** compaction guard added to the Stop prompt (block-once + re-read instruction; the anti-loop rule prevents a second block). This work also fixed a related flaw caught while testing the hook live — **both hooks over-triggered their "active travel session" detection on mere discussion/reading/development of the plugin** (a plugin-dev or support session looked like a live trip), and the **Stop prompt could return a non-decision** ("insufficient evidence in transcript") instead of approve/block. Both hooks now lead with "did a real connector write of trip data actually happen this session," explicitly exclude discussing/developing/supporting the plugin, and the Stop prompt is forced to resolve to exactly one decision with a default-approve on residual doubt. ✅ **now fully fixed:** a recording-veto leaves a minimal `untracked` Sync State row (new status; item + connector + remote ID, no Spending Tracker row, no day-by-day detail) — it honors "don't track it in my plan" while giving reconciliation the remote ID it needs so the connector item isn't re-surfaced as new next session.

### P2 — Honesty & polish  *(5 of 5 fixed)*

**P2-1 · GUI/computer-use connectors bypass both hooks** *(gap)*
Apple Calendar/Reminders/Things on Desktop are driven via computer-use, whose tool names never match `mcp__`. The README overclaimed "before Claude writes to any connected app." ✅ **fixed:** the README and `hooks.json` description are scoped honestly to MCP connectors (with a note that screen-driven apps fall back to the prose confirm-first rule), and `sync-protocol.md`'s "never work around a hook" rule now states that non-MCP write paths (screen, browser, shell) are gate-2 prose territory, not mechanically gated.

**P2-2 · "No-op instantly" overstates hook cost** *(improvement)*
Both hooks are prompt (LLM) evaluations; the Stop check runs at the end of *every* turn in *every* enabled session. ✅ **fixed:** `hooks.json` description and README now say the hook "resolves via a fast-path allow," and the README notes the small per-turn cost and that infrequent travelers can disable the plugin between trips. *(Updated by v0.9.3: only the Stop hook remains — the README and this note now describe one hook, not two.)*

**P2-3 · `task-integration.md` missing the state-file recording line** *(improvement)*
Two of three sibling integration files tell Claude to record the chosen app in the state file; `task-integration.md`'s multiple-apps sentence didn't. ✅ **fixed:** added the recording clause to `task-integration.md` and to the central multiple-tools rule in `capabilities.md`.

**P2-4 · Dangling plan-file pointer has no handler** *(gap)* — ✅ fixed
The regenerate fallback only fired when *both* the plan file and state file were missing; state-file-present-but-`plan_file`-path-dangling had no instruction. ✅ **fixed:** `itinerary-integration.md`'s Updating fallback now splits into two cases — state file missing (scan the project per Step 1, else ask to regenerate/start fresh) and **state file present but `plan_file` unresolved** (surface it explicitly, scan for a renamed/moved `*-itinerary.md` and repoint, else ask to regenerate or supply the file — noting lost decline/sync history can't be recovered). No silent proceed on a dangling pointer.

**P2-5 · Export gate behavior inside subagents** *(gap)* — ✅ closed by constraint (Option A)
Original concern: PreToolUse fires inside subagents where the parent's approval isn't visible, so the old deny-gate false-blocked a delegated approved export; and the Stop sync-back hook doesn't fire for subagents, so a subagent's connector writes wouldn't be recorded. The v0.7.2 ask-gate already removed the false-deny half (the gate no longer detects confirmation). ✅ **closed:** `sync-protocol.md` now codifies that **connector writes happen in the main thread only — subagents are read-only with respect to connectors** (they read and report; the main thread exports and records). That moots both halves at once: no subagent ever trips the gate, and none needs SubagentStop recording. Re-open only if a future feature genuinely requires a subagent to write to a connector — at which point: verify `ask`-in-subagent with `claude --debug` and add a SubagentStop mirror.

---

## ~~Skill Review (Pre-Release)~~ ✅ Archived

All concerns resolved through v0.3.0. Architecture settled on a single orchestrating skill with a plan-centric source of truth, connector-agnostic bidirectional sync, and explicit confirmation gates on all Claude-initiated changes.

---

## Booking Intel Agent — ✅ implemented (widened to cancellations)

Email booking discovery is now a dedicated **read-only** agent (`agents/booking-intel.md`) instead of inline prose. It was widened past the original additive-only scope to also surface **cancellations / changes** — which, together with main-thread connector reconciliation, closes the subtractive-reconcile gap (cancelled bookings, deleted/orphaned connector items). It returns a structured, plan-aware digest; the **main thread** reconciles and commits through the gates.

### What it does

Given the plan + trip context, it scans email once and returns:

```
{
  missing:   [ { type, vendor, dates, ref, emailRef } ],   // valid, not yet in plan
  flagged:   [ { type, vendor, dates, issue, emailRef } ], // incomplete or payment-rejected
  cancelled: [ { type, vendor, dates, planItem, emailRef } ], // cancellation/change of a plan item
}
```

### Division of responsibility

- **Agent (read-only):** the noisy inbox pass → the digest above. Extracts only booking fields + a light source ref; never reads full bodies; never writes email/plan/connector.
- **Main thread:** reconciles and commits — adds `missing` (gate 1), handles `flagged`/`cancelled`, and does the **connector-side subtractive check** (diff each `synced` row against the live connector → `orphaned`), proposing every change and confirming before writing.

### Done (this build)

- ✅ `agents/booking-intel.md` — read-only agent; `tools` omitted so it can reach the connected email MCP (whose tool names are per-connector), with read-only enforced by the prompt.
- ✅ `SKILL.md` Step 1 — invokes the agent (returning + first-time) and adds main-thread subtractive reconciliation; propose-then-confirm (gate 1) before any write.
- ✅ `references/email-integration.md` — reworked to the agent digest + per-state main-thread handling (incl. `cancelled`).
- ✅ `references/sync-protocol.md` — added `cancelled` and `orphaned` statuses + the Cancellation & orphan recording rule; Spending Tracker recalcs on cancel/orphan.
- **No SubagentStop needed** — the agent makes no writes (read-only-subagent constraint); the main thread + its gates cover all commits.
- ✅ **Validated (2026-06-14)** against the real connected Gmail + the booked California plan: dedup correctly skipped all 8 already-synced confirmations, scoped out unrelated trips, did **not** false-flag Airbnb "free cancellation policy" boilerplate as a cancellation, invented nothing, and stayed read-only (`missing`/`flagged`/`cancelled` all empty — the plan was fully reconciled). Caveat: the inbox had no genuinely-missing or cancelled item for this trip, so the positive-surface path is inferred, not yet directly observed.

---

## Itinerary Feasibility Check (pre-booking pacing review) *(High priority)* — ✅ implemented & validated

From a field user story (`USER_STORY_travel-planner-feasibility-check.md`): a 9-day California road trip was fully booked before anyone checked whether the day-to-day schedule was physically realistic. A later drive-time review found a "sightseeing" day that was really a ~7–8.5 h transit day (Joshua Tree → Yosemite), a compressed coast leg (Mendocino → Big Sur), a departure-day backtrack past the airport, and a geographically inconsistent lodging label. Because everything was booked, these could only be *managed*, not *fixed*. The check must run **before** booking, while rebalancing nights and base towns is still cheap.

### What it does
On a draft itinerary, estimate per-leg **travel time by mode** (drive/flight/train/ferry — door-to-door, so a short flight still counts its airport + transfer overhead), per-stop time, and **meals as first-class time costs** (detour to/from each eatery measured against the through-route + a dining-duration block by venue type), then flag: over-packed travel days; **meal-inclusive over-packed days** that a travel-only model missed; "sightseeing" days that are really transit; rushed or under-used stops; geographically inconsistent lodging / departure-day backtracks; and **hard-deadline misses** (lodging check-in cutoffs, timed reservations) tested against the meal-inclusive timeline. Every finding carries a confidence level + sources and at least one concrete rebalancing option, framed as still-cheap-to-change. *(2026-06-14: generalized drive→all modes; meals + hard-deadline checks added.)*

### Where it runs
Its own **Step 3**, after the itinerary is drafted (Step 2) and before Steps 5–7 (scheduling, task sync, reminders) generate booking-type commitments — never only after bookings are confirmed. (Originally shipped as a sub-paragraph of Step 2, which caused real runs to order it *last*, after task sync and calendar export; promoted to a first-class gating step to fix the ordering.) Auto-run for any trip with inter-stop travel — road trips, and multi-destination trips by car, flight, train, or ferry; offer it (lighter: intra-day/transfer feasibility) for single-base city breaks. For a returning user whose trip is already booked, still run it but frame findings as *manage-only* — and note that pre-booking is the right time.

### Data source (pivotal constraint — verified this session)
There is **no maps/routing/directions connector** available, and the only distance-ish tool (Uber `get_estimates_between_two_locations_claude`) is unusable here — immediate-ride-only, refuses future dates, returns a booking widget. So estimates come from **WebSearch/WebFetch** (typical travel times by mode — drive/train/flight/ferry, with citations) — preferred, and it satisfies the "sources + confidence" criterion — falling back to model geographic/transport knowledge flagged **low confidence** when search is unavailable or inconclusive. If a routing connector is added later, the agent should prefer it.

### Why an agent
Like the Booking Intel Agent, this is noisy multi-step work (per-leg searches, threshold checks, geo reasoning). A dedicated **Feasibility Check Agent** absorbs the noise and returns a clean structured digest. It is **read-only** (reads the plan; makes no connector or plan writes), so it needs no Stop/SubagentStop sync-back hook. Reusable as a standalone `/check` command.

Output schema (sketch):
```
{ days: [ { date, label,
    legs: [ { from, to, mode, travelTime, distanceMi (if driving), confidence, sources[] } ],
    meals: [ { venue, venueType, detourMin, diningMin, confidence, sources[] } ],
    dayTotal, deadlineCheck (when the day has a hard cutoff/reservation),
    flags: [ { type: over-packed-travel | over-packed-day | mislabeled-transit | rushed-stop | underused-stop | geo-inconsistent-lodging | departure-day-backtrack | deadline-risk, detail, confidence, sources[] } ],
    rebalanceOptions: [ string ] } ],
  overallVerdict, confidence }
```

### Thresholds (defaults, tunable in the reference file)
Heavy travel day > ~5 h door-to-door; effectively-transit > ~7 h (a single flight often lands here once airport overhead + transfers count). A "sightseeing"/activity label whose travel time dominates usable daytime → mislabel. A day whose *full* budget (travel + activities + meals) exceeds usable daytime → over-packed-day (the meal-aware check). Hard deadlines (lodging check-in cutoff, timed reservation) tested against the meal-inclusive timeline → deadline-risk. Dining defaults: popular sit-down ~75–90 min, standard ~60, casual ~30–45, tasting ~120; meal detour measured vs the through-route. Stop time below a typical minimum for the stop type → rushed; a marquee destination with far more time than planned use → under-used. Lodging far from the day's activity cluster, or routing that backtracks past the destination/airport → geo-inconsistent / backtrack.

### Changes required
- ✅ Added `agents/feasibility-check.md` — read-only agent (Read/Grep/Glob/WebSearch/WebFetch), inputs, output schema, WebSearch-with-citations + low-confidence fallback. *(Flat `agents/<name>.md` — that is the auto-discovered convention; a nested `agents/<name>/AGENT.md` would NOT load.)*
- ✅ Added `references/feasibility-integration.md` — leg definition, flag types, thresholds, rebalancing patterns, manage-vs-fix framing.
- ✅ `SKILL.md` — its own **Step 3** gating Steps 5–7 (trip-type gated; skipped for in-progress/passed trips; agent hand-off; resolve or accept findings before proceeding). Schedule/Tasks/Reminders renumbered to Steps 5/6/7 to accommodate new Step 4 Readiness.
- ✅ `references/task-checklist.md` — folded the check into "Finalize daily itinerary," ahead of Preparation booking tasks.
- ✅ README — pre-booking feasibility note.

### Definition of done — ✅ met (validated 2026-06-13)
Validated live (WebSearch) against a pre-booking draft of the California trip (`Projects/Travel/california-road-trip-prebooking-draft.md`): the agent independently surfaced all four documented problems — Sep 21 Joshua Tree → Yosemite transit-day (mislabeled sightseeing), Sep 27 Mendocino → Big Sur compression, Sep 28 departure-day backtrack (flagged must-fix), and the inconsistent Ukiah lodging — each with a confidence level, cited sources, and concrete rebalancing options, while correctly passing the genuinely-fine days. Minor cosmetic nit observed: the verdict miscounted "8 days" for a 9-day trip (findings all correct).

**✅ Validated (2026-06-14, live WebSearch):**
- **Multi-modal (v0.8.2)** on a Europe flight+train+ferry draft (`Projects/Travel/europe-multimodal-draft.md`): the agent inferred each leg's mode, counted door-to-door — the Avignon→Athens day at ~8–9 h (get-to-airport + international overhead + air + the +1 h timezone shift + airport→city) and the Piraeus→Santorini ferry at ~7 h+ schedule-bound — and flagged the right transit/over-packed/deadline days while passing the fine ones.
- **Meals + hard deadlines (v0.8.3)** on a California draft (`Projects/Travel/california-meal-deadline-draft.md`): **Sep 20** correctly flagged `deadline-risk` on three stacked walls (Keys View sunset, Pappy & Harriet's last-seating + wait, the 9:30 PM front-desk cutoff) once meal time was counted; **Sep 26** correctly confirmed the vineyard-tasting → drive → 7 PM-reservation timeline as feasible. No false flags on fine days.

---

## Activity & Dining Discovery Agent + Adversarial Feasibility Loop + Readiness Agent — ✅ implemented

A read-only agent that, given the trip's destinations, dates, and the traveler's preferences/context, searches **broadly** for events, activities, and dining and surfaces them for the user to pick from — turning a thin baseline itinerary into a rich one without Claude guessing what the user wants.

### What it does
Reviews the plan's preference signals — trip type, who's traveling (solo/couple/group/family + kids' ages), pets, stated interests, budget, and each day's destination and dates — and runs broad WebSearches for:
- **Events** happening *during the trip dates* at each destination (concerts, festivals, sports, exhibitions, seasonal happenings).
- **Activities & attractions** (sights, tours, outdoors, neighborhoods) matched to the traveler context.
- **Dining** (notable spots, local specialties, reservation-worthy places), scaled to budget and group.

Surfacing is deliberately **broad** — a wide net across categories and price points. Each candidate carries name, type, when/where, a one-line why-it-fits, rough cost, and a source + confidence. The agent is **read-only**: it returns candidates as data and never writes the plan or books.

### Surfacing & selection (native multi-select)
The main thread presents the candidates back as **one or more native multi-select prompts** (AskUserQuestion, `multiSelect: true`) — e.g. one per category (Events / Activities / Dining) or per day — so the user ticks exactly what they want. Selected items are added to the itinerary (gate 1), placed on appropriate days, and flow downstream: **dining picks feed the Step 3 feasibility check's meal-time math, dated events become fixed anchors the feasibility check respects**, and reservation-worthy picks become tasks (Step 6 — Tasks). Reservation booking tasks are plain Tasks, not Readiness items; Readiness owns preparedness (packing/visa/insurance/gear).

### Where it runs
In **Step 2 (Itinerary)**, after the baseline plan exists and before **Step 3 (Feasibility)** — so the feasibility check sees the enriched plan (chosen activities + meal time + dated events), not a skeleton. Re-runnable on request ("find me more to do in X"). Steps renumbered: Schedule→5, Tasks→6, Reminders→7 to accommodate new Step 4 (Readiness).

### Why an agent
Broad, multi-category, date-bounded search is noisy; a dedicated agent absorbs it and returns a clean categorized candidate set — same pattern as Booking Intel and feasibility. Read-and-report (per the connector-writes-main-thread-only rule, P2-5), so no SubagentStop hook.

### Changes required
- Add `agents/activity-discovery.md` — inputs (plan + preferences + dates/destinations), broad-search instructions, the categorized candidate output schema, read-only.
- Update `SKILL.md` Step 2 — after the baseline, invoke the agent, present native multi-select(s), add selections (gate 1), then proceed to Step 3.
- Add `references/discovery-integration.md` — preference signals to use, category coverage, date-bounding for events, how candidates map to plan items/tasks, and the multi-select presentation pattern (how to chunk so the user isn't overwhelmed).
- README + this ROADMAP.

### Open questions — ✅ all resolved
- **Chunking:** one prompt per category (Events/Activities/Dining); sub-chunk by day when large. See `references/discovery-integration.md`.
- **Dedup:** name/vendor + dates vs plan items and `declined`/`untracked`/`cancelled`/`orphaned` rows; deselection ≠ decline (no ledger row). See `references/discovery-integration.md`.
- **Budget:** surface above-budget options flagged (`overBudgetFlag: true`); never silently omit. Feasibility flags trip-level overruns. See `references/discovery-integration.md`.

### What was built (2026-06-20)
- **`agents/activity-discovery.md`** — read-only; broad categorized candidate search; full per-candidate schema incl. opening hours, time-validity, suitability, availability urgency, gear/permit tags; dedup + re-run freshness; targeted re-discovery mode for the loop.
- **`agents/trip-readiness.md`** — read-only; post-loop prep derivation; sole-emitter-of-prep-actions contract; maps each feasibility constraint to a prep task with lead time + reminder date.
- **Expanded `agents/feasibility-check.md`** — adds `weather-risk`, `budget-risk`, `safety-risk`, `legality-risk`, `route-risk`; daylight/usable-daytime; time-validity; budget completeness; party-scaled pacing; constraints-not-prep contract; `color: red`.
- **`references/discovery-integration.md`** + **`references/readiness-integration.md`** — full integration guidance for both new agents.
- **`SKILL.md`** — Step 1 intake additions (interests/pace, must-do anchors, nationality, dietary/accessibility); Traveler Context expanded; Step 2 Discovery invocation; Step 3 adversarial loop (2-round cap, regression guard, advisory-not-blocking); new Step 4 Readiness; Schedule/Tasks/Reminders renumbered 5/6/7.
- **Step-ref updates** in `feasibility-integration.md`, `calendar-integration.md`, `reminder-integration.md`, `sync-protocol.md`, `README.md`.

---

## Slash Commands — ✅ implemented (2026-06-23, v1.3.0)

Explicit entry points as flat `commands/*.md` files alongside the auto-triggering skill, for users who prefer direct invocation over the description-match trigger.

*Full-flow entry points:*

| Command | Intent | Hands off to |
|---|---|---|
| `/travel-planner:plan` | Start a new trip from scratch — first-time intake → baseline plan | `travel-workflow` first-time path |
| `/travel-planner:checkin` | Returning-user check-in — reconcile connectors/email, surface what changed | `travel-workflow` returning path |
| `/travel-planner:enrich` | Run the adversarial discovery↔feasibility loop — enriched-but-realistic | discovery + feasibility loop |

*Single-purpose (one agent / read-only), mirroring the one-command-per-agent shape:*

| Command | Intent | Hands off to |
|---|---|---|
| `/travel-planner:scan` | Standalone inbox scan — new confirmations/cancellations | `booking-intel` agent |
| `/travel-planner:discover` | Surface events/activities/dining as a pick-list | `activity-discovery` agent |
| `/travel-planner:feasibility` | Realism check — pacing/weather/budget/safety/legality/route | `feasibility-check` agent |
| `/travel-planner:readiness` | Prep checklist — visa/vaccinations/insurance/packing/gear | `trip-readiness` agent |
| `/travel-planner:status` | Read-only snapshot — days to go, booked vs. left, budget remaining | plan + spending file (no writes) |

Each is thin: a `description` + `argument-hint`, `$ARGUMENTS` pass-through, and a hand-off to the right workflow entry point or agent — no logic duplicated from `SKILL.md`. Auto-discovered from `commands/` (no `plugin.json` change), same as the flat `agents/`. `:discover` surfaces options; `:enrich` adds *and* vets them in the adversarial loop.

*Post-release review (v1.3.1, minimally-parallel 2-agent pass):* tightened `:status` (booked-vs-outstanding wording — `## Bookings` is confirmed-only — plus a missing-plan fallback), `:feasibility` (passes the spending-file **path** + budget value, matching the agent contract), and `:scan` (no-plan fallback). The rest verified accurate.

---

## Budgeting & Cost Splitting *(deferred — no quality connector available)*

> **Deferred (2026-06-23).** The native marketplace has no budgeting/cost-split connector worth integrating yet (no solid Splitwise / Tricount / YNAB / Trail Wallet MCP), so the connector build stays parked until one lands. There's little point wiring import/export against a connector that doesn't exist.
>
> **Already delivered (v1.1.0–v1.2.0)** and covering the everyday need without a connector: the standalone-XLSX spending file does local budget + **multi-currency** spend tracking with live formulas, the one-source-of-truth principle, and a connector-aware source-of-truth rule (written, build deferred). `spending-integration.md` already partly satisfies the planned `budget-integration.md`.
>
> **Remaining when a quality connector appears:** wire that connector (import/export sync), cost-splitting for groups, and the traveler-type behaviors below.
>
> **Re-checked 2026-11-29: still deferred.** The decision is to build this only with **cost splitting**; budget tracking alone isn't worth a connector, since the spending file already does it.
> - The connector directory has no Splitwise, Tricount, or YNAB connector.
> - **Orla** is the only listed one with shared expenses ("who owes whom"). It's a full personal-finance app, which is a lot to ask a travel group to adopt.
> - **PocketSmith** is budgets only.
> - **Splitwise** is reachable only through third parties: Composio's hosted connector, or community servers that need a Splitwise API key. All are unofficial.
> - Monarch Money, a budgets and transactions app, was considered as a proof-of-payment source and dropped, because it has no splitting.
>
> Revisit when Splitwise or Tricount ships an official connector.
>
> **2026-11-30 (v1.9.0):** the post-trip wrap-up now reads transactions, read-only, from any connected finance app, Monarch included. It uses them as proof of payment and to measure actual spend. That's separate from this item: the finance app doesn't become the source of truth, and nothing is split. Cost splitting stays deferred on the same terms.
>
> **2026-12-04 (v1.10.0): still deferred, and narrowed in writing.**
> - **Meaning.** "Budget connector" means a **cost-splitting** app: Splitwise or Tricount. YNAB and Trail Wallet, named below before the 11-29 decision, are budget-only, so they no longer qualify.
> - **Docs.** `spending-integration.md` and `sync-protocol.md` now say this.
> - **The finance app's role.** v1.10.0 adds opt-in affordability and spend-so-far checks on a connected finance app, read-only. It never becomes the source of truth, and the plugin never creates a goal or budget in it.

Add a cost-splitting app as an optional connector. Especially valuable for groups. The travel plan is the natural home for budget tracking — the connector syncs spend data in and out.

### Connector support
Splitwise, Tricount — detect what's connected, use it if available, skip silently if not. (YNAB and Trail Wallet were listed here until the 2026-11-29 decision tied this item to cost splitting.)

### Behavior by traveler type

| Traveler | Behavior |
|---|---|
| Solo | Offer for spend tracking against budget; don't push it |
| Couple | Light value — spend tracking only |
| Group | Surface prominently; cost splitting is a core need |
| Family | Useful for spend tracking; splitting less relevant |

### What it should do
- On first session: if a cost-splitting app is connected, offer to set up a trip budget and shared expense tracker; add a budget line to the travel plan
- On return sessions: import new expenses from the connected app into the plan; flag anything that looks unaccounted for
- For groups: suggest splitting setup early in the Preparation phase before money starts moving

### Changes required
- Add budgeting as a capability in `SKILL.md` (alongside Calendar, Itinerary, Task management, Email)
- Add a `references/budget-integration.md` reference file
- Add traveler-context-aware budgeting tasks to the relevant phases (Define for budget-setting, Preparation for splitting setup)
- Update the README

---

## GitHub Release Packaging *(deferred — redundant with the marketplace flow)*

> **Deferred (2026-06-23).** Distribution is via the `claude-plugins` marketplace, which pins `travel-planner` to a commit SHA — that already does delivery + version pinning, and is how users actually install. A `--plugin-url` zip would be a second, *inferior* path (raw-zip installs don't auto-update), add a third version source-of-truth to keep in sync, and require cutting real git tags/Releases we don't currently make. Revisit only if there's demand for offline/air-gapped installs. The cheap sliver if ever wanted: just start cutting git tags + GitHub Releases (skip the zip Action).

Attach a `.zip` of the plugin directory to each GitHub release so users can install a specific version via `--plugin-url` without going through the marketplace update cycle. Useful for version pinning and offline installs.

### Changes required
- Add a GitHub Action that zips the plugin directory and attaches it as a release asset on each version tag

---

## Backlog — candidate features *(surfaced 2026-06-23, not scheduled)*

Ideas worth considering next. Curated to fit the existing architecture — nothing here needs a connector that doesn't exist (the lesson from the deferred Budgeting item). Ordered by value-for-effort.

### Top picks — build on existing pieces, no new connector

1. ✅ *Implemented in v1.8.0, see the top of this file.* **In-trip daily briefing (`/today`)** — *highest-value gap.* The workflow detects an in-progress trip but does little with it. A daily briefing assembles today's plan, the local forecast (WebSearch), today's reservations + hard deadlines, what's "due in person" (from the spending file), and anything time-sensitive — plus light re-planning when something slips. All inputs already exist (plan, spending file, feasibility logic, WebSearch, scheduled-task capability for a morning push). Turns the thin "trip in progress" branch into a real mode; pairs with a `/today` command.
2. ✅ *Implemented in v1.11.0 (`/travel-planner:offline`), see the top of this file.* **Shareable / printable itinerary export (+ offline pack)** — *partially addressed in v1.4.0: the itinerary now renders as a Claude artifact by default, so there is something to look at and share. The printable/PDF file and the offline pack remain open.* Solo travelers are told to "share the itinerary with a contact at home." Generate a read-only itinerary (clean PDF/doc) using the same "generated, labeled, never-hand-edited" principle as the spending CSV. Extend to an **offline pack**: itinerary + key confirmations + emergency/embassy info bundled for offline use (connectivity is already a readiness category).
3. ✅ *Implemented in v1.9.0, see the top of this file.* **Post-trip wrap-up / expense reconciliation** — the Follow-up step is thin. Reconcile the spending file's actuals vs. budget, surface insurance-claim windows (partially there), prompt for receipts, and produce a short trip summary. Closes the trip lifecycle; builds on the spending file + Follow-up checklist.

### Worth considering — medium value, cheap

4. **Calendar-conflict detection on schedule** — when exporting trip dates, flag clashes with existing calendar events ("a work meeting overlaps your outbound flight"). Uses the calendar read the plugin already does.
5. **Document tracker** — close the gap between readiness saying "get a visa" and whether it's actually in hand: track passport/visa/insurance/tickets with obtained-status + expiry, surfaced pre-departure. A checklist in the plan (or a file/drive connector if present).
6. **Trip cloning / templates** — reuse a past trip's shape for a similar new one (the state file already tracks multiple trips). Pure QoL.

### Lower / more ambitious

7. **Scheduled disruption monitoring** — weather/advisory changes mid-trip via scheduled tasks + WebSearch. High value but more moving parts; flight-status would need a connector that doesn't exist.
8. **Carbon footprint estimate** — feasibility already has legs + modes, so an emissions estimate is cheap, but niche.

*(Cost-splitting and reservation automation are connector-dependent — see the deferred Budgeting & Cost Splitting item.)*

---

## Email Declined-Item Suppression — ✅ resolved (v0.7.x)

The v0.7.0 Sync State ledger resolved the common case; the v0.7.x review found two holes, **both since closed in `sync-protocol.md`'s Decline rule**: connector-sourced declines now **keep the source Connector + Remote ID** as the suppression key (**P0-3**), and a decline during first-time intake — *before the plan file exists* — is remembered and written as a `declined` row when the plan is created in Step 2 (**P1-1**, also reflected in `SKILL.md`'s first-time-user flow). Suppression is durable in both paths: reconciliation checks Sync State before surfacing, and a `declined` row suppresses re-surfacing permanently unless the user asks.

---

## Integration file review — ✅ closed

The v0.7.x review above covered cross-file consistency and connector behavior (P1-3, P2-3, P2-4 in particular). The remaining scoping question — which Admin items apply when a city break is also international — is resolved: **international takes precedence**. A city break that crosses a border gets the full Admin section (passport, visa, insurance, health entry), same as any international trip; trip type doesn't reduce the Admin requirement. Updated `references/task-checklist.md` city-break row (2026-06-20).
