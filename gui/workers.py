# -*- coding: utf-8 -*-
"""Thread d'analyse : exécute l'analyseur hors du thread d'interface.

Signaux émis :
- ``progress(phase, done, total)`` : avancement (phase textuelle) ;
- ``finished_ok(result)`` : analyse terminée (AnalysisResult) ;
- ``failed(message)`` : erreur fatale.
"""
from __future__ import annotations

from PySide6.QtCore import QThread, Signal


class AnalyzerWorker(QThread):
    """Exécute Analyzer.run() dans un thread séparé."""

    progress = Signal(str, int, int)
    finished_ok = Signal(object)
    failed = Signal(str)

    def __init__(self, global_cfg_path: str, omsi_root: str | None, parent=None):
        super().__init__(parent)
        self.global_cfg_path = global_cfg_path
        self.omsi_root = omsi_root
        self._stopped = False

    def stop(self) -> None:
        """Demande l'interruption de l'analyse (prise en compte au prochain fichier)."""
        self._stopped = True

    def run(self) -> None:
        try:
            from app.analyzer import Analyzer
            analyzer = Analyzer(
                self.global_cfg_path,
                omsi_root=self.omsi_root or None,
                progress_callback=lambda phase, d, t: self.progress.emit(phase, d, t),
                should_stop=lambda: self._stopped,
            )
            result = analyzer.run()
            self.finished_ok.emit(result)
        except Exception as exc:  # pragma: no cover - filet de sécurité final
            self.failed.emit(f"{exc}\n{traceback_str()}")


def traceback_str() -> str:
    import traceback
    return traceback.format_exc(limit=5)
