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

## When a read-only helper stops early

The agents that read email and finance apps can't change anything there, and each has a limit on how long it runs. If one returns a partial result, or says that a tool was refused, use what it found and tell the user what wasn't checked. Resume it once if the missing part matters. Never make the refused call yourself.
