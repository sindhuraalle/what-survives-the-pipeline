"""Collect abstracts for reading-list papers with no extracted full text.
Uses the abstract stored in other_db_hits.csv when present, else Semantic Scholar (DOI, then title match).
Writes <dir>/abstracts/<rid>.txt and <dir>/abstracts_log.csv. Usage: python -I collect_abstracts.py <screening_dir>"""
import csv, json, os, subprocess, sys, time, urllib.parse

sys.stdout.reconfigure(encoding='utf-8')
F = 'title,abstract,venue,year,externalIds'

def get(url):
    for attempt in range(6):  # retry S2 rate limits instead of silently returning nothing
        r = subprocess.run(['curl.exe', '-s', '-A', 'survey-reader/1.0', url], capture_output=True, text=True, encoding='utf-8', timeout=60)
        try: j = json.loads(r.stdout)
        except Exception: j = {}
        if j.get('code') != '429' and 'Too Many Requests' not in j.get('message', ''): return j
        time.sleep(15 * (attempt + 1))
    return {}

def main(d, lst='reading_list', logname='abstracts_log'):
    ex = {r['rid'] for r in csv.DictReader(open(f'{d}/extraction_sheet.csv', encoding='utf-8-sig'))}
    S = list(csv.DictReader(open(f'{d}/other_db_hits.csv', encoding='utf-8-sig')))
    os.makedirs(f'{d}/abstracts', exist_ok=True); log = []
    for r in csv.DictReader(open(f'{d}/{lst}.csv', encoding='utf-8-sig')):
        if r['rid'] in ex or 'arxiv.org' in r['link'] or os.path.exists(f"{d}/fulltext/{r['rid']}.txt"): continue
        ab, src, venue, year = '', '', r['venue'], ''
        if r['rid'].startswith('S'):
            s = S[int(r['rid'][1:])]; ab, src, venue, year = s['abstract'], 'S2 bulk search (stored)', s['venue'], s['year']
        if not ab.strip():
            j = get(f"https://api.semanticscholar.org/graph/v1/paper/DOI:{r['link'][16:]}?fields={F}") if r['link'].startswith('https://doi.org/') else {}
            time.sleep(3)
            if not j.get('abstract'):
                q = urllib.parse.quote(r['title'].strip('“”" ,'))
                m = (get(f'https://api.semanticscholar.org/graph/v1/paper/search/match?query={q}&fields={F}').get('data') or [{}])[0]
                time.sleep(3)
                if m.get('abstract'): j = m
            ab, src = (j.get('abstract') or ''), 'Semantic Scholar API'
            venue, year = venue or j.get('venue', ''), j.get('year', '')
        if ab.strip():
            open(f"{d}/abstracts/{r['rid']}.txt", 'w', encoding='utf-8').write(
                f"rid: {r['rid']}\ntitle: {r['title']}\nlink: {r['link']}\nvenue: {venue}\nyear: {year}\nsource: {src}\n\nABSTRACT:\n{ab}\n")
        log.append([r['rid'], r['status'], 'ok' if ab.strip() else 'NO ABSTRACT', src, r['title'][:80]])
        print(log[-1][:3], log[-1][4][:50], flush=True)
    with open(f'{d}/{logname}.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['rid', 'status', 'result', 'source', 'title']); w.writerows(log)

if __name__ == '__main__':
    main(*sys.argv[1:])  # <dir> [list name] [log name]
