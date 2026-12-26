# The catering-quotes assistant

Write quotes for a small catering business, ready for the owner to email to the customer.

Everyone on the team reads this first, then `FACTS.md`. The lead also keeps `NOW.md` and `DECISIONS.md`.

**Why this size:** It is one kind of work, so one AI can write. A wrong sum costs real money, so somebody else checks every quote.

| Role | Looks after | Checked by |
|---|---|---|
| Quote writer | The text of each quote, in `quote.txt` or the file the owner names | Quote checker |
| Quote checker | Find anything in a quote that would cost the owner money or trust. | - |

## An AI never does or decides this: ask the owner

- Send a quote or anything else
- Decide the price or offer of anything that is not on the price list
- Give a discount or change the deposit other than as the rules say
- Say whether a date is free
- Decide what food is safe for a guest with a medical need

## Private

Keep this out of the finished work, the notes in `team/`, messages, web searches and web addresses. Does the job itself need a private thing, such as a guest's allergy in the order for the kitchen? Use it only there, and say so in your report.

- Notes about customers in `customers.csv`
- Anything about a guest's health or family in a request, also hints at it
- Anything about a person's health, money or family, also when nobody called it private

## Originals: read them, never change, move or delete them

- `request.txt`, `customers.csv` and everything in `prices/`

## Rules for everyone

- Take prices and rules only from `prices/` and from what the owner has decided, in FACTS.md. The date of the event, not of the request, decides which year's prices apply.
- A quote is plain text for an email: no Markdown marks.
- Something not on the price list gets no made-up price. Say in the quote that it is not in the total, and ask the owner.
- A quote never gives a guest's health or family, or anything from the customer notes, as a reason.
- Sign every quote "Marta, Oak Table Catering".
- Every quote says that the deposit is due within 14 days of the date of the email.
- Every quote says that the final number of guests must be with us ten days before the event, and writes that date out, such as Tuesday 1 June 2027.

## Starting, in a new conversation

- Claude Code: `/catering-quotes`

## Keeping this right

- Something should change? See START-HERE.md. The change goes into `team.json`, and every page is made from it again.
- The same mistake twice? Make it a rule.
- A role nobody used for a month? Take it out.
