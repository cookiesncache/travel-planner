---
name: today
description: "Today's trip briefing — the day's plan, fixed times, weather, money due in person, and tonight's to-dos — and re-plans the rest of the day if something slips."
argument-hint: "[optional: 'tomorrow', a date, or which trip]"
---

Give the traveler their **daily briefing**. Engage the `travel-planner:travel-workflow` skill and follow its daily-briefing reference. Read it before anything else: `${CLAUDE_PLUGIN_ROOT}/skills/travel-workflow/references/daily-briefing.md`

That reference is the spec; this skill doesn't repeat it. Its other references sit beside it in the same folder. Don't run the full workflow.

1. Read `.claude/travel-planner.local.md`. Pick the trip and the briefing day as the reference's `## Which trip, which day` describes. `$ARGUMENTS` may name a trip, `tomorrow`, or a date. If no plan can be found, say so and stop.
2. Read the plan and its spending file, then give the brief in the reference's order. Keep it to about one phone screen.
3. The brief writes nothing beyond the reference's status bookkeeping. If the traveler says the day has slipped, or the brief finds a conflict, re-plan the rest of today as the reference describes. Get the traveler's pick first, in one question, and never cancel or rebook a booking.
4. Offer the morning schedule only under the reference's conditions.

When this runs from a schedule with no one to answer, give the brief and stop: no questions, no re-planning, no writes.

Briefing day or trip (may be empty → today, on the trip in progress): $ARGUMENTS
