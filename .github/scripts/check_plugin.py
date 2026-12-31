#!/usr/bin/env python3
"""Checks this plugin's own rules, which `claude plugin validate` doesn't know about.

1. The main skill stays short. After a long chat is summarized, Claude Code
   gives back only about the first 5,000 tokens of a skill, so anything past
   that would be lost in the middle of planning a trip.
2. Whatever the instructions point to exists: reference files, sections in
   them, and the plugin's own skills, commands and agents.

Run it from anywhere: python3 .github/scripts/check_plugin.py
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills/travel-workflow/SKILL.md"
REFERENCES = ROOT / "skills/travel-workflow/references"
MAX_SKILL_CHARS = 16_000  # about 4,000 tokens, which leaves some room

# File names that stand for a traveler's own files, not a file in this repo.
PLAN_FILE = re.compile(r"itinerary\.md$|^(?:coast-road-trip|trips|traveler-defaults)\.md$")

FILE = r"`(?P<path>(?:\.\./travel-workflow/)?(?:references/)?)(?P<file>[a-z_-]+\.(?:md|py))`"
SECTION = re.compile(FILE + r"(?:\s*→|,)?\s*\(?`#{2,4} (?P<section>[^`]+)`")


def headings(text):
    text = re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)
    return [h.strip() for h in re.findall(r"^#{1,4} (.+)$", text, flags=re.M)]


def main():
    problems = []

    size = len(SKILL.read_text(encoding="utf-8"))
    if size > MAX_SKILL_CHARS:
        problems.append(f"{SKILL.relative_to(ROOT)} has {size:,} characters. The limit is "
                        f"{MAX_SKILL_CHARS:,}. Move detail into references/.")

    parts = {p.parent.name for p in ROOT.glob("skills/*/SKILL.md")}
    parts |= {p.stem for folder in ("commands", "agents") for p in (ROOT / folder).glob("*.md")}
    sections = {p.name: headings(p.read_text(encoding="utf-8")) for p in REFERENCES.glob("*.md")}

    pages = [ROOT / "README.md"]
    for folder in ("skills", "commands", "agents"):
        pages += sorted((ROOT / folder).rglob("*.md"))

    for page in pages:
        text, name = page.read_text(encoding="utf-8"), page.relative_to(ROOT)
        for m in re.finditer(FILE, text):
            if not (REFERENCES / m["file"]).is_file() and not PLAN_FILE.search(m["file"]):
                problems.append(f"{name} points to {m['file']}, which isn't in references/.")
        for m in SECTION.finditer(text):
            known = sections.get(m["file"])
            if known is not None and not any(h.startswith(m["section"].strip()) for h in known):
                problems.append(f"{name} points to \"{m['section']}\" in {m['file']}, which has no such section.")
        for part in set(re.findall(r"travel-planner:([a-z-]+)", text)) - parts:
            problems.append(f"{name} names travel-planner:{part}, which isn't a skill, command or agent here.")

    print(f"Main skill: {size:,} of {MAX_SKILL_CHARS:,} characters. Pages checked: {len(pages)}.")
    for problem in problems:
        print("Problem:", problem)
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
