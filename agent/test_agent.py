"""Unit tests for the agent's contract and harness. Run: /opt/p10/venvs/llm/bin/python -I agent/test_agent.py"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent import harness, schema  # noqa: E402
from agent.prompts import nbest_diffs, segment_prompt  # noqa: E402

WORDS = 'Thank you , Jock . Quint Freeland is here'.split()


class Contract(unittest.TestCase):
    def test_validate_keeps_good_edits_sorted(self):
        edits, problems = schema.validate({'abstain': False, 'edits': [
            {'w_start': 5, 'w_end': 6, 'replacement': 'Clint'}, {'w_start': 3, 'w_end': 4, 'replacement': 'Joc'}]}, 9)
        self.assertEqual([e['w_start'] for e in edits], [3, 5])
        self.assertEqual(problems, [])

    def test_abstain_wins(self):
        edits, problems = schema.validate({'abstain': True, 'edits': [{'w_start': 3, 'w_end': 4, 'replacement': 'Joc'}]}, 9)
        self.assertEqual((edits, problems), ([], []))

    def test_rejections(self):
        edits, problems = schema.validate({'abstain': False, 'edits': [
            {'w_start': 3, 'w_end': 12, 'replacement': 'x'},                 # out of range
            {'w_start': 0, 'w_end': 1, 'replacement': 'a b c d e'},          # 5 words
            {'w_start': 2, 'w_end': 2, 'replacement': ' '},                  # empty insertion
            {'w_start': 'a', 'w_end': 1, 'replacement': 'x'}]}, 9)           # not an int (only 3 are read)
        self.assertEqual(edits, [])
        self.assertEqual(len(problems), 4)

    def test_overlap_dropped(self):
        edits, problems = schema.validate({'abstain': False, 'edits': [
            {'w_start': 3, 'w_end': 5, 'replacement': 'Joc.'}, {'w_start': 4, 'w_end': 6, 'replacement': 'x'}]}, 9)
        self.assertEqual(len(edits), 1)
        self.assertIn('overlaps', problems[0])

    def test_noop_edit_dropped(self):
        edits, problems = schema.validate({'abstain': False, 'edits': [
            {'w_start': 3, 'w_end': 4, 'replacement': 'Jock'}, {'w_start': 5, 'w_end': 6, 'replacement': 'Clint'}]}, 9, WORDS)
        self.assertEqual([e['replacement'] for e in edits], ['Clint'])
        self.assertIn('changes nothing', problems[0])

    def test_fit_keeps_h0s_case_and_punctuation(self):
        w = "be Jack O'Rour , Quint Freeland, Senior".split()
        self.assertEqual(schema.fit(w, 4, 6, 'Clint Freeland'), 'Clint Freeland,')
        self.assertEqual(schema.fit(w, 4, 5, 'clint'), 'Clint')
        self.assertEqual(schema.fit(w, 1, 2, 'joc'), 'Joc')
        self.assertEqual(schema.fit(w, 3, 3, 'and'), 'and')     # an insertion stays as written
        self.assertEqual(schema.fit(w, 1, 3, ''), '')           # a deletion too
        edits, _ = schema.validate({'abstain': False, 'edits': [{'w_start': 4, 'w_end': 6,
                                                                  'replacement': 'Quint Freeland'}]}, len(w), w)
        self.assertEqual(edits, [])                             # only the comma differed: no change

    def test_apply(self):
        out = schema.apply(WORDS, [{'w_start': 3, 'w_end': 4, 'replacement': 'Joc'},
                                   {'w_start': 5, 'w_end': 5, 'replacement': 'and'},
                                   {'w_start': 7, 'w_end': 8, 'replacement': ''}])
        self.assertEqual(out, 'Thank you , Joc . and Quint Freeland here'.split())

    def test_changed_words(self):
        self.assertEqual(schema.changed_words(WORDS, {'w_start': 5, 'w_end': 7, 'replacement': 'Clint Freeland'}),
                         ['clint'])


class Harness(unittest.TestCase):
    def setUp(self):
        self.rec = {'words': WORDS, 'nbest': [{'text': ' '.join(WORDS)}, {'text': 'Thank you , Jock . Clint Freeland is here'}]}

    def verify_with(self, delta):
        calls = []

        def verify(edit):
            calls.append(edit)
            return {'ok': True, 'result': {'delta': delta}}
        return verify, calls

    def test_evidence_from_nbest_and_ctc(self):
        verify, calls = self.verify_with(1.5)
        ans = {'abstain': False, 'edits': [{'w_start': 5, 'w_end': 6, 'replacement': 'Clint'},
                                           {'w_start': 3, 'w_end': 4, 'replacement': 'Joc'}]}
        final, kept, proposed, problems = harness.decide(self.rec, ans, [], verify, {'tau': 0.0})
        self.assertEqual(len(calls), 2)                       # both edits verified
        by = {p['replacement']: p for p in proposed}
        self.assertTrue(by['Clint']['evidence_ok'])           # in the n-best
        self.assertFalse(by['Joc']['evidence_ok'])            # nowhere
        self.assertEqual([k['replacement'] for k in kept], ['Clint'])
        self.assertEqual(final[5], 'Clint')

    def test_hint_is_not_evidence_for_itself(self):
        verify, _ = self.verify_with(1.0)
        log = [{'name': 'listen_span', 'args': {'w_start': 3, 'w_end': 4, 'hints': ['Joc']}, 'ok': True,
                'result': {'text': 'thanks Joc'}},
               {'name': 'lookup_terms', 'args': {'w_start': 3, 'w_end': 4}, 'ok': True,
                'result': {'terms': [{'term': 'freeland'}]}}]
        ans = {'abstain': False, 'edits': [{'w_start': 3, 'w_end': 4, 'replacement': 'Joc'}]}
        _, kept, proposed, _ = harness.decide(self.rec, ans, log, verify, {'tau': 0.0})
        self.assertFalse(proposed[0]['evidence_ok'])
        log.append({'name': 'lookup_terms', 'args': {'w_start': 3, 'w_end': 4}, 'ok': True,
                    'result': {'terms': [{'term': 'joc'}]}})
        _, kept, proposed, _ = harness.decide(self.rec, ans, log, verify, {'tau': 0.0})
        self.assertTrue(proposed[0]['evidence_ok'])
        self.assertEqual(len(kept), 1)

    def test_shortening_and_deletion_need_evidence_at_their_position(self):
        # gap 1: an edit that brings in no new word used to pass without any evidence
        verify, _ = self.verify_with(1.0)
        rec = {'words': "Jack O'Rour , President and CEO".split(),
               'nbest': [{'text': "Jack O'Rour , President and CEO"}, {'text': "Jack O'Rourke , President and CEO"}]}
        shorten = {'abstain': False, 'edits': [{'w_start': 0, 'w_end': 2, 'replacement': 'Jack'}]}
        delete = {'abstain': False, 'edits': [{'w_start': 4, 'w_end': 5, 'replacement': ''}]}
        for ans in (shorten, delete):
            _, kept, proposed, _ = harness.decide(rec, ans, [], verify, {'tau': 0.0})
            self.assertFalse(proposed[0]['evidence_ok'])
            self.assertEqual(kept, [])
        # a transcript that has the shortened / deleted text at that position supports it
        log = [{'name': 'listen_full', 'args': {}, 'ok': True, 'result': {'text': 'Jack, President CEO'}}]
        for ans in (shorten, delete):
            _, kept, proposed, _ = harness.decide(rec, ans, log, verify, {'tau': 0.0})
            self.assertTrue(proposed[0]['evidence_ok'])
            self.assertEqual(proposed[0]['evidence_words'], [('position', 'listen_full')])
        # a listen_span result is aligned to the h0 words its audio covered
        span_log = [{'name': 'listen_span', 'args': {'w_start': 0, 'w_end': 2}, 'ok': True,
                     'result': {'text': 'Jack, President', 'covers': [0, 4]}}]
        _, kept, _, _ = harness.decide(rec, shorten, span_log, verify, {'tau': 0.0})
        self.assertEqual(len(kept), 1)

    def test_h0_words_in_the_nbest_are_no_evidence(self):
        # gap 2: the n-best list holds h0 itself, so any word of h0 used to count as evidence
        verify, _ = self.verify_with(1.0)
        rec = {'words': 'Thank you Quint Freeland and Mosaic'.split(),
               'nbest': [{'text': 'Thank you Quint Freeland and Mosaic'},
                         {'text': 'Thank you Clint Freeland and Mosaic'}]}
        to_mosaic = {'abstain': False, 'edits': [{'w_start': 2, 'w_end': 3, 'replacement': 'Mosaic'}]}
        _, kept, proposed, _ = harness.decide(rec, to_mosaic, [], verify, {'tau': 0.0})
        self.assertFalse(proposed[0]['evidence_ok'])      # "Mosaic" is only h0's own word
        self.assertEqual(kept, [])
        to_clint = {'abstain': False, 'edits': [{'w_start': 2, 'w_end': 3, 'replacement': 'Clint'}]}
        _, kept, proposed, _ = harness.decide(rec, to_clint, [], verify, {'tau': 0.0})
        self.assertTrue(proposed[0]['evidence_ok'])       # where the alternative differs from h0
        self.assertEqual(proposed[0]['evidence_words'], [('clint', 'nbest')])

    def test_bare_string_hint_is_excluded_too(self):
        verify, _ = self.verify_with(1.0)
        log = [{'name': 'listen_span', 'args': {'w_start': 3, 'w_end': 4, 'hints': 'Joc'}, 'ok': True,
                'result': {'text': 'thanks Joc', 'covers': [0, 9]}}]
        ans = {'abstain': False, 'edits': [{'w_start': 3, 'w_end': 4, 'replacement': 'Joc'}]}
        _, kept, proposed, _ = harness.decide(self.rec, ans, log, verify, {'tau': 0.0})
        self.assertFalse(proposed[0]['evidence_ok'])

    def test_nbest_word_that_h0_has_elsewhere_is_no_evidence(self):
        verify, _ = self.verify_with(1.0)
        rec = {'words': 'Thank you Quint Freeland and Clint'.split(),
               'nbest': [{'text': 'Thank you Clint Freeland and Clint'}]}
        ans = {'abstain': False, 'edits': [{'w_start': 2, 'w_end': 3, 'replacement': 'Clint'}]}
        _, kept, proposed, _ = harness.decide(rec, ans, [], verify, {'tau': 0.0})
        self.assertFalse(proposed[0]['evidence_ok'])

    def test_near_copy_of_a_hint_is_no_evidence(self):
        self.assertTrue(harness.hinted('gagnons', {'gagnon'}))
        self.assertTrue(harness.hinted('gagnon', {'gagnon'}))
        self.assertFalse(harness.hinted('gag', {'gagnon'}))
        verify, _ = self.verify_with(1.0)
        rec = {'words': 'thanks Laura Gannon'.split(), 'nbest': [{'text': 'thanks Laura Gannon'}]}
        log = [{'name': 'listen_full', 'args': {'hints': ['Gagnon']}, 'ok': True, 'result': {'text': "thanks Laura Gagnon's"}}]
        ans = {'abstain': False, 'edits': [{'w_start': 2, 'w_end': 3, 'replacement': "Gagnon's"}]}
        _, kept, proposed, _ = harness.decide(rec, ans, log, verify, {'tau': 0.0})
        self.assertFalse(proposed[0]['evidence_ok'])

    def test_ctc_check_and_switches(self):
        verify, _ = self.verify_with(-2.0)
        ans = {'abstain': False, 'edits': [{'w_start': 5, 'w_end': 6, 'replacement': 'Clint'}]}
        _, kept, proposed, _ = harness.decide(self.rec, ans, [], verify, {'tau': 0.0})
        self.assertEqual((proposed[0]['evidence_ok'], proposed[0]['ctc_ok'], kept), (True, False, []))
        _, kept, _, _ = harness.decide(self.rec, ans, [], verify, {'tau': 0.0, 'ctc_check': False})
        self.assertEqual(len(kept), 1)


class _Msg:
    def __init__(self, content):
        self.content, self.tool_calls = content, None


class _Resp:
    def __init__(self, content):
        self.choices = [type('C', (), {'message': _Msg(content)})()]
        self.usage = None


class _FakeLLM:
    def __init__(self, answers):
        self.answers, self.calls = list(answers), 0

    def chat(self, **kw):
        self.calls += 1
        return _Resp(self.answers.pop(0))


class _NoTools:
    def call(self, name, uid, args):
        return {'ok': True, 'result': {'delta': 1.0}}


class Loop(unittest.TestCase):
    rec = {'utt_id': 'x_0000', 'call': 'x', 'h0': ' '.join(WORDS), 'words': WORDS, 'word_conf': [0.9] * 9,
           'nbest': [{'text': ' '.join(WORDS)}]}
    cfg = {'tools': [], 'budget': 8, 'theta': 0.5, 'tau': 0.0}

    def test_non_object_json_abstains_without_crashing(self):
        from agent.react import run_segment
        llm = _FakeLLM(['[]', '"no"'])
        out = run_segment(self.rec, llm, _NoTools(), self.cfg)
        self.assertTrue(out['abstain'])
        self.assertEqual(llm.calls, 2)   # one repair attempt

    def test_still_invalid_after_repair_abstains(self):
        from agent.react import run_segment
        bad = '{"abstain": false, "edits": [{"w_start": 5, "w_end": 6, "replacement": "Clint"}, {"w_start": 5, "w_end": 7, "replacement": "x"}]}'
        out = run_segment(self.rec, _FakeLLM([bad, bad]), _NoTools(), self.cfg)
        self.assertTrue(out['abstain'])
        self.assertEqual(out['edits'], [])


    def test_without_the_contract_a_sentence_becomes_edits(self):
        from agent.react import run_segment
        cfg = {**self.cfg, 'output_contract': False}
        llm = _FakeLLM(['Corrected transcript: "Thank you, Jock. Clint Freeland is there"'])
        out = run_segment(self.rec, llm, _NoTools(), cfg)
        self.assertEqual(llm.calls, 1)  # no schema, no repair
        self.assertEqual(out['sentence'], 'Thank you, Jock. Clint Freeland is there')
        self.assertEqual([(p['w_start'], p['w_end'], p['replacement']) for p in out['proposed']],
                         [(5, 6, 'Clint'), (8, 9, 'there')])

    def test_sentence_of_strips_numbers_and_marks(self):
        self.assertEqual(schema.sentence_of('0:Thank 1:you 2:, 3:Jock* 4:. 5:Clint', WORDS), 'Thank you , Jock . Clint')
        self.assertEqual(schema.sentence_of('Sure.\nThank you, Jock. Quint Freeland is here', WORDS),
                         'Thank you, Jock. Quint Freeland is here')
        self.assertEqual(schema.edits_from_sentence(WORDS, 'Thank you, Jock. Quint Freeland is here'), [])

    def test_sentence_of_keeps_times_in_the_plain_form(self):
        words = 'The call starts at 8:30 a.m. Eastern'.split()
        self.assertEqual(schema.sentence_of('The call starts at 8:30 a.m. Eastern', words), ' '.join(words))
        self.assertEqual(schema.edits_from_sentence(words, schema.sentence_of(' '.join(words), words)), [])
        self.assertEqual(schema.sentence_of('0:The 1:call 2:starts 3:at 4:8:30 5:a.m. 6:Eastern', words), ' '.join(words))

    def test_span_values_are_coerced_to_integers(self):
        from agent.tools import to_exclusive
        self.assertEqual(to_exclusive({'w_first': '5', 'w_last': 5.0}), {'w_start': 5, 'w_end': 6})
        self.assertEqual(to_exclusive({'w_first': 5, 'w_last': 'x', 'hints': ['a']}), {'hints': ['a']})
        self.assertEqual(to_exclusive({'w_first': True, 'w_last': 1}), {})
        ans = schema.from_inclusive({'abstain': False, 'edits': [{'w_first': '5', 'w_last': '5', 'replacement': 'X'}]})
        self.assertEqual(ans['edits'], [{'replacement': 'X', 'w_start': 5, 'w_end': 6}])

    def test_without_the_contract_long_edits_reach_the_checks(self):
        verify_calls = []

        def verify(edit):
            verify_calls.append(edit)
            return {'ok': True, 'result': {'delta': 1.0}}
        rec = {'words': WORDS, 'nbest': [{'text': ' '.join(WORDS)}]}
        eds = [{'w_start': i, 'w_end': i + 1, 'replacement': 'a b c d e'} for i in (0, 3, 5, 8)]
        _, kept, proposed, problems = harness.decide(rec, {'abstain': False, 'edits': eds}, [], verify,
                                                     {'tau': 0.0, 'output_contract': False})
        self.assertEqual((len(proposed), len(verify_calls), problems), (4, 4, []))
        self.assertEqual(kept, [])  # no evidence for the new words


    def test_v3_final_answer_in_first_last_form(self):
        from agent.react import run_segment
        cfg = {**self.cfg, 'prompt': 'v3'}
        llm = _FakeLLM(['{"abstain": false, "edits": [{"w_first": 5, "w_last": 5, "replacement": "Clint"}]}'])
        out = run_segment(self.rec, llm, _NoTools(), cfg)
        self.assertEqual([(p['w_start'], p['w_end'], p['replacement']) for p in out['proposed']], [(5, 6, 'Clint')])


class Prompts(unittest.TestCase):
    def test_v3_inclusive_spans(self):
        from agent.tools import inclusive_view, openai_tools, to_exclusive
        t = openai_tools(['lookup_terms', 'verify'], inclusive=True)
        self.assertEqual(t[0]['function']['parameters']['required'], ['w_first', 'w_last'])
        self.assertNotIn('w_start', t[0]['function']['parameters']['properties'])
        self.assertIn('w_first to w_last', t[0]['function']['description'])
        self.assertEqual(t[1]['function']['parameters']['required'], ['w_first', 'w_last', 'replacement'])
        self.assertEqual(openai_tools(['lookup_terms'])[0]['function']['parameters']['required'], ['w_start', 'w_end'])
        self.assertEqual(to_exclusive({'w_first': 6, 'w_last': 6, 'hints': ['x']}),
                         {'hints': ['x'], 'w_start': 6, 'w_end': 7})
        self.assertEqual(to_exclusive({'w_first': 9, 'w_last': 8}), {'w_start': 9, 'w_end': 9})  # the gap before 9
        self.assertEqual(to_exclusive({'query': 'x'}), {'query': 'x'})
        self.assertEqual(inclusive_view({'span': [6, 7], 'covers': [4, 9], 'text': 'a'}),
                         {'span': [6, 6], 'covers': [4, 8], 'text': 'a'})
        ans = schema.from_inclusive({'abstain': False, 'edits': [{'w_first': 5, 'w_last': 5, 'replacement': 'Clint'}]})
        self.assertEqual(ans['edits'], [{'replacement': 'Clint', 'w_start': 5, 'w_end': 6}])
        rec = {'words': WORDS, 'word_conf': [0.9] * 9, 'nbest': [{'text': 'Thank you , Jock . Clint Freeland is here'}]}
        self.assertIn('- words 5-5 "Quint" -> "Clint"', segment_prompt(rec, 0.5, inclusive=True))
        self.assertIn('- [5, 6) "Quint" -> "Clint"', segment_prompt(rec, 0.5))
        from agent.prompts import SPAN_RULE_V3, system_prompt
        v3 = system_prompt(['listen_full', 'listen_span', 'verify', 'lookup_terms', 'search_docs'], 8, 'v3')
        self.assertIn(SPAN_RULE_V3, v3)
        self.assertIn('w_first and w_last, the first and the last word replaced', v3)
        self.assertNotIn('[w_start, w_end)', v3)

    def test_nbest_diffs(self):
        diffs = nbest_diffs(WORDS, [{'text': 'Thank you , Jock . Clint Freeland is here'},
                                    {'text': 'Thank you , Jock . Quint Freeland is'}])
        self.assertIn((5, 6, 'Clint'), diffs)
        self.assertIn((8, 9, ''), diffs)

    def test_prompt_v2_spans_and_listening(self):
        from agent.prompts import SPAN_RULE, system_prompt
        tools = ['listen_full', 'listen_span', 'verify', 'lookup_terms', 'search_docs']
        v1, v2 = system_prompt(tools, 8), system_prompt(tools, 8, 'v2')
        self.assertNotIn(SPAN_RULE, v1)
        self.assertIn(SPAN_RULE, v2)
        self.assertIn('1. Call listen_full first', v2)
        kb = system_prompt(['lookup_terms', 'search_docs'], 8, 'v2')
        self.assertNotIn('listen_full', kb)
        self.assertIn('1. List the candidate spans', kb)
        self.assertIn(SPAN_RULE, system_prompt([], 8, 'v2'))

    def test_punctuation_only_alternatives_are_no_differences(self):
        w = 'the mosaic Company , Quint Freeland, A big'.split()
        alts = [{'text': 'the mosaic Company -- Quint Freeland A big'}, {'text': 'the Mosaic company Quint Freeland a big'}]
        self.assertEqual(nbest_diffs(w, alts), [])
        self.assertEqual(nbest_diffs(w, [{'text': 'the mosaic Company Clint Freeland A big'}]), [(4, 5, 'Clint')])

    def test_case_variants_for_verify(self):
        w = 'the mosaic Company , Quint Freeland, A big'.split()
        self.assertEqual(schema.case_variants(w, 1, 2, 'Mosaic'), ['Mosaic', 'mosaic'])
        self.assertEqual(schema.case_variants(w, 4, 6, 'clint freeland'), ['Clint Freeland,', 'clint freeland,'])
        self.assertEqual(schema.case_variants(w, 8, 8, 'and'), ['and'])

    def test_segment_prompt_marks(self):
        rec = {'words': WORDS, 'word_conf': [0.99] * 9, 'nbest': [{'text': ' '.join(WORDS)},
                                                                 {'text': 'Thank you , Jock . Clint Freeland is here'}]}
        p = segment_prompt(rec, theta=0.5)
        self.assertIn('5:Quint*', p)
        self.assertIn('3:Jock ', p)
        self.assertIn('"Quint" -> "Clint"', p)


if __name__ == '__main__':
    unittest.main(verbosity=1)
