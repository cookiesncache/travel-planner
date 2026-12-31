---
name: plan
description: "Plan a new trip from scratch — runs the travel-workflow first-time intake and builds the baseline plan."
argument-hint: "[destination + dates, e.g. 'Tokyo Sep 12-20, solo']"
---

Start planning a **new** trip. Engage the `travel-planner:travel-workflow` skill and follow the **first-time user** path in its `references/intake.md`:

1. Load context from any connected tools first (calendar, tasks, itinerary, email).
2. Gather only what can't be inferred and isn't already set in the plugin's settings (the skill's **Traveler defaults**) — destination, dates, trip type, who's travelling (and kids' ages/pets), budget + home currency, origin airport (trips with flights), interests + pace, must-do anchors, and — for international trips — nationality/passport. If a personal-finance app is connected and the user gives no budget, add the skill's one-clause affordability offer to the budget question; run the check only if they accept (see `references/finance-checks.md`).
3. Generate the baseline travel plan (markdown + the standalone spending file) and render the itinerary artifact from it, then continue the workflow (discovery → feasibility → readiness → schedule → tasks → reminders).

Take the user's word for what's already booked; focus on what's still ahead.

User's trip details (may be empty): $ARGUMENTS
