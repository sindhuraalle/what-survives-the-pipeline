"""Reproducible arXiv search for the survey + screening sheet.

Usage:  python -I search_arxiv.py <output_dir>
Writes  <output_dir>/search_log.csv     (query id, query string, URL, totalResults, run time)
        <output_dir>/screening_sheet.csv (one row per unique arXiv id, with empty screening columns)

The arXiv API asks for at most one request every 3 seconds; this script waits 3.5 s between calls.
"""
import csv, subprocess, sys, time, urllib.parse, xml.etree.ElementTree as ET
from datetime import datetime, timezone

QUERIES = {  # id: (transformation row, arXiv search_query)
 'Q1':  ('selection',      'abs:"prompt injection" AND (abs:rerank OR abs:reranker OR abs:reranking)'),
 'Q2':  ('compression/summarisation', 'abs:"prompt injection" AND (abs:compression OR abs:compressor OR abs:summarization OR abs:summarisation)'),
 'Q3':  ('chunking',       'abs:"prompt injection" AND (abs:chunking OR abs:chunk)'),
 'Q4':  ('memory',         '(abs:"memory poisoning" OR abs:"memory injection") AND (abs:agent OR abs:agents)'),
 'Q5':  ('selection/chunking', 'abs:"retrieval-augmented" AND abs:poisoning AND (abs:rerank OR abs:reranker OR abs:reranking OR abs:chunking)'),
 'Q6':  ('compression',    'abs:"prompt compression" AND (abs:attack OR abs:security OR abs:jailbreak OR abs:adversarial)'),
 'Q7':  ('parsing',        'abs:"prompt injection" AND (abs:HTML OR abs:PDF OR abs:parsing OR abs:parser OR abs:OCR OR abs:"hidden text" OR abs:invisible)'),
 'Q8':  ('relay',          'abs:"prompt injection" AND (abs:"multi-agent" OR abs:relay OR abs:"agent-to-agent" OR abs:handoff)'),
 'Q9':  ('summarisation',  '(abs:summarization OR abs:summarisation OR abs:summarizer) AND (abs:poisoning OR abs:"adversarial instruction" OR abs:"injected instruction" OR abs:"indirect injection") AND (abs:LLM OR abs:"language model")'),
 'Q10': ('compression',    'abs:"retrieval-augmented" AND (abs:"context compression" OR abs:"context pruning" OR abs:"passage filtering" OR abs:"context filtering") AND (abs:attack OR abs:adversarial OR abs:poisoning OR abs:injection)'),
 'Q11': ('end-to-end',     'abs:"indirect prompt injection" AND (abs:retrieval OR abs:retriever) AND (abs:pipeline OR abs:end-to-end OR abs:realistic)'),
}
NS = {'a': 'http://www.w3.org/2005/Atom', 'o': 'http://a9.com/-/spec/opensearch/1.1/', 'x': 'http://arxiv.org/schemas/atom'}
PAGE = 200

def fetch(q, start):
    # Uses Windows' curl.exe (Windows certificate store); Python's own SSL stack fails certificate checks on this machine.
    url = 'https://export.arxiv.org/api/query?' + urllib.parse.urlencode(
        dict(search_query=q, start=start, max_results=PAGE, sortBy='submittedDate', sortOrder='descending'))
    for attempt in range(3):
        p = subprocess.run(['curl.exe', '-s', '-L', '--max-time', '90', '-A', 'survey-search-script/1.0', url], capture_output=True)
        if p.returncode == 0 and p.stdout.strip().startswith(b'<?xml'):
            return url, ET.fromstring(p.stdout)
        print('  retry after error: curl exit', p.returncode); time.sleep(10)
    raise RuntimeError('failed: ' + url)

def main(out):
    rows, log = {}, []
    for qid, (row, q) in QUERIES.items():
        start, total, n = 0, None, 0
        while True:
            url, root = fetch(q, start); time.sleep(3.5)
            total = int(root.find('o:totalResults', NS).text)
            entries = root.findall('a:entry', NS)
            for e in entries:
                aid = e.find('a:id', NS).text.rsplit('/', 1)[-1].split('v')[0]
                if aid not in rows:
                    rows[aid] = dict(
                        arxiv_id=aid,
                        published=e.find('a:published', NS).text[:10],
                        title=' '.join(e.find('a:title', NS).text.split()),
                        authors='; '.join(a.find('a:name', NS).text for a in e.findall('a:author', NS)),
                        primary_category=(e.find('x:primary_category', NS).get('term') if e.find('x:primary_category', NS) is not None else ''),
                        journal_ref=(e.find('x:journal_ref', NS).text if e.find('x:journal_ref', NS) is not None else ''),
                        comment=(' '.join(e.find('x:comment', NS).text.split()) if e.find('x:comment', NS) is not None else ''),
                        abstract=' '.join(e.find('a:summary', NS).text.split()),
                        queries='', rows_hit='')
                r = rows[aid]
                r['queries'] = ';'.join(filter(None, [r['queries'], qid]))
                r['rows_hit'] = ';'.join(sorted(set(filter(None, r['rows_hit'].split(';') + [row]))))
            n += len(entries); start += PAGE
            if not entries or start >= total: break
        log.append(dict(query_id=qid, transformation=row, search_query=q, first_page_url=fetch_url(q), total_results=total,
                        retrieved=n, run_utc=datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')))
        print(f'{qid}: {total} results, {n} retrieved')
    with open(f'{out}/search_log.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=list(log[0])); w.writeheader(); w.writerows(log)
    screen_cols = ['ta_decision (include/exclude/maybe)', 'ta_reason', 'ft_decision', 'ft_reason',
                   'transformation (parsing/chunking/selection/compression/summarisation/memory-write/relay)',
                   'type (attack/defence/measurement/benchmark/survey)', 'peer_reviewed_version', 'screener', 'notes']
    with open(f'{out}/screening_sheet.csv', 'w', newline='', encoding='utf-8-sig') as f:
        fields = list(next(iter(rows.values()))) + screen_cols
        w = csv.DictWriter(f, fieldnames=fields); w.writeheader()
        for r in sorted(rows.values(), key=lambda r: r['published'], reverse=True):
            w.writerow({**r, **{c: '' for c in screen_cols}})
    print('unique ids:', len(rows))

def fetch_url(q):
    return 'https://export.arxiv.org/api/query?' + urllib.parse.urlencode(
        dict(search_query=q, start=0, max_results=PAGE, sortBy='submittedDate', sortOrder='descending'))

if __name__ == '__main__':
    main(sys.argv[1])
