import io
import json
import unittest
from unittest.mock import Mock,patch
from backend.agent import DigitalTwinAgent

def response(payload):
    obj=Mock()
    obj.__enter__=Mock(return_value=obj);obj.__exit__=Mock(return_value=False)
    obj.read.return_value=json.dumps(payload).encode()
    return obj

class ProviderCompletionTests(unittest.TestCase):
    def test_missing_key_does_not_attempt_network(self):
        agent=DigitalTwinAgent(" ",None)
        with patch("backend.agent.urllib.request.urlopen") as fetch:
            with self.assertRaisesRegex(ValueError,"not configured"):
                agent._call_openrouter_with_fallbacks([])
            fetch.assert_not_called()
    def test_incomplete_reply_falls_back_instead_of_being_recorded(self):
        agent=DigitalTwinAgent("test",None,model="first")
        with patch("backend.agent.urllib.request.urlopen",side_effect=[
                response({"choices":[{"finish_reason":"length","message":{"content":"partial"}}]}),
                response({"choices":[{"finish_reason":"stop","message":{"content":"complete"}}]})]) as fetch:
            self.assertEqual(agent._call_openrouter_with_fallbacks([]),"complete")
            self.assertEqual(fetch.call_count,2)
