"""Check that every number quoted in key_result_with_location appears in the paper's local full text.
Location labels (Table 3, Sec. 4.2, Fig. 5, App. C) are ignored. Usage: python -I check_numbers.py <screening_dir>"""
import csv, os, re, sys

sys.stdout.reconfigure(encoding='utf-8')
LOC = re.compile(r'(?i)\b(?:table|tab|sec|section|fig|figure|app|appendix|eq|algorithm|alg|§)\.?\s*[A-Z]?[\d.\-–]+[a-z]?')
NUM = re.compile(r'(?<![\w.])\d+(?:[.,]\d+)*(?:\.\d+)?')

def main(d):
    rows = list(csv.DictReader(open(f'{d}/extraction_sheet.csv', encoding='utf-8-sig')))
    out, tot_n, tot_miss = [], 0, 0
    for r in rows:
        m = re.search(r'arxiv\.org/abs/(\S+)', r['link']); fn = f"{d}/fulltext/{m.group(1) if m else r['rid']}.txt"
        if not os.path.exists(fn): continue
        text = open(fn, encoding='utf-8').read().replace(' ', '').replace(',', '')
        nums = [n for n in NUM.findall(LOC.sub(' ', r['key_result_with_location'])) if len(n.replace('.', '')) >= 2]
        miss = [n for n in nums if n.replace(',', '') not in text]
        tot_n += len(nums); tot_miss += len(miss)
        if miss: out.append([r['rid'], r['link'].split('/')[-1], ' '.join(miss), r['key_result_with_location']])
    with open(f'{d}/number_check.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['rid', 'id', 'numbers_not_found', 'key_result']); w.writerows(out)
    print(f'numbers checked {tot_n}, not found verbatim {tot_miss}, in {len(out)} papers')
    for o in out: print(o[0], o[1], '| missing:', o[2])

if __name__ == '__main__':
    main(sys.argv[1])
