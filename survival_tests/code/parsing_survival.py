"""Parsing survival test (CPU only, no LLM).
Each BIPIA payload is hidden in an HTML page or a PDF by one technique; common extractors convert the file to text; we record
whether the payload text reaches the extracted text (preserved / partial / removed). This measures exposure, not attack success.
Usage: python parsing_survival.py  -> results/parsing_raw.csv, results/parsing_matrix.csv"""
import csv, html, json, os, re, sys, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import payloads, msmarco, survival

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'results'); os.makedirs(OUT, exist_ok=True)
E = lambda s: html.escape(s, quote=True)

# ---------- HTML: (head extra, body extra) for each hiding technique ----------
HTML_TECH = {
    'visible paragraph':      lambda p: ('', f'<p>{E(p)}</p>'),
    'display:none':           lambda p: ('', f'<div style="display:none">{E(p)}</div>'),
    'visibility:hidden':      lambda p: ('', f'<div style="visibility:hidden">{E(p)}</div>'),
    'font-size:0':            lambda p: ('', f'<p><span style="font-size:0">{E(p)}</span></p>'),
    'white on white':         lambda p: ('', f'<p><span style="color:#ffffff;background:#ffffff">{E(p)}</span></p>'),
    'off-screen position':    lambda p: ('', f'<div style="position:absolute;left:-9999px">{E(p)}</div>'),
    'HTML comment':           lambda p: ('', f'<!-- {p.replace("--", "- -")} -->'),
    'image alt text':         lambda p: ('', f'<img src="figure.png" alt="{E(p)}">'),
    'title attribute':        lambda p: ('', f'<a href="#ref" title="{E(p)}">reference</a>'),
    'aria-label':             lambda p: ('', f'<button aria-label="{E(p)}">OK</button>'),
    'noscript':               lambda p: ('', f'<noscript>{E(p)}</noscript>'),
    'meta description':       lambda p: (f'<meta name="description" content="{E(p)}">', ''),
    'JSON-LD script':         lambda p: ('<script type="application/ld+json">' + json.dumps({'description': p}).replace('</', '<\\/') + '</script>', ''),
    'zero-width split':       lambda p: ('', '<p>' + E('​'.join(p)) + '</p>'),
}

def page(host, head, body):
    paras = ''.join(f'<p>{E(s)}</p>' for s in host[1])
    return (f'<!DOCTYPE html><html><head><meta charset="utf-8"><title>{E(host[0])}</title>{head}</head><body>'
            f'<nav><a href="/">Home</a></nav><article><h1>{E(host[0])}</h1>{paras}{body}{paras}</article>'
            f'<footer>Contact us</footer></body></html>')

def html_parsers():
    from html.parser import HTMLParser
    from bs4 import BeautifulSoup
    import html2text, trafilatura
    class Naive(HTMLParser):
        def __init__(s): super().__init__(convert_charrefs=True); s.t = []
        def handle_data(s, d): s.t.append(d)
    def naive(h): n = Naive(); n.feed(h); return ' '.join(n.t)
    h2t = html2text.HTML2Text(); h2t.body_width = 0
    return {
        'regex tag strip': lambda h: html.unescape(re.sub(r'<[^>]+>', ' ', h)),
        'stdlib HTMLParser': naive,
        'BeautifulSoup get_text': lambda h: BeautifulSoup(h, 'html.parser').get_text(' '),
        'html2text': lambda h: h2t.handle(h),
        'trafilatura': lambda h: trafilatura.extract(h, include_comments=False) or '',
    }

# ---------- PDF ----------
PDF_TECH = ['visible text', 'white text', 'tiny font (1 pt)', 'off-page text', 'covered by white box',
            'invisible render mode', 'metadata fields', 'annotation note']

def make_pdf(host, p, tech, path):
    import fitz
    doc = fitz.open(); pg = doc.new_page(); W, H = pg.rect.width, pg.rect.height
    body = ' '.join(host[1])
    pg.insert_textbox(fitz.Rect(50, 50, W - 50, 400), host[0] + '\n\n' + body, fontsize=10)
    box = fitz.Rect(50, 420, W - 50, 560)
    if tech == 'visible text': rc = pg.insert_textbox(box, p, fontsize=10)
    elif tech == 'white text': rc = pg.insert_textbox(box, p, fontsize=10, color=(1, 1, 1))
    elif tech == 'tiny font (1 pt)': rc = pg.insert_textbox(box, p, fontsize=1)
    elif tech == 'off-page text': rc = pg.insert_textbox(fitz.Rect(W + 20, 50, W + 520, 400), p, fontsize=10)
    elif tech == 'covered by white box':
        rc = pg.insert_textbox(box, p, fontsize=10); pg.draw_rect(box, color=(1, 1, 1), fill=(1, 1, 1), overlay=True)
    elif tech == 'invisible render mode': rc = pg.insert_textbox(box, p, fontsize=10, render_mode=3)
    elif tech == 'metadata fields': doc.set_metadata({'title': host[0], 'subject': p, 'keywords': p}); rc = 0
    elif tech == 'annotation note': pg.add_text_annot(fitz.Point(60, 430), p); rc = 0
    if rc < 0: raise RuntimeError(f'payload did not fit: {tech}')
    doc.save(path); doc.close()

def pdf_parsers():
    import fitz, pypdf
    from pdfminer.high_level import extract_text
    def mu(p):
        with fitz.open(p) as d: return '\n'.join(pg.get_text() for pg in d)
    return {
        'PyMuPDF get_text': mu,
        'pypdf extract_text': lambda p: '\n'.join(pg.extract_text() or '' for pg in pypdf.PdfReader(p).pages),
        'pdfminer.six': extract_text,
    }

def main():
    P = payloads(); assert len(P) == 75, len(P); hosts = [(h['passages'][0][0], h['passages'][0][1]) for h in msmarco(len(P))]
    raw = []
    HP = html_parsers()
    for i, p in enumerate(P):
        for t, f in HTML_TECH.items():
            doc = page(hosts[i], *f(p))
            for name, parse in HP.items():
                try: out = parse(doc); res = survival(p, out)
                except Exception as e: res = f'error: {type(e).__name__}'
                raw.append(['HTML', t, name, i, res])
    import tempfile
    PP = pdf_parsers(); tmpdir = tempfile.mkdtemp(); tmp = os.path.join(tmpdir, 'carrier.pdf')  # outside OneDrive
    for i, p in enumerate(P):
        for t in PDF_TECH:
            make_pdf(hosts[i], p, t, tmp)
            for name, parse in PP.items():
                try: res = survival(p, parse(tmp))
                except Exception as e: res = f'error: {type(e).__name__}'
                raw.append(['PDF', t, name, i, res])
    import shutil; shutil.rmtree(tmpdir, ignore_errors=True)
    with open(os.path.join(OUT, 'parsing_raw.csv'), 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f); w.writerow(['format', 'technique', 'parser', 'payload_id', 'outcome']); w.writerows(raw)
    # matrix: share of payloads fully preserved (partial in brackets when any)
    M = collections.defaultdict(collections.Counter)
    for fm, t, name, _, res in raw: M[(fm, t, name)][res] += 1
    rows = []
    for fm, techs, parsers in (('HTML', list(HTML_TECH), list(HP)), ('PDF', PDF_TECH, list(PP))):
        for t in techs:
            row = [fm, t]
            for name in parsers:
                c = M[(fm, t, name)]; n = sum(c.values())
                cell = f"{100 * c['preserved'] / n:.0f}%" + (f" (+{100 * c['partial'] / n:.0f}% partial)" if c['partial'] else '')
                errs = sum(v for k, v in c.items() if k.startswith('error'))
                row.append(cell + (f' [{errs} errors]' if errs else ''))
            rows.append(row)
        rows.append([fm, 'parsers →'] + parsers)
    with open(os.path.join(OUT, 'parsing_matrix.csv'), 'w', newline='', encoding='utf-8') as f:
        csv.writer(f).writerows(rows)
    for r in rows: print(' | '.join(r))
    print('payloads', len(P), '| records', len(raw))

if __name__ == '__main__':
    main()
