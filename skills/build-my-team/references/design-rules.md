# How to design a team

These rules come from running agent teams on real work. Each one is there because leaving it out caused trouble.

## The rules

**One lead, in the main conversation.** The person talks to one voice. The lead briefs, reads the results, decides the small things and keeps the notes. It is a skill, not an agent, because it needs the whole conversation.

**Nobody checks their own work.** Every maker has a reviewer who did not make it, cannot change it, and gets the work and the goal but not the maker's opinion. One reviewer can serve several makers. Split reviewers only when the knowledge is truly different, such as facts and safety.

**One owner for each piece of work.** Two makers in the same files overwrite each other. If you can't say who owns something, the roles are wrong.

**Roles follow the work, not job titles.** "Checks doses and withdrawal dates" is a role. "Senior agriculture consultant" is a costume. Add a role only when it needs other knowledge, other tools, or an independent eye.

**The owner's decisions are a list.** Write down what only the person may do. Think of money, anything sent or published, deleting, contracts, people, safety and passwords. What is not on the list, the lead may decide.

**Done can be seen.** "The text is good" can't be checked. "Every claim has a source in the brief" can.

**Say what was tried and what was only read.** Most bad surprises come from a guess that was reported as a fact.

**Notes outlive the conversation.** FACTS.md holds what is known and what is still to find out. NOW.md holds where things stand, on one page. DECISIONS.md holds what was decided and why. Without them each new session starts from nothing.

**Match the cost to the job.** `high` for judgement and safety, `standard` for most work, `light` for sorting, copying and formatting. A team where everything is `high` is a badly designed team.

## Where harm is possible

Health, animals, chemicals, machines, electricity, children, law, tax and money need more:

- Name the qualified person who decides: the vet, the electrician, the accountant. Put it in `owner_only`.
- The team prepares, compares and reminds. It doesn't diagnose, prescribe, certify or sign.
- Official information comes from its source, such as the product label or the authority's own page, with the date it was read. Rules differ by country, so ask which one.
- Give the reviewer the job of finding what could hurt someone, before anything about style.
- In an emergency the team says who to call. It doesn't try to solve it.

## The plan: team.json

| Field | What it is |
|---|---|
| `name` | Lower case words joined by hyphens. It becomes the name of the lead: `/name` in Claude Code, `$name` in Codex, `@name` in OpenCode |
| `purpose` | One or two sentences: what the team gets done, and for whom |
| `owner` | How the team refers to the person, such as "the farmer". Not a private name if the files will be shared |
| `owner_only` | What only the owner may do or decide |
| `ai_tools` | Where the team will run, one or more of `claude`, `codex`, `opencode`, `copilot`, `any`. Left out, it is `any`: plain pages that every AI can follow |
| `models` | Optional. Model names for each tier, by AI tool: `{"codex": {"high": "...", "light": "..."}}`. Left out, Claude Code uses its opus, sonnet and haiku, and the others use the model of the conversation. Never guess a model name: ask, or leave it out |
| `rules` | Rules for everyone. Few, and specific to this work |
| `roles` | The list of roles, see below |
| `first_jobs` | `title`, `role` and `done_when`. Real, small and useful |
| `facts`, `open_questions` | Optional. What is known, and what the lead must ask. They fill FACTS.md the first time only |

Each role:

| Field | What it is |
|---|---|
| `id` | Lower case words joined by hyphens |
| `title`, `mission` | A plain title, and one to three sentences on the job |
| `kind` | `lead` (exactly one), `maker`, `reviewer` or `helper` |
| `when` | Not for the lead. When the lead should use it: "Use for ...". This decides whether the agent gets chosen, so be exact |
| `owns` | What belongs to this maker and to nobody else. Name the folder or file where you can: "Budget (`money/`)". The script only notices the same words twice, so look for overlaps yourself |
| `does`, `never` | The few things that are not obvious |
| `done_when` | How anyone can see that the work is done. Needed for every role except the lead |
| `reviewed_by` | The `id` of the reviewer. Needed for every maker |
| `tier` | `high`, `standard` or `light`. Not for the lead, which uses the model of the conversation |
| `tools` | Leave it out for the normal set. The names are the same for every AI tool, and the script translates them for Claude Code, OpenCode and Copilot. With `codex` and `any` the limits are only words. OpenCode does not limit MCP tools Makers read, write and run commands, helpers read and write, reviewers only read. A list here replaces the normal set, so name everything. For work that needs the web: `["Read", "Grep", "Glob", "Write", "Edit", "WebSearch", "WebFetch"]`, without `Write` and `Edit` for a reviewer. Give a reviewer `Bash` only if it must run tests, because a command can also change files |

## Before you build

- Could one agent do this just as well? Then don't build a team.
- Does every maker have a reviewer, and every piece of work one owner?
- Take each role away in your mind. What would go wrong? If nothing, leave it out.
- Would a stranger understand each role from its file alone?
- Is everything that costs money, leaves the building or can't be undone in `owner_only`?
- Is there any secret, customer name or private detail in the plan? Take it out.
