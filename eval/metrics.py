"""Scores for an Earnings-21 run (README, Metrics): entity accuracy, WER, entity WER, harm, behaviour.

Two text views:
  norm  the main one. References, hypotheses and evidence are compared after Whisper's EnglishTextNormalizer
        (whisper_normalizer package). The reference is cut at its entity boundaries and each piece is normalized on
        its own, so that each entity's normalized words are exactly the output of its own piece; a hypothesis is
        normalized whole; when the pieces differ from the whole-text normalization (the normalizer works across
        words), the whole text is the reference and each entity covers the region between the words around it that
        align exactly (see _map_spans). Formatting-only clean-ups come first, for both sides (see clean()).
  raw   cased words with punctuation stripped from their edges (inner apostrophes, hyphens and periods stay), after
        the same clean-ups, for the secondary "cased, raw" entity accuracy. Tags such as <inaudible> are not words in
        this view.

Entity accuracy is a strict exact match per reference entity: the hypothesis is aligned to the reference by minimum
edit distance (eval/edit_eval.lev_align), and an entity is correct when every one of its words is matched exactly and
no hypothesis word is inserted between them. Entities whose words normalize to nothing are not scored (counted).
Core entities (group "core": PERSON, ORG, GPE, LOC, PRODUCT) give the main number, by type too; the separately scored
terms (group "fin": COVID, COVID-19, EBITDA, GAAP, non-GAAP, SEC tagged ORG; group "quarter": Q1-Q4 tagged GPE or
PRODUCT) get their own rows; group "stop" ("the", "and") is dropped.

WER is corpus-level: the edit distance summed over segments over the reference words summed over segments. Entity WER
counts, inside core entity spans, the reference words not matched exactly plus the hypothesis words inserted between
an entity's words, over the number of core entity words.

Harm compares the final hypothesis with h0 (README, Metrics):
  harmful_edit_rate   segments made worse / segments whose WER the system changed (better or worse)
  worse_share         segments made worse / all segments
  entity_break_rate   core entities correct in h0 and wrong in the final hypothesis / core entities correct in h0
  entity_fix_rate     core entities wrong in h0 and correct in the final hypothesis / core entities wrong in h0
  mcnemar_p           exact McNemar test on the fixed and broken entities
per_call holds the counts that the paired bootstrap over calls (analysis/stats.py) resamples.
Scores are only ever computed on dev before the freeze (scripts/run.py enforces it).
"""
import re
import sys
from functools import lru_cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval.edit_eval import lev_align, mcnemar_exact  # noqa: E402

CORE_TYPES = ('PERSON', 'ORG', 'GPE', 'LOC', 'PRODUCT')
TAG_RE = re.compile(r'^<[^>]*>$')
EDGE_PUNCT_RE = re.compile(r"^\W+|\W+$")


@lru_cache(maxsize=1)
def _normalizer():
    from whisper_normalizer.english import EnglishTextNormalizer
    return EnglishTextNormalizer()


REPEATED_PERIODS = re.compile(r'\.{2,}')
DOTTED_ABBREV = re.compile(r'\b((?:[A-Za-z]\.)+[A-Za-z])\.?(?!\w)')  # U.S. and U.S (OWSM can drop the last period)
AMPERSAND = re.compile(r'(?<=\w)\s*&\s*(?=\w)')


def clean(text):
    """Formatting-only clean-ups made before Whisper's normalizer, the same for references and hypotheses:
    - HTML entities are unescaped (OWSM sometimes writes "P&amp;L");
    - dotted letter abbreviations lose their periods ("U.S." and "U.S" -> "US"): the references write "US" and OWSM
      writes "U.S.", which the normalizer would make "us" and "u s";
    - "&" between words is read "and" ("R&D" = "R and D", "Johnson & Johnson" = "Johnson and Johnson"): the
      normalizer deletes "&" but keeps a spoken "and";
    - typographic apostrophes become ASCII ones;
    - repeated periods, and the ellipsis character, become one period: the normalizer turns the second of two periods
      into a word ("2019.." -> "2019 ."), OWSM writes a period at the end of its window even after a sentence's own,
      and an ellipsis left on a number word stops Whisper's number normalization."""
    import html
    text = html.unescape(text).replace('\u2026', '.')  # an ellipsis character counts as periods
    text = text.replace('\u2019', "'").replace('\u2018', "'")  # typographic apostrophes
    text = AMPERSAND.sub(' and ', text)  # the normalizer deletes "&": read it as spoken
    text = DOTTED_ABBREV.sub(lambda m: m.group(1).replace('.', '') + ' ', text)
    return REPEATED_PERIODS.sub('.', text)


def norm(text):
    """Words of a text after clean() and Whisper's English normalizer; words made of periods only are dropped."""
    if not text:
        return []
    return [w for w in _normalizer()(clean(text)).split() if w.strip('.')]


def raw_words(text):
    """Cased words with punctuation stripped from their edges; tags such as <inaudible> dropped."""
    out = []
    for w in clean(text or '').split():
        if TAG_RE.match(w):
            continue
        w = EDGE_PUNCT_RE.sub('', w)
        if w:
            out.append(w)
    return out


def ref_norm(seg):
    """Normalized reference words of a manifest segment and its entities' spans over them:
    (words, [(entity, start, end) or (entity, None, None) when the entity normalizes to nothing])."""
    words, punct = seg['words'], seg['punct']
    scored = [k for k, ent in enumerate(seg['entities']) if ent['group'] != 'stop']  # stop entities are never scored
    cuts = sorted({0, len(words)} | {x for k in scored for x in (seg['entities'][k]['s'], seg['entities'][k]['e'])})
    out, start_of, end_of = [], {}, {}
    for a, b in zip(cuts, cuts[1:]):  # each piece lies inside or outside every scored entity
        start_of[a] = len(out)
        out.extend(norm(' '.join(w + p for w, p in zip(words[a:b], punct[a:b]))))
        end_of[b] = len(out)
    pos = {k: (start_of[seg['entities'][k]['s']], end_of[seg['entities'][k]['e']]) for k in scored}
    whole = norm(' '.join(w + p for w, p in zip(words, punct)))
    if whole != out:  # the normalizer works across words: the whole text is the reference, the spans move onto it
        out, pos = whole, _map_spans(out, whole, pos)
    spans = []
    for k, ent in enumerate(seg['entities']):
        s, e = pos.get(k, (None, None))
        spans.append((ent, s, e) if s is not None and e > s else (ent, None, None))
    return out, spans


def _map_spans(piece, whole, pos):
    """Spans over the piecewise-normalized words moved onto the whole-text normalization. Whisper's normalizer works
    across words ("Acme's been" -> "acme has been", "500. One" -> "501", "Coolers & Equipment" -> "coolers and
    equipment" while a nested entity's piece "&" alone gives nothing), so an entity covers the region between the
    nearest words that align exactly on each side: an edge word that aligns exactly maps to its own position, any
    other edge widens to the next exactly aligned or substituted word outside the entity. Words that a merge or "&"
    adds inside the entity belong to it."""
    ops, _ = lev_align(piece, whole)
    w_of, exact = {}, {}
    for op, i, j in ops:
        if op in ('C', 'S'):
            w_of[i], exact[i] = j, op == 'C'
    out = {}
    for k, (s, e) in pos.items():
        if e <= s:
            out[k] = (0, 0)
            continue
        if exact.get(s):
            a = w_of[s]
        else:
            a = max((w_of[i] for i in range(s) if i in w_of), default=-1) + 1
        if exact.get(e - 1):
            b = w_of[e - 1] + 1
        else:
            b = min((w_of[i] for i in range(e, len(piece)) if i in w_of), default=len(whole))
        out[k] = (a, b) if b > a else (0, 0)
    return out


def ref_raw(seg):
    """Raw (cased) reference words of a manifest segment and its entities' spans over them."""
    keep, new_index = [], {}
    for i, (w, p) in enumerate(zip(seg['words'], seg['punct'])):
        # with its punctuation (ConEC stores a sentence-final "U.S." as "U.S" and "."); a tag stays no word, and a
        # lone "&" reads "and" as clean() reads it between words in a hypothesis
        r = [] if TAG_RE.match(w) else ['and'] if w.strip() == '&' else raw_words(w + p)
        new_index[i] = len(keep)
        keep.extend(r)
    new_index[len(seg['words'])] = len(keep)
    spans = []
    for ent in seg['entities']:
        s, e = new_index[ent['s']], new_index[ent['e']]
        spans.append((ent, s, e) if e > s else (ent, None, None))
    return keep, spans


def ref_view(hyp, ref):
    """Per reference word its alignment op (C, S or D), the hypothesis words inserted before each reference word, and
    the edit distance."""
    ops, cost = lev_align(ref, hyp)
    status, ins_before, k = [None] * len(ref), [0] * (len(ref) + 1), 0
    for op, i, j in ops:
        if op == 'I':
            ins_before[k] += 1
        else:
            status[i] = op
            k = i + 1
    return status, ins_before, cost


def entity_results(status, ins_before, spans):
    """Per span: (correct, word errors, number of words); None for an entity without words."""
    out = []
    for _, s, e in spans:
        if s is None:
            out.append(None)
            continue
        wrong = sum(1 for t in range(s, e) if status[t] != 'C')
        inserted = sum(ins_before[t] for t in range(s + 1, e))
        out.append((wrong == 0 and inserted == 0, wrong + inserted, e - s))
    return out


def score_segment(seg, hyp, h0):
    """Everything the run-level scores need from one segment."""
    rn, nspans = ref_norm(seg)
    rr, rspans = ref_raw(seg)
    out = {'utt_id': seg['utt_id'], 'call': seg['call'], 'n_ref': len(rn), 'entities': []}
    views = {}
    for name, text in (('hyp', hyp), ('h0', h0)):
        st, ins, cost = ref_view(norm(text), rn)
        views[name] = entity_results(st, ins, nspans)
        out[f'err_{name}'] = cost
        st_r, ins_r, _ = ref_view(raw_words(text), rr)
        views[name + '_raw'] = entity_results(st_r, ins_r, rspans)
    for k, (ent, s, e) in enumerate(nspans):
        out['entities'].append({
            'type': ent['type'], 'group': ent['group'], 'empty': s is None,
            'hyp': views['hyp'][k], 'h0': views['h0'][k],
            'hyp_raw': views['hyp_raw'][k], 'h0_raw': views['h0_raw'][k],
        })
    return out


def _acc(correct, n):
    return round(correct / n, 4) if n else None


def score_run(segs, outputs):
    """Scores of a run: `segs` are manifest records, `outputs` the run's outputs.jsonl records (each with utt_id, hyp,
    h0, edits, abstain, tool_calls, tokens, latency_s). Every segment must have an output."""
    by_id = {o['utt_id']: o for o in outputs}
    missing = [g['utt_id'] for g in segs if g['utt_id'] not in by_id]
    if missing:
        raise ValueError(f'{len(missing)} segments have no output, e.g. {missing[:3]}')
    ent = {}  # key -> [n, correct_hyp, correct_h0]

    def add(key, r_hyp, r_h0):
        c = ent.setdefault(key, [0, 0, 0])
        c[0] += 1
        c[1] += int(r_hyp[0])
        c[2] += int(r_h0[0])

    per_call = {}
    tot = dict(segments=0, ref_words=0, err_hyp=0, err_h0=0, ent_words=0, ent_err_hyp=0, ent_err_h0=0, better=0,
               worse=0, same_err_changed=0, changed_text=0, fixed=0, broken=0, empty_after_norm=0, raw_n=0,
               raw_hyp=0, raw_h0=0)
    beh = dict(edited=0, edits=0, abstained=0, tool_calls=0, prompt_tokens=0, completion_tokens=0, latency_s=0.0)
    for g in segs:
        o = by_id[g['utt_id']]
        r = score_segment(g, o['hyp'], o['h0'])
        c = per_call.setdefault(g['call'], dict(segments=0, ref_words=0, err_hyp=0, err_h0=0, ent=0, ent_hyp=0,
                                                ent_h0=0))
        tot['segments'] += 1
        tot['ref_words'] += r['n_ref']
        tot['err_hyp'] += r['err_hyp']
        tot['err_h0'] += r['err_h0']
        c['segments'] += 1
        c['ref_words'] += r['n_ref']
        c['err_hyp'] += r['err_hyp']
        c['err_h0'] += r['err_h0']
        if r['err_hyp'] < r['err_h0']:
            tot['better'] += 1
        elif r['err_hyp'] > r['err_h0']:
            tot['worse'] += 1
        elif o['hyp'] != o['h0']:
            tot['same_err_changed'] += 1
        tot['changed_text'] += int(o['hyp'] != o['h0'])
        for e in r['entities']:
            if e['group'] == 'stop':
                continue
            if e['empty']:
                tot['empty_after_norm'] += 1
                continue
            if e['group'] == 'core':
                add('core', e['hyp'], e['h0'])
                add('type:' + e['type'], e['hyp'], e['h0'])
                tot['ent_words'] += e['hyp'][2]
                tot['ent_err_hyp'] += e['hyp'][1]
                tot['ent_err_h0'] += e['h0'][1]
                tot['fixed'] += int(e['hyp'][0] and not e['h0'][0])
                tot['broken'] += int(e['h0'][0] and not e['hyp'][0])
                c['ent'] += 1
                c['ent_hyp'] += int(e['hyp'][0])
                c['ent_h0'] += int(e['h0'][0])
                if e['hyp_raw'] is not None:
                    tot['raw_n'] += 1
                    tot['raw_hyp'] += int(e['hyp_raw'][0])
                    tot['raw_h0'] += int(e['h0_raw'][0])
            else:
                add(e['group'], e['hyp'], e['h0'])
        beh['edited'] += int(bool(o.get('edits')))
        beh['edits'] += len(o.get('edits') or [])
        beh['abstained'] += int(bool(o.get('abstain')))
        beh['tool_calls'] += len(o.get('tool_calls') or [])
        tok = o.get('tokens') or {}
        beh['prompt_tokens'] += int(tok.get('prompt', 0))
        beh['completion_tokens'] += int(tok.get('completion', 0))
        beh['latency_s'] += float(o.get('latency_s') or 0.0)

    def row(key):
        n, ch, c0 = ent.get(key, [0, 0, 0])
        return {'n': n, 'correct': ch, 'acc': _acc(ch, n), 'h0_correct': c0, 'h0_acc': _acc(c0, n)}

    n_seg = tot['segments']
    core = ent.get('core', [0, 0, 0])
    changed = tot['better'] + tot['worse']
    return {
        'segments': n_seg,
        'entity_acc': row('core'),
        'entity_acc_by_type': {t: row('type:' + t) for t in CORE_TYPES},
        'separately_scored': {'fin': row('fin'), 'quarter': row('quarter')},
        'entity_acc_raw_cased': {'n': tot['raw_n'], 'correct': tot['raw_hyp'], 'acc': _acc(tot['raw_hyp'], tot['raw_n']),
                                 'h0_correct': tot['raw_h0'], 'h0_acc': _acc(tot['raw_h0'], tot['raw_n'])},
        'entities_empty_after_norm': tot['empty_after_norm'],
        'wer': {'ref_words': tot['ref_words'], 'errors': tot['err_hyp'], 'wer': _acc(tot['err_hyp'], tot['ref_words']),
                'h0_errors': tot['err_h0'], 'h0_wer': _acc(tot['err_h0'], tot['ref_words'])},
        'entity_wer': {'entity_words': tot['ent_words'], 'errors': tot['ent_err_hyp'],
                       'wer': _acc(tot['ent_err_hyp'], tot['ent_words']), 'h0_errors': tot['ent_err_h0'],
                       'h0_wer': _acc(tot['ent_err_h0'], tot['ent_words'])},
        'harm': {'segments_better': tot['better'], 'segments_worse': tot['worse'],
                 'segments_text_changed': tot['changed_text'], 'segments_changed_same_wer': tot['same_err_changed'],
                 'harmful_edit_rate': _acc(tot['worse'], changed), 'worse_share': _acc(tot['worse'], n_seg),
                 'entities_fixed': tot['fixed'], 'entities_broken': tot['broken'],
                 'entity_break_rate': _acc(tot['broken'], core[2]),
                 'entity_fix_rate': _acc(tot['fixed'], core[0] - core[2]),
                 'mcnemar_p': round(mcnemar_exact(tot['fixed'], tot['broken']), 6)},
        'behaviour': {'edited_segments': beh['edited'], 'edits': beh['edits'], 'abstained': beh['abstained'],
                      'tool_calls_per_seg': round(beh['tool_calls'] / n_seg, 3) if n_seg else None,
                      'prompt_tokens_per_seg': round(beh['prompt_tokens'] / n_seg, 1) if n_seg else None,
                      'completion_tokens_per_seg': round(beh['completion_tokens'] / n_seg, 1) if n_seg else None,
                      'latency_s_per_seg': round(beh['latency_s'] / n_seg, 3) if n_seg else None},
        'per_call': per_call,
    }


def headline(s):
    """One line for the [metrics] log line."""
    e, w, ew, h = s['entity_acc'], s['wer'], s['entity_wer'], s['harm']
    return (f"entity_acc={e['acc']} (n={e['n']}, h0 {e['h0_acc']}) wer={w['wer']} (h0 {w['h0_wer']}) "
            f"entity_wer={ew['wer']} (h0 {ew['h0_wer']}) raw_cased_entity_acc={s['entity_acc_raw_cased']['acc']} "
            f"fixed={h['entities_fixed']} broken={h['entities_broken']} worse_segments={h['segments_worse']} "
            f"better_segments={h['segments_better']}")
