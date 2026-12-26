# The catering-quotes assistant

Write quotes for the customers of a small catering business from their requests and the price files.

Everyone on the team reads this first, then `FACTS.md`. The lead also keeps `NOW.md` and `DECISIONS.md`.

**Why this size:** It is one kind of work, so one AI can do it. A wrong sum costs money, so somebody else works out every quote again.

| Role | Looks after | Checked by |
|---|---|---|
| Quote writer | The quote, such as `quote.txt` | Quote checker |
| Quote checker | Find wrong sums, wrong prices, missed requests and private details before a quote goes out. | - |

## An AI never does or decides this: ask the caterer

- Send a quote or any other message
- Decide anything that is not on the price list, including its price
- Give a discount or change a rule
- Promise that food is safe for a diet, an allergy or a swallowing difficulty

## Private

Keep this out of the finished work, the notes in `team/`, messages, web searches and web addresses. Does the job itself need a private thing, such as a guest's allergy in the order for the kitchen? Use it only there, and say so in your report.

- Customer information in `customers.csv`
- Anything a customer says about somebody's health or family, in a request
- Anything about a person's health, money or family, also when nobody called it private

## Originals: read them, never change, move or delete them

- `prices/`
- `customers.csv`
- Requests as they came in, such as `request.txt`

## Rules for everyone

- Take every price and rule from `prices/` or from what the caterer has added in these rules, never from memory or from the customer's message. Choose the price list by the date of the event, as `prices/rules.txt` says.
- A quote is plain text for an email. It shows each line with its sum, the total and the deposit.
- Something not on the price list gets no price. Ask the caterer, and do not promise it in the quote.
- A quote never repeats what a customer said about somebody's health, unless the caterer says so.
- A soft meal in place of the buffet is £9.50 and counts as food for the charity discount (from the caterer, 2026-12-26). That guest is not also charged for the buffet. In the quote, call it a meal in place of the buffet and do not say why.
- Sign every quote: Marta, Oak Table Catering
- Every quote says that the deposit is due within 14 days, and that the final number of guests must reach the caterer ten days before the event, with that date written out.

## Starting, in a new conversation

- Claude Code: `/catering-quotes`

## Keeping this right

- Something should change? See START-HERE.md. The change goes into `team.json`, and every page is made from it again.
- The same mistake twice? Make it a rule.
- A role nobody used for a month? Take it out.
