# Itinerary Integration

The full instructions for **Step 2**: building the plan's day-by-day content, and everything that's generated from it.

## Step 2, in order

Build out the plan from what Step 1 gathered, and confirm updates before writing them (gate 1).

1. **Write the plan file** in the trip's home (`trip-home.md`). It's always a named markdown file, such as `tokyo-itinerary.md`, even when an itinerary app is connected and even when the itinerary page is published. Use lowercase, hyphens for spaces, and no special characters. For several destinations, use the first or main one. For a returning user, update the existing files in place; never regenerate them from scratch.
2. **Give it its standing sections:** `## Bookings` (identity, no amounts), a one-line `## Spending`, and `## Sync State` at the end. Every item carries an inline ID (see `sync-protocol.md`). When the file is first created:
   - seed `## Sync State` with a `declined` row for anything the user declined during intake, and a `cancelled` row for a booking that turned out to be cancelled;
   - make sure `.claude/travel-planner.local.md` lists this trip in `trips`, so later sessions can find it. Append to the list; never overwrite other trips.
3. **Generate the spending file** next to it: `<dest>-spending.xlsx`, with live formulas (`spending-integration.md`). Regenerate it whenever a booking is confirmed, check the totals, and refresh the `## Spending` line. The plan itself never holds a money table.
4. **Fill in what each stay includes** when a lodging booking is captured: from the brand table, or from the read-only `lodging-intel` agent when the table doesn't match. The same write, with the same authorization, gives the `## Bookings` row its **Includes** value and puts the included meals in the day body as timed lines (see `### Includes` below).
5. **Publish the itinerary page** by default. Confirm the first publish for each trip, because it uploads the plan and its confirmation numbers (see `## The itinerary artifact` below). If publishing isn't available, say so once and carry on with the markdown file. A trip from before this default gets one offer (`### Migrating an existing trip`).
6. **Offer the itinerary app,** if one is connected, on top of the file and the page (`## Syncing to a connected itinerary app`).
7. **Enrich the plan.** Once the baseline exists, run the read-only `activity-discovery` agent and let the user pick from what it finds (`discovery-integration.md`). Then go to Step 3.

**An offline pack stays current.** If the trip's state-file entry records an `offline_pack`, regenerate both PDFs as part of any confirmed change to bookings, stays, fixed times or `## Emergency & contacts`, and say in one line to replace the copy on the phone. They're local files, so this needs no separate confirmation (`offline-pack.md` → `## Keeping it current`). The first pack is made on request (`/travel-planner:offline`, "a printable itinerary", "something to send my mom") or through the offer in Step 1.

**Scheduled briefings stay current.** If the trip's `daily_briefing` lists routines, renew the copies a confirmed change touches, in the same turn (`briefing-copies.md` → `## Renew the copies`).

**Changes during the trip.**
- When the traveler drops a stop or downgrades a booking, record it in `## Cut log` with one reason code, and strike it through in its day (see `## Cut log` below).
- When a day's stops change, re-run the route-order check for that day, and note any `+X min round trip` backtrack before the traveler sets off (`feasibility-integration.md` → `## Route order and backtracks`).
- When the traveler says the day has slipped, re-plan the rest of it (`daily-briefing.md` → `## Re-planning when the day slips`).

## Structure

Organize the plan by day. For each day include:
- Date and location
- Transport legs (departures, arrivals, transfers)
- Accommodation (both check-in and check-out dates), with any **included meals** as timed lines (see `### Includes` below)
- Activities and bookings with times where known, **ordered along the day's direction of travel**, with the added time on any stop that doubles back (see `### Route order and backtracks` below)
- Any relevant notes (e.g. confirmation numbers, addresses)
- Items cut along the way, struck through with their reason (see `## Cut log` below)

### Route order and backtracks

Within each day, list stops in the order the day actually drives them: along the direction of travel, from the morning's lodging toward the night's. When a stop sits behind the traveler (back across a bridge, south of a turnoff while heading north), keep it if they want it, but say what it costs on its own line, from feasibility's `backtrack` finding:

```markdown
- Harbor ice-cream stop, Bayview — +50 min round trip, opposite direction (the airport is south of town)
```

The traveler weighs it before the day starts instead of discovering it in the car. Re-check whenever the day's stops change — a moved dinner can turn an on-route stop into a backtrack (see `feasibility-integration.md`).

## Cut log

When the traveler drops a planned stop or downgrades a booking **during the trip** ("skip the lighthouse, we're behind"), record it: strike the item through in its day and append a reason code, then add a row here. Recording a cut the user just made is a user-directed change, so it needs no separate confirmation.

```markdown
## Cut log

| Date | Item | Reason | Note |
|---|---|---|---|
| 2026-06-17 | Lighthouse viewpoint | time | ran late out of Cedar Cove |
| 2026-06-18 | Example Bistro dinner → dessert only | interest | inn served dinner |
| 2026-06-20 | Harbor ice-cream stop, Bayview | backtrack | north of town, airport south |
```

Reason codes — exactly one per cut: **`time`** (ran out of day) · **`backtrack`** (doubled back) · **`interest`** (no longer wanted) · **`closed`** (shut, gone, or out of season on the day) · **`budget`** (cost) · **`weather`** (rain, cold, fog, or heat made it not worth it — kept apart from `interest` so a wet day doesn't read as a dull pick). Infer the code from what the traveler said; ask in a few words only if nothing they said points to one. A downgrade (dinner → drinks) is logged as a cut with its reason. The Follow-up wrap-up reads this table to propose a pace adjustment for the next trip (see `trip-wrapup.md` → `## 3. Learn from the cuts`).

## Emergency & contacts

What the traveler needs when something goes wrong, written into the plan right after its header so the offline pack (see `offline-pack.md`) and the artifact can show it. It's filled by the read-only `trip-readiness` agent in `emergency` mode, the first time an offline pack is made, and proposed under gate 1. The traveler can add to it at any time.

```markdown
## Emergency & contacts

*Looked up 2026-06-01; check a number before relying on it.*

- **Emergency (police, fire, ambulance):** 911
- **Nearest 24-hour ER:**
  - Jun 12, river town: Example Valley Medical Center, 100 Main St · (555) 010-0142 · ~10 min
  - Jun 13–15, park lodge: park clinic (not an ER; open 9–5) · (555) 010-0177 · nearest ER is Example County Hospital · ~1 h 30
- **Roadside assistance:** the rental company, (555) 010-0190 (also on the rental agreement)
- **Trip protection:** card benefits administrator, (555) 010-0123 (also on the back of the card)
```

*(Example numbers are fictional. Real ones come from the agent's cited sources.)*

- **Embassy or consulate** lines appear only for international trips.
- **Policy and membership numbers** are added only from the traveler or a captured confirmation, never looked up. The pack puts them in the traveler copy only.
- It's a plan section like any other: the artifact shows it, and edits go through gate 1. It needs no Sync State row.

## Bookings

The plan holds booking **identity** here — no amounts. This is the dedup anchor (email confirmations match its `Confirmation #` column), what the sync-back check looks for, and what the agents read. The money — amounts, totals, budget — lives in the standalone spending file (see `## Spending` below and `spending-integration.md`).

Whenever a booking is captured to the plan (from email, user input, or a connector), add a row. Adding the row is part of the same plan write that captured the booking — it carries the same authorization, so no separate confirmation is needed beyond what already approved capturing the booking. The same write also adds the booking's spending-file row and its Sync State row.

**Do not add a row for a booking that was not captured as confirmed** — e.g. a payment-rejected or declined confirmation (see `email-integration.md`). Those are flagged "needs attention" and never appear in Bookings or the spending file.

Format:

```markdown
## Bookings

| ID | Item | Confirmation # | Payment status | Includes |
|---|---|---|---|---|
| tyo-bk1 | Tokyo flight (JAL 123) | ABC123 | paid in full | — |
| tyo-bk2 | Hotel Shinjuku (3 nights) | XYZ789 | pay at property | Breakfast buffet 6:30–10 (brand standard); parking ¥2,000/night [likely included — confirm at check-in] |
| tyo-bk3 | Sushi-making class | DEF456 | unknown | — |
| tyo-bk4 | Ryokan Hakone (1 night) | GHI012 | deposit paid | Kaiseki dinner 6–8 PM; breakfast 7:30–9 [likely included — confirm at check-in] |
| tyo-bk5 | Business hotel Kyoto (2 nights) | JKL345 | pay at property | none found |
```

**Payment status** uses the spending file's evidence-based enum — `paid in full` · `deposit paid` · `pay at property` · `points` · `unknown` — and the same rules: a status other than `unknown` or `pay at property` needs a receipt or charge, never just a rate label (see `spending-integration.md`).

**Contact details** for a stay or the car go in its Item cell after the name: `Example Motel, Bayview (1 night) · 100 Example Hwy, Bayview · (555) 010-0150 · in 3–9 PM, out 11 AM`. That's what the offline pack reads. They're captured from the confirmation when it has them, or filled by `lodging-intel` when a pack is made. Door, lockbox and gate codes come only from the traveler's confirmation; they never go in the artifact, only in the traveler copy of the pack.

(An unpriced booking like `tyo-bk3` — confirmed but no amount yet — still gets a row here; its Amount stays blank in the spending file until known.) The ID column uses the same item IDs as the plan body, the Sync State ledger (see `sync-protocol.md`), and the spending file (column A) — a three-way join. Bookings is the identity view, Sync State is the sync view, the spending file is the money view, all joined by ID.

### Includes (lodging rows)

What a stay includes — meals, evening receptions, and the fees and amenities that change the rest of the day. It's filled in two tiers, cheapest first:

1. **Brand table (free).** Match the property against `lodging-brands.md`. On a hit, write its value with ` (brand standard)`. No agent, no search.
2. **`lodging-intel` (only for the rest).** Independents, B&Bs, inns, resorts, and package rates are batched into **one** agent run per trip, and its `includesSummary` is written in.

Neither tier takes anything from the confirmation email or rate label: small inns and B&Bs routinely include an evening meal while the confirmation says "Room Only" (see `email-integration.md`).

- **Values.** A short summary with times — e.g. `Breakfast (a la carte); evening wine hour + light dinner ~6–7` — or **`none found`** when the lookup ran and found nothing. **Blank means "not looked up yet"** and is the backfill trigger; never leave a looked-up row blank, and never write `none found` without a lookup. Non-lodging rows carry `—`.
- **`[likely included — confirm at check-in]`** — append to any value that lists an included **meal** found by lookup — brand table or `lodging-intel` — rather than stated on the confirmation itself. A lookup is strong evidence, not proof: at one small inn the confirmation said "Room Only" and staff handed over a priced breakfast menu, then didn't charge for it. Remove the marker only when the user reports the property confirmed it, or the confirmation itself states the meal. It doesn't lower the overlap check's confidence; it tells the traveler to ask.
- **`(unverified)`** — append to any item whose only support is reviews older than ~18 months.
- **When it's written.** On capture, the Includes value rides the same authorized write that adds the `## Bookings` row — no separate confirmation. **Backfilling** an existing row is a Claude-initiated plan update and goes through gate 1 (one confirmation for the batch).
- **Day-by-day body.** Also place each included meal in its day as a timed line under the accommodation — e.g. `Included at inn: evening wine hour + light dinner ~6–7 PM — likely included, ask at check-in (source: the inn's website)` — on every night (dinner) or morning (breakfast) the stay covers, minus any `exceptions` the agent reported. This is what feasibility reads as a meal block, and what the artifact renders in the day card.
- **Tables written before this column existed.** Add the column on the next write to the plan; existing lodging rows start blank and are picked up by backfill.
- **Plans whose `## Bookings` is a bullet list** (written before the table format). Convert it to the table in the same write as the backfill. Keep every row's ID, confirmation number, and details; move addresses, phone numbers, and history notes into the Item cell rather than dropping them. Propose the conversion with the Includes values under gate 1, saying plainly that it's a format change and nothing is removed.

The artifact is rendered from the markdown, so the Includes column and the day-body lines appear in its bookings table and day cards with no separate step.

## Spending

A standalone spreadsheet — `<dest>-spending.xlsx`, generated with live formulas — owns the money. The plan keeps only a **one-line summary + pointer** here, never an editable money table. See `spending-integration.md` for the schema, generation, and how to check the totals.

Format:

```markdown
## Spending

Trip total **$1,533** of **$3,000** budget · **$1,467** remaining · **$603** due at property · **$240** balance still to be charged.
Full breakdown with live formulas: `tokyo-spending.xlsx`.
*(1 unpriced booking not yet in the total · 1 payment unverified.)*
```

- The summary is a **read-only echo** of the recalculated spending file — refresh it after every change; never hand-edit it to disagree with the file.
- **Amount unknown** (not in the confirmation, or imported from a connector that carries no price) — the spending file leaves that Amount blank (excluded from the total, never counted as $0); append the "N unpriced bookings" note here so Remaining is never silently wrong.
- **No budget set** (from intake, Step 1) — omit the budget and remaining figures until one is established.
- **Payment status unknown** — append "N payments unverified" so a booking with no charge evidence is never read as settled.
- Drop any figure that's zero (no "$0 due at property").

## Spending in deliverables

Do not embed an independently-editable money table in any itinerary deliverable (the Claude artifact, exported doc, Word file, PDF, shared note) — it is instantly a second copy with nothing keeping it in sync, the same drift that hit the task checklist. Reference the spending file instead — e.g. *"Full spending breakdown: `tokyo-spending.xlsx`."* If the user explicitly wants a printable budget, render a clearly-labeled point-in-time snapshot (the `<dest>-spending.csv` export in `spending-integration.md`) — *"Spending snapshot — [date]. Live figures in `tokyo-spending.xlsx`."* — regenerated on demand, never hand-edited.

The offline pack's traveler copy is the one exception, and a narrow one. It shows only what's **due in person** (per booking, plus the total), because that's what the traveler needs at a front desk with no signal. It labels those amounts as a snapshot and points to the spending file for the rest. No budget, booked totals or spending table.

## The itinerary artifact

**Publish the itinerary as a Claude artifact by default.** `<dest>-itinerary.md` remains the source of truth; the artifact is a live page rendered *from* it. Same generated / labeled / never-hand-edited discipline as the spending CSV snapshot — derived, not a second original.

**Know what publishing actually does before you offer it.** An artifact is not a local render: Claude Code uploads the page to Anthropic's servers and hosts it at a private URL on claude.ai, where it updates in place as the session continues. For this plugin that payload is unusually sensitive — confirmation numbers, lodging addresses, and the exact dates the traveler's home is empty. Treat the first publish for a trip as an **external write** and confirm it explicitly, in the plugin's own words, naming what goes up and where:

> "Publishing your itinerary creates a private page on claude.ai — it uploads the day-by-day plan and your booking confirmation numbers to Anthropic's servers. Only you can see it until you share it. Want me to publish it?"

- **Confirm once per trip, in the plugin, not just the harness.** Claude Code prompts for a publish in Manual and Accept-edits permission modes, but in Auto mode a classifier can approve it with no prompt shown — so a plugin that relied on the harness would silently ship the user's confirmation numbers offsite. Ask anyway. After the user approves for a trip, later refreshes of that same artifact need no re-ask.
- **Publish the markdown plan file itself** where you can. `.md` is a supported source type and renders as a styled document page, so the artifact is literally the plan rather than a re-rendering of it — nothing to drift. Reach for a purpose-built HTML page only when the user wants something the markdown can't express, and even then generate it *from* the plan.
- **One artifact per trip, updated in place** — never a new page per change. Record its URL under the trip's `itinerary_artifact` in the state file (see `sync-protocol.md`) so later sessions refresh the same page.
- **Title it after the trip** — e.g. *Tokyo — 12–20 Sep 2026*.
- **Refresh at checkpoints, not on every keystroke.** A styled page costs real output tokens. Refresh after a batch of confirmed changes settles (end of discovery, end of the feasibility loop, after an import), whenever the user asks, and always before they share it. **If the artifact has been shared, tighten to every confirmed change** — a stale page someone else is reading is worse than no page.
- **It is a view, not a store.** Never let the artifact hold a fact that exists nowhere else. `## Sync State` stays in the markdown file only: the sync-back check looks at the file, not the page, and sync history has to survive a session that never publishes.

### Availability — and what to do without it

Publishing requires **all** of: a Pro, Max, Team, or Enterprise plan; a session signed in to a claude.ai account via `/login` (API keys, LLM-gateway tokens, Bedrock, Vertex, and Foundry sessions cannot publish); the Anthropic API as the model provider; an org without CMEK, HIPAA, or Zero Data Retention; and Claude Code CLI ≥ 2.1.183 or desktop ≥ 1.13576.0. It is off by default in Agent SDK, GitHub Action, and MCP-server contexts, and when `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC` is set.

When any condition fails, Claude writes a local HTML file or reports that it cannot publish. **Say so once, plainly, and carry on with the markdown plan** — the trip is fully functional without a page. Do not re-raise it every session, do not treat it as an error, and never skip or thin the markdown write to compensate. Record `itinerary_artifact: unavailable` so the next session doesn't retry pointlessly; clear that value if the user says they've signed in.

### What the artifact carries

The day-by-day body and the `## Bookings` identity list. It does **not** carry:

- an editable money table — reference the spending file instead (see `## Spending in deliverables` above). An artifact is a single self-contained page with no relative links, so write the spending file as a **name in plain text, never a link** — a viewer who isn't on the traveler's machine has no way to open it.
- a task checklist when a task connector is connected (see `## Tasks in deliverables` below)
- the `## Sync State` ledger — internal bookkeeping, file-only

### Sharing

Artifacts are private to the author until shared, and shareable from the page header. This is the "share the itinerary with a contact at home" case: when a solo traveler is told to leave their plans with someone, the artifact is the thing to send. Mention it there — but let the user do the sharing, and **never share or widen an artifact's audience on their behalf.**

**A shared artifact shows the confirmation numbers.** For a contact who should see where the traveler is but not be able to manage their bookings, or who needs a file rather than a link, the offline pack's **share copy** is the better thing to send (see `## The offline pack` below). It has the same trip with no confirmation numbers, references, money or codes. The traveler sends it; the plugin never does.

## The offline pack

The artifact needs a signal. The offline pack doesn't. It's two PDFs generated from the plan and saved next to it:

- a **traveler copy** with every confirmation number, address, phone, check-in time and emergency contact;
- a **share copy** for someone at home, with those numbers removed in code.

It's offered once per trip when departure is within 14 days, and made on request with `/travel-planner:offline`. Once one exists, it's regenerated along with any confirmed change to bookings, stays, fixed times or emergency contacts. Same generated / labeled / never-hand-edited discipline as everything else derived from the plan. Full spec: `offline-pack.md`.

### If the user edits the artifact

Treat it as an import, because that is what it is — a change made outside the source of truth. Surface it, confirm under gate 1, write it into the markdown plan, then refresh the page. Never leave an artifact edit as the only copy of a fact.

### Migrating an existing trip

A trip planned before artifacts became the default has a markdown plan and no page — its state-file entry has no `itinerary_artifact` line. First rule out a page that already exists: check for a legacy `artifact_url` key or a claude.ai artifact link in the plan's header (see `sync-protocol.md`). If there is one, record it and skip the offer. Otherwise, on the first session that touches such a trip, **offer once**, and because this is a first publish, the offer carries the upload disclosure above:

> "This trip's itinerary is markdown-only. I can publish it as a private page on claude.ai — that uploads the day-by-day plan and your confirmation numbers to Anthropic's servers, visible only to you until you share it. The markdown file stays the source of truth either way. Want me to?"

- **Accepted** — publish from the current markdown file and record the URL in the state file. This is a publish, not a re-plan: do not regenerate the trip's content from context or connectors, and do not run discovery or feasibility as part of it.
- **Declined** — record `itinerary_artifact: declined` and never ask again for that trip. Same durability rule as a declined booking: a decline that evaporates re-surfaces next session and becomes nagging. The user can still ask for one at any time.
- Migration **never** rewrites, moves, or deletes the markdown file, and never changes `plan_file`. Nothing about the trip's sync state, spending file, or connector rows is touched.

## Syncing to a connected itinerary app

If an itinerary app or notes tool is connected (Wanderlog, Notion, Google Docs, etc.), offer to export the plan there in addition to the markdown file, matching the app's native structure where possible. Import any changes made in the app back into the plan (and update the markdown file accordingly). Gates and Sync State recording: see `sync-protocol.md`. If multiple itinerary apps are connected, ask the user which to sync to and record the choice in the state file.

## Tasks in deliverables

Do not embed an independently-editable task checklist in any itinerary deliverable (the Claude artifact, exported doc, Word file, PDF, shared note, etc.) when a task connector is connected. An embedded list is immediately a third copy with nothing keeping it in sync — it will drift (confirmed in real use: a dropped task stayed in the docx while seven newer tasks were missing from it, all while Todoist and the plan's `## Tasks` were current).

- **Connector connected:** replace the checklist with a reference — e.g. *"Tasks live in your Todoist [Trip Name] project."* Never duplicate the list.
- **No connector:** an inline task list in the deliverable is acceptable; the plan's `## Tasks` is the only copy, so the deliverable and the source of truth are the same document. (The Claude artifact is exempt either way — it is a re-rendered view of the plan's `## Tasks`, not an independent copy, and it is regenerated rather than edited.)
- **User explicitly requests a printable checklist:** render it, but label it clearly as a point-in-time snapshot — e.g. *"Task snapshot — [date]. Authoritative list is in [app]."* Regenerate it from the current plan+connector state on demand; never hand-edit it after generation.

---

## Updating

Gate 1 applies to Claude-initiated updates (see `sync-protocol.md`). For returning users, update only what's changed — do not regenerate the full plan unless asked. After any confirmed change to the plan body, re-render the trip's artifact (see `## The itinerary artifact`); the markdown write and the re-render are one operation, not two decisions. The same goes for the offline pack, if the trip has one. Regenerate it with any confirmed change to bookings, stays, fixed times or `## Emergency & contacts`, and say in one line to replace the copy on the phone (see `offline-pack.md` → `## Keeping it current`).

If the prior markdown file cannot be located in the current session, check `.claude/travel-planner.local.md` first — each trip entry records its `plan_file` path (see `sync-protocol.md`). Then:

- **State file missing too** — scan the project for a `*-itinerary.md` plan file (per Step 1); if none is found anywhere, ask the user whether to regenerate the plan from context and connected tools, or start the first-time flow from scratch.
- **State file present but its `plan_file` doesn't resolve** (the file was renamed, moved, or deleted) — say so explicitly; do not silently proceed on a dangling pointer or start a duplicate plan. Scan the project for a renamed/moved `*-itinerary.md` that matches the trip and, if one matches, repoint the state file at it. If none matches, ask whether to regenerate from context and connectors — noting that any decline/sync history in the lost file can't be recovered — or to supply the correct file.
