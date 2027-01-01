"""JANUS causal research.causal-study — synthetic designs only, no external data or interventions."""
from __future__ import annotations
from dataclasses import asdict,dataclass
from random import Random
from statistics import mean,stdev
import hashlib,json,math

SCHEMA="janus.synthetic-study/1";PROGRAM_ID="research.causal-study";DGP_VERSION="janus-dgp-v1.0-synthetic"
DESIGNS={
 "randomized":"A/B aleatorizado balanceado",
 "paired":"Pareado sintético",
 "confounded_observed":"Confundimento observado (recurso prévio)",
 "confounded_hidden":"Confundimento oculto (não identificado)",
 "no_overlap":"Sem sobreposição",
 "resource_only":"Recursos confundem algoritmo; efeito direto nulo"
}
def fail(v,m):
 if not v:raise ValueError(m)
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")
def digest(x):return hashlib.sha256(canonical(x)).hexdigest()
@dataclass(frozen=True)
class Protocol:
 design:str="randomized"
 effect:float=2.0
 confounder_effect:float=4.0
 noise:float=1.0
 n:int=120
 seed:int=11
 replication_seed:int=73
 resamples:int=499
 hypothesis:str="different"
 variable:str="algorithm"
 synthetic:bool=True
 def validate(self):
  fail(self.synthetic is True and type(self.design) is str and self.design in DESIGNS and type(self.variable) is str and self.variable in ("algorithm","resource") and type(self.hypothesis) is str and self.hypothesis in ("different","null"),"Somente protocolo sintético definido")
  for v,lo,hi in ((self.effect,-10,10),(self.confounder_effect,0,10),(self.noise,0,10)):
   fail(type(v) in (int,float) and math.isfinite(v) and lo<=v<=hi,"Parâmetro fora do domínio")
  fail(type(self.n) is int and 20<=self.n<=2000 and self.n%2==0,"Amostra par entre 20 e 2000")
  fail(type(self.seed) is int and type(self.replication_seed) is int and 0<=self.seed<=2**31-1 and 0<=self.replication_seed<=2**31-1 and self.seed!=self.replication_seed,"Sementes independentes obrigatórias")
  fail(type(self.resamples) is int and 99<=self.resamples<=1999,"Reamostragens entre 99 e 1999")
  fail(self.design!="resource_only" or self.effect==0 and self.variable=="algorithm","Cenário recurso: fixe efeito direto do algoritmo em zero")
  return self
 def identity(self):
  self.validate();return digest(asdict(self))
def dgp(p,seed):
 p.validate();fail(type(seed) is int and seed in (p.seed,p.replication_seed),"Semente não prevista no protocolo")
 rng=Random(seed);rows=[]
 if p.design=="paired":
  for i in range(p.n):
   z=rng.randrange(2);base=10+p.confounder_effect*z+rng.gauss(0,p.noise)
   y0=base+rng.gauss(0,p.noise);y1=base+p.effect+rng.gauss(0,p.noise)
   rows.append({"unit":i,"t":0,"z":z,"y":y0});rows.append({"unit":i,"t":1,"z":z,"y":y1})
 else:
  ts=[0]*(p.n//2)+[1]*(p.n//2);rng.shuffle(ts)
  for i in range(p.n):
   z=rng.randrange(2)
   if p.design=="randomized":t=ts[i]
   elif p.design=="no_overlap":t=z
   else:t=int(rng.random()<(0.85 if z else 0.15))
   y=10+p.effect*t+p.confounder_effect*z+rng.gauss(0,p.noise)
   rows.append({"unit":i,"t":t,"z":None if p.design=="confounded_hidden" else z,"y":y})
 return rows
def validate_rows(rows,p):
 fail(isinstance(rows,list) and len(rows)<=4000,"Dados inválidos")
 seen=set()
 for r in rows:
  fail(isinstance(r,dict) and set(r)=={"unit","t","z","y"} and type(r["unit"]) is int and 0<=r["unit"]<p.n and type(r["t"]) is int and r["t"] in (0,1) and (r["z"] is None or type(r["z"]) is int and r["z"] in (0,1)) and type(r["y"]) in (int,float) and math.isfinite(r["y"]) and abs(r["y"])<100000,"Linha inválida")
  fail((r["unit"],r["t"]) not in seen,"Observação duplicada");seen.add((r["unit"],r["t"]))
 if p.design!="paired":fail(len({r["unit"] for r in rows})==len(rows),"Unidades não independentes")
 return rows
def contrast(a,b):return mean(b)-mean(a)
def percentile(xs,q):
 s=sorted(xs);i=(len(s)-1)*q;lo=int(i);hi=min(lo+1,len(s)-1);return s[lo]+(i-lo)*(s[hi]-s[lo])
def ci(vals):return [percentile(vals,.025),percentile(vals,.975)]
def sample(rng,x):return rng.choices(x,k=len(x))
def bootstrap_ind(a,b,reps,rng):return ci([contrast(sample(rng,a),sample(rng,b)) for _ in range(reps)])
def permutation_ind(a,b,reps,rng):
 pool=a+b;na=len(a);obs=abs(contrast(a,b));cnt=0
 for _ in range(reps):
  draw=list(pool);rng.shuffle(draw);cnt+=abs(contrast(draw[:na],draw[na:]))>=obs-1e-12
 return (cnt+1)/(reps+1)
def bootstrap_pairs(d,reps,rng):return ci([mean(sample(rng,d)) for _ in range(reps)])
def permutation_pairs(d,reps,rng):
 obs=abs(mean(d));extreme=sum(abs(mean([v if rng.randrange(2) else -v for v in d]))>=obs-1e-12 for _ in range(reps))
 return (extreme+1)/(reps+1)
def strata(rows):
 groups={}
 for z in (0,1):
  a=[r["y"] for r in rows if r["z"]==z and r["t"]==0];b=[r["y"] for r in rows if r["z"]==z and r["t"]==1]
  groups[z]=(a,b,(len(a)+len(b))/len(rows))
 return groups
def standardize(groups):
 return sum(w*contrast(a,b) for a,b,w in groups.values())
def bootstrap_strata(groups,reps,rng):
 return ci([sum(w*contrast(sample(rng,a),sample(rng,b)) for a,b,w in groups.values()) for _ in range(reps)])
def dag(p):
 p.validate()
 nodes=[{"id":"T","observed":True,"role":"treatment_label"},{"id":"Z","observed":p.design!="confounded_hidden","role":"pre_treatment_context"},{"id":"Y","observed":True,"role":"synthetic_outcome"}]
 edges=[{"from":"Z","to":"Y","coefficient":p.confounder_effect},{"from":"T","to":"Y","coefficient":p.effect}]
 if p.design in ("confounded_observed","confounded_hidden","no_overlap","resource_only"):edges.append({"from":"Z","to":"T","coefficient":None,"mechanism":"deterministic" if p.design=="no_overlap" else "Bernoulli conditioned on Z"})
 if p.design=="paired":nodes.append({"id":"U","observed":False,"role":"shared pair disturbance"});edges.append({"from":"U","to":"Y","coefficient":None})
 # This is a declared graph for the synthetic generator, not graph discovery.
 order=["Z","U","T","Y"];fail(all(order.index(x["from"])<order.index(x["to"]) for x in edges),"DAG inconsistente")
 body={"schema":"janus.declared-synthetic-dag/1","protocol_sha":p.identity(),"dgp_version":DGP_VERSION,"nodes":nodes,"edges":edges,"acyclic":True,"graph_inferred_from_data":False,"graph_empirically_validated":False}
 return {**body,"receipt_sha":digest(body)}
def intervention_truth(p,seed):
 p.validate();fail(type(seed) is int and seed in (p.seed,p.replication_seed),"Semente nao prevista")
 # Separate synthetic structural intervention, never conditioned on observational rows.
 # Nonpaired DGP: use identical exogenous Z/noise in both worlds.
 # Paired DGP: shared unit disturbance plus independent within-pair disturbances as declared.
 rng=Random(seed^0x4A414E55);diffs=[]
 for _ in range(p.n):
  z=rng.randrange(2);base=10+p.confounder_effect*z+rng.gauss(0,p.noise)
  if p.design=="paired":y0=base+rng.gauss(0,p.noise);y1=base+p.effect+rng.gauss(0,p.noise)
  else:y0=base;y1=base+p.effect
  diffs.append(y1-y0)
 body={"schema":"janus.synthetic-intervention-oracle/1","protocol_sha":p.identity(),"dgp_version":DGP_VERSION,"seed":seed,"worlds":"do(T=0), do(T=1) only in declared synthetic equation","expected_effect_injected":p.effect,"finite_simulation_mean":mean(diffs),"units":p.n,"independent_from_observational_rows":True,"identification_claim":False,"real_intervention":False,"limitations":"Oracle from known generator; does not identify effect from observational rows or establish transfer."}
 return {**body,"receipt_sha":digest(body)}
def generate_envelope(p,seed):
 rows=dgp(p,seed)
 body={"schema":"janus.generated-envelope/1","protocol_sha":p.identity(),"dgp_version":DGP_VERSION,"seed":seed,"rows_sha":digest(rows),"rows":rows,"synthetic":True}
 return {**body,"receipt_sha":digest(body)}
def analyze_envelope(p,envelope):
 p.validate();fail(type(envelope) is dict and set(envelope)=={"schema","protocol_sha","dgp_version","seed","rows_sha","rows","synthetic","receipt_sha"},"Envelope invalido")
 body={k:v for k,v in envelope.items() if k!="receipt_sha"}
 fail(envelope["schema"]=="janus.generated-envelope/1" and envelope["synthetic"] is True and envelope["protocol_sha"]==p.identity() and envelope["dgp_version"]==DGP_VERSION and type(envelope["seed"]) is int and envelope["seed"] in (p.seed,p.replication_seed),"HOLD: protocolo/versao/seed divergente; nao transferir")
 validate_rows(envelope["rows"],p)
 fail(envelope["rows_sha"]==digest(envelope["rows"]) and envelope["receipt_sha"]==digest(body) and canonical(envelope)==canonical(generate_envelope(p,envelope["seed"])),"HOLD: envelope nao corresponde ao gerador")
 return analyze(p,envelope["rows"],envelope["seed"])
def transfer_gate(source,target):
 source.validate();target.validate()
 different=[k for k,v in asdict(source).items() if canonical(v)!=canonical(asdict(target)[k])]
 body={"schema":"janus.transfer-gate/1","source_protocol_sha":source.identity(),"target_protocol_sha":target.identity(),"state":"HOLD_protocol_shift" if different else "same_protocol_replay_only","changed_fields":different,"estimate_transfer_allowed":False,"external_generalization":False,"required":"Executar novo estudo sintético e manter evidencias separadas."}
 return {**body,"receipt_sha":digest(body)}
def result_base(p,rows,seed):
 return {"schema":"janus.synthetic-result/1","program_id":PROGRAM_ID,"protocol_sha":p.identity(),"seed":seed,"data_sha":digest(rows),"synthetic":True,"estimand":"Diferença média do resultado sintético Y sob T=1 e T=0 na população gerada; ATE sob DGP declarado, não pessoas/intervenção real","hypothesis":"H0: efeito nulo; H1: diferente de zero (bilateral)", "scenario":p.design,"variable":p.variable,"protocol_hypothesis":p.hypothesis,"n_rows":len(rows),"dgp_version":DGP_VERSION,"dag":dag(p),"injected_effect":p.effect,"injected_confounder_effect":p.confounder_effect,"association":None,"estimate":None,"interval95":None,"interval_method":None,"p_randomization":None,"p_method":None,"identification":"not_identified","status":"inconclusive","limitations":["Dados gerados, não observações reais; parâmetros conhecidos pelo simulador, não inferência empírica externa.","IC percentil bootstrap é aproximado e não elimina vieses.","Não extrapolar a pessoas, hardware, política ou situações reais."]}
def analyze(p,rows,seed):
 p.validate();fail(type(seed) is int and seed in (p.seed,p.replication_seed),"Semente não prevista");validate_rows(rows,p);out=result_base(p,rows,seed);out["source_verified_against_dgp"]=canonical(rows)==canonical(dgp(p,seed))
 def done(status,reason):
  out["status"]=status;out["limitations"].append(reason);return {**out,"receipt_sha":digest(out)}
 if not rows:return done("empty","Sem observações; nenhum estimador executado.")
 a=[r["y"] for r in rows if r["t"]==0];b=[r["y"] for r in rows if r["t"]==1];out["group_counts"]={"control":len(a),"treatment":len(b)}
 if min(len(a),len(b))<5:return done("insufficient","Grupo ausente ou pequeno; efeito e incerteza não estimáveis.")
 out["association"]=contrast(a,b)
 if p.design=="paired":
  pairs_shape={}
  for row in rows:pairs_shape.setdefault(row["unit"],set()).add(row["t"])
  if len(pairs_shape)<10 or any(q!={0,1} for q in pairs_shape.values()):return done("incomplete_pairs","Pares incompletos; não produzir estimativa pareada.")
 if not out["source_verified_against_dgp"]:return done("unverified_data","Dados não correspondem ao gerador e protocolo pinados; associação descritiva apenas.")
 if p.design=="confounded_hidden":
  out["limitations"].append("Z oculto influencia tratamento e resultado; associação bruta não identifica ATE.");return done("not_identified","Nenhum ajuste ou p-valor aleatorizado é produzido.")
 if p.design in ("confounded_observed","no_overlap","resource_only"):
  if any(r["z"] is None for r in rows):return done("not_identified","Confundidor não medido; sem ajuste causal.")
  g=strata(rows);out["balance"]={str(z):{"control":len(x),"treatment":len(y),"weight":w} for z,(x,y,w) in g.items()}
  if any(w==0 or min(len(x),len(y))<5 for x,y,w in g.values()):return done("no_overlap","Positividade/apoio insuficiente em estrato; não extrapolar.")
  out["estimate"]=standardize(g);out["identification"]="conditional_on_simulated_DGP"
  out["assumptions"]=["Z pré-tratamento observado, consistência, ausência de confundidores adicionais no DGP, sobreposição; não verificados em mundo real."]
  if all(len(set(x))==1 and len(set(y))==1 for x,y,w in g.values()):return done("degenerate","Variação insuficiente; intervalo reamostrado não é informativo.")
  out["interval95"]=bootstrap_strata(g,p.resamples,Random(seed^0xA13E));out["interval_method"]="bootstrap percentil estratificado; pesos empíricos fixados"
  return done("conditional_estimate","Sem p-valor de aleatorização para atribuição observacional.")
 if p.design=="paired":
  pairs={}
  for r in rows:pairs.setdefault(r["unit"],{})[r["t"]]=r["y"]
  if len(pairs)<10 or any(set(v)!={0,1} for v in pairs.values()):return done("incomplete_pairs","Pares incompletos; não misturar estimador pareado com independente.")
  dif=[v[1]-v[0] for v in pairs.values()];out["estimate"]=mean(dif);out["identification"]="paired_simulation"
  out["assumptions"]=["Unidades sintéticas independentes, medidas pareadas; diferenças simétricas sob H0 para teste de sinais aleatórios."]
  if max(dif)-min(dif)<1e-12:return done("degenerate","Diferenças constantes: incerteza reamostrada não informativa.")
  out["interval95"]=bootstrap_pairs(dif,p.resamples,Random(seed^0xA13E));out["interval_method"]="bootstrap percentil por pares"
  out["p_randomization"]=permutation_pairs(dif,p.resamples,Random(seed^0x91C2));out["p_method"]="inversão aleatória de sinais (bilateral, pressuposto de simetria)"
  return done("paired_estimate","Comparação pareada sintética, não contrafactual observado em pessoas.")
 if p.design=="randomized":
  out["estimate"]=out["association"];out["identification"]="randomized_simulated_DGP";out["assumptions"]=["Atribuição balanceada aleatória independente dos resultados potenciais; unidades sintéticas independentes; H0 agudo sob embaralhamento."]
  if len(set(a))==1 and len(set(b))==1:return done("degenerate","Variação intragrupo nula: IC reamostrado não informativo.")
  out["interval95"]=bootstrap_ind(a,b,p.resamples,Random(seed^0xA13E));out["interval_method"]="bootstrap percentil por grupos independentes"
  out["p_randomization"]=permutation_ind(a,b,p.resamples,Random(seed^0x91C2));out["p_method"]="permutação bilateral de rótulos, tamanhos preservados"
  return done("randomized_estimate","Identificação limitada ao mecanismo de geração declarado.")
 raise ValueError("Desenho não admitido")
def replication_check(primary, replication):
 # A descriptive comparison only; overlap is not a formal test of agreement.
 # In particular, no numerical comparison of unidentified/degenerate estimates.
 allowed={"randomized_estimate","paired_estimate","conditional_estimate"}
 def usable(r):
  if r.get("status") not in allowed:return False
  i=r.get("interval95");e=r.get("estimate")
  return type(e) in (int,float) and math.isfinite(e) and type(i) is list and len(i)==2 and all(type(x) in (int,float) and math.isfinite(x) for x in i) and i[0]<=i[1]
 body={"schema":"janus.synthetic-replication-check/1","primary_receipt_sha":primary["receipt_sha"],"replication_receipt_sha":replication["receipt_sha"],"state":"HOLD_not_comparable","estimate_difference":None,"interval_overlap":None,"sign_agreement":None,"both_intervals_cover_injected_effect":None,"empirical_validation":False,"external_generalization":False,"formal_agreement_test":False}
 if primary.get("protocol_sha")==replication.get("protocol_sha") and primary.get("seed")!=replication.get("seed") and primary.get("synthetic") is True and replication.get("synthetic") is True and primary.get("injected_effect")==replication.get("injected_effect") and usable(primary) and usable(replication):
  a,b=primary["interval95"],replication["interval95"];x,y=primary["estimate"],replication["estimate"]
  body.update(state="descriptive_only",estimate_difference=y-x,interval_overlap=max(a[0],b[0])<=min(a[1],b[1]),sign_agreement=((x>0)-(x<0))==((y>0)-(y<0)),both_intervals_cover_injected_effect=a[0]<=primary["injected_effect"]<=a[1] and b[0]<=replication["injected_effect"]<=b[1])
 return {**body,"receipt_sha":digest(body)}
def run_study(p):
 p.validate();a=generate_envelope(p,p.seed);b=generate_envelope(p,p.replication_seed)
 train=analyze_envelope(p,a);rep=analyze_envelope(p,b)
 out={"schema":"janus.study-receipt/1","program_id":PROGRAM_ID,"dgp_version":DGP_VERSION,"protocol":asdict(p),"protocol_sha":p.identity(),"primary":train,"replication":rep,"replication_independent":True,"replication_scope":"Distinct predeclared PRNG seeds under same synthetic DGP, not independent empirical evidence or OOD validation.","generator_receipts":{"primary":a["receipt_sha"],"replication":b["receipt_sha"]},"dag":dag(p),"intervention_oracle":{"primary":intervention_truth(p,p.seed),"replication":intervention_truth(p,p.replication_seed)},"transfer_gate":transfer_gate(p,p),"replication_check":replication_check(train,rep),"same_protocol":train["protocol_sha"]==rep["protocol_sha"],"proof_scope":"simulacao sintetica; nenhuma conclusao causal externa"}
 return {**out,"receipt_sha":digest(out)}
def verify_study(p,result,replay=True):
 p.validate()
 if type(result) is not dict:return False
 try:
  body={k:v for k,v in result.items() if k!="receipt_sha"}
  if result.get("receipt_sha")!=digest(body) or result.get("protocol_sha")!=p.identity() or result.get("dgp_version")!=DGP_VERSION or canonical(result.get("protocol"))!=canonical(asdict(p)):return False
  if any(result[k]["receipt_sha"]!=digest({x:y for x,y in result[k].items() if x!="receipt_sha"}) or result[k]["protocol_sha"]!=p.identity() or result[k]["seed"]!=seed for k,seed in (("primary",p.seed),("replication",p.replication_seed))):return False
  if canonical(result["replication_check"])!=canonical(replication_check(result["primary"],result["replication"])):return False
  if canonical(result["dag"])!=canonical(dag(p)) or canonical(result["transfer_gate"])!=canonical(transfer_gate(p,p)):return False
  return canonical(result)==canonical(run_study(p)) if replay else True
 except (KeyError,TypeError,ValueError,OverflowError):return False
