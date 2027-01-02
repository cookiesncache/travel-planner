---
name: travel-workflow
description: >
  This skill plans any trip end-to-end using a multi-step workflow. It applies
  when the user says "plan my trip", "help me organize a trip", "travel
  checklist", "what do I need for my vacation", "I'm traveling to X",
  "I'm going to X", "I'm heading to X", "planning a trip to X",
  "I have a trip coming up", "book a trip", "plan my vacation", "plan my
  holiday", "planning a weekend away", "we're taking a getaway to X",
  or asks to review or add tasks to an existing trip plan, update a travel
  plan, check what's still missing for a trip, or says "what's left for
  my trip" or "I'm back, let's wrap up my trip", or asks "can I afford this
  trip?" or about their trip savings, or wants "a printable itinerary",
  "an offline copy", or "something to send my mom" — or, during a trip, asks
  "what's the plan today?", "how am I doing on budget?", or says they're
  running behind.
---

# Travel Workflow

Plan the user's trip in seven steps, all built around one plan file. This page holds the rules that always apply and an outline of each step. **The full instructions are in `references/`. Read a step's file when you start that step, and again if the conversation has been summarized since.** Never work a step from the outline alone.

## The travel plan

After intake, **always write a baseline travel plan**: a markdown file with the day-by-day itinerary, key dates, bookings and tasks. It's the **single source of truth** for the trip, whatever apps are connected. Every step reads from it and writes to it. ("Artifact" in this skill means the rendered page on claude.ai, never the plan itself.)

**Find the trip's home before you read or save any trip file** (`references/trip-home.md`). In Claude Duet and Claude Projects the files go in a shared folder, not in this session's own folder, where they can disappear. Duet has a few rules of its own there.

Connected apps sync with the plan in both directions and are never the source of truth:
- **Import** (app to plan): show what an app has that the plan doesn't, and add it once confirmed.
- **Export** (plan to app): push the plan's data to the app.

**Two confirmation gates cover the changes you start.** When the user directs an action, do it; don't ask them to confirm what they just told you to do.
- **Gate 1, the plan:** confirm before updating it, including anything imported from an app or email.
- **Gate 2, connected apps:** confirm before creating, changing or deleting anything in one. Name every item and the app in one question per batch, and write only what the user picks.

**How to ask.** Use the question card if this session has one (`AskUserQuestion` in Claude Code and Cowork). If it has none, ask in a message with numbered choices and end your turn there. Write nothing until the user answers: silence is never a yes. When nobody can answer, as in a scheduled run, don't write at all; say what you would have asked.

**Recording app writes.** Once you have the yes, and right before **every** batch of app writes, load the `travel-planner:sync-check` skill. Then make the writes and add their rows to the plan's `## Sync State` in the same turn. The skill turns on an end-of-turn check for that batch. Only the main conversation writes to the plan and to connected apps; the plugin's agents read and report.

**Read `references/sync-protocol.md` before the first import or export in a session.** It has the full rules for asking, the gates, item IDs, the Sync State ledger, and the state file (`.claude/travel-planner.local.md`), which lists every trip and its plan file. When it isn't clear which trip a request is about, read `references/which-trip.md`. If the conversation has been summarized, re-read the state file and the plan before any app write. What's on disk outranks your memory of the session.

## Capabilities

Use whatever is connected, and never stop because a tool is missing (`references/capabilities.md`). When one is missing, mention the benefit of connecting it **once**, then drop it.

**Personal-finance apps are the exception: never suggest one.** When none is usable in this session, don't mention one at all, including one that's connected to the account but switched off here. Even with one, finance checks run only when the user accepts an offer or asks, and only an agent reads the app (`references/finance-checks.md`).

## Traveler defaults

The user can set these once in the plugin's settings:

- Home currency: ${user_config.home_currency}
- Home airport: ${user_config.home_airport}
- Nationality: ${user_config.nationality}
- Dietary needs: ${user_config.dietary_needs}
- Accessibility needs: ${user_config.accessibility_needs}

A value that is blank, or that still reads as an unfilled user_config placeholder, is **not set**. Infer it or ask for it as Step 1 says. A set value is the default for every trip:

- **Don't ask for it.** At intake, name the defaults you're using in one line, e.g. *"Budget in EUR, flying from DUB, per your plugin settings — say if this trip is different."*
- **The conversation wins, for this trip only.** Record a different answer in the plan. Never write it back to the settings.
- **Settings describe the user, not the party.** Dietary and accessibility settings cover the user. Still ask about companions when relevant.

To change a default, the user runs `/config` (Claude Code 2.1.269 or later) or edits the plugin's entry under `pluginConfigs` in `~/.claude/settings.json`.

## Which steps to run

| Situation | What to run |
|---|---|
| No plan for this trip yet | Step 1 as a first-time user, then Steps 2–7 |
| Plan exists, trip ahead | Step 1 as a returning user, then Steps 2–7 only where something needs updating |
| Trip under way | Step 1 as a returning user, then **today's briefing** first (`references/daily-briefing.md`), then Steps 2, 5, 6 and 7 for the days that are left |
| Trip over | The **wrap-up** (`references/trip-wrapup.md`) |
| One thing asked for | Just that: a printable or shareable copy (`references/offline-pack.md`), "can I afford this?" or "how am I doing on budget?" (`references/finance-checks.md`), or the single step that answers it |

## The steps

### Step 1: Intake (`references/intake.md`)

Load context from every connected tool **before asking anything**, then work out whether this trip already has a plan.

- **It has one:** find it through the state file, reconcile email and connected apps in both directions, propose the changes, and confirm the baseline before writing.
- **It doesn't:** look for bookings in email, ask only for what you can't infer, and write the baseline plan.

Take the user's word for what's already done. The reference's last section says how trip type, companions, pets, pace, diet and accessibility shape every later step.

### Step 2: Itinerary (`references/itinerary-integration.md`)

Build the day-by-day content and everything made from it:

- **The plan file**, always named markdown such as `tokyo-itinerary.md`, with `## Bookings` (no amounts) and a one-line `## Spending`. The money lives in `<dest>-spending.xlsx` (`references/spending-integration.md`).
- **What each stay includes**, looked up and never taken from the rate label.
- **The itinerary page** on claude.ai, by default. Publishing uploads the plan and its confirmation numbers to Anthropic's servers, so **ask before the first publish of each trip**.
- **More to do**, from the read-only `activity-discovery` agent, for the user to pick from (`references/discovery-integration.md`).
- **Changes during the trip:** log each cut in `## Cut log` with its reason, and keep an existing offline pack and scheduled briefings up to date.

### Step 3: Feasibility (`references/feasibility-integration.md`)

Run the read-only `feasibility-check` agent on the enriched plan **before any scheduling, task sync or reminders, and before the user books anything**. Steps 5–7 wait for it. Offer a concrete fix for every finding. Findings are advisory: "accept as is" is always a choice, and each conflict gets at most two rounds of new suggestions. Skip this step once the trip is under way or over.

### Step 4: Readiness (`references/readiness-integration.md`)

Run the read-only `trip-readiness` agent on the finished plan, with Step 3's findings. It alone turns them into things to do and pack: documents, health, insurance, gear, money. Its items go to Steps 6 and 7. Skip this step once the trip is under way or over.

### Step 5: Schedule (`references/calendar-integration.md`)

First check the trip's dates for clashes with events already in the calendar, and show them in the same question.

Export the plan's dated items to the calendar (gate 2), and import trip events already there. If the dates aren't known yet, skip it and offer to come back.

### Step 6: Tasks (`references/task-integration.md`)

Import from the task app first. Then compare the plan's tasks with `references/task-checklist.md` and show the real gaps by category: only things that are neither done nor already in the plan. Keep the plan and the app in step.

### Step 7: Reminders (`references/reminder-integration.md`)

Offer reminders for time-sensitive tasks still ahead, in one question (gate 2). Include a heads-up the day before any check-in that likely includes a meal, and offer the morning briefing for the trip's days. If more than one app can remind, propose the task app first.
