"""Download open-access PDFs listed in open_versions.csv and convert them to text.
Saves <dir>/fulltext/<rid>.txt. Usage: python -I fetch_oa_pdfs.py <screening_dir>"""
import csv, os, subprocess, sys, time

sys.stdout.reconfigure(encoding='utf-8')

def main(d, lst='open_versions'):
    import fitz
    raw, txt = f'{d}/fulltext_raw', f'{d}/fulltext'
    for r in csv.DictReader(open(f'{d}/{lst}.csv', encoding='utf-8-sig')):
        if not r['oa_pdf'] or os.path.exists(f"{txt}/{r['rid']}.txt"): continue
        p = f"{raw}/{r['rid']}.pdf"
        code = subprocess.run(['curl.exe', '-sL', '-A', 'Mozilla/5.0 survey-reader', '-o', p, '-w', '%{http_code}', r['oa_pdf']],
                              capture_output=True, text=True, timeout=180).stdout.strip()
        time.sleep(2)
        ok = os.path.exists(p) and open(p, 'rb').read(5) == b'%PDF-'
        if ok:
            with fitz.open(p) as doc: t = '\n'.join(f'[page {i+1}]\n' + pg.get_text() for i, pg in enumerate(doc))
            open(f"{txt}/{r['rid']}.txt", 'w', encoding='utf-8').write(f"[source: OA PDF {r['oa_pdf']}]\n" + t)
            print(r['rid'], 'ok', len(t))
        else:
            print(r['rid'], 'FAILED', code)

if __name__ == '__main__':
    main(*sys.argv[1:])  # <dir> [open-versions csv name]
