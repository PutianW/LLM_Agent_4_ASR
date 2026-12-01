"""Unit tests for eval/metrics.py. Run from the repo root, in the audio environment: python -I eval/test_metrics.py"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import metrics as M  # noqa: E402


def seg(words, punct=None, entities=(), utt_id='c_0000', call='c'):
    punct = punct or [''] * len(words)
    ents = [dict(id=str(k), type=t, group=g, s=s, e=e) for k, (s, e, t, g) in enumerate(entities)]
    return dict(utt_id=utt_id, call=call, words=words, punct=punct, entities=ents,
                ref=' '.join(w + p for w, p in zip(words, punct)))


def out(utt_id, hyp, h0, **kw):
    return dict(utt_id=utt_id, hyp=hyp, h0=h0, edits=kw.get('edits', []), abstain=kw.get('abstain', True),
                tool_calls=kw.get('tool_calls', []), tokens=kw.get('tokens', {'prompt': 0, 'completion': 0}),
                latency_s=kw.get('latency_s', 0.0))


class Normalization(unittest.TestCase):
    def test_norm_basics(self):
        self.assertEqual(M.norm('Good morning, Mr. Tom Shaw.'), ['good', 'morning', 'mister', 'tom', 'shaw'])
        self.assertEqual(M.norm(''), [])
        self.assertEqual(M.norm(None), [])

    def test_ref_norm_maps_entity_spans(self):
        g = seg(['Good', 'morning', 'Mr', 'Tom', 'Shaw', 'of', 'Mosaic'], ['', ',', '.', '', ',', '', '.'],
                [(3, 5, 'PERSON', 'core'), (6, 7, 'ORG', 'core')])
        words, spans = M.ref_norm(g)
        self.assertEqual(words, ['good', 'morning', 'mister', 'tom', 'shaw', 'of', 'mosaic'])
        self.assertEqual([(s, e) for _, s, e in spans], [(3, 5), (6, 7)])

    def test_entity_that_normalizes_to_nothing(self):
        g = seg(['we', '<inaudible>', 'said'], entities=[(1, 2, 'ORG', 'core')])
        words, spans = M.ref_norm(g)
        self.assertEqual(words, ['we', 'said'])
        self.assertEqual(spans[0][1:], (None, None))

    def test_span_mapping_when_normalization_changes_word_count(self):
        # "won't" becomes two words before the entity, "Q&A" two words inside it
        g = seg(["won't", 'see', 'the', 'Q&A', 'Team', 'now'], entities=[(3, 5, 'ORG', 'core')])
        words, spans = M.ref_norm(g)
        s, e = spans[0][1:]
        self.assertEqual(words[s:e], M.norm('Q&A Team'))
        self.assertEqual(words[:s], M.norm("won't see the"))

    def test_nested_entities(self):
        g = seg(['the', 'Bank', 'of', 'America', 'Tower'], entities=[(1, 5, 'ORG', 'core'), (3, 4, 'GPE', 'core')])
        words, spans = M.ref_norm(g)
        self.assertEqual([(s, e) for _, s, e in spans], [(1, 5), (3, 4)])
        self.assertEqual(words, ['the', 'bank', 'of', 'america', 'tower'])

    def test_repeated_periods_do_not_become_words(self):
        self.assertEqual(M.norm('the third quarter of 2019..'), M.norm('the third quarter of 2019.'))
        self.assertEqual(M.norm('in 2019.. Our results'), ['in', '2019', 'our', 'results'])
        self.assertEqual(M.norm('. Thanks'), ['thanks'])

    def test_dotted_abbreviations_and_html_entities(self):
        self.assertEqual(M.norm('in the U.S. and the U.K.'), M.norm('in the US and the UK'))
        self.assertEqual(M.norm('our P&amp;L'), M.norm('our P&L'))
        g = seg(['sales', 'in', 'the', 'US', 'grew'], entities=[(3, 4, 'GPE', 'core')])
        self.assertTrue(M.score_segment(g, 'Sales in the U.S. grew.', 'x')['entities'][0]['hyp'][0])
        self.assertTrue(M.score_segment(g, 'Sales in the U.S. grew.', 'x')['entities'][0]['hyp_raw'][0])

    def test_ellipsis_and_sentence_final_abbreviations(self):
        self.assertEqual(M.norm('about 20 million\u2026 in'), M.norm('about 20 million in'))
        g = seg(['growth', 'in', 'the', 'U.S'], ['', '', '', '.'], entities=[(3, 4, 'GPE', 'core')])
        r = M.score_segment(g, 'Growth in the U.S.', 'x')['entities'][0]
        self.assertTrue(r['hyp'][0])
        self.assertTrue(r['hyp_raw'][0])

    def test_stop_entities_do_not_cut_the_reference(self):
        g = seg(['twenty', 'five', 'and', 'Acme'], entities=[(2, 3, 'ORG', 'stop'), (3, 4, 'ORG', 'core')])
        words, spans = M.ref_norm(g)
        self.assertEqual(words, M.norm('twenty five and Acme'))
        self.assertEqual(spans[0][1:], (None, None))
        self.assertEqual(words[spans[1][1]:spans[1][2]], ['acme'])

    def test_cross_word_normalization_keeps_entities_honest(self):
        g = seg(["Acme's", 'been', 'strong'], entities=[(0, 1, 'ORG', 'core')])
        self.assertTrue(M.score_segment(g, "Acme's been strong", 'x')['entities'][0]['hyp'][0])
        self.assertFalse(M.score_segment(g, "Acne's been strong", 'x')['entities'][0]['hyp'][0])
        g = seg(['the', 'Fortune', '500', 'One', 'of', 'them'], ['', '', '.', '', '', ''], [(1, 3, 'ORG', 'core')])
        r = M.score_segment(g, g['ref'], g['ref'])
        self.assertTrue(r['entities'][0]['hyp'][0])
        self.assertEqual(r['err_hyp'], 0)
        g = seg(['in', 'Q4', 'One', 'thing'], ['', '.', '', ''], [(1, 2, 'GPE', 'quarter')])
        self.assertTrue(M.score_segment(g, g['ref'], g['ref'])['entities'][0]['hyp'][0])

    def test_nested_entities_around_ampersand(self):
        g = seg(['across', 'Coolers', '&', 'Equipment', 'and'],
                entities=[(1, 4, 'PRODUCT', 'core'), (1, 2, 'ORG', 'core'), (3, 4, 'ORG', 'core')])
        spoken = M.score_segment(g, 'across coolers and equipment and', 'x')
        self.assertEqual([e['hyp'][0] for e in spoken['entities']], [True, True, True])
        self.assertEqual(spoken['err_hyp'], 0)
        dropped = M.score_segment(g, 'across coolers equipment and', 'x')
        self.assertFalse(dropped['entities'][0]['hyp'][0])

    def test_tags_are_no_words_in_the_raw_view(self):
        g = seg(['we', '<inaudible>', 'grew'], ['', '.', ''])
        self.assertEqual(M.ref_raw(g)[0], ['we', 'grew'])

    def test_lone_ampersand_in_the_raw_view(self):
        g = seg(['Needham', '&', 'Company'], entities=[(0, 3, 'ORG', 'core')])
        self.assertTrue(M.score_segment(g, 'Needham & Company', 'x')['entities'][0]['hyp_raw'][0])
        self.assertTrue(M.score_segment(g, 'Needham and Company', 'x')['entities'][0]['hyp_raw'][0])

    def test_whole_text_fallback_maps_spans(self):
        # a number phrase across an entity edge: "twenty five" is one number in the whole text
        g = seg(['twenty', 'five', 'Acme', 'stores'], entities=[(2, 3, 'ORG', 'core')])
        words, spans = M.ref_norm(g)
        self.assertEqual(words, M.norm('twenty five Acme stores'))
        self.assertEqual(words[spans[0][1]:spans[0][2]], ['acme'])

    def test_ampersand_apostrophes_and_abbreviations_without_final_period(self):
        self.assertEqual(M.norm('Johnson & Johnson'), M.norm('Johnson and Johnson'))
        self.assertEqual(M.norm('R&D and Q&A'), M.norm('R and D and Q and A'))
        self.assertEqual(M.norm('the U.S wholesale market'), M.norm('the US wholesale market'))
        self.assertEqual(M.norm('U.S.-based'), ['us', 'based'])
        self.assertEqual(M.raw_words('McDonald\u2019s'), ["McDonald's"])
        self.assertEqual(M.norm('a 1.5% rise'), M.norm('a 1.5% rise'))  # decimals untouched
        self.assertEqual(M.norm('end. A new'), ['end', 'a', 'new'])

    def test_raw_words(self):
        self.assertEqual(M.raw_words("Thanks, O'Rourke. <inaudible> U.S. 8-K."), ['Thanks', "O'Rourke", 'US', '8-K'])


class EntityScoring(unittest.TestCase):
    def test_entity_correct_ignores_case_and_punct_in_norm_view(self):
        g = seg(['call', 'Tom', 'Shaw', 'now'], entities=[(1, 3, 'PERSON', 'core')])
        r = M.score_segment(g, 'Call tom shaw, now.', 'call Tom Shah now')
        e = r['entities'][0]
        self.assertTrue(e['hyp'][0])
        self.assertFalse(e['h0'][0])
        self.assertFalse(e['hyp_raw'][0])   # cased raw view: "tom" != "Tom"
        self.assertFalse(e['h0_raw'][0])    # "Shah" != "Shaw"

    def test_insertion_inside_entity_is_wrong_but_outside_is_not(self):
        g = seg(['ask', 'Jan', 'Kowalski', 'today'], entities=[(1, 3, 'PERSON', 'core')])
        inside = M.score_segment(g, 'ask Jan van Kowalski today', 'ask Jan Kowalski today')['entities'][0]
        self.assertFalse(inside['hyp'][0])
        self.assertEqual(inside['hyp'][1], 1)  # one inserted word
        outside = M.score_segment(g, 'ask so Jan Kowalski so today', 'x')['entities'][0]
        self.assertTrue(outside['hyp'][0])

    def test_fillers_are_removed_by_the_normalizer(self):
        g = seg(['ask', 'Jan', 'Kowalski', 'today'], entities=[(1, 3, 'PERSON', 'core')])
        r = M.score_segment(g, 'ask Jan uh Kowalski um today', 'x')
        self.assertTrue(r['entities'][0]['hyp'][0])
        self.assertEqual(r['err_hyp'], 0)

    def test_partial_entity_is_wrong(self):
        g = seg(['the', 'Mosaic', 'Company', 'said'], entities=[(1, 3, 'ORG', 'core')])
        e = M.score_segment(g, 'the Mosaic said', 'the Mosaic Company said')['entities'][0]
        self.assertFalse(e['hyp'][0])
        self.assertEqual(e['hyp'][1:], (1, 2))
        self.assertTrue(e['h0'][0])

    def test_numbers_normalize_the_same_way(self):
        g = seg(['revenue', 'of', '$20', 'million'])
        r = M.score_segment(g, 'revenue of twenty million dollars', 'revenue of $20 million')
        self.assertEqual(r['err_hyp'], 0)
        self.assertEqual(r['err_h0'], 0)


class RunScoring(unittest.TestCase):
    def setUp(self):
        self.segs = [
            seg(['thanks', 'Joc', 'and', 'Chris'], ['', ',', '', '.'],
                [(1, 2, 'PERSON', 'core'), (3, 4, 'PERSON', 'core')], utt_id='a_0', call='a'),
            seg(['our', 'GAAP', 'results', 'at', 'Mosaic'], entities=[(1, 2, 'ORG', 'fin'), (4, 5, 'ORG', 'core')],
                utt_id='a_1', call='a'),
            seg(['the', 'end'], entities=[(0, 1, 'ORG', 'stop')], utt_id='b_0', call='b'),
        ]

    def test_b0_scores(self):
        outs = [out('a_0', 'thanks jock and chris', 'thanks jock and chris'),
                out('a_1', 'our gap results at mosaic', 'our gap results at mosaic'),
                out('b_0', 'the end', 'the end')]
        s = M.score_run(self.segs, outs)
        self.assertEqual(s['entity_acc']['n'], 3)            # stop entity dropped, fin scored separately
        self.assertEqual(s['entity_acc']['correct'], 2)       # Joc wrong, Chris and Mosaic right
        self.assertEqual(s['entity_acc']['acc'], round(2 / 3, 4))
        self.assertEqual(s['separately_scored']['fin'], {'n': 1, 'correct': 0, 'acc': 0.0, 'h0_correct': 0, 'h0_acc': 0.0})
        self.assertEqual(s['wer']['ref_words'], 11)
        self.assertEqual(s['wer']['errors'], 2)
        self.assertEqual(s['harm']['entities_fixed'], 0)
        self.assertEqual(s['harm']['entities_broken'], 0)
        self.assertIsNone(s['harm']['harmful_edit_rate'])     # nothing changed
        self.assertEqual(s['entity_acc_raw_cased']['correct'], 0)  # all lower-case
        self.assertEqual(s['per_call']['a']['ent'], 3)
        self.assertEqual(s['per_call']['b']['ent'], 0)

    def test_harm(self):
        outs = [out('a_0', 'thanks Joc and Chris', 'thanks jock and chris', edits=[{'w_start': 1, 'w_end': 2,
                                                                                 'replacement': 'Joc'}], abstain=False),
                out('a_1', 'our GAAP results at Mosaics', 'our GAAP results at Mosaic', abstain=False,
                    edits=[{'w_start': 4, 'w_end': 5, 'replacement': 'Mosaics'}], tool_calls=[{}, {}],
                    tokens={'prompt': 100, 'completion': 10}, latency_s=2.0),
                out('b_0', 'the end', 'the end')]
        s = M.score_run(self.segs, outs)
        h = s['harm']
        self.assertEqual((h['segments_better'], h['segments_worse']), (1, 1))
        self.assertEqual(h['harmful_edit_rate'], 0.5)
        self.assertEqual(h['worse_share'], round(1 / 3, 4))
        self.assertEqual((h['entities_fixed'], h['entities_broken']), (1, 1))
        self.assertEqual(h['entity_break_rate'], 0.5)          # Chris and Mosaic were right in h0; Mosaic broke
        self.assertEqual(h['entity_fix_rate'], 1.0)            # Joc was wrong in h0 and is fixed
        self.assertEqual(s['entity_acc']['acc'], round(2 / 3, 4))
        self.assertEqual(s['entity_acc']['h0_acc'], round(2 / 3, 4))
        b = s['behaviour']
        self.assertEqual((b['edited_segments'], b['edits'], b['abstained']), (2, 2, 1))
        self.assertEqual(b['tool_calls_per_seg'], round(2 / 3, 3))
        self.assertEqual(b['prompt_tokens_per_seg'], round(100 / 3, 1))

    def test_missing_output_raises(self):
        with self.assertRaises(ValueError):
            M.score_run(self.segs, [out('a_0', 'x', 'x')])

    def test_headline_is_one_line(self):
        outs = [out(g['utt_id'], g['ref'], g['ref']) for g in self.segs]
        line = M.headline(M.score_run(self.segs, outs))
        self.assertNotIn('\n', line)
        self.assertIn('entity_acc=1.0', line)


if __name__ == '__main__':
    unittest.main(verbosity=2)
