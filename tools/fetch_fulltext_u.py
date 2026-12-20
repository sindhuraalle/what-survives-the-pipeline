"""Download arXiv PDFs for full-text assessment and convert them to text.
Usage: python -I fetch_fulltext_u.py <survey_dir> <arxiv_id> [<arxiv_id> ...]
PDF -> screening/fulltext_raw/<id>.pdf, text -> screening/fulltext/<id>.txt (PyMuPDF)."""
import os, sys, time, urllib.request
import pymupdf
B = sys.argv[1]
raw, txt = os.path.join(B, 'screening', 'fulltext_raw'), os.path.join(B, 'screening', 'fulltext')
for a in sys.argv[2:]:
    p, t = os.path.join(raw, a + '.pdf'), os.path.join(txt, a + '.txt')
    if not os.path.exists(p):
        try:
            req = urllib.request.Request(f'https://arxiv.org/pdf/{a}', headers={'User-Agent': 'survey-screening/1.0'})
            data = urllib.request.urlopen(req, timeout=60).read()
            if not data.startswith(b'%PDF'):
                print(a, 'not a PDF'); continue
            open(p, 'wb').write(data)
        except Exception as e:
            print(a, 'download failed', e); continue
        time.sleep(3)
    d = pymupdf.open(p)
    s = '\n'.join(pg.get_text() for pg in d)
    open(t, 'w', encoding='utf-8').write(s)
    print(a, 'pages', len(d), 'words', len(s.split()))
