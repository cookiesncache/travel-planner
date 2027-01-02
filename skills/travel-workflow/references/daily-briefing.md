# Daily Briefing

The in-trip mode. During a trip, the traveler gets one short brief per day: what's on, what's fixed, the weather, money due in person, and what tonight needs. When the day slips, the rest of it gets re-planned. It runs from `/travel-planner:today`, at the start of any session during a trip (`intake.md` → `### 4. Route by trip dates`), and optionally on a morning schedule.

Everything it needs is already in the plan, the spending file, and the feasibility rules. The brief **assembles** what the plan holds. It doesn't re-plan the trip, and it never runs the full feasibility or discovery pass.

## Which trip, which day

- **Trip.** Pick it as `which-trip.md` describes, with the briefing day in place of today. **Dates decide whether a trip is in progress; `status` is only bookkeeping.**
- **Day.** Use today in the trip's **local time**, meaning where the plan puts the traveler that day, not the machine's clock. A time-zone change or a red-eye can put "today" on a different plan day than the laptop thinks. `tomorrow` or an explicit date briefs that day instead, which is the night-before preview.
- **Day numbering** runs over the trip's dates as the plan header states them. It does not count pre-trip days the plan also lists, such as a night near the airport before the trip proper.
- **Trip not in progress:**
  - **Starts within 7 days:** brief day 1 as a preview, headed with the countdown. Give a forecast only if the date is within forecast range.
  - **Further out:** say so in one line and point to `/travel-planner:status`.
  - **Passed:** say so and offer the wrap-up (`/travel-planner:wrapup`).
- **Status bookkeeping.** If the briefing day falls inside the trip and the state file still says `status: planning`, set `status: in-trip` and mention it in one line. It's the same kind of status write as `done` at wrap-up (see `sync-protocol.md`). Never rewrite a `done` status; brief by the dates and mention the mismatch in one line. A scheduled run skips the write (see below).

## What the brief contains

Keep this order. Leave out any section that is empty. The brief is read on a phone in a parking lot, so aim for one screen, use clock times, and skip narration.

**Expected but not in the plan.** When a field the brief needs isn't recorded, such as a check-out time, a check-in window or a phone number, write *not in plan*. Don't guess it. Spend a search on it only when something today depends on it, for example a late arrival against a check-in cutoff.

1. **Header.** For example: `Day 7 of 9 · Thu Jun 18 · Cedar Cove → Port Haven`. Name where they wake up and where they sleep tonight.
2. **Fixed today.** List the day's hard points in clock order: lodging check-out, timed reservations, tour starts, check-in cutoffs, rental pickup or return, and flights. Put the confirmation number from `## Bookings` on each item that has one.
   - **Still to book.** A booking still marked as a placeholder or "call to book" whose slot is today goes here, with the phone number.
   - **Fee and cancellation windows.** Check every window the plan records (short-notice fee, free cancellation, deposit cutoff) against the briefing time, and say when one has already passed or will pass today. For example: *"You're inside 24 hours, so booking now adds the $15 short-notice fee."*
3. **The day.** List the stops in driving order, carrying over the plan's backtrack notes (`+X min round trip`) and cut-if-late markers.
   - When the day has a hard deadline, build the meal-inclusive timeline (`feasibility-integration.md` → `## Hard deadlines`, `## Meals`).
   - Then give the **latest leave time** that still makes the deadline: *"Leave by 11 to make the 6:30 PM table; the lighthouse is the first thing to drop if you're late."*
   - Use the plan's own leave-by note when it has one. Otherwise get the drive times from a connected maps app, or estimate them with cited searches from the search budget below. Say that the time is an estimate.
4. **Included meals.** List any included meal tonight and tomorrow morning, with its window. If the value still carries `[likely included — confirm at check-in]`, give the question to ask the front desk.
   - If a dining item today falls on a meal the lodging includes, raise `included-meal-overlap`. This is plan-local, with no search needed (`feasibility-integration.md` → `### Included lodging meals`).
   - **Tonight's lodging has a blank Includes value, or the plan has no Includes column at all.** Look it up for **that one property only** and report it without writing it:
     1. the brand table (`lodging-brands.md`);
     2. failing that, one search.

     Mark what you find `[not in plan — confirm at check-in]`, run the overlap check against it, and note that `/travel-planner:checkin` backfills the rest under gate 1. A blank value is exactly where a "Room Only" inn turns out to serve dinner, so never stay silent about it.
5. **Weather.** Give today's forecast for each place the day covers, citing the source and when it was issued. Use a connected weather app first, and a search if there is none.
   - Name any outdoor or weather-sensitive stop at risk, with a concrete swap: an indoor alternative, or a better-forecast day it could move to.
   - Give the sunset time when the day has a sunset stop, a scenic drive near dusk, or a reservation near sunset.
   - **A reservation or drive within about 30 minutes of sunset** on a scenic or coastal day is a `sunset-conflict`. Say so in one line, and offer the fix (viewpoint at sunset, dinner after) as a re-plan option. Nothing is written unless the traveler picks it.
6. **Check before you go.** Report the current status with its date, using discovery's weekday-hours and closure-recency rules (`discovery-integration.md`). For example: *"Coast road north of Port Haven: still closed as of Jun 17 (state road map), so the lighthouse is out; the harbor museum is open."* Check, in this priority order:
   1. any open warning the plan carries for today's or tomorrow morning's route, such as a road or fire closure, a pass that may close, or a gate;
   2. a stop whose closing time the day's timeline depends on;
   3. other stops whose hours for **this weekday** aren't in the plan, or that the plan marks "call to confirm" or "hours not posted".
7. **Money due in person.**
   - **Where to read it.** Find the spending file from the state file's `spending_file`, otherwise from the file the plan's `## Spending` section names. If there is no spending file, or it can't be opened in this session, use the plan's `## Spending` line. Say that's the source, and give the date the line was last updated.
   - **What to list:**
     - `pay at property` rows for a lodging checking in or out today, with the amount in the native currency and the home currency;
     - any `Balance due by` date that falls today or tomorrow;
     - the remaining budget, in one line.
   - **Never read a finance app here.** The spend-so-far check (`finance-checks.md`) runs only when the traveler asks, never as part of the brief, and never in a scheduled run.
8. **Tasks due.** List open tasks in the plan's `## Tasks` that are due today or overdue. Put them in this order:
   1. tasks that today's plan depends on;
   2. tasks that tomorrow depends on, which also go in "do tonight" below;
   3. everything else.

   For example: *"Check in for JAL 123: opens 24 h before."* If a task app is connected, read it for status, read-only.
9. **Tonight and tomorrow.**
   - Tonight: the lodging check-in window and address.
   - Tomorrow: the first commitment and the leave time it implies.
   - Anything to do tonight: an online check-in, a tomorrow-critical task from section 8, filling up before a `fuel-gap` stretch, booking a walk-in-only dinner's waitlist early, or packing the car for an early start.

**Search budget.** Keep the whole brief to about 8 searches:
- weather: one per place the day covers;
- sunset: one;
- drive times for the leave-by estimate: up to two;
- check before you go: up to three, in section 6's priority order;
- tonight's Includes lookup: one.

If the budget runs out, list what wasn't checked rather than skipping it silently.

## Re-planning when the day slips

**Trigger.** The traveler says they're behind, a stop is closed, the weather turned, or they're done for the day. The brief can also trigger it by finding something: a closure, rain on the outdoor stop, or a deadline the day can no longer make.

1. **Rebuild the rest of today from now.** Ask for the current location and time in a few words if you don't know them. Lay out the remaining stops, the meal blocks, and the day's hard deadlines.
2. **If it no longer fits, propose the smallest change that does.** Show each option's new leave and arrive times.
   - Drop or shorten the lowest-value stop first, starting with cut-if-late markers.
   - Reorder to remove a backtrack.
   - Swap an outdoor stop for an indoor one. For a swap, you may run `activity-discovery` scoped to today, passing the constraints to preserve.
   - Never propose cutting a must-do anchor or a booked item.
3. **Ask once** (`sync-protocol.md` → `## How to ask`). Offer two or three options plus *Keep the plan as is*. The traveler's pick authorizes the plan change (gate 1).
4. **Apply it.**
   - Strike each dropped stop through in its day and add a `## Cut log` row with its reason code (`itinerary-integration.md`). Late means `time`, shut means `closed`, and rain or cold means `weather`.
   - Re-run the route-order check for the day. This is one of the in-progress exceptions in `feasibility-integration.md` → `## When the check runs`, not a full feasibility pass.
   - Refresh the itinerary artifact if one exists (`itinerary-integration.md` → refresh cadence).
5. **A booked item the day can't make** (a reservation, a tour) **is never cancelled or rebooked by the plugin.** Say whom to call, with the number and any cancellation terms the plan records.

Re-planning touches only today and, if a cut stop moves, the day it moves to. It writes no connector. To push a changed time to the calendar, use `/travel-planner:checkin`, which applies gate 2.

## What the brief writes

**The brief itself writes nothing** except the `in-trip` status bookkeeping. It never writes the spending file or any connector.

Things the traveler reports during the brief are user-directed changes, written by the usual rules:
- **A cut:** see re-planning above.
- **A booking they just made:** the capture write in `itinerary-integration.md` → `## Bookings`: the plan, `## Bookings`, the spending file, and `## Sync State`.
- **A front-desk answer about an included meal:** the Includes update in `reminder-integration.md` → `## Included-meal heads-up`.

## Morning briefing on a schedule

**If the trip lives in a shared folder** (`/mnt/project-files/`, as in Claude Duet), scheduled runs can't open the plan. The offer below still applies, but create and renew the briefings as `briefing-copies.md` describes.

When a scheduled-task capability is available (`reminder-integration.md`), **offer once per trip** to run the brief each morning of the trip. Make the offer in Step 7's reminder prompt for an upcoming trip. Otherwise make it at the first brief run for the trip, but only when 3 or more trip days remain. With fewer left, skip it and don't record anything.

- **Time and zone.** Default to 7:00 AM **at the destination**, and confirm the zone. A schedule set in home time fires at the wrong hour on the road.
- **Confirm before creating.** Ask, naming the time, the dates it runs, and what it does, and create it only on a yes. Name the trip in the schedule's instructions, so that a run never has to work it out. It's a write outside the plan, so it gets the same explicitness as gate 2.
- **End date.** Bound the schedule to the trip's dates where the capability allows. Otherwise tell the user how to stop it, and have the last day's brief remind them.
- **Record the answer** on the trip's state-file entry: `daily_briefing: "07:00 JST, Sep 12–20"` or `daily_briefing: declined`. Never re-offer after `declined`. Like scheduled-task reminders it isn't a connector, so it gets no `## Sync State` row.
- **A scheduled run has no one to answer.** It produces the brief and stops:
  - no questions;
  - no re-planning;
  - no writes, including the status bookkeeping.

  If it finds a conflict, it says what it found and that the traveler can reply to re-plan.
