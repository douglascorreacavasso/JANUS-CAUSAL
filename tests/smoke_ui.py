import os,json
os.environ["QT_QPA_PLATFORM"]="windows"
from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from janus_causal.app import App
app=QApplication([]);w=App();w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True);w.show();app.processEvents();assert w.tabs.count()==3
w.confirm.setChecked(True);w.reps.setValue(99);w.n.setValue(120);w.register();w.tabs.setCurrentIndex(0);app.processEvents()
out=Path("provas");out.mkdir(exist_ok=True);assert w.grab().save(str(out/"P24-T01-SMOKE.png"))
w.run();assert w.worker.wait(120000);app.processEvents();assert w.result and w.result["same_protocol"];assert w.result["primary"]["estimate"] is not None
w.tabs.setCurrentIndex(1);app.processEvents();assert w.grab().save(str(out/"P24-T02-SMOKE.png"));w.tabs.setCurrentIndex(2);app.processEvents();assert w.grab().save(str(out/"P24-T03-SMOKE.png"))
r=w.result
w.design.setCurrentIndex(w.design.findData("confounded_hidden"));w.beta.setValue(0);w.register();w.run();assert w.worker.wait(120000);app.processEvents();assert w.result["primary"]["estimate"] is None and w.result["primary"]["status"]=="not_identified"
(out/"SMOKE-UI.json").write_text(json.dumps({"backend":"Qt Windows hidden","screens":3,"randomized":r,"hidden_confounder":w.result,"scope":"fixture sintética, nenhuma inferência causal externa"},ensure_ascii=False,indent=2),encoding="utf-8")
w.close();print("UI P24: três telas desktop, protocolo, worker A/B/replicação, gráfico, recibo, confundidor oculto recusado")

