"""The edit contract (README, System; CLAUDE.md, Contracts), shared by the ASR tools, the harness and the metrics.

A span is a half-open range [w_start, w_end) of h0 word indices. An edit {w_start, w_end, replacement} replaces h0's
words w_start .. w_end - 1 by `replacement`, a string of at most 4 words: w_start == w_end inserts before word w_start
(at the end when it equals the number of words), and an empty replacement deletes. A segment gets at most 3 edits,
which may not overlap, or abstains. FINAL_SCHEMA is the JSON schema of the agent's final answer (vLLM structured
output); validate() checks an answer against the segment and returns the edits it keeps and the reasons for the rest.
"""
MAX_EDITS = 3
MAX_REPLACEMENT_WORDS = 4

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


def validate(answer, n_words, words=None):
    """(edits, problems): the well-formed edits of an answer, sorted by position, and why any were rejected. An
    answer that is not a dict with a list of edits is one problem; `abstain: true` keeps no edits. Given h0's `words`,
    an edit that changes nothing (its replacement equals the span) is dropped too."""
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
