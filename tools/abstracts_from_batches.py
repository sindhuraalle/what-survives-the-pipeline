"""Abstracts for additions without full text, taken from the screening batch files (v2_batch_*, sb2_batch_*), which already hold
the abstracts downloaded at screening. Abstracts already collected in <dir>/abstracts/ are kept. No network use.
Usage: python -I abstracts_from_batches.py <screening_dir>  -> <dir>/abstracts/<rid>.txt, <dir>/abstracts_log_add.csv"""
import csv, glob, os, re, sys

sys.stdout.reconfigure(encoding='utf-8')

def main(d):
    blocks = {}
    for f in glob.glob(f'{d}/recheck/v2_batch_*.txt') + glob.glob(f'{d}/recheck/sb2_batch_*.txt'):
        for b in open(f, encoding='utf-8').read().split('### ')[1:]:
            rid, rest = b.split('\n', 1)
            m = re.search(r'ABSTRACT: (.*)', rest, re.S)
            ab = m.group(1).strip() if m else ''
            if ab and not ab.startswith('[no abstract'): blocks[rid.strip()] = ab
    os.makedirs(f'{d}/abstracts', exist_ok=True); log = []
    for r in csv.DictReader(open(f'{d}/reading_list_add.csv', encoding='utf-8-sig')):
        if 'arxiv.org' in r['link'] or os.path.exists(f"{d}/fulltext/{r['rid']}.txt"): continue
        p = f"{d}/abstracts/{r['rid']}.txt"
        if os.path.exists(p): log.append([r['rid'], r['status'], 'ok', 'Semantic Scholar API (earlier run)', r['title'][:80]]); continue
        ab = blocks.get(r['rid'], '')
        if ab:
            open(p, 'w', encoding='utf-8').write(f"rid: {r['rid']}\ntitle: {r['title']}\nlink: {r['link']}\nvenue: {r['venue']}\n"
                                                 f"source: screening record (Semantic Scholar / arXiv metadata)\n\nABSTRACT:\n{ab}\n")
        log.append([r['rid'], r['status'], 'ok' if ab else 'NO ABSTRACT', 'screening record' if ab else '', r['title'][:80]])
    with open(f'{d}/abstracts_log_add.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['rid', 'status', 'result', 'source', 'title']); w.writerows(log)
    ok = sum(x[2] == 'ok' for x in log)
    print(len(log), 'non-arXiv additions without full text |', ok, 'have an abstract |', len(log) - ok, 'title only')

if __name__ == '__main__':
    main(sys.argv[1])
