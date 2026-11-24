"""Knowledge-base tool search_docs (README, System): retrieval over one call's documents.

Library:  from kb.rag import DocIndex
          DocIndex.for_call('4385388').search('net sales growth', k=3)
CLI test: python -I kb/rag.py --call <dev call> --query "..."      (dev calls only: it prints passages)
          python -I kb/rag.py --build-all                          (builds every call's index; prints counts only)

One index per call, built from its ConEC documents (data/earnings21/raw/conec_e21/): the text of its PDFs (slides and
press releases, read with pypdf, page by page) cut into passages of about 80 words with 20 words of overlap, plus one
passage per participant ("Name - role", from names/<call>.names.txt) and one with all participants. Passages are
embedded with BAAI/bge-small-en-v1.5 (sentence-transformers, normalized), queries with bge's retrieval instruction;
the score is the cosine similarity. The index is cached in cache/rag/<call>.json (passages) and .npy (embeddings).
search(query, k) returns [{"text", "source", "score"}], best first; source is "<pdf name> p<page>" or "names".
ConEC has no license: passages go to outputs.jsonl only, never to logs or the repo.
"""
import argparse
import json
import re
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / 'data' / 'earnings21' / 'raw' / 'conec_e21'
CACHE = ROOT / 'cache' / 'rag'
MODEL = 'BAAI/bge-small-en-v1.5'
QUERY_INSTRUCTION = 'Represent this sentence for searching relevant passages: '
WORDS, OVERLAP = 80, 20
INDEX_VERSION = 1


@lru_cache(maxsize=1)
def embedder(device=None):
    from sentence_transformers import SentenceTransformer
    if device is None:
        import torch
        device = 'cuda' if torch.cuda.is_available() else 'cpu'
    return SentenceTransformer(MODEL, device=device)


def pdf_pages(path):
    from pypdf import PdfReader
    pages = []
    try:  # a PDF that cannot be read gives no passages rather than no index
        reader = PdfReader(str(path))
        if reader.is_encrypted:
            reader.decrypt('')  # the press releases are encrypted with an empty password (needs `cryptography`)
        for k, page in enumerate(reader.pages, 1):
            try:
                text = page.extract_text() or ''
            except Exception:  # noqa: BLE001
                text = ''
            text = re.sub(r'\s+', ' ', text).strip()
            if text:
                pages.append((k, text))
    except Exception as e:  # noqa: BLE001
        print(f'[rag] {path.name}: unreadable ({type(e).__name__}); skipped', flush=True)
    return pages


def passages_for_call(call):
    out = []
    for pdf in sorted(RAW.joinpath('pdfs').glob(f'{call}_*.pdf')):
        for page, text in pdf_pages(pdf):
            words = text.split()
            step = WORDS - OVERLAP
            for start in range(0, max(1, len(words) - OVERLAP), step):
                chunk = ' '.join(words[start:start + WORDS])
                if chunk:
                    out.append({'text': chunk, 'source': f'{pdf.name} p{page}'})
    names = RAW / 'names' / f'{call}.names.txt'
    if names.exists():
        people = [line.strip() for line in names.read_text(encoding='utf-8').splitlines() if line.strip()]
        out.extend({'text': p, 'source': 'names'} for p in people)
        if people:
            out.append({'text': 'Call participants: ' + '; '.join(people), 'source': 'names'})
    return out


class DocIndex:
    def __init__(self, call, passages, emb):
        self.call, self.passages, self.emb = call, passages, emb

    @classmethod
    def build(cls, call):
        passages = passages_for_call(call)
        texts = [p['text'] for p in passages]
        emb = embedder().encode(texts, batch_size=64, normalize_embeddings=True, convert_to_numpy=True,
                                show_progress_bar=False).astype(np.float32) if texts else np.zeros((0, 384), np.float32)
        CACHE.mkdir(parents=True, exist_ok=True)
        (CACHE / f'{call}.json').write_text(json.dumps({'version': INDEX_VERSION, 'model': MODEL, 'passages': passages}))
        np.save(CACHE / f'{call}.npy', emb)
        return cls(call, passages, emb)

    @classmethod
    @lru_cache(maxsize=64)
    def for_call(cls, call):
        meta, npy = CACHE / f'{call}.json', CACHE / f'{call}.npy'
        if meta.exists() and npy.exists():
            data = json.loads(meta.read_text())
            if data.get('version') == INDEX_VERSION and data.get('model') == MODEL:
                return cls(call, data['passages'], np.load(npy))
        return cls.build(call)

    def search(self, query, k=3):
        if not self.passages or not query.strip():
            return []
        q = embedder().encode([QUERY_INSTRUCTION + query], normalize_embeddings=True, convert_to_numpy=True,
                              show_progress_bar=False)[0]
        scores = self.emb @ q
        top = np.argsort(-scores)[:k]
        return [{'text': self.passages[i]['text'], 'source': self.passages[i]['source'],
                 'score': round(float(scores[i]), 4)} for i in top]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--call')
    ap.add_argument('--query')
    ap.add_argument('-k', type=int, default=3)
    ap.add_argument('--build-all', action='store_true')
    args = ap.parse_args()
    if args.build_all:
        calls = sorted(p.stem for p in RAW.joinpath('contexts').glob('*.txt'))
        for call in calls:
            idx = DocIndex.build(call)
            print(f'[rag] {call} passages={len(idx.passages)} '
                  f'pdf_passages={sum(p["source"] != "names" for p in idx.passages)}', flush=True)
        return 0
    for r in DocIndex.for_call(args.call).search(args.query, args.k):
        print(json.dumps(r))
    return 0


if __name__ == '__main__':
    sys.exit(main())
