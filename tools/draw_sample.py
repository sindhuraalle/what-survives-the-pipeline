"""Draw a blinded 20% stratified random sample for the second screener.
Frame: every record with a first-pass decision (the 71 memory/relay bridge candidates, not yet screened, and the 2
duplicates are left out). Strata: source (arXiv / Semantic Scholar / snowball). Seed fixed for reproducibility.
Usage: python -I draw_sample.py <screening_dir>
Writes <dir>/second_screen_blind{SUF}.csv (no first-pass decisions) and <dir>/second_screen_key{SUF}.csv (first-pass decisions)."""
import csv, random, sys

SEED, FRAC = int(sys.argv[2]) if len(sys.argv) > 2 else 20261214, 0.20
SUF = sys.argv[3] if len(sys.argv) > 3 else ''

def main(d):
    A = list(csv.DictReader(open(f'{d}/screening_sheet.csv', encoding='utf-8-sig')))
    B = list(csv.DictReader(open(f'{d}/other_db_hits.csv', encoding='utf-8-sig')))
    C = list(csv.DictReader(open(f'{d}/snowball_hits.csv', encoding='utf-8-sig')))
    ta = 'ta_decision (include/exclude/maybe)'; tr = [c for c in A[0] if c.startswith('transformation')][0]
    frame = {'arxiv': [], 's2': [], 'snowball': []}
    for i, r in enumerate(A):
        if r['title_code'] in ('BM', 'BR'): continue
        frame['arxiv'].append(dict(rid=f'A{i}', title=r['title'], abstract=r['abstract'], first=r[ta], first_row=r[tr]))
    for i, r in enumerate(B):
        if r['ta_decision'] == 'duplicate': continue
        frame['s2'].append(dict(rid=f'S{i}', title=r['title'], abstract=r['abstract'], first=r['ta_decision'], first_row=r['transformation']))
    for i, r in enumerate(C):
        if r['ta_decision'] == 'duplicate': continue
        frame['snowball'].append(dict(rid=f'B{i}', title=r['title'], abstract='', first=r['ta_decision'], first_row=r['transformation']))
    rng = random.Random(SEED); sample = []
    for src, recs in frame.items():
        k = round(FRAC * len(recs)); pick = rng.sample(recs, k)
        for p in pick: p['source'] = src
        sample += pick; print(src, len(recs), '->', k)
    rng.shuffle(sample)
    with open(f'{d}/second_screen_blind{SUF}.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=['rid', 'title', 'abstract', 'decision', 'row', 'reason'], extrasaction='ignore')
        w.writeheader(); [w.writerow({**p, 'decision': '', 'row': '', 'reason': ''}) for p in sample]
    with open(f'{d}/second_screen_key{SUF}.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=['rid', 'source', 'first', 'first_row', 'title'], extrasaction='ignore')
        w.writeheader(); w.writerows(sample)
    print('sample size:', len(sample))

if __name__ == '__main__':
    main(sys.argv[1])

