from dataclasses import replace
import copy,unittest,math
from janus_causal.core import *
class TestR2(unittest.TestCase):
 def p(self,**kw):return Protocol(**({'n':80,'resamples':99}|kw))
 def test_dag_randomized(self):
  p=self.p();g=dag(p);self.assertEqual({(x['from'],x['to']) for x in g['edges']},{('Z','Y'),('T','Y')});self.assertTrue(g['acyclic']);self.assertFalse(g['graph_inferred_from_data'])
 def test_dag_observed(self):
  g=dag(self.p(design='confounded_observed'));self.assertIn(('Z','T'),{(x['from'],x['to']) for x in g['edges']});self.assertTrue(next(x['observed'] for x in g['nodes'] if x['id']=='Z'))
 def test_dag_hidden(self):
  g=dag(self.p(design='confounded_hidden'));self.assertFalse(next(x['observed'] for x in g['nodes'] if x['id']=='Z'))
 def test_dag_pair(self):
  g=dag(self.p(design='paired'));self.assertIn(('U','Y'),{(x['from'],x['to']) for x in g['edges']})
 def test_resource_effect_zero(self):
  g=dag(self.p(design='resource_only',effect=0));self.assertEqual(next(x['coefficient'] for x in g['edges'] if x['from']=='T'),0)
 def test_oracle_exact_structural(self):
  for design in ['randomized','confounded_observed','confounded_hidden','no_overlap']:
   p=self.p(design=design,effect=-2.5);r=intervention_truth(p,p.seed);self.assertAlmostEqual(r['finite_simulation_mean'],-2.5,places=12);self.assertFalse(r['identification_claim']);self.assertFalse(r['real_intervention'])
 def test_hidden_oracle_not_estimate(self):
  p=self.p(design='confounded_hidden');r=run_study(p);self.assertIsNone(r['primary']['estimate']);self.assertEqual(r['intervention_oracle']['primary']['expected_effect_injected'],p.effect);self.assertFalse(r['intervention_oracle']['primary']['identification_claim'])
 def test_overlap_oracle_not_estimate(self):
  p=self.p(design='no_overlap');r=run_study(p);self.assertIsNone(r['primary']['estimate']);self.assertFalse(r['intervention_oracle']['primary']['identification_claim'])
 def test_paired_oracle_seed(self):
  p=self.p(design='paired');self.assertEqual(intervention_truth(p,p.seed),intervention_truth(p,p.seed));self.assertNotEqual(intervention_truth(p,p.seed)['receipt_sha'],intervention_truth(p,p.replication_seed)['receipt_sha'])
 def test_ood_gate(self):
  p=self.p();q=replace(p,noise=3,design='confounded_hidden');r=transfer_gate(p,q);self.assertEqual(r['state'],'HOLD_protocol_shift');self.assertEqual(set(r['changed_fields']),{'noise','design'});self.assertFalse(r['estimate_transfer_allowed'])
 def test_same_protocol_no_external_transfer(self):
  p=self.p();r=transfer_gate(p,p);self.assertEqual(r['state'],'same_protocol_replay_only');self.assertFalse(r['external_generalization'])
 def test_envelope_matches(self):
  p=self.p();e=generate_envelope(p,p.seed);r=analyze_envelope(p,e);self.assertTrue(r['source_verified_against_dgp']);self.assertEqual(r['data_sha'],e['rows_sha'])
 def test_envelope_ood_reject(self):
  p=self.p();e=generate_envelope(p,p.seed)
  for q in (replace(p,noise=2),replace(p,variable='resource'),replace(p,hypothesis='null')):
   with self.assertRaises(ValueError):analyze_envelope(q,e)
 def test_envelope_resealed_rows_reject(self):
  p=self.p();e=generate_envelope(p,p.seed);e['rows'][0]['y']+=1;e['rows_sha']=digest(e['rows']);e['receipt_sha']=digest({k:v for k,v in e.items() if k!='receipt_sha'})
  with self.assertRaises(ValueError):analyze_envelope(p,e)
 def test_envelope_stale_version(self):
  p=self.p();e=generate_envelope(p,p.seed);e['dgp_version']='old';e['receipt_sha']=digest({k:v for k,v in e.items() if k!='receipt_sha'})
  with self.assertRaises(ValueError):analyze_envelope(p,e)
 def test_exact_bytes_not_numeric_coercion(self):
  p=self.p(noise=0,confounder_effect=0,effect=2);rows=dgp(p,p.seed);rows[0]['y']=int(rows[0]['y']);r=analyze(p,rows,p.seed);self.assertEqual(r['status'],'unverified_data');self.assertIsNone(r['estimate'])
 def test_strict_protocol(self):
  for kw in [{'design':[]},{'variable':[]},{'hypothesis':[]},{'seed':True}]:
   with self.assertRaises(ValueError):self.p(**kw).validate()
 def test_exact_replay(self):
  p=self.p();r=run_study(p);self.assertTrue(verify_study(p,r));self.assertEqual(r,run_study(p));self.assertIn('not independent empirical',r['replication_scope'])
 def test_resealed_result_rejected_replay(self):
  p=self.p();r=run_study(p);r['primary']['estimate']+=1;r['primary']['receipt_sha']=digest({k:v for k,v in r['primary'].items() if k!='receipt_sha'});r['receipt_sha']=digest({k:v for k,v in r.items() if k!='receipt_sha'});self.assertFalse(verify_study(p,r))
 def test_receipt_missing_rejected(self):
  p=self.p();r=run_study(p);del r['primary'];self.assertFalse(verify_study(p,r))
if __name__=='__main__':unittest.main(verbosity=2)
