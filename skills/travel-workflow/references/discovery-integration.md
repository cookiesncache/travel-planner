# Discovery Integration

The activity & dining discovery step enriches the baseline itinerary before the feasibility check, so the plan the user vets is the full, realistic one — not a skeleton the feasibility check later fills in. Run by the `activity-discovery` agent, which is read-only; the main thread presents candidates, the user selects, and the main thread writes.

## When it runs

In **Step 2 (Itinerary)**, after the day-by-day baseline exists and before **Step 3 (Feasibility)**. Order matters: the feasibility check must see the enriched plan (the events, activities, and dining the user actually chose) so its meal-time math, time-validity checks, and budget sum are accurate.

**Trip-status scope.** For a future trip, run the full broad pass. For a trip **in progress**, scope candidates to the **remaining days** (or run only when the user asks) — don't surface activities for days already elapsed. For a **passed** trip, skip enrichment. Unlike feasibility and readiness (which skip outright for in-progress/passed trips), discovery stays available on request, since "find me more to do in X" is useful mid-trip.

Re-run on request: "find me more to do in X", or inside the feasibility loop when a targeted swap is needed.

## Inputs to pass the agent

- Path to the plan file
- Preference signals from intake (`intake.md` → `## What the answers change`): **party** (solo/couple/group/family + kids' ages), **pets** (travelling or staying home), **interests**, **travel-style/pace**, **dietary needs**, **accessibility needs**, **must-do anchors**, **budget**
- Destinations and dates (exact, so events can be date-bounded)
- Path to the `## Sync State` ledger (for dedup)
- `lookups`, when a connected app gave prices or a forecast (`capabilities.md` → `## Maps, weather and prices`)

## Preference signals the agent uses

The agent **filters to the party** — don't surface picks that contradict who's travelling:

| Signal | Effect on candidates |
|---|---|
| Kids' ages | Filter out 21+ / nightlife; flag age-minimum for attractions |
| Accessibility | Filter inaccessible venues; relax pacing suggestions |
| Dietary | Filter incompatible dining; surface suitable alternatives |
| Pets (travelling) | Filter non-pet-friendly venues |
| Interests | Bias toward matching categories; still cast a wide net |
| Pace (relaxed vs packed) | Influences how many candidates per day to surface |
| Budget | Flag above-budget picks as `overBudgetFlag: true`, but still surface |

## Included lodging meals

Pass the agent each night's lodging **Includes** value (from `## Bookings`). On a night whose lodging includes dinner — or a morning that includes breakfast — the agent **does not propose a full meal for that slot by default**, and says so up front in its dining results (e.g. *"Jun 18: the inn includes a light dinner ~6–7, so no dinner picks — here are dessert/drinks options instead"*). Picks for that slot are limited to things that complement the included meal (drinks, dessert, a late snack). A user who asks outright for dinner that night still gets options — annotated with the overlap. A blank Includes value means "not looked up": don't suppress anything, and note the gap.

## Category coverage

Three categories, each broad across price points and styles:

- **Events** — concerts, festivals, sports, exhibitions, markets, seasonal happenings. **Must fall within the trip dates** — never surface an event outside the window.
- **Activities & attractions** — sights, tours, outdoors, neighborhoods, classes, day trips.
- **Dining** — notable spots, local specialties, reservation-worthy places, food markets.

Also surface **public holidays** during the trip as context (they affect crowds, hours, and transport).

## Time-validity capture

For every candidate, the agent captures `openingHours`, `closedDays`, `seasonalWindow`, and — whenever the visit day is known — **`hoursOnVisitDay` for that specific weekday**, with `hoursSource` and `hoursAsOf` (how recent the source is). "Generally open" is not an answer: a gas station closed Saturdays and Sundays, or a café shut Mondays, is closed on the day that matters. The agent also reads the **newest** reviews and sets `closureSignal` when they mention the place closing, being removed, or "no longer" doing something — a listing that says "open" doesn't override a recent review saying it's gone.

These are **consumed by the feasibility check** to test whether the plan's timeline actually reaches each stop when it's open. If the agent can't find reliable hours, it notes that; feasibility will flag the uncertainty rather than assume the stop is always open.

## Legal access

Every candidate carries `access` — `legal` · `permit` · `restricted` · `trespass-only` · `closed` — with a source. **`trespass-only` and `closed` are suppressed by default**: the agent returns them in `suppressed` with the reason and the nearest legal alternative, and the main thread never puts them in a pick list. `permit` and `restricted` candidates are offered with the condition shown.

If the user names a suppressed place themselves ("can we do that waterfall by the tracks?"), don't just refuse and don't quietly route them to it. Explain the problem in one or two sentences — there's no legal trail; the only way in walks an active rail line, where people have been hurt — and offer the nearest legal alternative (another waterfall nearby with a public trail). If they still want it, that's their call: record it as they ask, with the access note in the day, and feasibility carries it as a `legality-risk`.

## Candidate schema (what the agent returns)

Each candidate carries:

- `name`, `category`, `type`
- `when` — fixed date/time for events; flexible window otherwise
- `where` — a **routable** location (address/place name + city); never "downtown"
- `areaCluster` — sub-area / neighborhood, for day-placement (keeps geo-consistent legs)
- `durationMin`
- `cost` — `{ basis: "total-for-party", amount, priceTier, overBudgetFlag }`
- `indoorOutdoor`, `weatherSensitivity`
- `openingHours`, `closedDays`, `seasonalWindow`; `hoursOnVisitDay`, `hoursSource`, `hoursAsOf`; `closureSignal`
- `access` + `accessSource`
- `reservationNeeded` + `leadTimeDays`; `availabilityUrgency.booksOutLeadDays`
- `requiresGear`, `requiresPermit` (feed the readiness agent)
- `suitability` — `{ minAge, accessible, petFriendly, dietary: [...] }`
- `venueType` (dining) — feasibility's dining enum: `popular sit-down` | `standard` | `casual` | `tasting`
- `whyItFits`, `source`, `confidence`

**Cost basis is always total-for-party** — same basis as the spending file, so feasibility's budget sum stays consistent.

## Dedup rule

Check the plan body and `## Sync State` before surfacing. Dedup key = **name/vendor + dates** (candidates have no confirmation number or remote ID, so this is the fallback — consistent with sync-protocol.md).

Skip anything matching a `declined`, `untracked`, `cancelled`, or `orphaned` row. A candidate the user deselects at the multi-select is **not** a decline — write **no** Sync State row for an unpicked suggestion (only explicit user rejections get a `declined` row).

**Re-run freshness:** on a "find me more" top-up or a targeted swap re-discovery, exclude candidates already surfaced this session and return genuinely new options.

## Multi-select presentation

The main thread presents the candidates as pick lists (`sync-protocol.md` → `## How to ask`), by default one per category (Events / Activities / Dining). Split a long list by day or destination: more than about 6–8 items at once is overwhelming, and a question card holds fewer than that per question.

Show the key metadata inline so the user can decide without digging: name, why-it-fits, rough cost (over-budget flagged), duration, indoor/outdoor, whether a reservation is needed / urgency to book, the hours for the planned day with their source and age (*"Sat 11–9 · Google, May 2026"*), any `closureSignal` (*"⚠ Apr 2026 review says closed"*), and the access condition for `permit` / `restricted` picks.

For each category the user selects items from, add them to the plan via **gate 1** (one confirmation per batch, not per item). Then proceed to the feasibility check.

## How candidates flow downstream

| Candidate type | Effect after selection |
|---|---|
| Fixed-date **event** | Becomes a **fixed anchor** in the day — feasibility respects it; never proposes cutting it |
| **Activity** (timed entry) | Slot on the appropriate day; `reservationNeeded` + `availabilityUrgency.booksOutLeadDays` → Task Step 6 |
| **Dining** pick | Feeds feasibility's meal-time math via `venueType` + `where` (for detour calc) |
| Any with `requiresGear`/`requiresPermit` | Fed to the readiness agent (Step 4) → packing / permit task |
| Any with high `availabilityUrgency` (books out far ahead) | Flags as an early task in Step 6 (separate from a same-day reservation) |

**Reservation tasks** (booking a restaurant, buying a ticket) flow to **Step 6 Tasks** directly — they are not Readiness items. Readiness covers preparedness (visa, packing, insurance), not activity booking.

## Budget handling

Surface above-budget picks but flag them clearly (`overBudgetFlag: true` + the over-by amount). Don't silently omit splurge options — the user may choose to accept the overrun, especially for a must-do anchor. Feasibility's `budget-risk` flag catches trip-level overruns after selection.

## Targeted re-discovery (inside the feasibility loop)

When the feasibility check flags a conflict (weather/budget/over-packed) on an item the user selected, the main thread may re-invoke discovery for a targeted swap. Pass to the agent:

- **Scope**: the day and category of the conflict
- **Constraints to preserve**: the clean flags that must remain satisfied (e.g. "indoor, total ≤ $X for party, ≤ 90 min, in area Y")

The agent returns only candidates that satisfy every passed constraint and excludes anything already surfaced. The main thread caps re-discovery at **two rounds**, then asks: *Apply the suggested swap / Find different options / Accept as is and go on*. "Accept as is" is always offered from round 1 (`feasibility-integration.md` → `## Running the loop`).
