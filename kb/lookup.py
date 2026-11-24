"""Knowledge-base tool lookup_terms (README, System): the entries of a call's context word list closest to a span.

Library:  from kb.lookup import WordList
          WordList.for_call('4385388').lookup('Moseic Company', k=8)
CLI test: python -I kb/lookup.py --call <dev call> --span "Moseic Company"   (dev calls only: it prints list words)

The word list is ConEC's context list of the call (data/earnings21/raw/conec_e21/contexts/<call>.txt: one lower-case
word and a weight per line; 104-2,252 words, median 715, distractors included). Words are compared after a simple
normalization (lower case, letters and digits only). Each span word, and each pair of adjacent span words written
together, is compared with every entry three ways:
  exact     the same normalized word                                     score 1.0
  phonetic  the same Metaphone or NYSIIS code (jellyfish)                score 0.7 + 0.25 * ratio / 100
            Metaphone codes one edit apart (codes of 3+ letters)         score 0.6 + 0.25 * ratio / 100
  fuzzy     rapidfuzz's normalized Indel similarity of the spellings     score ratio / 100
(ratio: that spelling similarity, 0-100, which also ranks the phonetic matches: sounding alike is weak evidence alone)
An entry's score is the best of these; entries scoring below 0.6, and fuzzy or phonetic matches for span words shorter
than 3 letters, are dropped. Returns at most k entries, best first:
  [{"term": "mosaic", "match": "phonetic", "score": 0.9, "for": "moseic"}, ...]
ConEC has no license: tool results go to outputs.jsonl only, never to logs or the repo.
"""
import argparse
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTEXTS = ROOT / 'data' / 'earnings21' / 'raw' / 'conec_e21' / 'contexts'
MIN_SCORE = 0.6
NON_ALNUM = re.compile(r'[^a-z0-9]+')


def norm_word(w):
    return NON_ALNUM.sub('', w.lower())


def _codes(w):
    import jellyfish
    return jellyfish.metaphone(w), jellyfish.nysiis(w)


def _lev1(a, b):
    """True when a and b are at most one edit apart."""
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i:] == b[i + 1:] or (len(a) == len(b) and a[i + 1:] == b[i + 1:])


class WordList:
    def __init__(self, words):
        seen, self.words = set(), []
        for w in words:
            n = norm_word(w)
            if n and n not in seen:
                seen.add(n)
                self.words.append(n)
        self.codes = [_codes(w) for w in self.words]

    @classmethod
    @lru_cache(maxsize=64)
    def for_call(cls, call, contexts_dir=str(CONTEXTS)):
        path = Path(contexts_dir) / f'{call}.txt'
        with open(path, encoding='utf-8') as f:
            words = [line.split()[0] for line in f if line.strip()]
        return cls(words)

    def _score(self, q):
        """{entry index: (score, match)} for one query word."""
        from rapidfuzz import fuzz, process
        out = {}
        if not q:
            return out
        if len(q) >= 3:
            for _, ratio, i in process.extract(q, self.words, scorer=fuzz.ratio, limit=None, score_cutoff=MIN_SCORE * 100):
                out[i] = (ratio / 100.0, 'fuzzy')
            mq, nq = _codes(q)
            for i, (m, n) in enumerate(self.codes):
                if (mq and mq == m) or (nq and nq == n):
                    base = 0.7
                elif len(mq) >= 3 and len(m) >= 3 and _lev1(mq, m):
                    base = 0.6
                else:
                    continue
                s = base + 0.25 * fuzz.ratio(q, self.words[i]) / 100.0
                if s > out.get(i, (0, ''))[0]:
                    out[i] = (s, 'phonetic')
        for i, w in enumerate(self.words):
            if w == q:
                out[i] = (1.0, 'exact')
        return out

    def lookup(self, span_text, k=8):
        words = [norm_word(w) for w in span_text.split()]
        words = [w for w in words if w]
        queries = words + [a + b for a, b in zip(words, words[1:])]
        best = {}
        for q in dict.fromkeys(queries):
            for i, (s, how) in self._score(q).items():
                if s > best.get(i, (0.0, '', ''))[0]:
                    best[i] = (s, how, q)
        ranked = sorted(best.items(), key=lambda kv: (-kv[1][0], self.words[kv[0]]))[:k]
        return [{'term': self.words[i], 'match': how, 'score': round(s, 3), 'for': q} for i, (s, how, q) in ranked]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--call', required=True)
    ap.add_argument('--span', required=True)
    ap.add_argument('-k', type=int, default=8)
    args = ap.parse_args()
    for r in WordList.for_call(args.call).lookup(args.span, args.k):
        print(json.dumps(r))
    return 0


if __name__ == '__main__':
    sys.exit(main())
