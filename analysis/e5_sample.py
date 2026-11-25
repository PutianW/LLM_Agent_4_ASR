"""E5 (README, Experiments): a stratified sample of the default agent's Eval-10 outputs for the error analysis, with
everything a reviewer needs per case. Writes only under exp/e5/ (the files hold reference text, tool results and ConEC
content, so they never go into the repository):
  exp/e5/sample.json         the case list, the strata and their counts, the seed
  exp/e5/cases/<id>.json     one case: reference, h0, the agent's edits and checks, tool calls, computed hints
  exp/e5/audio/<utt_id>.wav  the segment's audio (16 kHz mono, cut at the manifest's t0, t1)

Strata (seed 20261125; a segment is used once, later strata skip segments already drawn):
  harmful 30   15 segments where a kept edit broke a core entity (correct in h0, wrong in the final hypothesis) and
               15 segments whose WER got worse without a broken entity (the first group fills up from the second
               if it has fewer than 15)
  missed 30    core entities wrong in h0 and still wrong in the final hypothesis
  rejected 20  proposed edits removed by a check: 10 that failed the evidence rule, 10 that passed it and failed the
               CTC check
  correct 20   core entities wrong in h0 and right in the final hypothesis
Usage: python -I analysis/e5_sample.py [--run exp/<run_id>] [--seed 20261125]
"""
import argparse
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent.prompts import low_conf, nbest_diffs  # noqa: E402
from agent.schema import apply  # noqa: E402
from eval import metrics as M  # noqa: E402
from eval.edit_eval import lev_align  # noqa: E402
from kb.lookup import WordList, norm_word  # noqa: E402
from scripts.runlib import manifest, read_jsonl  # noqa: E402

RUN = 'exp/20261125-0341_agent_eval10_agent_v3'
OUT = ROOT / 'exp' / 'e5'
THETA = 0.5
PLAN = [('harmful', 'entity broken', 15), ('harmful', 'segment worse', 15), ('missed', 'entity still wrong', 30),
        ('rejected', 'evidence rule', 10), ('rejected', 'CTC check', 10), ('correct', 'entity fixed', 20)]


def entity_spans(seg, h0_words):
    """[(k, entity, ref words, normalized ref words, h0 span (lo, hi) or None)] for the scored entities, in
    score_segment's order; the h0 span is the h0 words aligned to the entity's normalized reference words."""
    rn, spans = M.ref_norm(seg)
    h0n, owner = [], []
    for i, w in enumerate(h0_words):
        for x in M.norm(w):
            h0n.append(x)
            owner.append(i)
    ops, _ = lev_align(rn, h0n)
    ref2h0 = defaultdict(set)
    for op, i, j in ops:
        if op in ('C', 'S') and i is not None and j is not None:
            ref2h0[i].add(owner[j])
    out = []
    for k, (ent, s, e) in enumerate(spans):
        words = seg['words'][ent['s']:ent['e']]
        span = None
        if s is not None and e > s:
            hs = sorted(set().union(*[ref2h0.get(x, set()) for x in range(s, e)]))
            span = (hs[0], hs[-1] + 1) if hs else None
        out.append((k, ent, words, rn[s:e] if s is not None else [], span))
    return out


def effect(seg, h0, words, edits):
    """What these edits alone do to h0: core entities fixed and broken, and the change in word errors."""
    hyp = ' '.join(apply(words, edits))
    r0, r = M.score_segment(seg, h0, h0), M.score_segment(seg, hyp, h0)
    ents = entity_spans(seg, words)
    fixed, broken = [], []
    for (k, ent, ref, _, _), e in zip(ents, r['entities']):
        if ent['group'] != 'core' or e['empty']:
            continue
        if e['hyp'][0] and not e['h0'][0]:
            fixed.append(' '.join(ref))
        if e['h0'][0] and not e['hyp'][0]:
            broken.append(' '.join(ref))
    return {'fixed': fixed, 'broken': broken, 'word_errors_change': r['err_hyp'] - r0['err_hyp']}


def tool_summary(call):
    a, res, name = call.get('args') or {}, call.get('result') or {}, call['name']
    span = f"[{a.get('w_start')}, {a.get('w_end')})" if 'w_start' in a else ''
    hints = a.get('hints')
    hint_s = f" hints={hints}" if hints else ''
    if not call.get('ok'):
        return f"{name} {span}{hint_s} -> error: {str((res or {}).get('error', ''))[:160]}"
    if name == 'lookup_terms':
        terms = [t.get('term') for t in res.get('terms', [])][:8]
        return f"lookup_terms {span} '{res.get('span_words', '')}' -> {terms}"
    if name in ('listen_full', 'listen_span'):
        return f"{name} {span}{hint_s} -> '{str(res.get('text', ''))[:400]}'"
    if name == 'search_docs':
        ps = [str(p.get('text', ''))[:160] for p in res.get('passages', [])][:2]
        return f"search_docs '{a.get('query', '')}' -> {ps}"
    if name == 'verify':
        note = f" ({res['note']})" if res.get('note') else ''
        return (f"verify {span} '{res.get('replaces', '')}' -> '{res.get('scored_replacement', a.get('replacement'))}': "
                f"delta {res.get('delta')}{note}")
    return f"{name} {span} -> {json.dumps(res)[:200]}"


def tool_texts(tool_calls):
    """Every word the agent saw in its tool results, by tool (for the hints)."""
    seen = defaultdict(set)
    for c in tool_calls:
        if not c.get('ok'):
            continue
        res = c.get('result') or {}
        if c['name'] == 'lookup_terms':
            texts = [t.get('term', '') for t in res.get('terms', [])]
        elif c['name'] in ('listen_full', 'listen_span'):
            texts = [res.get('text', '')]
        elif c['name'] == 'search_docs':
            texts = [p.get('text', '') for p in res.get('passages', [])]
        else:
            continue
        for t in texts:
            seen[c['name']].update(norm_word(w) for w in str(t).split())
    return seen


def build_case(cid, stratum, sub, seg, fe, o, wl, target_k=None, edit_j=None):
    words, h0 = fe['words'], fe['h0']
    ents = entity_spans(seg, words)
    score = M.score_segment(seg, o['hyp'], h0)
    diffs = nbest_diffs(words, fe['nbest'])
    marks = sorted(low_conf(words, fe['word_conf'], diffs, THETA))
    proposed = []
    for j, p in enumerate(o.get('proposed', [])):
        e = {k: p[k] for k in ('w_start', 'w_end', 'replacement')}
        proposed.append({'j': j, **e, 'h0_words': ' '.join(words[p['w_start']:p['w_end']]),
                         'agent_evidence': p.get('evidence', ''), 'evidence_ok': p.get('evidence_ok'),
                         'evidence_words': p.get('evidence_words'), 'delta': p.get('delta'), 'ctc_ok': p.get('ctc_ok'),
                         'kept': p.get('kept'), 'effect_alone': effect(seg, h0, words, [e])})
    case = {
        'case_id': cid, 'stratum': stratum, 'substratum': sub, 'utt_id': seg['utt_id'], 'call': seg['call'],
        't0': seg['t0'], 't1': seg['t1'],
        'reference': ' '.join(w + p for w, p in zip(seg['words'], seg['punct'])),
        'h0_numbered': ' '.join(f'{i}:{w}{"*" if i in marks else ""}' for i, w in enumerate(words)),
        'final_hypothesis': o['hyp'],
        'alternatives': [f'[{s}, {e}) "{" ".join(words[s:e])}" -> "{alt}"' for s, e, alt in diffs],
        'entities': [{'k': k, 'text': ' '.join(ref), 'type': ent['type'], 'group': ent['group'],
                      'h0_span': span, 'h0_words': ' '.join(words[span[0]:span[1]]) if span else '',
                      'correct_in_h0': bool(e['h0'][0]) if not e['empty'] else None,
                      'correct_in_final': bool(e['hyp'][0]) if not e['empty'] else None}
                     for (k, ent, ref, _, span), e in zip(ents, score['entities'])],
        'word_errors': {'h0': score['err_h0'], 'final': score['err_hyp'], 'ref_words': score['n_ref']},
        'agent_abstained': bool(o.get('answer_abstained')), 'contract_problems': o.get('contract_problems', []),
        'proposed_edits': proposed, 'kept_edits': o.get('edits', []),
        'tool_calls': [f'{i + 1}. {tool_summary(c)}' for i, c in enumerate(o.get('tool_calls', []))],
        'n_tool_calls': o.get('n_tool_calls', len(o.get('tool_calls', []))),
    }
    if target_k is not None:  # an entity case: where it is in h0, what the agent did there, what it could have seen
        k, ent, ref, refn, span = ents[target_k]
        seen = tool_texts(o.get('tool_calls', []))
        need = [x for x in (norm_word(w) for w in ref) if x]
        lists = {norm_word(w) for w in wl.words}
        nb_words = {norm_word(w) for alt in fe['nbest'] for w in alt['text'].split()}
        lo, hi = span if span else (None, None)

        def overlaps(a, b):
            return lo is not None and a < hi and b > lo or (lo is not None and a == b and lo <= a <= hi)
        calls = o.get('tool_calls', [])
        case['target'] = {
            'k': k, 'text': ' '.join(ref), 'type': ent['type'], 'h0_span': span,
            'h0_words': ' '.join(words[lo:hi]) if span else '(no h0 words aligned)',
            'hints': {
                'all_entity_words_in_word_list': bool(need) and all(x in lists for x in need),
                'entity_words_in_tool_results': {t: all(x in s for x in need) for t, s in seen.items()} if need else {},
                'entity_words_in_nbest': bool(need) and all(x in nb_words for x in need),
                'looked_up_overlapping_span': any(c['name'] == 'lookup_terms' and overlaps(
                    int((c.get('args') or {}).get('w_start', -9)), int((c.get('args') or {}).get('w_end', -9)))
                    for c in calls if isinstance((c.get('args') or {}).get('w_start'), int)),
                'listened': any(c['name'] == 'listen_full' for c in calls) or any(
                    c['name'] == 'listen_span' and isinstance((c.get('args') or {}).get('w_start'), int)
                    and overlaps(c['args']['w_start'], c['args']['w_end']) for c in calls),
                'proposals_overlapping': [p['j'] for p in proposed if overlaps(p['w_start'], p['w_end'])],
                'right_words_proposed': [p['j'] for p in proposed
                                         if [norm_word(x) for x in p['replacement'].split() if norm_word(x)] == need],
            },
        }
    if edit_j is not None:
        case['target_edit'] = edit_j
    return case


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--run', default=RUN)
    ap.add_argument('--seed', type=int, default=20261125)
    args = ap.parse_args()
    run = ROOT / args.run
    split = run.name.split('_')[2]
    segs = {g['utt_id']: g for g in manifest(split)}
    fes = {r['utt_id']: r for r in read_jsonl(ROOT / 'cache' / 'frontend' / f'{split}.jsonl')}
    outs = {o['utt_id']: o for o in read_jsonl(run / 'outputs.jsonl')}

    pop = defaultdict(list)  # (stratum, substratum) -> [(utt_id, target_k, edit_j)]
    for uid in sorted(segs):
        g, o = segs[uid], outs[uid]
        r = M.score_segment(g, o['hyp'], o['h0'])
        core = [(k, e) for k, e in enumerate(r['entities']) if e['group'] == 'core' and not e['empty']]
        if any(e['h0'][0] and not e['hyp'][0] for _, e in core):
            pop[('harmful', 'entity broken')].append((uid, None, None))
        elif r['err_hyp'] > r['err_h0']:
            pop[('harmful', 'segment worse')].append((uid, None, None))
        for k, e in core:
            if not e['h0'][0] and not e['hyp'][0]:
                pop[('missed', 'entity still wrong')].append((uid, k, None))
            if not e['h0'][0] and e['hyp'][0]:
                pop[('correct', 'entity fixed')].append((uid, k, None))
        for j, p in enumerate(o.get('proposed', [])):
            if p.get('kept'):
                continue
            if not p.get('evidence_ok'):
                pop[('rejected', 'evidence rule')].append((uid, None, j))
            elif not p.get('ctc_ok'):
                pop[('rejected', 'CTC check')].append((uid, None, j))

    rng, used, picks = random.Random(args.seed), set(), []
    carry = 0
    for stratum, sub, n in PLAN:
        items = list(pop[(stratum, sub)])
        rng.shuffle(items)
        want, got = n + carry, []
        for it in items:
            if len(got) == want:
                break
            if it[0] not in used:
                got.append(it)
                used.add(it[0])
        # an undersized first sub-stratum hands its shortfall to the next sub-stratum of the same stratum
        nxt = PLAN[PLAN.index((stratum, sub, n)) + 1] if (stratum, sub, n) != PLAN[-1] else None
        carry = want - len(got) if nxt and nxt[0] == stratum else 0
        picks += [(stratum, sub, it) for it in got]

    (OUT / 'cases').mkdir(parents=True, exist_ok=True)
    (OUT / 'audio').mkdir(parents=True, exist_ok=True)
    import soundfile as sf
    counts = defaultdict(int)
    cases = []
    for n, (stratum, sub, (uid, k, j)) in enumerate(picks, 1):
        cid = f'{stratum[0].upper()}{n:03d}'
        g, fe, o = segs[uid], fes[uid], outs[uid]
        case = build_case(cid, stratum, sub, g, fe, o, WordList.for_call(g['call']), k, j)
        (OUT / 'cases' / f'{cid}.json').write_text(json.dumps(case, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        wav = OUT / 'audio' / f'{uid}.wav'
        if not wav.exists():
            path = ROOT / 'data' / 'earnings21' / 'raw' / 'audio' / f"{g['call']}.wav"
            sr = sf.info(str(path)).samplerate
            audio, sr = sf.read(str(path), start=int(round(g['t0'] * sr)), stop=int(round(g['t1'] * sr)),
                                dtype='int16')
            sf.write(str(wav), audio, sr, subtype='PCM_16')
        counts[f'{stratum} / {sub}'] += 1
        cases.append({'case_id': cid, 'stratum': stratum, 'substratum': sub, 'utt_id': uid, 'target_k': k,
                      'edit_j': j})
    meta = {'run': args.run, 'split': split, 'seed': args.seed, 'counts': dict(counts),
            'populations': {f'{s} / {t}': len(v) for (s, t), v in pop.items()}, 'cases': cases}
    (OUT / 'sample.json').write_text(json.dumps(meta, indent=1) + '\n', encoding='utf-8')
    print('[e5] populations', meta['populations'])  # counts only
    print('[e5] sampled', dict(counts), 'cases', len(cases))
    return 0


if __name__ == '__main__':
    sys.exit(main())
