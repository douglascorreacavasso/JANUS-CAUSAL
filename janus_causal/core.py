"""JANUS causal research.causal-study — synthetic designs only, no external data or interventions."""
from __future__ import annotations
from dataclasses import asdict,dataclass
from random import Random
from statistics import mean,stdev
import hashlib,json,math

SCHEMA="janus.synthetic-study/1";PROGRAM_ID="research.causal-study"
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
  fail(self.synthetic is True and self.design in DESIGNS and self.variable in ("algorithm","resource") and self.hypothesis in ("different","null"),"Somente protocolo sintético definido")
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
def result_base(p,rows,seed):
 return {"schema":"janus.synthetic-result/1","program_id":PROGRAM_ID,"protocol_sha":p.identity(),"seed":seed,"data_sha":digest(rows),"synthetic":True,"estimand":"Diferença média do resultado sintético Y sob T=1 e T=0 na população gerada; ATE sob DGP declarado, não pessoas/intervenção real","hypothesis":"H0: efeito nulo; H1: diferente de zero (bilateral)", "scenario":p.design,"variable":p.variable,"protocol_hypothesis":p.hypothesis,"n_rows":len(rows),"injected_effect":p.effect,"injected_confounder_effect":p.confounder_effect,"association":None,"estimate":None,"interval95":None,"interval_method":None,"p_randomization":None,"p_method":None,"identification":"not_identified","status":"inconclusive","limitations":["Dados gerados, não observações reais; parâmetros conhecidos pelo simulador, não inferência empírica externa.","IC percentil bootstrap é aproximado e não elimina vieses.","Não extrapolar a pessoas, hardware, política ou situações reais."]}
def analyze(p,rows,seed):
 p.validate();fail(seed in (p.seed,p.replication_seed),"Semente não prevista");validate_rows(rows,p);out=result_base(p,rows,seed);out["source_verified_against_dgp"]=rows==dgp(p,seed)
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
def run_study(p):
 p.validate();a=dgp(p,p.seed);b=dgp(p,p.replication_seed)
 train=analyze(p,a,p.seed);rep=analyze(p,b,p.replication_seed)
 out={"schema":"janus.study-receipt/1","program_id":PROGRAM_ID,"protocol":asdict(p),"protocol_sha":p.identity(),"primary":train,"replication":rep,"replication_independent":True,"same_protocol":train["protocol_sha"]==rep["protocol_sha"],"proof_scope":"simulação sintética; nenhuma conclusão causal externa"}
 return {**out,"receipt_sha":digest(out)}

