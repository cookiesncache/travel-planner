# Which Trip

How to work out which trip a request is about. There is no stored "active" trip: work it out each time, and stop at the first step that leaves one trip.

**Find the trips list first.** It's `.claude/travel-planner.local.md` on a computer, and `/mnt/project-files/travel-plans/trips.md` in Claude Duet or a Claude Project (`trip-home.md`). Plan and spending files are in the same home as the list.

1. **What the user says.** The trip, place or date they name, or the trip this conversation is already about. Match a booking by its place and dates.
2. **Trip dates.** Read them from each trip's plan file, using the trip's local time for "today". The state file holds no dates on purpose, so there's no second copy to go stale. Leave out trips with `status: done`. Then take the first of these that exists:
   - the trip under way today;
   - the next trip coming up;
   - the latest trip that has ended.

   The wrap-up is the exception: it looks for the latest trip that has ended first.
3. **Ask,** when two trips still fit, naming both with their dates.
   - **Several trips coming up and none under way:** a read-only request, such as a status snapshot, a feasibility check or an inbox scan, uses the soonest and doesn't ask. Anything that will change a plan, calendar or task asks first, such as a check-in, an enrichment pass or an offline pack. If a read-only request turns into a change, confirming the change has to name the trip.
   - **Two trips under way at once:** ask. If nobody can answer, as in a scheduled run, use the one that started later.

**Always name the trip you used** in the reply, so a wrong guess is easy to spot. If the user corrects it, use their trip from then on.

- **A plan with no dates yet** fits only if the user names it, or if it's the only trip that isn't done.
- **A trip whose plan file is missing** can't be picked by date. Say that its file is missing instead of passing over it silently.
- **No state file:** scan the trip's home for `*-itinerary.md` plans and apply the same steps.
- **A state file from 1.12 or earlier** may have an `active_trip` line. Ignore it, even when it names a trip that fits. Remove it the next time you save that file for another reason; don't save the file just for this.
