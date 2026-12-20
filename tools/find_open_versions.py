"""For DOI-only / no-link records, ask Semantic Scholar for an arXiv id or open-access PDF.
Usage: python -I find_open_versions.py <screening_dir>  -> <dir>/open_versions.csv"""
import csv, json, subprocess, sys, time, urllib.parse

sys.stdout.reconfigure(encoding='utf-8')
F = 'title,externalIds,openAccessPdf,venue,year'

def get(url):
    for attempt in range(6):  # S2 rate-limits bursts: retry with backoff instead of silently returning nothing
        r = subprocess.run(['curl.exe', '-s', '-A', 'survey-reader/1.0', url], capture_output=True, text=True, encoding='utf-8', timeout=60)
        try: j = json.loads(r.stdout)
        except Exception: j = {}
        if j.get('code') != '429' and 'Too Many Requests' not in j.get('message', ''): return j
        time.sleep(15 * (attempt + 1))
    return {}

def main(d, lst='reading_list', outname='open_versions'):
    rl = [r for r in csv.DictReader(open(f'{d}/{lst}.csv', encoding='utf-8-sig')) if 'arxiv.org' not in r['link']]
    out = []
    for r in rl:
        j = {}
        if r['link'].startswith('https://doi.org/'):
            j = get(f"https://api.semanticscholar.org/graph/v1/paper/DOI:{r['link'][16:]}?fields={F}")
        if not j.get('title'):
            q = urllib.parse.quote(r['title'].strip('“”" ,'))
            s = get(f'https://api.semanticscholar.org/graph/v1/paper/search/match?query={q}&fields={F}')
            j = (s.get('data') or [{}])[0]
        ext = j.get('externalIds') or {}; oa = (j.get('openAccessPdf') or {}).get('url', '')
        out.append([r['rid'], r['status'], r['title'][:90], r['link'], ext.get('ArXiv', ''), oa, j.get('venue', ''), j.get('year', '')])
        print(out[-1][:2], out[-1][4] or '-', (oa or '-')[:70], flush=True); time.sleep(3)
    with open(f'{d}/{outname}.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['rid', 'status', 'title', 'link', 'arxiv', 'oa_pdf', 'venue', 'year']); w.writerows(out)

if __name__ == '__main__':
    main(*sys.argv[1:])  # <dir> [list name] [output name]
