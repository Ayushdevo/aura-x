import unittest
from backend.agent import DigitalTwinAgent, sessions

class MemoryBudgetTests(unittest.TestCase):
    def test_zero_budget_forgets_history_and_invalid_limits_preserve_it(self):
        session = "memory-budget-test"
        self.addCleanup(sessions.pop, session, None)
        agent = DigitalTwinAgent("test", None)
        messages = [{"role": "user", "content": "x"}, {"role": "assistant", "content": "y"}]
        sessions[session] = list(messages)
        for invalid in (-1, True, 1.5):
            with self.assertRaises(ValueError):
                agent.clean_session_history(session, invalid)
            self.assertEqual(sessions[session], messages)
        agent.clean_session_history(session, 0)
        self.assertEqual(sessions[session], [])
