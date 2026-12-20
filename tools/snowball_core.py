"""Second snowball round: references and citations of every core-included paper (Semantic Scholar Graph API).
Keeps only records not already seen in any source sheet. A broad title keyword filter (documented, liberal) narrows the
new records before abstract screening; everything is logged.
Usage: python -I snowball_core.py <screening_dir>  -> <dir>/snowball2_all.csv, <dir>/snowball2_candidates.csv"""
import csv, json, re, subprocess, sys, time, urllib.parse

sys.stdout.reconfigure(encoding='utf-8')
norm = lambda t: re.sub(r'[^a-z0-9]', '', (t or '').lower())
KW = re.compile(r'(?i)inject|poison|prompt|retriev|\brag\b|adversar|agent|manipulat|hidden|invisible|attack|secur|robust|'
                r'compress|summar|pars|pdf|html|web|memory|jailbreak|defen[cs]|sanitiz|sanitis|rerank|rank|chunk|search|ocr|tool')

def get(url):
    for attempt in range(8):
        out = subprocess.run(['curl.exe', '-s', '-A', 'survey-reader/1.0', url], capture_output=True, text=True, encoding='utf-8', timeout=120).stdout
        try:
            j = json.loads(out)
        except Exception:
            j = {}
        if 'data' in j or 'error' in j: return j
        time.sleep(15 * (attempt + 1))
    return {}

def post_batch(ids, fields):
    for attempt in range(10):
        out = subprocess.run(['curl.exe', '-s', '-X', 'POST', '-H', 'Content-Type: application/json', '--data-binary', '@-',
                              f'https://api.semanticscholar.org/graph/v1/paper/batch?fields={fields}'],
                             input=json.dumps({'ids': ids}), capture_output=True, text=True, encoding='utf-8', timeout=300).stdout
        try:
            j = json.loads(out)
        except Exception:
            j = None
        if isinstance(j, list): return j
        print('  S2 busy, retry', attempt + 1, flush=True); time.sleep(20 * (attempt + 1))
    raise SystemExit('S2 kept refusing the batch request')

def main(d):
    A = list(csv.DictReader(open(f'{d}/screening_sheet.csv', encoding='utf-8-sig')))
    S = list(csv.DictReader(open(f'{d}/other_db_hits.csv', encoding='utf-8-sig')))
    B = list(csv.DictReader(open(f'{d}/snowball_hits.csv', encoding='utf-8-sig')))
    seen = {norm(r['title']) for r in A + S + B}
    seen_ids = {r.get('arxiv_id', '') for r in A + S + B} | {(r.get('doi') or '').lower() for r in S + B}
    seen_ids.discard('')
    rl = {r['rid']: r for r in csv.DictReader(open(f'{d}/reading_list.csv', encoding='utf-8-sig'))}
    core = [r['rid'] for r in csv.DictReader(open(f'{d}/fulltext_decisions.csv', encoding='utf-8-sig')) if r['fulltext_decision'] == 'include']
    new = {}
    pids = {}
    for rid in core:
        link = rl[rid]['link']
        m = re.search(r'arxiv\.org/abs/(\S+)', link)
        pid = f'ARXIV:{m.group(1)}' if m else (f'DOI:{link[16:]}' if link.startswith('https://doi.org/') else None)
        if pid: pids[rid] = pid
    F = ','.join(f'{e}.{f}' for e in ('references', 'citations') for f in ('title', 'year', 'externalIds', 'venue'))
    items = list(pids.items())
    for k in range(0, len(items), 20):  # batch endpoint: one request per 20 papers
        chunk = items[k:k + 20]
        res = post_batch([p for _, p in chunk], F)
        for (rid, _), p in zip(chunk, res):
            for edge in ('references', 'citations'):
                for q in (p or {}).get(edge) or []:
                    t = q.get('title') or ''
                    ext = q.get('externalIds') or {}; aid, doi = ext.get('ArXiv', ''), (ext.get('DOI') or '').lower()
                    if not t or norm(t) in seen or aid in seen_ids or doi in seen_ids: continue
                    rec = new.setdefault(norm(t), dict(title=t, year=q.get('year') or '', venue=q.get('venue') or '', arxiv_id=aid, doi=doi, via=set()))
                    rec['via'].add(f'{rid}:{edge[:3]}')
        print(min(k + 20, len(items)), '/', len(items), 'papers | new so far', len(new), flush=True)
        time.sleep(5)
    print('core papers without an id (not snowballed):', [r for r in core if r not in pids])
    rows = sorted(new.values(), key=lambda r: -len(r['via']))
    with open(f'{d}/snowball2_all.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['title', 'year', 'venue', 'arxiv_id', 'doi', 'n_links', 'via', 'kw_pass'])
        for r in rows: w.writerow([r['title'], r['year'], r['venue'], r['arxiv_id'], r['doi'], len(r['via']), ' '.join(sorted(r['via'])), bool(KW.search(r['title']))])
    cand = [r for r in rows if KW.search(r['title']) and (not r['year'] or int(r['year']) >= 2022)]
    with open(f'{d}/snowball2_candidates.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['sid', 'title', 'year', 'venue', 'arxiv_id', 'doi', 'n_links', 'via'])
        for i, r in enumerate(cand): w.writerow([f'N{i}', r['title'], r['year'], r['venue'], r['arxiv_id'], r['doi'], len(r['via']), ' '.join(sorted(r['via']))])
    print('new records', len(rows), '| keyword + year>=2022 candidates', len(cand))

if __name__ == '__main__':
    main(sys.argv[1])
