"""The edit contract (README, System; CLAUDE.md, Contracts), shared by the ASR tools, the harness and the metrics.

A span is a half-open range [w_start, w_end) of h0 word indices. An edit {w_start, w_end, replacement} replaces h0's
words w_start .. w_end - 1 by `replacement`, a string of at most 4 words: w_start == w_end inserts before word w_start
(at the end when it equals the number of words), and an empty replacement deletes. A segment gets at most 3 edits,
which may not overlap, or abstains. FINAL_SCHEMA is the JSON schema of the agent's final answer (vLLM structured
output); validate() checks an answer against the segment and returns the edits it keeps and the reasons for the rest.
"""
import json
import re

MAX_EDITS = 3
MAX_REPLACEMENT_WORDS = 4
SENTENCE_PUNCT = re.compile(r'[.,;:?!]+$')

FINAL_SCHEMA = {
    'type': 'object',
    'properties': {
        'abstain': {'type': 'boolean'},
        'edits': {
            'type': 'array',
            'maxItems': MAX_EDITS,
            'items': {
                'type': 'object',
                'properties': {
                    'w_start': {'type': 'integer', 'minimum': 0},
                    'w_end': {'type': 'integer', 'minimum': 0},
                    'replacement': {'type': 'string'},
                    'evidence': {'type': 'string'},
                },
                'required': ['w_start', 'w_end', 'replacement'],
            },
        },
    },
    'required': ['abstain', 'edits'],
}


FINAL_SCHEMA_V3 = json.loads(json.dumps(FINAL_SCHEMA))  # prompt v3: each edit's span as its first and last word
_v3_item = FINAL_SCHEMA_V3['properties']['edits']['items']
_v3_item['properties'] = {'w_first': {'type': 'integer', 'minimum': 0}, 'w_last': {'type': 'integer', 'minimum': -1},
                          **{k: v for k, v in _v3_item['properties'].items() if k not in ('w_start', 'w_end')}}
_v3_item['required'] = ['w_first', 'w_last', 'replacement']


def as_index(v):
    """An integral word index from a model's JSON (5, 5.0 or "5"), or None (bools and anything else)."""
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, float) and v.is_integer():
        return int(v)
    if isinstance(v, str) and re.fullmatch(r'\s*-?\d+\s*', v):
        return int(v)
    return None


def from_inclusive(answer):
    """A v3 final answer (spans as w_first and w_last, inclusive) in the contract's form [w_start, w_end)."""
    if not isinstance(answer, dict) or not isinstance(answer.get('edits'), list):
        return answer
    edits = []
    for e in answer['edits']:
        if isinstance(e, dict) and ('w_first' in e or 'w_last' in e):
            first, last = as_index(e.get('w_first')), as_index(e.get('w_last'))
            e = {k: v for k, v in e.items() if k not in ('w_first', 'w_last')}
            if first is not None and last is not None:  # otherwise validate() reports the missing span
                e = {**e, 'w_start': first, 'w_end': last + 1}
        edits.append(e)
    return {**answer, 'edits': edits}


def fit(words, s, t, replacement):
    """The replacement in h0's form, so that case and punctuation do not count as changes (verify's CTC delta scores
    the cased, punctuated text; the metrics ignore both): a replacement word in lower case takes the capital of the h0
    word it replaces (the first span word when the counts differ), and the replacement takes the trailing sentence
    punctuation of the span's last word when it has none of its own. Insertions and deletions are left as they are."""
    rw = replacement.split()
    if not rw or s == t:
        return ' '.join(rw)
    span = words[s:t]
    out = []
    for i, w in enumerate(rw):
        ref = span[i] if len(rw) == len(span) else (span[0] if i == 0 else None)
        if ref and ref[:1].isupper() and w.islower():
            w = w[:1].upper() + w[1:]
        out.append(w)
    tail = SENTENCE_PUNCT.search(span[-1])
    if tail and not SENTENCE_PUNCT.search(out[-1]):
        out[-1] += tail.group(0)
    return ' '.join(out)


def case_variants(words, s, t, replacement):
    """The spellings of a replacement that differ only in case, each with h0's trailing punctuation: as written, as
    fit() writes it, and in the case pattern of the replaced words (each word lower-cased or capitalized like the h0 word
    it replaces, when the counts match). verify scores them all, since case is no acoustic evidence."""
    rw = replacement.split()
    out = [fit(words, s, t, replacement)]
    if rw and s < t:
        span = words[s:t]
        tail = SENTENCE_PUNCT.search(span[-1])
        punct = lambda ws: ws[:-1] + [ws[-1] + tail.group(0)] if tail and not SENTENCE_PUNCT.search(ws[-1]) else ws  # noqa: E731
        out.append(' '.join(punct(list(rw))))
        if len(rw) == len(span):
            pattern = [w[:1].upper() + w[1:] if h[:1].isupper() else w.lower() for w, h in zip(rw, span)]
            out.append(' '.join(punct(pattern)))
    else:
        out.append(' '.join(rw))
    return list(dict.fromkeys(out))


def validate(answer, n_words, words=None):
    """(edits, problems): the well-formed edits of an answer, sorted by position, and why any were rejected. An
    answer that is not a dict with a list of edits is one problem; `abstain: true` keeps no edits. Given h0's `words`,
    each replacement is put in h0's form (fit) and an edit that then changes nothing is dropped."""
    if not isinstance(answer, dict) or not isinstance(answer.get('edits', []), list):
        return [], ['the answer is not an object with an "edits" list']
    if answer.get('abstain') is True:
        return [], []
    raw = answer.get('edits') or []
    problems, edits = [], []
    if len(raw) > MAX_EDITS:
        problems.append(f'{len(raw)} edits; at most {MAX_EDITS} are allowed, the first {MAX_EDITS} were kept')
        raw = raw[:MAX_EDITS]
    for k, e in enumerate(raw):
        if not isinstance(e, dict):
            problems.append(f'edit {k} is not an object')
            continue
        s, t, rep = e.get('w_start'), e.get('w_end'), e.get('replacement', '')
        if not isinstance(s, int) or not isinstance(t, int) or isinstance(s, bool) or isinstance(t, bool):
            problems.append(f'edit {k}: w_start and w_end must be integers')
            continue
        if not isinstance(rep, str):
            problems.append(f'edit {k}: replacement must be a string')
            continue
        if not 0 <= s <= t <= n_words:
            problems.append(f'edit {k}: span [{s}, {t}) is outside the {n_words} words of h0')
            continue
        if len(rep.split()) > MAX_REPLACEMENT_WORDS:
            problems.append(f'edit {k}: the replacement has more than {MAX_REPLACEMENT_WORDS} words')
            continue
        if s == t and not rep.strip():
            problems.append(f'edit {k}: an empty insertion changes nothing')
            continue
        if words is not None:
            rep = fit(words, s, t, rep)
        if words is not None and ' '.join(rep.split()) == ' '.join(words[s:t]):
            problems.append(f'edit {k}: the replacement equals the span; it changes nothing')
            continue
        edits.append({'w_start': s, 'w_end': t, 'replacement': ' '.join(rep.split()),
                      **({'evidence': e['evidence']} if isinstance(e.get('evidence'), str) else {})})
    edits.sort(key=lambda e: (e['w_start'], e['w_end']))
    kept = []
    for e in edits:  # edits may touch but not overlap; two insertions at one position overlap
        if kept and (e['w_start'] < kept[-1]['w_end'] or
                     (e['w_start'] == kept[-1]['w_start'] == kept[-1]['w_end'] == e['w_end'])):
            problems.append(f"edit [{e['w_start']}, {e['w_end']}) overlaps an earlier edit and was dropped")
            continue
        kept.append(e)
    return kept, problems


_NUMBERED = re.compile(r'^\d+:')


def sentence_of(raw, words):
    """The corrected sentence in a free-text final answer: the line closest to h0 (an answer may add a label or a
    comment), without surrounding quotes, a short leading label ("Corrected transcript:"), word numbers or marks."""
    def simple(w):
        return re.sub(r'[^a-z0-9]+', '', w.lower())
    h0 = {simple(w) for w in words} - {''}
    lines = [x.strip().strip('`').strip() for x in (raw or '').splitlines()]
    lines = [x for x in lines if x]
    if not lines:
        return ''
    best = max(lines, key=lambda x: len({simple(w) for w in x.split()} & h0))
    head, sep, tail = best.partition(':')
    if sep and len(head.split()) <= 4 and not _NUMBERED.match(best) and not (set(map(simple, head.split())) & h0):
        best = tail
    toks = best.strip().strip('"\u201c\u201d').split()
    if toks and toks[0].startswith('0:'):  # the numbered form "0:word 1:word ...": one number per word goes
        toks = [_NUMBERED.sub('', w) for w in toks]  # (a plain "8:30" or "3:1" keeps its digits)
    toks = [w.rstrip('*') if len(w) > 1 else w for w in toks]
    return ' '.join(w for w in toks if w)


def edits_from_sentence(words, sentence):
    """E4 without the output contract (README, Experiments): the agent's corrected sentence aligned to h0 with
    edit_eval.lev_align (over case- and punctuation-free words, as the n-best differences are), as edits over h0's
    word indices, with no limit on their number or length."""
    from agent.prompts import nbest_diffs
    if not sentence.strip():
        return []
    return [{'w_start': s, 'w_end': e, 'replacement': alt}
            for s, e, alt in nbest_diffs(words, [{'text': sentence}], max_items=10 ** 6)]


def apply(words, edits):
    """h0's words with the (validated, non-overlapping) edits applied."""
    out, i = [], 0
    for e in sorted(edits, key=lambda e: (e['w_start'], e['w_end'])):
        out.extend(words[i:e['w_start']])
        out.extend(e['replacement'].split())
        i = max(i, e['w_end'])
    out.extend(words[i:])
    return out


def changed_words(words, edit):
    """The words an edit brings in that its span did not already have (lower-cased, letters and digits only): what
    the evidence rule must find support for."""
    import re
    norm = lambda w: re.sub(r'[^a-z0-9]+', '', w.lower())  # noqa: E731
    old = {norm(w) for w in words[edit['w_start']:edit['w_end']]}
    return [n for n in (norm(w) for w in edit['replacement'].split()) if n and n not in old]
