# -*- coding: utf-8 -*-
"""OMSI Asset Checker — point d'entrée de l'application.

Analyse les fichiers d'une map OMSI 2 à partir de son ``global.cfg``,
suit les dépendances en cascade et liste tous les assets nécessaires
(objets, splines, textures, modèles 3D, sons, véhicules, configurations)
avec leur statut : trouvé, manquant, non vérifiable, doublon.

Lancement de l'interface graphique :
    python main.py

Analyse en ligne de commande (utile pour les tests) :
    python main.py --cli "C:\\...\\Maps\\MaMap\\global.cfg" --omsi "C:\\...\\OMSI 2"
"""
from __future__ import annotations

import argparse
import sys


def run_cli(args) -> int:
    """Analyse en mode console (sans interface graphique)."""
    from app.analyzer import Analyzer
    from app.exports import export_csv, export_report, export_txt, export_xlsx
    from app.storage import detect_omsi_root

    omsi_root = args.omsi or detect_omsi_root() or None
    analyzer = Analyzer(args.cli, omsi_root=omsi_root,
                        progress_callback=lambda phase, d, t:
                            print(f"\r{phase} : {d}/{t}", end="", flush=True))
    result = analyzer.run()
    print()
    print(f"Map                : {result.map_name}")
    print(f"Assets uniques     : {result.stats.total}")
    print(f"  Trouvés          : {result.stats.found}")
    print(f"  Manquants        : {result.stats.missing}")
    print(f"  Non vérifiables  : {result.stats.unverifiable}")
    print(f"  Doublons/ignorés : {result.stats.duplicates + result.stats.ignored}")
    print(f"Fichiers analysés  : {result.stats.files_parsed}")
    for err in result.errors[:10]:
        print(f"  [erreur] {err}")
    if args.export:
        base = args.export
        export_txt(result, base + ".txt")
        export_csv(result, base + ".csv")
        export_xlsx(result, base + ".xlsx")
        export_report(result, base + "_rapport.txt")
        print(f"Exports écrits : {base}.txt/.csv/.xlsx/_rapport.txt")
    if args.missing:
        export_txt(result, args.missing, only_missing=True)
        print(f"Manquants écrits : {args.missing}")
    return 1 if result.stats.missing and args.fail_on_missing else 0


def run_gui() -> int:
    """Lance l'interface graphique PySide6."""
    from gui.main_window import main as gui_main
    return gui_main()


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="OMSI Asset Checker",
        description="Analyse les assets nécessaires à une map OMSI 2.")
    parser.add_argument("--cli", metavar="GLOBAL.CFG",
                        help="analyse en console du global.cfg indiqué")
    parser.add_argument("--omsi", metavar="DOSSIER",
                        help="dossier racine d'OMSI 2 (recherche automatique sinon)")
    parser.add_argument("--export", metavar="PREFIXE",
                        help="préfixe des exports TXT/CSV/XLSX/rapport")
    parser.add_argument("--missing", metavar="FICHIER",
                        help="export TXT des assets manquants uniquement")
    parser.add_argument("--fail-on-missing", action="store_true",
                        help="code de retour 1 s'il manque des assets")
    args = parser.parse_args()
    if args.cli:
        return run_cli(args)
    return run_gui()


if __name__ == "__main__":
    sys.exit(main())
