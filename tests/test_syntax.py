# -*- coding: utf-8 -*-
"""Tests de la syntaxe à mots-clés OMSI et de la détection de chemins."""
from app.omsi_syntax import looks_like_path, parse_blocks


def test_basic_blocks():
    text = "commentaire libre\n[friendlyname]\nAbribus\n\n[mesh]\nstop.o3d\n"
    blocks = parse_blocks(text)
    assert [b.keyword for b in blocks] == ["[friendlyname]", "[mesh]"]
    assert blocks[0].params == ["Abribus", ""]  # ligne vide = paramètre légal
    assert blocks[1].params == ["stop.o3d"]


def test_indented_keyword_is_not_a_keyword():
    # Un mot-clé indenté est un texte d'aide, pas un bloc (règle OMSI)
    text = "[help]\n  [exit]\n texte\n"
    blocks = parse_blocks(text)
    assert [b.keyword for b in blocks] == ["[help]"]
    assert blocks[0].params == ["  [exit]", " texte"]


def test_disabled_block_skipped():
    text = "[mesh]\na.o3d\n-<DISABLED>-\n[mesh]\nb.o3d\n-<ENABLED>-\n[mesh]\nc.o3d\n"
    blocks = parse_blocks(text)
    keywords = [b.keyword for b in blocks]
    assert keywords.count("[mesh]") == 2
    assert "b.o3d" not in [p for b in blocks for p in b.params]


def test_empty_parameter_kept():
    text = "[name]\n\n[next]\nx\n"
    blocks = parse_blocks(text)
    assert blocks[0].params == [""]


def test_looks_like_path():
    assert looks_like_path("TestAddon\\busstop.sco")
    assert looks_like_path("Splines/Roads/route.sli")
    assert looks_like_path("texture.bmp")
    assert not looks_like_path("14")
    assert not looks_like_path("-3.5")
    assert not looks_like_path("0")
    assert not looks_like_path("")
    assert not looks_like_path("tout est au vert")  # pas d'extension connue
