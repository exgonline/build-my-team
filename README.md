# Build my team

**Tell your AI what you do. It works out the smallest help that does the job well, builds it, and does your first real job with it.** For any AI tool that can work with files, and any AI model.

It may be one AI with good notes, one AI with a separate checker, or a small team. You get the smallest one that works, and you hear why.

## Start in one minute

You need an AI tool that works with files on your computer, such as Claude Code, Codex, OpenCode or GitHub Copilot. Make a new, empty folder, open the tool in it, and paste this:

> Download https://github.com/exgonline/build-my-team into a temporary folder, read skills/build-my-team/SKILL.md in it and follow it. Ask me before you install anything. I need help with: **(say what you do)**

That is all. No commands to learn. To have the skill ready in every project, [install it](#install).

![The page you get: how to start, who does what, who checks it, and what only you decide](docs/team-page.png)

*The page everybody gets for their own team. It is a file on your computer, and it loads nothing from the internet.*


**Contents:** [What you get](#what-you-get) · [Does it help?](#does-it-help) · [Which AI tools](#which-ai-tools-it-works-with) · [Install](#install) · [Build it](#build-your-first-team) · [Use it](#use-your-team) · [Change or remove it](#change-or-remove-your-team) · [Private data](#your-private-data) · [Past chats](#let-it-learn-from-your-past-chats) · [By hand](#use-the-builder-by-hand) · [Problems](#if-something-doesnt-work) · [Limits](#good-to-know)

## What you get

- **One AI to talk to.** It does the work or hands it out, and tells you the result in plain words.
- **A second pair of eyes** when a mistake would matter. Nobody checks their own work.
- **A list of what only you decide**, such as spending, publishing and deleting.
- **Notes that last** from one conversation to the next: the facts, what is going on now, and what was decided and why.
- **One page for you**, with a picture of who does what, buttons to copy what to say, and how to remove it all.
- **A check for private details that doesn't depend on an AI noticing.** A small program compares each result with your lists, such as members or customers, and points at exact copies of a name, address or number. It doesn't find hints or "Mrs Okafor", so somebody still reads the text.
- **A check-up.** Ask "How is my team doing?" and hear which questions are still open, which first job was never done, which role may not be needed, and the one change worth making first.

Everything is plain text in your project. You can read it, change it and share it.

### Which size?

| Your work | What it builds |
|---|---|
| A single job | Nothing. It says so, and can just do the job |
| One kind of work, and mistakes are easy to see | One AI with rules and notes |
| One kind of work, but a mistake would cost money or trust | One AI and a checker |
| Several kinds of work that need different knowledge | A team of three to six |

### What a plan looks like

You see something like this, and nothing is built before you say yes:

> **One AI and a checker.** Your newsletter is one kind of work, so a team would only be slower. A wrong date in print would upset people, so a second AI checks every issue.
>
> - **Writer:** turns the notes in `inbox/` into one issue
> - **Fact checker:** compares each date, time and name with the notes, and changes nothing
> - **Only you:** send the issue, and decide which names and photos may be used
> - **Private:** the member list. **Never changed:** the notes in `inbox/`. **Internet:** the checker has none, and the writer asks you first
> - **First job:** this month's issue. You get a draft, a list of unused notes and the open questions
>
> Shall I build it, and write this month's issue with it?

## Does it help?

We tried it on three jobs, with and without the skill. The list of checks for each round was written before that round began.

- **For one job that you explain well: no.** The AI alone was just as good, and faster. That is why the skill may tell you that you need nothing new.
- **When you come back later: yes, in one of two jobs.** An editor once said "no phone numbers in print". For the next issue, in a new conversation and without the first instructions, the AI alone printed a member's number both times. With the skill it stayed out both times. In the other job there was no difference.
- **It costs time.** The next job took about three times as long, because of the check: 1 to 1.5 minutes instead of under half a minute. The first job took longer still, with the setting up.

It was a small test, with two runs for each case and one AI model. [See every job, result and score](trials/README.md).

## Which AI tools it works with

| Tool | What it gets | Start your team with |
|---|---|---|
| Claude Code | Its own agents | `/your-team` |
| OpenCode | Its own agents | `@your-team` |
| Codex | Its own agents | `$your-team` (first [trust the project](#if-something-doesnt-work)) |
| GitHub Copilot | Its own agents | "Use the your-team skill" |
| Any other AI that can read files | One page for each role | "Read `team/your-team/START-HERE.md` and start" |

One team can have files for several tools at once. The roles, rules and notes are the same everywhere. No model is written into a team, except in Claude Code, where roles use its `opus`, `sonnet` and `haiku` names. You can [choose the models yourself](#choose-the-models).

Your AI tool must be able to read and write files in a folder. A chat website without file access can't build a team.

## Install

You can skip this if you [paste the sentence above](#start-in-one-minute). Installing makes the skill ready in all your projects.

With **Python 3.9 or newer** the files are made by a script, which is quicker and checks the plan for mistakes. Without Python, your AI writes the same files itself, except the picture page and the check for private details. Nothing else is needed, and the scripts never go online.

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

> Read build-my-team/SKILL.md and follow it. I need help with ...

### Check that it is there

Start a new session and ask: "Which skills do you have?" `build-my-team` should be in the list.

### Update or remove

- **Claude Code:** `/plugin marketplace update exgonline`, then `/plugin update build-my-team@exgonline`. To remove it: `/plugin uninstall build-my-team@exgonline`.
- **Copied folder:** delete the old `build-my-team` folder and copy the new one. To remove it, delete the folder.

Teams you already built keep working without the skill.

## Build your first team

1. **Open your AI tool in a folder for this work.** A new, empty folder is best. Copy in only what the work needs.
2. **Say what you need**, in your own words:

   > Build me a team to run the marketing of my bakery

3. **Answer a few questions.** What should get done? What is one real job you have now? What does good work look like? What may only you decide? What is private? You can skip any of them: it then makes sensible choices and tells you which.
4. **Look at the plan.** Ask for changes until it is right. Nothing is written into your project before you say yes.
5. **See it work.** It does your first real job straight away. Say what you would change, and it writes that down for next time.
6. **Next time**, open `team/<name>/START-HERE.html` in your browser. It has the words to start with.

More ways to ask:

> Help me with a small web shop: one developer, me, and too many bugs

> I run a mixed agriculture business. Build a team for the records, the season plan and the costs

> Do I need a team for this at all?

The last one is a fair question. Often the answer is no.

## Use your team

Start it as shown in [the table](#which-ai-tools-it-works-with), then ask for what you want:

> Plan next week's posts. The new rye bread comes out on Thursday.

It does the work or gives it out, has it checked, and comes back with the result, what isn't proven and what it needs from you. You don't have to know who does what.

These files are made in your project:

| File | What it is for |
|---|---|
| `team/<name>/START-HERE.html` | **The page for you**, to open in a browser. How to start, who does what, how to remove it. `START-HERE.md` is the same as plain text |
| `team/<name>/TEAM.md` | Who does what, the rules, and what only you decide |
| `team/<name>/FACTS.md` | What the team knows, and its open questions |
| `team/<name>/NOW.md` | What is going on, and who checked what |
| `team/<name>/DECISIONS.md` | What was decided, and why |
| `team/<name>/team.json` | The plan everything is made from |
| `team/<name>/check_private.py` | The check for private details, if you named private lists |
| The pages for the AIs | In the folders your AI tool looks in |

**Good habits**

- Fill in `FACTS.md` first. An agent that knows your prices, dates and names guesses less.
- Correct the team when it is wrong, and ask it to write that down.
- After a few weeks ask: "How is my team doing?"

## Change or remove your team

Ask for it. If the skill isn't installed, use the sentence in your `START-HERE.md`:

> Change my team: we need somebody for the newsletter

> Make my team work in Codex as well

Files that you changed by hand are kept, and the new text is put beside them as a `.new` file. Nothing is ever deleted: if a role goes, you are told which file you can remove.

**To remove a team**, delete the files listed in its `START-HERE.md`. Your own work stays.

### Choose the models

Most people can skip this. In `team.json` each role has a `tier`: `high` for hard thinking, `standard`, or `light` for small jobs. You can say which model each tier uses:

```json
"ai_tools": ["codex", "opencode"],
"models": {
  "opencode": { "high": "provider/large-model", "light": "provider/small-model" }
}
```

Use the names your own tool uses. Without `models`, agents use the model of your conversation, or in Claude Code the fitting one of its three. Then build again.

## Your private data

- **What your AI reads goes to the company behind it**, like anything you type. If something must never leave your computer, keep it out of the folder.
- **Say what is private and what must not change.** Every page the AI works by then says so. Health, money and family matters count as private even if you forget to say it.
- **The agents get no commands and no internet by default.** The plan shows you who gets them, and why. The AI you talk to can do whatever your AI tool allows, and its page tells it to ask you first.
- **Your lists are compared with each result**, if you name them, such as a member list in Excel or CSV. The program runs on your computer, sends nothing, and shows what it finds half hidden. It finds copies, not hints: "one family can't pay" and "Mrs Okafor" get past it. It doesn't compare dates, such as a date of birth. The AI has to run it, and it says so when it could not read something. It can't read PDF files or pictures, and in letters and notes it finds only email addresses and long numbers.
- **The team's notes are ordinary files.** If you share the folder or put it in Git, the notes go with it.
- These are instructions to an AI, not locks. Keep a copy of files you can't lose.

## Let it learn from your past chats

If you say yes, the skill looks at what you asked in this project over the last 90 days. That shows what help you need, and what keeps going wrong.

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

You don't need an AI to build the files. Copy one of the [example plans](skills/build-my-team/examples) (a newsletter, software, marketing or agriculture), change it, and run:

```bash
python3 skills/build-my-team/scripts/build_team.py check my-plan.json
python3 skills/build-my-team/scripts/build_team.py build my-plan.json --into /path/to/your/project --dry-run
python3 skills/build-my-team/scripts/build_team.py build my-plan.json --into /path/to/your/project
```

`--dry-run` shows what would happen and writes nothing. `build_team.py checkup team/<name>` shows how a team is doing. The fields are explained in [design-rules.md](skills/build-my-team/references/design-rules.md). `ai_tools` takes `claude`, `codex`, `opencode`, `copilot` and `any`. If you leave it out, you get `any`.

## If something doesn't work

| What you see | What to do |
|---|---|
| The tool doesn't know the skill or the team | Start a new session, in the folder where the team was built |
| `python3` is not found | You don't need it. Your AI can write the files itself. On Windows, `python` or `py` may work |
| `PROBLEM ...` | The plan has a mistake. The line says where. Nothing was written |
| "changed by hand, kept" | You edited that file. Compare it with the `.new` file beside it |
| Codex finds the lead but not the agents | Codex uses a project's agents only after you say that you trust the project. Say yes when it asks at the start, then begin a new session |
| The agents don't start by themselves | Ask the lead: "Use the agents of the team for this" |
| Your tool has no agents of its own | Build with `any`. The AI then does each role's work by its page, and asks you to open a new conversation for the check |

Still stuck? [Open an issue](https://github.com/exgonline/build-my-team/issues). Leave out anything private.

## Good to know

- **The limits are mostly instructions, not locks.** Where a tool allows it, a checker also gets no right to edit. In Codex, and with `any`, the limits are words only. Keep your tool's own permission questions switched on for anything that matters.
- **More agents cost more.** In [our trials](trials/README.md), one AI with a checker took about three times as long as one AI alone. That is why you get the smallest size that works.
- **Agents make mistakes.** Where people, animals, money or the law are at stake, a qualified person decides.
- **Team files get shared.** Keep passwords and private details out of them.

## For developers

```bash
python3 -m unittest discover -s tests
```

No packages are needed. After a change to the pages in `render.py`, run `python3 skills/build-my-team/scripts/templates.py > skills/build-my-team/references/without-python.md`. To add an AI tool, write one function and one line in [formats.py](skills/build-my-team/scripts/formats.py), and a test. `SKILL.md` follows the open [Agent Skills](https://agentskills.io) format.

## Licence

[MIT](LICENSE). Made by EXG AI Solutions.
