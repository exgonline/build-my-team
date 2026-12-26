#!/usr/bin/env python3
"""Check a team plan (team.json) and turn it into the files of a team, for the AI tools it names.

    python3 build_team.py check team.json
    python3 build_team.py build team.json --into /path/to/project [--dry-run]

Python 3.9 or newer, standard library only. It never uses the network and never deletes a file.
A file somebody has changed by hand is kept: the new text is written beside it as <name>.new.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path, PurePosixPath

# Leave no __pycache__ folder behind in the skill
sys.dont_write_bytecode = True

from formats import AI_TOOLS, TIERS, chosen_tools, start_lines  # noqa: E402
from checkup import look_at_notes  # noqa: E402
from render import render_start, render_team, size, tidy, tools_of  # noqa: E402
from webpage import render_webpage  # noqa: E402

SLUG = re.compile(r"[a-z][a-z0-9]*(-[a-z0-9]+)*")
MAX_SLUG = 40
KINDS = ("lead", "maker", "reviewer", "helper")
WRITE_TOOLS = {"Write", "Edit", "NotebookEdit"}
TOOLS = {"Read", "Grep", "Glob", "Bash", "WebSearch", "WebFetch", "Skill", "TodoWrite"} | WRITE_TOOLS
ONLINE = {"Bash", "WebSearch", "WebFetch"}
PLAN_FIELDS = {
    "name", "purpose", "why_this_size", "owner", "owner_only", "private", "private_files", "originals", "rules", "ai_tools", "models", "roles", "first_jobs",
    "facts", "open_questions",
}
ROLE_FIELDS = {"id", "title", "kind", "mission", "when", "owns", "does", "never", "done_when", "reviewed_by", "tier", "tools"}
MCP_TOOL = re.compile(r"mcp__[\w-]+")
# Windows cannot make files with these names
RESERVED = {"con", "prn", "aux", "nul", *(f"{port}{n}" for port in ("com", "lpt") for n in range(1, 10))}
MAX_ROLES = 8
ROLE_LISTS = ("owns", "does", "never", "done_when")
# The living files belong to the team once they exist: they are never replaced.
LIVING = ("FACTS.md", "NOW.md", "DECISIONS.md")


class PlanError(Exception):
    """The plan cannot be read at all."""


def load_plan(path: Path) -> dict:
    try:
        plan = json.loads(path.read_text(encoding="utf-8-sig"))
    except OSError as error:
        raise PlanError(f"cannot read {path}: {error.strerror}") from error
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise PlanError(f"{path} is not valid JSON: {error}") from error
    if not isinstance(plan, dict):
        raise PlanError(f"{path} must hold one JSON object")
    return plan


def is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def is_text_list(value: object) -> bool:
    return isinstance(value, list) and all(is_text(item) for item in value)


def is_slug(value: object) -> bool:
    return isinstance(value, str) and len(value) <= MAX_SLUG and value not in RESERVED and SLUG.fullmatch(value) is not None


def is_inside(name: str) -> bool:
    """A place below the project's folder, written the same way on every computer."""
    parts = PurePosixPath(name).parts
    return bool(parts) and not PurePosixPath(name).is_absolute() and ".." not in parts and "\\" not in name and ":" not in name


def check_ai_tools(plan: dict) -> list[str]:
    problems = []
    known = ", ".join(AI_TOOLS)
    keys = plan.get("ai_tools", ["any"])
    if not is_text_list(keys) or not keys or len(set(keys)) != len(keys) or not set(keys) <= set(AI_TOOLS):
        problems.append(f"ai_tools: needs a list with one or more of {known}, each once")
    models = plan.get("models", {})
    if not isinstance(models, dict) or not all(
        key in AI_TOOLS and isinstance(names, dict) and all(tier in TIERS and is_text(name) for tier, name in names.items())
        for key, names in models.items()
    ):
        problems.append(f'models: write it as {{"codex": {{"high": "a model name"}}}}, with an AI tool from {known} and {", ".join(TIERS)}')
    return problems


def check_shape(plan: dict) -> list[str]:
    """Problems with types and missing fields. The other checks need a plan that passes this one."""
    problems = []
    if not is_slug(plan.get("name")):
        problems.append(f"name: use lower case words joined by hyphens, at most {MAX_SLUG} characters, such as 'bakery-marketing'")
    for field in ("purpose", "owner"):
        if not is_text(plan.get(field)):
            problems.append(f"{field}: is missing")
    for field in ("owner_only", "rules"):
        if not is_text_list(plan.get(field)) or not plan[field]:
            problems.append(f"{field}: needs a list with at least one line of text")
    if "why_this_size" in plan and not is_text(plan["why_this_size"]):
        problems.append("why_this_size: must be a sentence")
    for field in ("facts", "open_questions", "private", "originals"):
        if field in plan and not is_text_list(plan[field]):
            problems.append(f"{field}: must be a list of text")
    if not is_text_list(plan.get("private_files", [])) or not all(is_inside(name) for name in plan.get("private_files", [])):
        problems.append("private_files: needs a list of files or folders inside the project, such as 'members/'")
    problems += check_ai_tools(plan)
    roles = plan.get("roles")
    if not isinstance(roles, list) or not roles or not all(isinstance(role, dict) for role in roles):
        return problems + ["roles: needs a list of roles"]
    for number, role in enumerate(roles, start=1):
        label = role.get("id") if is_text(role.get("id")) else f"role {number}"
        if not is_slug(role.get("id")):
            problems.append(f"{label}: id must be lower case words joined by hyphens")
        for field in ("title", "mission") if role.get("kind") == "lead" else ("title", "mission", "when"):
            if not is_text(role.get(field)):
                problems.append(f"{label}: {field} is missing")
        if role.get("kind") not in KINDS:
            problems.append(f"{label}: kind must be one of {', '.join(KINDS)}")
        if role.get("tier", "standard") not in TIERS:
            problems.append(f"{label}: tier must be one of {', '.join(TIERS)}")
        for field in (*ROLE_LISTS, "tools"):
            if field in role and not is_text_list(role[field]):
                problems.append(f"{label}: {field} must be a list of text")
        if role.get("tools") == []:
            problems.append(f"{label}: tools is empty. Leave it out for the normal set, or name at least one")
        if is_text_list(role.get("tools")):
            wrong = [tool for tool in role["tools"] if tool not in TOOLS and not MCP_TOOL.fullmatch(tool)]
            problems += [f"{label}: '{tool}' is not a tool. Use one name for each entry, from: {', '.join(sorted(TOOLS))}" for tool in wrong]
        if "reviewed_by" in role and not is_text(role["reviewed_by"]):
            problems.append(f"{label}: reviewed_by must be the id of a role")
    jobs = plan.get("first_jobs", [])
    if not isinstance(jobs, list) or not all(
        isinstance(job, dict) and all(is_text(job.get(key)) for key in ("title", "role", "done_when")) for job in jobs
    ):
        problems.append("first_jobs: every job needs a title, a role and done_when")
    return problems


def check_roles(plan: dict) -> list[str]:
    """Problems with how the roles work together."""
    problems = []
    roles = plan["roles"]
    ids = [role["id"] for role in roles]
    by_id = {role["id"]: role for role in roles}
    problems += [f"{name}: this id is used twice" for name in sorted({i for i in ids if ids.count(i) > 1})]
    leads = [role["id"] for role in roles if role["kind"] == "lead"]
    if len(leads) != 1:
        problems.append(f"the team needs exactly one lead, and this plan has {len(leads)}")
    owned: dict[str, str] = {}
    for role in roles:
        name = role["id"]
        if role["kind"] != "lead" and not role.get("done_when"):
            problems.append(f"{name}: say how anyone can tell the work is done (done_when)")
        if role["kind"] == "reviewer" and WRITE_TOOLS & set(role.get("tools", [])):
            problems.append(f"{name}: a reviewer reports and never changes the work, so take away Write and Edit")
        if role["kind"] != "maker" and "reviewed_by" in role and (
            role["reviewed_by"] == name or by_id.get(role["reviewed_by"], {}).get("kind") != "reviewer"
        ):
            problems.append(f"{name}: reviewed_by must name another role, of kind 'reviewer'")
        if role["kind"] != "maker":
            continue
        reviewer = by_id.get(role.get("reviewed_by", ""))
        if reviewer is None or reviewer["kind"] != "reviewer":
            problems.append(f"{name}: reviewed_by must name a role of kind 'reviewer', so nobody checks their own work")
        if not role.get("owns"):
            problems.append(f"{name}: say which work belongs to this role (owns)")
        for area in role.get("owns", []):
            key = area.strip().lower()
            if key in owned and owned[key] != name:
                problems.append(f"'{area}' belongs to both {owned[key]} and {name}: give it to one of them")
            owned[key] = name
    if size(plan) == "pair" and len(roles) > 2:
        problems.append("one AI and a checker has one reviewer: make them one, or give the work to makers so that each has its own reviewer")
    for job in plan.get("first_jobs", []):
        if job["role"] not in by_id:
            problems.append(f"first job '{job['title']}': there is no role '{job['role']}'")
    return problems


def reach(plan: dict) -> list[str]:
    """What each agent can do beyond reading and writing files, so that the person can say no to it."""
    agents = [role for role in plan["roles"] if role["kind"] != "lead"]
    lists = {
        "Can run commands on this computer": [role["id"] for role in agents if "Bash" in tools_of(role)],
        "Can look things up online": [role["id"] for role in agents if {"WebSearch", "WebFetch"} & set(tools_of(role))],
        "Can use a connected service": [role["id"] for role in agents if any(MCP_TOOL.fullmatch(tool) for tool in tools_of(role))],
    }
    lines = [f"{what}: {', '.join(ids) or 'nobody'}" for what, ids in lists.items()] if agents else []
    return [*lines, "The AI you talk to can do what your AI tool lets it do. Its page tells it to ask you first"]


def find_warnings(plan: dict) -> list[str]:
    roles = plan["roles"]
    warnings = [f"'{field}' is not a field of a plan, so it does nothing. Is it misspelt?" for field in plan if field not in PLAN_FIELDS]
    warnings += [
        f"{role['id']}: '{field}' is not a field of a role, so it does nothing. Is it misspelt?"
        for role in roles for field in role if field not in ROLE_FIELDS
    ]
    if size(plan) == "team" and not any(role["kind"] == "reviewer" for role in roles):
        warnings.append("nobody in this team checks the work. Is one AI alone enough, or is a checker missing?")
    if not plan.get("why_this_size"):
        warnings.append("say in why_this_size why fewer agents would not do, or why no team is needed")
    lead = next(role for role in roles if role["kind"] == "lead")
    if size(plan) != "team" and not lead.get("done_when"):
        warnings.append(f"{lead['id']}: does the work here, so say how anyone can tell that it is done (done_when)")
    warnings += [f"{role['id']}: say what it does that isn't obvious (does)" for role in roles if role["kind"] != "lead" and not role.get("does")]
    if plan.get("private_files") and not plan.get("private"):
        warnings.append("private_files names files, but private does not say what in them is private")
    if plan.get("private") or plan.get("private_files"):
        warnings += [
            f"{role['id']}: can read private files and also go online. Take one away, or be sure that it needs both"
            for role in roles if role["kind"] != "lead"
            and (ONLINE & set(tools_of(role)) or any(MCP_TOOL.fullmatch(tool) for tool in tools_of(role)))
        ]
    if len(roles) > MAX_ROLES:
        warnings.append(f"{len(roles)} roles is a lot. Every extra role costs time and money: can two be one?")
    if not plan.get("first_jobs"):
        warnings.append("there are no first jobs, so nobody will know whether the team works")
    if "codex" in chosen_tools(plan) and any(role["kind"] == "reviewer" for role in roles):
        warnings.append("Codex cannot take tools away from one agent: there, only its instructions stop a reviewer from changing the work")
    if "codex" in chosen_tools(plan):
        warnings.append("Codex loads the agents of a project only when the person has marked that project as trusted. Tell them")
    if size(plan) == "team" and all(role.get("tier", "standard") == "high" for role in roles if role["kind"] != "lead"):
        warnings.append("every role uses the most expensive model: routine work does not need it")
    used = {role.get("reviewed_by") for role in roles}
    if size(plan) == "pair" and "reviewed_by" not in lead:
        used.add(next(role["id"] for role in roles if role["kind"] == "reviewer"))
    warnings += [f"{r['id']}: this reviewer reviews nobody" for r in roles if r["kind"] == "reviewer" and r["id"] not in used]
    warnings += [
        f"{role['id']}: make sure that '{tool}' cannot change anything, as a reviewer only reads"
        for role in roles if role["kind"] == "reviewer" for tool in role.get("tools", []) if MCP_TOOL.fullmatch(tool)
    ]
    return warnings


def check_plan(plan: dict) -> tuple[list[str], list[str]]:
    problems = check_shape(plan)
    if problems:
        return problems, []
    problems = check_roles(plan)
    return problems, [] if problems else find_warnings(plan)


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_manifest(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        data = None
    if not isinstance(data, dict):
        print(f"note: {path} could not be read, so every existing file is treated as changed by hand", file=sys.stderr)
        return {}
    return data


def safe_target(root: Path, relative: str) -> Path:
    """The place to write, refused when a link leads out of the project."""
    target = root / relative
    if not target.resolve().is_relative_to(root):
        raise PlanError(f"{relative} leads outside {root}, so nothing was written")
    return target


def same_plan(current: str, text: str) -> bool:
    """Whether two team.json files hold the same plan, however they are laid out."""
    try:
        return tidy(json.loads(current.lstrip("\ufeff"))) == json.loads(text)
    except json.JSONDecodeError:
        return False


def decide(target: Path, relative: str, text: str, manifest: dict[str, str]) -> str:
    """new, same, update, keep (living file) or edited (changed by hand)."""
    if not target.exists():
        return "new"
    if target.name in LIVING:
        return "keep"
    current = target.read_text(encoding="utf-8")
    if current == text or (target.name == "team.json" and same_plan(current, text)):
        return "same"
    return "update" if manifest.get(relative) == digest(current) else "edited"


def free_place(root: Path, relative: str, text: str) -> tuple[str, Path]:
    """Where the new text goes beside a file changed by hand: a name nobody uses, or one that already holds this text."""
    number = 1
    while True:
        name = f"{relative}.new{number if number > 1 else ''}"
        target = safe_target(root, name)
        if not target.exists() or target.read_bytes() == text.encode("utf-8"):
            return name, target
        number += 1


def new_files_beside(root: Path, names: list[str]) -> set[str]:
    found = set()
    for name in names:
        place = root / name
        if place.parent.is_dir():
            found |= {f"{name}{other.name[len(place.name):]}" for other in place.parent.iterdir() if re.fullmatch(re.escape(place.name) + r"\.new\d*", other.name)}
    return found


def write_whole(target: Path, text: str) -> None:
    """Write beside the file, then swap, so that a file is never left half written."""
    data = text.encode("utf-8")
    target.parent.mkdir(parents=True, exist_ok=True)
    beside = target.with_name(f".{target.name}.{os.getpid()}.tmp")
    try:
        beside.write_bytes(data)
        os.replace(beside, target)
    finally:
        beside.unlink(missing_ok=True)


def build(plan: dict, into: Path, dry_run: bool) -> list[tuple[str, str, str]]:
    """What was done with each file: the action, its name, and the name of the .new file if there is one."""
    root = into.resolve()
    if not root.is_dir():
        raise PlanError(f"{into} is not a folder")
    manifest_name = f"team/{plan['name']}/.built.json"
    manifest_path = safe_target(root, manifest_name)
    manifest = read_manifest(manifest_path)
    files = {**render_team(plan), f"team/{plan['name']}/START-HERE.html": ""}
    left_over = [name for name in manifest if name not in files and (root / name).exists()]
    # Every text and every place is checked before the first file is written
    steps = []
    pages = {f"team/{plan['name']}/START-HERE.md": render_start, f"team/{plan['name']}/START-HERE.html": render_webpage}
    for name in [*(name for name in files if name not in pages), *pages]:
        if name in pages:
            # Last, because it lists everything to remove: also old pages and the .new files beside pages changed by hand
            extra = {*left_over, *(beside for _, _, _, beside, _ in steps if beside), *new_files_beside(root, [*files, *left_over])}
            changed = {name for action, name, *_ in steps if action == "edited"}
            changed |= {name for name in left_over if manifest[name] != digest((root / name).read_text(encoding="utf-8", errors="replace"))}
            files[name] = pages[name](tidy(plan), [*files, *sorted(extra - set(files))], tuple(sorted(changed)))
        text = files[name]
        text.encode("utf-8")
        target = safe_target(root, name)
        action = decide(target, name, text, manifest)
        beside, target = free_place(root, name, text) if action == "edited" else ("", target)
        steps.append((action, name, text, beside, target))
    results = [(action, name, beside) for action, name, _, beside, _ in steps]
    results += [("left over", name, "") for name in left_over]
    if dry_run:
        return results
    for action, _, text, _, target in steps:
        if action in ("new", "update", "edited"):
            write_whole(target, text)
    built = {
        name: digest(target.read_text(encoding="utf-8")) for action, name, _, _, target in steps if action in ("new", "update", "same")
    }
    # A page that somebody else wrote is remembered too, without a digest, so that it is named when its role goes
    kept = {name: "" for action, name, *_ in steps if action == "edited" and name not in manifest}
    write_whole(manifest_path, json.dumps({**manifest, **kept, **built}, indent=2, sort_keys=True) + "\n")
    return results


ACTION_TEXT = {
    "new": "new",
    "update": "updated",
    "same": "no change",
    "keep": "kept, the team writes in it",
    "edited": "changed by hand, kept: the new text is in {beside}",
    "left over": "no longer in the plan, not deleted: remove it yourself if you agree",
}


def check_up(folder: Path) -> int:
    plan = load_plan(folder / "team.json")
    problems, warnings = check_plan(plan)
    if not problems and (folder.name != plan["name"] or folder.parent.name != "team"):
        problems.append(f"the plan is for team/{plan['name']}/, and this folder is {folder.name}/")
    for problem in problems:
        print(f"PROBLEM  {problem}")
    if problems:
        return 1
    states = {action: [name for done, name, _ in build(plan, folder.parent.parent, True) if done == action] for action in ACTION_TEXT}
    lines = look_at_notes(plan, folder)
    lines += [f"The plan or the skill changed after the last build, so {name} is out of date: build again" for name in states["new"] + states["update"]]
    lines += [f"{name} was changed by hand: does the plan need that change too?" for name in states["edited"]]
    lines += [f"{name} is no longer in the plan, but an AI tool can still find it" for name in states["left over"]]
    lines += [f"In the plan: {warning}" for warning in warnings]
    print(f"{plan['name']}: {SIZE_TEXT[size(plan)].format(count=len(plan['roles']))}.\n")
    print("\n".join(f"- {line}" for line in lines) or "Nothing stands out in the notes.")
    print("\nThese are signs from the notes, not a judgement. Ask the person before you change anything.")
    return 0


SIZE_TEXT = {"one": "one AI alone", "pair": "one AI and a checker", "team": "a team of {count}, with the lead"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check a team plan and build the team's files.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="only check the plan").add_argument("plan", type=Path)
    doctor = commands.add_parser("checkup", help="how is a team doing? It reads the team's own notes and changes nothing")
    doctor.add_argument("team", type=Path, help="the folder of the team, such as team/bakery")
    builder = commands.add_parser("build", help="check the plan, then write the files")
    builder.add_argument("plan", type=Path)
    builder.add_argument("--into", type=Path, default=Path("."), help="the project folder (default: this one)")
    builder.add_argument("--dry-run", action="store_true", help="say what would happen, write nothing")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    try:
        if args.command == "checkup":
            return check_up(args.team.resolve())
        plan = load_plan(args.plan)
        problems, warnings = check_plan(plan)
        for problem in problems:
            print(f"PROBLEM  {problem}")
        for warning in warnings:
            print(f"warning  {warning}")
        if problems:
            print(f"\n{len(problems)} to fix. Nothing was written.")
            return 1
        if args.command == "check":
            print(f"The plan for '{plan['name']}' is good: {SIZE_TEXT[size(plan)].format(count=len(plan['roles']))}.")
            for line in reach(plan):
                print(f"  {line}.")
            return 0
        for action, name, beside in build(plan, args.into, args.dry_run):
            text = ACTION_TEXT[action].format(beside=beside)
            print(f"{name}: {text.replace('the new text is in', 'the new text would go to') if args.dry_run else text}")
        if args.dry_run:
            print("\nDry run: nothing was written.")
            return 0
        print(f"\nDone. The page for the person is team/{plan['name']}/START-HERE.html, to open in a browser.")
        print("Open a new session in the project to start:")
        for line in start_lines(plan):
            print(f"  {line}")
        return 0
    except (PlanError, OSError, UnicodeError) as error:
        print(f"STOPPED  {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
