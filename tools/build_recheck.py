"""Collect every record excluded on its title (or never abstract-screened) with its abstract, in batches for re-screening.
Snowball abstracts come from the Semantic Scholar batch API (arXiv id or DOI). Writes <dir>/recheck/batch_NN.txt.
Usage: python -I build_recheck.py <screening_dir>"""
import csv, json, os, subprocess, sys

sys.stdout.reconfigure(encoding='utf-8')

def s2_batch(ids):
    import time
    for attempt in range(8):
        out = subprocess.run(['curl.exe', '-s', '-X', 'POST', '-H', 'Content-Type: application/json', '--data-binary', '@-',
                              'https://api.semanticscholar.org/graph/v1/paper/batch?fields=title,abstract'],
                             input=json.dumps({'ids': ids}), capture_output=True, text=True, encoding='utf-8', timeout=180).stdout
        r = json.loads(out)
        if isinstance(r, list): return r
        print('S2 busy, retrying in', 20 * (attempt + 1), 's', flush=True); time.sleep(20 * (attempt + 1))
    raise SystemExit('S2 kept refusing: ' + out[:200])

def main(d):
    A = list(csv.DictReader(open(f'{d}/screening_sheet.csv', encoding='utf-8-sig')))
    S = list(csv.DictReader(open(f'{d}/other_db_hits.csv', encoding='utf-8-sig')))
    B = list(csv.DictReader(open(f'{d}/snowball_hits.csv', encoding='utf-8-sig')))
    ta = 'ta_decision (include/exclude/maybe)'
    recs = []
    for i, r in enumerate(A):
        if (r[ta] == 'exclude' and r['ta_reason'].startswith('title: not about')) or r[ta] == '':
            recs.append((f'A{i}', r['title'], r['abstract']))
    for i, r in enumerate(S):
        if r['ta_decision'] == 'exclude' and r['ta_reason'].startswith('title'):
            recs.append((f'S{i}', r['title'], r['abstract']))
    snow = [(i, r) for i, r in enumerate(B) if r['ta_decision'] == 'exclude']
    ids = [f"ARXIV:{r['arxiv_id']}" if r['arxiv_id'] else (f"DOI:{r['doi']}" if r['doi'] else None) for _, r in snow]
    q = [x for x in ids if x]; got = {}
    for k in range(0, len(q), 400):
        for idq, p in zip(q[k:k + 400], s2_batch(q[k:k + 400])): got[idq] = (p or {}).get('abstract') or ''
    for (i, r), idq in zip(snow, ids):
        recs.append((f'B{i}', r['title'], got.get(idq, '') if idq else ''))
    os.makedirs(f'{d}/recheck', exist_ok=True)
    n = 0
    for k in range(0, len(recs), 100):
        n += 1
        with open(f'{d}/recheck/batch_{n:02d}.txt', 'w', encoding='utf-8') as f:
            for rid, t, ab in recs[k:k + 100]:
                f.write(f"### {rid}\nTITLE: {t}\nABSTRACT: {ab.strip() or '[no abstract available]'}\n\n")
    print('records', len(recs), '| batches', n, '| without abstract', sum(1 for x in recs if not x[2].strip()))

if __name__ == '__main__':
    main(sys.argv[1])
