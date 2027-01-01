import unittest,json,math
from dataclasses import replace
from janus_causal.core import Protocol,dgp,analyze,run_study,digest,PROGRAM_ID
class Test(unittest.TestCase):
 def p(self,**kw):return Protocol(**({"n":300,"resamples":99,"seed":11,"replication_seed":73}|kw))
 def calc(self,**kw):
  p=self.p(**kw);return analyze(p,dgp(p,p.seed),p.seed)
 def test_program_id(self):self.assertEqual(PROGRAM_ID,"research.causal-study")
 def test_high_effect_randomized(self):
  r=self.calc(effect=3,confounder_effect=0,noise=1);self.assertEqual(r["identification"],"randomized_simulated_DGP");self.assertAlmostEqual(r["estimate"],3,delta=.5);self.assertLessEqual(r["p_randomization"],.05)
 def test_null(self):
  r=self.calc(effect=0,confounder_effect=0,noise=1);self.assertAlmostEqual(r["estimate"],0,delta=.35);self.assertLessEqual(r["interval95"][0],0);self.assertGreaterEqual(r["interval95"][1],0)
 def test_ci_order(self):
  r=self.calc();self.assertLess(r["interval95"][0],r["interval95"][1]);self.assertTrue(r["source_verified_against_dgp"])
 def test_observed_confounded(self):
  r=self.calc(design="confounded_observed",effect=0,confounder_effect=6,noise=.4,n=500)
  self.assertGreater(r["association"],3);self.assertAlmostEqual(r["estimate"],0,delta=.35);self.assertEqual(r["identification"],"conditional_on_simulated_DGP");self.assertIsNone(r["p_randomization"])
 def test_hidden(self):
  r=self.calc(design="confounded_hidden",effect=0,confounder_effect=6,noise=.4,n=500)
  self.assertGreater(r["association"],3);self.assertEqual(r["status"],"not_identified");self.assertIsNone(r["estimate"]);self.assertIsNone(r["interval95"])
 def test_overlap(self):
  r=self.calc(design="no_overlap");self.assertEqual(r["status"],"no_overlap");self.assertIsNone(r["estimate"])
 def test_resource_only(self):
  r=self.calc(design="resource_only",effect=0,confounder_effect=6,noise=.4,n=500);self.assertGreater(r["association"],3);self.assertAlmostEqual(r["estimate"],0,delta=.35)
 def test_resource_conflict(self):
  with self.assertRaises(ValueError):self.p(design="resource_only",effect=2).validate()
 def test_paired(self):
  r=self.calc(design="paired",effect=2,noise=.4);self.assertAlmostEqual(r["estimate"],2,delta=.25);self.assertEqual(r["interval_method"],"bootstrap percentil por pares");self.assertLessEqual(r["p_randomization"],.05)
 def test_incomplete_pair(self):
  p=self.p(design="paired");rows=dgp(p,p.seed);r=analyze(p,rows[:-1],p.seed);self.assertEqual(r["status"],"incomplete_pairs");self.assertIsNone(r["estimate"])
 def test_degenerate(self):
  r=self.calc(effect=2,noise=0,confounder_effect=0);self.assertEqual(r["status"],"degenerate");self.assertIsNone(r["interval95"]);self.assertIsNone(r["p_randomization"])
 def test_empty(self):
  p=self.p();r=analyze(p,[],p.seed);self.assertEqual(r["status"],"empty");self.assertIsNone(r["estimate"])
 def test_small_group(self):
  p=self.p();rows=[r for r in dgp(p,p.seed) if r["t"]==0];r=analyze(p,rows,p.seed);self.assertEqual(r["status"],"insufficient")
 def test_forged_provenance(self):
  p=self.p();rows=dgp(p,p.seed);rows[0]["y"]+=99;r=analyze(p,rows,p.seed);self.assertEqual(r["status"],"unverified_data");self.assertIsNone(r["estimate"]);self.assertFalse(r["source_verified_against_dgp"])
 def test_bad_input(self):
  p=self.p();rows=dgp(p,p.seed)
  for edit in ({"t":True},{"y":float("nan")},{"unit":-1},{"z":"data"}):
   copy=[dict(r) for r in rows];copy[0].update(edit)
   with self.assertRaises(ValueError):analyze(p,copy,p.seed)
 def test_duplicate(self):
  p=self.p();rows=dgp(p,p.seed);rows.append(rows[0])
  with self.assertRaises(ValueError):analyze(p,rows,p.seed)
 def test_seed_equal(self):
  with self.assertRaises(ValueError):self.p(seed=2,replication_seed=2).validate()
 def test_seed_unregistered(self):
  p=self.p()
  with self.assertRaises(ValueError):dgp(p,1234)
 def test_reproducibility(self):
  p=self.p(n=80); self.assertEqual(run_study(p),run_study(p))
 def test_replication(self):
  p=self.p(n=80);r=run_study(p);self.assertNotEqual(r["primary"]["data_sha"],r["replication"]["data_sha"]);self.assertEqual(r["primary"]["protocol_sha"],r["replication"]["protocol_sha"]);self.assertTrue(r["replication_independent"])
 def test_receipt(self):
  r=run_study(self.p(n=80));h=r.pop("receipt_sha");self.assertEqual(h,digest(r));q=r["primary"].copy();h=q.pop("receipt_sha");self.assertEqual(h,digest(q))
 def test_protocol_guards(self):
  for kw in ({"synthetic":False},{"n":1},{"n":21},{"noise":float("inf")},{"design":"custom"},{"resamples":5},{"effect":11},{"hypothesis":"anything"}):
   with self.assertRaises(ValueError):self.p(**kw).validate()
 def test_p_bounds(self):
  r=self.calc();self.assertGreaterEqual(r["p_randomization"],1/100);self.assertLessEqual(r["p_randomization"],1)
 def test_independent_group_sizes(self):
  r=self.calc();self.assertEqual(r["group_counts"],{"control":150,"treatment":150})
 def test_association_separate(self):
  r=self.calc(design="confounded_hidden");self.assertIsNotNone(r["association"]);self.assertIsNone(r["p_randomization"]);self.assertIn("não", " ".join(r["limitations"]))
if __name__=="__main__":unittest.main(verbosity=2)

