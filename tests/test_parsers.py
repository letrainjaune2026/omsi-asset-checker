# -*- coding: utf-8 -*-
"""Tests des parsers OMSI 2 (global.cfg, tuiles, .sco, .sli, .o3d...)."""
import os

from make_fixture import FIXTURE_ROOT
from app.encoding import read_text
from app import parsers
from app.models import AssetType


def test_parse_global_cfg():
    path = os.path.join(FIXTURE_ROOT, "Maps", "TestMap", "global.cfg")
    name, refs = parsers.parse_global_cfg(path, read_text(path, prefer_utf16=True))
    assert name == "Map de test Asset Checker"
    tiles = [r for r in refs if r.keyword == "[map]"]
    assert len(tiles) == 2
    assert any("tile_0_0.map" in r.value for r in tiles)
    ground = [r for r in refs if r.keyword == "[groundtex]"]
    assert any("herbe.bmp" in r.value for r in ground)
    assert any("fond_editeur.bmp" in r.value for r in refs)


def test_parse_tile_objects_and_splines():
    path = os.path.join(FIXTURE_ROOT, "Maps", "TestMap", "tile_0_0.map")
    refs = parsers.parse_tile_map(path, read_text(path, prefer_utf16=True))
    objs = [r.value for r in refs if r.asset_type is AssetType.OBJET]
    splines = [r.value for r in refs if r.asset_type is AssetType.SPLINE]
    assert "TestAddon\\busstop.sco" in objs
    assert "TestAddon\\missing_object.sco" in objs
    assert "TestAddon\\lamp.sco" in objs        # splineAttachement
    assert "TestAddon\\sign.sco" in objs        # attachObj
    assert "TestRoad\\road.sli" in splines
    assert "TestRoad\\missing_road.sli" in splines
    assert len(objs) == 4 and len(splines) == 2


def test_parse_chrono_typ():
    path = os.path.join(FIXTURE_ROOT, "Maps", "TestMap", "Chrono", "Hiver", "tile_0_0.map")
    refs = parsers.parse_tile_map(path, read_text(path, prefer_utf16=True))
    assert any(r.value == "TestAddon\\busstop_winter.sco" and r.keyword == "[typ]"
               for r in refs)


def test_parse_sco():
    path = os.path.join(FIXTURE_ROOT, "Sceneryobjects", "TestAddon", "busstop.sco")
    refs = parsers.parse_file(path)[1]
    values = {r.value for r in refs}
    assert "model\\stop.o3d" in values
    assert "stop.bmp" in values
    assert "stop_n.bmp" in values          # matl_nightmap
    assert "sound\\ambience.cfg" in values


def test_parse_sli():
    path = os.path.join(FIXTURE_ROOT, "Splines", "TestRoad", "road.sli")
    refs = parsers.parse_file(path)[1]
    assert any(r.value == "texture\\asphalt.dds" and r.asset_type is AssetType.TEXTURE
               for r in refs)


def test_parse_sound_cfg_skips_numbers():
    path = os.path.join(FIXTURE_ROOT, "Vehicles", "TestBus", "sound", "sound.cfg")
    refs = parsers.parse_file(path)[1]
    values = [r.value for r in refs]
    assert "engine.wav" in values and "compressor.wav" in values
    assert not any(v.isdigit() for v in values)


def test_parse_o3d_binary_textures():
    path = os.path.join(FIXTURE_ROOT, "Sceneryobjects", "TestAddon", "model", "stop.o3d")
    refs = parsers.parse_o3d(path)
    names = {r.value for r in refs}
    assert "stop.bmp" in names and "stop_n.bmp" in names
    assert all(r.asset_type is AssetType.TEXTURE for r in refs)


def test_parse_bus():
    path = os.path.join(FIXTURE_ROOT, "Vehicles", "TestBus", "testbus.bus")
    refs = parsers.parse_file(path)[1]
    values = {r.value for r in refs}
    assert "model\\bus.cfg" in values
    assert "script\\bus.osc" in values
    assert "sound\\sound.cfg" in values
    # Le champ numérique [number] ne doit pas produire de référence
    assert not any(v == "1" for v in values)


def test_parse_humans_txt_lines():
    path = os.path.join(FIXTURE_ROOT, "Maps", "TestMap", "humans.txt")
    refs = parsers.parse_file(path)[1]
    assert any("Humans\\adult\\man.hum" in r.value for r in refs)
