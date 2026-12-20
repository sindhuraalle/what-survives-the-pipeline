"""Download full texts of the reading list (arXiv HTML, else arXiv PDF) and convert them to plain text.
Downloads go to <dir>/fulltext_raw/ (untrusted data); text goes to <dir>/fulltext/<arxiv_id>.txt.
Already-converted papers are skipped. DOI-only records are listed for manual handling.
Usage: python -I fetch_fulltext.py <screening_dir>"""
import csv, html, os, re, subprocess, sys, time
from html.parser import HTMLParser

sys.stdout.reconfigure(encoding='utf-8')
SKIP_TAGS = {'script', 'style', 'nav', 'header', 'footer', 'button', 'svg'}
BLOCK = {'p', 'div', 'section', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'tr', 'table', 'figcaption', 'caption', 'br', 'blockquote', 'pre'}

class Txt(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True); self.out = []; self.skip = 0
    def handle_starttag(self, tag, attrs):
        if tag in SKIP_TAGS: self.skip += 1
        elif tag == 'math':  # keep the LaTeX alt text, drop MathML internals
            a = dict(attrs).get('alttext')
            if a and not self.skip: self.out.append(f' {a} ')
            self.skip += 1
        elif tag in ('td', 'th') and not self.skip: self.out.append(' | ')
        elif tag in BLOCK and not self.skip: self.out.append('\n')
    def handle_endtag(self, tag):
        if tag in SKIP_TAGS or tag == 'math': self.skip = max(0, self.skip - 1)
        elif tag in BLOCK and not self.skip: self.out.append('\n')
    def handle_data(self, data):
        if not self.skip: self.out.append(data)

def curl(url, path):
    r = subprocess.run(['curl.exe', '-sL', '-A', 'survey-reader/1.0', '-o', path, '-w', '%{http_code}', url], capture_output=True, text=True, timeout=180)
    return r.stdout.strip()

def html_to_text(p):
    t = Txt(); t.feed(open(p, encoding='utf-8', errors='replace').read())
    s = re.sub(r'[ \t]+', ' ', ''.join(t.out)); return re.sub(r'\n\s*\n+', '\n\n', s).strip()

def pdf_to_text(p):
    import fitz
    with fitz.open(p) as doc: return '\n'.join(f'[page {i+1}]\n' + pg.get_text() for i, pg in enumerate(doc))

def main(d, lst='reading_list', logname='fulltext_log'):
    raw, txt = f'{d}/fulltext_raw', f'{d}/fulltext'
    os.makedirs(raw, exist_ok=True); os.makedirs(txt, exist_ok=True)
    rows = list(csv.DictReader(open(f'{d}/{lst}.csv', encoding='utf-8-sig')))
    log, doi_only = [], []
    for r in rows:
        m = re.search(r'arxiv\.org/abs/(\S+)', r['link']) or re.search(r'(?i)10\.48550/arxiv\.(\d{4}\.\d{4,5})', r['link'])
        if not m: doi_only.append((r['rid'], r['link'], r['title'][:70])); continue
        aid = m.group(1); out = f'{txt}/{aid}.txt'
        if os.path.exists(out) and os.path.getsize(out) > 5000: log.append((r['rid'], aid, 'cached', os.path.getsize(out))); continue
        hp = f'{raw}/{aid}.html'; code = curl(f'https://arxiv.org/html/{aid}', hp); time.sleep(3)
        text, src = '', ''
        if code == '200' and os.path.getsize(hp) > 20000:
            text, src = html_to_text(hp), 'html'
        if len(text) < 15000:
            pp = f'{raw}/{aid}.pdf'; code = curl(f'https://arxiv.org/pdf/{aid}', pp); time.sleep(3)
            if code == '200' and open(pp, 'rb').read(5) == b'%PDF-':
                text, src = pdf_to_text(pp), 'pdf'
        if text:
            open(out, 'w', encoding='utf-8').write(f'[source: arXiv {src} {aid}]\n' + text)
        log.append((r['rid'], aid, src or f'FAILED http {code}', len(text)))
        print(log[-1], flush=True)
    with open(f'{d}/{logname}.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['rid', 'arxiv_id', 'source', 'chars']); w.writerows(log)
        for x in doi_only: w.writerow([x[0], x[1], 'DOI only - manual', 0])
    print('done:', sum(1 for x in log if x[3]), 'texts |', sum(1 for x in log if not x[3]), 'failed |', len(doi_only), 'DOI-only')

if __name__ == '__main__':
    main(*sys.argv[1:])  # <dir> [list name] [log name]
