---
name: sync-check
description: Makes sure that trip changes Claude puts in a connected app (calendar, tasks, itinerary) are also recorded in your travel plan. The travel planner loads it right before it writes trip data to an app. It isn't for anything else.
user-invocable: false
hooks:
  Stop:
    - hooks:
        - type: prompt
          timeout: 30
          statusMessage: Checking that trip changes are recorded in the plan
          prompt: |-
            Rule for ending this turn: trip data that Claude wrote to a connected app must also be recorded in the travel plan file. Answer ok: true unless you can point to a write in the transcript that has no record.

            Look at what happened after the travel-planner:sync-check skill was last loaded. The writes that count are successful calls to a connected app's tools (names starting with mcp__) that created, changed, completed or deleted trip data in a calendar, task, itinerary or email app.

            Answer ok: true if any of these holds:
            1. There are no such writes.
            2. After the writes, Claude edited the plan file so that its "## Sync State" table covers each of them: item ID, app, remote ID and status. Judge this by the edits in the transcript, because you can't open files. If a write failed to return an ID, a row with status pending is enough.
            3. The user said not to record the change in the plan.
            4. The input has stop_hook_active set to true, and since the last block Claude has either updated the plan file or explained why it can't. Never block twice for the same writes.
            5. You aren't sure. An unclear case passes.

            These never count as a missing record: a write that failed, was denied, or was declined by the user; a write the user approved that Claude hasn't made yet; reads and searches; edits to the plan or to other local files; publishing or refreshing the itinerary page on claude.ai; writes that have nothing to do with a trip; and talk about this check or this plugin.

            Answer ok: false only when a write clearly has no record. In reason, name the plan file and the rows to add, for example: "Before finishing, record the 2 calendar events in tokyo-itinerary.md under ## Sync State (item IDs, Google Calendar, event IDs, synced)." If the write was for a booking captured in this turn, also ask for its ## Bookings row and an updated spending file.

            One exception to rule 5: if writes clearly happened but the conversation was summarized since, so you can't see whether they were recorded, answer ok: false once, with the reason: "Re-read .claude/travel-planner.local.md and the plan file, check that every app write from this session has a ## Sync State row, then finish."
---

# Record what you write

You're about to write trip data to a connected app. The user has already said yes to these items, or asked for them. If not, stop and ask first (`../travel-workflow/references/sync-protocol.md`, `## How to ask`).

1. **Make the writes,** and keep the ID that each one returns.
2. **In the same turn, update the plan file's `## Sync State`,** once for the whole batch. Each item gets one row per app: item ID, item, the app's name, remote ID, `exported <date>`, `synced`. If the row exists, update it.
   - A write that failed or was put off: remote ID `—`, `export failed <date>` or `confirmed for export <date>`, `pending`.
   - An item the user left out of the batch: remote ID `—`, `export declined by user <date>`, `export-declined`.
3. **Update whatever else the change touches:** the plan body, and for a booking its `## Bookings` row, the spending file and the `## Spending` line.

The other statuses and the full rules are in `../travel-workflow/references/sync-protocol.md`, `## Recording rules`.

A check now runs when you finish this turn. If it finds a write with no row, it says which one; add the row and finish. The check switches off once it passes, so load this skill again before the next batch.
