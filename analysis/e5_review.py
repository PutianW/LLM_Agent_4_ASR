"""E5: the review files for the sampled cases (analysis/e5_sample.py) with the pre-labels (exp/e5/prelabels.json).
Writes exp/e5/cases.tsv (UTF-8, tab-separated; '#' lines first give the run, the seed and the strata counts; the last
column, final_label, is empty for the reviewer) and exp/e5/review.html (one block per case with its audio, the
reference, h0, the agent's edits and checks, the tool calls and the pre-label). Both hold reference text and ConEC
content: they stay under exp/ and are never committed.
Usage: python -I analysis/e5_review.py
"""
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from eval import metrics as M  # noqa: E402
from scripts.runlib import manifest  # noqa: E402

E5 = ROOT / 'exp' / 'e5'
COLUMNS = ['case_id', 'stratum', 'substratum', 'utt_id', 'call', 't0', 't1', 'target', 'h0_words', 'relevant_edits',
           'evidence_ok', 'delta', 'ctc_ok', 'kept', 'prelim_label', 'confidence', 'reason', 'final_label']


def clean(x):
    return ' '.join(str(x).replace('\t', ' ').split())


def alone_text(p):
    """What one edit alone does to h0: entities fixed / broken, change in word errors."""
    eff = p['effect_alone']
    parts = (['fixes ' + ', '.join(eff['fixed'])] if eff['fixed'] else []) + \
        (['breaks ' + ', '.join(eff['broken'])] if eff['broken'] else []) + \
        ([f"word errors {eff['word_errors_change']:+d}"] if eff['word_errors_change'] else [])
    return '; '.join(parts) or 'no change in errors'


def edit_text(p):
    eff = p['effect_alone']
    parts = []
    if eff['fixed']:
        parts.append('fixes ' + ', '.join(eff['fixed']))
    if eff['broken']:
        parts.append('breaks ' + ', '.join(eff['broken']))
    if eff['word_errors_change']:
        parts.append(f"word errors {eff['word_errors_change']:+d}")
    alone = f" ({'; '.join(parts)})" if parts else ' (no change in errors)'
    return f"#{p['j']} [{p['w_start']}, {p['w_end']}) '{p['h0_words']}' -> '{p['replacement']}'{alone}"


def relevant(case):
    """The edits a reviewer judges: the removed one, the kept ones that harmed or fixed, or those at the target."""
    props = case['proposed_edits']
    if case['stratum'] == 'rejected':
        return [p for p in props if p['j'] == case.get('target_edit')]
    if case['stratum'] == 'harmful':
        bad = [p for p in props if p['kept'] and (p['effect_alone']['broken'] or p['effect_alone']['word_errors_change'] > 0)]
        return bad or [p for p in props if p['kept']]
    tgt = case.get('target', {})
    if case['stratum'] == 'correct':
        good = [p for p in props if p['kept'] and tgt.get('text') in p['effect_alone']['fixed']]
        return good or [p for p in props if p['kept']]
    return [p for p in props if p['j'] in tgt.get('hints', {}).get('proposals_overlapping', [])]


def main():
    meta = json.loads((E5 / 'sample.json').read_text(encoding='utf-8'))
    pre = {x['case_id']: x for x in json.loads((E5 / 'prelabels.json').read_text(encoding='utf-8'))['labels']}
    segs = {g['utt_id']: g for g in manifest(meta['split'])}
    cases = [json.loads((E5 / 'cases' / f"{c['case_id']}.json").read_text(encoding='utf-8')) for c in meta['cases']]
    counts = meta['counts']
    strata = (f"harmful {counts.get('harmful / entity broken', 0) + counts.get('harmful / segment worse', 0)} "
              f"(entity broken {counts.get('harmful / entity broken', 0)}, segment worse "
              f"{counts.get('harmful / segment worse', 0)}), missed {counts.get('missed / entity still wrong', 0)}, "
              f"rejected {counts.get('rejected / evidence rule', 0) + counts.get('rejected / CTC check', 0)} "
              f"(evidence rule {counts.get('rejected / evidence rule', 0)}, CTC check "
              f"{counts.get('rejected / CTC check', 0)}), correct {counts.get('correct / entity fixed', 0)}")
    pops = ', '.join(f'{k} {v}' for k, v in sorted(meta['populations'].items()))
    head = [f"# E5 sample of {meta['run']} ({meta['split']}), seed {meta['seed']}, {len(cases)} cases",
            f'# strata: {strata}',
            f'# populations: {pops}',
            '# prelim_label and reason: pre-labels (workflow wf_39fbb9fa-0b6, to be reviewed); final_label: the reviewer\'s',
            '# labels: missed error, wrong location, no correct candidate, wrong choice, over-trusting Whisper, injected '
            'distractor, loop or format failure (README E5); correct; rightly rejected; wrongly rejected']
    lines = head + ['\t'.join(COLUMNS)]
    for c in cases:
        rel, p = relevant(c), pre[c['case_id']]
        tgt = c.get('target')
        target = tgt['text'] + f" ({tgt['type']})" if tgt else ('; '.join(edit_text(x) for x in rel) or '-')
        row = [c['case_id'], c['stratum'], c['substratum'], c['utt_id'], c['call'], c['t0'], c['t1'], target,
               tgt['h0_words'] if tgt else '; '.join(x['h0_words'] for x in rel),
               '; '.join(edit_text(x) for x in rel) or 'none',
               '; '.join(str(x['evidence_ok']) for x in rel), '; '.join(str(x['delta']) for x in rel),
               '; '.join(str(x['ctc_ok']) for x in rel), '; '.join(str(x['kept']) for x in rel),
               p['label'], p['confidence'], p['reason'], '']
        lines.append('\t'.join(clean(x) for x in row))
    (E5 / 'cases.tsv').write_text('\n'.join(lines) + '\n', encoding='utf-8')

    esc = html.escape
    blocks, toc = [], []
    for c in cases:
        p, tgt = pre[c['case_id']], c.get('target')
        g = segs[c['utt_id']]
        hl = set()
        if tgt:
            ent = M.ref_norm(g)[1][tgt['k']][0]
            hl = set(range(ent['s'], ent['e']))
        ref = ' '.join(f"<mark>{esc(w + q)}</mark>" if i in hl else esc(w + q)
                       for i, (w, q) in enumerate(zip(g['words'], g['punct'])))
        span = set(range(*tgt['h0_span'])) if tgt and tgt.get('h0_span') else set()
        rel = {x['j'] for x in relevant(c)}
        for x in c['proposed_edits']:
            if x['j'] in rel:
                span |= set(range(x['w_start'], x['w_end']))
        h0 = ' '.join(f"<mark>{esc(t)}</mark>" if i in span else esc(t)
                      for i, t in enumerate(c['h0_numbered'].split()))
        rows = ''.join(
            f"<tr class='{'rel' if x['j'] in rel else ''}'><td>{x['j']}</td><td>[{x['w_start']}, {x['w_end']})</td>"
            f"<td>{esc(x['h0_words'])}</td><td>{esc(x['replacement'])}</td><td>{esc(str(x['agent_evidence']))}</td>"
            f"<td>{x['evidence_ok']}<br><small>{esc(str(x['evidence_words']))}</small></td><td>{x['delta']}</td>"
            f"<td>{x['ctc_ok']}</td><td>{x['kept']}</td><td>{esc(alone_text(x))}</td></tr>"
            for x in c['proposed_edits']) or "<tr><td colspan='10'>no edit proposed</td></tr>"
        ents = ''.join(f"<li>{esc(e['text'])} <small>({e['type']}, {e['group']}; h0 words {esc(e['h0_words'] or '-')}; "
                       f"h0 {e['correct_in_h0']}, final {e['correct_in_final']})</small></li>" for e in c['entities'])
        hints = (f"<p class='hints'><b>Hints:</b> {esc(json.dumps(tgt['hints']))}</p>" if tgt else '')
        tools = ''.join(f'<li>{esc(t)}</li>' for t in c['tool_calls']) or '<li>none</li>'
        alts = ''.join(f'<li>{esc(a)}</li>' for a in c['alternatives']) or '<li>none</li>'
        lab = f"<span class='lab'>{esc(p['label'])}</span> <small>({p['confidence']})</small>"
        toc.append(f"<tr><td><a href='#{c['case_id']}'>{c['case_id']}</a></td><td>{c['stratum']} / {c['substratum']}</td>"
                   f"<td>{esc(tgt['text']) if tgt else '-'}</td><td>{esc(p['label'])}</td><td>{p['confidence']}</td></tr>")
        blocks.append(f"""<section id="{c['case_id']}">
<h2>{c['case_id']} · {c['stratum']} / {c['substratum']} · {c['utt_id']} · {c['t0']:.2f}-{c['t1']:.2f} s</h2>
<audio controls preload="none" src="audio/{c['utt_id']}.wav"></audio>
<p><b>Pre-label:</b> {lab} — {esc(p['reason'])}</p>
{f"<p><b>Target entity:</b> <mark>{esc(tgt['text'])}</mark> ({tgt['type']}); h0 words: {esc(tgt['h0_words'])}</p>" if tgt else ''}
<p><b>Reference:</b> {ref}</p>
<p><b>h0</b> <small>(* low confidence or alternatives disagree)</small>: <span class="mono">{h0}</span></p>
<p><b>Final hypothesis:</b> {esc(c['final_hypothesis'])}</p>
<p><b>Word errors:</b> h0 {c['word_errors']['h0']}, final {c['word_errors']['final']} of {c['word_errors']['ref_words']};
agent abstained: {c['agent_abstained']}; contract problems: {esc(str(c['contract_problems']) or '-')}; tool calls: {c['n_tool_calls']}</p>
<details><summary>Entities ({len(c['entities'])}) and recognizer alternatives</summary><ul>{ents}</ul><ul>{alts}</ul></details>
<table><tr><th>#</th><th>span</th><th>h0 words</th><th>replacement</th><th>agent's evidence</th><th>evidence rule</th>
<th>delta</th><th>CTC check</th><th>kept</th><th>this edit alone</th></tr>{rows}</table>
<details open><summary>Tool calls</summary><ol>{tools}</ol></details>
{hints}
</section>""")
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>E5 review</title>
<style>
body{{font:14px/1.45 system-ui,sans-serif;margin:24px;max-width:1200px;color:#0b0b0b;background:#fcfcfb}}
h1{{font-size:20px}} h2{{font-size:15px;margin:0 0 6px}} section{{border-top:2px solid #d8d7d2;padding:14px 0}}
mark{{background:#fde9a8}} .mono{{font-family:ui-monospace,monospace;font-size:12.5px}}
table{{border-collapse:collapse;margin:6px 0;font-size:12.5px}} td,th{{border:1px solid #d8d7d2;padding:3px 6px;vertical-align:top}}
tr.rel{{background:#eef4fd}} .lab{{font-weight:600}} small{{color:#52514e}} .hints{{font-size:12px;color:#52514e}}
</style></head><body>
<h1>E5 review: {len(cases)} cases of {esc(meta['run'])} ({esc(meta['split'])})</h1>
<p>Seed {meta['seed']}. Strata: {esc(strata)}. Populations: {esc(pops)}.</p>
<p>Pre-labels come from an automatic first pass (workflow wf_39fbb9fa-0b6); write the final label in the last column of
cases.tsv. Highlighted: the target entity in the reference, and in h0 its aligned words and the edits that matter for the
case (rows shaded blue in the edit table).</p>
<table><tr><th>case</th><th>stratum</th><th>target entity</th><th>pre-label</th><th>confidence</th></tr>{''.join(toc)}</table>
{''.join(blocks)}
</body></html>"""
    (E5 / 'review.html').write_text(page, encoding='utf-8')
    print(f'[e5] wrote cases.tsv ({len(cases)} rows) and review.html')
    return 0


if __name__ == '__main__':
    sys.exit(main())
