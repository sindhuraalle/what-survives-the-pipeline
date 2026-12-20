"""Reading list for the audit additions (include + maybe in audit_additions.csv), same columns as reading_list.csv.
Usage: python -I reading_list_add.py <screening_dir>  -> <dir>/reading_list_add.csv"""
import csv, os, sys

sys.stdout.reconfigure(encoding='utf-8')

def main(d):
    A = list(csv.DictReader(open(f'{d}/screening_sheet.csv', encoding='utf-8-sig')))
    S = list(csv.DictReader(open(f'{d}/other_db_hits.csv', encoding='utf-8-sig')))
    B = list(csv.DictReader(open(f'{d}/snowball_hits.csv', encoding='utf-8-sig')))
    N = {r['sid']: r for r in csv.DictReader(open(f'{d}/snowball2_candidates.csv', encoding='utf-8-sig'))}
    src = {**{f'A{i}': r for i, r in enumerate(A)}, **{f'S{i}': r for i, r in enumerate(S)}, **{f'B{i}': r for i, r in enumerate(B)}, **N}
    out = []
    # screener disagreements: a record either screener kept goes forward to full text as maybe
    fwd = {r['rid'] for r in csv.DictReader(open(f'{d}/recheck/sec_disagreements.csv', encoding='utf-8-sig'))
           if r['first'] in ('exclude', 'background')}
    dropped = set()  # duplicates (tools/drop_duplicates_add.py)
    if os.path.exists(f'{d}/additions_dropped.csv'):
        dropped = {r['rid'] for r in csv.DictReader(open(f'{d}/additions_dropped.csv', encoding='utf-8-sig'))}
    for r in csv.DictReader(open(f'{d}/audit_additions.csv', encoding='utf-8-sig')):
        if r['rid'] in dropped: continue
        if r['rid'] in fwd: r['decision'] = 'maybe'
        if r['decision'] not in ('include', 'maybe'): continue
        s = src[r['rid']]; aid = s.get('arxiv_id', ''); doi = s.get('doi', '')
        link = f'https://arxiv.org/abs/{aid}' if aid else (f'https://doi.org/{doi}' if doi else '')
        out.append(dict(rid=r['rid'], status=r['decision'], row=r['row'], title=s['title'], link=link,
                        venue=s.get('venue', '') or s.get('journal_ref', '')))
    with open(f'{d}/reading_list_add.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=['rid', 'status', 'row', 'title', 'link', 'venue']); w.writeheader(); w.writerows(out)
    print('additions:', len(out), '| arXiv', sum('arxiv.org' in o['link'] for o in out), '| DOI only', sum(o['link'].startswith('https://doi') for o in out),
          '| no link', sum(not o['link'] for o in out))

if __name__ == '__main__':
    main(sys.argv[1])
