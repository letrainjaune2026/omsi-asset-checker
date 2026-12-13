# -*- coding: utf-8 -*-
"""Gestion des encodages des fichiers OMSI 2.

Règles documentées (openOMSI / OMSIWiki) :
- ``global.cfg``, ``tile_*.map`` (et chrono ``*.map``) : UTF-16 LE avec BOM.
- Tout le reste : page de codes ANSI de l'auteur (Windows-1252 pour le
  contenu officiel, 1250/1251 pour certains mods), quelques fichiers UTF-8.

On applique donc : BOM -> UTF-16 ; UTF-8 valide -> UTF-8 ; sinon ANSI
(Windows-1252 par défaut, avec repli tolérant).
"""
from __future__ import annotations


def decode_omsi_text(data: bytes, prefer_utf16: bool = False) -> str:
    """Décode le contenu brut d'un fichier OMSI en texte Python.

    :param data: octets du fichier.
    :param prefer_utf16: True pour les fichiers global.cfg / tuiles .map
                         (UTF-16 LE attendu, mais on reste prudent).
    """
    if not data:
        return ""
    # BOM UTF-16 LE (FF FE) ou BE (FE FF)
    if data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        try:
            return data.decode("utf-16")
        except UnicodeDecodeError:
            pass
    if prefer_utf16 and len(data) >= 4 and data[1:2] == b"\x00" and b"\x00" not in data[2:64]:
        # Heuristique : fichier supposé UTF-16 sans BOM (rare) -> nulls réguliers
        try:
            return data.decode("utf-16-le")
        except UnicodeDecodeError:
            pass
    # UTF-8 valide (certains fichiers récents)
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        pass
    # Page ANSI : Windows-1252 ne renvoie presque jamais d'erreur
    # (tous les octets 0x80-0xFF ont une valeur), ce qui en fait un bon repli.
    return data.decode("windows-1252", errors="replace")


def read_text(path: str, prefer_utf16: bool = False) -> str:
    """Lit un fichier OMSI et le décode avec les bonnes règles."""
    with open(path, "rb") as fh:
        data = fh.read()
    return decode_omsi_text(data, prefer_utf16=prefer_utf16)
