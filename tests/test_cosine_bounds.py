import unittest
from backend.vector_db import LightweightVectorDB


class CosineBoundsTest(unittest.TestCase):
    def test_identical_and_opposite_vectors_remain_in_range(self):
        db = LightweightVectorDB.__new__(LightweightVectorDB)
        for v in ([1., 2., 3.], [1., 1., 1.], [1e300, 2e300, 3e300]):
            self.assertAlmostEqual(db.cosine_similarity(v, v), 1.)
            self.assertLessEqual(db.cosine_similarity(v, v), 1.)
            self.assertAlmostEqual(db.cosine_similarity(v, [-x for x in v]), -1.)
            self.assertGreaterEqual(db.cosine_similarity(v, [-x for x in v]), -1.)
