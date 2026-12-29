# Calendar Integration

The full instructions for **Step 5**. The calendar syncs both ways with the travel plan, which stays the source of truth. Export the plan's dated items as events, and import existing trip events back into the plan. Gates and Sync State recording: see `sync-protocol.md`. If multiple calendar tools are connected, ask the user which to use before proceeding and record the choice in the state file.

## What to Export

This governs **Step 5 itinerary export** — what trip *content* becomes calendar events. Before creating any events, ask once for the whole batch (gate 2), naming each event and the calendar, and create only the ones the user selects (`sync-protocol.md` → `## How to ask`). Create calendar events only for the following:

- **Trip block** — a single event spanning the full trip (departure to return); specific times if known, otherwise all-day. Title: destination(s) — e.g. "Tokyo & Kyoto" or "Coast Road Trip".
- **Flights** — one event per leg, spanning that leg's departure to arrival; origin airport as location, destination airport plus airline and flight number in the description. A multi-leg or connecting itinerary gets a separate event for each leg.
- **Accommodation stays** — a single event per stay spanning check-in to check-out, using the check-in and check-out times where known (otherwise the respective dates).
- **Timed-entry attractions** — timed events for anything with a confirmed entry or start time (museums, parks, tours, reservations); include the entry time.

**Do not create calendar events for pre-trip action tasks, prep reminders, or planning tasks** (e.g. "book flights", "apply for visa", "pack", "confirm reservations 48h out") *as itinerary content*. These are handled through task and reminder capability logic — see `task-integration.md` and `reminder-integration.md`.

**Step 7 exception:** if the calendar is the chosen reminder capability, a user-confirmed reminder alert for a time-sensitive task (an `rm`-type item, e.g. "apply for visa") *may* be created as a calendar event. That is a reminder, not itinerary content — it is governed by `reminder-integration.md`, and the ban above applies only to Step 5 itinerary export. A timed-entry attraction may still have an associated prep task (e.g. "bring confirmation"); that task goes to the task app, not the calendar.

## Guidelines

- After exporting, record each created event's ID in the plan's Sync State table per `sync-protocol.md` — the export is not complete until then
- When importing, skip any event whose remote ID already appears in Sync State, and never re-surface items with a `declined` row
- If dates or times aren't known yet, skip and offer to revisit once the plan has dates set
- Use the departure city timezone for departure events and the destination timezone for arrival and in-trip events. For multi-destination trips, apply this per leg — each segment uses its own origin and destination timezones. If a timezone can't be inferred, ask the user; if still unknown, use UTC and note it in the event
