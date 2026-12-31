# Briefing From a Copy

How the morning briefing runs in Claude Duet, and anywhere else the trip lives in a shared folder (`/mnt/project-files/`). A scheduled run there starts as a new session **without that folder**, so it can't read the plan. Instead, each trip day gets its own one-time routine that carries a short copy of that day. The plan stays the only source of truth, and the copies are renewed when it changes.

On a computer, where a scheduled task can open the plan file, use `daily-briefing.md` → `## Morning briefing on a schedule` as written, without copies.

## When to use it

- The offer, its timing and the yes it needs are the same as in `daily-briefing.md`. In the question, add that **each day's copy sits in the routine and is renewed whenever the plan changes.** The yes covers those renewals, so don't ask again for each one.
- It needs tools that can create a routine **and change it later**. If you can only create one, don't offer the briefing. Say once that the traveler can ask *"What's the plan today?"* in this chat, which reads the live plan.
- Never point a routine at the plan file, and never rely on a reminder instead: it runs without the folder too.

## Create the routines

1. **One routine per trip day,** each running once at the chosen time in **that day's** local time. Convert to the zone the tool expects, and check the date again after converting. Don't use one repeating routine for the whole trip.
2. **At most 14 at a time.** For a longer trip, create the rest in a later chat, and say which day the briefings run to.
3. **Name each one** with the trip and the day, such as `Coast Road Trip briefing, June 13`.
4. **Write the instructions** from the template below, filled from the plan's own words.
5. **List the routines** and check that there is exactly one for each day. Then record them in the state file.
6. **Tell the traveler in two or three lines:** the days, the time with its zone, and that confirmation numbers and prices are never in a briefing. Don't list what was left out of a day, don't mention notes the plan doesn't hold, and don't promise to repeat each briefing in the chat.

```
Morning briefing for one day of a trip. Work only from the copy below. You can't open the trip's files, so don't look for them, and don't fill in anything that is missing.

Post one message that fits a phone screen, starting with: "<Trip>, <weekday, date> (copy made <date, time, zone>)". Give the fixed times first, then the day in order, then tonight and tomorrow. If you can search the web, add today's forecast and sunset for the places named, with the source. If you can't, leave them out and say so.

Only read and post. Don't ask questions, change any file, calendar, task or email, or create another routine. End with: "Reply here if the day changes, and I'll check the live plan."

COPY OF THE DAY
Day <n> of <total>. From <place> to <place>.
Fixed: <time and what, one per line>
Leave by: <time, when the plan has one>
Stops, in order: <stops, with cut-if-late markers>
Meals included: <what and when>
Tonight: <stay, address, phone, check-in window>
Due today: <tasks; "payment due at check-in" without the amount>
Watch: <warnings the plan holds>
Tomorrow: <first fixed time, and when to leave>
```

**Keep out of the copy:** confirmation numbers and references, amounts, access codes, private notes, and anything about other people's health or documents. Leave out a line the plan has nothing for. The traveler gets those details by asking in the chat.

## Renew the copies

**A plan change isn't finished until the copies match.** In the same turn as any confirmed change to a day's stops, fixed times, stay, included meals, tasks due or warnings:

1. **Work out which copies it touches.** A change to one day can also change *Tomorrow* on the day before, and *Tonight* for a stay.
2. **Change the existing routine's instructions,** using the ID from the state file. Replace the whole text, with a new "copy made" time taken from the clock. Never add a second routine for a day.
3. **Read it back** from the routine list: the new text, the same run time, one routine for that day.
4. **Say so in one line:** *"Briefing for June 13 updated."* If the traveler has been sent the plan file before, offer a new one in the same reply (`trip-home.md` → `## Showing the files`).

- **A change less than 30 minutes before the briefing** may come too late. Renew the copy anyway, and tell the traveler that this morning's briefing may still show the old plan.
- **Dates moved:** change each run time as well. Turn off the routines for days that dropped out, and create ones for new days.
- **A renewal failed:** say so plainly, name the day, and turn that day's routine off. No briefing is better than a wrong one. If it can't be turned off either, tell the traveler to ignore it.
- **Trip cancelled or marked `done`:** turn off every routine that hasn't run.
- **At each check-in before or during the trip,** compare the copies with the plan, renew any that differ, and create missing days.

## When a briefing arrives in the chat

The traveler should see each briefing **once**. When a routine's post arrives in this chat, open the live plan, which this chat can read, and compare the day's fixed times, stops and stay.

- **Everything matches:** don't post the day again, in the same words or in your own. Stay quiet if you can, or else send one line: *"Checked against the live plan: nothing has changed."*
- **Something differs:** post only what changed, with the plan's version.
- **The plan can't be opened:** say in one line that you couldn't check it, and that the briefing shows the plan as it was when the copy was made.
- **Only if you're told that the traveler can't see the routine's post,** pass it on in full, with any corrections in place. Do that once.

Don't re-plan, and don't write anything. If nothing arrived by the chosen time and the traveler writes, give the briefing from the live plan. A routine's status can say it succeeded when no briefing was made, so go by the post itself.

## What it records

`daily_briefing` in the trip's state-file entry holds the time, the zone, when the copies were last renewed, and each day's routine ID:

```yaml
daily_briefing:
  time: "07:00 PDT"
  copied: "2027-06-10 18:20 EDT"
  routines: { "2027-06-12": "<routine ID>", "2027-06-13": "<routine ID>" }
```

## What has been tried

Tested in a Duet channel on December 30, 2026: a one-time routine was created and then changed about 15 minutes before it ran, without a separate approval. It ran once, with the changed text. On December 31, 2026, a made-up two-day trip got one routine per day. A dinner change the evening before reached the plan and the one routine it affected, and the briefing arrived on time and matched the plan. The chat then posted the day a second time, which is why it now stays quiet when nothing differs. Not tested: a change closer to the run time, a longer trip, and web search inside a scheduled run.
