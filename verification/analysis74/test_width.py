import unittest
from width import transitions


class Transitions(unittest.TestCase):
    def test_matched_signed_differences(self):
        # The second triple is faster on its first call. Keep both signs.
        seq = [(6, 8), (2, 31), (2, 26), (2, 20), (2, 99),
               (3, 10), (2, 8), (2, 9), (2, 10)]
        self.assertEqual(transitions([seq]), {2: dict(
            count=2, medians_us=[19.5, 17.5, 15], first_slower=1,
            median_first_minus_third_us=4.5, first_two_minus_twice_third_us=14)})

    def test_no_cross_request_or_short_group(self):
        self.assertEqual(transitions([[(3, 1), (2, 2), (2, 3)],
                                      [(2, 4)]*3 + [(6, 5)]*3]), {})

    def test_distinct_widths(self):
        self.assertEqual(set(transitions([[(2, 3)] + [(3, 9)]*3 + [(4, 5)]*3])), {3, 4})
