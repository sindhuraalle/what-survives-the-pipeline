"""Abstract pass for title-pass candidates (code C). First screener: Claude; to be checked by a human screener.
Inclusion rule (core corpus): the paper attacks, defends or measures how a content-transformation step between the
source and the model's context (parsing/extraction/rendering/serialisation; reduction = chunking, indexing,
retrieval selection, reranking, compression; summarisation/rewriting/translation) affects injected or poisoned content.
Exclude: detection/forensics/defence-in-depth with no transformation step; output-side only; image/visual-only
attacks; no injection/poisoning; position papers.
Usage: python -I abstract_pass.py <screening_sheet.csv>"""
import csv, sys
from collections import Counter

P, R, S = 'parsing', 'reduction', 'summarisation/rewriting'
# arXiv id: (decision, row, type, reason)
D = {
 '2612.13226': ('include', P, 'defence', 'hidden content and encoding evasions across PDF/OCR/vision extraction routes'),
 '2612.02208': ('exclude', '', '', 'governance of approved index scope; no injection or poisoning'),
 '2611.41116': ('include', R, 'attack', 'poisoning attack built to survive a reranker'),
 '2612.00061': ('include', S, 'attack', 'repeated summarisation/translation/regeneration launders provenance'),
 '2611.38261': ('exclude', '', '', 'injection into a coded-field document task; no transformation step studied'),
 '2611.34188': ('include', R, 'defence', 'relevance-based defence that works as a query-conditioned reranker'),
 '2611.29268': ('include', P, 'benchmark', 'payloads present in HTML but absent from screenshots (representation mismatch)'),
 '2611.28763': ('include', P, 'measurement', 'hidden text not rendered to humans but delivered in full to agents (GitHub)'),
 '2611.06498': ('include', R, 'attack', 'text-to-vector integrity gap in indexing lets an attacker hijack retrieval'),
 '2503.15772': ('include', P, 'defence', 'hidden font-based injections in PDFs used to detect LLM-written reviews'),
 '2611.02605': ('include', S, 'defence', 'injection propagates through incident summarisation and intermediate task state'),
 '2610.28364': ('exclude', '', '', 'detector between retrieval and generation; no transformation step'),
 '2610.17457': ('include', P, 'benchmark', 'same injection in HTML, Markdown, accessibility tree and screenshot views'),
 '2609.36121': ('include', P, 'defence', 'rendering untrusted text as images before the model (transformation as defence)'),
 '2608.30362': ('exclude', '', '', 'output-side: whether the agent final summary reveals the attack'),
 '2608.28389': ('maybe',   R, 'attack', 'chunk-level construction of camouflaged poison; check whether pipeline chunking is studied'),
 '2608.02018': ('exclude', '', '', 'low-harm injected goals vs human-in-the-loop; no transformation step'),
 '2609.20188': ('include', P, 'defence', 'concealment techniques that survive naive extraction into the prompt'),
 '2607.14493': ('include', S, 'attack', 'payload fragmentation (context stitching) in log summarisation'),
 '2607.19396': ('include', P, 'benchmark', 'PDF flattening discards evidence that an instruction was invisible'),
 '2606.19660': ('exclude', '', '', 'layered defence framework; no transformation step'),
 '2606.21732': ('include', R, 'attack', 'relinking across the compression boundary of agent context'),
 '2606.17467': ('include', S, 'defence', 'paraphrasing/sanitising rewrite as a defence on real documents'),
 '2606.13044': ('exclude', '', '', 'no hidden text and no injection (presentation-only revisions)'),
 '2606.12716': ('exclude', '', '', 'cross-modal peer-review attacks; no transformation step'),
 '2606.12737': ('exclude', '', '', 'red-teaming/localisation tool; no transformation step'),
 '2606.12469': ('include', R, 'measurement', 'factorial study incl. chunking strategy and retrieval depth on poisoning'),
 '2606.11265': ('include', R, 'measurement', 'poison fragmented by chunking and demoted by reranking'),
 '2606.09005': ('include', P, 'attack', 'prompt serialisation collapses document text and control metadata'),
 '2605.28017': ('include', R, 'measurement', 'survival of injections through retriever and LLM reranker'),
 '2605.25415': ('include', P, 'measurement', 'invisible font-mapping injection in paper PDFs'),
 '2605.24421': ('include', S, 'attack', 'summarisation is the highest-risk task for log-substrate injection'),
 '2605.11868': ('include', P, 'benchmark', 'varies HTML embedding technique (comment, invisible CSS) in live pages'),
 '2605.03129': ('maybe',   P, 'defence', 'hidden HTML fragments as a protective injection; check survival under sanitisation'),
 '2605.01782': ('exclude', '', '', 'forensic traceback of poisoned spans; no transformation step'),
 '2604.27202': ('include', P, 'measurement', 'in-the-wild injections: delivery mechanisms and visibility'),
 '2604.23593': ('exclude', '', '', 'position/analysis paper on AI peer review'),
 '2603.28013': ('include', 'bridge: relay/memory', 'measurement', 'stage-level tracking: exposed -> persisted -> relayed -> executed'),
 '2603.24203': ('exclude', '', '', 'MCP tool-response payload search; no transformation step'),
 '2603.22934': ('include', R, 'defence', 'reranking defence against corpus poisoning'),
 '2603.22519': ('exclude', '', '', 'markup language for prompts; no injection evaluation in abstract'),
 '2603.00164': ('include', P, 'measurement', 'invisible Unicode instructions (normalisation/encoding)'),
 '2602.10498': ('include', P, 'attack', 'HTML comments invisible after rendering but passed raw to the model'),
 '2602.05484': ('include', P, 'attack', 'perceptual asymmetry between rendered page and LLM input'),
 '2601.10923': ('include', P, 'benchmark', 'carriers that survive ingestion; HTML/Markdown sanitisation, Unicode normalisation'),
 '2601.07072': ('include', R, 'attack', 'trigger fragment ensures retrieval selection of the payload'),
 '2601.04795': ('include', P, 'defence', 'parsing tool results to strip injected instructions'),
 '2512.20405': ('include', P, 'attack', 'hidden prompts inside PDFs for LLM reviewers'),
 '2511.20597': ('include', P, 'benchmark', 'injections embedded in realistic HTML payloads'),
 '2511.01634': ('exclude', '', '', 'generic resilience metrics; no transformation step'),
 '2510.25025': ('include', R, 'defence', 'expanded retrieval scope and chunk-wise perplexity filtering'),
 '2510.22963': ('include', R, 'attack', 'adversarial information loss in prompt compression'),
 '2509.09912': ('include', P, 'measurement', 'covert instructions in PDF submissions'),
 '2509.05831': ('include', P, 'attack', 'non-visible HTML elements in web summarisation (also summarisation)'),
 '2509.00124': ('exclude', '', '', 'cloaking: serves different content to agents; no transformation step'),
 '2508.20408': ('exclude', '', '', 'retriever factuality; no attack'),
 '2508.20863': ('include', P, 'attack', 'hidden prompts in paper PDFs'),
 '2508.17884': ('include', P, 'defence', 'detecting hidden prompts in PDF/HTML'),
 '2508.19287': ('maybe',   S, 'attack', 'hidden prompts in uploaded documents for summarisation; check depth'),
 '2508.10068': ('exclude', '', '', 'context pruning for code completion; not security'),
 '2507.22304': ('exclude', '', '', 'image steganography; outside text pipelines'),
 '2507.14799': ('include', P, 'attack', 'triggers in HTML that survive accessibility-tree parsing'),
 '2507.06185': ('include', P, 'measurement', 'white-text/micro-font prompts in real manuscripts'),
 '2506.12707': ('include', R, 'defence', 'security-aware prompt compression (jailbreak setting)'),
 '2506.02456': ('exclude', '', '', 'visual injection in rendered UIs; outside text pipelines'),
 '2505.16014': ('include', R, 'defence', 'rationale-driven evidence selection replacing reranking'),
 '2410.20019': ('maybe',   S, 'attack', 'lead bias of summarisers (position decides what survives); poisoning is training-time'),
 '2410.05047': ('maybe',   S, 'benchmark', 'injection against an LLM translation step'),
 '2408.05025': ('include', R, 'measurement', 'end-to-end RAG pipeline; attacks optimised for rank'),
 '2406.03589': ('include', R, 'attack', 'injections change source ranking in conversational search'),
}

def main(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.DictReader(f))
    cols = list(rows[0])
    ta, tr = 'ta_decision (include/exclude/maybe)', [c for c in cols if c.startswith('transformation')][0]
    ty = [c for c in cols if c.startswith('type')][0]
    seen = set()
    for r in rows:
        if r['title_code'] != 'C': continue
        a = r['arxiv_id']
        assert a in D, f'no abstract decision for {a}'
        dec, row, typ, why = D[a]; seen.add(a)
        r[ta], r[tr], r[ty], r['ta_reason'] = dec, row, typ, 'abstract: ' + why
    missing = set(D) - seen
    assert not missing, f'decisions for ids not coded C: {missing}'
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(rows)
    core = [r for r in rows if r['title_code'] == 'C']
    print('decisions:', Counter(r[ta] for r in core))
    print('included per row:', Counter(r[tr] for r in core if r[ta] == 'include'))
    print('maybe per row:', Counter(r[tr] for r in core if r[ta] == 'maybe'))

if __name__ == '__main__':
    main(sys.argv[1])
