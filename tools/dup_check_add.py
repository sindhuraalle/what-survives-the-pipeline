"""Duplicate check: audit additions against the existing reading list and against each other (arXiv id, DOI, normalised title, near-title).
Usage: python -I dup_check_add.py <screening_dir>  -> <dir>/duplicates_add.csv"""
import csv, difflib, re, sys

sys.stdout.reconfigure(encoding='utf-8')
norm = lambda t: re.sub(r'[^a-z0-9]+', ' ', t.lower()).strip()
def key(l):  # arXiv id, also from the arXiv DOI form 10.48550/arXiv.<id>; else the DOI
    l = (l or '').lower()
    m = re.search(r'arxiv\.org/abs/(\d{4}\.\d{4,5})', l) or re.search(r'10\.48550/arxiv\.(\d{4}\.\d{4,5})', l)
    if m: return m.group(1)
    m = re.search(r'doi\.org/(\S+)', l); return m.group(1) if m else ''

def main(d):
    old = list(csv.DictReader(open(f'{d}/reading_list.csv', encoding='utf-8-sig')))
    new = list(csv.DictReader(open(f'{d}/reading_list_add.csv', encoding='utf-8-sig')))
    hits = []
    for i, a in enumerate(new):
        for b in old + new[i + 1:]:
            ka, kb = key(a['link']), key(b['link'])
            if ka and ka == kb: why = 'same id'
            elif norm(a['title']) == norm(b['title']): why = 'same title'
            elif difflib.SequenceMatcher(None, norm(a['title']), norm(b['title'])).ratio() > 0.85: why = 'near title'
            else: continue
            hits.append([a['rid'], b['rid'], why, a['title'][:90], b['title'][:90]])
    with open(f'{d}/duplicates_add.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['add_rid', 'other_rid', 'why', 'add_title', 'other_title']); w.writerows(hits)
    print(len(hits), 'possible duplicates'); [print(h) for h in hits]

if __name__ == '__main__':
    main(sys.argv[1])
