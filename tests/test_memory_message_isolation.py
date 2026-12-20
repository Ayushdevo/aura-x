import unittest
from backend.agent import DigitalTwinAgent, sessions


class MemoryMessageIsolationTest(unittest.TestCase):
    def test_caller_cannot_modify_live_history(self):
        session = 'isolated-snapshot-test'
        self.addCleanup(sessions.pop, session, None)
        sessions[session] = [{'role':'user','content':'original'}]
        agent = DigitalTwinAgent('test-key', None)
        snapshot = agent.get_memory_log(session)
        snapshot[0]['content'] = 'altered'
        snapshot.append({'role':'assistant','content':'injected'})
        self.assertEqual(agent.get_memory_log(session), [{'role':'user','content':'original'}])
