#!/usr/bin/env python3
"""Write references/without-python.md: every file of a team, with <places to fill in>, for an AI that cannot run Python.

    python3 templates.py > ../references/without-python.md

The pages come from render.py itself, and a test fails when the saved page is out of date.
"""
from __future__ import annotations

import sys

sys.dont_write_bytecode = True

from formats import AI_TOOLS  # noqa: E402
from render import describe_agent, render_team  # noqa: E402

LEAD = {
    "id": "lead", "kind": "lead", "title": "<title of the lead>", "mission": "<what the lead does, one to three sentences>",
    "does": ["<one line for each thing that isn't obvious>"], "never": ["<one line for each thing it must not do>"],
}
MAKER = {
    "id": "<maker>", "kind": "maker", "title": "<title of the maker>", "mission": "<its job, one to three sentences>", "when": "Use for <kind of work>.",
    "owns": ["<what belongs to this role and to nobody else>"], "does": ["<one line each>"], "never": ["<one line each>"],
    "done_when": ["<how anyone can see that it is done>"], "reviewed_by": "<checker>",
}
CHECKER = {
    "id": "<checker>", "kind": "reviewer", "title": "<title of the checker>", "mission": "<what it looks for, one to three sentences>",
    "when": "Use before <what> is called done.", "does": ["<one line each, the most harmful mistakes first>"],
    "done_when": ["<how anyone can see that the check is done>"],
}
PLAN = {
    "name": "<name>", "purpose": "<what gets done, and for whom>", "why_this_size": "<why not fewer agents>", "owner": "<the owner>",
    "owner_only": ["<one line for each thing only the owner may do>"], "private": ["<one line for each kind of private material>"],
    "originals": ["<one line for each folder that must stay as it is>"], "rules": ["<one line for each rule>"], "ai_tools": ["any"],
    "facts": ["<what is known, its source and the date>"], "open_questions": ["<what the owner still has to tell>"],
}

INTRO = """# Building a team without Python

For an AI that cannot run the scripts. With Python, never use this page: the scripts do it better.

Two things need Python and are left out here: `START-HERE.html`, the picture page, and `check_private.py`. Leave out the lines that name them, and look for private details yourself.

1. Check the plan yourself against "Before you build" in `design-rules.md`.
2. Make each file below in the project. Fill in every `<place>`, and repeat a line or a table row when there is more than one. Leave out a heading that has nothing under it. Copy all other words as they are: they carry the rules.
3. **Never write over a file that is already there.** Put the new text beside it as `<file>.new` and tell the person.
4. Save the plan too, as `team/<name>/team.json`. Its fields are in `design-rules.md`.

## Changing a team

Change `team/<name>/team.json` first, then make the same change in every page that says it. Change those pages where they are. Did the person write something of their own in a page? Keep their words. Never replace FACTS.md, NOW.md or DECISIONS.md: only add to them. Name the pages that are no longer needed, and delete them only after a yes.

If somebody uses the scripts on this team later, the first build treats every page as changed by hand and puts the new text beside it. Compare the two, and keep one.

## The pages

These pages are for any AI. For a tool with agents of its own, see the last part.
"""


def fence(text: str, kind: str = "") -> str:
    return f"~~~~{kind}\n{text.rstrip()}\n~~~~\n"


def plan_with(*roles: dict) -> dict:
    lead_job = {"title": "<the first real job>", "role": "lead" if len(roles) < 3 else MAKER["id"], "done_when": "<how it will be checked>"}
    return {**PLAN, "roles": list(roles), "first_jobs": [lead_job]}


def page() -> str:
    worker = {**LEAD, "done_when": ["<how anyone can see that it is done>"]}
    team, pair, alone = plan_with(LEAD, MAKER, CHECKER), plan_with(worker, CHECKER), plan_with(worker)
    parts = [INTRO, "## A team: one lead, makers and a checker\n"]
    for name, text in render_team(team).items():
        if not name.endswith("team.json"):
            parts.append(f"### `{name}`\n\n{fence(text)}")
    full = render_team(team)
    for title, roles, smaller in (("One AI and a checker", "only the checker has a page in `roles/`", pair), ("One AI alone", "there are no pages in `roles/`", alone)):
        parts.append(f"## {title}\n\nThe same files as for a team, but {roles}, and these are different:\n")
        parts += [f"### `{name}`\n\n{fence(text)}" for name, text in render_team(smaller).items() if text != full[name] and not name.endswith("team.json")]
    parts.append(
        "## Tools with agents of their own\n\nThe page of each role stays the same. It goes to another place, with this above it "
        "(in Codex, inside the last field). In START-HERE.md and TEAM.md, write the words to start with that belong to the tool, and in START-HERE.md "
        "the places of these files. In the lead's page, name the agents, such as `<name>-<maker>`, instead of their pages.\n"
    )
    for key, tool in AI_TOOLS.items():
        if key == "any":
            continue
        agent = describe_agent(team, MAKER, key)._replace(body="<the page of the role>\n")
        place = tool.agent_place.format(agent="<name>-<role>", team="<name>", role="<role>")
        skill = f"{tool.skill_folder}/<name>/SKILL.md"
        parts.append(f"### {tool.label}\n\nEach role: `{place}`. The lead: `{skill}`. Start with `{tool.start.format(team='<name>', lead=skill)}`.\n\n{fence(tool.write(agent))}")
    parts.append(
        "A checker gets no tool that writes or runs commands: leave out Write and Edit in Claude Code, `edit` in GitHub Copilot, "
        "and add `edit` to the denied actions in OpenCode. In Claude Code `model` is `opus` for hard thinking, `sonnet` for most work and `haiku` for small jobs."
    )
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout.write(page())
