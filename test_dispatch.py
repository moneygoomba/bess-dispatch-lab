import itertools
import unittest
from dispatch import Battery, schedule


class DispatchTests(unittest.TestCase):
    def test_flat_prices_stay_idle(self):
        self.assertAlmostEqual(sum(r["net_usd"] for r in schedule([42]*6)), 0)

    def test_bounds_and_energy_accounting(self):
        b = Battery()
        rows = schedule([-10, 20, 120, 22, 90, 10], b)
        self.assertEqual(rows[-1]["end_mwh"], b.end * b.step)
        self.assertGreater(sum(r["net_usd"] for r in rows), 0)
        for r in rows:
            with self.subTest(interval=r["interval"]):
                self.assertGreaterEqual(r["end_mwh"], b.reserve*b.step)
                self.assertLessEqual(r["end_mwh"], b.capacity)
                self.assertLessEqual(max(r["buy_mwh"], r["sell_mwh"]), b.power*b.dt)
                self.assertAlmostEqual(r["end_mwh"]-r["start_mwh"],
                    r["buy_mwh"]*b.eta_in-r["sell_mwh"]/b.eta_out)

    def test_matches_exhaustive_small_case(self):
        b=Battery(capacity=2, step=1, power=1, eta_in=1, eta_out=1,
                  start=1, end=1, reserve=0, wear=2)
        prices=[10, 81, -5, 30]
        values=[]
        for mids in itertools.product(range(3), repeat=3):
            path=(b.start, *mids, b.end)
            deltas=[a-c for a,c in zip(path,path[1:])]
            if all(abs(d)<=1 for d in deltas):
                values.append(sum(p*d-2*max(0,d) for p,d in zip(prices,deltas)))
        self.assertAlmostEqual(sum(r["net_usd"] for r in schedule(prices,b)),max(values))

    def test_unreachable_terminal_state(self):
        b=Battery(start=4,end=32)
        with self.assertRaisesRegex(ValueError,"unreachable"):
            schedule([10],b)
