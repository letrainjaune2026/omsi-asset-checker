# -*- coding: utf-8 -*-
"""Analyseur principal : parcours en cascade des dépendances d'une map.

Algorithme :
1. lecture du ``global.cfg`` (UTF-16) : nom de la map + liste des tuiles ;
2. analyse de chaque tuile : objets, splines, attelages, répéteurs ;
3. parcours en largeur (BFS) : chaque fichier trouvé est lui-même analysé
   (un .sco -> ses .o3d et sound.cfg -> leurs textures, scripts, sons...),
   avec détection de boucles par ensemble de fichiers déjà visités ;
4. dédoublonnage : une même référence vue plusieurs fois met à jour le
   compteur d'occurrences ; un même fichier atteint par des références
   différentes est signalé comme doublon (ligne grise) ;
5. statuts : trouvé / trouvé ailleurs / manquant / non vérifiable.

Le travail est découpé en étapes pour pouvoir être exécuté dans un
thread d'interface (callback de progression après chaque fichier).
"""
from __future__ import annotations

import os
import traceback

from . import parsers
from .encoding import read_text
from .models import (AnalysisResult, AssetRef, AssetStatus, AssetType)
from .resolver import PathResolver, normalize

# Garde-fous pour les maps très grandes ou cycIques
MAX_FILES_PARSED = 30000
MAX_ASSETS = 200000


class Analyzer:
    """Moteur d'analyse d'une map OMSI 2."""

    def __init__(self, global_cfg_path: str, omsi_root: str | None = None,
                 progress_callback=None, should_stop=None):
        """
        :param global_cfg_path: chemin du global.cfg à analyser.
        :param omsi_root: racine d'OMSI 2 (optionnelle : statuts orange sans elle).
        :param progress_callback: fonction(phase: str, done: int, total: int).
        :param should_stop: fonction() -> bool pour annuler l'analyse.
        """
        self.global_cfg_path = os.path.abspath(global_cfg_path)
        self.omsi_root = os.path.abspath(omsi_root) if omsi_root else None
        self.map_dir = os.path.dirname(self.global_cfg_path)
        self.progress = progress_callback or (lambda *a: None)
        self.should_stop = should_stop or (lambda: False)
        self.resolver = PathResolver(self.omsi_root, self.map_dir)
        self.result = AnalysisResult()

    # ------------------------------------------------------------------
    def run(self) -> AnalysisResult:
        """Lance l'analyse complète et retourne le résultat."""
        result = self.result
        result.global_cfg_path = self.global_cfg_path
        result.map_dir = self.map_dir
        result.omsi_root = self.omsi_root or ""

        # --- 1) global.cfg -------------------------------------------------
        self.progress("Lecture de global.cfg", 0, 1)
        try:
            text = read_text(self.global_cfg_path, prefer_utf16=True)
        except OSError as exc:
            result.errors.append(f"Impossible de lire global.cfg : {exc}")
            return result
        try:
            map_name, refs = parsers.parse_global_cfg(self.global_cfg_path, text)
        except Exception as exc:  # fichier corrompu : on continue avec les tuiles trouvées autrement
            map_name, refs = "", []
            result.errors.append(f"Erreur de lecture de global.cfg : {exc}")
        result.map_name = map_name or os.path.basename(self.map_dir)

        # Liste des tuiles : référencées par [map] ; repli sur le dossier
        # si le global.cfg n'en liste aucune (anciens formats).
        tile_refs = [r for r in refs if r.keyword == "[map]"]
        if not tile_refs:
            tiles = self._discover_tiles()
            for t in tiles:
                tile_refs.append(parsers.RawReference(t, AssetType.CONFIG, "[map](dossier)", self.map_dir))
            if tiles:
                result.warnings.append(
                    "Aucune tuile listée dans global.cfg : "
                    f"{len(tiles)} tuiles découvertes dans le dossier de la map.")

        # --- 2) file d'analyse (BFS) ---------------------------------------
        # Éléments à traiter : (chemin_ou_référence, type, base_dir, parent, depth)
        queue: list[tuple] = []
        # D'abord les tuiles, référencées relativement au dossier de la map
        for tref in tile_refs:
            queue.append((tref.value, AssetType.CONFIG, self.map_dir,
                          self.global_cfg_path, 0))
        # Puis les autres références directes du global.cfg (textures de sol...)
        for r in refs:
            if r.keyword != "[map]":
                queue.append((r.value, r.asset_type, r.base_dir,
                              self.global_cfg_path, 0))
        # Les patchs chrono (Chrono\<dossier>\*.map) ne sont pas listés dans
        # global.cfg : le jeu les découvre par le dossier, on fait pareil.
        for chrono_map in self._discover_chrono_maps():
            queue.append((chrono_map, AssetType.CONFIG, self.map_dir,
                          self.global_cfg_path, 0))
            result.warnings.append(f"Patch chrono analysé : {os.path.relpath(chrono_map, self.map_dir)}")
        # Fichiers conventionnels de map, chargés par OMSI sans y être
        # référencés : ailists.cfg, humans.txt, parklist_p*.txt.
        for conv_file in self._discover_convention_files():
            queue.append((conv_file, AssetType.CONFIG, self.map_dir,
                          self.global_cfg_path, 0))

        visited_files: set[str] = set()      # fichiers déjà parsés (anti-boucle)
        self._seen_assets: dict[str, AssetRef] = {}  # clé normalisée -> ligne principale
        done = 0
        total_estimate = max(len(queue), 1)

        while queue:
            if self.should_stop():
                result.warnings.append("Analyse interrompue par l'utilisateur.")
                break
            if len(visited_files) > MAX_FILES_PARSED or len(self._seen_assets) > MAX_ASSETS:
                result.warnings.append("Limites d'analyse atteintes (map très grande).")
                break
            raw, atype, base_dir, parent, depth = queue.pop(0)
            # Progression : on estime le total en douceur
            done += 1
            if done % 5 == 0 or done <= 10:
                self.progress("Analyse des dépendances", done,
                              max(total_estimate, done + len(queue)))

            # Résolution du chemin
            status, resolved = self._resolve(raw, atype, base_dir, parent, depth)
            if resolved and os.path.isfile(resolved):
                norm_file = os.path.abspath(resolved).lower()
                # Cascade : parse le fichier s'il est analysable et jamais vu
                if norm_file not in visited_files and self._is_parseable(resolved):
                    visited_files.add(norm_file)
                    try:
                        new_map_name, child_refs = parsers.parse_file(resolved)
                    except Exception as exc:
                        child_refs = []
                        result.errors.append(f"Erreur de lecture de « {resolved} » : {exc}")
                        result.stats.read_errors += 1
                    if new_map_name and not result.map_name:
                        result.map_name = new_map_name
                    for cr in child_refs:
                        queue.append((cr.value, cr.asset_type, cr.base_dir,
                                      resolved, depth + 1))
                    result.stats.files_parsed += 1
                    total_estimate = max(total_estimate, done + len(queue))

        # --- 3) clôture -----------------------------------------------------
        assets = list(self._seen_assets.values())
        self.result.stats.recompute(assets)
        self.result.assets = assets
        self.progress("Terminé", 1, 1)
        return self.result

    # ------------------------------------------------------------------
    def _resolve(self, raw: str, atype: AssetType, base_dir: str,
                 parent: str, depth: int) -> tuple[AssetStatus, str]:
        """Résout une référence et enregistre l'asset dans le résultat."""
        result = self.result
        key = normalize(raw) + "|" + atype.value
        # Correction du type d'après l'extension réelle (plus fiable)
        ext = os.path.splitext(raw)[1].lower().lstrip(".")
        if ext:
            atype = AssetType.from_extension(ext)

        if base_dir:
            status_str, resolved = self.resolver.resolve(raw, atype, base_dir)
        else:
            status_str, resolved = "unverifiable", ""

        expected = self.resolver.expected_path(raw, atype, base_dir)

        if status_str == "found":
            status = AssetStatus.TROUVE
        elif status_str == "elsewhere":
            status = AssetStatus.TROUVE_AILLEURS
        elif status_str == "unverifiable":
            status = AssetStatus.NON_VERIFIABLE
        else:
            status = AssetStatus.MANQUANT

        # Références dynamiques (ex. [matl_freetex]) : non vérifiables par nature
        # (déjà marquées par le parser) ; statut conservé en orange.

        if key in self._seen_assets:
            main = self._seen_assets[key]
            main.occurrences += 1
            # Doublon : même asset référencé par plusieurs chemins distincts
            if main.resolved and resolved and \
                    os.path.abspath(main.resolved).lower() != os.path.abspath(resolved).lower():
                dup_key = "dup|" + normalize(main.resolved or main.raw_ref) + "|" + atype.value
                if dup_key not in self._seen_assets:
                    self._seen_assets[dup_key] = AssetRef(
                        raw_ref=raw, asset_type=atype, source_file=parent,
                        keyword="", expected=expected, resolved=resolved,
                        status=AssetStatus.DOUBLON, depth=depth, parent=parent,
                        note=f"Doublon de {main.name}")
            return status, resolved

        asset = AssetRef(
            raw_ref=raw, asset_type=atype, source_file=parent, expected=expected,
            resolved=resolved if status in (AssetStatus.TROUVE, AssetStatus.TROUVE_AILLEURS) else None,
            status=status, depth=depth, parent=parent)
        self._seen_assets[key] = asset
        return status, resolved

    # ------------------------------------------------------------------
    @staticmethod
    def _is_parseable(path: str) -> bool:
        """True si le fichier mérite d'être parsé en cascade."""
        ext = os.path.splitext(path)[1].lower().lstrip(".")
        return ext in (
            "map", "sco", "sli", "bus", "ovh", "zug", "cfg", "txt", "o3d",
            "hum", "cti", "osc", "oft", "hof", "sii", "lin",
        )

    def _discover_tiles(self) -> list[str]:
        """Repli : découvre les tuiles .map du dossier de la map."""
        tiles = []
        try:
            for fn in sorted(os.listdir(self.map_dir)):
                if fn.lower().endswith(".map"):
                    tiles.append(fn)
        except OSError:
            pass
        return tiles

    def _discover_chrono_maps(self) -> list[str]:
        """Découvre les tuiles des patchs chrono (Chrono\\<dossier>\\*.map)."""
        chrono_maps: list[str] = []
        chrono_dir = os.path.join(self.map_dir, "Chrono")
        if not os.path.isdir(chrono_dir):
            return chrono_maps
        for root, _dirs, files in os.walk(chrono_dir):
            for fn in files:
                if fn.lower().endswith(".map"):
                    chrono_maps.append(os.path.join(root, fn))
        return chrono_maps

    def _discover_convention_files(self) -> list[str]:
        """Fichiers conventionnels chargés par OMSI dans le dossier de map
        (jamais référencés dans global.cfg) : ailists.cfg, humans.txt,
        parklist_p*.txt."""
        found: list[str] = []
        try:
            names = os.listdir(self.map_dir)
        except OSError:
            return found
        for fn in names:
            low = fn.lower()
            if low in ("ailists.cfg", "humans.txt") or low.startswith("parklist_p"):
                path = os.path.join(self.map_dir, fn)
                if os.path.isfile(path):
                    found.append(path)
        return found
