import unittest
from replay import parse, replay, report, STEP

def fixture(volume=100000):
    out=[]
    for i in range(90):
        v=volume
        if i in (15,35,55,75):
            out.append((i*STEP,100,103,99,102,v))
        elif i in (16,36,56,76):
            out.append((i*STEP,103,104,97,100,v))
        else:
            out.append((i*STEP,100,101,99,100,v))
    return out

class ReplayTests(unittest.TestCase):
    def test_strictly_future_execution(self):
        d=replay(fixture(),0,True)
        t=d["trades"][0]
        self.assertEqual(t["entry"]-t["signal"],STEP)
        self.assertEqual(t["entry_open"],103)
        self.assertEqual(t["exit"]-t["entry"],6*STEP)
    def test_same_strategy_high_volume(self):
        self.assertEqual(replay(fixture(),0,True), replay(fixture(),0,False))
    def test_guard_veto(self):
        data=fixture(500)
        self.assertEqual(len(replay(data,0,False)["trades"]),4)
        d=replay(data,0,True)
        self.assertEqual(d["trades"],[])
        self.assertEqual(d["vetoes"][0]["reason"],"LOW_VOLUME")
    def test_no_future_volume_for_decision(self):
        bars=fixture()
        bars[16] = (*bars[16][:-1], 0)
        self.assertEqual(replay(bars,0,True)["trades"][0]["signal"],15*STEP)
    def test_gap_not_filled(self):
        bars=fixture(); del bars[17]
        self.assertEqual(replay(bars,0,True)["vetoes"][0]["reason"],"MISSING_BARS")
    def test_costs(self):
        d=replay(fixture(),0,True)
        self.assertGreater(d["costs"],0)
        self.assertAlmostEqual(d["gross"]-d["costs"],d["net"])
    def test_holdout(self):
        r=report(dict(pools={"pool":fixture()},cutoff=90*STEP,provider="test",fetched_at="test"))
        self.assertGreaterEqual(r["pools"][0]["audit"]["trades"][0]["signal"],18*STEP)
    def test_sort_dedupe_exclude_cutoff(self):
        bars=fixture()[:3]
        self.assertEqual(parse([bars[2],bars[1],bars[0],bars[0]],2*STEP),bars[:2])
    def test_reject_bad_candle(self):
        with self.assertRaises(ValueError): parse([(0,2,1,1,2,0)],STEP)
    def test_zero_volume_is_veto(self):
        d=replay(fixture(0),0,True)
        self.assertIsNone(d["vetoes"][0]["participation"])
        self.assertEqual(d["vetoes"][0]["reason"],"LOW_VOLUME")

if __name__=="__main__": unittest.main()
