"""Find duplicate papers that title matching misses: arXiv preprints whose published version (DOI) is also on the list,
and pairs flagged by word overlap. Also records each arXiv paper's published venue, if Semantic Scholar knows one.
Usage: python -I find_duplicates.py <screening_dir>  -> <dir>/duplicates_check.csv, <dir>/venue_lookup.csv"""
import csv, json, re, subprocess, sys

sys.stdout.reconfigure(encoding='utf-8')
STOP = set('a an the of for in on to and with via against from by llm llms large language models model prompt injection attacks attack'.split())
words = lambda t: {w for w in re.findall(r'[a-z0-9]+', t.lower()) if w not in STOP and len(w) > 2}

def main(d):
    rl = list(csv.DictReader(open(f'{d}/reading_list.csv', encoding='utf-8-sig')))
    ids = {r['rid']: re.search(r'arxiv\.org/abs/(\S+)', r['link']).group(1) for r in rl if 'arxiv.org' in r['link']}
    body = json.dumps({'ids': [f'ARXIV:{a}' for a in ids.values()]})
    out = subprocess.run(['curl.exe', '-s', '-X', 'POST', '-H', 'Content-Type: application/json', '--data-binary', '@-',
                          'https://api.semanticscholar.org/graph/v1/paper/batch?fields=title,venue,year,externalIds,publicationTypes'],
                         input=body, capture_output=True, text=True, encoding='utf-8', timeout=120).stdout
    res = json.loads(out)
    if not isinstance(res, list): print('S2 error:', out[:300]); return
    dois = {r['link'][16:].lower(): r['rid'] for r in rl if r['link'].startswith('https://doi.org/')}
    venue_rows, dup = [], []
    for (rid, aid), p in zip(ids.items(), res):
        if not p: venue_rows.append([rid, aid, '', '', '', 'not in S2']); continue
        doi = ((p.get('externalIds') or {}).get('DOI') or '').lower()
        venue_rows.append([rid, aid, p.get('venue', ''), p.get('year', ''), doi if not doi.startswith('10.48550') else '', ''])
        if doi in dois: dup.append([rid, dois[doi], 'arXiv version and published DOI both on list', p.get('title', '')[:80]])
    rows = list(rl)
    for i in range(len(rows)):
        for j in range(i + 1, len(rows)):
            a, b = words(rows[i]['title']), words(rows[j]['title'])
            if a and b and len(a & b) / min(len(a), len(b)) >= 0.6 and len(a & b) >= 3:
                dup.append([rows[i]['rid'], rows[j]['rid'], f'title word overlap {len(a & b)}', f"{rows[i]['title'][:55]} || {rows[j]['title'][:55]}"])
    with open(f'{d}/duplicates_check.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['rid_a', 'rid_b', 'reason', 'titles']); w.writerows(dup)
    with open(f'{d}/venue_lookup.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['rid', 'arxiv', 's2_venue', 'year', 'published_doi', 'note']); w.writerows(venue_rows)
    print('candidate duplicate pairs:', len(dup)); [print(' ', x) for x in dup]
    print('arXiv papers with a published venue in S2:', sum(1 for v in venue_rows if v[2] and v[2].lower() not in ('arxiv.org', 'arxiv')))

if __name__ == '__main__':
    main(sys.argv[1])
