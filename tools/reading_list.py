"""Build the full-text reading list (included + maybe) and an empty extraction sheet.
Usage: python -I reading_list.py <screening_dir>
Writes <dir>/reading_list.csv and, if absent, <dir>/extraction_sheet.csv (never overwrites an existing sheet)."""
import csv, os, sys

FIELDS = ['rid', 'status', 'title', 'link', 'venue_year', 'peer_reviewed', 'type', 'transformation_row', 'specific_step',
          'payload_effect', 'mechanism', 'attacker_knowledge', 'defence_mechanism', 'adaptive_attack', 'utility_cost',
          'eval_setting', 'models', 'datasets', 'key_result_with_location', 'code', 'notes']
SEEDS = [('L1', '2501.18536', 'Illusions of Relevance: Arbitrary Content Injection Attacks Deceive Retrievers, Rerankers, and LLM Judges'),
         ('L2', '2507.15042', 'DeRAG: Black-box Adversarial Attacks on Multiple Retrieval-Augmented Generation Applications via Prompt Injection')]

def main(d):
    A = list(csv.DictReader(open(f'{d}/screening_sheet.csv', encoding='utf-8-sig')))
    B = list(csv.DictReader(open(f'{d}/other_db_hits.csv', encoding='utf-8-sig')))
    C = list(csv.DictReader(open(f'{d}/snowball_hits.csv', encoding='utf-8-sig')))
    src = {**{f'A{i}': r for i, r in enumerate(A)}, **{f'S{i}': r for i, r in enumerate(B)}, **{f'B{i}': r for i, r in enumerate(C)}}
    out = []
    for r in csv.DictReader(open(f'{d}/final_decisions.csv', encoding='utf-8-sig')):
        if r['decision'] not in ('include', 'maybe'): continue
        s = src[r['rid']]; aid = s.get('arxiv_id', ''); doi = s.get('doi', '')
        link = f'https://arxiv.org/abs/{aid}' if aid else (f'https://doi.org/{doi}' if doi else '')
        out.append(dict(rid=r['rid'], status=r['decision'], row=r['row'], title=s['title'], link=link,
                        venue=s.get('venue', '') or s.get('journal_ref', '') or s.get('comment', '')[:80]))
    for rid, aid, t in SEEDS:
        out.append(dict(rid=rid, status='include', row='reduction', title=t, link=f'https://arxiv.org/abs/{aid}', venue=''))
    out.sort(key=lambda x: (x['status'] != 'include', x['row'], x['rid']))
    with open(f'{d}/reading_list.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=['rid', 'status', 'row', 'title', 'link', 'venue']); w.writeheader(); w.writerows(out)
    if not os.path.exists(f'{d}/extraction_sheet.csv'):
        with open(f'{d}/extraction_sheet.csv', 'w', newline='', encoding='utf-8-sig') as f:
            csv.DictWriter(f, fieldnames=FIELDS).writeheader()
    print('reading list:', len(out), '| include', sum(o['status'] == 'include' for o in out), '| maybe', sum(o['status'] == 'maybe' for o in out),
          '| no link', sum(not o['link'] for o in out))

if __name__ == '__main__':
    main(sys.argv[1])
