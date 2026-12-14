import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient

with patch('backend.vector_db.LightweightVectorDB.build_index'):
    from backend import main


class ErrorResponseTests(unittest.TestCase):
    def test_internal_exceptions_are_not_exposed(self):
        client = TestClient(main.app, raise_server_exceptions=False)
        for endpoint, method, payload in [
            ('/api/chat', 'chat', {'session_id': 's', 'message': 'hello'}),
            ('/api/analyze-compatibility', 'analyze_compatibility', {'job_description': 'job'}),
        ]:
            with self.subTest(endpoint=endpoint), patch.object(main.agent, method, side_effect=RuntimeError('secret diagnostic')):
                response = client.post(endpoint, json=payload)
                self.assertEqual(response.status_code, 500)
                self.assertNotIn('secret diagnostic', response.text)
                self.assertEqual(response.json()['detail'], 'Request processing failed')


if __name__ == '__main__':
    unittest.main()


def test_provider_error_is_a_retriable_failure_and_not_a_chat_turn():
    from backend.agent import sessions

    client = TestClient(main.app, raise_server_exceptions=False)
    session = "retry-test-distinct-session"
    with patch.object(main.agent.db, "search", return_value=[]), patch.object(
        main.agent, "_call_openrouter_with_fallbacks", side_effect=[RuntimeError("private diagnostic"), "later reply"]
    ) as call:
        failed = client.post("/api/chat", json={"session_id": session, "message": "first try"})
        assert failed.status_code == 503
        assert failed.json() == {"detail": "The assistant is temporarily unavailable"}
        assert sessions[session] == []
        recovered = client.post("/api/chat", json={"session_id": session, "message": "second try"})
        assert recovered.status_code == 200
        assert recovered.json() == {"reply": "later reply"}
        assert "first try" not in [item["content"] for item in call.call_args.args[0]]
