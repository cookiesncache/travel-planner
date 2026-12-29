# Intake

The full instructions for **Step 1**: find out which trip this is and whether it already has a plan, then either check in on that plan or gather what a new one needs. The last section, `## What the answers change`, applies to every later step.

## Before asking anything

Load context from every connected tool first, and again whenever the user asks to update their trip's status. Use what you find, along with the conversation, to choose a path:

- **Returning user:** a travel plan for this trip already exists from an earlier session. Go to `## Returning user`.
- **First-time user:** there's no plan for this trip yet. What's said in the current conversation doesn't make someone a returning user. Go to `## First-time user`.

Two rules hold on both paths:

- **Only ask about what genuinely can't be inferred.**
- **Take their word for it.** If the user says something is done, treat it as done and focus on what's still ahead.

## Returning user

### 1. Find the trip

Read `.claude/travel-planner.local.md` if it exists. Its `trips` list names every known trip and its plan file, with `active_trip` as the default (see `sync-protocol.md`). If the request could match more than one trip, ask which they mean.

If the state file is missing, scan the project directory for `*-itinerary.md` plan files before concluding there's nothing. Only if none is found anywhere, say so and ask whether to start fresh.

### 2. Reconcile in both directions, then propose

- **New or changed in email.** Run the read-only `booking-intel` agent to scan email. It returns `missing` confirmations, `flagged` items, `cancelled` or changed items, and new `payments` evidence, already checked against the plan: confirmations are matched by confirmation number against `## Bookings`, and `declined`, `untracked`, `cancelled` and `orphaned` items are skipped. See `email-integration.md` for how to handle each.
- **What each stay includes.** This covers any lodging just captured, and any `## Bookings` lodging row whose **Includes** value is blank (the backfill case).
  - Fill Includes from the brand table (`lodging-brands.md`) first. Run the read-only `lodging-intel` agent **once, batched**, only for the properties the table doesn't match. Together they find breakfast, evening receptions that are really dinner, fees and parking. Never trust the confirmation or the rate label for this.
  - Propose the values under gate 1 with the rest of the reconcile. Then run the **included-meal overlap check** (`feasibility-integration.md`), for an in-progress trip too, over the remaining days.
  - Skip the backfill and the check for a trip that has fully passed, unless the user asks.
- **Gone from connected apps.** Read each connected tool and compare it with `## Sync State`.
  - Mark a `synced` row `orphaned` only when the read is **conclusive**: a direct fetch of its remote ID returns not-found, or a complete, unfiltered listing leaves it out. A partial or scoped read, a tool error, or a task filtered out because it's closed is **not** an orphan. A task completed in the app is a status change, so fetch completed tasks too.
  - Offer the cleanup again for any row marked `cleanup pending`, meaning an earlier cleanup that was denied or failed.
  - Set a `synced` row to `stale` if the remote item's key fields no longer match the plan body.
  - This comparison stays in the main thread, not an agent (see `sync-protocol.md`).
- **Propose, don't apply.** Present everything together: additions (from `missing`), removals and flags (from `cancelled` and `orphaned`), and status changes. Get the user's confirmation before writing (gate 1), then apply it as `sync-protocol.md` says: re-status the rows, and clean up in connected apps after gate 2.
  - The plan is the deduplication anchor, so never surface a handled item as new.
  - A *new* confirmation number for the same vendor and dates as a `cancelled` or `orphaned` item is a re-booking. Surface that one.

### 3. Confirm the baseline

Present the plan and get explicit confirmation before going on. Don't start writing until the user approves.

If the trip's state-file entry has no `itinerary_artifact` line, the trip predates the itinerary page. First check for a page that already exists (a legacy `artifact_url` key, or an artifact link in the plan's header; see `sync-protocol.md`) and record it if you find one. Otherwise offer the page once here, and record the answer (its URL or `declined`) so it isn't asked again. Declining changes nothing about how the trip works.

### 4. Route by trip dates

- **The trip is ahead.** Run the full workflow, Steps 2–7, only where something needs updating.
  - If the state-file entry has a linked `trip_savings` source (or a legacy `savings_goal`), include one line of its progress in the summary (`finance-checks.md`).
  - If the trip departs within 14 days, the plan has bookings, and the entry has no `offline_pack` line, offer the **offline pack** once: a PDF that works with no signal, plus a share copy without confirmation numbers for someone at home (`offline-pack.md`). Record the answer either way.
- **The trip is under way.** Lead with **today's briefing** (`daily-briefing.md`): the day's fixed times, the weather, money due in person, tonight's to-dos, and a new plan for the day when it slips.
  - Then run Step 2, and Steps 5–7 scoped to tasks in The Trip category.
  - Skip Step 3 (feasibility) and Step 4 (readiness). Pacing and prep are moot once travel is under way.
  - When the traveler asks how they're doing on budget, run the **spend-so-far** check (`finance-checks.md`). Never run it unasked.
- **The trip is over.** Run the **trip wrap-up** (`trip-wrapup.md`): what the trip really cost, the follow-ups that have deadlines, a pace adjustment learned from the `## Cut log`, and a `## Trip summary` in the plan. It ends by setting the trip's `status: done` in the state file.

Summarize what you found, then go on only where an update is needed:

> "Looks like you're flying to Tokyo in September — solo trip, flights and hotel already in your plan. Found a new tour confirmation in your email that's not captured yet. Want me to add it and check what else is still ahead?"

## First-time user

### 1. Look in email first

If email is connected, run the read-only `booking-intel` agent to surface booking confirmations that match the trip, and any cancellations, before generating the plan. Present what isn't captured yet and let the user confirm it.

There's no plan or Sync State yet, so three cases need care:

- **A `cancelled` finding means don't add that booking.** If a `missing` confirmation for the same vendor and dates also turns up, treat it as cancelled, and seed a `cancelled` row when Step 2 creates the plan.
- **A booking the user declines before the plan file exists** has to be remembered. Record its `declined` row when Step 2 creates the plan, or it comes back next session.
- **Write the state file as soon as the destination is known** (see `sync-protocol.md`), so the trip can be found again.

### 2. Gather what's missing

Ask only for what connected tools and the conversation don't already tell you:

- **Destination and dates.** Infer them from the user's message if you can.
- **Trip type.** Infer it from the destination and transport: "driving to the coast" is a road trip, "flying to Tokyo" is international.
- **Who's traveling.** Solo, couple, group, or family with kids (and their ages if relevant).
- **Pets.** Coming along or staying home.
- **Budget and home currency.** The total trip budget, if the user has one in mind, and the **home currency** it's tracked in.
  - Use the home-currency setting (**Traveler defaults** in the skill) when it's set. Otherwise infer it from where the user lives or the currency they name the budget in, and default to USD if unclear.
  - It feeds the spending file's Trip budget, home currency and Remaining figures. Bookings in other currencies are converted there, with the native amounts kept.
  - With no budget, leave it unset. The spending file omits those figures until there is one.
  - **Affordability offer (opt-in).** Only when a personal-finance app is connected and the user hasn't given a budget, add one clause to the budget question, not a separate prompt: *"Any budget in mind? If not, I can check what fits using Monarch"* (name the connected app). If they accept, run the read-only `trip-affordability` agent and present its figures as `finance-checks.md` describes. The figure they pick becomes the Trip budget. If they ignore or decline it, or no finance app is connected, ask nothing more and never offer it again. They can still ask *"can I afford this trip?"* later.
- **Origin** (trips with flights). The airport the trip leaves from and returns to. Default to the home-airport setting. Ask only when that's unset, or when the user's message or a booking shows a different airport. Pass it to feasibility (the outbound and return-day legs) and to readiness (getting to and from that airport).
- **What's already booked.** Use what connected tools already showed, and ask only for what isn't known. Capture it as free text, e.g. "flights booked, hotel sorted, nothing else yet".
- **Interests and pace.** What they enjoy (museums, outdoors, food, nightlife), and whether they like a packed schedule or a relaxed one. Infer it if the message makes it clear; otherwise ask briefly. If the state file has a saved **`pace_adjustment`** from an earlier trip, start from it and mention it in one line: *"Last trip you cut 4 stops for time, so I'll plan at most 4 a day — say if this trip is different."*
- **Must-do anchors.** Anything they definitely want to see or do that isn't booked. Record these in the plan, so discovery can dedup against them and feasibility treats them as fixed points it never proposes cutting.
- **Nationality and passport validity** (international trips only). Needed for the visa and entry checks in Steps 3 and 4. Skip the nationality question when the setting is set. Passport expiry is never a setting: check it if offered, and flag it if it falls within 6 months of the return date.
- **Dietary and accessibility needs.** Start from the user's settings when they're set. Otherwise, and for companions, ask only when relevant (a group with mixed needs, a traveler who mentioned a restriction). They filter discovery candidates and relax feasibility's pacing thresholds.

### 3. Write the baseline plan

Generate the plan from what you gathered (`itinerary-integration.md`), and confirm it with the user before going on.

## What the answers change

### Trip type

Use the trip type to decide which checklist items matter (`task-checklist.md` has the item-by-item version):

- **Road trip.** Driving, route planning and vehicle logistics. Skip flight items.
- **Domestic flight.** Flights, with no passport or visa needed.
- **International.** The full admin checklist: passport, visa, insurance, currency, health requirements.
- **City break.** A short stay with lighter logistics. Skip most admin unless it's international.
- **Multi-destination.** Several transport legs, and a higher risk of lodging gaps between stops.

### Who's traveling

**Solo**
- Add: share the itinerary with a contact at home, and set up a regular check-in schedule with them. The offline pack's share copy is made for this, and its "For you" notes carry the check-in schedule (`offline-pack.md`).
- Skip: group coordination tasks.

**Couple**
- Add: dining reservations in places known for competitive bookings (major food cities, peak season).

**Group**
- Add: shared itinerary distribution, group transport coordination, a cost-splitting plan.
- Flag: whether the lodging fits the full group.

**Family with kids**
- Add: child-specific packing (medications, snacks, entertainment), a car seat if renting, kid-friendly activity research, conservative daily pacing.
- Add for international trips: travel documents and consent letters for minors, entry requirements for children.
- Flag: whether the lodging suits kids, and flight seat arrangements.

### Pets

- **Staying home.** Add pet care arrangements (sitter, kennel, trusted contact), feeding and emergency vet instructions. Surface pet care explicitly; don't bury it in generic "home care" tasks.
- **Coming along.** Surface the pet tasks from `task-checklist.md` across Preparation and Pre-Departure.

### Interests, pace and needs

- **Interests** bias discovery toward matching categories, and give must-do anchors their weight as fixed points.
- **Pace** scales feasibility's over-packed thresholds: a "relaxed" traveler hits them sooner, a "packed schedule" traveler tolerates more per day.
- **Accessibility needs** add a buffer to feasibility's pacing, filter out inaccessible candidates, and add accessible transport and lodging checks to the tasks where relevant.
- **Dietary needs** filter dining to compatible venues. Flag an incompatible option rather than silently leaving it out.
