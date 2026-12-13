# -*- coding: utf-8 -*-
"""Tests des décodages OMSI (UTF-16 pour les maps, ANSI pour le contenu)."""
from app.encoding import decode_omsi_text, read_text
from make_fixture import FIXTURE_ROOT
import os


def test_utf16_le_with_bom():
    data = "Map de test éà\n[friendlyname]".encode("utf-16")
    text = decode_omsi_text(data, prefer_utf16=True)
    assert "Map de test éà" in text
    assert "[friendlyname]" in text


def test_ansi_cp1252_umlauts():
    data = "Größe Straße".encode("windows-1252")
    assert decode_omsi_text(data) == "Größe Straße"


def test_utf8_without_bom():
    assert decode_omsi_text("Texte utf8 é".encode("utf-8")) == "Texte utf8 é"


def test_global_cfg_decoded_from_fixture():
    path = os.path.join(FIXTURE_ROOT, "Maps", "TestMap", "global.cfg")
    text = read_text(path, prefer_utf16=True)
    assert "[friendlyname]" in text
    assert "Map de test Asset Checker" in text


def test_ansi_sco_decoded():
    path = os.path.join(FIXTURE_ROOT, "Sceneryobjects", "TestAddon", "busstop.sco")
    text = read_text(path)
    assert "[mesh]" in text
