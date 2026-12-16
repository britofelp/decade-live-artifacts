#!/usr/bin/env python3
"""Privacy gate: decide whether a text may be sent to a non-Anthropic model (D-006).

Usage:  python3 -I docs/worklog/process/scripts/privacy_gate.py <file> [<file> ...]
Exit 0 = PASS (may be sent), 1 = FAIL (send nothing), 2 = usage error, unreadable file, or no exports
found under data/openfinance (the denylist would be empty; pass --no-data to run without it).

FAIL checks (any hit blocks the send):
  1. CPF-shaped numbers (11 digits, formatted or not) and partly masked CPFs that still show digits
     (***.456.789-**, 456.789-**, XXX.456.789-XX, ***816005**). Fully masked (***.***.***-**) passes.
  2. CNPJ-shaped numbers (14 digits) not on the allowlist (sole traders' CNPJs can identify a person).
  3. Denylist built locally from the exports: EVERY word (3+ letters, casefolded, accents stripped)
     in the name and free-text fields (transactionName, foreignPartieName, name, *AdditionalInfo,
     additionalInfo) and in customer_data personal fields. Fails closed: a word is exempt only if it
     is a ONE-WORD line in the allowlist (multi-word allowlist phrases never exempt their words).
     The matched words are printed so a human can judge them: generic terms may be allowlisted,
     names never.
  4. Raw export JSON: 3+ "key": value pairs on one line, 3+ consecutive lines that start with "key":
     (pretty-printed exports), or a known export field with a value.
  5. Any personal value from the local customer_data.json files (names, emails, documents...).
  6. Email addresses and Brazilian phone numbers.
WARN only (printed, does not fail): name-like phrases (2+ capitalised words) not on the allowlist,
for a human glance. Real names from the data are caught by check 3 or 5.
URLs are ignored for checks 3, 4 and the warning. Stdlib only; nothing leaves the machine.
Samples printed for hits never include the matched value.
"""
import glob
import json
import os
import re
import sys
import unicodedata

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
ALLOWLIST = os.path.join(ROOT, "docs", "worklog", "process", "allowlist.txt")
EXPORT_ROOT = os.path.join(ROOT, "data", "openfinance")
USER_GLOB = os.path.join(EXPORT_ROOT, "*")

URL_RE = re.compile(r"https?://\S+")
CPF_RE = re.compile(r"(?<![\d*])\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?![\d*])")
G3, G2 = r"(?:\d{3}|[*Xx]{3})", r"(?:\d{2}|[*Xx]{2})"
MASKED_RES = [
    re.compile(rf"(?<![\w*]){G3}\.?{G3}\.?{G3}-?{G2}(?![\w*])"),   # full CPF shape, mixed masking
    re.compile(r"(?<![\w*.])\d{3}\.\d{3}-[*Xx]{2}(?![\w*])"),     # 456.789-**
    re.compile(r"\*{2,}\d{6,}\**"),                                 # ***816005**
]
CNPJ_RE = re.compile(r"(?<!\d)\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}(?!\d)")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?55\s?)?\(?\d{2}\)?\s?9?\d{4}[-\s]?\d{4}(?!\d)")
WORD = r"(?:[A-ZÀ-Ý][a-zà-ÿ'’]+|[A-ZÀ-Ý]{2,})"
JOINER = r"(?:\s+(?:da|de|do|das|dos|e)\s+|\s+)"
NAME_RE = re.compile(rf"\b{WORD}(?:{JOINER}{WORD})+\b")
TOKEN_RE = re.compile(r"[^\W\d_]{3,}")
JSON_PAIR_RE = re.compile(r'"[A-Za-z_]\w*"\s*:\s*("[^"]*"|[\d.\-]+|true|false|null)')
JSON_LINE_RE = re.compile(r'^\s*"[A-Za-z_]\w*"\s*:')
# Only fields that identify the holder; bank names and country codes are not personal.
PERSONAL_KEY_RE = re.compile(r"(?i)^(?!brand|company|product)(?:.*(?:name|email|phone|cpf|document|address|street|birth|mother|father|postcode|zip)|.*number$)")
NAME_FIELDS = {"transactionName", "foreignPartieName", "name"}
FREE_TEXT_RE = re.compile(r"(?i)additionalinfo$")
EXPORT_FIELD_RE = re.compile(r'"(partieCnpjCpf|cpfNumber|transactionName|foreignPartieName|partieNumber|partieBranchCode|personalId|civilName|socialName|email|phone\w*|amount|transactionDate|bookingDate|identificationNumber|paymentMethod)"\s*:\s*\S')


def load_allowlist():
    terms = set()
    if os.path.exists(ALLOWLIST):
        with open(ALLOWLIST, encoding="utf-8") as f:
            for line in f:
                line = line.split("#", 1)[0].strip()
                if line:
                    terms.add(line.casefold())
    return terms


def fold(s):
    """casefold + strip accents, so 'João' and 'joao' match."""
    return "".join(c for c in unicodedata.normalize("NFKD", s.casefold()) if not unicodedata.combining(c))


def digits(s):
    return re.sub(r"\D", "", s)


def walk(o, key=""):
    stack = [(key, o)]
    while stack:
        k, x = stack.pop()
        if isinstance(x, dict):
            stack.extend(x.items())
        elif isinstance(x, list):
            stack.extend((k, y) for y in x)
        else:
            yield k, x


def load_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def build_local_lists(allow):
    """customer_data personal values, and the word denylist from the exports."""
    cust, words = set(), set()
    for udir in sorted(glob.glob(USER_GLOB)):
        for path in glob.glob(os.path.join(glob.escape(udir), "connection_raw_snapshot", "*", "*", "*", "*.json")):
            data = load_json(path)
            if data is None:
                continue
            is_cust = path.endswith("customer_data.json")
            for k, v in walk(data):
                if not isinstance(v, str):
                    continue
                if is_cust and PERSONAL_KEY_RE.search(k) and len(v.strip()) >= 4:
                    cust.add(fold(v.strip()))
                if k in NAME_FIELDS or FREE_TEXT_RE.search(k) or (is_cust and PERSONAL_KEY_RE.search(k)):
                    words.update(fold(t) for t in TOKEN_RE.findall(v))
    one_word_allow = {fold(t) for t in allow if " " not in t.strip()}
    deny = words - one_word_allow
    return cust, deny


def check_text(text, allow, cust, deny):
    problems, warnings = [], []
    json_run = 0
    for n, line in enumerate(text.splitlines(), 1):
        bare = URL_RE.sub(" ", line)
        for m in CPF_RE.finditer(bare):
            if len(digits(m.group())) == 11:
                problems.append((n, "cpf-shaped number"))
        for rx in MASKED_RES:
            for m in rx.finditer(bare):
                g = m.group()
                if re.search(r"\d", g) and re.search(r"[*Xx]", g):
                    problems.append((n, "partly masked CPF (shows digits)"))
        for m in CNPJ_RE.finditer(bare):
            if digits(m.group()) not in allow:
                problems.append((n, "CNPJ not on allowlist"))
        if EMAIL_RE.search(bare):
            problems.append((n, "email address"))
        if PHONE_RE.search(bare):
            problems.append((n, "phone number"))
        hits = {fold(t) for t in TOKEN_RE.findall(bare)} & deny
        if hits:
            problems.append((n, "word(s) from export names/text (denylist): " + ", ".join(sorted(hits))))
        json_run = json_run + 1 if JSON_LINE_RE.match(line) else 0
        if len(JSON_PAIR_RE.findall(line)) >= 3 or EXPORT_FIELD_RE.search(line) or json_run == 3:
            problems.append((n, "raw JSON / export field with value"))
        low = fold(line)
        if any(v in low for v in cust):
            problems.append((n, "customer_data value"))
        for m in NAME_RE.finditer(bare):
            if m.group().casefold() not in allow:
                warnings.append((n, f"name-like phrase not on allowlist: {m.group()}"))
    return problems, warnings


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    no_data = "--no-data" in argv
    argv = [a for a in argv if a != "--no-data"]
    if len(argv) < 2:
        print(__doc__)
        return 2
    allow = load_allowlist()
    cust, deny = build_local_lists(allow)
    if not cust and not deny and not no_data:
        print("ERROR: no exports found under data/openfinance; the denylist is empty. "
              "Put the exports in place, or pass --no-data to check without them.")
        return 2
    failed, rc = False, 0
    for path in argv[1:]:
        try:
            with open(path, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError) as e:
            print(f"ERROR {path}: cannot read ({e.__class__.__name__})")
            rc = 2
            continue
        probs, warns = check_text(text, allow, cust, deny)
        if probs:
            failed = True
            print(f"FAIL {path}: {len(probs)} problem(s)")
            for n, kind in probs:
                print(f"  line {n}: {kind}")
        else:
            print(f"PASS {path}")
        for n, w in warns:
            print(f"  warn line {n}: {w}")
    if rc:
        return rc
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
