"""Title pass (first screener: Claude; every decision must be checked by a human screener).
Codes: C = core candidate (go to abstract pass), BM = bridge: memory write, BR = bridge: agent relay,
S = existing survey/SoK (Table 1, not in the corpus), E = exclude at title.
Indices refer to rows of screening_sheet.csv in its current order (sorted by date, newest first)."""
import csv, sys

C = [2,7,9,10,11,12,17,18,29,30,37,42,54,73,79,94,106,110,115,128,135,136,139,141,142,145,150,151,152,161,172,174,
     178,181,191,194,195,197,208,216,218,224,226,230,235,245,249,250,251,259,260,261,262,263,266,267,272,276,278,282,
     285,287,293,307,311,314,316,126,
     123, 300]  # 300 = 2503.15772 (hidden font injection in PDFs, found in the agreement check); 123 = 2606.21732 (Safe to Check, Unsafe to Use): missed in the first title pass, caught while checking against the Week 2 leads
BM = [16,21,28,31,36,43,44,49,51,59,67,70,71,72,74,82,85,87,92,93,98,100,109,113,117,121,122,125,137,140,148,149,153,
      155,156,157,160,163,171,173,184,189,190,199,213,227,238,247,269,299,303]
BR = [13,22,26,40,48,52,60,63,95,96,101,138,166,177,215,271,274,280,301,310]
S = [4,23,27,35,41,80,89,97,103,108,111,143,182,196,198,206,209,223,229,239,241,283,291,305,320]
REASON = {'E': 'title: not about how a content-transformation step (parsing, chunking, selection, compression, summarisation, memory write, relay) affects injected or poisoned content',
          'S': 'title: existing survey/SoK; goes to Table 1, not the corpus',
          'C': '', 'BM': '', 'BR': ''}

def main(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    cols = list(rows[0])
    for c in ['title_code']:
        if c not in cols: cols.insert(cols.index('ta_decision (include/exclude/maybe)'), c)
    code = {}
    for lst, k in ((C, 'C'), (BM, 'BM'), (BR, 'BR'), (S, 'S')):
        for i in lst:
            assert i not in code, f'duplicate index {i}'; code[i] = k
    for i, r in enumerate(rows):
        k = code.get(i, 'E'); r['title_code'] = k
        if k in ('E', 'S'):
            r['ta_decision (include/exclude/maybe)'] = 'exclude'; r['ta_reason'] = REASON[k]
        r['screener'] = 'Claude first pass (to be checked)'
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
    from collections import Counter
    print(Counter(r['title_code'] for r in rows))

if __name__ == '__main__':
    main(sys.argv[1])
