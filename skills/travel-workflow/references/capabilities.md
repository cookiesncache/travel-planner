# Capabilities Reference

Everything Claude can use during a session. Check what's available before proceeding.

If multiple tools of the same type are connected, ask the user which one to sync to for this trip, and record the choice in the state file (see `sync-protocol.md`).

## Itinerary

Any tool that can create and maintain a structured trip plan (e.g. Wanderlog, Notion, Google Docs). Export the plan there; import any changes back. See `itinerary-integration.md` for full guidance.

## Calendar

Any tool that can create and read calendar events (e.g. Google Calendar, Outlook, Apple Calendar). Export the plan's dated items as events; import existing trip events back. See `calendar-integration.md` for full guidance.

*Also used for reminders — see `reminder-integration.md`.*

## Task management

Any tool that can create, read, and update tasks or projects (e.g. Todoist, Asana, Things, Apple Reminders). Export the plan's tasks; import existing tasks back. See `task-integration.md` for full guidance.

*Also used for reminders — see `reminder-integration.md`.*

## Email

Any tool that can search and read emails (e.g. Gmail, Outlook). Use when connected to surface booking confirmations missing from the plan. See `email-integration.md` for full guidance.

## Maps, weather and prices

Connected apps can answer three kinds of question better than a web search: **how long a drive or transfer takes** (a maps app such as TomTom or Mapbox), **the forecast** (a weather app such as AccuWeather), and **what a room, flight or activity costs now** (a booking site's app such as Booking.com, Expedia or Tripadvisor).

- **Connected app first, web search second, your own knowledge last.** Say which one a figure came from. If the app fails or doesn't cover the place, go on to a search without asking.
- **Only the main thread can call these apps.** The planning agents have no access to them, so they stay read-only. Look things up before you start an agent, and pass the results as `lookups` (below). The agent searches the web for the rest.
- **Look up what matters, not everything:** each leg between towns, legs that decide whether a fixed time holds, outdoor days within forecast range, and prices the plan has only as a guess. Ask in one batch where the app allows it.
- **Search and compare only.** Never book, hold, reserve, pay, or start a checkout through one of these apps, even if it offers to.
- **Send places, dates and party size, nothing else:** no names, confirmation numbers or email. For a leg that starts at home, use the town or the airport, not the street address, unless the user gave it for that purpose.
- **Prices move.** Record each with the date it was seen, and never treat one as a booking. Sponsored results are ads: don't rank them higher.
- **Don't ask the user to connect one.** Without them, everything works by web search as before.

`lookups` is a short list with one entry per fact: `{ kind: leg | weather | price, what, value, source, asOf }`, for example `{ kind: leg, what: "Cedar Cove to Port Haven, Fri 2 PM", value: "1 h 50 min, 84 mi", source: "TomTom", asOf: "Jun 10" }`.

## Personal finance

Any tool that can list the traveler's card and bank transactions, such as Monarch, YNAB, Copilot, or a bank's own connector. It is used **read-only**, always through an agent, at three points:

| When | What | Agent | Spec |
|---|---|---|---|
| Before the trip, **only if the traveler accepts the offer or asks** | Affordability: what's free by departure, and a monthly set-aside; progress of the trip's savings, from the travel budget category first or a goal the traveler created | `trip-affordability` | `finance-checks.md` |
| During the trip, **only when asked** | Spend so far: road spend beyond the bookings, posted vs pending | `spend-reconciler` (`spend-so-far` mode) | `finance-checks.md` |
| After the trip | What it actually cost: charges matched to bookings, refunds, road spend | `spend-reconciler` | `trip-wrapup.md` |

Rules for every use:
- **Read-only.** The plugin never edits, recategorizes, tags or splits a transaction, never moves money, and never creates, edits, links accounts to, or allocates to a goal or a budget. Nothing about it goes in Sync State.
  - **Why goals and budgets too (decided in v1.10.0):** the spending file is the one editable copy of the trip's money, and a goal's target or a category plan the plugin set would be a second copy. The traveler plans their travel category or creates a goal in the app, and the plugin only reads its progress.
  - **Travel category first (v1.10.1):** the trip's savings are read from the traveler's travel budget category when there is one, and from a goal they created only when there isn't (see `finance-checks.md`).
- **Only an agent reads it; the main thread never does.** The agent sees everything (rent, other people in a household, other goals) and returns only trip transactions or aggregates.
- **Opt-in.** Nothing reads the app unless the traveler accepts an offer or asks. When no finance app is usable in this session, including one connected to the account but switched off here, don't mention it or suggest connecting or switching it on.
- **Intent field.** An app that asks for each request's purpose (Monarch does) gets a generic one: `budgeting`, `cash_flow_planning` or `savings_goals`. Never `other`, and never the trip, a place or a person in any field.
- **Money out is positive.** Many apps, Monarch included, report spending as negative; the agents flip it.
- **Affordability figures stay in the conversation.** Income, surplus, goal and travel-budget figures are never written to the plan, the spending file or the itinerary artifact. Only the budget the traveler picks is written, as the Trip budget.
- **Without one,** intake and the daily brief behave as if finance checks didn't exist, and the wrap-up asks once for a statement export (CSV, XLSX or PDF). Failing that, it closes out on bookings alone.
- **This is not the deferred budget connector.** That means a cost-splitting app (Splitwise, Tricount). The local spending file stays the money source of truth (see `spending-integration.md`).

## Reminders

Set reminders for time-sensitive prep tasks. Options: a due-dated task in the task app, a calendar alert, or a scheduled task. Propose them in that order, and let the user pick another (see `reminder-integration.md` → `## Choosing the capability`).
