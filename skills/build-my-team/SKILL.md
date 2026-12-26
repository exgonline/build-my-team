---
name: build-my-team
description: Designs and builds a team of AI agents for the user's own purpose, such as software, marketing, agriculture, a school or an event. Asks a few questions, can learn from the user's past chats if they agree, proposes roles with one lead and independent checkers, then writes the agent files, a lead skill, a team map and working notes into the project. Use when someone asks for a team of agents, an AI team, or agent roles for their work, or wants to change a team made with this skill. Not for running one task with agents that already exist.
license: MIT
compatibility: Works with any AI tool that can read files. The scripts need Python 3.9 or newer and no network.
---

# Build my team

You design a small team of agents that fits this person's work. Never hand out a standard team: the examples show the shape, not the answer.

`<skill>` below is the folder this file is in.

## 1. Understand the work

Look at the project folder first, so that you don't ask what the files already say. If `team/*/team.json` exists, go to "Changing a team".

Then ask, in one message and in plain words, only what you still need:

1. What should the team get done, and for whom?
2. What does good work look like, and what has gone wrong before?
3. What may only you decide or do? (spending, sending, publishing, deleting, signing)
4. What does the team work with? (files, websites, tools)
5. Which AI tools will run it? Suggest the one you are running in. Others can be added later.

If the person wants to skip the questions, make sensible choices and say which ones you made. Facts you don't know, such as a date or a country, go into `open_questions`. Never guess them.

In the same message, unless they already said no, this project is new or they don't use Claude Code, offer to look at their past Claude Code chats, to see what they really ask for. Say this in your own words: only messages they typed in this project are read, things that look like passwords and numbers are masked but names and street addresses are not, and what is found becomes part of this conversation. **Read chats only after a clear yes to this offer.** Asking for a team is not a yes. If they say no, go on without.

### After a yes

```
python3 <skill>/scripts/read_chats.py --project <project>
```

Use `--all-projects` only if the person asks for all their projects. Then read `<skill>/references/learning-from-chats.md`.

## 2. Design it

Read `<skill>/references/design-rules.md`. Read ONE file in `<skill>/examples/` if it helps: `software.json`, `marketing.json` or `agriculture.json`.

Fewest roles that do the job: three to six is normal. If the work needs only one agent or none, say so and stop: a team costs more than it gives there.

Show the plan before you write anything into the project:

- a table: role, what it looks after, who checks it
- what only the person may decide
- the first job, and how they will see that it worked
- one sentence on what you left out, and why

Ask whether to build it. Change it until they say yes. If they already told you to build whatever you think right, show the plan and go on.

## 3. Build it

Write the plan as `team.json`, in a temporary folder if you can. `design-rules.md` describes the fields. `ai_tools` says which files are made:

| Value | For | Agents go to |
|---|---|---|
| `claude` | Claude Code | `.claude/agents/` |
| `codex` | Codex | `.codex/agents/` |
| `opencode` | OpenCode | `.opencode/agents/` |
| `copilot` | GitHub Copilot | `.github/agents/` |
| `any` | Every other AI, also without agents of its own | `team/<name>/roles/` |

Not sure which? Use `any`. It works everywhere, only less by itself. Then run:

```
python3 <skill>/scripts/build_team.py check team.json
python3 <skill>/scripts/build_team.py build team.json --into <project> --dry-run
python3 <skill>/scripts/build_team.py build team.json --into <project>
```

On Windows the command may be `python` or `py`. Fix every PROBLEM in the plan, never in the script. If a file was "changed by hand", the new text goes beside it. Look at each warning and decide. If the dry run says "changed by hand", show the person before you build.

No Python? Say so. Then write the same files yourself in the same shape, and check the plan against the list at the end of `design-rules.md`.

## 4. Try it

Read the files that were made as if you were the agent: could you do the first job with only this? Improve the plan and build again if not.

New agents are normally found when a session starts. Tell the person to start a new session and how to start the team there: the script's last lines say it for each AI tool. Then write out the first job in full, so that they can paste it: what they want, what they know already, and how it will be checked. Say plainly that the team has not been tried until that job is done.

## Changing a team

Change `team/<name>/team.json`, then check and build again. The script updates files nobody touched, keeps files somebody changed, and never deletes one. Read NOW.md and DECISIONS.md first: they show what goes wrong in practice. Take a role out as readily as you add one.

## Never

- Never write secrets, customer data, private details or words from past chats into a team file. Team files get shared.
- Never build a team that decides alone where people, animals, money or the law can be harmed. It prepares, and a qualified person decides.
- Never give a team permission to do more than the person asked for.
