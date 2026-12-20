import json
import unittest
from types import SimpleNamespace
from backend.agent import DigitalTwinAgent, AnalysisUnavailable


class CompatibilityPayloadBoundsTest(unittest.TestCase):
    def setUp(self):
        self.agent = DigitalTwinAgent('test', SimpleNamespace(search=lambda *a, **k: []))
        self.payload = dict(compatibility_score=75, matching_skills=['Python'], skills_to_learn=[],
                            strengths=['ML'], gaps_analysis='No evidence', fit_verdict='Partial match')

    def run_analysis(self, payload):
        self.agent._call_openrouter_with_fallbacks = lambda *a, **k: json.dumps(payload)
        return self.agent.analyze_compatibility('ML engineer')

    def test_unknown_provider_fields_are_not_returned(self):
        self.assertEqual(self.run_analysis({**self.payload, 'extra': float('nan')}), self.payload)

    def test_empty_placeholders_are_rejected(self):
        for field, value in [('strengths', [' ']), ('fit_verdict', '  ')]:
            with self.subTest(field=field), self.assertRaises(AnalysisUnavailable):
                self.run_analysis({**self.payload, field: value})
