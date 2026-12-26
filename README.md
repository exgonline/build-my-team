# Build my team

A skill for [Claude Code](https://code.claude.com) that designs a team of AI agents for **your** work, and builds it.

Tell it what you do: software, marketing, a farm, a school play. It asks a few questions, proposes a small team, and after your yes it writes the files. You then talk to one lead, who gives the work to the others and has it checked.

## What you get

- **A lead** you call with `/your-team`
- **Three to six agents** with clear jobs, each one's work checked by somebody who didn't make it
- **A list of what only you decide**, such as spending, publishing and deleting
- **Notes that last**: what is going on now, and what was decided and why

## Install

In Claude Code:

```
/plugin marketplace add exgonline/build-my-team
/plugin install build-my-team@exgonline
```

Or copy the folder `skills/build-my-team` into `~/.claude/skills/`.

You need Python 3.9 or newer. The scripts use nothing else, never go online and never delete a file.

## Use

> Build me a team to run the marketing of my bakery

Start a new session when it is done, so that the new agents are found. Then type `/` and the name of your team.

### It can learn from your past chats

If you say yes, the skill looks at what you asked Claude Code for in this project over the last 90 days. That shows which experts you need, and what keeps going wrong.

- It never does this without asking.
- It reads only what you typed, not the answers or your files.
- It masks things that look like passwords, keys, email addresses and long numbers. Masking can miss something, and it doesn't hide names or street addresses.
- The script sends nothing anywhere, but what it finds becomes part of your conversation with Claude, like anything else you show it.
- It works with the chats Claude Code keeps on your computer, not with chats on claude.ai.

To see how much there is, without showing any of it:

```
python3 skills/build-my-team/scripts/read_chats.py --project . --count-only
```

### Changing a team

To change the team later, ask: "Change my team: we need somebody for the newsletter." Files you changed by hand are kept.

## Examples

Three finished plans are in [`skills/build-my-team/examples`](skills/build-my-team/examples): software, marketing and a farm. To see what the builder makes of one:

```
python3 skills/build-my-team/scripts/build_team.py build skills/build-my-team/examples/farm.json --into /tmp --dry-run
```

## Good to know

- The limits are instructions to the agents, not locks. Keep Claude Code's own permission questions switched on for anything that matters.
- A team uses more of your Claude allowance than one conversation. The skill tells you when you don't need one.
- Agents make mistakes. Where people, animals, money or the law are at stake, a qualified person decides.

## Tests

```
python3 -m unittest discover -s tests
```

## Licence

MIT. Made by EXG AI Solutions.
