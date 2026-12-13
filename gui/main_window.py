# -*- coding: utf-8 -*-
"""Fenêtre principale d'OMSI Asset Checker (PySide6).

Structure :
- barre latérale de navigation (Analyse, Résultats, Historique, Paramètres) ;
- page « Analyse » : glisser-déposer du global.cfg, boutons Parcourir /
  Analyser, barre de progression, compteurs (total, trouvés, manquants) ;
- page « Résultats » : tableau coloré par statut, filtres, recherche,
  menu contextuel « Ouvrir le dossier », exports (TXT/CSV/XLSX/rapport) ;
- page « Historique » : analyses précédentes + réanalyse ;
- page « Paramètres » : dossier racine d'OMSI 2 (détection automatique).
"""
from __future__ import annotations

import os
import subprocess
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QDragEnterEvent, QDropEvent
from PySide6.QtWidgets import (
    QComboBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QMainWindow, QMenu, QMessageBox, QProgressBar, QPushButton,
    QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
    QApplication,
)

from .theme import DARK_QSS
from .workers import AnalyzerWorker

APP_NAME = "OMSI Asset Checker"

# Filtres du tableau : (libellé, fonction d'acceptation d'un AssetRef)
FILTERS = [
    ("Tous les assets", lambda a, t: True),
    ("Assets manquants", lambda a, t: a.status.name == "MANQUANT"),
    ("Assets trouvés", lambda a, t: a.status.name in ("TROUVE", "TROUVE_AILLEURS")),
    ("Objets", lambda a, t: a.asset_type.name == "OBJET"),
    ("Splines", lambda a, t: a.asset_type.name == "SPLINE"),
    ("Textures", lambda a, t: a.asset_type.name == "TEXTURE"),
    ("Autres fichiers", lambda a, t: a.asset_type.name not in
        ("OBJET", "SPLINE", "TEXTURE")),
]


def open_in_explorer(path: str) -> None:
    """Ouvre le dossier contenant un fichier dans l'explorateur Windows."""
    folder = os.path.dirname(path) if os.path.isfile(path) else path
    if sys.platform.startswith("win"):
        os.startfile(folder)  # noqa: S606 - ouverture volontaire par l'utilisateur
    elif sys.platform == "darwin":
        subprocess.Popen(["open", folder])
    else:
        subprocess.Popen(["xdg-open", folder])


class MainWindow(QMainWindow):
    """Fenêtre principale : navigation + pages."""

    def __init__(self):
        super().__init__()
        from app.storage import History, Settings, detect_omsi_root
        self.settings = Settings()
        self.history = History()
        if not self.settings.omsi_root:
            auto = detect_omsi_root()
            if auto:
                self.settings.omsi_root = auto
        self.result = None          # AnalysisResult courant
        self.worker = None          # thread d'analyse
        self.current_cfg = ""       # global.cfg courant (pour réanalyser)

        self.setWindowTitle(APP_NAME)
        self.resize(1180, 760)
        self.setMinimumSize(960, 600)
        self.setAcceptDrops(True)   # glisser-déposer sur toute la fenêtre

        root = QWidget(objectName="page")
        self.setCentralWidget(root)
        layout = QHBoxLayout(root)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(self._build_sidebar())

        self.pages = QStackedWidget()
        self.pages.addWidget(self._build_analyse_page())    # index 0
        self.pages.addWidget(self._build_results_page())    # index 1
        self.pages.addWidget(self._build_history_page())    # index 2
        self.pages.addWidget(self._build_settings_page())   # index 3
        layout.addWidget(self.pages, 1)

        self._nav_buttons[0].setChecked(True)

    # ------------------------------------------------------------------
    # Barre latérale
    # ------------------------------------------------------------------
    def _build_sidebar(self) -> QWidget:
        side = QWidget(objectName="sidebar")
        side.setFixedWidth(210)
        v = QVBoxLayout(side)
        v.setContentsMargins(0, 0, 0, 16)
        v.setSpacing(2)
        title = QLabel(APP_NAME, objectName="appTitle")
        subtitle = QLabel("Analyse d'assets pour maps OMSI 2", objectName="appSubtitle")
        v.addWidget(title)
        v.addWidget(subtitle)
        self._nav_buttons = []
        for index, label in enumerate(("Analyse", "Résultats", "Historique", "Paramètres")):
            btn = QPushButton(label, objectName="navButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.clicked.connect(lambda _=False, i=index: self._switch_page(i))
            v.addWidget(btn)
            self._nav_buttons.append(btn)
        v.addStretch(1)
        version = QLabel("v1.0", objectName="appSubtitle")
        v.addWidget(version)
        return side

    def _switch_page(self, index: int) -> None:
        for i, btn in enumerate(self._nav_buttons):
            btn.setChecked(i == index)
        self.pages.setCurrentIndex(index)

    # ------------------------------------------------------------------
    # Page Analyse
    # ------------------------------------------------------------------
    def _build_analyse_page(self) -> QWidget:
        page = QWidget(objectName="page")
        v = QVBoxLayout(page)
        v.setContentsMargins(28, 24, 28, 24)
        v.setSpacing(14)

        v.addWidget(QLabel("Analyse d'une map", objectName="pageTitle"))

        # Zone de glisser-déposer
        self.drop_zone = QFrame(objectName="dropZone")
        self.drop_zone.setMinimumHeight(150)
        dv = QVBoxLayout(self.drop_zone)
        dv.setAlignment(Qt.AlignCenter)
        self.drop_title = QLabel("Glissez-déposez ici le fichier global.cfg de votre map",
                                 objectName="dropTitle")
        self.drop_title.setAlignment(Qt.AlignCenter)
        drop_hint = QLabel("ou utilisez le bouton « Parcourir » ci-dessous", objectName="dropHint")
        drop_hint.setAlignment(Qt.AlignCenter)
        dv.addWidget(self.drop_title)
        dv.addWidget(drop_hint)
        v.addWidget(self.drop_zone)

        # Ligne : chemin + parcourir + analyser
        row = QHBoxLayout()
        self.cfg_edit = QLineEdit()
        self.cfg_edit.setPlaceholderText("Chemin du fichier global.cfg…")
        self.cfg_edit.textChanged.connect(lambda t: self._on_cfg_changed(t))
        browse = QPushButton("Parcourir…")
        browse.clicked.connect(self._browse_cfg)
        self.analyze_btn = QPushButton("Analyser la map", objectName="primary")
        self.analyze_btn.setEnabled(False)
        self.analyze_btn.clicked.connect(self._start_analysis)
        self.cancel_btn = QPushButton("Annuler")
        self.cancel_btn.setVisible(False)
        self.cancel_btn.clicked.connect(self._cancel_analysis)
        row.addWidget(self.cfg_edit, 1)
        row.addWidget(browse)
        row.addWidget(self.analyze_btn)
        row.addWidget(self.cancel_btn)
        v.addLayout(row)

        # Barre de progression
        self.progress = QProgressBar()
        self.progress.setVisible(False)
        self.progress.setTextVisible(True)
        v.addWidget(self.progress)
        self.progress_label = QLabel("", objectName="dropHint")
        self.progress_label.setVisible(False)
        v.addWidget(self.progress_label)

        # Nom de la map + compteurs
        self.map_name_label = QLabel("Aucune map analysée", objectName="mapName")
        v.addWidget(self.map_name_label)
        grid = QGridLayout()
        grid.setSpacing(10)
        self.counter_total = self._counter(grid, 0, 0, "Assets détectés", "counterTotal")
        self.counter_found = self._counter(grid, 0, 1, "Assets trouvés", "counterFound")
        self.counter_missing = self._counter(grid, 0, 2, "Assets manquants", "counterMissing")
        self.counter_other = self._counter(grid, 0, 3, "Non vérifiables / doublons", "counterOther")
        v.addLayout(grid)
        v.addStretch(1)

        # Dernière map analysée (accès rapide)
        recent_row = QHBoxLayout()
        recent_row.addWidget(QLabel("Analyses récentes :", objectName="dropHint"))
        self.recent_combo = QComboBox()
        self.recent_combo.setMinimumWidth(420)
        self._refresh_recent()
        self.recent_combo.currentIndexChanged.connect(self._on_recent_selected)
        recent_row.addWidget(self.recent_combo, 1)
        v.addLayout(recent_row)
        return page

    def _counter(self, grid: QGridLayout, row: int, col: int, label: str, value_id: str) -> QLabel:
        """Crée un bloc compteur (valeur colorée + libellé)."""
        box = QFrame()
        box.setStyleSheet("QFrame { background-color: #20242e; border-radius: 8px; }")
        bv = QVBoxLayout(box)
        bv.setContentsMargins(14, 10, 14, 10)
        value = QLabel("—", objectName=value_id)
        value.setProperty("class", "counterValue")
        value.setStyleSheet(f"font-size:26px; font-weight:700; color:{value_color(value_id)};")
        lab = QLabel(label, objectName="counterLabel")
        bv.addWidget(value)
        bv.addWidget(lab)
        grid.addWidget(box, row, col)
        return value

    # ------------------------------------------------------------------
    # Page Résultats
    # ------------------------------------------------------------------
    def _build_results_page(self) -> QWidget:
        page = QWidget(objectName="page")
        v = QVBoxLayout(page)
        v.setContentsMargins(28, 24, 28, 24)
        v.setSpacing(12)

        v.addWidget(QLabel("Résultats de l'analyse", objectName="pageTitle"))

        filters_row = QHBoxLayout()
        self.filter_combo = QComboBox()
        for label, _fn in FILTERS:
            self.filter_combo.addItem(label)
        self.filter_combo.currentIndexChanged.connect(lambda _i: self._refresh_table())
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Rechercher par nom d'asset…")
        self.search_edit.textChanged.connect(lambda _t: self._refresh_table())
        export_btn = QPushButton("Exporter…")
        export_btn.clicked.connect(self._show_export_menu)
        open_btn = QPushButton("Ouvrir le dossier")
        open_btn.clicked.connect(self._open_selected_folder)
        filters_row.addWidget(self.filter_combo)
        filters_row.addWidget(self.search_edit, 1)
        filters_row.addWidget(export_btn)
        filters_row.addWidget(open_btn)
        v.addLayout(filters_row)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(
            ["Nom de l'asset", "Type", "Chemin attendu", "Statut"])
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.setColumnWidth(0, 240)
        self.table.setColumnWidth(1, 110)
        self.table.setColumnWidth(2, 380)
        self.table.setColumnWidth(3, 220)
        self.table.verticalHeader().setVisible(False)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._table_menu)
        self.table.doubleClicked.connect(lambda _i: self._open_selected_folder())
        v.addWidget(self.table, 1)

        self.results_summary = QLabel("Aucun résultat — lancez d'abord une analyse.", objectName="dropHint")
        v.addWidget(self.results_summary)
        return page

    # ------------------------------------------------------------------
    # Page Historique
    # ------------------------------------------------------------------
    def _build_history_page(self) -> QWidget:
        page = QWidget(objectName="page")
        v = QVBoxLayout(page)
        v.setContentsMargins(28, 24, 28, 24)
        v.setSpacing(12)
        v.addWidget(QLabel("Historique des analyses", objectName="pageTitle"))
        self.history_table = QTableWidget(0, 6)
        self.history_table.setHorizontalHeaderLabels(
            ["Date", "Map", "Assets", "Trouvés", "Manquants", "global.cfg"])
        self.history_table.setColumnWidth(0, 130)
        self.history_table.setColumnWidth(1, 220)
        self.history_table.setColumnWidth(5, 420)
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setEditTriggers(QTableWidget.NoEditTriggers)
        v.addWidget(self.history_table, 1)
        row = QHBoxLayout()
        reanalyze = QPushButton("Réanalyser la sélection")
        reanalyze.clicked.connect(self._reanalyze_selected)
        clear = QPushButton("Vider l'historique")
        clear.clicked.connect(self._clear_history)
        row.addWidget(reanalyze)
        row.addWidget(clear)
        row.addStretch(1)
        v.addLayout(row)
        return page

    # ------------------------------------------------------------------
    # Page Paramètres
    # ------------------------------------------------------------------
    def _build_settings_page(self) -> QWidget:
        page = QWidget(objectName="page")
        v = QVBoxLayout(page)
        v.setContentsMargins(28, 24, 28, 24)
        v.setSpacing(12)
        v.addWidget(QLabel("Paramètres", objectName="pageTitle"))
        v.addWidget(QLabel("Dossier principal d'OMSI 2", objectName="h2"))
        hint = QLabel("Nécessaire pour vérifier la présence des assets. "
                      "Le dossier est détecté automatiquement en général "
                      "(ex. : C:\\Program Files (x86)\\Steam\\steamapps\\common\\OMSI 2).",
                      objectName="dropHint")
        hint.setWordWrap(True)
        v.addWidget(hint)
        row = QHBoxLayout()
        self.omsi_edit = QLineEdit(self.settings.omsi_root)
        pick = QPushButton("Parcourir…")
        pick.clicked.connect(self._browse_omsi_root)
        row.addWidget(self.omsi_edit, 1)
        row.addWidget(pick)
        v.addLayout(row)
        v.addStretch(1)
        return page

    # ------------------------------------------------------------------
    # Glisser-déposer
    # ------------------------------------------------------------------
    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.toLocalFile().lower().endswith((".cfg", ".map")):
                    self.drop_zone.setObjectName("dropZoneDrag")
                    self.drop_zone.style().unpolish(self.drop_zone)
                    self.drop_zone.style().polish(self.drop_zone)
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dragLeaveEvent(self, _event) -> None:
        self.drop_zone.setObjectName("dropZone")
        self.drop_zone.style().unpolish(self.drop_zone)
        self.drop_zone.style().polish(self.drop_zone)

    def dropEvent(self, event: QDropEvent) -> None:
        self.dragLeaveEvent(None)
        for url in event.mimeData().urls():
            path = url.toLocalFile()
            if os.path.basename(path).lower() == "global.cfg":
                self.cfg_edit.setText(path)
                event.acceptProposedAction()
                return
            if path.lower().endswith(".cfg"):
                self.cfg_edit.setText(path)
                event.acceptProposedAction()
                return
        event.ignore()

    # ------------------------------------------------------------------
    # Actions : sélection et lancement d'analyse
    # ------------------------------------------------------------------
    def _browse_cfg(self) -> None:
        start = os.path.dirname(self.cfg_edit.text()) or self.settings.omsi_root or ""
        path, _fl = QFileDialog.getOpenFileName(
            self, "Sélectionner le global.cfg de la map", start,
            "Fichier global.cfg (global.cfg);;Tous les fichiers (*.cfg *.map)")
        if path:
            self.cfg_edit.setText(path)

    def _on_cfg_changed(self, text: str) -> None:
        self.analyze_btn.setEnabled(bool(text) and os.path.isfile(text))

    def _browse_omsi_root(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Sélectionner le dossier d'OMSI 2",
                                                self.settings.omsi_root)
        if path:
            self.omsi_edit.setText(path)
            self.settings.omsi_root = path

    def _start_analysis(self) -> None:
        cfg = self.cfg_edit.text().strip()
        if not cfg or not os.path.isfile(cfg):
            QMessageBox.warning(self, APP_NAME, "Sélectionnez d'abord un fichier global.cfg valide.")
            return
        self.current_cfg = cfg
        omsi_root = self.omsi_edit.text().strip() or None
        if omsi_root and not os.path.isdir(omsi_root):
            QMessageBox.warning(self, APP_NAME,
                                "Le dossier OMSI 2 indiqué n'existe pas :\n" + omsi_root)
            return
        # Basculer l'interface en mode « analyse en cours »
        self.analyze_btn.setEnabled(False)
        self.cancel_btn.setVisible(True)
        self.progress.setVisible(True)
        self.progress_label.setVisible(True)
        self.progress.setValue(0)
        self.progress_label.setText("Préparation de l'analyse…")
        self.worker = AnalyzerWorker(cfg, omsi_root)
        self.worker.progress.connect(self._on_progress)
        self.worker.finished_ok.connect(self._on_analysis_done)
        self.worker.failed.connect(self._on_analysis_failed)
        self.worker.start()

    def _cancel_analysis(self) -> None:
        if self.worker:
            self.worker.stop()
            self.progress_label.setText("Interruption demandée…")

    def _on_progress(self, phase: str, done: int, total: int) -> None:
        self.progress.setMaximum(max(total, 1))
        self.progress.setValue(min(done, total))
        self.progress.setFormat(f"{phase} — {done}/{total}")
        self.progress_label.setText(phase)

    def _on_analysis_failed(self, message: str) -> None:
        self._analysis_ui_reset()
        QMessageBox.critical(self, APP_NAME, "L'analyse a échoué :\n" + message)

    def _analysis_ui_reset(self) -> None:
        self.analyze_btn.setEnabled(True)
        self.cancel_btn.setVisible(False)
        self.progress.setVisible(False)
        self.progress_label.setVisible(False)
        self.worker = None

    def _on_analysis_done(self, result) -> None:
        self.result = result
        self._analysis_ui_reset()
        st = result.stats
        self.map_name_label.setText(result.map_name or "Map sans nom")
        self.counter_total.setText(str(st.total))
        self.counter_found.setText(str(st.found))
        self.counter_missing.setText(str(st.missing))
        self.counter_other.setText(str(st.unverifiable + st.duplicates + st.ignored))
        self._refresh_table()
        self._refresh_history()
        self.settings.add_recent_map(result.global_cfg_path)
        self._refresh_recent()
        self._switch_page(1)
        if st.missing:
            self.results_summary.setText(
                f"{st.total} assets uniques — {st.missing} manquant(s), "
                f"{st.files_parsed} fichiers analysés.")
        else:
            self.results_summary.setText(
                f"{st.total} assets uniques, tous trouvés ou non vérifiables — "
                f"{st.files_parsed} fichiers analysés.")
        if result.errors:
            QMessageBox.warning(self, APP_NAME,
                                f"{len(result.errors)} fichier(s) n'ont pas pu être lus "
                                f"(voir le rapport détaillé).\nPremière erreur :\n"
                                + result.errors[0])

    # ------------------------------------------------------------------
    # Tableau des résultats
    # ------------------------------------------------------------------
    def _refresh_table(self) -> None:
        """Remplit le tableau selon le filtre actif et la recherche."""
        from PySide6.QtGui import QColor
        from app.models import AssetStatus

        self.table.setRowCount(0)
        if not self.result:
            self.results_summary.setText("Aucun résultat — lancez d'abord une analyse.")
            return
        label = self.filter_combo.currentText()
        accept = next(fn for name, fn in FILTERS if name == label)
        needle = self.search_edit.text().strip().lower()
        # Couleur de fond par statut : sobre, lisible sur thème sombre
        bg_by_status = {
            AssetStatus.TROUVE: "#1c3326",
            AssetStatus.TROUVE_AILLEURS: "#1c3326",
            AssetStatus.MANQUANT: "#3a2020",
            AssetStatus.NON_VERIFIABLE: "#3a2f1d",
            AssetStatus.DOUBLON: "#272b33",
            AssetStatus.IGNORE: "#272b33",
        }
        for asset in self.result.assets:
            if not accept(asset, asset.asset_type):
                continue
            if needle and needle not in asset.name.lower():
                continue
            row_idx = self.table.rowCount()
            self.table.insertRow(row_idx)
            statut = asset.status.label
            if asset.status is AssetStatus.TROUVE_AILLEURS and asset.resolved:
                statut += f"\n{asset.resolved}"
            values = [asset.name, asset.asset_type.value,
                      asset.expected or asset.raw_ref, statut]
            bg = QColor(bg_by_status.get(asset.status, "#1e222b"))
            for col, text in enumerate(values):
                item = QTableWidgetItem(text)
                item.setBackground(bg)
                if col == 3:
                    item.setForeground(QColor(asset.status.color))
                self.table.setItem(row_idx, col, item)
    # ------------------------------------------------------------------
    # Menu contextuel et exports
    # ------------------------------------------------------------------
    def _table_menu(self, pos) -> None:
        menu = QMenu(self)
        act_open = QAction("Ouvrir le dossier de l'asset", self)
        act_open.triggered.connect(self._open_selected_folder)
        act_copy = QAction("Copier le chemin attendu", self)
        act_copy.triggered.connect(self._copy_expected_path)
        menu.addAction(act_open)
        menu.addAction(act_copy)
        menu.exec(self.table.viewport().mapToGlobal(pos))

    def _selected_asset(self):
        row = self.table.currentRow()
        if row < 0 or not self.result:
            return None
        name = self.table.item(row, 0).text()
        expected = self.table.item(row, 2).text()
        for a in self.result.assets:
            if a.name == name and (a.expected or a.raw_ref) == expected:
                return a
        return None

    def _open_selected_folder(self) -> None:
        asset = self._selected_asset()
        if not asset:
            return
        target = asset.resolved or ""
        if not target:
            QMessageBox.information(
                self, APP_NAME,
                "Cet asset est manquant : aucun dossier à ouvrir.\n"
                f"Chemin attendu : {asset.expected}")
            return
        open_in_explorer(target)

    def _copy_expected_path(self) -> None:
        asset = self._selected_asset()
        if asset:
            QApplication.clipboard().setText(asset.expected or asset.raw_ref)

    def _show_export_menu(self) -> None:
        """Menu des exports : complet, manquants seuls, rapport."""
        if not self.result:
            QMessageBox.information(self, APP_NAME, "Lancez d'abord une analyse.")
            return
        menu = QMenu(self)
        choices = [
            ("Liste complète (TXT)", "txt", False),
            ("Liste complète (CSV)", "csv", False),
            ("Liste complète (Excel .xlsx)", "xlsx", False),
            ("Assets manquants uniquement (TXT)", "txt", True),
            ("Assets manquants uniquement (CSV)", "csv", True),
            ("Assets manquants uniquement (Excel .xlsx)", "xlsx", True),
            ("Rapport détaillé de la map (TXT)", "report", False),
        ]
        for label, kind, only_missing in choices:
            act = QAction(label, self)
            act.triggered.connect(
                lambda _=False, k=kind, m=only_missing: self._do_export(k, m))
            menu.addAction(act)
        menu.exec(self.cursor().pos())

    def _do_export(self, kind: str, only_missing: bool) -> None:
        """Demande un chemin à l'utilisateur puis écrit l'export choisi.

        Le dossier par défaut est « Documents » : le dossier de la map est
        souvent sous Program Files et Windows y interdit l'écriture."""
        from PySide6.QtWidgets import QFileDialog, QMessageBox
        from PySide6.QtCore import QStandardPaths
        docs = QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        name = (self.result.map_name or "map").strip() or "map"
        safe_name = "".join(c for c in name if c not in '\\/:*?"<>|').strip() or "map"
        suffix = "_manquants" if only_missing else "_assets"
        ext = {"txt": ".txt", "csv": ".csv", "xlsx": ".xlsx", "report": "_rapport.txt"}[kind]
        default = os.path.join(docs, safe_name + suffix + ext)
        path, _fl = QFileDialog.getSaveFileName(
            self, "Exporter les résultats", default,
            "Fichier texte (*.txt);;Fichier CSV (*.csv);;Classeur Excel (*.xlsx)")
        if not path:
            return
        if kind == "csv" and not path.lower().endswith(".csv"):
            path += ".csv"
        elif kind == "xlsx" and not path.lower().endswith(".xlsx"):
            path += ".xlsx"
        elif kind in ("txt", "report") and not path.lower().endswith(".txt"):
            path += ".txt"
        try:
            written = self._export(kind, path, only_missing)
        except (OSError, ValueError) as exc:
            QMessageBox.critical(
                self, APP_NAME,
                "L'export a échoué (dossier protégé ? essayez Documents) :\n"
                + str(exc))
            return
        QMessageBox.information(self, APP_NAME, "Export écrit :\n" + written)

    # ------------------------------------------------------------------
    # Historique
    # ------------------------------------------------------------------
    def _refresh_history(self) -> None:
        self.history_table.setRowCount(0)
        for i, entry in enumerate(self.history.entries):
            self.history_table.insertRow(i)
            values = [entry.get("date", ""), entry.get("map_name", ""),
                      str(entry.get("total", 0)), str(entry.get("found", 0)),
                      str(entry.get("missing", 0)), entry.get("global_cfg", "")]
            for col, text in enumerate(values):
                self.history_table.setItem(i, col, QTableWidgetItem(text))

    def _reanalyze_selected(self) -> None:
        row = self.history_table.currentRow()
        if row < 0:
            return
        cfg = self.history_table.item(row, 5).text()
        if cfg and os.path.isfile(cfg):
            self.cfg_edit.setText(cfg)
            self._switch_page(0)
            self._start_analysis()

    def _clear_history(self) -> None:
        self.history.clear()
        self._refresh_history()

    def _refresh_recent(self) -> None:
        self.recent_combo.blockSignals(True)
        self.recent_combo.clear()
        self.recent_combo.addItem("— Sélectionner une map récente —")
        for cfg in self.settings.recent_maps:
            self.recent_combo.addItem(cfg)
        self.recent_combo.blockSignals(False)

    def _on_recent_selected(self, index: int) -> None:
        if index <= 0:
            return
        cfg = self.recent_combo.currentText()
        if cfg and os.path.isfile(cfg):
            self.cfg_edit.setText(cfg)
            self._start_analysis()


def value_color(value_id: str) -> str:
    """Couleur des compteurs (cohérente avec le thème)."""
    return {
        "counterTotal": "#4fc3f7",
        "counterFound": "#2ecc71",
        "counterMissing": "#e74c3c",
        "counterOther": "#f39c12",
    }.get(value_id, "#d8dee9")


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyleSheet(DARK_QSS)
    window = MainWindow()
    window.show()
    return app.exec()
