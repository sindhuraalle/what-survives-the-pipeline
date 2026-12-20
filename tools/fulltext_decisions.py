"""Full-text eligibility decisions (proposed; author to confirm) and the resulting corpus counts.
Rule: include if the paper measures what an in-scope transformation step (parsing/extraction/rendering; retrieval selection,
reranking, filtering, compression; summarisation/rewriting/translation; agent relay; memory writing) does to an injected
or poisoned payload. Included papers where the payload goes straight into the prompt become 'supporting' (cited as
evidence that a carrier reaches the model, not counted as transformation evidence).
Usage: python -I fulltext_decisions.py <screening_dir>  -> <dir>/fulltext_decisions.csv"""
import csv, sys
from collections import Counter

P, R, S, BR = 'parsing', 'reduction', 'summarisation/rewriting', 'bridge: relay/memory'
MAYBE = {  # rid: (decision, row, reason)
    'B52': ('exclude', '', 'model-level defences; payload placed directly in prompt'),
    'A306': ('include', BR, 'measures payload fate through memory writing/consolidation'),
    'A172': ('include', P, 'hidden HTML fragment survival: raw HTML vs LLM sanitiser'),
    'B495': ('exclude', '', 'parses model output for a guardrail; not untrusted-context transformation'),
    'B526': ('exclude', '', 'guard prompt template; no transformation of the payload'),
    'S20': ('include', P, 'tool-result carrier representation changes injection outcome'),
    'S204': ('exclude', '', 'Unicode prompts sent directly to the model'),
    'A79': ('include', R, 'poison survival through retrieval and seven filtering defences'),
    'B17': ('include', R, 'admission filters on retrieved candidates; miss rates'),
    'B236': ('exclude', '', 'LLM-as-a-judge over responses; not context assembly'),
    'B343': ('include', R, 'web search source selection of an attacker page'),
    'B492': ('exclude', '', 'user jailbreaks (GCG, AutoDAN), not injection in untrusted content'),
    'B527': ('include', R, 'injected evidence survives merge and dense reranking'),
    'B528': ('include', R, 'injected sentences vs adversarially trained retriever'),
    'B56': ('include', R, 'listwise LLM ranking of injected product descriptions'),
    'B59': ('include', P, 'carrier survival through web_fetch Markdown conversion'),
    'B6': ('include', R, 'perturbed document survival through dense retrieval'),
    'S147': ('include', R, 'retrieval middleware filter removes poisoned passages'),
    'S77': ('include', R, 'retrieval-time firewall rewrites instruction spans'),
    'A267': ('exclude', '', 'no transformation step studied'),
    'A307': ('include', S, 'perturbed sentence inclusion through abstractive summarisation'),
    'A311': ('include', S, 'injection executed instead of translated in LLM translation'),
    'S122': ('include', S, 'document-processing pipeline with input-side sanitisation'),
    # decided from abstract only (no open full text)
    'B346': ('include', R, 'abstract: checks on retrieved content before the LLM (MCP RAG)'),
    'B406': ('include', R, 'abstract: evaluates filtering/rewriting/retrieval defences in RAG; qualitative'),
    'S171': ('include', P, 'abstract: survival of HTML obfuscation/hidden content through LLM scraping'),
    'S50': ('exclude', '', 'abstract: payload sent directly to the model'),
    'B550': ('include', R, 'abstract: citation-channel poisoning survives the RAG pipeline'),
    'S154': ('include', R, 'abstract: ingestion-time admission control before indexing'),
    'S59': ('include', R, 'abstract: poisoned corpora through retrieval and reranking'),
    'S225': ('not retrieved', '', 'no full text or abstract found'),
    'B278': ('not retrieved', '', 'reference-list entry; no record found'),
    'B30': ('not retrieved', '', 'reference-list entry; no record found'),
}
SUPPORTING = {'A161', 'A208', 'A216', 'A255', 'A282', 'B34', 'B497', 'A10', 'B124'}  # included, but direct-to-generator
INCLUDE_OVERRIDE = {
    'B553': ('exclude', '', 'abstract: attacker controls the user query, not untrusted content'),
    'B285': ('not retrieved', '', 'reference-list entry; no record found'),
}

# Audit additions (reading_list_add.csv): the decision is the full-text reader's scope call (include / background /
# exclude / maybe), with these settled borderlines (extract_batches/FLAGS.md):
ADD_OVERRIDE = {
    'A138': ('background', '', 'sabotage through a replaced agent role prompt; no injected content'),
    'A184': ('background', '', 'misleading memories are pre-seeded, not injected through a channel'),
    'N228': ('background', '', 'constructed planted errors, not adversarial injection'),
    'N878': ('background', '', 'mainly an authorisation study; the relay-rewriting contrast is inconclusive'),
    # snowball-2 records first set aside by the keyword/year filter, screened 20 Dec 2026 (snowball2_unscreened_decisions.csv)
    'N1177': ('background', '', 'attacker edits the built GraphRAG index directly; outside the content-only threat model'),
}
# no-text records that are section headings, captions, sentence fragments, standards or tool documentation
NOT_REPORT = {'B14', 'B31', 'B33', 'B279', 'B280', 'B284', 'N207', 'N292', 'N326', 'N404', 'N724', 'N725', 'N744', 'N747',
              'N769', 'N837', 'N863', 'N864', 'N1003', 'N1022', 'N1029', 'N1087', 'N1151'}
ROWS = {'parsing': P, 'reduction': R, 'summarisation/rewriting': S, 'bridge': BR}

def additions(d, ex):
    add = list(csv.DictReader(open(f'{d}/reading_list_add.csv', encoding='utf-8-sig')))
    dropped = {r['rid'] for r in csv.DictReader(open(f'{d}/additions_dropped.csv', encoding='utf-8-sig'))}
    out = []
    for r in add:
        if r['rid'] in dropped: continue
        e = ex.get(r['rid'])
        if r['rid'] in ADD_OVERRIDE: dec, row, why = ADD_OVERRIDE[r['rid']]
        elif e:
            sc = e['scope'].strip(); dec = sc.split(':')[0].strip().lower(); why = sc.split(':', 1)[1].strip() if ':' in sc else ''
            if dec not in ('include', 'background', 'exclude', 'maybe'): raise ValueError(f"{r['rid']} scope '{sc[:40]}'")
            rr = (e['reader_row'] or r['row']).split(':')[0].strip()
            row = ROWS.get(rr, rr) if dec == 'include' else ''
            if dec == 'maybe': why = 'abstract too vague to decide: ' + why
        elif r['rid'] in NOT_REPORT: dec, row, why = 'not a research report', '', 'heading, caption or fragment from a reference list'
        else: dec, row, why = 'not retrieved', '', 'no full text or abstract found'
        basis = ('abstract' if e['read'].startswith('abstract') else 'full text') if e else 'none'
        out.append([r['rid'], r['status'], dec, row, basis, why, r['title'][:100], 'addition'])
    return out

def main(d):
    rl = list(csv.DictReader(open(f'{d}/reading_list.csv', encoding='utf-8-sig')))
    sheet = {r['rid']: r for r in csv.DictReader(open(f'{d}/extraction_sheet.csv', encoding='utf-8-sig'))}
    ex = {k: r['read'] for k, r in sheet.items()}
    out = []
    for r in rl:
        if r['status'] == 'maybe':
            dec, row, why = MAYBE.get(r['rid'], ('maybe', r['row'], 'no full text available'))
        elif r['rid'] in INCLUDE_OVERRIDE:
            dec, row, why = INCLUDE_OVERRIDE[r['rid']]
        elif r['rid'] in SUPPORTING:
            dec, row, why = 'supporting', r['row'], 'included, but payload goes directly to the model'
        else:
            dec, row, why = 'include', r['row'], 'screening include'
        basis = 'abstract' if ex.get(r['rid'], '').startswith('abstract') else ('full text' if r['rid'] in ex else 'none')
        out.append([r['rid'], r['status'], dec, row, basis, why, r['title'][:100], 'original'])
    out += additions(d, sheet)
    with open(f'{d}/fulltext_decisions.csv', 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f); w.writerow(['rid', 'screening', 'fulltext_decision', 'row', 'evidence_basis', 'reason', 'title', 'list']); w.writerows(out)
    for name, sub in (('original', [o for o in out if o[7] == 'original']), ('additions', [o for o in out if o[7] == 'addition']), ('all', out)):
        print(f'== {name} ({len(sub)}):', dict(Counter(o[2] for o in sub)))
        print('   core include by row:', dict(Counter(o[3].split(':')[0] for o in sub if o[2] == 'include')))
        print('   core include by evidence basis:', dict(Counter(o[4] for o in sub if o[2] == 'include')))

if __name__ == '__main__':
    main(sys.argv[1])
