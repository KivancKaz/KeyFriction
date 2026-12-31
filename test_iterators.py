import unittest
import keyfriction as k


class Iterators(unittest.TestCase):
    a = k.Counter({("A", "B"): 1, ("C ", "D"): 2})
    b = k.Counter({("a", "b"): 1, ("c", "d"): 3})

    def test_multiple_columns(self):
        row = k.report(self.a, self.b, iter(["fold"]))
        self.assertEqual((row["rules"], row["pairs"]), (["fold"], 1))

    def test_both_sides_and_groups(self):
        self.assertEqual(k.pairs(self.a, self.b, iter(["trim", "fold"])), 7)
        self.assertEqual(k.group(self.a, iter(["trim", "fold"])),
                         k.group(self.a, ["trim", "fold"]))

    def test_scenario_iterators(self):
        for analyze in (k.compare, k.scenarios):
            rules = ["trim", "fold"]
            self.assertEqual(analyze(self.a, self.b, iter(rules)), analyze(self.a, self.b, rules))
