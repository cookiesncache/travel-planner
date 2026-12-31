---
name: feasibility
description: "Check whether the current itinerary is realistic — pacing, weather, budget, safety, legality, seasonal routes — without the full workflow."
argument-hint: "[optional: a day or 'the whole trip']"
---

Run a **standalone feasibility check** on the current trip plan — do not run the full workflow. Invoke the read-only `feasibility-check` agent against the plan's day-by-day itinerary, passing the trip context (party, pace preference, accessibility, must-do anchors, nationality, origin airport) and the spending file (its path and the Trip budget value). Take each value from the conversation or the plan; leave out one you don't have, and the agent falls back to the user's plugin settings.

If it isn't clear which trip this is about, read `${CLAUDE_PLUGIN_ROOT}/skills/travel-workflow/references/which-trip.md` and pick it as that page describes.

It returns findings — with confidence and sources — across pacing/travel-time, weather, budget, safety, legality, seasonal route viability, and time-validity, each with at least one concrete rebalancing option. Present them grouped by day and let the user decide. This skill **surfaces constraints**; it never books or writes a connector, and findings are advisory.

Scope (may be empty → the whole trip): $ARGUMENTS
