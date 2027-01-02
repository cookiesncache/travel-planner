# Feasibility Integration

The full instructions for **Step 3**: a check of the draft itinerary before anything is booked, run by the `feasibility-check` agent. The agent is **read-only**: it never writes the plan or a connector, and never books. It estimates each leg and flags problems; this file defines the rules it applies and how the workflow runs it.

## When the check runs

Right after the day-by-day plan exists (Step 2), and **before** Steps 5–7 (scheduling, task sync, reminders) and before the user books. **Those steps wait for it:** don't export to a calendar, sync tasks or set reminders until the plan has been checked and the user has rebalanced it or accepted the trade-offs. Once transport and lodging are booked, the cheap fixes (rebalance nights, change base towns, swap a leg's mode) are gone, and the trip is stuck in whatever shape it was booked in.

- **Any trip with inter-stop travel** — a road trip, or a multi-destination trip by car, flight, train, or ferry — run automatically.
- **Single-base city break** (no inter-stop travel) — offer it; run a lighter pacing pass (intra-day load and local transfer/airport times), but **still run the non-pacing dimensions** (weather, budget, safety, legality) — they apply regardless of how many bases the trip has.
- **Returning user, already booked** (trip still upcoming) — still run, but frame findings as *manage-only* (reset expectations, minor trims) and note that pre-booking was the time to fix.
- **Trip in progress or already passed** — skip; pacing is moot once travel is underway. **Exceptions** for the remaining days of an in-progress trip: the `included-meal-overlap` check (see `### Included lodging meals`), and the route-order / `backtrack` check on any day whose stops change (see `## Route order and backtracks`) — both were real misses made mid-trip. The daily briefing also applies this file's rules to **today only** (hard deadlines, meal blocks, sunset, weekday hours) when it builds the day and re-plans it (see `daily-briefing.md`).

## Running the loop

1. **Run the `feasibility-check` agent on the enriched plan.** Give it:
   - the plan file;
   - the trip context: party, pace preference, any saved `pace_adjustment` from the state file, accessibility needs, must-do anchors, nationality, origin airport, budget;
   - the spending file: its path and the Trip budget value.

   It checks pacing, route order and backtracks, weather, budget, safety, legality, seasonal routes, opening hours on each day's actual weekday, and fixed windows (sunset, airport and rental hours, fuel stops) across all days. It returns findings with confidence and sources.
2. **Present the findings by day,** each with its confidence, its source, and at least one concrete way to rebalance (see `## Rebalancing options`). When the fix is to swap an activity or a dining pick, you may run `activity-discovery` again for that slot. Pass it the day scope and the **constraints to preserve**, meaning the clean flags that must stay satisfied, so a swap can't bring back a problem the loop just cleared.
3. **Apply what the user chooses:** the swap, their own change, or the plan as it is. Write any change under gate 1. If it affects other days, run the agent again, passing the scope (the day or slot) and the clean flags to preserve. A re-check reports only what changed and any new flag.
4. **Stop at two rounds of re-discovery per conflict,** then ask: *Apply the suggested swap / Find different options / Accept as is and go on* (see `sync-protocol.md` → `## How to ask`). "Accept as is" is on offer from the first round. Findings are **advisory, never blocking**.
5. **Go to Step 4** once every finding is resolved or accepted.

The check informs decisions. It never books, cancels, or writes to a connected app.

## What a "leg" is

Each consecutive pair of stops on a day, plus lodging→first-stop and last-stop→lodging. Every leg has a **travel mode** (drive, flight, train, ferry, transit, walk) and an estimated **door-to-door travel time** — and a distance, for driving.

## Travel-time source

**Use a connected maps app first** when there is one: the main thread looks up the legs and passes them to the agent as `lookups` (`capabilities.md` → `## Maps, weather and prices`). For any other leg, estimate via **WebSearch/WebFetch** for the leg's mode ("driving time A to B", "train time A to B", "flight time A to B", "ferry schedule A to B") and cite the source; if unavailable or inconclusive, fall back to geographic/transport knowledge marked **low confidence**. Always attach a confidence level and source — a guess presented as fact is worse than an honest range.

**Count door-to-door, not in-vehicle.** For flights especially, the day's cost is air time **plus** ~3 h of airport and transfer overhead (getting to the airport, check-in/security, boarding, deplaning/bags, reaching the next city) — a short flight can still consume most of a day. Trains carry light overhead; ferries are schedule-bound.

## Meals (first-class time costs)

Meals consume real time a travel-only model misses — count both parts:

- **Detour** — the *extra* travel to reach an eatery off the through-route and rejoin it, measured against the day's route, not absolute distance. On-route ≈ 0; ~20 min off-route ≈ ~40 min round trip. Estimate via WebSearch where material; attach confidence + source.
- **Dining duration (defaults by venue type — tune here):**
  - Popular / in-demand sit-down (waits common) — ~75–90 min
  - Standard sit-down — ~60 min
  - Casual counter / quick-service — ~30–45 min
  - Tasting / multi-course — ~120 min
- A "lunch" on a long transfer day is often a mid-afternoon *arrival* meal — place it in the timeline, since it shifts everything after it.

Meal detours and dining blocks count toward the day's total like any other time cost.

### Included lodging meals

A meal the lodging includes (from the `## Bookings` **Includes** column and the day-body `Included at …` lines — see `itinerary-integration.md`) is a **meal block at the lodging**: place it in the day's timeline at its service window, with zero detour when the traveler is already there. An evening reception counts as a meal block only when its `mealReplacement` is true (or the Includes text describes food as a dinner/buffet/meal); a wine-and-cheese hour is a short optional stop, not a meal.

**`included-meal-overlap`** — a dining reservation or planned meal that falls on a night (dinner) or morning (breakfast) whose lodging includes that meal. Flag it, cite the Includes source, and offer:

- **Skip** the outside meal (and cancel the reservation — the user does that; the plugin never cancels).
- **Move** it to a night without an included meal.
- **Downgrade** it to drinks or dessert after the included meal, when the timing fits.

An included meal marked `(unverified)` still flags, at lower confidence, with a suggestion to confirm with the property. An Includes value of `none found` or a blank value never flags.

**This check is plan-local and runs for upcoming and in-progress trips alike.** Unlike the rest of feasibility, it needs no search and isn't moot once travel is underway — the real miss happened on the night itself. Once a trip has **fully passed**, skip it, along with the Includes backfill that feeds it, unless the user asks: there's no meal left to plan around. The main thread runs it directly (no agent) whenever an Includes value is written or a dining item is added, and on every check-in for the **remaining** days of an in-progress trip. The `feasibility-check` agent also emits it as part of a full run.

## Route order and backtracks

Within each day, stops should run along the direction of travel — from the morning's lodging toward the night's, or toward the airport on a fly-out day. For each stop, compare the day's route with and without it:

- If **reordering** the day's stops removes the doubling back, propose the reorder first; it costs nothing.
- If the stop sits **behind** the traveler whatever the order — north of a bridge when the airport is south, south of a turnoff while heading north — emit **`backtrack`** with the added round-trip time and direction, in the words the plan will show: *"+50 min round trip, opposite direction"*. The traveler decides; a stop worth 50 minutes to them stays.

On one road trip, three stops were cut on the road for exactly this reason: each sat behind the route the day actually drove. Each was knowable when the day was drawn. `departure-day-backtrack` is the fly-out-day case of the same check, and keeps its name.

**Re-run whenever a day's stops change** — including mid-trip, for the changed day only. Moving one dinner can turn every stop around it into a backtrack. The main thread can run this on its own: estimate the added time with a quick search, cite it, and write the `+X min` note on the stop's line (see `itinerary-integration.md`).

## Fixed windows: sunset, service hours, fuel

Three checks for time windows the itinerary doesn't control. Every hours check uses the **weekday of that day**, not general hours.

- **`sunset-conflict`** — a fixed reservation (a timed dinner, a tour) or a drive segment falls within about **30 minutes of sunset** on a day whose theme is scenic or coastal, or where the traveler said they want the sunset. Look up sunset for the place and date. For example, an 8:30 PM dinner reservation on a coast day when the sun sets at about 8:40. Offer moving the reservation earlier or later, or putting a viewpoint at sunset and dinner after.
- **`service-window-miss`** — an airport, rental-car, ferry, or shuttle service the plan relies on isn't open during the traveler's actual window. Check against the departure time **and** the carrier's own cutoffs (an airline accepts checked bags from only a few hours before departure and stops ~45–60 min before). For example, a remote bag check at the rental car center that closes in the early evening is no use for a late-night red-eye whose airline doesn't accept bags that early. Offer the fallback (check bags at the terminal) and the time it adds to the day.
- **`fuel-gap`** — a driving segment longer than about **60 miles** without a station that's open **that day**. Rural and coastal stretches are where this bites: one village's only station closes on weekends, the next no longer sells gas, and the one after that has its pumps out of order. Name the stretch and suggest a fill-up point — the last open station before the gap — on the stop line. For an EV, apply the same check to working chargers on the car's connector, using its range. Skip urban days.

## Hard deadlines

Some days have a hard time wall — a lodging **check-in / front-desk cutoff**, a **timed reservation**, a tour start. When the plan notes one, build the **meal-inclusive timeline** for the day (legs + activities + meal detours + dining, placed in clock time) and test whether it's met. Flag any deadline the day would miss or only barely make. This is exactly where meals bite: a day that's fine on driving alone can blow a 9 PM check-in once a 75–90 min dinner and its detour are counted. Pre-booking, flag it so the plan can change; if the item is already booked, operate manage-only — re-flag and advise, never rebook.

## Thresholds (defaults — tune here)

- **Heavy travel day** — total door-to-door travel > ~5 h → flag.
- **Effectively a transit day** — total door-to-door travel > ~7 h → the day is transit, not sightseeing. (A single flight often lands here once airport overhead and transfers are counted, even when air time is short.)
- **Over-packed day** — the day's *full* budget (travel + activities + meal detours + dining) exceeds usable daytime, even if travel alone was under the heavy-day threshold → flag. This is the meal-aware check a travel-only model misses.
- **Mislabeled** — a day labeled sightseeing/activity whose travel dominates usable daytime (roughly, travel > half the daylight hours, or > ~5 h) → flag the mislabel.
- **Rushed stop** — time at a stop below a sensible minimum for its type (e.g. a national park with < half a day, a city highlight with < ~2 h).
- **Under-used stop** — far more time parked at a stop than the planned activities use.
- **Geo-inconsistent lodging** — base town well off the day's activity cluster (a long dead-leg to or from where the day is actually spent).
- **Departure-day backtrack** — on a fly-out (or transfer-out) day the route goes the wrong way past the airport/station, adding hours on the worst possible day.

## Flag types

`over-packed-travel` · `over-packed-day` · `mislabeled-transit` · `rushed-stop` · `underused-stop` · `geo-inconsistent-lodging` · `backtrack` · `departure-day-backtrack` · `deadline-risk` · `weather-risk` · `budget-risk` · `safety-risk` · `legality-risk` · `route-risk` · `included-meal-overlap` · `sunset-conflict` · `service-window-miss` · `fuel-gap`

## Daylight and usable daytime

A day's capacity is its **usable daytime**, derived from the date and latitude (sunrise/sunset) — not a fixed block. A short winter day, a high-latitude summer day, or early dark in the mountains changes how much fits and when the last daylight-only stop must end. Search sunset for the place/date where it's material. Every day-total comparison is against *this* day's usable daytime.

## Time-validity

Each stop carries **opening hours / closed-days / a seasonal window** (from the discovery step), ideally `hoursOnVisitDay` for the **weekday** it's planned on. Test them against when the day's meal-inclusive timeline actually arrives: a stop reached after closing, shut that weekday, out of season, or daylight-only but reached after dark can't be done as drawn → `deadline-risk` (the same flag a hard reservation cutoff uses). For a stop with no weekday hours (added by the user, or from before discovery captured them), search for that weekday's hours.

**Closure recency.** A stop whose newest reviews mention it closing, being removed, or "no longer" doing what the plan wants it for (`closureSignal` from discovery, or found while checking hours) → `deadline-risk` with the review's date and quote. Show every hours finding with its **source and how recent it is** (*"Sat closed · Google listing, updated May 2026"*), so the traveler can judge a stale listing.

## Party-scaled pacing

Scale the thresholds above to who's travelling and the stated pace preference — and to any **saved pace adjustment** from earlier trips (`pace_adjustment` in the state file, passed in by the main thread; see `trip-wrapup.md` → `## 3. Learn from the cuts`). Apply it as written (e.g. "max 4 planned stops per day") and say in the verdict that it came from the traveler's past trips. A family with young children, travellers with accessibility needs, or a "relaxed pace" traveller hits over-packed sooner — add buffer and lower the heavy-day bar; a solo "see-everything" traveller tolerates more. **Must-do anchors are fixed:** rebalance the day around them, never propose cutting one.

## Weather

Per destination/date, assess weather against the day's plan, from the `lookups` forecast when one was passed in, otherwise by search — **forecast** when ≤~10–14 days out, otherwise **climatology / historical averages** (say which; lower confidence for climatology). Beyond rain: extreme heat/cold, snow, and hazard seasons (monsoon, hurricane, wildfire). An outdoor or weather-sensitive activity on a likely-bad day → `weather-risk`; the cheap fix is usually an indoor/seasonal swap (re-run discovery).

## Route viability

A leg is feasible only if its route is open for the dates: a seasonal pass, an off-season ferry, a weather-closed road. A leg that can't be made in season → `route-risk` (not merely a slow leg). Verify with a dated search ("Trail Ridge Road open in October").

## Budget

Estimate the trip total and compare to the spending file's Trip budget (a **total-for-party** figure; discovery costs are already per-party). Count the easily-missed line items, not just the headline four: **lodging + activities + dining + transport + fuel/tolls/parking + park/entrance fees + local transit + baggage fees + any readiness-item costs the plan notes (visa/insurance)**. A trip- or day-level overrun → `budget-risk`; the cheap fix is a cheaper activity/dining swap (re-run discovery) or dropping a paid stop.

Use the lodging **Includes** values both ways: **don't budget a separate meal** for one the lodging includes, and **do count** the resort fees and paid parking it lists.

## Safety and legality (constraints only)

- `safety-risk` — a destination/area advisory, a neighborhood or time to avoid, a transport-mode or environmental/health risk (altitude, water) that bears on the itinerary as drawn.
- `legality-risk` — for the traveller's **nationality**, an entry/visa requirement affecting whether the itinerary works, a permit-required activity, or a local-law conflict (alcohol, dress, restricted zones, driving permit).

State these as **constraints**, never as prep actions — the `trip-readiness` agent converts each into the visa/insurance/permit task. Emitting "apply for…" here would double-handle it.

## Discovery → Feasibility data contract

The plan's chosen activities/dining carry discovery tags: cost (total-for-party), duration, indoor/outdoor, weather-sensitivity, opening hours / closed-days / seasonal window, reservation + lead time, routable location, venue type, suitability. **Consume these; only WebSearch a field that's missing or vague.** Map dining `venueType` straight to the dining-block defaults above rather than re-classifying.

## Feasibility → readiness handoff

After the loop converges, the main thread hands this report's constraints (weather/safety/legality/route/budget) to the `trip-readiness` agent, which owns turning them into prep/packing/visa items. Keep your output constraint-shaped so that handoff is clean and nothing is emitted twice.

## Rebalancing options

For every flag, give at least one concrete, still-cheap option: move a night between towns, change a base town, reorder stops, split a transit day into two, swap a leg's mode (e.g. fly instead of a long drive), swap a sit-down meal for a quicker stop, move a reservation earlier, pick lodging with late/self check-in, or drop/shorten a stop. Frame as "while nothing is booked, you can…".
