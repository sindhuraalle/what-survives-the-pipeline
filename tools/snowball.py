"""One round of backward (references) and forward (citations) snowballing via the Semantic Scholar Graph API.
Usage: python -I snowball.py <screening_dir>
Writes <dir>/snowball_hits.csv: papers not already in screening_sheet.csv or other_db_hits.csv, with the seeds that
led to them and keyword row flags (title only; S2 returns no abstract on these endpoints)."""
import csv, json, re, subprocess, sys, time

SEEDS = ['2605.28017', '2606.11265', '2611.41116', '2606.21732', '2510.22963', '2509.05831', '2607.19396',
         '2508.17884', '2601.10923', '2408.05025', '2506.12707', '2501.18536', '2507.15042']
ATTACK = r'(inject|poison|adversar|attack|malicious|backdoor|jailbreak|manipulat|hidden|invisible|steer|hijack)'
ROW = {'parsing': r'(html|pdf|pars|ocr|hidden|invisible|unicode|web ?page|document|resume|manuscript|review|markdown|render)',
       'reduction': r'(rerank|re-rank|chunk|compress|prun|retriev|rank|relevance|index)',
       'summarisation/rewriting': r'(summar|paraphras|rewrit|translat|compaction)'}
norm = lambda t: re.sub(r'[^a-z0-9]', '', (t or '').lower())

def get(url):
    for attempt in range(6):
        p = subprocess.run(['curl.exe', '-s', '-L', '--max-time', '90', '-A', 'survey-search-script/1.0', url], capture_output=True)
        if p.returncode == 0:
            try:
                j = json.loads(p.stdout)
                if 'data' in j: return j
            except json.JSONDecodeError:
                pass
        time.sleep(10 * (attempt + 1))
    print('  FAILED', url); return {'data': []}

def main(d):
    known_ids, known_titles = set(), set()
    for fn in ('screening_sheet.csv', 'other_db_hits.csv'):
        for r in csv.DictReader(open(f'{d}/{fn}', encoding='utf-8-sig')):
            if r.get('arxiv_id'): known_ids.add(r['arxiv_id'])
            known_titles.add(norm(r['title']))
    known_ids.update(SEEDS)
    hits = {}
    for s in SEEDS:
        for direction, key in (('references', 'citedPaper'), ('citations', 'citingPaper')):
            j = get(f'https://api.semanticscholar.org/graph/v1/paper/arXiv:{s}/{direction}?fields=title,year,venue,externalIds&limit=1000')
            time.sleep(3)
            n = 0
            for item in j.get('data', []):
                p = item.get(key) or {}; t = p.get('title') or ''
                if not t: continue
                n += 1
                ext = p.get('externalIds') or {}
                if ext.get('ArXiv') in known_ids or norm(t) in known_titles: continue
                k = ext.get('ArXiv') or ext.get('DOI') or norm(t)
                h = hits.setdefault(k, dict(title=t, year=p.get('year') or '', venue=p.get('venue') or '', arxiv_id=ext.get('ArXiv') or '',
                                             doi=ext.get('DOI') or '', via=''))
                h['via'] = ';'.join(filter(None, [h['via'], f'{direction[:3]}:{s}']))
            print(s, direction, n)
    for h in hits.values():
        t = h['title'].lower()
        h['row_flags'] = ';'.join(k for k, p in ROW.items() if re.search(p, t)) if re.search(ATTACK, t) else ''
    cols = ['title', 'year', 'venue', 'arxiv_id', 'doi', 'via', 'row_flags', 'ta_decision', 'ta_reason', 'transformation', 'type', 'screener']
    with open(f'{d}/snowball_hits.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction='ignore'); w.writeheader()
        for h in sorted(hits.values(), key=lambda h: (h['row_flags'] == '', -len(h['via'].split(';')))): w.writerow(h)
    print('new papers:', len(hits), '| flagged:', sum(1 for h in hits.values() if h['row_flags']))

if __name__ == '__main__':
    main(sys.argv[1])
