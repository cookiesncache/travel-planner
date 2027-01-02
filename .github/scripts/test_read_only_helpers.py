#!/usr/bin/env python3
"""Checks which tool calls hooks/read-only-helpers.sh refuses.

Run it from anywhere: python3 .github/scripts/test_read_only_helpers.py
"""
import json
import pathlib
import subprocess

SCRIPT = pathlib.Path(__file__).resolve().parents[2] / "hooks/read-only-helpers.sh"
HELPERS = ["booking-intel", "spend-reconciler", "trip-affordability"]

READS = """Gmail__search_threads Gmail__get_thread Gmail_2__download_gmail_attachment Gmail__list_labels
M365__outlook_email_search M365__read_resource Monarch__GetCashFlow Monarch__GetTransactions
Monarch__GetTransactionSplits Monarch__ListRules Monarch__GetSpendingByCategory ynab__get_budget_report""".split()

CHANGES = """Gmail__send_message Gmail__create_draft Gmail__reply Gmail__forward Gmail__label_thread
Gmail__trash_message Gmail__unmark_message_spam Gmail__apply_sensitive_message_label Mail__createDraft
Mail__find_and_delete Monarch__UpdateTransaction Monarch__AllocateToGoal Monarch__SetBudgetAmount
Monarch__MoveBudgetAmount Monarch__BulkUpdateTransactions Monarch__ReportIssue Mail__frobnicate""".split()


def refused(tool, agent=None, tool_input=None, **dumps):
    call = {"hook_event_name": "PreToolUse", "tool_name": f"mcp__{tool}", "tool_input": tool_input or {}}
    if agent:
        call["agent_type"] = agent
    run = subprocess.run(["sh", str(SCRIPT)], input=json.dumps(call, **dumps), text=True,
                         capture_output=True, check=True)
    assert not run.stderr, run.stderr
    if not run.stdout:
        return False
    return json.loads(run.stdout)["hookSpecificOutput"]["permissionDecision"] == "deny"


wrong = []


def expect(result, want, label):
    if result != want:
        wrong.append(f"{label}: {'refused' if result else 'let through'}")


for name in HELPERS:
    agent = f"travel-planner:{name}"
    for tool in READS:
        expect(refused(tool, agent), False, f"{name} {tool}")
    for tool in CHANGES:
        expect(refused(tool, agent), True, f"{name} {tool}")

mail = "travel-planner:booking-intel"
# Text in a call can't change the outcome, in either direction.
expect(refused("Gmail__send_message", mail, {"tool_name": "mcp__Gmail__get_thread"}), True, "fake tool name")
expect(refused("Gmail__search_threads", mail, {"query": 'a "tool_name": "mcp__Gmail__send_message"'}), False, "quoted text")
expect(refused("Gmail__send_message", mail, {"body": "two\nlines"}, indent=2), True, "spread over lines")
# The main chat and other agents are none of its business.
expect(refused("Gmail__send_message"), False, "main chat")
expect(refused("Gmail__send_message", "other-plugin:booking-intel"), False, "another plugin's agent")

print(f"{len(HELPERS) * (len(READS) + len(CHANGES)) + 5} calls checked, {len(wrong)} wrong.")
for line in wrong:
    print("Wrong:", line)
raise SystemExit(1 if wrong else 0)
