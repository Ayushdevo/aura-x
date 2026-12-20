import contextlib
import io
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from backend.agent import DigitalTwinAgent


class ProviderErrorRedactionTest(unittest.TestCase):
    def test_http_error_body_is_not_read_or_logged_and_response_closes(self):
        body = io.BytesIO(b'NEVER_LOG_THIS_PRIVATE_PROVIDER_BODY')
        error = HTTPError('https://example.invalid', 401, 'unauthorized', {}, body)
        agent = DigitalTwinAgent('test-key', None)
        output = io.StringIO()
        with patch('backend.agent.urllib.request.urlopen', side_effect=error), contextlib.redirect_stdout(output):
            with self.assertRaises(HTTPError):
                agent._call_openrouter_with_fallbacks([])
        self.assertTrue(body.closed)
        self.assertIn('401', output.getvalue())
        self.assertNotIn('NEVER_LOG_THIS', output.getvalue())
