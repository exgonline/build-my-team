"""How is this team doing? Facts from its own notes, for the AI and the person to talk about. It reads and changes nothing."""
from __future__ import annotations

import re
import time
from pathlib import Path

from render import agent_name, tidy

DAY = 86400
LONG_NOTES = 80
QUIET_DAYS = 30


def read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def part(text: str, heading: str) -> list[str]:
    """The points under one heading, without the ones that say there is nothing."""
    match = re.search(rf"^## {re.escape(heading)}[^\n]*\n(.*?)(?=^## |\Z)", text, re.M | re.S)
    return [line.strip()[2:] for line in match.group(1).splitlines() if re.match(r"\s*[-*] ", line)
            and not re.match(r"\s*[-*] (?:\[[xX]\] |~~.*~~$|(?:nothing|none|no|n/a)\b[^:]{0,12}$)", line, re.I)] if match else []


def look_at_notes(plan: dict, folder: Path, now: float | None = None) -> list[str]:
    plan = tidy(plan)
    notes = {name: read(folder / name) for name in ("FACTS.md", "NOW.md", "DECISIONS.md")}
    lines = [f"{name} is not there" for name, text in notes.items() if not text]
    if notes["NOW.md"]:
        days = int(((now or time.time()) - (folder / "NOW.md").stat().st_mtime) // DAY)
        lines += [f"NOW.md was last changed {days} days ago: is the team still used?"] if days >= QUIET_DAYS else []
        length = len(notes["NOW.md"].splitlines())
        lines += [f"NOW.md has {length} lines. One page is enough: take finished work out"] if length > LONG_NOTES else []
    headings = {"FACTS.md": "Still to find out", "NOW.md": "Waiting for"}
    lines += [f"{name} has no heading \"{heading}\", so this script can't see it: read it yourself" for name, heading in headings.items()
              if notes[name] and not re.search(rf"^## {heading}", notes[name], re.M)]
    questions = part(notes["FACTS.md"], "Still to find out")
    lines += [f"Still open in FACTS.md: {len(questions)}, such as: {questions[0]}"] if questions else []
    waiting = part(notes["NOW.md"], "Waiting for")
    lines += [f"Waiting for {plan['owner']}: {len(waiting)}, such as: {waiting[0]}"] if waiting else []
    untouched = [job["title"] for job in plan.get("first_jobs", []) if f"- [ ] **{job['title']}**" in notes["NOW.md"]]
    lines += [f"The first job was never done: {title}" for title in untouched]
    decided = re.sub(r"\A# Decisions\s*(?:Newest first\.[^\n]*)?", "", notes["DECISIONS.md"]).strip()
    lines += ["DECISIONS.md is empty: nothing that was decided or corrected was written down"] if notes["DECISIONS.md"] and not decided else []
    told = f"{notes['NOW.md']}\n{decided}".casefold()
    # The first jobs name a role before it has done anything
    for job in plan.get("first_jobs", []):
        told = told.replace(f"- [ ] **{job['title']}** (`{agent_name(plan, job['role'])}`)".casefold(), "")
    for role in plan["roles"]:
        names = (role["id"], role["title"], role["id"].replace("-", " "))
        if role["kind"] != "lead" and not any(re.search(rf"(?<!\w){re.escape(name.casefold())}(?!\w)", told) for name in names):
            lines.append(f"The notes never mention the {role['title']}: was it used? Finished work leaves NOW.md, so ask")
    return lines
