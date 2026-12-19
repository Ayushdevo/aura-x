import contextlib
import io
import unittest
from unittest.mock import patch

from backend.vector_db import LightweightVectorDB


class EmbeddingErrorPrivacyTest(unittest.TestCase):
    def test_embedding_failure_does_not_log_user_or_provider_content(self):
        db = LightweightVectorDB.__new__(LightweightVectorDB)
        db.api_key = "test-key"
        db.model = "test-model"
        output = io.StringIO()
        with patch("backend.vector_db.urllib.request.urlopen",
                   side_effect=RuntimeError("private provider response")), contextlib.redirect_stdout(output):
            with self.assertRaises(RuntimeError):
                db.fetch_embedding_remote("private resume query")
        self.assertNotIn("private resume query", output.getvalue())
        self.assertNotIn("private provider response", output.getvalue())
        self.assertIn("RuntimeError", output.getvalue())
