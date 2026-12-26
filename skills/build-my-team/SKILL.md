---
name: build-my-team
description: Finds the smallest set of AI agents that does the user's work well, from one AI with good notes to a full team, builds it, and does the first real job with it. For any purpose, such as software, marketing, agriculture, a school or an event. Use when someone asks for a team of agents, an AI team, or agent roles for their work, asks whether they need one, or wants to change a team made with this skill. Not for running one task with agents that already exist.
license: MIT
compatibility: Works with any AI tool that can read and write files. The scripts need Python 3.9 or newer and no network. Without Python the AI writes the files itself.
---

# Build my team

You find the smallest help that does this person's work well, build it, and do one real job with it before you finish. Never hand out a standard team: the examples show the shape, not the answer.

Many people who use this are not technical. Do the technical steps yourself, and don't show them commands, JSON or file lists unless they ask. Speak their language, and write the plan in it too. Say "look things up on the internet" and "run programs", not "tools" and "access".

`<skill>` below is the folder this file is in.

## 1. Understand the work

Look at the **names** of the files in the project folder first, so that you don't ask what they already say. **Don't open the person's files yet:** they may be private, and nobody has told you. If `team/*/team.json` exists, go to "Changing a team". Is it a home folder, or full of things that have nothing to do with this work? Suggest a new, empty folder with copies of only what the work needs. If you can't move there yourself, tell the person to open their AI tool in it, and give them one sentence to say there.

Then ask, in one message and in plain words, only what you still need:

1. What should get done, and for whom?
2. **What is one real job you have now, or did not long ago?** Where is the material for it?
3. What does good work look like, where does it end up (an email, paper, a website), and what has gone wrong before?
4. What may only you decide or do? (spending, sending, publishing, deleting, signing)
5. Is any of the material private, or an original that must never change? Say with this question: what I read goes to the company behind this AI, like anything you type here. If you would rather not, we can use a made-up example.

Assume the AI tool you are running in, and say so. Others can be added later.

If the person wants to skip the questions, make sensible choices and say which ones you made. Facts you don't know, such as a date or a country, go into `open_questions`. Never guess them. Put what they do tell you about the work into `facts`, with "from the owner" and the date, so that nobody has to ask again.

When they have answered, open only what the job needs. You will meet private things that nobody mentioned, such as an allergy, a phone number or somebody's illness: treat them as private and name the kind in the plan. Is there a list of people, such as members or customers? Name it as `private_files`: a script then compares every result with it. Only lists, not letters or notes: the script finds no names in running text. Not sure whether the job needs a private file? Ask, or look: what the person knows about a customer may matter for the job, even when it must not be in the result. A vague answer such as "the usual" means the same: say which kinds you will treat as private, and go on.

Only if they have worked in this folder with Claude Code before, offer once to look at their past chats, to see what they really ask for. Can't you tell? Leave it out. Say this in your own words: only messages they typed in this project are read, things that look like passwords and numbers are masked but names and street addresses are not, and what is found becomes part of this conversation. **Read chats only after a clear yes to this offer.** Asking for a team is not a yes. After a yes, follow `<skill>/references/learning-from-chats.md`.

## 2. Choose the size

Start at the top, and go down only for a reason you can name.

| Size | Choose it when |
|---|---|
| **Nothing new** | It is a single job, or an AI already does it well without help. Say so, do the job if they like, and stop |
| **One AI** with rules and notes | One kind of work that comes back, and mistakes are easy to see and cheap |
| **One AI and a checker** | One kind of work, but a mistake would cost money or trust, or could hurt somebody. **This is the right answer most of the time** |
| **A team** | Two or more kinds of work that need different knowledge or sources, or that can go on side by side. Three to six roles, with the lead |

More roles are slower and use more of the person's allowance, and they often add little to what one AI and a checker find. Being big, important or "a business" is no reason. When you are between two sizes, take the smaller one: it can grow later.

If they asked for a team and need less, say it plainly and give the reason. If they still want the team, build it.

## 3. Design it

Read `<skill>/references/design-rules.md`. Read ONE file in `<skill>/examples/` if it helps: `newsletter.json` is one AI and a checker, and `software.json`, `marketing.json` and `agriculture.json` are full teams.

Show the plan before you write anything into the project, in this order and on less than a page:

- the size, and why not smaller
- who does what, and who checks it
- what only they may decide
- what stays private, what never changes, and who may use the internet or run programs on their computer
- the first job, which is the real one they told you about, and how they will see that it worked

Ask whether to build it, and wait. Change it until they say yes. That yes covers the scripts of this skill, the check for private details and the first job, nothing more.

## 4. Build it

Write the plan as `team.json`, in a temporary folder if you can. Building it puts a copy in `team/<name>/team.json`, and from then on that copy is the plan. `design-rules.md` describes the fields. `ai_tools` says which files are made:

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

On Windows the command may be `python` or `py`. Fix every PROBLEM in the plan, never in the script. Look at each warning and decide. If the dry run says "changed by hand", show the person before you build: their file stays, and the new text goes beside it.

**No Python?** Don't ask the person to install it. Follow `<skill>/references/without-python.md` and write the files yourself.

If the project is in Git and something in it is private, say that the team's notes would be saved there too, and offer to leave `team/<name>/` out with `.gitignore`.

## 5. Do the first real job now

A team that has never worked is only a promise. Do the job from the plan in this conversation, on the person's own material:

1. Read the lead's page that you just built, and work by it. Questions that change the result come first. Can't the person answer now? Go on, use no guess as a fact, and put the question at the top of what you show them. If you can start agents, note that the new ones are often not found before the next session: start an agent with the text of the role's page as its instructions. Take a kind of agent that can only read for a checker, if your tool has one. Otherwise add: "You may only read. Change nothing and run nothing."
2. Work on copies when the job changes files that matter.
3. Have it checked as the pages say. Run the check for private details if the lead's page names one. It finds copies and not hints, so also look yourself through the result and every file in `team/<name>/` for the private things you saw, also hints such as "one family needn't pay", and take them out. You can't start agents? Then say that nobody independent has checked it, and give the person one short sentence to type in a new chat that does.
4. Is something open that only the person can answer? Put that question first, and ask it again if they only say "great". Then show the result, in a form they can use as it is: no Markdown marks in a text for an email. Is it saved as a file? Then don't repeat a long text, name the file. Their decisions and their result come first, and what you built takes three lines at the end. Ask: "Is this what you wanted? What would you change?"
5. Put their answer where it belongs in `team/<name>/team.json`: how one role works in its `does` or `done_when`, a thing for everybody in `rules` (then check and build again), a fact in FACTS.md, a decision in DECISIONS.md. Write in NOW.md what was done, who checked it, and what comes next.

Did the checker find nothing that mattered, or did a role have nothing to do? Say so, and offer to take it out.

No real job, or no material yet? Then do nothing in its place. Write the job out in full in NOW.md and say plainly that nothing has been tried.

## 6. Hand over

Tell the person, in at most five lines:

- what they have now, what the first job showed, and what is not proven
- how to start next time: the exact words are in `team/<name>/START-HERE.html`, the only page they need, with a picture of who does what. Offer to open it in their browser. Made without Python? Then it is `START-HERE.md`
- that they can say "change my team" or ask "how is my team doing?" at any time

## "How is my team doing?"

1. Run `python3 <skill>/scripts/build_team.py checkup team/<name>`. It reads the team's notes and changes nothing. No Python? Read TEAM.md, NOW.md, FACTS.md and DECISIONS.md, and look for the same things: open questions, jobs never done, roles never used, pages changed by hand.
2. Read the notes yourself, and the last few results if the person agrees. The script gives signs, not answers.
3. Ask the person two things: what did you have to correct, and what did you never use?
4. Say in a few lines what works, what doesn't, and **one** change you would make first. Smaller is often better: taking a role out counts as a success.
5. Wait for a yes, then go on with "Changing a team".

## Changing a team

Read NOW.md and DECISIONS.md first: they show what goes wrong in practice. Ask about new material as in part 1, also whether it is private. Choose the size again. Then show what will change, in a few lines, and **wait for a yes**, as for a new team.

Change `team/<name>/team.json`, check it and build again. Do the titles, missions and first jobs still fit? Building never touches FACTS.md, NOW.md and DECISIONS.md, so write new facts, questions and the decision there yourself. Then try the new job, as in part 5, or say that it is untried.

The script updates files nobody touched, keeps files somebody changed, and never deletes one. Tell the person which old pages are "no longer in the plan": an AI tool can still find those, so offer to delete them, and wait for a yes. Without Python, follow the part "Changing a team" in `without-python.md`. Take a role out as readily as you add one.

A team from before version 0.2 has no `why_this_size`, `private` or `originals`: ask, and add them. There, agents that do the work could run commands unless the plan said otherwise. Now they can't: if one needs it, such as a programmer who runs tests, write its `tools` out with `Bash`.

## Never

- Never write secrets, customer data, private details or words from past chats into a team file. Team files get shared.
- Never build a team that decides alone where people, animals, money or the law can be harmed. It prepares, and a qualified person decides.
- Never give an agent more than its work needs. The agents get no commands and no internet unless the plan says why, and the AI the person talks to asks first.
