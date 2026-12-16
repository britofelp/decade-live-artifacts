#!/usr/bin/env python3
# Q-008 xcheck, one-line path fix of the verbatim GPT script q008-xcheck.py: line 109 'bill.get("transactions")' -> 'b.get("transactions")'.
# Cross-model recompute for Q-008 (2026-12-11). Written by openai/gpt-5-mini via the Vercel AI Gateway
# (gpt-5.5 timed out twice) from measure definitions and field names only, no data values (privacy gate PASS).
# Saved verbatim; read by the main loop before running: no network, no subprocess, no file writes.
# Run: python3 -I docs/worklog/research/scripts/q008-xcheck.py data/openfinance
# Computes two measures per user (U1,U2,U3) from local export files.

import sys, os, glob, json
from decimal import Decimal, ROUND_HALF_UP
from datetime import date

def cents(s):
    d = Decimal(s)
    q = d.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    return int((q * 100).to_integral_value())

def day(dstr):
    if not dstr: return None
    try:
        return date.fromisoformat(dstr[:10])
    except:
        return None

def find_files(root, user, name):
    pattern = os.path.join(root, user, '**', 'connection_raw_snapshot', '**', name)
    return glob.glob(pattern, recursive=True)

def load_json_first(paths):
    for p in paths:
        try:
            with open(p, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            continue
    return []

def collect_user(root, userdir):
    # Accounts
    accounts = load_json_first(find_files(root, userdir, 'accounts.json')) or []
    acct_rows = []
    acc_index = 0
    for acc in accounts:
        aid = acc.get('id','')
        txs = acc.get('transactions') or []
        seen = set()
        for t in txs:
            tid = t.get('transactionId')
            seen.add(tid)
            if t.get('creditDebitType') == 'DEBITO':
                amt = t.get('transactionAmount',{}).get('amount')
                cur = t.get('transactionAmount',{}).get('currency')
                if amt and cur == 'BRL':
                    dt = day(t.get('transactionDateTime'))
                    if dt:
                        acct_rows.append({'amt': cents(amt), 'day': dt, 'idx': acc_index})
                        acc_index += 1
        txs2 = acc.get('transactions_current') or []
        for t in txs2:
            tid = t.get('transactionId')
            if tid in seen: continue
            if t.get('creditDebitType') == 'DEBITO':
                amt = t.get('transactionAmount',{}).get('amount')
                cur = t.get('transactionAmount',{}).get('currency')
                if amt and cur == 'BRL':
                    dt = day(t.get('transactionDateTime'))
                    if dt:
                        acct_rows.append({'amt': cents(amt), 'day': dt, 'idx': acc_index})
                        acc_index += 1
    # Cards
    cards = load_json_first(find_files(root, userdir, 'credit_cards.json')) or []
    pay_rows = []
    pay_index = 0
    card_tx_for_Ncard = []
    # For measure 2
    overlap_stats = {'joined':0,'equal':0,'debit_sum':0}
    for card in cards:
        # card-level transactions (for N_card and overlap)
        card_tx_list = card.get('transactions') or []
        for t in card_tx_list:
            # compute amount per rule for card rows
            amt_field = t.get('amount') or {}
            cur = amt_field.get('currency')
            if cur == 'BRL' and amt_field.get('amount'):
                amt_c = cents(amt_field.get('amount'))
            else:
                braz = t.get('brazilianAmount',{}) .get('amount')
                if braz:
                    amt_c = cents(braz)
                else:
                    continue
            if t.get('creditDebitType') == 'DEBITO':
                card_tx_for_Ncard.append(amt_c)
        # bill payments and bill transactions for overlap
        bills = card.get('bills') or []
        bill_tx_all = []
        for b in bills:
            bill = b.get('bill') or b  # sometimes nested
            # payments
            pays = bill.get('payments') or []
            for p in pays:
                amt = p.get('amount')
                cur = p.get('currency')
                if amt and cur == 'BRL':
                    dt = day(p.get('paymentDate'))
                    if dt:
                        pay_rows.append({'amt': cents(amt), 'day': dt, 'idx': pay_index})
                        pay_index += 1
            # collect bill transactions for overlap
            btx = b.get('transactions') or []
            for bt in btx:
                bill_tx_all.append(bt)
        # measure 2 joining: pair card_tx_list and bill_tx_all by transactionId in order
        bill_map = {}
        for bt in bill_tx_all:
            tid = bt.get('transactionId')
            if tid is None: continue
            bill_map.setdefault(tid, []).append(bt)
        for ct in card_tx_list:
            tid = ct.get('transactionId')
            if tid is None: continue
            lst = bill_map.get(tid)
            if not lst: continue
            bt = lst.pop(0)
            overlap_stats['joined'] += 1
            # compute amounts per card rule
            def amt_for(tx):
                a = tx.get('amount') or {}
                cur = a.get('currency')
                if cur == 'BRL' and a.get('amount'):
                    return cents(a.get('amount'))
                braz = tx.get('brazilianAmount',{}).get('amount')
                if braz:
                    return cents(braz)
                return None
            a1 = amt_for(ct)
            a2 = amt_for(bt)
            t1 = ct.get('creditDebitType')
            t2 = bt.get('creditDebitType')
            if a1 is not None and a2 is not None and a1 == a2 and t1 == t2:
                overlap_stats['equal'] += 1
                if t1 == 'DEBITO':
                    overlap_stats['debit_sum'] += a1
    # Measure 1 matching
    # build candidate pairs
    candidates = []
    for i, a in enumerate(acct_rows):
        for j, p in enumerate(pay_rows):
            if abs(a['amt'] - p['amt']) <= 1 and abs((a['day'] - p['day']).days) <= 7:
                candidates.append((abs(a['amt'] - p['amt']), abs((a['day'] - p['day']).days), a['idx'], p['idx'], i, j))
    candidates.sort(key=lambda x: (x[0], x[1], x[2], x[3]))
    used_a = set()
    used_p = set()
    matched = 0
    matched_sum = 0
    for _,_,aidx,pidx, i, j in candidates:
        if i in used_a or j in used_p: continue
        used_a.add(i); used_p.add(j)
        matched += 1
        matched_sum += acct_rows[i]['amt']
    N_acc = sum(a['amt'] for a in acct_rows)
    N_card = sum(card_tx_for_Ncard)
    denom = N_acc + N_card
    pct = (matched_sum / denom * 100) if denom else 0
    return {
        'payment_entries': len(pay_rows),
        'matched': matched,
        'matched_sum': matched_sum,
        'N_acc': N_acc,
        'N_card': N_card,
        'pct': pct,
        'overlap': overlap_stats
    }

def fmt_brl(centsv):
    return f"{centsv/100:.2f}"

def main():
    if len(sys.argv) != 2:
        print("Usage: script.py <export_root>")
        sys.exit(1)
    root = sys.argv[1]
    users = [('openfinance-1','U1'),('openfinance-2','U2'),('openfinance-3','U3')]
    for dirname,label in users:
        path = os.path.join(root, dirname)
        res = collect_user(root, dirname)
        print(label)
        print(f"payment_entries: {res['payment_entries']} matched: {res['matched']} matched_sum: {fmt_brl(res['matched_sum'])} N_acc: {fmt_brl(res['N_acc'])} N_card: {fmt_brl(res['N_card'])} pct: {res['pct']:.2f}%")
        ov = res['overlap']
        print(f"overlap_joined: {ov['joined']} equal: {ov['equal']} debit_sum: {fmt_brl(ov['debit_sum'])}")
if __name__ == '__main__':
    main()
