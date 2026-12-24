import importlib
import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock,patch
from fastapi import HTTPException
from backend.vector_db import LightweightVectorDB

class DiagnosticPrivacyTests(unittest.TestCase):
    def test_unexpected_api_error_does_not_log_exception_body(self):
        with patch("backend.vector_db.LightweightVectorDB",return_value=Mock()):
            module=importlib.import_module("backend.main")
        secret="PRIVATE_VISITOR_TEXT"
        with patch.object(module.agent,"chat",side_effect=RuntimeError(secret)):
            with self.assertLogs(module.logger,level="ERROR") as logs:
                with self.assertRaises(HTTPException):
                    module.post_chat(module.ChatRequest(session_id="test",message="question"))
            self.assertNotIn(secret,"\n".join(logs.output))
            self.assertIn("RuntimeError","\n".join(logs.output))
    def test_cache_failure_omits_raw_error_text(self):
        db=LightweightVectorDB.__new__(LightweightVectorDB)
        db.api_key="";db.chunks=[];db.embeddings=[]
        with patch("backend.vector_db.os.path.exists",return_value=True), patch("builtins.open",side_effect=OSError("PRIVATE_PATH")):
            with redirect_stdout(io.StringIO()) as logs: db.build_index()
        self.assertNotIn("PRIVATE_PATH",logs.getvalue())
