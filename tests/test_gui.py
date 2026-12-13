# -*- coding: utf-8 -*-
"""Test de fumée de l'interface graphique (hors écran, sans affichage)."""
import os

import pytest

pyside = pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")


def test_main_window_smoke(analysis_result, tmp_path, monkeypatch):
    from PySide6.QtWidgets import QApplication
    from gui.main_window import MainWindow

    monkeypatch.setattr("app.storage.app_data_dir", lambda: str(tmp_path))
    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.show()
    window.result = analysis_result
    window.history.add(analysis_result)
    window._refresh_table()
    window._refresh_history()

    assert window.table.columnCount() == 4
    assert window.table.rowCount() == analysis_result.stats.total
    assert window.history_table.rowCount() >= 1

    # Filtre : uniquement les manquants
    window.filter_combo.setCurrentIndex(1)
    missing_rows = window.table.rowCount()
    assert missing_rows == analysis_result.stats.missing
    # Filtre : uniquement les textures
    window.filter_combo.setCurrentIndex(5)
    assert window.table.rowCount() >= 1
    # Recherche par nom
    window.filter_combo.setCurrentIndex(0)
    window.search_edit.setText("busstop")
    names = {window.table.item(r, 0).text() for r in range(window.table.rowCount())}
    assert names and all("busstop" in n.lower() for n in names)
    window.search_edit.setText("")
    window.close()


def test_gui_status_colors(analysis_result):
    from PySide6.QtWidgets import QApplication
    from gui.main_window import MainWindow

    app = QApplication.instance() or QApplication([])
    window = MainWindow()
    window.result = analysis_result
    window._refresh_table()
    # Vert (trouvés) et rouge (manquants) doivent être présents, distincts
    colors = set()
    for r in range(window.table.rowCount()):
        colors.add(window.table.item(r, 3).foreground().color().name())
    assert "#2ecc71" in colors and "#e74c3c" in colors
    window.close()
