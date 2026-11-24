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

    def test_ctc_check_and_switches(self):
        verify, _ = self.verify_with(-2.0)
        ans = {'abstain': False, 'edits': [{'w_start': 5, 'w_end': 6, 'replacement': 'Clint'}]}
        _, kept, proposed, _ = harness.decide(self.rec, ans, [], verify, {'tau': 0.0})
        self.assertEqual((proposed[0]['evidence_ok'], proposed[0]['ctc_ok'], kept), (True, False, []))
        _, kept, _, _ = harness.decide(self.rec, ans, [], verify, {'tau': 0.0, 'ctc_check': False})
        self.assertEqual(len(kept), 1)


class Prompts(unittest.TestCase):
    def test_nbest_diffs(self):
        diffs = nbest_diffs(WORDS, [{'text': 'Thank you , Jock . Clint Freeland is here'},
                                    {'text': 'Thank you , Jock . Quint Freeland is'}])
        self.assertIn((5, 6, 'Clint'), diffs)
        self.assertIn((8, 9, ''), diffs)

    def test_segment_prompt_marks(self):
        rec = {'words': WORDS, 'word_conf': [0.99] * 9, 'nbest': [{'text': ' '.join(WORDS)},
                                                                 {'text': 'Thank you , Jock . Clint Freeland is here'}]}
        p = segment_prompt(rec, theta=0.5)
        self.assertIn('5:Quint*', p)
        self.assertIn('3:Jock ', p)
        self.assertIn('"Quint" -> "Clint"', p)


if __name__ == '__main__':
    unittest.main(verbosity=1)
