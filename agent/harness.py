"""The harness around the LLM (README, System): output contract, evidence rule and acoustic (CTC) check.

Both checks are computed for every edit the agent proposes, whatever the other one says (CLAUDE.md, Run outputs), so
that tau can be tuned and E4's variants without the evidence rule or without the CTC check can be scored from one
run's logged edits. An edit is kept when it passes the checks that the configuration switches on.

Evidence rule: every word an edit brings in (compared lower-case, letters and digits only) must appear in the n-best
alternatives or in a tool result obtained for this segment: a listen/redecode transcript, a lookup_terms entry or a
search_docs passage. A call's own hint words are not evidence from that call. verify results are not evidence.
CTC check: verify's delta (CTC log-likelihood of the edited sentence minus that of h0) must be at least tau.
"""
from agent.prompts import simple
from agent.schema import apply, changed_words, validate

EVIDENCE_TOOLS = ('listen_full', 'listen_span', 'redecode_with_hints', 'lookup_terms', 'search_docs')


def texts_of(name, result):
    if not isinstance(result, dict):
        return []
    if name in ('listen_full', 'listen_span', 'redecode_with_hints'):
        return [result.get('text') or '']
    if name == 'lookup_terms':
        return [t.get('term', '') for t in result.get('terms', [])]
    if name == 'search_docs':
        return [p.get('text', '') for p in result.get('passages', [])]
    return []


def evidence_sources(rec, tool_log):
    """[(source name, set of words, hint words)] for one segment."""
    srcs = [('nbest', {simple(w) for w in alt['text'].split()}, set()) for alt in rec['nbest']]
    for call in tool_log:
        if not call.get('ok') or call['name'] not in EVIDENCE_TOOLS:
            continue
        hints = {simple(w) for w in (call.get('args') or {}).get('hints') or [] for w in str(w).split()}
        for text in texts_of(call['name'], call.get('result')):
            srcs.append((call['name'], {simple(w) for w in str(text).split()}, hints))
    return srcs


def check_evidence(words, edit, srcs):
    """(passes, [(word, first source that has it)])."""
    found = []
    for w in changed_words(words, edit):
        src = next((name for name, vocab, hints in srcs if w in vocab and w not in hints), None)
        if src is None:
            return False, found + [(w, None)]
        found.append((w, src))
    return True, found


def decide(rec, answer, tool_log, verify, cfg):
    """Apply the contract and the checks to the agent's final answer.
    verify(edit) -> a tool response {ok, result: {delta, ...}}; called for every well-formed proposed edit.
    Returns (final words, kept edits, proposed edits with their checks, contract problems)."""
    words = rec['words']
    edits, problems = validate(answer, len(words))
    srcs = evidence_sources(rec, tool_log)
    proposed = []
    for ed in edits:
        ev_ok, found = check_evidence(words, ed, srcs)
        v = verify({k: ed[k] for k in ('w_start', 'w_end', 'replacement')})
        delta = (v.get('result') or {}).get('delta') if v.get('ok') else None
        ctc_ok = delta is not None and delta >= cfg['tau']
        keep = (ev_ok or not cfg.get('evidence_rule', True)) and (ctc_ok or not cfg.get('ctc_check', True))
        proposed.append({**ed, 'evidence_ok': ev_ok, 'evidence_words': found, 'delta': delta, 'ctc_ok': ctc_ok,
                         'kept': keep})
    kept = [{k: p[k] for k in ('w_start', 'w_end', 'replacement')} for p in proposed if p['kept']]
    return apply(words, kept), kept, proposed, problems
