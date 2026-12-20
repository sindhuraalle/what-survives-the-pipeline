"""Check a synthesis draft against the evidence: every cited [rid] must be a core include of the given row, and every
number in a sentence that cites papers must appear in those papers' extracted fields (or, for paper counts and our own
test, in TABLES.md / the experiment summaries).
Usage: python -I check_draft.py <survey_dir> <draft.md> <row: parsing|reduction|summarisation|bridge> [--allow-other-rows]"""
import csv, glob, os, re, sys

sys.stdout.reconfigure(encoding='utf-8')
NUM = re.compile(r'(?<![\w.])\d+(?:[.,]\d+)*%?')

def main(base, draft, row, *flags):
    T = {r['rid']: r for r in csv.DictReader(open(f'{base}/synthesis/T3_evidence_{row}.csv', encoding='utf-8-sig'))}
    allrows = {}
    for f in glob.glob(f'{base}/synthesis/T3_evidence_*.csv'):
        for r in csv.DictReader(open(f, encoding='utf-8-sig')): allrows[r['rid']] = r
    side = open(f'{base}/synthesis/TABLES.md', encoding='utf-8').read()
    for f in glob.glob(f'{base}/experiment/results/*summary*.csv') + glob.glob(f'{base}/experiment/results/parsing_matrix.csv'):
        side += open(f, encoding='utf-8-sig').read()
    text = open(draft, encoding='utf-8').read()
    body = re.sub(r'^\s*\|.*\|\s*$', '', text, flags=re.M)  # tables checked separately against TABLES.md
    bad_cite, bad_num, cited = [], [], set()
    for sent in re.split(r'(?<=[.;:])\s+(?=[A-Z(\[])', body):
        rids = [x.strip() for c in re.findall(r'\[([A-Z]\d+(?:\s*[;,]\s*[A-Z]\d+)*)\]', sent) for x in re.split(r'[;,]', c)]
        for r in rids:
            cited.add(r)
            if r not in T and not ('--allow-other-rows' in flags and r in allrows): bad_cite.append(r)
        if not rids: continue
        src = ' '.join(' '.join(allrows.get(r, {}).get(k, '') for k in ('key_result_with_location', 'specific_step', 'mechanism', 'utility_cost', 'title', 'defence_mechanism')) for r in rids)
        src_n = src.replace(',', '')
        for n in NUM.findall(re.sub(r'\[[^\]]*\]', '', sent)):
            v = n.rstrip('%').replace(',', '')
            if len(v.replace('.', '')) < 2 and '.' not in v: continue  # single digits (section numbers, small counts) skipped
            if v not in src_n and v not in side.replace(',', ''): bad_num.append((n, rids, sent.strip()[:140]))
    print(f'{draft}: {len(cited)} distinct rids cited; {len(text.split())} words')
    print('citations not in this row:', sorted(set(bad_cite)) or 'none')
    print(f'numbers not found in the cited papers\' fields or the count tables: {len(bad_num)}')
    for b in bad_num: print('  ', b)
    uncited = sorted(set(T) - cited)
    print(f'row papers never cited: {len(uncited)} of {len(T)}')

if __name__ == '__main__':
    main(*sys.argv[1:])
