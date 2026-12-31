---
name: wrapup
description: "Wrap up a finished trip — what it actually cost vs. budget, refunds and claims still open, what the cuts say about pace, and a short trip summary."
argument-hint: "[optional: which trip]"
---

Close out a trip that has ended. Engage the `travel-planner:travel-workflow` skill and follow its wrap-up reference. Read it before anything else: `${CLAUDE_PLUGIN_ROOT}/skills/travel-workflow/references/trip-wrapup.md`

That reference is the spec; this skill doesn't repeat it. Its other references (`spending-integration.md`, `sync-protocol.md`, …) sit beside it in the same folder.

1. Read `.claude/travel-planner.local.md` and pick the trip: the one `$ARGUMENTS` names, otherwise the most recent trip whose dates have passed and whose status isn't `done`. If the trip hasn't ended yet, say so and offer `/travel-planner:today` or `/travel-planner:status` instead. If no plan can be found, say so and stop.
2. Run the reference's parts in order: what it actually cost (the read-only `spend-reconciler` agent, on a connected finance app or a statement export), follow-ups with deadlines, learning from the cuts, the trip summary, and the close-out.
3. Confirm each part's writes before making them (gate 1), and confirm connector exports separately (gate 2). Never edit anything in the finance app.

A trip already marked `done` can be wrapped up again, for example when a refund posts. Re-run only the parts the traveler asks for.

Trip (may be empty → the most recent finished trip): $ARGUMENTS
