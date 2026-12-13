# -*- coding: utf-8 -*-
"""Tests de la résolution des chemins (règles OMSI + recherche intelligente)."""
import os
import sys

from make_fixture import FIXTURE_ROOT

# Sur Windows le système de fichiers ignore la casse : le fichier est
# trouvé directement (comportement OMSI réel). Sous Linux, il ne l'est
# que par la recherche par nom (« Trouvé (autre emplacement) »).
CASE_SENSITIVE_FS = sys.platform != "win32"
from app.models import AssetType
from app.resolver import PathResolver


def make_resolver():
    return PathResolver(FIXTURE_ROOT, os.path.join(FIXTURE_ROOT, "Maps", "TestMap"))


def test_object_resolved_in_sceneryobjects():
    r = make_resolver()
    status, path = r.resolve("TestAddon\\busstop.sco", AssetType.OBJET, r.map_dir)
    assert status == "found"
    assert "Sceneryobjects" in path and path.endswith("busstop.sco")


def test_object_missing():
    r = make_resolver()
    status, _p = r.resolve("TestAddon\\missing_object.sco", AssetType.OBJET, r.map_dir)
    assert status == "missing"


def test_texture_texture_folder_rule():
    """Règle documentée : <dossier>/<sous-dossier>/texture/<nom>."""
    r = make_resolver()
    base = os.path.join(FIXTURE_ROOT, "Splines", "TestRoad")
    status, path = r.resolve("MapABC\\Asphalt2.dds", AssetType.TEXTURE, base)
    # La texture n'existe pas sous ce nom : manquant (pas de faux positif)
    assert status == "missing"
    # Le candidat documenté doit bien être généré
    candidates = r.candidates("MapABC\\Asphalt2.dds", AssetType.TEXTURE, base)
    assert os.path.join(base, "MapABC", "texture", "Asphalt2.dds") in \
        [c.replace("/", os.sep) for c in candidates]
    # Cas réel de la fixture : texture\asphalt.dds
    status, path = r.resolve("texture\\asphalt.dds", AssetType.TEXTURE, base)
    assert status == "found"


def test_texture_found_in_global_texture_folder():
    r = make_resolver()
    status, path = r.resolve("herbe.bmp", AssetType.TEXTURE,
                             os.path.join(FIXTURE_ROOT, "Maps", "TestMap"))
    assert status == "found" and "Texture" in path


def test_wrong_subfolder_but_texture_rule_finds_it():
    """Sous-dossier erroné dans la référence : la règle « texture\\<nom> »
    retrouve quand même le fichier (statut Trouvé, pas recherche globale)."""
    r = make_resolver()
    base = os.path.join(FIXTURE_ROOT, "Sceneryobjects", "TestAddon")
    status, path = r.resolve("WrongFolder\\sign_tex.bmp", AssetType.TEXTURE, base)
    assert status == "found"
    assert os.path.join("texture", "sign_tex.bmp") in path


def test_texture_from_other_pack_found_elsewhere():
    """Texture référencée depuis un autre pack : retrouvée par recherche
    par nom (statut « Trouvé (autre emplacement) »)."""
    r = make_resolver()
    base = os.path.join(FIXTURE_ROOT, "Splines", "TestRoad")
    status, path = r.resolve("bus_livery.bmp", AssetType.TEXTURE, base)
    assert status == "elsewhere"
    assert path.endswith("bus_livery.bmp")


def test_case_insensitive_sco_lookup():
    """Arborescence écrite avec une casse différente : retrouvé quand même."""
    r = make_resolver()
    status, path = r.resolve("Trees\\tree_wrong_case.sco", AssetType.OBJET, r.map_dir)
    if CASE_SENSITIVE_FS:
        assert status == "elsewhere"
    else:
        assert status == "found"


def test_unverifiable_without_omsi_root():
    r = PathResolver(None, None)
    status, _p = r.resolve("TestAddon\\busstop.sco", AssetType.OBJET, "")
    assert status == "unverifiable"


def test_expected_path_uses_content_folder():
    r = make_resolver()
    expected = r.expected_path("TestAddon\\busstop.sco", AssetType.OBJET, r.map_dir)
    assert expected.lower().startswith("sceneryobjects")
