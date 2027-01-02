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

## Check for clashes first

Before the question in `## What to Export`, read the calendar for the trip's dates, including the evening before departure and the morning after the return.

1. **Read every calendar that shows the user's own commitments,** not only the one you'll write to. Skip ones they only follow, such as holidays, sports or another person's calendar, unless they say it matters. Compare times in one zone.
2. **Leave out the trip itself:** events with a Sync State row, and events that match a booking by vendor and date. One of those without a row was probably added by another app or by Claude Duet. Offer to link it (add its row) instead of creating a second event.
3. **A clash is an event that overlaps something the traveler can't move:** a flight or other departure, a timed entry, a reservation, or the check-in deadline. Allow for getting there: a meeting that ends 30 minutes before a flight leaves is a clash too.
4. **Worth a mention, not a clash:** a commitment at home during the trip, or an all-day event such as a birthday. List these together in one line. Skip anything marked free or declined.
5. **Show clashes in the same question as the export,** each with both times and a way out: *"Your 3:00 PM dentist appointment on June 12 overlaps the 2:30 PM drive to Port Haven. Move the appointment, or leave at 4:30 PM?"*

**Name only what's needed.** Give an event's title and time, never its guests, notes or location. Don't copy other commitments into the plan, the itinerary page or any file that's shared.

**Never change or delete an event that isn't the trip's,** and never message its guests. If the user wants one moved, they do it, or ask for that exact change in their own words. Clashes don't block the export: the user decides.

If a calendar can't be read, say which, and that clashes there weren't checked.

## Guidelines

- After exporting, record each created event's ID in the plan's Sync State table per `sync-protocol.md` — the export is not complete until then
- When importing, skip any event whose remote ID already appears in Sync State, and never re-surface items with a `declined` row
- If dates or times aren't known yet, skip and offer to revisit once the plan has dates set
- Use the departure city timezone for departure events and the destination timezone for arrival and in-trip events. For multi-destination trips, apply this per leg — each segment uses its own origin and destination timezones. If a timezone can't be inferred, ask the user; if still unknown, use UTC and note it in the event
