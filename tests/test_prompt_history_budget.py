import unittest
from unittest.mock import Mock
from backend.agent import DigitalTwinAgent, sessions

class PromptHistoryBudgetTests(unittest.TestCase):
    def test_keeps_latest_complete_pairs_without_mutating_saved_history(self):
        session="bounded-history-test"
        self.addCleanup(sessions.pop,session,None)
        history=[{"role":"user","content":"old"},{"role":"assistant","content":"x"*33000},
                 {"role":"user","content":"recent"},{"role":"assistant","content":"answer"}]
        sessions[session]=list(history)
        db=Mock()
        db.search.return_value=[]
        agent=DigitalTwinAgent("test",db)
        agent._call_openrouter_with_fallbacks=Mock(return_value="new answer")
        self.assertEqual(agent.chat(session,"new question"),"new answer")
        messages=agent._call_openrouter_with_fallbacks.call_args.args[0]
        self.assertEqual(messages[1:],history[2:]+[{"role":"user","content":"new question"}])
        self.assertEqual(agent.get_memory_log(session)[:4],history)
    def test_message_count_and_exact_budget(self):
        turn=[{"role":"user","content":"a"},{"role":"assistant","content":"b"}]
        self.assertEqual(len(DigitalTwinAgent._recent_turns(turn*20)),28)
        self.assertEqual(DigitalTwinAgent._recent_turns(turn*5,4),turn*2)
        self.assertEqual(DigitalTwinAgent._recent_turns(turn*5,1),[])
