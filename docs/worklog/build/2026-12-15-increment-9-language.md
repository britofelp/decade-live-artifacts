# Build increment 9: Portuguese and English
- Phase: build
- Date: 2026-12-15
- Status: draft
- Question / scope: Can a visitor read the pages in Portuguese or English without any figure, decision or stored text changing? Part 1 covers `/` and `/explore`; part 2 covers the product at `/app` and its conversation.
- Depends on: D-004, D-006; `build/2026-12-15-increment-7-pages.md`
- Agents: executor (builder: code, tests, this doc); review rounds: none yet

## Answer
Yes, on the three pages. A PT | EN selector changes the wording and the formats and calls no model. On `/app` the figures, rows, decisions and stored texts are the same in both languages. The conversation answers in the language the person writes in.

## Body

### How it works
- **One file per language:** `prototype/texts/pt.json` and `prototype/texts/en.json`, with the same keys. `{name}` marks a value. The server sends both to the pages as `/texts.js`; `prototype/texts.py` reads them for text built in Python.
- **A missing key is an error,** never a blank, so the browser check finds it.
- **Categories, outcomes and request kinds are named from their codes** (`cat.transfer_person`), never by translating a label. The Portuguese category names are tested to equal the product's.
- **One formatter per kind** of figure or date, in `texts.py` and in `page.js`: `R$ 1.986,05` and `R$1,986.05`, "agosto de 2026" and "August 2026".
- **A first visit is in English,** for everyone: the browser's own language is not looked at. A choice is saved in the browser, always wins, and carries from page to page. The page's title and `lang` follow it.
- **The product is called "Cashflow" in both languages,** in the brand and the browser tab of the three pages. Portuguese headings and sentences still say "fluxo de caixa".
- **The server's own errors** follow a header, `X-Lang`. The figures it sends are the same in both languages.
- **The opening's word rules** read both languages, whichever is selected.

### What is not translated
The words a visitor typed, the saved prompts, the engines' recorded reasons and measurements, the requests, the sentences engines wrote to the person, and the benchmark's case texts. The page says so, and marks the language of each of these for screen readers.

### Checks, 2026-12-15
- `prototype/tests/test_texts.py`: same keys and values in both files, no key missing or unused, no sentence left in the two pages, Python and JavaScript formats equal, the same figure after reading it back, and the same destination for the same message in both languages.
- `docs/research/scripts/inc7_explore_check.mjs` now runs every state in both languages: 225 + 225 states, 5,250 figures and texts, 0 problems [doc: ../research/scripts/inc7_explore_check.mjs]. Adding 0.1 point to English percentages on purpose made it fail.
- The same check on a scratch copy with simulated benchmark results: 0 problems. Those results were never in this repository.
- `/app`, before and after, for the three users at 1280 and 390 px: same text, apart from non-breaking spaces in the chart's axis. The name in its brand and tab changed afterwards.

At 390 px, figures in the comparison's tables used to break in the middle of a number. They no longer do, in either language.

### How to repeat the checks
```sh
python3 -m pytest prototype/tests
python3 prototype/ui.py --port 8790 &
node docs/research/scripts/inc7_explore_check.mjs http://127.0.0.1:8790    # needs Chrome and Node 22 or later
node docs/research/scripts/inc9_app_check.mjs http://127.0.0.1:8790 5
```

### `/explore` in Portuguese, the rest
On the Portuguese page, only the quoted prompts stay in English.
- **The benchmark's cases are locked,** so the Portuguese of their titles, reasons and events is in `prototype/texts/pt.json`, by case id. A test fails if a case has none, or if the English copy differs from the case file.
- **What code recorded in English** (measurements, reasons, and the sentences of three engines) is kept as 23 patterns, each with its Portuguese. The figures come from the recorded sentence. A test fails if a recorded sentence matches no pattern; the browser check compares the figures of both versions.
- **What the AI engines wrote to the person** was already in Portuguese, and stays as written on both pages.

### Part 2: the product
- **The language belongs to the request.** `/app` sends the same `X-Lang` header, and `texts.py` holds the language while that request is answered. Cached pages hold codes and no sentences, so one copy serves both languages.
- **Codes, not labels.** Who decided a row, why a month is incomplete and what went wrong when new months arrived are stored or sent as codes and named when shown.
- **Saved views and created categories** keep the words they were made with, in both languages.
- **Bank descriptions** stay as the bank wrote them.

### The conversation
Decided by the owner on 2026-12-15: an answer uses the language the person writes in, and the selected language when that is unclear. Fixed text around the answer follows the selector.

- **The message decides,** by its small words (`texts.language_of`). A reply is stored with its language and is not translated later. A reply stored before this has no mark and is in Portuguese.
- **Everything in a reply is in that language:** the model's text, the sentences code adds, the names of the figures, money, dates, the filter and the limits.
- **Units are named in both:** "média por mês" and "monthly average" are never called a total.
- **The checks on the model's text read both languages.** They cover figures and dates in that language's format, false claims that the data lacks something, advice, a monthly average called a total and the reverse, and the limit on length. A new check turns down a reply with a sentence in the other language. After two refusals, code writes the answer.
- **A category is recognised by its name in either language,** and so are the words that name a fact, a month or a follow-up.

**What changed in the prompts.** Only the prompt that words an answer. Four places now depend on the language of the answer:

| Place | Before | Now, English / Portuguese |
|---|---|---|
| Language | "in the language of the question (Brazilian Portuguese if unsure)" | "in English, every sentence of it," / "in Brazilian Portuguese, every sentence of it," |
| Amounts | `R$ 1.234,56` | `R$1,234.56` / `R$ 1.234,56` |
| Projection | "se o nível recente continuar" | "if the recent level continues" / "se o nível recente continuar" |
| Masked names | "Pessoa A" and "Empresa B" | "Person A" and "Business B" / "Pessoa A" and "Empresa B" |

Two sentences were added after the first test with the real model, the same in both languages:
- 'A name ending like "_from_2025-09_to_2026-06" is an average of those months only: if you say its period, say that one, never "period".'
- '"overview" is the last complete month beside the average of the months before it: in at most three sentences, say first what came in, went out and was left that month, then how that compares with the averages; code adds what has no explanation, and the list has the rest.'

The facts sent with it name the categories, and the reason for no projection, in the language of the answer. The note that asks for a second try can now also say "not every sentence is in English". The prompts that plan an answer or read a request did not change.

**After the real model answered ten questions, 2026-12-15.** Every fact and language was right. Three things were not, and are corrected [doc: ../../prototype/tests/test_chat_periods.py]:
- **An average said of the wrong months.** Each average now has its months in its name, and a reply that ties a figure to other months is turned down. The same check found this in two more of those replies, about one-off costs.
- **Overviews too long.** The last complete month comes first, then the comparison, then one line on what has no explanation: four sentences at most. The rest is under "Numbers used".
- **True sentences turned down.** What is said in brackets about one payee is no longer read as said of the next one. "Envios", "de nenhum deles", a month covered only in part, a category called "No category" in a list, and a merchant code that is part of a payee's name now pass. The false versions of each are still turned down.

### Checks of part 2, 2026-12-15
- `docs/research/scripts/inc9_app_check.mjs`: three users, five months each, both languages, at 1280 and 390 px: 180 sections, 4,003 and 3,925 figures, 491 figures opened and 656 row histories per width, 0 problems [doc: ../research/scripts/inc9_app_check.mjs]. One centavo added on purpose to some English amounts was found.
- `prototype/tests/test_chat_languages.py`: the 52 questions and a twin of each in the other language, with ideal invented plans, whichever language the page is in. Each pair gets the same facts and figures, and every text of the reply is in the language of the question.
- English versions of the real replies of 2026-12-15, right and wrong, with English figures and dates.
- The Portuguese data of the page before and after, 3,259 entries: the same but for one corrected phrase ("no último mês completo") and one list joined with commas. The conversation's figures got clearer names, with their unit.
- A browser run with an invented model: questions, a saved view, an answered question, the selector in the middle of a conversation, going back to the original and undoing it, for three users in both languages at both widths.

No real model was called in these checks. To test with it, `docs/research/scripts/chat_questions_check.py --twins` asks each question in the other language.

## Inconsistencies
None.

## Unresolved
- The real model has not answered again since the period check and the shorter overview, so how often a right reply is turned down is not known.
- The word rules were tried on phrases written by the builder. A person will find others.
- No one has used the selector with a screen reader. Roles, labels and focus were checked by script.

## Review log
None yet.
