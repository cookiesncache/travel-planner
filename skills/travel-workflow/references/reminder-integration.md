# Reminder Integration

The full instructions for **Step 7**: once the task list is settled, offer reminders for the tasks that are time-sensitive, such as a visa application or a flight check-in. Only set reminders the user confirms.

## Step 7, in order

1. **Pick what's worth a reminder.**
   - **Trip ahead or under way:** tasks still to come, such as upcoming check-ins and outstanding bookings. Leave out pre-departure prep whose time has passed.
   - **Trip over:** Follow-up tasks with a deadline, such as an insurance claim window or an equipment return date.
   - **No dates yet:** skip this step, and offer to come back once the plan has dates.
2. **Choose the capability** (`## Choosing the capability` below).
3. **Ask once for everything** (gate 2; `sync-protocol.md` → `## How to ask`), naming each reminder and the app it goes in. Put the included-meal heads-ups and the morning briefing offer in the same question. Set only what the user selects.
4. **Record them.**
   - A reminder set in a connected app gets a `## Sync State` row.
   - One the user left out gets an `export-declined` row, so it isn't offered again every session (see `sync-protocol.md`).
   - A scheduled-task reminder goes in the plan body instead (see the end of this file).

## Included-meal heads-up

For each lodging whose Includes value lists a meal or a meal-replacing reception, offer a reminder for the **day before check-in**. Name the meal and its window, and say **exactly what to ask the front desk**, from `lodging-intel`'s `frontDeskQuestion`. For example (made up, so use only what this trip's plan says):

> *"Tomorrow: Example Harbor Inn likely includes a light dinner ~6–7 PM and breakfast — no need to book dinner out. At check-in, ask: 'Is the evening light dinner included in our rate, and what time is it served? And breakfast?' A menu with prices doesn't mean you'll be charged — ask before assuming."*

- **When the traveler reports the answer,** update Includes as a user-directed change: drop the `[likely included — confirm at check-in]` marker, or correct the value.
- **Whenever a session runs during a trip,** mention any included meal for today or tomorrow in its summary.

## Morning briefing

For a dated trip with no `daily_briefing` value in the state file, when a scheduled-task capability is available, add one more option to the same question: run the daily briefing each morning of the trip, at a time in the destination's zone. Record the answer either way. See `daily-briefing.md` → `## Morning briefing on a schedule`.

## Available reminder capabilities

Check which of the following are available in the current session:

- **Calendar** — create a reminder alert (a calendar event) on the relevant date. This is the one calendar write allowed outside Step 5 itinerary export — see the Step 7 exception in `calendar-integration.md`.
- **Task app** — create a task with a due date in the connected task app
- **Scheduled-task** — the Claude Cowork scheduled task capability; schedules a timed reminder, not a connected app. A reminder tied to one session stops when that session does, so use this for a reminder only when nothing else is available. Check whether scheduled-task tools are available before attempting to use them. This capability is not always present. It also runs the optional morning briefing during the trip (see `daily-briefing.md`).

## Choosing the capability

These are different capability types, so the "multiple tools of the same type" rule in `capabilities.md` does not settle it — decide as follows:

- **None available** — note in the plan that reminders can't be set, and move on.
- **Exactly one available** — use it.
- **More than one available** — propose the task app first, then the calendar, and name the one you propose in the question, so the user can pick another. Never use a scheduled task when either is connected. Record their choice in the state file (a `reminders:` entry under `connectors` — see `sync-protocol.md`) so later sessions don't re-ask.

Record reminders set in a **connected app** (a calendar alert or a task-app due-dated task) in the plan's ## Sync State as an `rm`-type item (see `sync-protocol.md`). **Scheduled-task reminders are exempt:** the in-session scheduled-task capability is not a connected app, so it has no place in the connector ledger — note those in the plan body instead (e.g. a short line under the relevant day), not in ## Sync State.
