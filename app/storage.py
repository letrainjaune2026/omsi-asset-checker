# -*- coding: utf-8 -*-
"""Persistance : paramètres de l'application et historique des analyses.

Les données sont stockées dans ``%APPDATA%/OMSIAssetChecker/`` sous
Windows (repli sur le dossier utilisateur ailleurs).
"""
from __future__ import annotations

import json
import os
from datetime import datetime

APP_DIR_NAME = "OMSIAssetChecker"


def app_data_dir() -> str:
    """Dossier de données de l'application (créé si besoin)."""
    appdata = os.environ.get("APPDATA") or os.path.expanduser("~")
    path = os.path.join(appdata, APP_DIR_NAME)
    os.makedirs(path, exist_ok=True)
    return path


class Settings:
    """Paramètres persistés (dossier OMSI 2, dernières maps analysées)."""

    def __init__(self):
        self.path = os.path.join(app_data_dir(), "settings.json")
        self.data = {}
        self.load()

    def load(self) -> None:
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                self.data = json.load(fh)
        except (OSError, ValueError):
            self.data = {}

    def save(self) -> None:
        try:
            with open(self.path, "w", encoding="utf-8") as fh:
                json.dump(self.data, fh, ensure_ascii=False, indent=2)
        except OSError:
            pass

    # Accès pratiques -----------------------------------------------------
    @property
    def omsi_root(self) -> str:
        return self.data.get("omsi_root", "")

    @omsi_root.setter
    def omsi_root(self, value: str) -> None:
        self.data["omsi_root"] = value
        self.save()

    def add_recent_map(self, global_cfg: str) -> None:
        """Mémorise une map analysée (dernières 20, dédoublonnées)."""
        recents: list[str] = self.data.get("recent_maps", [])
        if global_cfg in recents:
            recents.remove(global_cfg)
        recents.insert(0, global_cfg)
        self.data["recent_maps"] = recents[:20]
        self.save()

    @property
    def recent_maps(self) -> list[str]:
        return self.data.get("recent_maps", [])


def detect_omsi_root() -> str:
    """Tente de localiser automatiquement le dossier d'OMSI 2 (Windows).

    Vérifie les emplacements d'installation courants (Steam, Aerosoft,
    bibliothèques Steam secondaires)."""
    candidates = []
    pf86 = os.environ.get("PROGRAMFILES(X86)", r"C:\Program Files (x86)")
    pf = os.environ.get("PROGRAMFILES", r"C:\Program Files")
    steamlibs = [
        os.path.join(pf86, "Steam", "steamapps", "common", "OMSI 2"),
        os.path.join(pf, "Steam", "steamapps", "common", "OMSI 2"),
        os.path.join(pf86, "Steam", "steamapps", "common", "OMSI 2 - The Bus Simulator"),
        r"D:\Steam\steamapps\common\OMSI 2",
        r"D:\Games\OMSI 2",
        r"C:\Games\OMSI 2",
        os.path.join(pf86, "Aerosoft", "OMSI 2"),
    ]
    candidates.extend(steamlibs)
    # Bibliothèques Steam additionnelles (libraryfolders.vdf)
    vdf = os.path.join(pf86, "Steam", "steamapps", "libraryfolders.vdf")
    try:
        with open(vdf, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if '"path"' in line and '"' in line:
                    lib = line.rsplit('"', 2)[-2].replace("\\\\", "\\")
                    candidates.append(os.path.join(lib, "steamapps", "common", "OMSI 2"))
    except OSError:
        pass
    for cand in candidates:
        if os.path.isdir(cand) and os.path.isdir(os.path.join(cand, "Maps")):
            return cand
    return ""


class History:
    """Sauvegarde des analyses précédentes (JSON)."""

    def __init__(self):
        self.path = os.path.join(app_data_dir(), "history.json")
        self.entries: list[dict] = []
        self.load()

    def load(self) -> None:
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                self.entries = json.load(fh)
        except (OSError, ValueError):
            self.entries = []

    def save(self) -> None:
        try:
            with open(self.path, "w", encoding="utf-8") as fh:
                json.dump(self.entries, fh, ensure_ascii=False, indent=2)
        except OSError:
            pass

    def add(self, result) -> None:
        """Enregistre le résumé d'une analyse terminée."""
        self.entries.insert(0, {
            "date": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "map_name": result.map_name,
            "global_cfg": result.global_cfg_path,
            "omsi_root": result.omsi_root,
            "total": result.stats.total,
            "found": result.stats.found,
            "missing": result.stats.missing,
            "unverifiable": result.stats.unverifiable,
            "duplicates": result.stats.duplicates + result.stats.ignored,
            "files_parsed": result.stats.files_parsed,
        })
        self.entries = self.entries[:100]
        self.save()

    def clear(self) -> None:
        self.entries = []
        self.save()
