"""Native GUI for synthetic causal lab, separate from JANUS UI."""
import os,sys,json
from pathlib import Path
from PyQt6.QtCore import Qt,QThread,pyqtSignal
from PyQt6.QtGui import QIcon,QFont,QFontDatabase,QPainter,QPen,QColor
from PyQt6.QtWidgets import (QApplication,QMainWindow,QWidget,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,QPushButton,QComboBox,QSpinBox,QDoubleSpinBox,QCheckBox,QTabWidget,QTextEdit,QLineEdit,QFileDialog)
from .core import Protocol,DESIGNS,run_study,digest,dag,verify_study
BASE=Path(__file__).resolve().parents[1]
LABEL={"randomized_estimate":"estimativa aleatorizada","randomized_simulated_DGP":"DGP aleatorizado sintético","paired_estimate":"estimativa pareada","paired_simulation":"pares simulados","conditional_estimate":"estimativa sob pressupostos","conditional_on_simulated_DGP":"condicional ao gerador declarado","not_identified":"não identificado","no_overlap":"sem sobreposição","degenerate":"dados degenerados","insufficient":"amostra insuficiente","unverified_data":"dados sem proveniência","empty":"sem dados","incomplete_pairs":"pares incompletos"}
def label(v):return LABEL.get(v,v)
STYLE="""QWidget{background:#091824;color:#e8f5fa;font-family:'Segoe UI';font-size:14px} QTabWidget::pane{border:1px solid #345566;border-radius:12px;background:#102431} QTabBar::tab{background:#122b38;padding:12px 22px;border:1px solid #345566;border-radius:9px} QTabBar::tab:selected{color:#49d7ed;border-color:#49d7ed} QPushButton{background:#173d49;border:1px solid #49d7ed;border-radius:8px;padding:9px;color:#e8f5fa} QPushButton:hover{background:#1c5262} QLineEdit,QTextEdit,QSpinBox,QDoubleSpinBox,QComboBox{background:#102431;border:1px solid #345566;border-radius:8px;padding:8px} QLabel#heading{color:#49d7ed;font-size:28px;font-weight:700} QLabel#status{color:#9edbea}"""
def init_font():
 for n in ("segoeui.ttf","segoeuib.ttf"):
  p=Path(os.environ.get("WINDIR","C:/Windows"))/"Fonts"/n
  if p.is_file():QFontDatabase.addApplicationFont(str(p))
 QApplication.instance().setFont(QFont("Segoe UI",10))
class DragLabel(QLabel):
 def mousePressEvent(self,event):
  if event.button()==Qt.MouseButton.LeftButton and self.window().windowHandle():self.window().windowHandle().startSystemMove()
class Chart(QWidget):
 def __init__(self):super().__init__();self.data=None;self.setMinimumHeight(195)
 def set_data(self,r):self.data=r;self.update()
 def paintEvent(self,e):
  q=QPainter(self);q.setRenderHint(QPainter.RenderHint.Antialiasing);q.fillRect(self.rect(),QColor("#102431"))
  q.setPen(QColor("#e8f5fa"))
  if self.data is None:q.drawText(15,30,"Sem estudo executado.");q.end();return
  rows=[("Primário",self.data["primary"]),("Replicação",self.data["replication"])]
  q.drawText(15,22,"Contraste e IC95% (quando identificável no cenário sintético)")
  vals=[0.]
  for _,r in rows:
   if r["estimate"] is not None:vals.append(r["estimate"])
   if r["interval95"]:vals+=r["interval95"]
  lo,hi=min(vals),max(vals);pad=max(.25,(hi-lo)*.12);lo-=pad;hi+=pad
  x=lambda v:145+int((v-lo)/(hi-lo)*max(1,self.width()-175))
  q.setPen(QPen(QColor("#7999a4"),1));q.drawLine(x(0),36,x(0),self.height()-35);q.drawText(x(0)-8,self.height()-16,"0");q.drawText(145,self.height()-16,f"{lo:.2f}");q.drawText(self.width()-65,self.height()-16,f"{hi:.2f}")
  for i,(label,r) in enumerate(rows):
   y=68+i*64;q.setPen(QColor("#e8f5fa"));q.drawText(15,y+4,label)
   if r["estimate"] is None:q.drawText(145,y+4,"Não identificado / sem estimativa");continue
   q.setPen(QPen(QColor("#49d7ed"),4))
   if r["interval95"]:q.drawLine(x(r["interval95"][0]),y,x(r["interval95"][1]),y)
   q.setBrush(QColor("#49d7ed"));q.drawEllipse(x(r["estimate"])-5,y-5,10,10)
  q.end()
class Worker(QThread):
 done=pyqtSignal(object); error=pyqtSignal(str)
 def __init__(self,p):super().__init__();self.p=p;self.result_sha=None
 def run(self):
  try:
   r=run_study(self.p);self.result_sha=r['receipt_sha'];self.done.emit(r)
  except Exception as e:self.error.emit(str(e))
class App(QMainWindow):
 def __init__(self):
  super().__init__();init_font();self.p=None;self.result=None;self.worker=None
  self.setWindowTitle("JANUS CAUSAL · research.causal-study");self.setWindowIcon(QIcon(str(BASE/"assets/P24-ICON.png")));self.setWindowFlags(Qt.WindowType.Window|Qt.WindowType.FramelessWindowHint);self.resize(1120,760);self.setStyleSheet(STYLE)
  central=QWidget();central.setObjectName("shell");central.setStyleSheet("QWidget#shell{border:1px solid #345566;border-radius:18px}");self.setCentralWidget(central);v=QVBoxLayout(central)
  top=QHBoxLayout();h=DragLabel("JANUS CAUSAL");h.setObjectName("heading");top.addWidget(h);top.addWidget(QLabel("Laboratório sintético · pesquisa de causalidade"));top.addStretch()
  for label,func in [("—",self.showMinimized),("□",lambda:self.showNormal() if self.isMaximized() else self.showMaximized()),("×",self.close)]:
   b=QPushButton(label);b.setFixedWidth(42);b.clicked.connect(func);top.addWidget(b)
  v.addLayout(top);self.tabs=QTabWidget();v.addWidget(self.tabs,1);self.status=QLabel("Registre protocolo antes de executar.");self.status.setObjectName("status");v.addWidget(self.status);self.setup()
 def button(self,text,fn,lay):
  b=QPushButton(text);b.clicked.connect(lambda checked=False:self.guard(fn));lay.addWidget(b);return b
 def guard(self,fn):
  try:fn()
  except Exception as e:self.status.setText("Atenção: "+str(e))
 def spin(self,a,b,default):s=QSpinBox();s.setRange(a,b);s.setValue(default);return s
 def real(self,a,b,default):s=QDoubleSpinBox();s.setRange(a,b);s.setDecimals(2);s.setValue(default);return s
 def setup(self):
  w=QWidget();v=QVBoxLayout(w);v.addWidget(QLabel("Somente variáveis e unidades fictícias; nenhum dado ou intervenção em pessoa/hardware real."))
  f=QFormLayout();self.design=QComboBox()
  for k,n in DESIGNS.items():self.design.addItem(n,k)
  self.variable=QComboBox();self.variable.addItem("Algoritmo sintético","algorithm");self.variable.addItem("Recurso sintético","resource")
  self.hypothesis=QComboBox();self.hypothesis.addItem("Contraste bilateral diferente de zero","different");self.hypothesis.addItem("Hipótese de efeito nulo","null")
  self.beta=self.real(-10,10,2);self.gamma=self.real(0,10,4);self.noise=self.real(0,10,1);self.n=self.spin(20,2000,120);self.n.setSingleStep(2);self.seed=self.spin(0,2**31-1,11);self.repseed=self.spin(0,2**31-1,73);self.reps=self.spin(99,1999,499)
  for k,x in [("Desenho",self.design),("Variável alterada (T)",self.variable),("Hipótese pré-registrada",self.hypothesis),("Efeito injetado (verdade sintética)",self.beta),("Efeito do confundidor Z",self.gamma),("Ruído sintético",self.noise),("Unidades / pares",self.n),("Semente primária",self.seed),("Semente independente",self.repseed),("Reamostragens",self.reps)]:f.addRow(k,x)
  v.addLayout(f);self.confirm=QCheckBox("Confirmo que o estudo é somente sintético; sem dados e intervenção reais.");v.addWidget(self.confirm);self.button("Registrar protocolo e estimando",self.register,v);self.protocol=QTextEdit();self.protocol.setReadOnly(True);v.addWidget(self.protocol,1);self.tabs.addTab(w,"01  Pergunta e desenho")
  w=QWidget();v=QVBoxLayout(w);self.run_btn=self.button("Executar A/B e replicação independente",self.run,v);self.chart=Chart();v.addWidget(self.chart);self.summary=QTextEdit();self.summary.setReadOnly(True);v.addWidget(self.summary,1);self.tabs.addTab(w,"02  Comparação de efeitos")
  w=QWidget();v=QVBoxLayout(w);self.evidence=QTextEdit();self.evidence.setReadOnly(True);v.addWidget(self.evidence,1);self.button("Exportar recibo JSON (local)",self.export,v);self.tabs.addTab(w,"03  Evidência e relatório")
 def current(self):
  return Protocol(design=self.design.currentData(),effect=self.beta.value(),confounder_effect=self.gamma.value(),noise=self.noise.value(),n=self.n.value(),seed=self.seed.value(),replication_seed=self.repseed.value(),resamples=self.reps.value(),hypothesis=self.hypothesis.currentData(),variable=self.variable.currentData(),synthetic=self.confirm.isChecked()).validate()
 def register(self):
  if self.worker and self.worker.isRunning():raise ValueError("Estudo em execução")
  self.p=self.current();self.result=None;self.chart.set_data(None);self.summary.clear();self.evidence.clear()
  self.protocol.setPlainText("Estimando: diferença média Y(T=1) − Y(T=0), somente no gerador sintético.\nProtocolo SHA256: "+self.p.identity()+"\n"+DESIGNS[self.p.design]+"\nSemente de replicação pré-registrada e distinta; métricas e reamostragens fixadas.");g=dag(self.p);self.protocol.append("DAG declarado (nao inferido): "+", ".join(x["from"]+" → "+x["to"] for x in g["edges"])+"\nZ observado: "+str(next(x["observed"] for x in g["nodes"] if x["id"]=="Z"))+" | OOD: novo protocolo exige novo estudo; sem transferencia.");self.status.setText("Protocolo registrado. Mudanças exigem novo registro.")
 def run(self):
  if self.p is None or self.current().identity()!=self.p.identity():raise ValueError("Registre o protocolo atualizado antes de executar")
  if self.worker and self.worker.isRunning():raise ValueError("Estudo já em execução")
  self.run_btn.setEnabled(False);self.status.setText("Simulando e reamostrando…");self.worker=Worker(self.p);self.worker.done.connect(self.on_result);self.worker.error.connect(self.on_error);self.worker.start()
 def on_error(self,s):self.run_btn.setEnabled(True);self.status.setText("Falha: "+s)
 def on_result(self,r):
  self.run_btn.setEnabled(True)
  try:valid=self.p is not None and self.current().identity()==self.p.identity() and self.worker is not None and isinstance(r,dict) and r.get('receipt_sha')==self.worker.result_sha and verify_study(self.p,r,replay=False)
  except (ValueError,TypeError):valid=False
  if not valid:
   self.result=None;self.chart.set_data(None);self.summary.clear();self.evidence.clear();self.status.setText("HOLD: protocolo mudou ou recibo divergiu; registre e execute novamente.");return
  self.result=r;self.chart.set_data(r)
  fmt=lambda x:"não estimável" if x is None else f"{x:.5f}"
  def line(name,o):
   interval=o["interval95"];ic="não estimável" if interval is None else f"[{fmt(interval[0])}, {fmt(interval[1])}]"
   return f'{name} · {label(o["status"])}\nAssociação bruta: {fmt(o["association"])} | estimativa: {fmt(o["estimate"])} | IC95% {ic}\np reamostrado: {fmt(o["p_randomization"])} | identificação: {label(o["identification"])}\n'
  c=r["replication_check"]
  comparison="Comparação descritiva indisponível: identificação/intervalo insuficientes."
  if c["state"]=="descriptive_only":
   comparison=f'Diferença de estimativas (replicação - primário): {fmt(c["estimate_difference"])} | sobreposição dos IC: {str(c["interval_overlap"])} | mesmos sinais: {str(c["sign_agreement"])}. Não é teste formal de concordância.'
  self.summary.setPlainText(line("Primário",r["primary"])+"\n"+line("Replicação",r["replication"])+"\n"+comparison+"\nAssociação não é causalidade. Oráculo do gerador separado; não identifica efeito em dados ocultos ou sem sobreposição. Nenhuma conclusão externa.")
  self.evidence.setPlainText(json.dumps(r,ensure_ascii=False,indent=2));self.status.setText("Estudo sintético verificado. Sem alegar causalidade real.")
 def export(self):
  if not self.result:raise ValueError("Execute um estudo")
  if self.current().identity()!=self.result["protocol_sha"] or self.worker is None or self.result.get('receipt_sha')!=self.worker.result_sha or not verify_study(self.p,self.result,replay=False):raise ValueError("Protocolo alterado; execute novamente")
  f,_=QFileDialog.getSaveFileName(self,"Exportar recibo local","","JSON (*.json)")
  if f:
   path=Path(f)
   with path.open("x",encoding="utf-8") as s:json.dump(self.result,s,ensure_ascii=False,indent=2)
   self.status.setText("Recibo exportado localmente.")
 def closeEvent(self,e):
  if self.worker and self.worker.isRunning():e.ignore();self.status.setText("Aguarde a simulação.");return
  super().closeEvent(e)
def main():
 app=QApplication(sys.argv);app.setApplicationName("JANUS CAUSAL");w=App();w.show();return app.exec()
if __name__=="__main__":raise SystemExit(main())

