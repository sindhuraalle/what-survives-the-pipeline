"""List the snowball-2 records that the title keyword / year filter set aside (never screened), with ids U0..Un.
Writes screening/snowball2_unscreened.csv and a compact title list for reading.
Usage: python -I snowball2_unscreened.py <survey_dir>"""
import csv, os, sys
sys.stdout.reconfigure(encoding='utf-8')
B = sys.argv[1]
S = os.path.join(B, 'screening')
allr = list(csv.DictReader(open(os.path.join(S, 'snowball2_all.csv'), encoding='utf-8-sig')))
cand = list(csv.DictReader(open(os.path.join(S, 'snowball2_candidates.csv'), encoding='utf-8-sig')))
key = lambda r: (r['title'].strip().lower(), r['arxiv_id'], r['doi'])
seen = {key(r) for r in cand}
rest = [r for r in allr if key(r) not in seen]
print('all', len(allr), '| screened candidates', len(cand), '| set aside', len(rest))
print('  of which keyword pass but year < 2022:', sum(r['kw_pass'] == 'True' for r in rest))
with open(os.path.join(S, 'snowball2_unscreened.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['uid', 'title', 'year', 'venue', 'arxiv_id', 'doi', 'n_links', 'via', 'kw_pass'])
    for i, r in enumerate(rest):
        w.writerow([f'U{i}', r['title'], r['year'], r['venue'], r['arxiv_id'], r['doi'], r['n_links'], r['via'], r['kw_pass']])
with open(sys.argv[2], 'w', encoding='utf-8') as f:
    for i, r in enumerate(rest):
        f.write(f"U{i}|{r['year']}|{r['title'][:150]}\n")
