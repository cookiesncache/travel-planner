# ✈️ Travel Planner

> A plugin that structures trip planning from first idea to follow-up — and stays useful every time you come back to it.

---

## 🗺️ What it does

Tell Claude about your trip. It'll ask what's already handled, figure out what's still ahead, and build a **travel plan** — a single day-by-day record of your trip that works with or without any connected apps. By default it's published as a **Claude artifact** — a private page on claude.ai — kept in step with the plan file behind it.

Connect your calendar, itinerary, or task apps and the plan syncs both ways: it pushes events and tasks out to them, and pulls new bookings back in. Come back mid-planning and it picks up where you left off — reconciling your connected apps and email against the plan before asking you anything.

Works for any trip type:

| Type | Examples |
|---|---|
| 🚗 Road trip | Weekend drive, cross-country |
| ✈️ Domestic flight | City break, short-haul |
| 🌍 International | Visa, passport, insurance and all |
| 🏙️ City break | Light logistics, activities focus |
| 🔀 Multi-destination | Multiple legs, lodging gaps |

Adapts based on who's traveling, whether you have kids, and what's happening with your pets.

🎯 Tell Claude what you enjoy — outdoor adventures, local food scenes, festivals, museums — and it'll search broadly for **events, activities, and dining** matched to your destinations, dates, and who's travelling. You pick from a checklist; nothing is added unless you select it. Chosen dining feeds the pacing math; fixed-date events become anchors the rest of the plan works around.

🧭 Before you book, it runs a **feasibility and viability check** — travel times (driving, flights, trains, ferries, door-to-door) *and the time meals actually eat*, over-packed days, "sightseeing" days that are really transit, base towns that don't match the day's plan. It also checks **weather** (forecast or historical averages), **budget** (estimated trip total vs your budget), **safety** (advisories and conditions that bear on the itinerary), **legality** (visa and permit requirements for your nationality), and **seasonal route viability** (a pass that's closed in winter isn't just slow — it's impassable). Findings come with sources and concrete rebalancing options. If weather or budget flags an activity you picked, it can find alternatives — indoor, cheaper, or shorter — so you converge on a plan that's *enriched but realistic*, before the hotels are paid for.

🛏️ For every place you stay, it looks up **what the room actually includes**: breakfast, an evening wine hour that's really dinner, resort fees, parking. It checks the property's site, booking sites, and recent reviews rather than trusting the confirmation email, because a "Room Only" rate at a small inn can still come with a nightly dinner. If you've booked a restaurant for a meal your lodging already serves, it tells you, and the day before check-in it reminds you what's included and what to ask at the front desk.

🧭 Suggestions hold up on the day you're there: hours are checked for the actual weekday, recent reviews are read for closures, and places with no legal way in (a waterfall reached only along active rail tracks) are left out, with a legal alternative offered. Each day's stops run in the direction you're driving, and anything that doubles back shows its cost up front (*"+50 min round trip"*). It flags dinner reservations that land on a coastal sunset, airport services that close before your flight needs them, and long stretches with no open gas station. Stops you drop mid-trip are logged with a reason, and at the end it can suggest a gentler pace for next time.

🗂️ Once the itinerary is settled, it derives your **trip preparedness checklist** — visa applications, vaccinations, insurance, gear for the activities you chose, packing for the weather — with lead times and reminder dates, routed into your task app and calendar.

☀️ Once you're on the road, ask *"what's the plan today?"* or run `/travel-planner:today` for a **daily briefing** that fits on one phone screen:
- the day's fixed times, with confirmation numbers;
- the latest time you can leave and still make tonight's reservation;
- the forecast and sunset;
- whether today's stops are open on this weekday, and whether a road closure is still in place;
- money due at the property;
- what to do tonight for tomorrow.

Tell it you're running late, or that a stop is closed, and it re-plans the rest of the day. It offers the smallest change that still fits and lets you pick, and it never cancels a booking for you. If your setup can run scheduled tasks, it can deliver the briefing each morning of the trip.

📄 Your itinerary is published as a **Claude artifact** by default — a live private page on claude.ai you can read in a browser and send to someone at home, refreshed as the plan changes. The markdown plan file underneath stays the source of truth, so the page can never drift into a second, conflicting copy. Worth knowing: publishing uploads your day-by-day plan and booking confirmation numbers to Anthropic's servers, so the plugin asks before the first publish of each trip, and the page stays private to you until *you* choose to share it. It needs a signed-in Pro/Max/Team/Enterprise session; without one, everything still works and the plan stays local. Already have a trip planned? You'll be offered a page once — say no and nothing changes.

📴 For no signal, there's the **offline pack**. Run `/travel-planner:offline`, or say yes when it's offered in the two weeks before you leave. You get two PDFs next to your plan:
- **Your copy:** emergency contacts (local emergency number, the nearest 24-hour ER for each night, your embassy when abroad, roadside assistance), every booking with its confirmation number, address, phone and check-in times, the day by day, and what's due in person. Save it to your phone and it works in a dead zone.
- **A share copy for someone at home:** the same trip, where you're staying each night and how to reach those places, with confirmation numbers, booking references, money and door codes removed. The removal is enforced by the generator, not left to chance.

Both are made from the plan and marked with the time they were made. When a booking or a fixed time changes, they're regenerated, and you're reminded to replace the copy on your phone. The plugin never sends either file; you share the copy yourself.

**Want someone to always have the latest version?** With a cloud drive connected, the plugin can keep the share copy in a folder there. It asks once, and replaces the file whenever the trip changes. You share the folder, so you decide who sees it. Keep in mind that it shows where you're staying each night, and so when nobody is at home.

PDFs are made with the Edge or Chrome already on your computer, or with LibreOffice when there's no browser. With neither, you get HTML files to print from any browser.

💰 Your trip's money lives in a **standalone spending spreadsheet** with live formulas — budget, trip total, what's left, what's still due at the property, and deposit balances still to be charged, all recalculating the moment you change an amount. It handles **multiple currencies**, converting each booking into your home currency while keeping the original foreign amounts. It opens and recalculates in LibreOffice, Apple Numbers, Google Sheets, or Excel (no proprietary software needed): you edit the amounts and the budget, the totals take care of themselves. Each booking is logged at its full total even when you've only paid a deposit, and it's only marked paid when a receipt or card charge shows it — a "Prepaid" rate label doesn't count. The plan itself keeps just a one-line summary and a pointer to the file, so the numbers live in exactly one place and never drift between copies.

🧾 When you're home, say *"I'm back, let's wrap up my trip"* or run `/travel-planner:wrapup` to close the trip out:
- **What it actually cost.** It reads your transactions from a connected finance app (or a statement export you give it) and matches each charge to its booking. It flags any booking charged more than you booked, a balance that looks like a double charge, and a refund that never arrived. The rest of the trip's spending (food, fuel, fees) goes into buckets, and an **Actuals** sheet in the same spending file shows actual against booked and budget.
- **Follow-ups with deadlines.** Refunds to chase, charges to query, and insurance claims become tasks with due dates.
- **Pace.** It looks at what you cut along the way and can suggest a gentler pace for next time.
- **A short trip summary** goes at the top of the plan.

It only reads your finance app; it never changes a transaction there.

💳 If you've connected a personal-finance app, two more checks are available. **Neither runs unless you say yes or ask.**
- **Before the trip.** When you haven't named a budget, intake offers in one line to check what fits. If you say yes, it reports how much is free by departure, from your own recent months: from your leanest month to a typical one, after what already goes to savings, investments or loans each month and the bills due before the trip. If money leaves by a transfer it can't place, it says so instead of counting it as free. It also gives the monthly amount to set aside. If your budget has a travel category, it shows what you've already planned there. You pick the budget, and only that figure is saved; your income and other figures stay in the conversation. It's an estimate from your data, not financial advice.
- **Trip savings.** If your budget has a travel category (Monarch's is "Travel & Vacation"), Claude suggests how much to plan there each month and, if you say yes, shows its progress at check-ins before the trip. Without a travel category, you can create a savings goal yourself and tell Claude its name instead. Claude never changes a budget or a goal.
- **During the trip.** Ask *"how am I doing on budget?"* for road spend so far (food, fuel, fees) on top of your bookings, against your budget. Pending charges are shown separately, since finance apps can lag a day or more. The daily briefing never reads your finance app.

✨ Connectors are detected automatically at the start of each session — add one anytime and the plugin will start using it on your next trip. Switch apps by disconnecting the old one and connecting the new one; no reconfiguration needed.

---

## 🔧 What you can connect

Nothing is required — your travel plan always works on its own, and connected apps are sync targets that make it more powerful. Connect anything and it's used automatically on your next trip.

**🗺️ An itinerary app** *(optional)* — Wanderlog, Notion, Google Docs, etc.
A richer home for the day-by-day plan. The plugin syncs your plan there and pulls changes back.

**📅 A calendar** *(recommended)* — Google Calendar, Outlook, Apple Calendar, etc.
Your trip's dated items sync here as events. Before adding them, the plugin checks for clashes with what's already in your calendar, and shows them in the same question. It never changes your other events. Not connected? Key dates stay in the plan.

**📋 Task management** *(recommended)* — Todoist, Things, Apple Reminders, Asana, etc.
Your trip tasks sync here. Not connected? Tasks stay in the plan as a checklist you can save and bring back later.

**📬 An email app** *(optional)* — Gmail, Outlook, etc.
If connected, the plugin scans for booking confirmations and flags anything missing from your plan. Worth knowing:
- Connecting email gives Claude access to your inbox beyond just travel confirmations.
- **Every connected inbox is searched.** To leave one out, say so once: *"Don't search my work email."*
- When a confirmation's details are in an attached PDF, the plugin opens that file and takes only the booking details from it.

**🧭 Maps, weather and booking apps** *(optional)* — TomTom, Mapbox, AccuWeather, Booking.com, Expedia, Tripadvisor, etc.
If connected, they're used before a web search for travel times, forecasts and prices. The plugin only looks things up there: it never books, holds or pays.

**📁 A cloud drive** *(optional)* — Google Drive, etc.
If connected, the plugin can keep the offline pack's share copy up to date in one folder (see above).

**💳 A personal-finance app** *(optional)*: Monarch, YNAB, Copilot, etc.
This is used read-only, after the trip, to see what each booking was actually charged and what you spent on the road. Before and during the trip, it's used only if you accept the offer or ask (see above). Without one, the wrap-up can work from a statement export instead. Worth knowing:
- Connecting it gives Claude read access to all your transactions.
- The plugin reports only trip-related ones, or totals, and never changes anything in the app: no transaction, budget or goal.
- Some apps, Monarch among them, ask why each request is made. The plugin sends only a generic purpose such as "budgeting", never details of your trip.

---

## 🤝 Keep a trip in Claude Duet

If you use [Claude Duet](https://support.claude.com/en/articles/17631495-get-started-with-claude-duet), you can plan a trip in one of its channels, and the trip's files live there. Add the plugin to your Claude account first (see **How to install**).

1. Use one channel for all your trips, such as "Travel". Files stay with their channel.
2. Tell it about the trip: *"Plan my Coast Road Trip."* The plugin saves the plan, the spending spreadsheet and the offline pack in the channel's `travel-plans` folder, with a list of your trips.
3. When you come back, just ask. The plugin works out which trip you mean, and asks if two could fit: *"Move dinner in Port Haven to 8 pm."*
4. To see a file yourself, ask for it: *"Send me the current plan."* Duet attaches a copy. **That copy doesn't update,** so ask for a fresh one after a change.

**Bring a trip over.** Attach the plan and its spending spreadsheet in the channel and say *"Move this trip here."* The plugin checks that they belong together, asks once, and saves them. From then on the channel has the live copy.

**A briefing each morning.** Say yes when it's offered, and each day of the trip gets its own scheduled briefing. Scheduled runs in Duet can't open the trip's files, so each one carries a short copy of its day, without confirmation numbers or amounts. When you change the plan, the plugin updates the copies it affects. Every briefing says when its copy was made. For the live version, ask *"What's the plan today?"* in the channel.

Worth knowing:
- **This is lightly tested,** on short made-up trips. The plan was still there the next day, and edits were saved. A changed dinner time reached the next morning's briefing, which arrived on time and matched the plan. A change just before a briefing, and briefings for a whole real trip, haven't been tried.
- So far, an attachment is the only way we've found to open the files.
- Your saved settings may not reach Duet. The plugin asks for your home airport and other defaults there, and offers to keep them in the trips folder.
- Duet keeps the files on its computer in the cloud, not on yours. We haven't found a stated limit on how long they're kept, and deleting your Duet data may remove them. Save your own copy before you travel.

---

## ⚙️ Settings

Set a few defaults once and you won't have to repeat them on every trip. **Installing doesn't ask for them.** To set them in Claude Code, run:

```
/plugin configure travel-planner@cookiesncache-marketplace
```

Every field is optional. Leave any blank and Claude asks when a trip needs it. Cowork and chat don't have these settings, so Claude asks there too.

| Setting | Used for |
|---|---|
| Home currency | Your budget and spending totals (e.g. `EUR`). Unset, it's inferred per trip, falling back to USD. |
| Home airport | The default departure and return airport (e.g. `SFO`), so departure-day pacing and airport-transfer prep start from home. |
| Nationality | Visa and entry checks on international trips. Passport expiry is still asked per trip and never stored. |
| Dietary needs | Filtering dining picks. Covers you only; companions are asked per trip. |
| Accessibility needs | Filtering activities and relaxing the pacing. Covers you only. |

Anything you say about a specific trip wins over a setting, for that trip only. At the start of planning, Claude says in one line which defaults it's using.

Worth knowing:
- To change a setting later, run the same command, or `/config` (Claude Code 2.1.269 or later). You can also edit the plugin's entry under `pluginConfigs` in `~/.claude/settings.json`.
- The values are stored as **plain text** in your settings file. They aren't marked sensitive, because a sensitive value can't be read by the plugin's skill. If you'd rather not store your nationality, dietary needs, or accessibility needs, leave them blank.

---

## 🔒 How it stays reliable

Three things keep you in control, with no setup:

- **Confirm before write.** Before Claude writes anything to a connected app, it asks you once for the whole batch: exactly what it'll create and in which app, and you pick what goes in. You get a question card where the app has one, and a message with numbered choices where it doesn't. Nothing is written until you answer, and silence never counts as a yes.
- **Sync-back check.** After trip details go to a connected app, a check runs before Claude finishes. If one of them isn't recorded in your travel plan, Claude is sent back to record it, so the plan doesn't silently fall behind. The check switches on only for those writes. In every other session, and on a trip you don't sync to an app, it never runs.
- **Read-only helpers.** The parts of the plugin that read your email and finance apps are told never to change anything there. Where Claude Code runs plugin hooks, a small check also refuses the attempt. Elsewhere, and on Windows without Git Bash, their instructions are the only guard.

Your plan file carries a **Sync State** section: a small ledger of what's synced where, and of what you've declined, so it's never suggested again.

Worth knowing:
- The first time trip details are about to go to an app, Claude Code may ask whether to use the skill `travel-planner:sync-check`. That's the check above. Choose "don't ask again" to approve it for that folder. If you say no, Claude still records its changes, just without the automatic check.
- The plugin keeps a small state file at `.claude/travel-planner.local.md` in your project so it can find your trip across sessions. If the project is a git repository, add `*.local.md` to `.gitignore`. In a shared folder, such as a Claude Duet channel, the same list is a visible file in the `travel-plans` folder.

---

## 📥 How to install

**On your Claude account,** for claude.ai, the desktop app, Cowork and Claude Code: open [your plugins page](https://claude.ai/customize/plugins), select **Add → Add marketplace**, enter `cookiesncache/claude-plugins`, and add "Travel planner".

**In Claude Code only,** run this in a session (2.1.275 or later):

```
/plugin install travel-planner --marketplace cookiesncache/claude-plugins
```

Or run this in your terminal (2.1.292 or later):

```
claude plugin install travel-planner --marketplace cookiesncache/claude-plugins
```

On an older version, [add the marketplace](https://code.claude.com/docs/en/plugins/install#add-a-marketplace) `cookiesncache/claude-plugins` first, then install `travel-planner@cookiesncache-marketplace`.

Then start a new session so the plugin loads. To save your home airport and other defaults, see **Settings** above.

---

## 🔄 How to update

- **On your Claude account:** on [your plugins page](https://claude.ai/customize/plugins), choose **Check for updates** for the marketplace. This is also the copy Claude Duet uses. **Sync automatically** alone isn't enough: in our experience it doesn't pick up new releases of this plugin.
- **In Claude Code:** run `claude plugin update travel-planner@cookiesncache-marketplace` in your terminal. To get updates on their own, run `/plugin`, open **Marketplaces**, select the marketplace, and turn auto-update on ([details](https://code.claude.com/docs/en/plugins/install#keep-plugins-updated)).

These are two separate copies, so update the one you use. Then start a new session so the new version loads.

---

## 💬 How to trigger it

Just mention a trip:

- *"I'm flying to Tokyo in September, help me plan it"*
- *"Planning a road trip, what am I missing?"*
- *"Can you set up my Portugal trip in Todoist?"*

Or type a skill's name for a direct entry point:

*Run the flow:*
- `/travel-planner:plan` — start a new trip from scratch
- `/travel-planner:checkin` — pick up an existing trip and see what's changed
- `/travel-planner:enrich` — add activities/dining and keep the plan realistic (discovery ↔ feasibility loop)

*Just one thing:*
- `/travel-planner:discover` — find more to do (events, activities, dining)
- `/travel-planner:feasibility` — is this itinerary realistic, affordable, safe?
- `/travel-planner:readiness` — what do I still need to prepare and pack?
- `/travel-planner:scan` — scan email for new confirmations and cancellations
- `/travel-planner:status` — a quick read-only snapshot of where things stand
- `/travel-planner:offline` — before you go: a PDF of the trip that works with no signal, plus a share copy without confirmation numbers for someone at home
- `/travel-planner:today` — during the trip: today's briefing, and a re-plan when the day slips (`tomorrow` for the night-before preview)
- `/travel-planner:wrapup` — after the trip: actual cost against bookings and budget, refunds and claims still open, and a trip summary
