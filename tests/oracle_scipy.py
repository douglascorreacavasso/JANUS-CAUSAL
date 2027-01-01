"""Independent numerical oracle SciPy already installed; optional QA, not runtime dependency."""
import json
from pathlib import Path
import numpy as np
from scipy.stats import bootstrap,permutation_test
import scipy
from janus_causal.core import Protocol,dgp,analyze
def diff(a,b,axis=-1):return np.mean(b,axis=axis)-np.mean(a,axis=axis)
cases=[]
for kw in ({"design":"randomized","effect":2.0,"confounder_effect":0.0,"noise":1.0},{"design":"randomized","effect":0.0,"confounder_effect":0.0,"noise":1.0},{"design":"paired","effect":2.0,"confounder_effect":4.0,"noise":1.0},{"design":"confounded_observed","effect":0.0,"confounder_effect":6.0,"noise":.4}):
 p=Protocol(n=500,resamples=999,seed=11,replication_seed=73,**kw);rows=dgp(p,p.seed);r=analyze(p,rows,p.seed)
 a=np.array([v["y"] for v in rows if v["t"]==0]);b=np.array([v["y"] for v in rows if v["t"]==1])
 if p.design=="randomized":
  est=float(diff(a,b));ci=bootstrap((a,b),diff,vectorized=True,n_resamples=999,method="percentile",rng=np.random.default_rng(148)).confidence_interval
  perm=permutation_test((a,b),diff,permutation_type="independent",n_resamples=999,alternative="two-sided",rng=np.random.default_rng(331))
  oracle={"estimate":est,"interval95":[float(ci.low),float(ci.high)],"p":float(perm.pvalue)}
  assert abs(r["estimate"]-est)<1e-12
  assert max(abs(x-y) for x,y in zip(r["interval95"],oracle["interval95"]))<.12
  assert abs(r["p_randomization"]-oracle["p"])<.12
 elif p.design=="paired":
  pairs={}
  for v in rows:pairs.setdefault(v["unit"],{})[v["t"]]=v["y"]
  ds=np.array([v[1]-v[0] for v in pairs.values()]);est=float(np.mean(ds))
  ci=bootstrap((ds,),np.mean,n_resamples=999,method="percentile",rng=np.random.default_rng(148)).confidence_interval
  oracle={"estimate":est,"interval95":[float(ci.low),float(ci.high)]}
  assert abs(r["estimate"]-est)<1e-12
  assert max(abs(x-y) for x,y in zip(r["interval95"],oracle["interval95"]))<.12
 else:
  est=0.0
  for z in (0,1):
   rr=[v for v in rows if v["z"]==z];a=np.array([v["y"] for v in rr if v["t"]==0]);b=np.array([v["y"] for v in rr if v["t"]==1]);est+=len(rr)/len(rows)*float(diff(a,b))
  oracle={"estimate":est,"method":"independent numpy standardization"}
  assert abs(r["estimate"]-est)<1e-12 and r["p_randomization"] is None
 cases.append({"design":p.design,"truth":p.effect,"association":r["association"],"janus":{"estimate":r["estimate"],"interval95":r["interval95"],"p":r["p_randomization"]},"oracle":oracle})
out={"scipy":scipy.__version__,"numpy":np.__version__,"cases":cases,"passed":4,"scope":"independent numeric oracle sampled finite cases; bootstrap/permutation RNG differs; no general coverage/efficacy claim"}
Path("provas/ORACULO-INDEPENDENTE.json").write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(out,indent=2,ensure_ascii=False))

