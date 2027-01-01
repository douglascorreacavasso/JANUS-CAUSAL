import os
os.environ["QT_QPA_PLATFORM"]="windows"
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication
from janus_causal.app import App
from janus_causal.core import digest
app=QApplication([]);w=App();w.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen,True);w.show();app.processEvents()
w.confirm.setChecked(True);w.reps.setValue(99);w.n.setValue(80);w.register();assert "DAG declarado" in w.protocol.toPlainText();w.run();w.beta.setValue(3);assert w.worker.wait(120000);app.processEvents();assert w.result is None and "HOLD" in w.status.text()
w.register();w.run();assert w.worker.wait(120000);app.processEvents();assert w.result is not None and w.result["intervention_oracle"]["primary"]["real_intervention"] is False
r=w.result.copy();r["primary"]=dict(r["primary"]);r["primary"]["estimate"]+=10;r["primary"]["receipt_sha"]=digest({k:v for k,v in r["primary"].items() if k!="receipt_sha"});r["receipt_sha"]=digest({k:v for k,v in r.items() if k!="receipt_sha"});w.on_result(r);assert w.result is None and "HOLD" in w.status.text()
w.close();print("3 new native UI guards: declared DAG, stale worker protocol, forged resealed result refused")
