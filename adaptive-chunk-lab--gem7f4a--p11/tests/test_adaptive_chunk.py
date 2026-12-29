import tempfile
import unittest
from pathlib import Path

import adaptive_chunk_lab as acl


class TestAdaptiveChunkLab(unittest.TestCase):
    def test_corpus_and_chunkers_cover_all_docs(self):
        docs, queries = acl.generate_corpus(seed=11)
        self.assertEqual(len(docs), 8)
        self.assertEqual(len(queries), 32)
        for fn in (
            acl.chunk_fixed_window,
            acl.chunk_sliding_overlap,
            acl.chunk_semantic_boundary,
            acl.chunk_structure_hierarchical,
        ):
            chunks = fn(docs, 120)
            self.assertGreater(len(chunks), 8)
            doc_ids = {c.doc_id for c in chunks}
            self.assertEqual(len(doc_ids), 8)

    def test_structure_hier_preserves_atomic_blocks(self):
        docs, queries = acl.generate_corpus(seed=29)
        base = acl.chunk_fixed_window(docs, 140)
        sh = acl.chunk_structure_hierarchical(docs, 140)
        res_base = acl.evaluate_strategy(docs, queries, base, len(base))
        res_sh = acl.evaluate_strategy(docs, queries, sh, len(base))
        self.assertLessEqual(res_sh["atomic_split_rate"], res_base["atomic_split_rate"])

    def test_end_to_end_benchmark_outputs_files(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td)
            summary = acl.run_benchmark(out, seeds=[11], budgets=[140])
            self.assertTrue((out / "summary.json").exists())
            self.assertTrue((out / "chunking_benchmark.png").exists())
            self.assertIn("140", summary["by_budget"])


if __name__ == "__main__":
    unittest.main()
