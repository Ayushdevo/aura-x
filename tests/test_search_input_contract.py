import unittest
from unittest.mock import Mock
from backend.vector_db import LightweightVectorDB

class SearchInputContractTests(unittest.TestCase):
    def test_invalid_inputs_never_call_provider(self):
        db = LightweightVectorDB.__new__(LightweightVectorDB)
        db.api_key = "test"
        db.chunks = [{"content": "Python", "category": "skills"}]
        db.embeddings = [[1.0]]
        db.fetch_embedding_remote = Mock()
        for query, limit in ((None, 1), ("Python", True), ("Python", 1.5), ("Python", -1)):
            with self.assertRaises(ValueError):
                db.search(query, limit)
        self.assertEqual(db.search("Python", 0), [])
        db.fetch_embedding_remote.assert_not_called()
