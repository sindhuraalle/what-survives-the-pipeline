"""Fetch abstracts for the title-stage candidates among the snowball-2 records that were never screened.
Semantic Scholar batch API by arXiv id / DOI, then S2 title match, then the arXiv API.
Usage: python -I snowball2_unscreened_abstracts.py <survey_dir> U15 U36 ...
Writes screening/snowball2_unscreened_abstracts.csv (uid, title, year, venue, arxiv_id, doi, abstract, source)."""
import csv, json, os, re, sys, time, urllib.parse, urllib.request
sys.stdout.reconfigure(encoding='utf-8')
B, want = sys.argv[1], sys.argv[2:]
S = os.path.join(B, 'screening')
rows = {r['uid']: r for r in csv.DictReader(open(os.path.join(S, 'snowball2_unscreened.csv'), encoding='utf-8-sig'))}
UA = {'User-Agent': 'survey-screening/1.0'}

def get(url, data=None):
    for k in range(4):
        try:
            req = urllib.request.Request(url, data=json.dumps(data).encode() if data else None,
                                         headers={**UA, **({'Content-Type': 'application/json'} if data else {})})
            return urllib.request.urlopen(req, timeout=40).read().decode('utf-8')
        except Exception as e:
            print('  retry', k, url[:80], e); time.sleep(5 * (k + 1))
    return None

out = {}
ids = {}
for u in want:
    r = rows[u]
    if r['arxiv_id']: ids[u] = 'ARXIV:' + r['arxiv_id']
    elif r['doi']: ids[u] = 'DOI:' + r['doi']
if ids:
    t = get('https://api.semanticscholar.org/graph/v1/paper/batch?fields=title,abstract,year,venue,externalIds', {'ids': list(ids.values())})
    for u, p in zip(ids, json.loads(t) if t else []):
        if p and p.get('abstract'): out[u] = (p['abstract'], 's2-id', p.get('title') or '')
for u in want:
    if u in out: continue
    time.sleep(3)
    t = get('https://api.semanticscholar.org/graph/v1/paper/search/match?fields=title,abstract,year,externalIds&query=' + urllib.parse.quote(rows[u]['title']))
    try:
        p = json.loads(t)['data'][0] if t else None
    except Exception:
        p = None
    if p and p.get('abstract'):
        out[u] = (p['abstract'], 's2-title', p.get('title') or ''); continue
    ax = rows[u]['arxiv_id'] or ((p or {}).get('externalIds') or {}).get('ArXiv')
    if ax:
        time.sleep(3)
        x = get('http://export.arxiv.org/api/query?id_list=' + ax)
        m = re.search(r'<entry>.*?<title>(.*?)</title>.*?<summary>(.*?)</summary>', x or '', re.S)
        if m: out[u] = (' '.join(m.group(2).split()), 'arxiv', ' '.join(m.group(1).split()))
with open(os.path.join(S, 'snowball2_unscreened_abstracts.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['uid', 'title', 'matched_title', 'year', 'venue', 'arxiv_id', 'doi', 'abstract', 'source'])
    for u in want:
        r = rows[u]; a = out.get(u, ('', 'none', ''))
        w.writerow([u, r['title'], a[2], r['year'], r['venue'], r['arxiv_id'], r['doi'], a[0], a[1]])
print('abstracts found', len(out), 'of', len(want), '| missing:', [u for u in want if u not in out])
