# -*- coding: utf-8 -*-
"""Exportations des résultats d'analyse.

Formats pris en charge :
- TXT : liste simple, lisible ;
- CSV : séparateur point-virgule + BOM UTF-8 (ouverture directe dans un
  Excel français) ;
- Excel (.xlsx) : tableau coloré par statut ;
- export des manquants uniquement (TXT/CSV/XLSX) ;
- rapport détaillé de la map (TXT structuré avec statistiques et arbre
  des dépendances).
"""
from __future__ import annotations

import csv
import os
from datetime import datetime

from .models import AnalysisResult, AssetStatus

HEADERS = ["Nom de l'asset", "Type", "Chemin attendu", "Statut", "Chemin réel",
           "Référence d'origine", "Fichier source", "Occurrences"]


def _rows(result: AnalysisResult, only_missing: bool = False):
    """Lignes de données (avec chemin réel et traçabilité)."""
    for a in result.assets:
        if only_missing and a.status is not AssetStatus.MANQUANT:
            continue
        yield [
            a.name, a.asset_type.value, a.expected or a.raw_ref, a.status.label,
            a.resolved or "", a.raw_ref, a.source_file, str(a.occurrences),
        ]


def export_txt(result: AnalysisResult, path: str, only_missing: bool = False) -> str:
    """Export texte simple. Retourne le chemin écrit."""
    lines = [
        f"OMSI Asset Checker — Export{' (manquants uniquement)' if only_missing else ''}",
        f"Map : {result.map_name}",
        f"Date : {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        f"Assets : {result.stats.total} | Trouvés : {result.stats.found} | "
        f"Manquants : {result.stats.missing} | Non vérifiables : {result.stats.unverifiable}",
        "=" * 80, "",
    ]
    for row in _rows(result, only_missing):
        if row[3].startswith("Manquant"):
            lines.append(f"[MANQUANT] {row[0]}  [{row[1]}]")
            lines.append(f"    Doit être ici : {row[2]}")
            lines.append(f"    Référencé par : {row[6]}")
        elif row[3].startswith("Non vérifiable"):
            lines.append(f"[NON VÉRIFIABLE] {row[0]}  [{row[1]}]")
            lines.append(f"    Doit être ici (à vérifier) : {row[2]}")
        elif row[4]:
            lines.append(f"[{row[3].upper()}] {row[0]}  [{row[1]}]")
            lines.append(f"    Doit être ici : {row[2]}")
            lines.append(f"    Trouvé ici    : {row[4]}")
        else:
            lines.append(f"{row[0]}  [{row[1]}]  ->  {row[2]}  ({row[3]})")
    with open(path, "w", encoding="utf-8-sig", newline="\r\n") as fh:
        fh.write("\n".join(lines))
    return path


def export_csv(result: AnalysisResult, path: str, only_missing: bool = False) -> str:
    """Export CSV (point-virgule, BOM UTF-8 pour Excel FR)."""
    with open(path, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, delimiter=";")
        writer.writerow(HEADERS)
        writer.writerows(_rows(result, only_missing))
    return path


def export_xlsx(result: AnalysisResult, path: str, only_missing: bool = False) -> str:
    """Export Excel avec mise en couleur des statuts."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Assets"
    ws.append([f"Map : {result.map_name}"])
    ws.append([f"Analyse du {datetime.now().strftime('%d/%m/%Y %H:%M')} — "
               f"{result.stats.total} assets, {result.stats.missing} manquants"])
    ws.append([])
    ws.append(HEADERS)
    for cell in ws[ws.max_row]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="34495E")
    fills = {
        AssetStatus.TROUVE.value[0]: "E8F8EF",
        AssetStatus.TROUVE_AILLEURS.value[0]: "E8F8EF",
        AssetStatus.MANQUANT.value[0]: "FDEDEC",
        AssetStatus.NON_VERIFIABLE.value[0]: "FEF5E7",
        AssetStatus.DOUBLON.value[0]: "F2F3F4",
        AssetStatus.IGNORE.value[0]: "F2F3F4",
    }
    for row in _rows(result, only_missing):
        ws.append(row)
        fill = fills.get(row[3].split(" — ")[0])
        if fill:
            for cell in ws[ws.max_row]:
                cell.fill = PatternFill("solid", fgColor=fill)
    widths = [34, 14, 48, 30, 48, 36, 48, 11]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = "A5"
    wb.save(path)
    return path


def export_report(result: AnalysisResult, path: str) -> str:
    """Rapport détaillé de la map : statistiques, répartition par type,
    liste des manquants, erreurs rencontrées."""
    st = result.stats
    by_type: dict[str, list] = {}
    for a in result.assets:
        by_type.setdefault(a.asset_type.value, []).append(a)

    lines = [
        "=" * 80,
        "RAPPORT D'ANALYSE — OMSI Asset Checker",
        "=" * 80,
        f"Map                 : {result.map_name}",
        f"Fichier analysé     : {result.global_cfg_path}",
        f"Dossier de la map   : {result.map_dir}",
        f"Dossier OMSI 2      : {result.omsi_root or '(non configuré)'}",
        f"Date de l'analyse   : {datetime.now().strftime('%d/%m/%Y %H:%M')}",
        "",
        "SYNTHÈSE",
        "-" * 80,
        f"Assets uniques          : {st.total}",
        f"  Trouvés               : {st.found}",
        f"  Manquants             : {st.missing}",
        f"  Non vérifiables       : {st.unverifiable}",
        f"  Doublons / ignorés    : {st.duplicates + st.ignored}",
        f"Fichiers analysés       : {st.files_parsed}",
        f"Erreurs de lecture      : {st.read_errors}",
        "",
        "RÉPARTITION PAR TYPE",
        "-" * 80,
    ]
    for type_name, items in sorted(by_type.items(), key=lambda kv: -len(kv[1])):
        missing = sum(1 for a in items if a.status is AssetStatus.MANQUANT)
        lines.append(f"  {type_name:<16} {len(items):>6}  ({missing} manquant(s))")

    lines += ["", "ASSETS MANQUANTS", "-" * 80]
    missing = [a for a in result.assets if a.status is AssetStatus.MANQUANT]
    if not missing:
        lines.append("  Aucun : tous les assets référencés ont été trouvés.")
    for a in missing:
        lines.append(f"  {a.raw_ref}  [{a.asset_type.value}]")
        lines.append(f"      attendu : {a.expected}")
        lines.append(f"      référencé par : {a.source_file}")

    if result.warnings:
        lines += ["", "AVERTISSEMENTS", "-" * 80]
        lines += [f"  - {w}" for w in result.warnings]
    if result.errors:
        lines += ["", "ERREURS DE LECTURE", "-" * 80]
        lines += [f"  - {e}" for e in result.errors[:200]]

    lines += ["", "DÉPENDANCES EN CASCADE (extrait des 200 premiers fichiers analysés)", "-" * 80]
    seen = set()
    count = 0
    for a in result.assets:
        if count >= 200:
            break
        if a.resolved and a.resolved not in seen and a.parent:
            seen.add(a.resolved)
            count += 1
            indent = "  " * min(a.depth, 6)
            lines.append(f"{indent}{os.path.basename(a.resolved)}  <- {os.path.basename(a.parent)}")

    with open(path, "w", encoding="utf-8-sig", newline="\r\n") as fh:
        fh.write("\n".join(lines))
    return path
