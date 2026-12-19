import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from backend.vector_db import LightweightVectorDB


class IndexReloadTests(unittest.TestCase):
    def test_reload_does_not_retain_vectors_for_older_chunks(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.json"
            path.write_text(json.dumps({"personal_info": {"summary": "old"}}))
            with patch("backend.vector_db.DATA_FILE", str(path)):
                db = LightweightVectorDB()
                db.embeddings = [[1, 0]] * len(db.chunks)
                path.write_text(json.dumps({"personal_info": {"summary": "new"}}))
                db.load_data()
                self.assertEqual(db.embeddings, [])
                self.assertIn("new", db.chunks[0]["content"])
                self.assertNotIn("old", db.chunks[0]["content"])

    def test_missing_source_does_not_return_stale_chunks(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.json"
            path.write_text("{}")
            with patch("backend.vector_db.DATA_FILE", str(path)):
                db = LightweightVectorDB()
                db.embeddings = [[1, 0]] * len(db.chunks)
                path.unlink()
                db.load_data()
                self.assertEqual(db.chunks, [])
                self.assertEqual(db.embeddings, [])
                self.assertEqual(db.search("anything"), [])
