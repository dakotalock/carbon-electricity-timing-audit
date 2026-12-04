from fractions import Fraction as F
from itertools import product
import json
from pathlib import Path
from random import Random
import unittest

from timing import audit, group


class TimingTests(unittest.TestCase):
    def test_example(self):
        s = json.loads(Path(__file__).with_name("example.json").read_text())
        r = audit(s)
        self.assertEqual(r["net_kg"], [-500, 1500])
        self.assertEqual(r["plug_in_net_kg"], 500)
        self.assertEqual(r["status"], "unresolved")

    def test_restored_energy(self):
        a = group(4, 4, 2, 1000, 0, 500, [1,1,1,1])
        b = group(4, 4, 2, 1000, 0, 500, [2,0,2,0])
        self.assertEqual((a["low"], a["high"]), (1000,1000))
        self.assertEqual((b["low"], b["high"]), (0,2000))
        self.assertEqual(b["max_witness"]["intensity"], [500,0,500,0])

    def test_strict_threshold(self):
        d = dict(n=1,energy=1,energy_cap=1,intensity_sum=200,intensity_floor=0,intensity_cap=200)
        self.assertEqual(audit(dict(pre_electric_net_kg=400,groups=[d,d]))["status"], "nonpositive")
        self.assertEqual(audit(dict(pre_electric_net_kg=401,groups=[d,d]))["status"], "positive")

    def test_exact_fractional_witness(self):
        r = group(2,"3/2",1,"7/2",1,2)
        self.assertEqual((r["low"],r["high"]), (F(5,2),F(11,4)))

    def test_bad_inputs(self):
        for args in [(2,3,1,3,1,2),(2,1,1,0,1,2),(2,1,1,3,1,2,[1,1])]:
            with self.assertRaises(ValueError):
                group(*args)

    def test_small_independent_exhaustive_oracle(self):
        rng = Random(554)
        for _ in range(200):
            n, mcap, width, floor = (rng.randrange(1,5),rng.randrange(0,4),
                                     rng.randrange(0,4),rng.randrange(0,4))
            e = rng.randrange(n*mcap+1)
            c = rng.randrange(n*width+1)+n*floor
            ms = [v for v in product(range(mcap+1),repeat=n) if sum(v)==e]
            cs = [v for v in product(range(floor,floor+width+1),repeat=n) if sum(v)==c]
            for options in (ms,[rng.choice(ms)]):
                got = group(n,e,mcap,c,floor,floor+width,
                            options[0] if len(options)==1 else None)
                actual = [sum(x*y for x,y in zip(m,z)) for m in options for z in cs]
                self.assertEqual((got["low"],got["high"]),(min(actual),max(actual)))
                for side,k in [("min","low"),("max","high")]:
                    w = got[side+"_witness"]
                    self.assertIn(tuple(w["energy"]),options)
                    self.assertIn(tuple(w["intensity"]),cs)
                    self.assertEqual(sum(x*y for x,y in zip(w["energy"],w["intensity"])),got[k])


if __name__ == "__main__":
    unittest.main()
