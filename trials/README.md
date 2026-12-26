# Does it help? What we tried, and what came out

Three made-up but realistic jobs, each with traps such as notes that contradict each other, a wrong weekday, an old price list and private remarks. Every job was done twice with the skill and twice by the same AI without it, from the same instructions. Then came a second visit: the owner corrected the first result once, and later a **new conversation** got the next job in one short sentence.

## Results

Points out of 10, for each of the two runs:

| Job | Without the skill | With the skill |
|---|---|---|
| First visit: newsletter | 10, 10 | 10, 10 |
| First visit: quote for a customer | 10, 10 | 10, 10 |
| First visit: report to a funder | 10, 10 | 10, 10 |
| Second visit: next newsletter | **9, 9** | 10, 10 |
| Second visit: next quote | 10, 10 | 10, 10 |

| Time | Without | With |
|---|---|---|
| First visit | about half a minute | 1.5 to 3 minutes, with the setting up |
| Second visit | under half a minute | 1 to 1.5 minutes, with the check |

## What we take from it

- **For one job that you explain well, you don't need this skill.** The AI alone was just as good, and faster.
- **What you said once got lost without it.** On the first visit the editor said "no phone numbers in print". For the next issue both runs without the skill printed a member's phone number, because a note asked for it. One of them told the owner so. Both with the skill left it out and gave the office address.
- **The AI alone also kept notes.** All four runs without the skill wrote down the owner's corrections in a file of their own, and followed them. What they lost was a rule from the first conversation that nobody had needed to correct.
- **The skill was slower and wordier.** Its messages were longer, one pass of a checker couldn't find the files it had to compare with, and the new check for private details gave false alarms. Three of the four second visits with the skill ran commands to read files before asking, though its page told it to ask. One newsletter was handed over before its check was finished, which it said, and its notes were not brought up to date. We changed the skill after these runs for all of that. The changed version has not been through these trials again.

## How far you can trust this

Not very far: it is small. Two runs for each case, one AI model (Claude Sonnet, in Claude Code, December 2026), made-up jobs that we wrote ourselves, and an AI in the place of the owner. The runs with the skill used a draft of version 0.3. On the first visit the owner's instructions lay in a file, and before the second visit we took that file away, as if they had been typed in a chat.

The list of [checks](checks.md) was written before each round began. Another AI gave the points. It wasn't told which results were made with the skill, but some of the messages mention a checker, so it could have guessed. It allowed quotes with 45 buffets instead of 46, because check 6 does. Read strictly, three of the four first quotes, two without and one with the skill, would lose two points.

You can check the [jobs](jobs), the [second visit](second-visit), every [result and message](results), and the [points](results/scores.json). The notes that the AIs kept and the corrected first results are in [notes](results/notes). The times are from our own log.
