"""Cross-file invariant checks for the survey pipeline. Prints every failure; exit code 1 if any.
Usage: python -I audit_consistency.py <screening_dir>"""
import csv, difflib, json, glob, re, sys
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding='utf-8')
norm = lambda t: re.sub(r'[^a-z0-9 ]', '', (t or '').lower()).strip()
EFFECTS = {'removed', 'attenuated', 'preserved', 'amplified', 'recombined', 'persisted', 'mixed', 'not'}
fails = []
def fail(check, msg): fails.append((check, msg))

def load(p): return list(csv.DictReader(open(p, encoding='utf-8-sig')))

# checked by hand against the text file's own header (15 Dec 2026): same paper, so the title differences are expected
TITLE_OK = {'S131', 'S143', 'N6', 'N624',  # retitled in a later arXiv version
            'S115', 'S174', 'B425', 'N38', 'N46', 'N107', 'N885',  # reader wrote the system name or a short title
            'S12'}  # list title in Ukrainian; paper text in English
NOT_DUP = {('S197', 'N11')}  # different papers (attack vs defence) with similar titles

def main(d):
    rl0, ex, fd, fin = (load(f'{d}/{n}.csv') for n in ('reading_list', 'extraction_sheet', 'fulltext_decisions', 'final_decisions'))
    dropped = {r['rid'] for r in load(f'{d}/additions_dropped.csv')}
    add = [r for r in load(f'{d}/reading_list_add.csv') if r['rid'] not in dropped]
    rl = rl0 + add  # original reading list plus audit additions
    RL = {r['rid']: r for r in rl}
    # 1. every file covers the same records
    if Counter(r['rid'] for r in rl).most_common(1)[0][1] > 1: fail('unique', 'duplicate rid in reading lists')
    if {r['rid'] for r in fd} != set(RL): fail('coverage', 'fulltext_decisions rids != reading list rids')
    stray = {r['rid'] for r in ex} - set(RL)
    if stray: fail('coverage', f'extraction rids not in reading list: {stray}')
    fin_ok = {r['rid'] for r in fin if r['decision'] in ('include', 'maybe')}
    RL0 = {r['rid'] for r in rl0}; seeds = {r for r in RL0 if r.startswith('L')}
    if fin_ok != RL0 - seeds: fail('coverage', f'final_decisions include/maybe vs reading list differ: {sorted(fin_ok ^ (RL0 - seeds))[:10]}')
    aud = {r['rid'] for r in load(f'{d}/audit_additions.csv')}
    if {r['rid'] for r in add} - aud: fail('coverage', f"additions not in audit_additions: {sorted({r['rid'] for r in add} - aud)[:10]}")
    # 2. extracted title matches the reading-list title
    for r in ex:  # title the reader wrote vs the title of the record it was merged into
        if r['rid'] in TITLE_OK: continue
        a, b = norm(r['source_title']), norm(RL[r['rid']]['title'])
        if a != b and not (a.startswith(b) or b.startswith(a)) and difflib.SequenceMatcher(None, a, b).ratio() < 0.6:
            fail('title-match', f"{r['rid']} ({r['source_file']}): extracted '{r['source_title'][:45]}' vs list '{RL[r['rid']]['title'][:45]}'")
    # 3. raw extraction titles: does each raw record's own title match the record it was merged into?
    sheet = {r['rid']: r for r in ex}
    for f in sorted(glob.glob(f'{d}/extraction_raw/*.jsonl')):
        for l in open(f, encoding='utf-8'):
            if not l.strip(): continue
            j = json.loads(l); t = norm(j.get('title'))
            hits = [rid for rid, r in RL.items() if difflib.SequenceMatcher(None, t, norm(r['title'])).ratio() > 0.85]
            if len(hits) > 1: fail('ambiguous-title', f"{f[-11:]} '{j.get('title','')[:50]}' matches {hits}")
    # 4. duplicates inside the reading list (same arXiv id, DOI, or near-identical title)
    keys = defaultdict(list)
    for r in rl:
        if r['link']: keys[r['link']].append(r['rid'])
    for k, v in keys.items():
        if len(v) > 1: fail('duplicate', f'same link {k}: {v}')
    items = list(RL.items())
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            s = difflib.SequenceMatcher(None, norm(items[i][1]['title']), norm(items[j][1]['title'])).ratio()
            if s > 0.75 and (items[i][0], items[j][0]) not in NOT_DUP and (items[j][0], items[i][0]) not in NOT_DUP: fail('near-duplicate', f'{items[i][0]} ~ {items[j][0]} ({s:.2f}): {items[i][1]["title"][:60]}')
    # 5. field values are in their allowed sets
    for r in ex:
        e = r['payload_effect'].split(':')[0].split()[0].lower() if r['payload_effect'].strip() else ''
        if e not in EFFECTS: fail('label', f"{r['rid']} payload_effect '{r['payload_effect'][:40]}'")
        if r['adaptive_attack'].split()[0].lower().strip('.:,') not in ('yes', 'no', 'n/a', 'not'): fail('label', f"{r['rid']} adaptive '{r['adaptive_attack'][:30]}'")
        if r['read'].startswith('abstract') and re.search(r'\b(Table|Sec\.?|Fig\.?)\s*\d', r['key_result_with_location']):
            fail('abstract-location', f"{r['rid']} abstract-only record cites a table/section")
    # 6. every core include and supporting record has an extraction
    for r in fd:
        if r['fulltext_decision'] in ('include', 'supporting') and r['rid'] not in sheet: fail('missing-extraction', r['rid'])
    for c, m in fails: print(f'[{c}] {m}')
    print(f'\n{len(fails)} failures |', dict(Counter(c for c, _ in fails)))
    sys.exit(1 if fails else 0)

if __name__ == '__main__':
    main(sys.argv[1])
