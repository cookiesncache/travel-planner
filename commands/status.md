---
description: A read-only snapshot of the trip — days to departure, what's booked, what's still ahead, and budget remaining.
argument-hint: [optional: which trip]
---

Show a **read-only snapshot** of the current trip — make no changes, write nothing, call no connector.

Locate the plan via `.claude/travel-planner.local.md` (use `$ARGUMENTS` if it names a trip, otherwise `active_trip`). If no state file exists, scan the project for a `*-itinerary.md` plan; if none is found, say so and stop. Read the plan and its spending file, then summarize at a glance:

- destination(s) and dates, with days until departure (or "in progress" / "completed")
- what's booked (from `## Bookings`) vs. what's still outstanding (unbooked must-do anchors and open tasks in the plan)
- budget — trip total / remaining / still due at property / balance still to be charged, and how many payments are unverified (from the spending file)
- outstanding tasks and any reminders still ahead
- for a trip in progress or starting tomorrow, any lodging-included meal today or tomorrow (from the `## Bookings` Includes column), with its window

Keep it brief and scannable. Do **not** propose or make changes — for reconciliation and updates, use `/travel-planner:checkin`. This command is read-only, so do not render or re-render the itinerary artifact here, and do not raise the migration offer; both belong to a session that is actually writing.

Trip (may be empty → the active trip): $ARGUMENTS
