import unittest,copy
from dataclasses import replace
from janus_causal.core import Protocol,run_study,verify_study,replication_check,digest
class ReplicationTests(unittest.TestCase):
    def p(self,**kw):return replace(Protocol(n=120,resamples=99),**kw)
    def test_descriptive_only(self):
        p=self.p();r=run_study(p);c=r["replication_check"]
        self.assertEqual(c["state"],"descriptive_only")
        self.assertAlmostEqual(c["estimate_difference"],r["replication"]["estimate"]-r["primary"]["estimate"])
        for k in ("empirical_validation","external_generalization","formal_agreement_test"):self.assertFalse(c[k])
        self.assertTrue(verify_study(p,r));self.assertEqual(c,run_study(p)["replication_check"])
    def test_unidentified_hold(self):
        for d in ("confounded_hidden","no_overlap"):
            r=run_study(self.p(design=d));c=r["replication_check"]
            self.assertEqual(c["state"],"HOLD_not_comparable");self.assertIsNone(c["interval_overlap"]);self.assertIsNone(c["estimate_difference"])
    def test_degenerate_hold(self):
        r=run_study(self.p(design="randomized",noise=0,confounder_effect=0))
        self.assertEqual(r["replication_check"]["state"],"HOLD_not_comparable")
    def test_resealed_comparison_rejected(self):
        p=self.p();r=run_study(p);c=r["replication_check"];c["estimate_difference"]+=1
        c["receipt_sha"]=digest({k:v for k,v in c.items() if k!="receipt_sha"})
        r["receipt_sha"]=digest({k:v for k,v in r.items() if k!="receipt_sha"})
        self.assertFalse(verify_study(p,r,replay=False));self.assertFalse(verify_study(p,r))
    def test_shift_and_same_seed_block(self):
        a=run_study(self.p());b=run_study(self.p(effect=4))
        self.assertEqual(replication_check(a["primary"],b["replication"])["state"],"HOLD_not_comparable")
        self.assertEqual(replication_check(a["primary"],a["primary"])["state"],"HOLD_not_comparable")
    def test_intervals_touch_and_zero(self):
        a=run_study(self.p(effect=0));x=copy.deepcopy(a["primary"]);y=copy.deepcopy(a["replication"])
        x.update(estimate=0,interval95=[-1,0]);y.update(estimate=0,interval95=[0,1])
        c=replication_check(x,y);self.assertTrue(c["interval_overlap"]);self.assertTrue(c["sign_agreement"]);self.assertTrue(c["both_intervals_cover_injected_effect"])
if __name__=="__main__":unittest.main()
