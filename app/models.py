# -*- coding: utf-8 -*-
"""Modèles de données d'OMSI Asset Checker.

Définit les types d'assets, les statuts de vérification et la structure
de résultat d'une analyse de map OMSI 2.
"""
from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Optional


class AssetType(enum.Enum):
    """Catégories d'assets reconnues dans une map OMSI 2."""
    OBJET = "Objet"                # .sco (Sceneryobjects)
    SPLINE = "Spline"              # .sli (Splines)
    VEHICULE = "Véhicule"          # .bus / .ovh / .zug (Vehicles)
    MODELE_3D = "Modèle 3D"        # .o3d / .x
    TEXTURE = "Texture"            # .bmp .dds .tga .png .jpg
    SON = "Son"                    # .wav / .ogg
    SCRIPT = "Script"              # .osc / .olu
    CONFIG = "Configuration"       # .cfg / .txt / .hof / .cti / ...
    POLICE = "Police"              # .oft / bitmaps de polices
    HUMAIN = "Humain"              # .hum
    AUTRE = "Autre fichier"

    @classmethod
    def from_extension(cls, ext: str) -> "AssetType":
        """Devine le type d'un asset d'après son extension (sans point)."""
        e = ext.lower().lstrip(".")
        if e == "sco":
            return cls.OBJET
        if e == "sli":
            return cls.SPLINE
        if e in ("bus", "ovh", "zug"):
            return cls.VEHICULE
        if e in ("o3d", "x"):
            return cls.MODELE_3D
        if e in ("bmp", "dds", "tga", "png", "jpg", "jpeg"):
            return cls.TEXTURE
        if e in ("wav", "ogg", "mp3"):
            return cls.SON
        if e in ("osc", "olu"):
            return cls.SCRIPT
        if e in ("hum",):
            return cls.HUMAIN
        if e in ("oft",):
            return cls.POLICE
        if e in ("cfg", "txt", "cti", "hof", "osc", "sii", "ini", "lin",
                 "ttp", "ttl", "ttr", "owt", "oop", "odr", "otp", "osn",
                 "dsc", "olf", "rdy"):
            return cls.CONFIG
        return cls.AUTRE


class AssetStatus(enum.Enum):
    """Statut de vérification d'un asset, avec sa couleur d'affichage."""
    TROUVE = ("Trouvé", "#2ecc71")                 # vert : résolu exactement
    TROUVE_AILLEURS = ("Trouvé (autre emplacement)", "#2ecc71")  # vert : chemin différent mais présent
    MANQUANT = ("Manquant", "#e74c3c")             # rouge : introuvable dans le jeu
    NON_VERIFIABLE = ("Non vérifiable", "#f39c12")  # orange : pas de dossier OMSI / référence dynamique
    DOUBLON = ("Doublon", "#95a5a6")               # gris : même asset référencé plusieurs fois
    IGNORE = ("Référence ignorée", "#7f8c8d")      # gris : référence non vérifiable par nature

    @property
    def label(self) -> str:
        return self.value[0]

    @property
    def color(self) -> str:
        return self.value[1]


@dataclass
class AssetRef:
    """Une référence d'asset détectée dans un fichier de la map."""
    raw_ref: str                     # référence telle qu'écrite dans le fichier
    asset_type: AssetType
    source_file: str                 # fichier d'où vient la référence (chemin absolu)
    keyword: str = ""                # mot-clé [xxx] d'où elle provient (traçabilité)
    expected: str = ""               # chemin attendu (1er candidat, affiché)
    resolved: Optional[str] = None   # chemin réel trouvé (None si manquant)
    status: AssetStatus = AssetStatus.NON_VERIFIABLE
    depth: int = 0                   # profondeur en cascade (0 = référencé par global.cfg/tuiles)
    parent: Optional[str] = None     # fichier parent dans la chaîne de dépendances
    note: str = ""                   # information complémentaire
    occurrences: int = 1             # nombre de fois où la référence apparaît

    @property
    def name(self) -> str:
        """Nom du fichier seul (colonne « Nom de l'asset »)."""
        base = self.raw_ref.replace("\\", "/").split("/")[-1]
        return base

    def row(self) -> list:
        """Ligne prête pour le tableau de l'interface."""
        statut = self.status.label
        if self.status is AssetStatus.TROUVE_AILLEURS and self.resolved:
            statut += f" — {self.resolved}"
        return [self.name, self.asset_type.value, self.expected or self.raw_ref, statut]


@dataclass
class AnalysisStats:
    """Compteurs globaux d'une analyse."""
    total: int = 0
    found: int = 0
    missing: int = 0
    unverifiable: int = 0
    duplicates: int = 0
    ignored: int = 0
    files_parsed: int = 0
    read_errors: int = 0

    def recompute(self, assets: list["AssetRef"]) -> None:
        """Recalcule les compteurs à partir de la liste d'assets."""
        self.total = len(assets)
        self.found = sum(1 for a in assets if a.status in (AssetStatus.TROUVE, AssetStatus.TROUVE_AILLEURS))
        self.missing = sum(1 for a in assets if a.status is AssetStatus.MANQUANT)
        self.unverifiable = sum(1 for a in assets if a.status is AssetStatus.NON_VERIFIABLE)
        self.duplicates = sum(1 for a in assets if a.status is AssetStatus.DOUBLON)
        self.ignored = sum(1 for a in assets if a.status is AssetStatus.IGNORE)


@dataclass
class AnalysisResult:
    """Résultat complet d'une analyse de map."""
    map_name: str = ""
    global_cfg_path: str = ""
    map_dir: str = ""
    omsi_root: str = ""
    assets: list[AssetRef] = field(default_factory=list)
    stats: AnalysisStats = field(default_factory=AnalysisStats)
    errors: list[str] = field(default_factory=list)   # erreurs de lecture non fatales
    warnings: list[str] = field(default_factory=list)
