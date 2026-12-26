"""How each AI tool wants its agents: the folder, the file format and the names of its tools.

The plan and every text are the same for all of them. A new AI tool needs one function here and one line in AI_TOOLS.
Sources, read in December 2026: the subagent and skill pages of the Claude Code, Codex, OpenCode and GitHub Copilot documentation.
"""
from __future__ import annotations

import json
import re
from typing import NamedTuple

TIERS = ("high", "standard", "light")
# Only Claude Code has short names that always mean its newest models. Elsewhere an agent uses the model of the conversation,
# unless the plan names one under "models".
CLAUDE_MODELS = {"high": "opus", "standard": "sonnet", "light": "haiku"}


class Agent(NamedTuple):
    name: str
    description: str
    tools: list[str]
    """In the words of the plan, such as Read, Edit and Bash"""
    model: str | None
    tier: str
    body: str


def header(fields: dict[str, object]) -> str:
    """Front matter. JSON is also valid YAML, so quotes and colons in the text cannot break it."""
    lines = "\n".join(f"{key}: {json.dumps(value, ensure_ascii=False)}" for key, value in fields.items() if value is not None)
    return f"---\n{lines}\n---\n"


def toml_text(text: str) -> str:
    """A TOML string. The form in ''' is easy to read, but it cannot hold every text."""
    if "'''" not in text and not text.endswith("'") and not re.search(r"[\x00-\x08\x0b-\x1f\x7f]", text):
        return f"'''\n{text}'''"
    return json.dumps(text, ensure_ascii=False).replace("\x7f", "\\u007f")


def claude_agent(agent: Agent) -> str:
    fields = {
        "name": agent.name,
        "description": agent.description,
        "tools": ", ".join(agent.tools),
        "model": agent.model or CLAUDE_MODELS[agent.tier],
    }
    return f"{header(fields)}\n{agent.body}"


def codex_agent(agent: Agent) -> str:
    """Codex has no list of tools for one agent, so what a reviewer may not do stands only in its instructions."""
    fields = {"name": agent.name, "description": agent.description, "model": agent.model}
    lines = [f"{key} = {json.dumps(value, ensure_ascii=False)}" for key, value in fields.items() if value is not None]
    return "\n".join([*lines, f"developer_instructions = {toml_text(agent.body)}"]) + "\n"


def opencode_agent(agent: Agent) -> str:
    needs = {"edit": {"Write", "Edit", "NotebookEdit"}, "shell": {"Bash"}, "webfetch": {"WebFetch"}, "websearch": {"WebSearch"}}
    denied = [action for action, tools in needs.items() if not tools & set(agent.tools)]
    fields = {
        "description": agent.description,
        "mode": "subagent",
        "model": agent.model,
        "permissions": [{"action": action, "resource": "*", "effect": "deny"} for action in [*denied, "subagent"]],
    }
    return f"{header(fields)}\n{agent.body}"


COPILOT_TOOLS = {
    "Read": "read", "Grep": "search", "Glob": "search", "Write": "edit", "Edit": "edit", "NotebookEdit": "edit",
    "Bash": "execute", "WebSearch": "web", "WebFetch": "web", "TodoWrite": "todo",
}


def copilot_agent(agent: Agent) -> str:
    tools = []
    for tool in agent.tools:
        if tool.startswith("mcp__"):
            server, _, action = tool[len("mcp__"):].partition("__")
            tools.append(f"{server}/{action or '*'}")
        elif tool in COPILOT_TOOLS:
            tools.append(COPILOT_TOOLS[tool])
    fields = {"name": agent.name, "description": agent.description, "tools": list(dict.fromkeys(tools)), "model": agent.model}
    return f"{header(fields)}\n{agent.body}"


def plain_agent(agent: Agent) -> str:
    return agent.body


class AiTool(NamedTuple):
    label: str
    agent_place: str
    """Where an agent goes. {agent} is its full name, {team} and {role} are the parts."""
    skill_folder: str
    start: str
    """What the person types to start the lead"""
    write: object


AI_TOOLS = {
    "claude": AiTool("Claude Code", ".claude/agents/{agent}.md", ".claude/skills", "/{team}", claude_agent),
    "codex": AiTool("Codex", ".codex/agents/{agent}.toml", ".agents/skills", "${team}", codex_agent),
    "opencode": AiTool("OpenCode", ".opencode/agents/{agent}.md", ".agents/skills", "@{team}", opencode_agent),
    "copilot": AiTool("GitHub Copilot", ".github/agents/{agent}.agent.md", ".agents/skills", "Use the {team} skill", copilot_agent),
    "any": AiTool("any other AI", "team/{team}/roles/{role}.md", ".agents/skills", "Read {lead} and follow it", plain_agent),
}
DEFAULT_TOOLS = ["any"]


def chosen_tools(plan: dict) -> list[str]:
    return plan.get("ai_tools") or DEFAULT_TOOLS


def lead_place(plan: dict, key: str) -> str:
    return f"{AI_TOOLS[key].skill_folder}/{plan['name']}/SKILL.md"


def start_lines(plan: dict) -> list[str]:
    """How the person starts the team, for each AI tool of the plan."""
    name, keys = plan["name"], chosen_tools(plan)
    return [
        f"{AI_TOOLS[key].label if len(keys) > 1 or key != 'any' else 'Your AI'}: `{AI_TOOLS[key].start.format(team=name, lead=lead_place(plan, key))}`" for key in keys
    ]
