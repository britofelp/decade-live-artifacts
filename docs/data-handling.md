# Where the data goes

The exports are mocked. Masking names is a feature of the product, so it is built as if they were not.

**What Claude sees.** The product calls it in four places:

| Call | What is sent |
|---|---|
| Label a payee | Transaction type, direction, merchant code, an amount range, how many rows and how often, and the bank's description if it passes the filter |
| Write a report paragraph | Exact totals, counts, shares, months and category names, including any you made. No payee names and no list of transactions |
| Read a request in plain language | Your text with names swapped for pseudonyms, and a list of payees with type, direction, category and number of rows. On the page, also earlier requests and saved views |
| Word an answer in the chat | Your question, up to two earlier ones, and the exact amounts code computed for it. These can include single transactions and the largest payees, with people masked |

- **Withheld:** names of people, anything that might be one, the account holder's details, account numbers, transaction ids and the bank's raw replies. Those payees appear as "Person A" or "Business A". Names the filter recognises as companies are sent.
- **Digits:** any word with a digit is dropped from a bank description. In your own text, a number that looks like a CPF stops the request, and other numbers, such as an amount, are sent.
- **A last check** runs on the text before every label, request and answer call, and stops the call if a listed name or a CPF-like number is still there.
- **The comparison of approaches** (`cashflow/engines/engines.py`, not part of the product) sends more, because some approaches need it: transactions with their amounts and dates, with people masked the same way.

**Asked before.** The plan of a question and the text of an answer are kept in the page's own copy and used again, so the same question sends nothing if it is repeated right away or names its subject. Otherwise it is read again, with the messages before it (see "A question on the page" in [architecture.md](architecture.md)).

**While building this**, Claude Code agents read the exports. Any other provider or web tool gets a text only if it first passes a [privacy check](worklog/process/scripts/privacy_gate.py). The exports and the stores are committed because the data is mocked, and only to a private repository ([D-014](decisions.md)).

**One incident.** The mocked account holder's name for U1 got past the filter, because it was part of a company-style description. It was in 3 distinct prompts, sent 5 times in all, only to Anthropic. The holder's details are now masked before any prompt is built, and the stored copies of those prompts were blanked. A later scan found no holder values in the prompts or pages of the main runs.

**Two gaps remain.** A sole trader whose name looks like a company's, and who is not known from elsewhere in the data, could still be sent. So could a name typed in lower case that is in no list and on no transaction.
