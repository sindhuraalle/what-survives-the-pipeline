"""Keyword flags to PRIORITISE title/abstract screening. These are not screening decisions.
Usage: python -I flag_candidates.py <screening_sheet.csv>
Adds columns flag_<row> (1/0) and flag_any to the sheet in place, and prints counts."""
import csv, re, sys

ATTACK = r'(inject|poison|adversar|attack|malicious|backdoor|jailbreak|manipulat)'
ROWS = {
 'parsing':       r'(\bhtml\b|\bpdf\b|pars(e|er|ing)|\bocr\b|hidden text|invisible|accessibility tree|markdown|document conver)',
 'chunking':      r'(chunk|segment(ation|ing) of (the )?document|text splitting)',
 'selection':     r'(rerank|re-rank|relevance (judg|filter|scor)|retrieval threshold|passage (selection|filtering)|context filtering)',
 'compression':   r'(compress|pruning the context|context pruning|token pruning|llmlingua|recomp\b|provence)',
 'summarisation': r'(summari[sz])',
 'memory-write':  r'(memory (write|writ|consolidat|update|insertion|injection|poisoning)|long-term memory|persistent memory|memory store)',
 'relay':         r'(multi-agent|agent-to-agent|inter-agent|\brelay|hand-?off|orchestrator|sub-?agent)',
}

def main(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    cols = list(rows[0])
    counts = {k: 0 for k in ROWS}; any_n = 0
    for r in rows:
        text = (r['title'] + ' ' + r['abstract']).lower()
        hostile = bool(re.search(ATTACK, text))
        hit = False
        for k, pat in ROWS.items():
            v = int(hostile and bool(re.search(pat, text)))
            r['flag_' + k] = v; counts[k] += v; hit |= bool(v)
        r['flag_any'] = int(hit); any_n += hit
    for k in ROWS:
        if 'flag_' + k not in cols: cols.append('flag_' + k)
    if 'flag_any' not in cols: cols.append('flag_any')
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
    print('records:', len(rows)); print('flagged (any row):', any_n)
    for k, v in counts.items(): print(f'  {k}: {v}')

if __name__ == '__main__':
    main(sys.argv[1])
