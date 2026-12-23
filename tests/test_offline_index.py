import unittest
from unittest.mock import Mock, patch
from backend.vector_db import LightweightVectorDB

class OfflineIndexTests(unittest.TestCase):
    def test_missing_key_stays_local(self):
        db = LightweightVectorDB.__new__(LightweightVectorDB)
        db.api_key = ""
        db.chunks = [{"category":"skills","content":"Python"}]
        db.embeddings = [[9]]
        db.fetch_embedding_remote = Mock()
        with patch("backend.vector_db.os.path.exists", return_value=False):
            db.build_index()
        self.assertEqual(db.embeddings, [])
        db.fetch_embedding_remote.assert_not_called()
        self.assertEqual(db.search("Python"), db.chunks)
