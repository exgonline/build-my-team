# Build my team

**A skill that designs a team of AI agents for your work, and builds it.** It isn't tied to one AI model or one AI tool.

Tell it what you do: software, marketing, a farm, a school play. It asks a few questions, proposes a small team and, after your yes, writes the files. You then talk to one lead, who gives the work to the others and has it checked.

```mermaid
flowchart LR
  you(["You"]) <--> lead["Lead"]
  lead --> a["Maker"] & b["Maker"]
  a & b --> check["Independent checker"]
  check --> lead
  lead <--> notes[("Shared notes")]
```

**Contents:** [What you get](#what-you-get) · [Which AI tools](#which-ai-tools-it-works-with) · [Install](#install) · [Build a team](#build-your-first-team) · [Use it](#use-your-team) · [Change it](#change-your-team) · [Past chats](#let-it-learn-from-your-past-chats) · [By hand](#use-the-builder-by-hand) · [Problems](#if-something-doesnt-work) · [Limits](#good-to-know)

## What you get

- **A lead** you talk to. It plans, hands out jobs and tells you the result in plain words.
- **Usually three to six roles**, each with its own area. Nobody checks their own work.
- **A list of what only you decide**, such as spending, publishing and deleting.
- **Notes that last** from one conversation to the next: the facts, what is going on now, and what was decided and why.

Everything is plain text in your project. You can read it, change it and share it.

## Which AI tools it works with

| Tool | What it gets | Start your team with | How far we tested it (no team has done a real job yet) |
|---|---|---|---|
| Claude Code | Its own agents | `/your-team` | Plugin checked, and a trial team built |
| OpenCode | Its own agents | `@your-team` | OpenCode loaded the agents and the checker's limits |
| Codex | Its own agents | `$your-team` | Codex found the lead and the agents. It must [trust the project](#if-something-doesnt-work) |
| GitHub Copilot | Its own agents | "Use the your-team skill" | Written from its documentation, not yet run |
| Any other AI that can read files | One page for each role | "Read `.agents/skills/your-team/SKILL.md` and lead the team" | Files checked, not yet run |

One team can have files for several tools at once. The roles, rules and notes are the same everywhere. No model is written into a team, except in Claude Code, where roles use its `opus`, `sonnet` and `haiku` names. You can [choose the models yourself](#choose-the-models).

Your AI tool must be able to read and write files in a folder. A chat website without file access can't build a team.

## Install

You need **Python 3.9 or newer**. Nothing else is installed, and the scripts never go online.

### Claude Code

```
/plugin marketplace add exgonline/build-my-team
/plugin install build-my-team@exgonline
```

### Codex, OpenCode, GitHub Copilot and other tools that read `.agents/skills`

**Mac and Linux**

```bash
git clone https://github.com/exgonline/build-my-team.git
mkdir -p ~/.agents/skills
cp -R build-my-team/skills/build-my-team ~/.agents/skills/
```

**Windows (PowerShell)**

```powershell
git clone https://github.com/exgonline/build-my-team.git
New-Item -ItemType Directory -Force "$HOME\.agents\skills"
Copy-Item -Recurse build-my-team\skills\build-my-team "$HOME\.agents\skills\"
```

That makes the skill available in all your projects. For one project only, copy it to `.agents/skills/` inside that project.

No Git? Choose **Code**, then **Download ZIP** on this page, and copy the folder `skills/build-my-team` from it.

### Any other AI

Put the folder `skills/build-my-team` somewhere your AI can read it, and say:

> Read build-my-team/SKILL.md and follow it. I want a team for ...

### Check that it is there

Start a new session and ask: "Which skills do you have?" `build-my-team` should be in the list.

### Update or remove

- **Claude Code:** `/plugin marketplace update exgonline`, then `/plugin update build-my-team@exgonline`. To remove it: `/plugin uninstall build-my-team@exgonline`.
- **Copied folder:** delete the old `build-my-team` folder and copy the new one. To remove it, delete the folder.

Teams you already built keep working without the skill.

## Build your first team

1. **Open your AI tool in the folder of your project.** An empty folder is fine.
2. **Say what you need**, in your own words:

   > Build me a team to run the marketing of my bakery

3. **Answer the questions.** What should the team get done? What does good work look like? What may only you decide? What does it work with, and in which AI tools? You can skip any of them: it then makes sensible choices and tells you which.
4. **Look at the plan.** You see each role, who checks whom, what stays yours, and the first job. Ask for changes until it is right. Nothing is written into your project before you say yes.
5. **Start a new session**, so that your tool finds the new agents.

More ways to ask:

> Build me a team for a small web shop: one developer, me, and too many bugs

> I run a mixed farm. Build a team for the records, the season plan and the costs

> Do I need a team for this at all?

The last one is a fair question. For small work the answer can be no.

## Use your team

Start the lead as shown in [the table](#which-ai-tools-it-works-with), then ask for what you want:

> Plan next week's posts. The new rye bread comes out on Thursday.

The lead gives out the work, has it checked, and comes back with the result, what isn't proven and what it needs from you. You don't have to know who does what.

These files are made in your project:

| File | What it is for |
|---|---|
| `team/<name>/TEAM.md` | Who does what, the rules, and what only you decide |
| `team/<name>/FACTS.md` | What the team knows, and its open questions |
| `team/<name>/NOW.md` | What is going on, and who checked what |
| `team/<name>/DECISIONS.md` | What was decided, and why |
| `team/<name>/team.json` | The plan everything is made from |
| The lead and the roles | In the folders your AI tool looks in |

**Good habits**

- Fill in `FACTS.md` first. An agent that knows your prices, dates and names guesses less.
- Correct the team when it is wrong, and ask it to write that down.
- After a few weeks ask: "Which role did we not need?"

## Change your team

Ask for it, in a session where the skill is installed:

> Change my team: we need somebody for the newsletter

> Make my team work in Codex as well

Files that you changed by hand are kept, and the new text is put beside them as a `.new` file. Nothing is ever deleted: if a role goes, you are told which file you can remove.

### Choose the models

Most people can skip this. In `team.json` each role has a `tier`: `high` for hard thinking, `standard`, or `light` for small jobs. You can say which model each tier uses:

```json
"ai_tools": ["codex", "opencode"],
"models": {
  "opencode": { "high": "provider/large-model", "light": "provider/small-model" }
}
```

Use the names your own tool uses. Without `models`, agents use the model of your conversation, or in Claude Code the fitting one of its three. Then build again.

## Let it learn from your past chats

If you say yes, the skill looks at what you asked in this project over the last 90 days. That shows which experts you need, and what keeps going wrong.

- **It never does this without asking.**
- It reads only what you typed, not the answers and not your files.
- It masks things that look like passwords, keys, email addresses and long numbers. Masking can miss something, and it doesn't hide names or street addresses.
- The script sends nothing anywhere. But what it finds becomes part of your conversation, so the company behind your AI sees it like anything else you type.
- It can read the chats that **Claude Code** keeps on your computer. With another tool, give it an exported chat or a few typical requests instead.

To see how much there is, without showing any of it, run this in the folder of this repository. Replace the path with your project's:

```bash
python3 skills/build-my-team/scripts/read_chats.py --project /path/to/your/project --count-only
```

## Use the builder by hand

You don't need an AI to build the files. Copy one of the [example plans](skills/build-my-team/examples) (software, marketing or a farm), change it, and run:

```bash
python3 skills/build-my-team/scripts/build_team.py check my-plan.json
python3 skills/build-my-team/scripts/build_team.py build my-plan.json --into /path/to/your/project --dry-run
python3 skills/build-my-team/scripts/build_team.py build my-plan.json --into /path/to/your/project
```

`--dry-run` shows what would happen and writes nothing. The fields are explained in [design-rules.md](skills/build-my-team/references/design-rules.md). `ai_tools` takes `claude`, `codex`, `opencode`, `copilot` and `any`. If you leave it out, you get `any`.

## If something doesn't work

| What you see | What to do |
|---|---|
| The tool doesn't know the skill or the team | Start a new session, in the folder where the team was built |
| `python3` is not found | On Windows try `python` or `py`. Without Python your AI can still write the files itself |
| `PROBLEM ...` | The plan has a mistake. The line says where. Nothing was written |
| "changed by hand, kept" | You edited that file. Compare it with the `.new` file beside it |
| Codex finds the lead but not the agents | Codex loads a project's agents only after you mark the project as trusted. Say yes when it asks, then start a new session |
| The agents don't start by themselves | Ask the lead: "Use the agents of the team for this" |
| Your tool has no agents of its own | Build with `any`. The lead then does each role's work by its page, and asks you to open a new conversation for the check |

Still stuck? [Open an issue](https://github.com/exgonline/build-my-team/issues). Leave out anything private.

## Good to know

- **The limits are mostly instructions, not locks.** Where a tool allows it, a checker also gets no right to edit. In Codex, and with `any`, the limits are words only. Keep your tool's own permission questions switched on for anything that matters.
- **A team costs more** of your allowance than one conversation. The skill tells you when you don't need one.
- **Agents make mistakes.** Where people, animals, money or the law are at stake, a qualified person decides.
- **Team files get shared.** Keep passwords and private details out of them.

## For developers

```bash
python3 -m unittest discover -s tests
```

No packages are needed. To add an AI tool, write one function and one line in [formats.py](skills/build-my-team/scripts/formats.py), and a test. `SKILL.md` follows the open [Agent Skills](https://agentskills.io) format.

## Licence

[MIT](LICENSE). Made by EXG AI Solutions.
