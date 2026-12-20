"""Combine the audit's new screening decisions (v2 re-check of title-only exclusions + snowball round 2).
Checks that every record in each batch file has exactly one decision. Moves memory papers to the bridge row.
Usage: python -I consolidate_audit.py <screening_dir>  -> <dir>/audit_additions.csv"""
import csv, glob, re, sys
from collections import Counter

sys.stdout.reconfigure(encoding='utf-8')

def blocks(fn):
    out = {}
    for b in open(fn, encoding='utf-8').read().split('### ')[1:]:
        k, rest = b.split('\n', 1)
        t = re.search(r'TITLE: (.*)', rest).group(1); ab = re.search(r'ABSTRACT: (.*)', rest, re.S).group(1).strip()
        out[k.strip()] = (t, not ab.startswith('[no abstract'))
    return out

def main(d):
    rc = f'{d}/recheck'; rows, problems = [], []
    for kind, bpat, opat in (('recheck', 'v2_batch_*.txt', 'v2_out_{}.csv'), ('snowball2', 'sb2_batch_*.txt', 'sb2_out_{}.csv')):
        for bf in sorted(glob.glob(f'{rc}/{bpat}')):
            n = re.search(r'_(\d+)\.txt$', bf).group(1); recs = blocks(bf)
            of = f"{rc}/{opat.format(n)}"
            out = [r for r in csv.DictReader(open(of, encoding='utf-8-sig'))]
            ids = Counter(r['rid'].strip() for r in out)
            miss = [k for k in recs if k not in ids]; extra = [k for k in ids if k not in recs]; dup = [k for k, c in ids.items() if c > 1]
            if miss or extra or dup: problems.append((of[-16:], 'missing', miss, 'extra', extra, 'dup', dup))
            for r in out:
                rid = r['rid'].strip()
                if rid not in recs: continue
                dec, row = r['decision'].strip().lower(), r['row'].strip().lower()
                t, has_ab = recs[rid]
                if dec in ('include', 'maybe') and re.search(r'(?i)memor', t + ' ' + r['reason']) and row != 'bridge':
                    row = 'bridge'
                if row == 'summarisation': row = 'summarisation/rewriting'
                rows.append([kind, rid, dec, row if dec in ('include', 'maybe') else '', 'abstract' if has_ab else 'title only', r['reason'].strip(), t])
    with open(f'{d}/audit_additions.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['source', 'rid', 'decision', 'row', 'basis', 'reason', 'title']); w.writerows(rows)
    print('completeness problems:', problems or 'none')
    for kind in ('recheck', 'snowball2'):
        R = [r for r in rows if r[0] == kind]
        print(kind, len(R), dict(Counter(r[2] for r in R)))
        print('  include by row', dict(Counter(r[3] for r in R if r[2] == 'include')), '| maybe by row', dict(Counter(r[3] for r in R if r[2] == 'maybe')))

if __name__ == '__main__':
    main(sys.argv[1])
