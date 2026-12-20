"""Build the public data release for the survey.

Usage: python -I tools/make_release.py <survey_dir> <out_dir>

Copies screening records and decisions, the extraction sheet, synthesis tables, the survival-test code and
results, and the pipeline scripts. Abstract columns are dropped (abstracts belong to their publishers or to
Semantic Scholar's sources), and no full text, PDF or abstract batch file is copied.
"""
import csv, glob, os, shutil, sys

csv.field_size_limit(10**9)
S, OUT = sys.argv[1], sys.argv[2]
if os.path.exists(OUT):
    sys.exit(f'{OUT} exists; remove it first')
DROP = {'abstract'}
log = []


def dst(rel):
    p = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def copy(src, rel):
    shutil.copyfile(os.path.join(S, src), dst(rel)); log.append(rel)


def table(srcs, rel, add_file_col=False):
    """Copy one or more CSVs to rel, dropping abstract columns; several sources are concatenated."""
    rows, cols = [], []
    for src in srcs:
        with open(os.path.join(S, src), encoding='utf-8-sig', newline='') as fh:
            r = csv.DictReader(fh)
            for c in r.fieldnames:
                if c not in cols and c.lower() not in DROP:
                    cols.append(c)
            for row in r:
                if add_file_col:
                    row['batch'] = os.path.splitext(os.path.basename(src))[0]
                rows.append(row)
    if add_file_col:
        cols.append('batch')
    with open(dst(rel), 'w', encoding='utf-8', newline='') as fh:
        w = csv.DictWriter(fh, cols, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
    log.append(f'{rel} ({len(rows)} rows)')


sc = 'screening'
# protocol
copy(f'{sc}/recheck/RECHECK_RULE.md', 'protocol/screening_rule.md')
copy(f'{sc}/EXTRACTION_GUIDE.md', 'protocol/extraction_guide.md')
copy(f'{sc}/extract_batches/PROMPT.md', 'protocol/extraction_prompt.md')
copy(f'{sc}/extract_batches/FLAGS.md', 'protocol/extraction_flags.md')
table([f'{sc}/search_log.csv'], 'protocol/search_log.csv')
# records identified
table([f'{sc}/screening_sheet.csv'], 'screening/records/arxiv_records.csv')
table([f'{sc}/other_db_hits.csv'], 'screening/records/semantic_scholar_records.csv')
table([f'{sc}/snowball_hits.csv'], 'screening/records/snowball1_records.csv')
table([f'{sc}/snowball2_all.csv'], 'screening/records/snowball2_records.csv')
# decisions
table(sorted(glob.glob(os.path.join(S, sc, 'recheck', 'out_*.csv'))), 'screening/decisions/title_recheck_decisions.csv', True)
table(sorted(glob.glob(os.path.join(S, sc, 'recheck', 'sb2_out_*.csv'))), 'screening/decisions/snowball2_decisions.csv', True)
table([f'{sc}/snowball2_unscreened_decisions.csv'], 'screening/decisions/snowball2_filtered_decisions.csv')
for f in ['audit_additions', 'duplicates_check', 'duplicates_add', 'additions_dropped', 'reading_list', 'reading_list_add',
          'fulltext_decisions', 'final_decisions']:
    table([f'{sc}/{f}.csv'], f'screening/decisions/{f}.csv')
# second (blind) screening
for src, rel in [('second_screen_blind', 'first_pass_pilot_second_screener'), ('second_screen_key', 'first_pass_pilot_key'),
                 ('second_screen_disagreements', 'first_pass_pilot_disagreements'),
                 ('second_screen_blind_r2', 'first_pass_second_screener'), ('second_screen_key_r2', 'first_pass_key'),
                 ('second_screen_disagreements_r2', 'first_pass_disagreements')]:
    table([f'{sc}/{src}.csv'], f'screening/second_screening/{rel}.csv')
table(sorted(glob.glob(os.path.join(S, sc, 'recheck', 'sec_out_*.csv'))), 'screening/second_screening/audit_second_screener.csv', True)
table([f'{sc}/recheck/sec_key.csv'], 'screening/second_screening/audit_key.csv')
table([f'{sc}/recheck/sec_disagreements.csv'], 'screening/second_screening/audit_disagreements.csv')
# extraction
table([f'{sc}/extraction_sheet.csv'], 'extraction/extraction_sheet.csv')
table([f'{sc}/number_check.csv'], 'extraction/number_check.csv')
for f in sorted(glob.glob(os.path.join(S, sc, 'extraction_raw', '*.jsonl'))):
    copy(os.path.relpath(f, S), f'extraction/raw_model_output/{os.path.basename(f)}')
# synthesis
for f in sorted(glob.glob(os.path.join(S, 'synthesis', 'T*.csv'))) + [os.path.join(S, 'synthesis', 'TABLES.md')]:
    copy(os.path.relpath(f, S), f'synthesis/{os.path.basename(f)}')
# survival tests
ex = 'experiment'
for f in sorted(glob.glob(os.path.join(S, ex, '*.py'))):
    copy(os.path.relpath(f, S), f'survival_tests/code/{os.path.basename(f)}')
for f in sorted(glob.glob(os.path.join(S, ex, 'colab', '*'))):
    if not f.endswith('.json'):
        copy(os.path.relpath(f, S), f'survival_tests/code/summarisation/{os.path.basename(f)}')
copy(f'{ex}/results/summ/summ_data.json', 'survival_tests/data/summ_data.json')
for f in sorted(glob.glob(os.path.join(S, ex, 'results', '*.csv'))):
    copy(os.path.relpath(f, S), f'survival_tests/results/{os.path.basename(f)}')
copy(f'{ex}/results/summ/summ_summary.csv', 'survival_tests/results/summarisation/summ_summary.csv')
for f in sorted(glob.glob(os.path.join(S, ex, 'results', 'summ', 'results', '*.csv'))):
    copy(os.path.relpath(f, S), f'survival_tests/results/summarisation/{os.path.basename(f)}')
# pipeline scripts
for f in sorted(glob.glob(os.path.join(S, 'tools', '*.py'))):
    if os.path.basename(f) != 'make_release.py' or True:
        copy(os.path.relpath(f, S), f'tools/{os.path.basename(f)}')

print('\n'.join(log))
n = sum(len(fs) for _, _, fs in os.walk(OUT))
size = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(OUT) for f in fs)
big = [(os.path.relpath(os.path.join(d, f), OUT), os.path.getsize(os.path.join(d, f))) for d, _, fs in os.walk(OUT) for f in fs
       if os.path.getsize(os.path.join(d, f)) > 20 * 2**20]
print(f'\n{n} files, {size / 2**20:.1f} MB; files over 20 MB: {big}')
