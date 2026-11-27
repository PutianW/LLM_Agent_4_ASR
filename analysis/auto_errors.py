"""Automatic error analysis of Agent on Eval-10 (RQ3): deterministic rules over the run's own logs, no hand labels.

The planned hand labelling (E5) was not done (README, Experiments). This analysis takes its place. It uses no LLM and
none of the E5 pre-labels in exp/e5/. It reads
  data/earnings21/eval10.jsonl                            references and entity spans (for scoring only)
  cache/frontend/eval10.jsonl                             h0's words, word confidences and the 5-best list
  exp/20261125-0341_agent_eval10_agent_v3/outputs.jsonl   Agent: every proposed edit with both checks, every tool call
                                                          with its result
  results/20261125-0341_agent_eval10_agent_v3/            config.yaml (tau, theta) and metrics.json (for the checks)
and writes counts and shares only, no text, to results/tables/auto_errors_eval10.{json,md}.

Rules (words compared as the harness compares them: lower case, letters and digits only):
- Effect of an edit. Each edit that the agent proposed is applied alone to h0 and scored against the reference in the
  normalized view of eval/metrics.py. d is the word errors with the edit minus those without it; the edit fixes a core
  entity that h0 has wrong, or breaks one that h0 has right.
    harmful  d > 0, or it breaks an entity;
    helpful  not harmful, and d < 0 or it fixes an entity (it may leave its region still wrong);
    neutral  the rest (for example a change that the normalizer removes).
  A helpful edit is exact when every region it edits then matches the reference (eval/edit_eval.classify_edits).
  Entity errors: the word errors inside core-entity spans (eval/metrics.entity_results), with the edit minus without.
- Origin of an edit's words, one per edit, in this order:
    deletes only     the replacement is a proper subsequence of the span, so the edit only removes words; it removes a
                     repetition when every run of words it deletes equals the same number of h0 words just before or
                     just after that run, and it is supported by the evidence groups under which the evidence rule
                     (agent/harness.py, unchanged) passes it alone, i.e. that have exactly the replacement there;
    no new word      every word of the replacement is already in its span (re-ordering, case or punctuation only);
    reuses h0 words  every word it brings into its span already occurs elsewhere in h0;
    new words in X   it brings in a word that h0 does not have, and the texts of evidence group X contain all such
                     words (not as that call's own hint words): Whisper (listen_full and listen_span transcripts),
                     5-best (the alternatives, where they differ from h0), lookup_terms (word-list entries), search_docs
                     (passages); "several" when two or more groups each contain them all, "combined" when only the
                     groups together do, "none" when some such word is in no evidence. A kept edit passed the evidence
                     rule, so "none" cannot occur for it.
  At position: a 5-best alternative or a Whisper transcript, aligned to h0 as the harness aligns it, has exactly the
  replacement at the edit's span.
- Doubles a word: with the edit applied, a word follows itself (case and punctuation ignored) more often than in h0.
- Missed entities: core entities wrong in h0 and in Agent's output. The correct form (the entity's normalized
  reference words, contiguous) is offered by
    5-best        an alternative that contains it more often than h0 does;
    Whisper       a listen_full transcript that contains it more often than h0 does, or a listen_span transcript that
                  contains it more often than the h0 words of the window its audio covered;
    lookup_terms  a returned entry that contains it;
    search_docs   a returned passage that contains it.
  Only the tool calls that Agent made in that segment count, and a transcript does not count when a word of the
  entity is one of its call's hint words (the evidence rule's exception). Each missed entity goes to the first cause
  that applies: (0) a kept edit fixes it alone but another kept edit undoes that; (1) a proposed edit fixes it alone,
  but a check rejected that edit (clean when that edit also has d < 0 and breaks nothing); (2) the evidence offered
  the correct form, but no proposed edit fixes it alone; (3) no evidence offered it. For (3), "present" counts the
  entities whose form a 5-best alternative or a transcript contains, but not more often than h0 (or its window) does.
Checks: the recomputed evidence rule gives every edit its logged result; each kept edit passed both checks; each
output is h0 with its kept edits; the entity, fix, break and worse-segment counts equal results/<run>/metrics.json.
Usage: /opt/p10/venvs/llm/bin/python -I analysis/auto_errors.py   (exit 1 if a check fails)
"""
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent.harness import SPAN_CONTEXT, TRANSCRIPT_TOOLS, check_evidence, evidence_sources, hinted  # noqa: E402
from agent.harness import _words as source_words  # noqa: E402
from agent.prompts import low_conf, nbest_diffs, simple  # noqa: E402
from agent.schema import apply, changed_words  # noqa: E402
from eval import metrics as M  # noqa: E402
from eval.edit_eval import classify_edits  # noqa: E402
from scripts.runlib import manifest, read_jsonl  # noqa: E402

RUN = '20261125-0341_agent_eval10_agent_v3'
SPLIT = 'eval10'
OUT = ROOT / 'results' / 'tables' / f'auto_errors_{SPLIT}'
GROUP = {'nbest': '5-best', 'listen_full': 'Whisper', 'listen_span': 'Whisper', 'redecode_with_hints': 'redecode',
         'lookup_terms': 'lookup_terms', 'search_docs': 'search_docs'}
GROUPS = ('Whisper', '5-best', 'lookup_terms', 'search_docs', 'redecode')
EFFECTS = ('harmful', 'helpful', 'neutral')
ORIGINS = ('deletes only', 'no new word', 'reuses h0 words') + tuple(
    f'new words in {g}' for g in GROUPS + ('several', 'combined', 'none'))
CAUSES = ('fix kept, undone by another kept edit', 'fixing edit rejected', 'offered, no fixing edit', 'not offered')
CHECKS = ('evidence rule only', 'CTC check only', 'both checks')
# The rows that the report's table and the slide figure show (analysis/report_tables.py, analysis/plot_figures.py)
ORIGIN_ROWS = (('deletes only', ('deletes only',)),
               ('only words of h0', ('no new word', 'reuses h0 words')),
               ('new words in Whisper only', ('new words in Whisper',)),
               ('new words in 5-best only', ('new words in 5-best',)),
               ('new words in word list only', ('new words in lookup_terms',)),
               ('new words in two or more groups', ('new words in several', 'new words in combined')),
               ('other', ('new words in search_docs', 'new words in redecode', 'new words in none')))


class Scorer:
    """One segment's reference in the normalized view, and the scoring of a hypothesis against it."""

    def __init__(self, seg):
        self.rn, self.spans = M.ref_norm(seg)
        self.core = [k for k, (ent, s, _) in enumerate(self.spans) if s is not None and ent['group'] == 'core']

    def score(self, text):
        """(word errors, {core entity: correct}, word errors inside core-entity spans)."""
        status, ins, cost = M.ref_view(M.norm(text), self.rn)
        res = M.entity_results(status, ins, self.spans)
        return cost, {k: res[k][0] for k in self.core}, sum(res[k][1] for k in self.core)

    def entity_words(self, k):
        _, s, e = self.spans[k]
        return self.rn[s:e]


def count_seq(seq, words):
    k = len(seq)
    return sum(1 for i in range(len(words) - k + 1) if words[i:i + k] == seq)


def deletes_only(words, edit):
    """(True, deleted content positions in h0) when the edit only removes words, else (False, [])."""
    span = [i for i in range(edit['w_start'], edit['w_end']) if simple(words[i])]
    rep = [w for w in (simple(x) for x in edit['replacement'].split()) if w]
    if len(rep) >= len(span):
        return False, []
    kept, k = set(), 0
    for i in span:  # leftmost greedy subsequence match
        if k < len(rep) and simple(words[i]) == rep[k]:
            kept.add(i)
            k += 1
    if k < len(rep):
        return False, []
    return True, [i for i in span if i not in kept]


def removes_repetition(words, deleted):
    content = [i for i, w in enumerate(words) if simple(w)]
    pos = {i: p for p, i in enumerate(content)}
    seq = [simple(words[i]) for i in content]
    runs, cur = [], []
    for i in deleted:
        if cur and pos[i] != pos[cur[-1]] + 1:
            runs.append(cur)
            cur = []
        cur.append(i)
    if cur:
        runs.append(cur)
    for run in runs:
        a, k = pos[run[0]], len(run)
        block = seq[a:a + k]
        if block != seq[max(0, a - k):a] and block != seq[a + k:a + 2 * k]:
            return False
    return bool(runs)


def repeats(words):
    """How often a word follows itself (case and punctuation ignored)."""
    seq = [w for w in (simple(x) for x in words) if w]
    return sum(1 for a, b in zip(seq, seq[1:]) if a == b)


def by_group(srcs):
    out = {}
    for s in srcs:
        out.setdefault(GROUP[s.name], []).append(s)
    return out


def origin_of(words, edit, srcs, h0_words):
    """(origin, deletion support groups, groups with exactly the replacement at the edit's span)."""
    groups = by_group(srcs)
    rep = source_words(edit['replacement'])
    at = {g for g, ss in groups.items()
          if any(not any(hinted(w, s.hints) for w in rep) and s.at(edit['w_start'], edit['w_end']) == rep for s in ss)}
    only_del, deleted = deletes_only(words, edit)
    if only_del:
        support = {g for g, ss in groups.items() if check_evidence(words, edit, ss)[0]}
        return 'deletes only', support, at, removes_repetition(words, deleted)
    new = changed_words(words, edit)
    if not new:
        return 'no new word', set(), at, False
    fresh = [w for w in new if w not in h0_words]
    if not fresh:
        return 'reuses h0 words', set(), at, False

    def has(ss, w):
        return any(w in s.vocab and not hinted(w, s.hints) for s in ss)

    alone = {g for g, ss in groups.items() if all(has(ss, w) for w in fresh)}
    if len(alone) == 1:
        return f'new words in {next(iter(alone))}', set(), at, False
    if alone:
        return 'new words in several', set(), at, False
    return ('new words in combined' if all(has(srcs, w) for w in fresh) else 'new words in none'), set(), at, False


def offered(ent_words, rec, h0_norm, calls):
    """(groups that offer an entity's correct form, groups whose 5-best or transcript texts merely contain it)."""
    out, present = set(), set()
    n0 = count_seq(ent_words, h0_norm)
    alt_counts = [count_seq(ent_words, M.norm(alt['text'])) for alt in rec['nbest']]
    if any(c > n0 for c in alt_counts):
        out.add('5-best')
    elif any(alt_counts):
        present.add('5-best')
    simple_ent = [simple(w) for w in ent_words]
    words, n = rec['words'], len(rec['words'])
    for c in calls:
        if not c.get('ok') or not isinstance(c.get('result'), dict):
            continue
        name, args, res = c['name'], c.get('args') or {}, c['result']
        if name in TRANSCRIPT_TOOLS:
            raw = args.get('hints') or []
            raw = [raw] if isinstance(raw, str) else raw
            hints = {w for h in raw for w in source_words(h)}
            if any(w and hinted(w, hints) for w in simple_ent):
                continue
            base = n0
            if name == 'listen_span':
                cov = res.get('covers')
                if isinstance(cov, list) and len(cov) == 2:
                    lo, hi = int(cov[0]), int(cov[1])
                else:
                    lo, hi = int(args.get('w_start', 0)) - SPAN_CONTEXT, int(args.get('w_end', 0)) + SPAN_CONTEXT
                lo, hi = max(0, min(lo, n)), max(0, min(hi, n))
                base = count_seq(ent_words, M.norm(' '.join(words[lo:hi])))
            k = count_seq(ent_words, M.norm(res.get('text') or ''))
            if k > base:
                out.add(GROUP[name])
            elif k:
                present.add(GROUP[name])
        elif name == 'lookup_terms':
            if any(count_seq(ent_words, M.norm(t.get('term', ''))) for t in res.get('terms', [])):
                out.add('lookup_terms')
        elif name == 'search_docs':
            if any(count_seq(ent_words, M.norm(p.get('text', ''))) for p in res.get('passages', [])):
                out.add('search_docs')
    return out, present - out


def share(a, b):
    return round(a / b, 4) if b else None


def main():
    cfg = yaml.safe_load((ROOT / 'results' / RUN / 'config.yaml').read_text())['config']
    tau, theta = float(cfg['tau']), float(cfg['theta'])
    segs = {g['utt_id']: g for g in manifest(SPLIT)}
    fe = {r['utt_id']: r for r in read_jsonl(ROOT / 'cache' / 'frontend' / f'{SPLIT}.jsonl')}
    outs = read_jsonl(ROOT / 'exp' / RUN / 'outputs.jsonl')
    ref = json.loads((ROOT / 'results' / RUN / 'metrics.json').read_text())['scores']
    problems = Counter()
    if len(outs) != len(segs) or {o['utt_id'] for o in outs} != set(segs):
        problems['outputs do not cover the split once'] += 1
    if not (cfg.get('evidence_rule', True) and cfg.get('ctc_check', True)):
        problems['the run does not use both checks'] += 1

    edits = []      # one dict per proposed edit
    missed = []     # one dict per missed core entity
    tot = Counter()
    for o in outs:
        uid = o['utt_id']
        rec, sc = fe[uid], Scorer(segs[uid])
        words = rec['words']
        if o['h0'].split() != words:
            problems['h0 differs from the front end'] += 1
        kept = o.get('edits') or []
        if ' '.join(apply(words, kept)).split() != o['hyp'].split():
            problems['output is not h0 with its kept edits'] += 1
        err0, ent0, eerr0 = sc.score(o['h0'])
        err_f, ent_f, _ = sc.score(o['hyp'])
        tot['entities'] += len(sc.core)
        tot['h0_correct'] += sum(ent0.values())
        tot['final_correct'] += sum(ent_f.values())
        tot['fixed'] += sum(1 for k in sc.core if ent_f[k] and not ent0[k])
        tot['broken'] += sum(1 for k in sc.core if ent0[k] and not ent_f[k])
        worse = err_f > err0
        tot['worse_segments'] += int(worse)
        calls = o.get('tool_calls') or []
        srcs = evidence_sources(rec, calls)
        if any(s.name == 'redecode_with_hints' for s in srcs):
            problems['redecode_with_hints results present (not expected in this run)'] += 1
        h0_words = {simple(w) for w in words} - {''}
        marks = low_conf(words, rec['word_conf'], nbest_diffs(words, rec['nbest']), theta)  # as the prompt marks them
        h0_norm = M.norm(o['h0'])
        seg_edits = []
        for p in o.get('proposed') or []:
            if check_evidence(words, p, srcs)[0] != p['evidence_ok']:
                problems['recomputed evidence rule differs from the log'] += 1
            if p['ctc_ok'] != (p['delta'] is not None and p['delta'] >= tau):
                problems['logged CTC check differs from delta >= tau'] += 1
            if p['kept'] != (p['evidence_ok'] and p['ctc_ok']):
                problems['kept differs from passing both checks'] += 1
            ed = {k: p[k] for k in ('w_start', 'w_end', 'replacement')}
            hyp = ' '.join(apply(words, [ed]))
            err_e, ent_e, eerr_e = sc.score(hyp)
            fixes = {k for k in sc.core if ent_e[k] and not ent0[k]}
            breaks = {k for k in sc.core if ent0[k] and not ent_e[k]}
            d = err_e - err0
            effect = 'harmful' if d > 0 or breaks else 'helpful' if d < 0 or fixes else 'neutral'
            exact = False
            if effect == 'helpful':
                regions = classify_edits(h0_norm, M.norm(hyp), sc.rn)['regions']
                exact = bool(regions) and all(r['e1'] == 0 for r in regions)
            origin, support, at, repetition = origin_of(words, ed, srcs, h0_words)
            if p['evidence_ok'] and origin == 'new words in none':
                problems['an edit that passed the evidence rule has a word in no evidence'] += 1
            e = {'kept': p['kept'], 'ev': p['evidence_ok'], 'ctc': p['ctc_ok'], 'effect': effect, 'd': d,
                 'exact': exact, 'fixes': fixes, 'breaks': breaks, 'entity_errors': eerr_e - eerr0,
                 'origin': origin, 'support': support, 'at': at, 'repetition': repetition,
                 'doubles_word': repeats(apply(words, [ed])) > repeats(words), 'worse_segment': worse,
                 'rep_norm': M.norm(ed['replacement']),
                 'marked': any(i in marks for i in range(ed['w_start'], max(ed['w_end'], ed['w_start'] + 1)))}
            seg_edits.append(e)
            edits.append(e)
        if worse and not any(e['kept'] and e['effect'] == 'harmful' for e in seg_edits):
            tot['worse_segments_without_harmful_edit'] += 1
        tot['segments_with_harmful_kept_edit'] += int(any(e['kept'] and e['effect'] == 'harmful' for e in seg_edits))
        for k in sc.core:
            if ent0[k] or ent_f[k]:
                continue
            fixing = [e for e in seg_edits if k in e['fixes']]
            ent_words = sc.entity_words(k)
            off, present = offered(ent_words, rec, h0_norm, calls)
            m = {'offered': off, 'present': present, 'no_tool_calls': not calls, 'any_proposed': bool(seg_edits),
                 'right_words_no_fix': not fixing and any(count_seq(ent_words, e['rep_norm']) for e in seg_edits)}
            if any(e['kept'] for e in fixing):
                m['cause'] = CAUSES[0]
            elif fixing:
                m['cause'] = CAUSES[1]
                m['clean'] = any(e['d'] < 0 and not e['breaks'] for e in fixing)
                kinds = {('evidence rule only' if e['ctc'] else 'both checks') if not e['ev'] else 'CTC check only'
                         for e in fixing}
                m['rejected_by'] = next(iter(kinds)) if len(kinds) == 1 else 'mixed'
            elif off:
                m['cause'] = CAUSES[2]
            else:
                m['cause'] = CAUSES[3]
            missed.append(m)

    # the recomputed totals must be the run's own scores
    ea, harm = ref['entity_acc'], ref['harm']
    expect = {'entities': ea['n'], 'h0_correct': ea['h0_correct'], 'final_correct': ea['correct'],
              'fixed': harm['entities_fixed'], 'broken': harm['entities_broken'],
              'worse_segments': harm['segments_worse']}
    for key, val in expect.items():
        if tot[key] != val:
            problems[f'{key}: {tot[key]} here, {val} in metrics.json'] += 1
    if sum(1 for e in edits if e['kept']) != ref['behaviour']['edits']:
        problems['kept edits differ from metrics.json'] += 1

    def summary(sel):
        n = len(sel)
        dels = [e for e in sel if e['origin'] == 'deletes only']
        return {
            'edits': n,
            'word_errors_added': sum(e['d'] for e in sel),
            'entity_errors_added': sum(e['entity_errors'] for e in sel),
            'raises_entity_errors': sum(1 for e in sel if e['entity_errors'] > 0),
            'breaks_entity': sum(1 for e in sel if e['breaks']),
            'fixes_entity': sum(1 for e in sel if e['fixes']),
            'exact': sum(1 for e in sel if e['exact']),
            'origin': {c: sum(1 for e in sel if e['origin'] == c) for c in ORIGINS},
            'deletes_only_repetition': sum(1 for e in dels if e['repetition']),
            'deletes_only_supported_by': {g: sum(1 for e in dels if g in e['support']) for g in GROUPS},
            'deletes_only_supported_only_by': {g: sum(1 for e in dels if e['support'] == {g}) for g in GROUPS},
            'replacement_at_position': {g: sum(1 for e in sel if g in e['at']) for g in ('Whisper', '5-best')},
            'doubles_a_word': sum(1 for e in sel if e['doubles_word']),
            'doubles_a_word_by_origin': {c: sum(1 for e in sel if e['doubles_word'] and e['origin'] == c)
                                         for c in ORIGINS},
            'on_marked_words': sum(1 for e in sel if e['marked']),
        }

    kept = [e for e in edits if e['kept']]
    rejected = [e for e in edits if not e['kept']]
    by_check = {'evidence rule only': [e for e in rejected if not e['ev'] and e['ctc']],
                'CTC check only': [e for e in rejected if e['ev'] and not e['ctc']],
                'both checks': [e for e in rejected if not e['ev'] and not e['ctc']]}
    n_missed = len(missed)
    causes = Counter(m['cause'] for m in missed)
    rej_fix = [m for m in missed if m['cause'] == CAUSES[1]]
    result = {
        'run': RUN, 'split': SPLIT,
        'code': subprocess.run(['git', 'describe', '--always', '--dirty'], cwd=ROOT, capture_output=True,
                               text=True).stdout.strip(),
        'config': {'tau': tau, 'theta': theta},
        'rules': 'analysis/auto_errors.py (module docstring); each edit applied alone to h0; no hand labels',
        'checks': {'problems': dict(problems)},
        'totals': dict(tot),
        'proposed': {'edits': len(edits), 'kept': len(kept), 'rejected': len(rejected),
                     'rejected_by': {k: len(v) for k, v in by_check.items()}},
        'kept': {
            'by_effect': {x: sum(1 for e in kept if e['effect'] == x) for x in EFFECTS},
            'by_origin': {c: {x: sum(1 for e in kept if e['origin'] == c and e['effect'] == x) for x in EFFECTS}
                          for c in ORIGINS},
            'by_origin_row': {row: {x: sum(1 for e in kept if e['origin'] in members and e['effect'] == x)
                                    for x in EFFECTS} for row, members in ORIGIN_ROWS},
            'harmful_in_worse_segments': sum(1 for e in kept if e['effect'] == 'harmful' and e['worse_segment']),
            **{x: summary([e for e in kept if e['effect'] == x]) for x in EFFECTS},
        },
        'rejected': {k: {'edits': len(v), **{x: sum(1 for e in v if e['effect'] == x) for x in EFFECTS},
                         'helpful_exact': sum(1 for e in v if e['exact']),
                         'fixes_entity': sum(1 for e in v if e['fixes']),
                         'new_word_in_no_evidence': sum(1 for e in v if e['origin'] == 'new words in none'),
                         'harmful_new_word_in_no_evidence': sum(1 for e in v if e['effect'] == 'harmful'
                                                                and e['origin'] == 'new words in none')}
                     for k, v in by_check.items()},
        'missed_entities': {
            'n': n_missed,
            'cause': {c: causes.get(c, 0) for c in CAUSES},
            'cause_share': {c: share(causes.get(c, 0), n_missed) for c in CAUSES},
            'fixing_edit_rejected': {'clean': sum(1 for m in rej_fix if m['clean']),
                                     'by_check': {k: sum(1 for m in rej_fix if m['rejected_by'] == k)
                                                  for k in CHECKS + ('mixed',)},
                                     'clean_by_check': {k: sum(1 for m in rej_fix if m['rejected_by'] == k and m['clean'])
                                                        for k in CHECKS + ('mixed',)}},
            'offered_any': sum(1 for m in missed if m['offered']),
            'offered_by': {g: sum(1 for m in missed if g in m['offered']) for g in GROUPS},
            'offered_only_by': {g: sum(1 for m in missed if m['offered'] == {g}) for g in GROUPS},
            'offered_no_fixing_edit': {
                'n': causes.get(CAUSES[2], 0),
                'offered_by': {g: sum(1 for m in missed if m['cause'] == CAUSES[2] and g in m['offered'])
                               for g in GROUPS},
                'right_words_proposed': sum(1 for m in missed if m['cause'] == CAUSES[2] and m['right_words_no_fix']),
                'no_proposed_edit_in_segment': sum(1 for m in missed
                                                   if m['cause'] == CAUSES[2] and not m['any_proposed'])},
            'not_offered': {
                'n': causes.get(CAUSES[3], 0),
                'present_not_beyond_h0': sum(1 for m in missed if m['cause'] == CAUSES[3] and m['present']),
                'no_proposed_edit_in_segment': sum(1 for m in missed
                                                   if m['cause'] == CAUSES[3] and not m['any_proposed'])},
            'in_segments_without_tool_calls': sum(1 for m in missed if m['no_tool_calls']),
            'in_segments_without_proposed_edits': sum(1 for m in missed if not m['any_proposed']),
        },
    }
    OUT.with_suffix('.json').write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8')
    OUT.with_suffix('.md').write_text(markdown(result), encoding='utf-8')
    print(markdown(result))
    if problems:
        print('CHECKS FAILED:', dict(problems))
        return 1
    print(f'checks OK; wrote {OUT.with_suffix(".json").relative_to(ROOT)} and .md')
    return 0


def markdown(r):
    k, mi = r['kept'], r['missed_entities']
    lines = [f"# Automatic error analysis: Agent on {r['split']} (`{r['run']}`, code {r['code']})", '',
             'Counts only; rules in `analysis/auto_errors.py`. Every edit is scored alone on h0. No hand labels.', '',
             '## Proposed and kept edits', '',
             f"- Proposed {r['proposed']['edits']}, kept {r['proposed']['kept']}, rejected {r['proposed']['rejected']} "
             f"({', '.join(f'{c}: {v}' for c, v in r['proposed']['rejected_by'].items())}).", '',
             '| Kept edits | Harmful | Helpful | Neutral |', '|---|---|---|---|']
    for key, label in (('edits', 'edits'), ('word_errors_added', 'word errors added (sum of d)'),
                       ('entity_errors_added', 'word errors added inside core-entity spans'),
                       ('raises_entity_errors', 'raise the errors inside core-entity spans'),
                       ('breaks_entity', 'break a core entity'), ('fixes_entity', 'fix a core entity'),
                       ('exact', 'exact (every edited region then matches the reference)'),
                       ('deletes_only_repetition', 'delete words only, removing a repetition'),
                       ('doubles_a_word', 'leave a word twice in a row'),
                       ('on_marked_words', 'on a marked word (low confidence or 5-best difference)')):
        lines.append(f"| {label} | {k['harmful'][key]} | {k['helpful'][key]} | {k['neutral'][key]} |")
    for c in ORIGINS:
        lines.append(f"| origin: {c} | {k['harmful']['origin'][c]} | {k['helpful']['origin'][c]} | "
                     f"{k['neutral']['origin'][c]} |")
    for g in ('Whisper', '5-best'):
        lines.append(f"| replacement at the edit's position in {g} | {k['harmful']['replacement_at_position'][g]} | "
                     f"{k['helpful']['replacement_at_position'][g]} | {k['neutral']['replacement_at_position'][g]} |")
    for g in GROUPS:
        lines.append(f"| delete words only, supported only by {g} | "
                     f"{k['harmful']['deletes_only_supported_only_by'][g]} | "
                     f"{k['helpful']['deletes_only_supported_only_by'][g]} | "
                     f"{k['neutral']['deletes_only_supported_only_by'][g]} |")
    lines += ['', '## Rejected edits', '',
              '| Rejected by | Edits | Harmful | Helpful (exact) | Neutral | Fix an entity | New word in no evidence |',
              '|---|---|---|---|---|---|---|']
    for c, v in r['rejected'].items():
        lines.append(f"| {c} | {v['edits']} | {v['harmful']} | {v['helpful']} ({v['helpful_exact']}) | {v['neutral']} | "
                     f"{v['fixes_entity']} | {v['new_word_in_no_evidence']} |")
    lines += ['', f"## Missed core entities (wrong in h0 and in the output): {mi['n']}", '']
    for c, v in mi['cause'].items():
        lines.append(f'- {c}: {v}')
    fr = mi['fixing_edit_rejected']
    lines.append(f"- fixing edit rejected: clean {fr['clean']}; by check {fr['by_check']}; clean by check "
                 f"{fr['clean_by_check']}")
    on = mi['offered_no_fixing_edit']
    lines.append(f"- offered, no fixing edit: offered by {on['offered_by']}; the right words proposed in an edit that "
                 f"does not fix it: {on['right_words_proposed']}; no proposed edit in the segment: "
                 f"{on['no_proposed_edit_in_segment']}")
    no = mi['not_offered']
    lines.append(f"- not offered: present in a 5-best alternative or transcript, but not beyond h0: "
                 f"{no['present_not_beyond_h0']}; no proposed edit in the segment: {no['no_proposed_edit_in_segment']}")
    lines.append(f"- correct form offered by any evidence: {mi['offered_any']}; by group: {mi['offered_by']}; "
                 f"only by: {mi['offered_only_by']}")
    lines.append(f"- in segments without tool calls: {mi['in_segments_without_tool_calls']}; without proposed edits: "
                 f"{mi['in_segments_without_proposed_edits']}")
    lines += ['', f"Checks: {r['checks']['problems'] or 'all passed'}.", '']
    return '\n'.join(lines)


if __name__ == '__main__':
    sys.exit(main())
