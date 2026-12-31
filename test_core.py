import unittest
import keyfriction as k


class Join(unittest.TestCase):
    def test_fanout(self):
        a = {("x",): 2, ("X",): 3}
        self.assertEqual(k.pairs(a, a, []), 13)
        self.assertEqual(k.pairs(a, a, ["fold"]), 25)

    def test_null(self):
        self.assertEqual(k.pairs({("",): 10}, {("",): 12}, []), 0)

    def test_codes(self):
        self.assertEqual(k.transform("000", ["zeros"]), "0")
        self.assertEqual(k.transform("00a", ["zeros"]), "00a")


class Compare(unittest.TestCase):
    def test_induced(self):
        a = k.Counter({("104",): 3, ("0104",): 2})
        b = k.Counter({("104",): 5})
        r = k.compare(a, b, ["zeros"])[1]
        self.assertEqual((r["pairs"], r["ambiguous_new_pairs"]), (25, 10))
        self.assertNotIn("104", str(r))

    def test_loss(self):
        a = k.Counter({(" ",): 3})
        self.assertEqual(k.compare(a, a, ["trim"])[1]["lost_exact_pairs"], 9)

    def test_unicode(self):
        a, b = k.Counter([("ß", "２")]), k.Counter([("SS", "2")])
        rows = k.compare(a, b, ["fold", "nfkc"], True)
        self.assertEqual([x["pairs"] for x in rows], [0, 0, 1])
        self.assertIn("ß", str(rows))

    def test_multicolumn(self):
        a = k.Counter([("A", "bc")])
        b = k.Counter([("Ab", "c")])
        self.assertEqual(k.report(a, b, ["fold"])["pairs"], 0)

    def test_duplicates(self):
        a, b = k.Counter({("a",): 2}), k.Counter({("A",): 2})
        r = k.report(a, b, ["fold"])
        self.assertEqual((r["ambiguous_new_pairs"], r["new_pairs"]), (0, 4))


class Grid(unittest.TestCase):
    def test_frontier(self):
        a, b = k.Counter([("X ",)]), k.Counter([("X",)])
        rows = k.scenarios(a, b, k.RULES)
        self.assertEqual(len(rows), 64)
        self.assertEqual([r["rules"] for r in rows if r["frontier"]], [[], ["trim"]])

    def test_oracle(self):
        import random
        rng = random.Random(123)
        for _ in range(300):
            x, y = [[(rng.choice(["A", " a", "a", " ", "1", "01", "Ａ"]),)
                     for i in range(7)] for j in range(2)]
            rules = rng.sample(k.RULES, 3)
            r = k.report(k.Counter(x), k.Counter(y), rules)
            f = lambda v: k.transform(v[0], rules)
            pairs = [(a, b) for a in x for b in y if f(a) and f(a) == f(b)]
            self.assertEqual(r["pairs"], len(pairs))
            self.assertEqual(r["new_pairs"], sum(a != b for a, b in pairs))
