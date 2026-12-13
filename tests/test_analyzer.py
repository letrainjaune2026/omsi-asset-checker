# -*- coding: utf-8 -*-
"""Tests de bout en bout de l'analyseur en cascade sur le jeu d'essai."""
import os
import sys

from app.models import AssetStatus, AssetType

CASE_SENSITIVE_FS = sys.platform != "win32"


def _by_ref(result, value):
    out = [a for a in result.assets if a.raw_ref == value]
    return out[0] if out else None


def test_map_name(analysis_result):
    assert analysis_result.map_name == "Map de test Asset Checker"


def test_tiles_parsed(analysis_result):
    # global.cfg + 2 tuiles + 1 patch chrono + contenus en cascade
    assert analysis_result.stats.files_parsed >= 10


def test_direct_object_statuses(analysis_result):
    a = _by_ref(analysis_result, "TestAddon\\busstop.sco")
    assert a is not None and a.status is AssetStatus.TROUVE
    a = _by_ref(analysis_result, "TestAddon\\missing_object.sco")
    assert a is not None and a.status is AssetStatus.MANQUANT
    a = _by_ref(analysis_result, "TestRoad\\road.sli")
    assert a is not None and a.status is AssetStatus.TROUVE
    a = _by_ref(analysis_result, "TestRoad\\missing_road.sli")
    assert a is not None and a.status is AssetStatus.MANQUANT


def test_duplicate_reference_counted(analysis_result):
    """busstop.sco est placé dans les deux tuiles : occurrences = 2."""
    a = _by_ref(analysis_result, "TestAddon\\busstop.sco")
    assert a.occurrences == 2


def test_cascade_sco_to_o3d_to_texture(analysis_result):
    """Cascade : tuile -> .sco -> .o3d -> texture, chaque maillon tracé."""
    o3d = _by_ref(analysis_result, "model\\stop.o3d")
    assert o3d is not None and o3d.status is AssetStatus.TROUVE
    assert o3d.depth >= 1
    assert o3d.parent and o3d.parent.endswith("busstop.sco")
    # Texture référencée à la fois par le .sco ([matl]) et par le .o3d binaire
    tex = _by_ref(analysis_result, "stop.bmp")
    assert tex is not None and tex.status is AssetStatus.TROUVE
    assert tex.occurrences >= 2


def test_cascade_texture_subfolder(analysis_result):
    """Texture du lampadaire trouvée via le sous-dossier texture\\."""
    tex = _by_ref(analysis_result, "lampmetal.bmp")
    assert tex is not None and tex.status is AssetStatus.TROUVE


def test_wrong_folder_found_elsewhere(analysis_result):
    """Texture avec mauvais sous-dossier : retrouvée par la règle texture."""
    a = _by_ref(analysis_result, "WrongFolder\\sign_tex.bmp")
    assert a is not None and a.status is AssetStatus.TROUVE
    assert a.resolved and a.resolved.endswith("sign_tex.bmp")


def test_case_different_object_found(analysis_result):
    a = _by_ref(analysis_result, "Trees\\tree_wrong_case.sco")
    assert a is not None
    if CASE_SENSITIVE_FS:
        assert a.status is AssetStatus.TROUVE_AILLEURS
    else:
        assert a.status is AssetStatus.TROUVE


def test_chrono_typ_followed(analysis_result):
    a = _by_ref(analysis_result, "TestAddon\\busstop_winter.sco")
    assert a is not None and a.status is AssetStatus.MANQUANT


def test_vehicles_via_ailists(analysis_result):
    """Les véhicules passent par ailists.cfg -> .bus -> model.cfg -> o3d."""
    bus = _by_ref(analysis_result, "TestBus\\testbus.bus")
    assert bus is not None and bus.status is AssetStatus.TROUVE
    missing_bus = _by_ref(analysis_result, "TestBus\\missing_bus.bus")
    assert missing_bus is not None and missing_bus.status is AssetStatus.MANQUANT
    o3d = _by_ref(analysis_result, "body.o3d")
    assert o3d is not None and o3d.status is AssetStatus.TROUVE
    wav = _by_ref(analysis_result, "engine.wav")
    assert wav is not None and wav.status is AssetStatus.TROUVE
    assert wav.asset_type is AssetType.SON


def test_script_texture_deep_search(analysis_result):
    """Texture référencée depuis un script .osc : retrouvée via la règle
    ..\\texture (script dans script\\, texture dans texture\\)."""
    a = _by_ref(analysis_result, "texture\\interior.bmp")
    assert a is not None and a.status is AssetStatus.TROUVE
    assert a.resolved and "texture" in a.resolved


def test_humans_cascade(analysis_result):
    hum = _by_ref(analysis_result, "Humans\\adult\\man.hum")
    assert hum is not None and hum.status is AssetStatus.TROUVE
    cfg = _by_ref(analysis_result, "model\\man.cfg")
    assert cfg is not None and cfg.status is AssetStatus.TROUVE
    tex = _by_ref(analysis_result, "clothes.bmp")
    assert tex is not None and tex.status is AssetStatus.TROUVE


def test_no_false_positive_missing(analysis_result):
    """Aucun asset réellement présent ne doit être signalé manquant."""
    present = {"busstop.sco", "road.sli", "stop.o3d", "asphalt.dds", "herbe.bmp",
               "testbus.bus", "engine.wav", "man.hum", "interior.bmp",
               "sign_tex.bmp", "lampmetal.bmp"}
    for a in analysis_result.assets:
        name = a.name.lower()
        if name in present:
            assert a.status in (AssetStatus.TROUVE, AssetStatus.TROUVE_AILLEURS), \
                f"Faux positif manquant : {a.raw_ref} ({a.status})"


def test_stats_consistent(analysis_result):
    st = analysis_result.stats
    assert st.total == len(analysis_result.assets)
    assert st.found + st.missing + st.unverifiable + st.duplicates + st.ignored == st.total
    assert st.missing >= 4  # missing_object, missing_road, busstop_winter, missing_bus


def test_no_invented_assets(analysis_result):
    """house.sco existe dans le jeu mais n'est référencé nulle part :
    il ne doit PAS apparaître dans les résultats."""
    assert all("house" not in a.raw_ref.lower() for a in analysis_result.assets)
