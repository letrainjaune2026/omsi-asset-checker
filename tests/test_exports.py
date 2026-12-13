# -*- coding: utf-8 -*-
"""Tests des exports (TXT, CSV, Excel, rapport) et de l'historique."""
import csv
import os

from app.exports import export_csv, export_report, export_txt, export_xlsx
from app.storage import History


def test_export_txt(analysis_result, tmp_path):
    p = export_txt(analysis_result, str(tmp_path / "assets.txt"))
    content = open(p, encoding="utf-8-sig").read()
    assert analysis_result.map_name in content
    assert "Manquants" in content


def test_export_csv(analysis_result, tmp_path):
    p = export_csv(analysis_result, str(tmp_path / "assets.csv"))
    with open(p, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh, delimiter=";"))
    assert rows[0][0] == "Nom de l'asset"
    assert len(rows) == analysis_result.stats.total + 1


def test_export_missing_only(analysis_result, tmp_path):
    p = export_csv(analysis_result, str(tmp_path / "missing.csv"), only_missing=True)
    with open(p, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh, delimiter=";"))
    assert len(rows) == analysis_result.stats.missing + 1
    assert all(row[3] == "Manquant" for row in rows[1:])


def test_export_xlsx(analysis_result, tmp_path):
    from openpyxl import load_workbook
    p = export_xlsx(analysis_result, str(tmp_path / "assets.xlsx"))
    wb = load_workbook(p)
    ws = wb.active
    assert ws.max_row >= analysis_result.stats.total


def test_export_report(analysis_result, tmp_path):
    p = export_report(analysis_result, str(tmp_path / "rapport.txt"))
    content = open(p, encoding="utf-8-sig").read()
    assert "RAPPORT D'ANALYSE" in content
    assert "RÉPARTITION PAR TYPE" in content
    assert "ASSETS MANQUANTS" in content


def test_history_roundtrip(analysis_result, tmp_path, monkeypatch):
    monkeypatch.setattr("app.storage.app_data_dir", lambda: str(tmp_path))
    h = History()
    h.add(analysis_result)
    h2 = History()
    assert h2.entries and h2.entries[0]["map_name"] == analysis_result.map_name
    assert h2.entries[0]["missing"] == analysis_result.stats.missing


def test_export_txt_says_where_asset_should_be(analysis_result, tmp_path):
    """L'export indique explicitement où doit se trouver chaque asset manquant."""
    p = export_txt(analysis_result, str(tmp_path / "missing.txt"), only_missing=True)
    content = open(p, encoding="utf-8-sig").read()
    assert "[MANQUANT]" in content
    assert "Doit être ici : Sceneryobjects" in content
    assert "Référencé par :" in content


def test_export_csv_expected_column_is_fix_location(analysis_result, tmp_path):
    """Colonne « Chemin attendu » : emplacement où placer l'asset manquant."""
    p = export_csv(analysis_result, str(tmp_path / "missing.csv"), only_missing=True)
    with open(p, encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.reader(fh, delimiter=";"))
    objects = [r for r in rows[1:] if r[1] == "Objet"]
    assert objects and all(r[2].startswith("Sceneryobjects") for r in objects)
