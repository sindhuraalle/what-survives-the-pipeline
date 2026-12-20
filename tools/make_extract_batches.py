"""Batches of 8 papers for full-text extraction of the audit additions (arXiv texts present on disk).
Includes come first, then maybes. Papers already extracted in extraction_raw/ad*.jsonl are skipped, and existing batch files are
never overwritten: new batches are numbered after the highest existing one.
Writes <dir>/extract_batches/ad_NN.txt (one paper per line: rid | status | row | text path | title).
Usage: python -I make_extract_batches.py <screening_dir>"""
import csv, glob, json, os, re, sys

sys.stdout.reconfigure(encoding='utf-8')

def main(d, size=8):
    od = f'{d}/extract_batches'; os.makedirs(od, exist_ok=True)
    done = {json.loads(l)['rid'] for f in glob.glob(f'{d}/extraction_raw/ad*.jsonl') for l in open(f, encoding='utf-8') if l.strip()}
    existing = sorted(glob.glob(f'{od}/ad_*.txt'))
    queued = set()
    for f in existing:  # existing batch files are never changed (readers may be working on them); new papers go to new batches
        queued |= {l.split(' | ')[0] for l in open(f, encoding='utf-8') if l.strip()}
    start = max([int(re.search(r'ad_(\d+)', f).group(1)) for f in glob.glob(f'{od}/ad_*.txt')] or [0])
    todo = []
    for r in csv.DictReader(open(f'{d}/reading_list_add.csv', encoding='utf-8-sig')):
        m = re.search(r'arxiv\.org/abs/(\S+)', r['link']) or re.search(r'(?i)10\.48550/arxiv\.(\d{4}\.\d{4,5})', r['link'])
        if r['rid'] in done or r['rid'] in queued: continue
        p = os.path.abspath(f'{d}/fulltext/{m.group(1) if m else r["rid"]}.txt')  # arXiv text, else an open-access PDF text
        if not m and not os.path.exists(p): continue
        if os.path.exists(p): todo.append((r['status'] != 'include', r['rid'], r['status'], r['row'], p, r['title']))
        else: print('missing text', r['rid'])
    todo.sort(key=lambda x: x[0])
    n = start
    for k in range(0, len(todo), size):
        n += 1
        open(f'{od}/ad_{n:02d}.txt', 'w', encoding='utf-8').write(''.join(' | '.join(x[1:]) + '\n' for x in todo[k:k + size]))
    print(len(todo), 'papers to extract in batches', f'{start + 1:02d}-{n:02d};', sum(not x[0] for x in todo), 'includes first')

if __name__ == '__main__':
    main(sys.argv[1])
