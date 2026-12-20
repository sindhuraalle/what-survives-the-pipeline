"""Merge extraction JSON lines (screening/extraction_raw/*.jsonl) into screening/extraction_sheet.csv.
Records are matched to the reading list by arXiv id, DOI, or exact title. A later batch overwrites an earlier record
for the same paper. Usage: python -I merge_extractions.py <screening_dir>"""
import csv, glob, json, os, re, sys

FIELDS = ['rid', 'status', 'title', 'link', 'venue_year', 'peer_reviewed', 'type', 'transformation_row', 'specific_step',
          'payload_effect', 'mechanism', 'attacker_knowledge', 'defence_mechanism', 'adaptive_attack', 'utility_cost',
          'eval_setting', 'models', 'datasets', 'key_result_with_location', 'code', 'read', 'notes', 'source_title', 'source_file']
# records whose reading-list title is a garbled reference string: true title -> rid
ALIASES = {'Manipulating Large Language Models to Increase Product Visibility': 'B124'}  # arXiv 2404.07981
norm = lambda t: re.sub(r'[^a-z0-9]', '', (t or '').lower())

# Audit additions (reading_list_add.csv) are extracted in ad*.jsonl files that carry the rid; they are matched on rid.
# Read labels written before PROMPT.md step 3b (ad01-ad04) where only appendices were left unread:
RELABEL = {**{r: 'full text (appendices skimmed)' for r in
              ('A16', 'A28', 'A31', 'A39', 'A43', 'A48', 'A51', 'A52', 'A59', 'A61', 'A85', 'A100')},
           # A67/A72/A74: ad01-ad04 readers; A215 (ad37), N168/N172 (ad39), N395/N574/N608 (ad40): readers' own audit
           # answers say the main body was read but appendices were not, against a label of "appendices skimmed"
           **{r: 'full text (appendices not read)' for r in ('A67', 'A72', 'A74', 'A215', 'N168', 'N172', 'N395', 'N574', 'N608')}}
FIELD_FIX = {'A177': {'models': lambda v: v + ', Grok-3' if 'Grok' not in v else v}}  # reader: Grok-3 used but not listed

def main(d):
    rl = list(csv.DictReader(open(f'{d}/reading_list.csv', encoding='utf-8-sig')))
    add = list(csv.DictReader(open(f'{d}/reading_list_add.csv', encoding='utf-8-sig'))) if os.path.exists(f'{d}/reading_list_add.csv') else []
    dropped = {r['rid'] for r in csv.DictReader(open(f'{d}/additions_dropped.csv', encoding='utf-8-sig'))} if add else set()
    add_row = {r['rid']: r for r in add if r['rid'] not in dropped}
    assert not set(add_row) & {r['rid'] for r in rl}, 'addition rid clashes with the original list'
    skipped = []
    by_key = {}
    for r in rl:
        m = re.search(r'arxiv\.org/abs/(\S+)', r['link'])
        if r['link']: by_key[m.group(1) if m else r['link']] = r
        by_key[norm(r['title'])] = r
    rid_row = {r['rid']: r for r in rl}
    for t, rid in ALIASES.items(): by_key[norm(t)] = rid_row[rid]
    recs, unmatched = {}, []
    for fn in sorted(glob.glob(f'{d}/extraction_raw/*.jsonl')):  # sorted: ad34 comes after ad16 and replaces it
        is_add = os.path.basename(fn).startswith('ad')
        for line in open(fn, encoding='utf-8-sig'):
            if not line.strip(): continue
            j = json.loads(line)
            if is_add:
                rid = j.get('rid', '')
                if rid in dropped: skipped.append((os.path.basename(fn), rid)); continue
                r = add_row.get(rid)
                if not r: unmatched.append((os.path.basename(fn), rid, j.get('title', '')[:60])); continue
            else:
                key = j.get('arxiv_id') or j.get('doi') or ''
                r = (key and (by_key.get(key) or by_key.get(f'https://doi.org/{key}'))) or by_key.get(norm(j.get('title')))
            if not r: unmatched.append((os.path.basename(fn), key, j.get('title', '')[:60])); continue
            row = {k: (', '.join(v) if isinstance(v, list) else v) for k, v in j.items() if k in FIELDS}
            vy = j.get('venue_year', '')
            row.update(source_title=j.get('title', ''), source_file=os.path.basename(fn), rid=r['rid'], status=r['status'], title=r['title'], link=r['link'], transformation_row=r['row'],
                       peer_reviewed='no' if vy.lower().startswith('preprint') else ('yes' if vy else ''))
            if is_add:
                row.update(scope=j.get('scope', ''), reader_row=j.get('row', ''), source_list='addition')
                if r['rid'] in RELABEL and not os.path.basename(fn).startswith('ad43'): row['read'] = RELABEL[r['rid']]
                for k, fx in FIELD_FIX.get(r['rid'], {}).items(): row[k] = fx(row.get(k, ''))
            else: row['source_list'] = 'original'
            recs[r['rid']] = row
    with open(f'{d}/extraction_sheet.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, fieldnames=FIELDS + ['scope', 'reader_row', 'source_list'], extrasaction='ignore'); w.writeheader()
        for r in rl + list(add_row.values()):
            if r['rid'] in recs: w.writerow(recs[r['rid']])
    n_add = sum(1 for r in add_row if r in recs)
    print('extracted:', len(recs) - n_add, 'of', len(rl), 'original;', n_add, 'of', len(add_row), 'additions',
          '| skipped (dropped duplicates):', skipped, '| unmatched:', unmatched)

if __name__ == '__main__':
    main(sys.argv[1])
