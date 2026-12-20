"""Verify references outside the corpus against arXiv/Crossref, and find the four journal surveys by title.
Writes synthesis/refs_outside.json. Usage: python -I fetch_outside_refs.py <survey_dir>"""
import json, subprocess, sys, time, urllib.parse, xml.etree.ElementTree as ET
sys.stdout.reconfigure(encoding='utf-8')
base = sys.argv[1]
UA = 'survey-reference-builder/1.0'
def get(url):
    return subprocess.run(['curl', '-s', '-L', '--max-time', '60', '-A', UA, url], capture_output=True).stdout.decode('utf-8', 'replace')

ARXIV = {'Lin2026': '2604.16548', 'Greshake2023': '2302.12173', 'Perez2022': '2211.09527', 'Zou2025': '2402.07867',
         'Xu2026': '2604.08304', 'Tran2026': '2608.24977', 'Mu2026': '2603.21654', 'Ni2025': '2502.06872',
         'Hong2025': '2510.15476', 'Wang2026': '2602.10453', 'Maloyan2026': '2601.17548', 'Damianakis2026': '2610.24999',
         'LiFung2025': '2505.18889'}
DOI = {'Guimaraes2026': '10.1016/j.neucom.2026.134939', 'Geng2026': '10.32604/cmc.2025.074081'}
TITLE = {'KBS': ('Vulnerabilities in autonomous execution: A survey of security threats and defenses in LLM-driven agentic and multi-agent systems', 'Knowledge-Based Systems'),
         'InfFusion': ('Security and privacy in LLMs: A comprehensive survey', 'Information Fusion'),
         'NeuralNet': ('Attack and defense techniques in LLMs: A survey and new perspectives', 'Neural Networks'),
         'IoTCPS': ('Securing LLM agents: From prompt sanitization to autonomous red teaming and beyond', 'Internet of Things and Cyber-Physical Systems'),
         'Gulyamov2026': ('Prompt Injection Attacks in LLMs and AI Agent Systems: A Comprehensive Review', 'Information')}
out = {}
ns = {'a': 'http://www.w3.org/2005/Atom', 'x': 'http://arxiv.org/schemas/atom'}
root = ET.fromstring(get('https://export.arxiv.org/api/query?max_results=50&id_list=' + ','.join(ARXIV.values())))
by = {}
for e in root.findall('a:entry', ns):
    aid = e.find('a:id', ns).text.split('/abs/')[-1].split('v')[0]
    jr = e.find('x:journal_ref', ns); doi = e.find('x:doi', ns)
    by[aid] = {'title': ' '.join(e.find('a:title', ns).text.split()), 'authors': [a.find('a:name', ns).text for a in e.findall('a:author', ns)],
               'year': e.find('a:published', ns).text[:4], 'arxiv': aid, 'journal_ref': jr.text if jr is not None else '',
               'doi': doi.text if doi is not None else '', 'comment': (e.find('x:comment', ns).text if e.find('x:comment', ns) is not None else '')}
for k, a in ARXIV.items(): out[k] = by.get(a, {'error': 'not found on arXiv'})

def cr(m):
    return {'title': ' '.join((m.get('title') or [''])[0].split()),
            'authors': [' '.join(x for x in (a.get('given', ''), a.get('family', '')) if x) for a in m.get('author', [])],
            'year': str(((m.get('published') or m.get('issued') or {}).get('date-parts') or [['']])[0][0]),
            'venue': ' '.join((m.get('container-title') or [''])[0].split()), 'volume': m.get('volume', ''), 'issue': m.get('issue', ''),
            'pages': m.get('page', '') or m.get('article-number', ''), 'doi': m.get('DOI', '')}
for k, d in DOI.items():
    try: out[k] = cr(json.loads(get('https://api.crossref.org/works/' + d))['message'])
    except Exception: out[k] = {'error': 'Crossref miss ' + d}
    time.sleep(1)
for k, (t, venue) in TITLE.items():
    q = urllib.parse.urlencode({'query.bibliographic': t, 'rows': 3})
    try:
        items = json.loads(get('https://api.crossref.org/works?' + q))['message']['items']
        out[k] = {'candidates': [cr(i) for i in items], 'expected_venue': venue, 'searched_title': t}
    except Exception: out[k] = {'error': 'Crossref search failed'}
    time.sleep(1)
json.dump(out, open(f'{base}/synthesis/refs_outside.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for k, v in out.items():
    if 'candidates' in v:
        print(k, '| expected', v['expected_venue'])
        for c in v['candidates']: print('    ', c['year'], '|', c['venue'][:40], '|', c['title'][:80], '|', ', '.join(c['authors'][:3]), '|', c['doi'])
    else:
        print(k, '|', v.get('error') or f"{v['year']} | {v['title'][:80]} | {', '.join(v['authors'][:3])}{' et al.' if len(v['authors'])>3 else ''} | {v.get('journal_ref') or v.get('venue','')}")
