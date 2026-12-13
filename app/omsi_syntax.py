# -*- coding: utf-8 -*-
"""Analyse syntaxique des fichiers de configuration OMSI 2.

Format « blocs à mots-clés » documenté : un mot-clé est une ligne entière
de la forme ``[keyword]`` (sans espace avant/après) ; les lignes suivantes
sont ses paramètres, un par ligne, jusqu'au prochain mot-clé. Le texte
libre entre les blocs est ignoré par OMSI.

Particularités gérées :
- un mot-clé indenté n'en est PAS un (c'est un texte d'aide ou un bloc
  désactivé dans les fichiers officiels) ;
- ``-<DISABLED>-`` / ``-<ENABLED>-`` désactivent les blocs suivants ;
- une ligne vide peut être un paramètre à part entière.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable

_KEYWORD_RE = re.compile(r"^\[[^\[\]]+\]$")
_DISABLED = "-<DISABLED>-"


@dataclass
class KeywordBlock:
    """Un mot-clé et la liste de ses paramètres (une ligne = un paramètre)."""
    keyword: str                     # avec les crochets, ex : "[matl]"
    params: list[str] = field(default_factory=list)

    def param(self, index: int) -> str | None:
        """Paramètre d'index donné, ou None s'il n'existe pas."""
        if 0 <= index < len(self.params):
            return self.params[index]
        return None


def iter_keyword_blocks(lines: Iterable[str]) -> Iterable[KeywordBlock]:
    """Parcourt des lignes de texte et produit les blocs (mot-clé, paramètres).

    Les blocs situés après ``-<DISABLED>-`` (jusqu'à ``-<ENABLED>-``) sont
    ignorés, comme le fait OMSI pour les fichiers .bus/.sco/model.cfg.
    """
    disabled = False
    current: KeywordBlock | None = None
    for raw in lines:
        line = raw.rstrip("\r\n")
        stripped = line.strip()
        if stripped == _DISABLED:
            if current is not None:
                yield current
            disabled = True
            current = None
            continue
        if stripped == "-<ENABLED>-":
            disabled = False
            continue
        # Mot-clé : ligne ENTIÈRE de la forme [xxx], sans indentation
        if not disabled and _KEYWORD_RE.match(line):
            if current is not None:
                yield current
            current = KeywordBlock(keyword=line)
            continue
        if current is not None:
            current.params.append(line)
    if current is not None:
        yield current


def parse_blocks(text: str) -> list[KeywordBlock]:
    """Liste complète des blocs d'un fichier texte OMSI."""
    return list(iter_keyword_blocks(text.splitlines()))


# Expression d'un paramètre « ressemblant à un chemin de fichier » OMSI :
# séparateurs \\ ou /, ou extension connue. Les chemins OMSI peuvent
# contenir des espaces, on ne peut pas se baser sur des espaces.
KNOWN_EXTENSIONS = (
    "sco", "sli", "bus", "ovh", "zug", "o3d", "x",
    "bmp", "dds", "tga", "png", "jpg", "jpeg",
    "wav", "ogg", "cfg", "txt", "osc", "olu", "hum", "oft", "cti",
    "hof", "sii", "lin", "ttp", "ttl", "ttr", "owt", "oop", "odr",
    "otp", "osn", "dsc", "olf", "map", "constfile", "exe", "dll",
)

_PATH_LIKE_RE = re.compile(
    r"^[^<>|:*?\"]+[\\/][^<>|:*?\"]+\.[A-Za-z0-9]{1,5}$"
    r"|^[^<>|:*?\\/\"]+\.(?:" + "|".join(KNOWN_EXTENSIONS) + r")$",
    re.IGNORECASE,
)


def looks_like_path(value: str | None) -> bool:
    """True si la ligne ressemble à un chemin de fichier OMSI."""
    if not value:
        return False
    v = value.strip()
    if not v or len(v) > 260:
        return False
    # Numériques purs : jamais des chemins
    try:
        float(v.replace(",", "."))
        return False
    except ValueError:
        pass
    return bool(_PATH_LIKE_RE.match(v))
