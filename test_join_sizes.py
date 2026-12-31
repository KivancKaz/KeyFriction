import random
import unittest
from collections import Counter
import keyfriction as app


class JoinSizes(unittest.TestCase):
    def scenario(self, seed):
        rng = random.Random(seed)
        pool = ["", " ", "1", "01", " A", "Ａ", "a", "x", "X", "ss", "ß"]
        left, right = [[(rng.choice(pool), rng.choice(["y","Y",""])) for _ in range(rng.randrange(25))]
                       for side in range(2)]
        rules = rng.sample(app.RULES, rng.randrange(7))
        def normalize(key):
            return tuple(app.transform(v, rules) for v in key)
        a, b = map(lambda rows: list(map(normalize, rows)), (left, right))
        pairs = [(i,j) for i,x in enumerate(a) for j,y in enumerate(b) if all(x) and x==y]
        l = len(a)-len({i for i,j in pairs})
        r = len(b)-len({j for i,j in pairs})
        n = len(pairs)
        result = app.join_sizes(app.report(Counter(left), Counter(right), rules))
        self.assertEqual(result, dict(inner=n, left=n+l, right=n+r, full=n+l+r,
                                      left_semi=len(a)-l, left_anti=l))


for seed in range(1, 651):
    setattr(JoinSizes, f"test_size_{seed:03}", lambda self, n=seed: self.scenario(n))
