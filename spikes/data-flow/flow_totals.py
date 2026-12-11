"""Spike: aggregate money flows per user (12-month snapshot). Aggregates only; no names, no IDs.
Usage: python3 -I spikes/data-flow/flow_totals.py <repo_root>
"""
import glob, json, os, sys
from collections import defaultdict
root = sys.argv[1]
def f2(x):
    try: return float(x)
    except: return 0.0
def load(u, name):
    p = glob.glob(os.path.join(root, 'data/openfinance', f'openfinance-{u}', 'connection_raw_snapshot', '*', '*', '*', name))
    return json.load(open(p[0])) if p else None
for u in (1, 2, 3):
    print(f'=== U{u}')
    acc = load(u, 'accounts.json') or []
    inc = defaultdict(float); out = defaultdict(float); n = defaultdict(int); months=set()
    for a in acc:
        for t in a.get('transactions') or []:
            amt = f2((t.get('transactionAmount') or {}).get('amount'))
            k = t.get('type') or '?'
            months.add((t.get('transactionDateTime') or '')[:7])
            if t.get('creditDebitType') == 'CREDITO': inc[k] += amt; n['in '+k]+=1
            else: out[k] += amt; n['out '+k]+=1
    print('months', len(months), min(months), max(months))
    print('acc_in ', round(sum(inc.values())), {k: round(v) for k, v in sorted(inc.items(), key=lambda x:-x[1])})
    print('acc_out', round(sum(out.values())), {k: round(v) for k, v in sorted(out.items(), key=lambda x:-x[1])})
    cards = load(u, 'credit_cards.json') or []
    cd = defaultdict(float); cc = defaultdict(float); inst = 0; ntx = 0; nonbrl = 0
    for c in cards:
        for t in c.get('transactions') or []:
            ntx += 1
            amt = f2((t.get('brazilianAmount') or t.get('amount') or {}).get('amount'))
            if (t.get('amount') or {}).get('currency') not in (None, 'BRL'): nonbrl += 1
            k = t.get('transactionType') or '?'
            if t.get('chargeNumber') not in (None, '', 0, '0', 1, '1'): inst += 1
            if t.get('creditDebitType') == 'CREDITO': cc[k] += amt
            else: cd[k] += amt
    print('card_debit ', round(sum(cd.values())), {k: round(v) for k, v in sorted(cd.items(), key=lambda x:-x[1])})
    print('card_credit', round(sum(cc.values())), {k: round(v) for k, v in sorted(cc.items(), key=lambda x:-x[1])})
    print('card rows', ntx, 'installment rows', inst, 'non-BRL', nonbrl)
