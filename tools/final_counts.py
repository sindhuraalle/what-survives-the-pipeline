"""Apply the author's decisions on the round-2 disagreements, then count the corpus.
Reads author_decision from second_screen_disagreements_r2.csv (the author's final calls; this script never writes it).
Usage: python -I final_counts.py <screening_dir>"""
import csv, sys
from collections import Counter

R = 'reduction'

def main(d):
    A = list(csv.DictReader(open(f'{d}/screening_sheet.csv', encoding='utf-8-sig')))
    Bs = list(csv.DictReader(open(f'{d}/other_db_hits.csv', encoding='utf-8-sig')))
    C = list(csv.DictReader(open(f'{d}/snowball_hits.csv', encoding='utf-8-sig')))
    ta = 'ta_decision (include/exclude/maybe)'; tr = [c for c in A[0] if c.startswith('transformation')][0]
    recs = {}
    for i, r in enumerate(A): recs[f'A{i}'] = [r[ta], r[tr]]
    for i, r in enumerate(Bs): recs[f'S{i}'] = [r['ta_decision'], r['transformation']]
    for i, r in enumerate(C): recs[f'B{i}'] = [r['ta_decision'], r['transformation']]
    changed = []
    for r in csv.DictReader(open(f'{d}/second_screen_disagreements_r2.csv', encoding='utf-8-sig')):
        dec = r['author_decision'].split()[0].lower() if r['author_decision'].strip() else ''
        assert dec in ('include', 'exclude', 'maybe', 'background'), f"{r['rid']}: no author decision"
        row = (r['second_row'] or r['first_row']) if dec in ('include', 'maybe') else ''
        if recs[r['rid']] != [dec, row]: changed.append((r['rid'], recs[r['rid']][0], dec))
        recs[r['rid']] = [dec, row]
    inc = Counter(row for dec, row in recs.values() if dec == 'include'); inc[R] += 2  # seeds 2501.18536, 2507.15042
    may = Counter(row for dec, row in recs.values() if dec == 'maybe')
    print('author decisions changed', len(changed), 'records')
    print('INCLUDED', dict(inc), 'total', sum(inc.values()))
    print('MAYBE', dict(may), 'total', sum(may.values()))
    print('background', sum(1 for dec, _ in recs.values() if dec == 'background'))
    with open(f'{d}/final_decisions.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['rid', 'decision', 'row'])
        for rid, (dec, row) in recs.items(): w.writerow([rid, dec, row])

if __name__ == '__main__':
    main(sys.argv[1])

