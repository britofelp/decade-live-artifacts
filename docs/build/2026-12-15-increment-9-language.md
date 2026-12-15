# Build increment 9: Portuguese and English, part 1 (the mechanism, the opening and the comparison)
- Phase: build
- Date: 2026-12-15
- Status: draft
- Question / scope: Can a visitor read the pages in Portuguese or English without any figure, decision or stored text changing? Part 1 covers `/` and `/explore`. The product at `/app` is part 2.
- Depends on: D-004, D-006; `build/2026-12-15-increment-7-pages.md`
- Agents: executor (builder: code, tests, this doc); review rounds: none yet

## Answer
Yes, for the two pages. A PT | EN selector changes the wording and the formats in place, with no request to the server and no model call. `/app` has no selector yet and stays in Portuguese.

## Body

### How it works
- **One file per language:** `prototype/texts/pt.json` and `prototype/texts/en.json`, with the same keys. `{name}` marks a value. The server sends both to the pages as `/texts.js`; `prototype/texts.py` reads them for text built in Python.
- **A missing key is an error,** never a blank, so the browser check finds it.
- **Categories, outcomes and request kinds are named from their codes** (`cat.transfer_person`), never by translating a label. The Portuguese category names are tested to equal the product's.
- **One formatter per kind** of figure or date, in `texts.py` and in `page.js`: `R$ 1.986,05` and `R$1,986.05`, "agosto de 2026" and "August 2026".
- **A first visit is in English,** for everyone: the browser's own language is not looked at. A choice is saved in the browser, always wins, and carries from page to page. The page's title and `lang` follow it.
- **The product is called "Cashflow" in both languages,** in the brand and the browser tab of the three pages. Portuguese headings and sentences still say "fluxo de caixa".
- **The server's own errors** follow a header, `X-Lang`. The data it sends is the same in both languages.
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
```

### For part 2: the chat
Decided by the owner on 2026-12-15: an answer uses the language the person writes in, and the selected language when that is unclear. Fixed text around the answer follows the selector.

## Inconsistencies
- In English, the link from the comparison to the product says the product is in Portuguese for now. Part 2 removes that note.

## Unresolved
- The word rules were tried on phrases written by the builder. A person will find others.
- No one has used the selector with a screen reader. Roles, labels and focus were checked by script.

## Review log
None yet.
