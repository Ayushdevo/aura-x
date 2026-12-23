import unittest
from unittest.mock import Mock
from backend.vector_db import LightweightVectorDB

class RetrievalRankingModeTests(unittest.TestCase):
    def database(self, vectors):
        db = LightweightVectorDB.__new__(LightweightVectorDB)
        db.api_key = "test"
        db.chunks = [{"content":"Python", "category":"specific"},
                     {"content":"unrelated", "category":"other"}]
        db.embeddings = vectors
        db.fetch_embedding_remote = Mock(return_value=[1, 0])
        return db

    def test_partial_index_ranks_all_chunks_by_keywords(self):
        for vectors in ([[0, 0], [1, 0]], [[1, 0]], [[1, 0], [1]]):
            db = self.database(vectors)
            self.assertEqual([c["category"] for c in db.search("Python")], ["specific"])
            db.fetch_embedding_remote.assert_not_called()

    def test_complete_index_uses_embedding_scores_and_mismatch_falls_back(self):
        db = self.database([[0, 1], [1, 0]])
        self.assertEqual(db.search("Python")[0]["category"], "other")
        db.fetch_embedding_remote.return_value = [1]
        self.assertEqual(db.search("Python")[0]["category"], "specific")
