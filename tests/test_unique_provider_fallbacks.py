import unittest
from unittest.mock import patch
import json
from backend.agent import DigitalTwinAgent

class UniqueProviderFallbackTests(unittest.TestCase):
    def test_preferred_free_model_is_not_attempted_twice(self):
        agent = DigitalTwinAgent("example", None, model="openrouter/free")
        attempted = []
        def fail(request, **kwargs):
            attempted.append(json.loads(request.data)["model"])
            raise OSError("offline")
        with patch("backend.agent.urllib.request.urlopen", side_effect=fail):
            with self.assertRaises(OSError):
                agent._call_openrouter_with_fallbacks([])
        self.assertEqual(attempted[0], "openrouter/free")
        self.assertEqual(len(attempted), len(set(attempted)))
        self.assertGreater(len(attempted), 1)
