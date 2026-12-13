# -*- coding: utf-8 -*-
"""Résolution des chemins d'assets OMSI 2.

Règles implémentées (d'après la documentation OMSI / openOMSI) :
- les objets sont cherchés sous ``Sceneryobjects\\``, les splines sous
  ``Splines\\``, les véhicules sous ``Vehicles\\``, les humains sous
  ``Humans\\`` ;
- les textures sont cherchées, dans l'ordre : à côté du fichier
  référençant (sous-dossier ``texture\\`` inclus dans le chemin si écrit),
  dans le sous-dossier ``texture`` du dossier référençant (règle
  documentée des splines), puis dans le dossier global ``Texture\\`` ;
- un asset n'est déclaré MANQUANT qu'après une recherche par nom de
  fichier dans toute l'arborescence du jeu (chemin différent ≠ manquant) ;
- sans dossier OMSI configuré, la vérification est impossible
  (statut orange « Non vérifiable »).
"""
from __future__ import annotations

import os

from .models import AssetType

# Dossiers de contenu à la racine d'OMSI 2
CONTENT_DIRS = {
    AssetType.OBJET: ["Sceneryobjects"],
    AssetType.SPLINE: ["Splines"],
    AssetType.VEHICULE: ["Vehicles"],
    AssetType.HUMAIN: ["Humans"],
    AssetType.POLICE: ["Fonts"],
    AssetType.SON: ["Sounds"],
    AssetType.TEXTURE: ["Texture"],
    AssetType.MODELE_3D: [],
    AssetType.CONFIG: [],
    AssetType.AUTRE: [],
}

TEXTURE_EXTS = {"bmp", "dds", "tga", "png", "jpg", "jpeg"}


def normalize(value: str) -> str:
    """Normalise une référence : séparateurs Windows, casse, points finaux."""
    v = value.strip().strip('"').replace("/", "\\")
    v = os.path.normpath(v) if ("\\" in v) else v
    return v.lower()


def _fs(ref: str) -> str:
    """Convertit une référence OMSI (séparateurs \\) en chemin du système
    de fichiers local (sous Windows : identique)."""
    return ref.replace("\\", os.sep)


def _split(ref: str) -> tuple[str, str]:
    """Sépare une référence en (dossier, nom de fichier)."""
    ref = ref.replace("/", "\\")
    if "\\" in ref:
        d, _, f = ref.rpartition("\\")
        return d, f
    return "", ref


class PathResolver:
    """Résout les références d'assets contre l'arborescence du jeu.

    :param omsi_root: racine d'OMSI 2 (peut être None : statut non vérifiable).
    :param map_dir: dossier de la map (les tuiles/terrains y sont relatifs).
    """

    def __init__(self, omsi_root: str | None, map_dir: str | None):
        self.omsi_root = omsi_root
        self.map_dir = map_dir
        self._index: dict[str, list[str]] | None = None   # nom de fichier -> chemins
        self._index_root: str | None = None

    # ------------------------------------------------------------------
    # Index de recherche par nom (construit paresseusement)
    # ------------------------------------------------------------------
    def _build_index(self) -> dict[str, list[str]]:
        """Indexe, par nom de fichier en minuscules, tous les fichiers du
        jeu et de la map. Permet de retrouver un asset dont le chemin
        écrit diffère de l'emplacement réel."""
        index: dict[str, list[str]] = {}
        roots = []
        if self.omsi_root and os.path.isdir(self.omsi_root):
            roots.append(self.omsi_root)
        # La map peut embarquer ses propres textures/objets : on l'indexe aussi
        if self.map_dir and os.path.isdir(self.map_dir) and \
                (not self.omsi_root or not _is_subpath(self.map_dir, self.omsi_root)):
            roots.append(self.map_dir)
        for root in roots:
            for dirpath, _dirnames, filenames in os.walk(root):
                # Ignore les caches de l'éditeur, sans valeur pour l'analyse
                _dirnames[:] = [d for d in _dirnames if d.lower() not in
                                ("$recycle.bin", "system volume information")]
                for fn in filenames:
                    index.setdefault(fn.lower(), []).append(os.path.join(dirpath, fn))
        return index

    def ensure_index(self) -> None:
        """Construit l'index de recherche s'il n'existe pas encore."""
        root_key = self.omsi_root or ""
        if self._index is None or self._index_root != root_key:
            self._index = self._build_index()
            self._index_root = root_key

    # ------------------------------------------------------------------
    # Résolution
    # ------------------------------------------------------------------
    def resolve(self, raw_ref: str, asset_type: AssetType, base_dir: str) -> tuple[str, str]:
        """Résout une référence.

        :return: (statut, chemin) où statut vaut 'found', 'elsewhere',
                 'missing' ou 'unverifiable'.
        """
        ref = raw_ref.strip().strip('"').replace("/", "\\")
        if not ref:
            return "missing", ""
        # Chemin absolu valide : résolu directement (tuiles chrono découvertes)
        if os.path.isfile(ref):
            return "found", os.path.abspath(ref)
        candidates = self.candidates(ref, asset_type, base_dir)
        # Le premier candidat sert de « chemin attendu » affiché
        for cand in candidates:
            if os.path.isfile(cand):
                return "found", os.path.abspath(cand)
        # Recherche intelligente par nom de fichier dans le jeu
        _d, fname = _split(ref)
        if self.omsi_root:
            self.ensure_index()
            matches = self._index.get(fname.lower(), []) if self._index else []
            if matches:
                return "elsewhere", matches[0]
            # Certains chemins écrits omettent l'extension : essaie avec
            # l'extension canonique du type avant de déclarer manquant.
            default_ext = {AssetType.OBJET: ".sco", AssetType.SPLINE: ".sli"}.get(asset_type)
            if default_ext and not fname.lower().endswith(default_ext):
                matches = self._index.get((fname + default_ext).lower(), [])
                if matches:
                    return "elsewhere", matches[0]
            return "missing", ""
        return "unverifiable", ""

    def candidates(self, ref: str, asset_type: AssetType, base_dir: str) -> list[str]:
        """Liste ordonnée des chemins candidats pour une référence."""
        out: list[str] = []
        ref = ref.replace("/", "\\").strip().strip('"')
        # Nettoie les préfixes non valides (chemins absolus d'un autre PC)
        if re_drive(ref):
            ref = ref.split(":", 1)[1].lstrip("\\")
        d, fname = _split(ref)

        def add(path: str) -> None:
            if path not in out:
                out.append(path)

        if not self.omsi_root and not base_dir:
            return out

        # 1) Chemin relatif au fichier référençant (comportement OMSI par défaut)
        if base_dir:
            add(os.path.join(base_dir, _fs(ref)))

        root = self.omsi_root or ""
        if root:
            # 2) Chemin relatif à la racine du jeu
            add(os.path.join(root, _fs(ref)))
            # 3) Dossier de contenu canonique du type
            for content in CONTENT_DIRS.get(asset_type, []):
                add(os.path.join(root, content, _fs(ref)))

        # 4) Règles spécifiques aux textures (ordre documenté)
        if asset_type is AssetType.TEXTURE:
            if base_dir:
                # <dossier>/<sous-dossier>/texture/<nom> (règle des splines)
                add(os.path.join(base_dir, _fs(d), "texture", fname))
                # <dossier>/texture/<chemin complet>
                add(os.path.join(base_dir, "texture", _fs(ref)))
                add(os.path.join(base_dir, "texture", fname))
                # model.cfg dans model\ -> texture dans ..\texture\
                add(os.path.join(base_dir, "..", "texture", _fs(ref)))
                add(os.path.join(base_dir, "..", "texture", fname))
            if root:
                add(os.path.join(root, "Texture", _fs(ref)))
                add(os.path.join(root, "Texture", fname))
        # 5) Maillages : sous-dossier model\
        elif asset_type is AssetType.MODELE_3D:
            if base_dir:
                add(os.path.join(base_dir, "model", _fs(ref)))
                add(os.path.join(base_dir, "model", fname))
                add(os.path.join(base_dir, "..", "model", _fs(ref)))
            if root:
                add(os.path.join(root, _fs(ref)))
        # 6) Sons : sous-dossier sound\
        elif asset_type is AssetType.SON:
            if base_dir:
                add(os.path.join(base_dir, "sound", _fs(ref)))
                add(os.path.join(base_dir, "..", "sound", ref))
        # 7) Extension par défaut pour objets/splines écrits sans extension
        if asset_type in (AssetType.OBJET, AssetType.SPLINE):
            default_ext = ".sco" if asset_type is AssetType.OBJET else ".sli"
            if not fname.lower().endswith(default_ext):
                base_out = list(out)
                for cand in base_out:
                    add(cand + default_ext)
        return out

    def expected_path(self, ref: str, asset_type: AssetType, base_dir: str) -> str:
        """Chemin « attendu » à afficher : privilégie le dossier de contenu
        canonique (Sceneryobjects\\, Splines\\, Texture\\...) quand le type
        en a un, sinon le premier candidat."""
        candidates = self.candidates(ref, asset_type, base_dir)
        if not candidates:
            return ref
        content_dirs = CONTENT_DIRS.get(asset_type, [])
        if self.omsi_root and content_dirs:
            for cand in candidates:
                try:
                    rel = os.path.relpath(cand, self.omsi_root)
                except ValueError:
                    continue
                if not rel.startswith("..") and rel.split(os.sep)[0] in content_dirs:
                    return rel
        first = candidates[0]
        if self.omsi_root:
            try:
                rel = os.path.relpath(first, self.omsi_root)
                if not rel.startswith(".."):
                    return rel
            except ValueError:
                pass
        return ref


def re_drive(ref: str) -> bool:
    """True si la référence contient un préfixe de lecteur (C:\\...)."""
    return len(ref) > 2 and ref[1] == ":"


def _is_subpath(child: str, parent: str) -> bool:
    """True si `child` se trouve sous `parent`."""
    child = os.path.abspath(child).lower()
    parent = os.path.abspath(parent).lower()
    return child == parent or child.startswith(parent + os.sep)
