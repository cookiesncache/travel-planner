# Offline Pack

Two PDFs made from the plan, saved next to it:

- **Traveler copy** (`<stem>-offline.pdf`). Everything needed with no signal: emergency contacts, every booking with its confirmation number, address, phone and check-in times, the day by day, and what's due in person.
- **Share copy** (`<stem>-share.pdf`). The same trip for someone at home: where the traveler is each night, how to reach those places, and the day by day. It has no confirmation numbers, booking references, money, access codes or private notes.

The itinerary artifact is the online view. This pack is the offline one, for a dead zone, a dead phone, or a printout. Like the spending file's CSV snapshot, it is **generated, labeled, and never hand-edited**. Both copies say when they were made, and the fix for an out-of-date copy is to regenerate it.

It runs from `/travel-planner:offline`, from the offer below, and when the traveler asks for *"a printable itinerary"*, *"an offline copy"*, or *"something to send my mom"*.

## When it's offered

- **Offer once per trip** in a check-in for a trip with bookings that departs within 14 days. Also offer it in Step 6 when the "Share itinerary and emergency contacts" or "Save copies of key documents" tasks come up. Say it in one line:

  > *"Want an offline pack? It's a PDF with your bookings, confirmation numbers, addresses and emergency contacts that works with no signal, plus a copy without confirmation numbers to send someone at home."*

- **A no** is recorded as `offline_pack: declined` and never re-offered. The traveler can still ask any time.
- **A trip that has ended** gets no offer. If asked, say it has ended and make the pack only if they ask again.

## 1. Fill the plan's gaps first

The pack is a view of the plan and never holds a fact the plan doesn't. Check three things, then propose every fill together, under **gate 1, one confirmation**:

- **Emergency contacts.** If the plan has no `## Emergency & contacts` section (format in `itinerary-integration.md`), run the read-only `trip-readiness` agent with `mode: emergency`. Give it:
  - the plan;
  - the countries visited and the overnight bases, night by night;
  - the traveler's nationality;
  - the rental car company, if any;
  - any insurance or card trip protection the plan records.

  It returns:
  - the local emergency numbers;
  - the nearest 24-hour ER for each base;
  - the embassy or consulate, when abroad;
  - the rental's roadside line;
  - the insurer's assistance line.
- **Contact details for stays.** For each lodging row in `## Bookings` missing its address, phone, or check-in and check-out times, run `lodging-intel` **once, batched**, asking for `contact`. If the row's Includes is blank, the same run fills it.
  - Write the details into the row's Item cell: `· 100 Example Hwy, Bayview · (555) 010-0150 · in 3–9 PM, out 11 AM`.
  - A rental car's pickup and drop-off places and times come from the plan or its captured confirmation.
- **Policy numbers and other references** come only from the plan, a confirmation already captured, or the traveler. Never search for them.

Whatever is still missing renders as a blank. Never hold the pack back over a gap.

## 2. Build the payload

The script's docstring defines the JSON. Each part comes from the plan:

| Payload | From |
|---|---|
| `trip` | The plan's header: title, dates, and the route and party line. Also `plan_file`, and `spending_file` if there is one. |
| `contacts` | `## Emergency & contacts`, in order, the emergency number first. A policy or membership number goes in the contact's `ref`. |
| `bookings` | `## Bookings`, sorted by start date. The car goes on its pickup day, not after the stays. Fields:<br>• `when`, `what` (the name), `detail` (the room type, flight numbers or "not booked yet", **nothing else**)<br>• `confirmation`, plus `refs` for other references (trip IDs, OTA numbers)<br>• `address`, `phone`, `times`, `includes`<br>• `pay_in_person`: the amount due at the property, from the spending file<br>• `notes`: traveler-only: prices, fees, cancellation terms, how it was paid<br>• `access`: door, lockbox and gate codes, Wi-Fi |
| `days` | The day-by-day body, one entry per day. `items` are the day's stops in the plan's order, written `{time, text}` when a time leads. Split at the stops, not at every arrow: a road on the way to a stop stays on that stop's line (*"Depart ~8 AM via the coast road"*). Notes that aren't stops (a route tip, a refuel reminder, luggage advice) go after the stops or in `watch`, never between them. ⚠ lines go in `watch`, and `stay` is that night's lodging. |
| `good_to_know` | The total due in person, cash to carry, passes, and go/no-go checks, all from the plan. |
| `share_notes` | The check-in plan with the contact at home and the low-signal stretches, from the plan's tasks and notes. Leave it empty rather than invent one. |

- **Use the plan's words.** Split a day into lines. Shorten only by cutting, never by rewording a time, name or place, and add nothing. Leave out struck-through cuts and item IDs.
- **Money.** Only what's due in person, per booking and as a total, which the pack labels as a snapshot. No budget, no booked totals, no spending table (see `itinerary-integration.md` → `## Spending in deliverables`).
- **No task list** (`## Tasks in deliverables`). A day's go/no-go checks stay in its `watch` lines.
- **Never include** passport, ID, card or bank numbers, or dates of birth. The script refuses fields named for them and anything that looks like a card number.
- **The share copy keeps `what`, `detail`, `address`, `phone` and `times`, so keep money out of them.** A price list, a fee or a payment method belongs in `notes`.
- **Confirmation numbers go only in `confirmation` and `refs`, and codes only in `access`.**
  - The share copy is built without those fields.
  - The script masks any of those strings that turn up elsewhere, so a confirmation number in a day line comes out as *"(in traveler copy)"*.
  - A code written only into a day line can't be caught, so keep codes out of day lines.

## 3. Generate

Write the payload to a temporary JSON file, not next to the plan. Then run:

```
python "${CLAUDE_PLUGIN_ROOT}/skills/travel-workflow/references/generate_offline_pack.py" pack.json <plan folder> <stem> --tz <Area/City>
```

- **`--tz` is the traveler's own time zone**, such as `America/New_York`, so the "generated" time isn't in the cloud computer's UTC. Take it from the time zone this app gives you, their calendar's setting, or where they live. If none of those is known, leave `--tz` out; don't ask for it. The copies print the zone beside the time either way.
- **The stem follows the spending file's naming:** `tokyo-itinerary.md` gives `tokyo`, and `coast-road-trip.md` gives `coast-road-trip`.
- **It needs Python's standard library only.** PDFs print through a Chromium-family browser (Edge, Chrome, Chromium or Brave) running headless with a throwaway profile. When there is no browser, or it fails, LibreOffice makes them in a plainer layout. Nothing to install.
- **Read its JSON result:**
  - **`format: pdf`** means done, whichever program `made_with` names. A plainer layout from LibreOffice needs no mention.
  - **`html` or `mixed`** means at least one copy couldn't be printed. Either neither program was found, or printing failed and the warning gives the reason.
    - When printing failed, run the same command once more through a different shell tool (Bash if you used PowerShell, or the other way round). Some shells run in a sandbox that keeps the browser or LibreOffice from starting.
    - If it still fails, tell the traveler once to open each `.html` file and use Print → Save as PDF.
    - Record the files you actually made.
  - **`masked_in_share` above 0** means a confirmation number sat in a day line or note. The share copy is already safe; move the number to its booking in the plan's text next time.
  - **Exit 3:** the share copy failed its leak check and wasn't written. Fix the payload and re-run.
  - **Exit 4:** a refused field. Remove it.
  - **Exit 5:** a file is open in a viewer. Ask the traveler to close it.
- **Then** delete the temporary payload and record `offline_pack` in the state file (see `sync-protocol.md`).

## 4. Hand it over

One short message:

- where both files are;
- **getting the traveler copy onto the phone:** put it in the phone's files (a cloud-drive folder, AirDrop, or email to themselves), then open it once so it's stored on the device;
- **the share copy is for someone at home, and the traveler sends it.** Never send or share either file on their behalf, and never upload one, except the share copy to a folder they've said yes to (`shared-copy.md`);
- with a storage app connected and no `shared_copy` recorded, the one-line offer from `shared-copy.md`;
- if the plan has open tasks to share the itinerary or save offline copies, say the pack covers them. Leave closing them to the traveler, or close them on their word.

## Keeping it current

- **Once a pack exists, it follows the plan.** Regenerate both files as part of any confirmed change to:
  - `## Bookings` (added, cancelled, new times, contact details);
  - a day's stay or fixed times (reservations, departures, check-ins);
  - `## Emergency & contacts`.

  It needs no separate confirmation: the files are local and the plan change already carries the authorization. Then add one line: *"Offline pack updated. Replace the copy on your phone, and re-send the share copy if you've shared it."*
- **If the trip has a `shared_copy` folder,** put the new share copy there in the same turn (`shared-copy.md` → `## Keep it current`), and leave out the re-send reminder.
- **Other edits to a day's text don't trigger it.** The next regeneration picks them up, and the traveler can ask any time.
- **Not for a trip marked `done`.**

## What it writes

| Writes | Gate |
|---|---|
| `## Emergency & contacts` and contact details in `## Bookings` | gate 1, one confirmation |
| `<stem>-offline.pdf` and `<stem>-share.pdf` next to the plan | the request or the accepted offer; later regenerations ride the plan change |
| `offline_pack` in the state file | bookkeeping |

Nothing is sent or shared, and nothing is uploaded except a share copy the traveler asked to keep in a drive folder (`shared-copy.md`). Like the spending file, the pack is a local file and has no Sync State rows.
