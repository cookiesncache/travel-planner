---
name: checkin
description: "Check in on an existing trip — reconciles connectors and email against the plan and surfaces what changed."
argument-hint: "[optional: which trip, e.g. 'Tokyo']"
---

Resume an **existing** trip. Engage the `travel-planner:travel-workflow` skill and follow the **returning user** path in its `references/intake.md`:

1. Read `.claude/travel-planner.local.md` and pick the trip as `references/which-trip.md` describes. `$ARGUMENTS` may name it. A check-in can change the plan and apps. If no plan can be found, say so before doing anything.
2. Reconcile **both directions**: run the read-only `booking-intel` agent for new/changed email bookings, fill any blank lodging Includes value from `references/lodging-brands.md`, running `lodging-intel` once, batched, for the properties it doesn't match, and diff each connected tool against the plan's `## Sync State`.
3. Run the included-meal overlap check (`references/feasibility-integration.md`) over the remaining days — even for a trip in progress — and surface any included meal today or tomorrow, with the question to ask the front desk if it's still `[likely included — confirm at check-in]`. Apply any new `payments` evidence from `booking-intel` (gate 1). For a trip in progress, record any stops the traveler says they dropped in the `## Cut log`, and re-run the route-order check for any day whose stops changed.
4. Present what's new, changed, or still ahead — and confirm before writing anything (gate 1) or exporting (gate 2). For a future trip whose state-file entry has a linked `trip_savings` source (or a legacy `savings_goal`), add one line of its progress, read by the `trip-affordability` agent in `savings-progress` mode (`references/finance-checks.md`). Don't raise the affordability check or any other finance check unasked.
5. Route by trip dates per the workflow (future → full workflow; in progress → today's briefing first, then scoped; passed → the trip wrap-up, `/travel-planner:wrapup`).
6. If the trip's state-file entry has no `itinerary_artifact` line, it predates the artifact default. If a page already exists (a legacy `artifact_url` key, or an artifact link in the plan's header), record it as `itinerary_artifact` and skip the offer. Otherwise offer once to publish the plan as a private page on claude.ai, disclosing that this uploads the day-by-day plan and confirmation numbers to Anthropic's servers. Record the answer either way (URL or `declined`) so it is never re-asked. This is a publish, not a re-plan. See `references/itinerary-integration.md`.

Trip to check in on (may be empty → work it out): $ARGUMENTS
