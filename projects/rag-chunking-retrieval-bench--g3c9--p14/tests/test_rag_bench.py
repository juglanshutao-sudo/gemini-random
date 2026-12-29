import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from rag_bench import CORPUS, chunk_markdown, BM25Index, DenseLSAIndex, rrf_fuse, tokenize, run_benchmark


class TestRAGBenchV2(unittest.TestCase):
    def test_oov_query_returns_empty_not_corpus_noise(self):
        chunks = [c for did, txt in CORPUS.items() for c in chunk_markdown(did, txt)]
        bm25 = BM25Index(chunks)
        dense = DenseLSAIndex(chunks, dim=6)
        self.assertEqual(rrf_fuse([bm25.search("completely_unknown_xyzzy"), dense.search("completely_unknown_xyzzy")], chunks), [])

    def test_tokenizer_preserves_technical_identifiers(self):
        toks = tokenize("fold=1 Recall@10 .env.example")
        self.assertIn("fold=1", toks)
        self.assertIn("recall@10", toks)
        self.assertIn("env.example", toks)

    def test_hybrid_rrf_beats_or_matches_truncated_dense(self):
        rep = run_benchmark()
        by_key = {(r["chunker"], r["retriever"]): r["mrr_at_5"] for r in rep["results"]}
        for ch in ("fixed_window", "sentence_aware", "recursive_markdown"):
            self.assertGreaterEqual(by_key[(ch, "hybrid_rrf")], by_key[(ch, "dense")])


if __name__ == "__main__":
    unittest.main()
