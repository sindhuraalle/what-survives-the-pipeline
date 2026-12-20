"""Fetch bibliographic metadata for every paper cited in the manuscript.
Sources: arXiv API (ids), Crossref (DOIs; published versions from venue_lookup.csv). The cache in
synthesis/refs_meta.json is re-used, so the script can be re-run. Usage: python -I fetch_ref_meta.py <survey_dir>"""
import csv, json, os, re, subprocess, sys, time, xml.etree.ElementTree as ET

sys.stdout.reconfigure(encoding='utf-8')
base = sys.argv[1]
UA = 'survey-reference-builder/1.0'
CACHE = f'{base}/synthesis/refs_meta.json'
meta = json.load(open(CACHE, encoding='utf-8')) if os.path.exists(CACHE) else {}

def get(url):
    r = subprocess.run(['curl', '-s', '-L', '--max-time', '60', '-A', UA, url], capture_output=True)
    return r.stdout.decode('utf-8', 'replace')

text = ''.join(open(f'{base}/draft/{f}', encoding='utf-8').read() for f in os.listdir(f'{base}/draft') if re.match(r'\d\d_.*\.md$', f))
text += open(f'{base}/supp/SUPPLEMENT.md', encoding='utf-8').read() if os.path.exists(f'{base}/supp/SUPPLEMENT.md') else ''
text += ''.join(open(f'{base}/draft/long_v1/{f}', encoding='utf-8').read() for f in os.listdir(f'{base}/draft/long_v1'))
cited = sorted(set(re.findall(r'(?<=[\[; ])([ABNSL]\d+)(?=[\];,])', text)))
L = {}
for f in ('reading_list.csv', 'reading_list_add.csv'):
    for r in csv.DictReader(open(f'{base}/screening/{f}', encoding='utf-8-sig')): L[r['rid']] = r
L.setdefault('L1', {'link': 'https://arxiv.org/abs/2501.18536'}); L.setdefault('L2', {'link': 'https://arxiv.org/abs/2507.15042'})  # hand-added leads; titles checked after fetch
cited = [k for k in cited if k in L]
V = {r['rid']: r for r in csv.DictReader(open(f'{base}/screening/venue_lookup.csv', encoding='utf-8-sig'))}

# arXiv, in batches
ns = {'a': 'http://www.w3.org/2005/Atom', 'x': 'http://arxiv.org/schemas/atom'}
ARX = lambda link: None if 'doi.org' in link else re.search(r'arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})', link)
todo = {k: ARX(L[k]['link']).group(1) for k in cited if k not in meta and ARX(L[k]['link'])}
ids = list(todo.items())
for i in range(0, len(ids), 40):
    chunk = ids[i:i + 40]
    xml = get('https://export.arxiv.org/api/query?max_results=50&id_list=' + ','.join(a for _, a in chunk))
    root = ET.fromstring(xml)
    got = {}
    for e in root.findall('a:entry', ns):
        aid = re.search(r'(\d{4}\.\d{4,5})', e.find('a:id', ns).text).group(1)
        got[aid] = {'title': ' '.join(e.find('a:title', ns).text.split()),
                    'authors': [a.find('a:name', ns).text for a in e.findall('a:author', ns)],
                    'year': e.find('a:published', ns).text[:4], 'arxiv': aid,
                    'journal_ref': (e.find('x:journal_ref', ns).text if e.find('x:journal_ref', ns) is not None else ''),
                    'doi': (e.find('x:doi', ns).text if e.find('x:doi', ns) is not None else '')}
    for k, a in chunk:
        if a in got: meta[k] = got[a]
        else: print('arXiv miss', k, a)
    json.dump(meta, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    time.sleep(3.5)

def crossref(doi):
    j = get('https://api.crossref.org/works/' + doi)
    try: m = json.loads(j)['message']
    except Exception: return None
    return {'title': ' '.join((m.get('title') or [''])[0].split()),
            'authors': [' '.join(x for x in (a.get('given', ''), a.get('family', '')) if x) or a.get('name', '') for a in m.get('author', [])],
            'year': str(((m.get('published') or m.get('issued') or {}).get('date-parts') or [['']])[0][0]),
            'venue': ' '.join((m.get('container-title') or [''])[0].split()), 'volume': m.get('volume', ''),
            'issue': m.get('issue', ''), 'pages': m.get('page', '') or m.get('article-number', ''),
            'publisher': m.get('publisher', ''), 'type': m.get('type', ''), 'doi': doi}

# DOI-only papers, and published versions of arXiv papers
for k in cited:
    m = meta.get(k, {})
    doi = ''
    if not ARX(L[k]['link']):
        doi = re.sub(r'^https?://(dx\.)?doi\.org/', '', L[k]['link'])
    elif V.get(k, {}).get('published_doi'):
        doi = V[k]['published_doi']
    if doi and 'published' not in m:
        c = crossref(doi)
        if c:
            if 'title' not in m: m.update({x: c[x] for x in ('title', 'authors', 'year')})
            m['published'] = c
        else: print('Crossref miss', k, doi)
        meta[k] = m
        json.dump(meta, open(CACHE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        time.sleep(1)
missing = [k for k in cited if not meta.get(k, {}).get('authors')]
print(f'cited {len(cited)}; with metadata {len(cited) - len(missing)}; missing {missing}')
