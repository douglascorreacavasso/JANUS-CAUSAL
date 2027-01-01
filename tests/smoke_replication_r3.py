import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PyQt6.QtWidgets import QApplication
from janus_causal.app import App
app=QApplication([]);w=App()
w.confirm.setChecked(True);w.n.setValue(120);w.reps.setValue(99)
w.register();w.run();assert w.worker.wait(120000);app.processEvents()
assert w.result["replication_check"]["state"]=="descriptive_only"
assert "formal" in w.summary.toPlainText()
w.design.setCurrentIndex(w.design.findData("confounded_hidden"))
w.register();w.run();assert w.worker.wait(120000);app.processEvents()
assert w.result["replication_check"]["state"]=="HOLD_not_comparable"
assert "indispon" in w.summary.toPlainText()
w.close()
print("GUI 4/4: comparacao descritiva e bloqueio de confundimento oculto")
