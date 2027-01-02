---
name: offline
description: "Make the trip's offline pack — a PDF with bookings, confirmation numbers, addresses and emergency contacts that works with no signal, plus a share copy without confirmation numbers for someone at home."
argument-hint: "[optional: which trip]"
---

Make the trip's offline pack. Engage the `travel-planner:travel-workflow` skill and follow its offline-pack reference. Read it before anything else: `${CLAUDE_PLUGIN_ROOT}/skills/travel-workflow/references/offline-pack.md`

That reference is the spec; this skill doesn't repeat it. Its other references (`itinerary-integration.md`, `sync-protocol.md`, …) sit beside it in the same folder, and the generator script is `generate_offline_pack.py` in that folder.

1. Read `.claude/travel-planner.local.md` and pick the trip as `which-trip.md` describes, in the same folder. `$ARGUMENTS` may name it. This request changes the plan. If the trip has already ended, say so and make the pack only if the traveler asks again. If the plan has neither bookings nor a day-by-day yet, say there's nothing to pack yet and stop. If no plan can be found, say so and stop.
2. Fill the plan's gaps first: emergency contacts (the read-only `trip-readiness` agent, `mode: emergency`) and contact details for stays (the read-only `lodging-intel` agent, batched). Propose them together and confirm once before writing the plan (gate 1).
3. Build the payload from the plan's own words, run the script, and hand over both files. Never send or share either file. Upload only the share copy, and only to a folder the traveler has said yes to (`shared-copy.md`, in the same folder).

Trip (may be empty → work it out): $ARGUMENTS
