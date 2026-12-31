# Trip Home

Where a trip's files live, and the extra rules for Claude Duet. There is nothing to set: a trip lives where it's planned. Each trip has one home, with one live plan.

## Find the home

Check in this order and use the first that fits. The files are the plan, the spending file and the offline pack, always together in one folder.

| Where you are | Trip folder | Trips list |
|---|---|---|
| **A shared folder exists** at `/mnt/project-files/`, as in a Claude Duet channel or a Claude Project | `/mnt/project-files/travel-plans/` | `trips.md` in that folder |
| **A folder on the user's computer** (Claude Code, Cowork) | the project folder | `.claude/travel-planner.local.md` |

- **The trips list is the state file** that `sync-protocol.md` describes, with the same fields, under a visible name. Where another page says `.claude/travel-planner.local.md`, use the trips list of the home you're in. Hidden files, and anything outside the shared folder, may not last until the next chat.
- **Give each entry its home,** so a stray copy can't pass for the live one: `home: shared` or `home: computer`. An entry without one belongs where it was found.
- **File names in the list** are relative to the trip folder.
- **Already have a trips list in `.claude/` next to a shared folder?** Copy its entries into `trips.md` the next time you save the list, and use only `trips.md` from then on. Add a trip that both lists hold only once, and keep the entry whose plan file exists.
- **In a cloud chat with no shared folder,** say before you save that the files may not last, and attach them when you finish.

## Traveler defaults without settings

The plugin's settings are kept on a computer and usually don't reach a shared folder's chats. There, read `traveler-defaults.md` in the trip folder for the same five values. A value set in the settings wins over the file.

If neither has a value, ask as intake says. Then offer **once** to keep the answers for later trips, naming the values and the file, and write it only on a yes. Nationality, dietary and accessibility needs are personal, so never save them unasked. If the user says no, write `declined` in the file and nothing else.

## Showing the files

Someone in Duet or on a phone usually can't open the folder. They see a file when you attach it.

- **Attach the plan or the spending file** when they ask for it, and offer both once in the last week before the trip. The offline pack is always attached when it's made or updated.
- **Say that an attached copy doesn't update.** After a confirmed change, if they've been sent the file before, always end with this offer, not just the warning: *"The copy you have is out of date. Want a new one?"*
- **Before a trip starts, suggest saving the files outside the chat.** How long a channel keeps files isn't documented, and deleting Duet's data may delete them.

## Bringing a trip over

When the user attaches a plan from their computer, or asks to move a trip here:

1. **Ask for the plan and its spending file,** and the state file if they can find it. Without it, build the entry from the plan.
2. **Check before saving.** The plan's `## Bookings` IDs and the spending file's IDs match, and the plan still has its `## Sync State`, so nothing gets added to a calendar twice. Say what's missing rather than filling it in.
3. **Look for the same trip in the trips list.** If it's there, stop and ask which copy is live. Never merge two plans silently.
4. **Save the files unchanged** in the trip folder and add the entry. That needs one yes (gate 1).
5. **Read them back** and name the dates and the number of bookings, so the user can see that it all arrived.
6. **Say that this is now the live copy** and that the one on the computer is old. You can't change that one from here.

The itinerary page moves with the trip: keep the link in `itinerary_artifact` and refresh the same page.

## In Claude Duet

- **Trips are planned in one channel.** Files stay with their channel. If the user mentions an existing trip and this channel has no `trips.md`, or the trip isn't in it, say that it isn't here and ask whether it's planned in another channel. Never start a second plan for a trip that may already have one.
- **Offer once to have Duet remember this,** when the first trip is saved in a channel. Name the channel and the exact note: *"Trips are planned in the Travel channel, with the travel-planner plugin. Bring any trip change there. Don't add trip events or tasks anywhere else."* Save it only on a yes.
- **Every calendar event and task for a trip goes through the plugin's confirmation** (gate 2) and gets its `## Sync State` row, even one that Duet could add by itself. At a check-in, match events by vendor and date to catch any that were added without a row.
- **When Duet notices a change,** such as a flight email, treat it as a proposal: show it, and update the plan only on a yes.
- **Scheduled and background runs can't open the shared folder.** Seen on December 30, 2026 with both a routine and a reminder. A run that can't find the plan says so and stops. It never writes a new plan, and never fills in details from memory.
