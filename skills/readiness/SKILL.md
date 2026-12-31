---
name: readiness
description: "Derive your trip preparedness checklist — visa, vaccinations, insurance, packing, gear — with lead times, without the full workflow."
argument-hint: "[optional: focus, e.g. 'documents' or 'packing']"
---

Run a **standalone readiness pass** on the current trip plan — do not run the full workflow. Invoke the read-only `trip-readiness` agent with the plan, the trip context (trip type, party incl. kids' ages and minors, pets, nationality/passport, origin airport, dietary, accessibility), and any feasibility findings already on hand. Take each value from the conversation or the plan; leave out one you don't have, and the agent falls back to the user's plugin settings.

If it isn't clear which trip this is about, read `${CLAUDE_PLUGIN_ROOT}/skills/travel-workflow/references/which-trip.md` and pick it as that page describes.

It returns a categorized prep digest — documents/visa, health/vaccinations, insurance, packing/gear, money, connectivity, vehicle, pet, minors — each with a lead time and a suggested reminder date. Present it grouped by category and offer to add items as tasks, and the time-sensitive ones as reminders. Before you add anything to the plan or an app, engage the `travel-planner:travel-workflow` skill for its rules on asking, the two gates and recording, without running its steps. Scope to what's still ahead.

Focus (may be empty → everything still ahead): $ARGUMENTS
