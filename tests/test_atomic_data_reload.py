import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from backend.vector_db import LightweightVectorDB

class AtomicDataReloadTests(unittest.TestCase):
    def test_bad_reload_preserves_chunks_and_vectors_then_valid_reload_invalidates_vectors(self):
        db = LightweightVectorDB.__new__(LightweightVectorDB)
        db.chunks = [{"category": "skills", "content": "Python"}]
        db.embeddings = [[1, 0]]
        original_chunks, original_vectors = db.chunks, db.embeddings
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "profile.json"
            with patch("backend.vector_db.DATA_FILE", str(file)):
                db.load_data()
                self.assertIs(db.chunks, original_chunks)
                file.write_text(json.dumps({"skills": {"languages": [False]}}))
                with self.assertRaises(TypeError):
                    db.load_data()
                self.assertIs(db.chunks, original_chunks)
                self.assertIs(db.embeddings, original_vectors)
                file.write_text(json.dumps({"personal_info": {"name": "Test"}}))
                db.load_data()
                self.assertIn("Name: Test", db.chunks[0]["content"])
                self.assertEqual(db.embeddings, [])
