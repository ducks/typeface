"""Offscreen Qt editor, isolated clipboard."""

import json
import os
import statistics
import time
from pathlib import Path

from PyQt6.QtCore import Qt, qVersion
from PyQt6.QtGui import QFont, QFontDatabase, QFontMetrics
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QTextEdit

os.environ["QT_QPA_PLATFORM"] = "offscreen"
app = QApplication([])
for p in [
    Path("examples/hello-glyph/dist/hello-glyph.ttf"),
    Path("target/compat/dist/field.ttf"),
]:
    seq = json.loads((p.parent / "routes.json").read_text())[-1]["sequence"]
    i = QFontDatabase.addApplicationFont(str(p))
    assert i >= 0
    f = QFont(QFontDatabase.applicationFontFamilies(i)[0])
    f.setPixelSize(240)
    edit = QTextEdit()
    edit.setFont(f)
    edit.resize(520, 370)
    edit.setCursorWidth(0)
    edit.show()
    edit.setFocus()
    seen = {}
    times = []
    for target in ["@", seq, seq[:-1], seq, seq[:-1], seq]:
        prev = edit.toPlainText()
        start = time.perf_counter()
        if target.startswith(prev):
            QTest.keyClicks(edit, target[len(prev) :])
        else:
            QTest.keyClick(edit, Qt.Key.Key_Backspace)
        app.processEvents()
        image = edit.viewport().grab().toImage()
        times.append((time.perf_counter() - start) * 1000)
        assert edit.toPlainText() == target
        buf = image.constBits().asstring(image.sizeInBytes())
        if target in seen:
            assert seen[target] == buf
        seen[target] = buf
    assert (
        len(set(seen.values())) == 3 and QFontMetrics(f).horizontalAdvance(seq) == 400
    )
    edit.selectAll()
    edit.copy()
    assert app.clipboard().text() == seq
    print(
        qVersion(),
        p.name,
        len(set(seen.values())),
        QFontMetrics(f).horizontalAdvance(seq),
        image.pixelColor(18, 16).name(),
        round(statistics.median(times), 2),
    )
    edit.close()
