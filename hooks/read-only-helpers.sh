#!/bin/sh
# Keeps three helper agents read-only in connected apps: booking-intel (email),
# spend-reconciler and trip-affordability (finance).
#
# Claude Code runs this before each connected app's tool call and sends the call
# as JSON. Printing nothing leaves the decision to Claude Code's own permissions.
# It needs only sh, grep, sed and tr, so there's nothing to install.
#
# A tool is refused when its name has a word for changing something, and also
# when it has no word for reading. Tool names differ between apps, and a new one
# is safer refused than trusted.

input=$(cat)

# The app's text can't fake this: quotes inside it arrive as \".
printf '%s' "$input" |
  grep -Eq '"agent_type" *: *"travel-planner:(booking-intel|spend-reconciler|trip-affordability)"' || exit 0

# "mcp__Mail__createDraft" becomes "create draft". If the call's own input has a
# field called tool_name too, each name gets a line, and every line must pass.
words=$(printf '%s' "$input" | tr '\n' ' ' |
  grep -Eo '"tool_name" *: *"[^"]*"' |
  sed 's/"$//; s/^.*"//; s/^.*__//; s/\([a-z0-9]\)\([A-Z]\)/\1 \2/g; s/[^A-Za-z0-9]/ /g; s/^/ /; s/$/ /' |
  tr 'A-Z' 'a-z')

change=' (add|allocate|append|apply|archive|assign|bulk|cancel|clear|close|complete|copy|create|delete|draft|edit|export|forward|import|insert|label|link|mark|merge|modify|move|pay|patch|post|put|reclassify|recategorize|reduce|remove|rename|reorder|reply|revert|run|save|schedule|send|set|share|snooze|split|star|submit|tag|transfer|trash|unarchive|unlabel|unmark|unsnooze|unstar|unsubscribe|untrash|update|upload|upsert|write) '
read=' (check|download|fetch|find|get|list|lookup|query|read|retrieve|search|show|view) '

if printf '%s\n' "$words" | grep -Eq "$change"; then
  why="it can change something in the app"
elif [ -n "$words" ] && ! printf '%s\n' "$words" | grep -Evq "$read"; then
  exit 0
else
  why="its name doesn't show that it only reads"
fi

printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"%s"}}\n' \
  "This travel-planner helper is read-only, and this tool was refused because $why. Do not try another way. Carry on with reading tools, and report what you could not check."
