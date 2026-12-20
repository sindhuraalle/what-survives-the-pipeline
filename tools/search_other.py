"""Semantic Scholar (bulk search, title+abstract) and DBLP (title search) for the three core rows.
Usage: python -I search_other.py <screening_dir>
Reads  <dir>/screening_sheet.csv (arXiv results) to mark which hits are new.
Writes <dir>/other_db_log.csv and <dir>/other_db_hits.csv (only hits NOT already in the arXiv sheet)."""
import csv, json, re, subprocess, sys, time, urllib.parse
from datetime import datetime, timezone

S2 = {  # Semantic Scholar bulk-search syntax: + AND, | OR, "phrase", ( )
 'S2-parsing':   '"prompt injection" + (HTML | PDF | parsing | parser | OCR | "hidden text" | invisible | Unicode)',
 'S2-reduction': '("prompt injection" | poisoning) + (rerank | reranker | reranking | chunking | "context compression" | "prompt compression" | "context pruning") + (RAG | "retrieval-augmented" | LLM | agent)',
 'S2-summarisation': '("prompt injection" | "indirect injection" | poisoning) + (summarization | summarisation | summarizer | paraphrasing | rewriting) + (LLM | "language model")',
}
DBLP_ENABLED = False  # 14 Dec 2026: dblp.org serves a bot-check page to scripts; not bypassed. Search DBLP by hand in a browser instead.
DBLP = {  # DBLP title search (all words must appear in the title; prefix match); filtered locally by ROW regexes
 'DBLP-prompt-injection': 'prompt injection',
 'DBLP-rag-poisoning':    'poisoning retrieval',
 'DBLP-rag-poisoning2':   'poisoning RAG',
}
ROW = {'parsing': r'(html|pdf|pars|ocr|hidden|invisible|unicode|web page|webpage|document|resume|manuscript|review)',
       'reduction': r'(rerank|re-rank|chunk|compress|prun|retriev|rank)',
       'summarisation/rewriting': r'(summar|paraphras|rewrit|translat)'}

def get(url):
    for attempt in range(5):
        p = subprocess.run(['curl.exe', '-s', '-L', '--max-time', '90', '-A', 'survey-search-script/1.0', url], capture_output=True)
        if p.returncode == 0:
            try:
                j = json.loads(p.stdout)
                if not (isinstance(j, dict) and j.get('code') == '429' or 'Too Many Requests' in p.stdout.decode('utf-8', 'ignore')[:200]):
                    return j
            except json.JSONDecodeError:
                pass
        print('  retry', attempt + 1); time.sleep(15 * (attempt + 1))
    raise RuntimeError('failed: ' + url)

norm = lambda t: re.sub(r'[^a-z0-9]', '', (t or '').lower())

def main(d):
    have = list(csv.DictReader(open(f'{d}/screening_sheet.csv', encoding='utf-8-sig')))
    have_ids = {r['arxiv_id'] for r in have}; have_titles = {norm(r['title']) for r in have}
    log, hits = [], {}
    now = lambda: datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')
    for qid, q in S2.items():
        url = 'https://api.semanticscholar.org/graph/v1/paper/search/bulk?' + urllib.parse.urlencode(
            dict(query=q, fields='title,year,venue,externalIds,publicationTypes,abstract'))
        total, n, token = None, 0, None
        while True:
            j = get(url + (f'&token={token}' if token else '')); time.sleep(3)
            total = j.get('total', total); data = j.get('data') or []
            for p in data:
                n += 1
                ext = p.get('externalIds') or {}
                key = ext.get('ArXiv') or ext.get('DOI') or norm(p.get('title'))
                if ext.get('ArXiv') in have_ids or norm(p.get('title')) in have_titles: continue
                h = hits.setdefault(key, dict(source='', title=p.get('title') or '', year=p.get('year') or '', venue=p.get('venue') or '',
                        arxiv_id=ext.get('ArXiv') or '', doi=ext.get('DOI') or '', abstract=' '.join((p.get('abstract') or '').split())))
                h['source'] = ';'.join(filter(None, [h['source'], qid]))
            token = j.get('token')
            if not token or not data: break
        log.append(dict(query_id=qid, query=q, total=total, retrieved=n, run_utc=now())); print(qid, total, n)
    for qid, q in (DBLP.items() if DBLP_ENABLED else []):
        n, f, total = 0, 0, None
        while True:
            url = 'https://dblp.org/search/publ/api?' + urllib.parse.urlencode(dict(q=q, format='json', h=1000, f=f))
            j = get(url); time.sleep(3)
            res = j['result']['hits']; total = int(res.get('@total', 0)); items = res.get('hit', [])
            for it in items:
                info = it['info']; n += 1
                t = re.sub(r'\.$', '', info.get('title', ''))
                if norm(t) in have_titles: continue
                ee = info.get('ee', ''); ee = ee if isinstance(ee, str) else ';'.join(ee)
                m = re.search(r'arxiv\.org/abs/(\d{4}\.\d{4,5})', ee)
                if m and m.group(1) in have_ids: continue
                key = (m.group(1) if m else '') or info.get('doi') or norm(t)
                h = hits.setdefault(key, dict(source='', title=t, year=info.get('year', ''), venue=info.get('venue', '') if isinstance(info.get('venue', ''), str) else ';'.join(info['venue']),
                        arxiv_id=m.group(1) if m else '', doi=info.get('doi', ''), abstract=''))
                h['source'] = ';'.join(filter(None, [h['source'], qid]))
            f += 1000
            if f >= total or not items: break
        log.append(dict(query_id=qid, query=q, total=total, retrieved=n, run_utc=now())); print(qid, total, n)
    for h in hits.values():
        text = (h['title'] + ' ' + h['abstract']).lower()
        h['row_flags'] = ';'.join(k for k, p in ROW.items() if re.search(p, text))
    with open(f'{d}/other_db_log.csv', 'w', newline='', encoding='utf-8-sig') as fo:
        w = csv.DictWriter(fo, fieldnames=list(log[0])); w.writeheader(); w.writerows(log)
    cols = ['source', 'title', 'year', 'venue', 'arxiv_id', 'doi', 'row_flags', 'abstract',
            'ta_decision', 'ta_reason', 'transformation', 'type', 'screener']
    with open(f'{d}/other_db_hits.csv', 'w', newline='', encoding='utf-8-sig') as fo:
        w = csv.DictWriter(fo, fieldnames=cols, extrasaction='ignore'); w.writeheader()
        for h in sorted(hits.values(), key=lambda h: str(h['year']), reverse=True): w.writerow(h)
    print('new (not in arXiv sheet):', len(hits))

if __name__ == '__main__':
    main(sys.argv[1])
