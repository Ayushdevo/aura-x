import unittest
from backend.vector_db import LightweightVectorDB


class SearchResultIsolationTest(unittest.TestCase):
    def test_mutating_a_search_result_does_not_change_source_data(self):
        db = LightweightVectorDB.__new__(LightweightVectorDB)
        db.api_key = None
        db.chunks = [{'category':'skill','content':'Python'}]
        db.embeddings = []
        found = db.search('Python')
        found[0]['content'] = 'untrusted'
        self.assertEqual(db.search('Python'), [{'category':'skill','content':'Python'}])
