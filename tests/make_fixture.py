# -*- coding: utf-8 -*-
"""Fabrique un jeu d'essai OMSI 2 réaliste pour les tests.

Reproduit fidèlement les formats réels : global.cfg et tuiles .map en
UTF-16 LE avec BOM et CRLF, contenus ANSI (Windows-1252), .o3d binaires
avec noms de textures embarqués, arborescence Sceneryobjects/Splines/
Texture/Vehicles/Humans.
"""
from __future__ import annotations

import os

FIXTURE_ROOT = os.path.join(os.path.dirname(__file__), "fixtures", "omsi")


def _write_utf16(path: str, text: str) -> None:
    """Écrit un fichier UTF-16 LE avec BOM et fins de ligne CRLF (map)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = text.replace("\n", "\r\n").encode("utf-16")
    with open(path, "wb") as fh:
        fh.write(data)


def _write_ansi(path: str, text: str) -> None:
    """Écrit un fichier ANSI Windows-1252 avec CRLF (contenus)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = text.replace("\n", "\r\n").encode("windows-1252")
    with open(path, "wb") as fh:
        fh.write(data)


def _write_binary(path: str, data: bytes) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(data)


def make_fixture() -> str:
    """Construit l'arborescence de test et retourne la racine OMSI."""
    root = FIXTURE_ROOT
    map_dir = os.path.join(root, "Maps", "TestMap")

    # --- global.cfg (UTF-16 LE, comme les vraies maps) -------------------
    global_cfg = """OMSI 2 map file — generated for tests
[friendlyname]
Map de test Asset Checker

[description]
0

[version]
10

[backgroundimage]
Editors\\fond_editeur.bmp

[groundtex]
Texture\\herbe.bmp
0
64
1
1

[map]
0
0
tile_0_0.map

[map]
1
0
tile_0_1.map

[entrypoints]
1
1
0
10
0
20
0
0
0
1
0
Arrêt principal
"""
    _write_utf16(os.path.join(map_dir, "global.cfg"), global_cfg)

    # --- tuiles (UTF-16 LE) ----------------------------------------------
    tile_00 = """Tile 0 0
[version]
14

[object]
0
TestAddon\\busstop.sco
1
10.5
0
20.3
0
0
0
0

[object]
0
TestAddon\\missing_object.sco
2
40
0
12
0
0
0
0

[spline]
0
TestRoad\\road.sli
3
-1
-1
0
0
0
90
50
0
0
0
0
0
0
0

[spline]
0
TestRoad\\missing_road.sli
4
-1
-1
30
0
0
90
50
0
0
0
0
0
0
0

[splineAttachement]
0
TestAddon\\lamp.sco
5
0
0
0
0
0
0
25
100
0
0

[attachObj]
0
TestAddon\\sign.sco
6
1
0
0
90
0
0
0
"""
    _write_utf16(os.path.join(map_dir, "tile_0_0.map"), tile_00)

    tile_01 = """Tile 1 0
[version]
14

[object]
0
TestAddon\\busstop.sco
7
5
0
5
0
0
0
0

[object]
0
Trees\\tree_wrong_case.sco
8
15
0
15
0
0
0
0
"""
    _write_utf16(os.path.join(map_dir, "tile_0_1.map"), tile_01)

    # --- patch chrono (découvert par dossier, comme OMSI) ----------------
    chrono = """Chrono patch hiver
[version]
14

[typ]
2
TestAddon\\busstop_winter.sco
1
"""
    _write_utf16(os.path.join(map_dir, "Chrono", "Hiver", "tile_0_0.map"), chrono)

    humans = """Personnes de la map
Humans\\adult\\man.hum
"""
    _write_ansi(os.path.join(map_dir, "humans.txt"), humans)

    ailists = """[aigroup_1]
TestBus\\testbus.bus
TestBus\\missing_bus.bus
"""
    _write_ansi(os.path.join(map_dir, "ailists.cfg"), ailists)

    # --- Sceneryobjects ---------------------------------------------------
    _write_ansi(os.path.join(root, "Sceneryobjects", "TestAddon", "busstop.sco"), """
[friendlyname]
Abribus de test

[mesh]
model\\stop.o3d

[matl]
stop.bmp
0

[matl_nightmap]
stop_n.bmp
0

[sound]
sound\\ambience.cfg
""")

    # Ce .sco utilise un model.cfg séparé (référence en cascade .sco -> cfg -> o3d)
    _write_ansi(os.path.join(root, "Sceneryobjects", "TestAddon", "house.sco"), """
[friendlyname]
Maison de test

[model]
model\\house.cfg

[collision_mesh]
model\\house_coll.o3d
""")

    _write_ansi(os.path.join(root, "Sceneryobjects", "TestAddon", "model", "house.cfg"), """
[LOD]
0.02

[mesh]
house.o3d

[matl]
wall.bmp
0

[matl_bumpmap]
wall_bump.dds
""")

    # lamp.sco référencée par [splineAttachement] : texture règle « texture\ »
    _write_ansi(os.path.join(root, "Sceneryobjects", "TestAddon", "lamp.sco"), """
[friendlyname]
Lampadaire

[mesh]
model\\lamp.o3d

[matl]
lampmetal.bmp
0
""")

    # sign.sco : texture écrite avec un mauvais dossier -> retrouvée ailleurs
    _write_ansi(os.path.join(root, "Sceneryobjects", "TestAddon", "sign.sco"), """
[friendlyname]
Panneau

[mesh]
model\\sign.o3d

[matl]
WrongFolder\\sign_tex.bmp
0
""")

    _write_ansi(os.path.join(root, "Sceneryobjects", "TestAddon", "sound", "ambience.cfg"), """
[sound]
city.wav
1

[loopsound]
vent.wav
44100
test_var
10
1
""")

    # --- Splines -----------------------------------------------------------
    _write_ansi(os.path.join(root, "Splines", "TestRoad", "road.sli"), """
[texture]
texture\\asphalt.dds

[profile]
0
0

[profilepnt]
-3.5
0
0
0

[path]
0
1.75
0
3.5
0
""")

    # --- Textures ----------------------------------------------------------
    def dummy_png_like(path: str) -> None:
        _write_binary(path, b"BM" + b"\x00" * 32)

    dummy_png_like(os.path.join(root, "Sceneryobjects", "TestAddon", "texture", "stop.bmp"))
    dummy_png_like(os.path.join(root, "Sceneryobjects", "TestAddon", "texture", "stop_n.bmp"))
    dummy_png_like(os.path.join(root, "Sceneryobjects", "TestAddon", "texture", "lampmetal.bmp"))
    dummy_png_like(os.path.join(root, "Sceneryobjects", "TestAddon", "texture", "sign_tex.bmp"))
    dummy_png_like(os.path.join(root, "Sceneryobjects", "TestAddon", "sound", "city.wav"))
    dummy_png_like(os.path.join(root, "Sceneryobjects", "TestAddon", "sound", "vent.wav"))
    dummy_png_like(os.path.join(root, "Splines", "TestRoad", "texture", "asphalt.dds"))
    dummy_png_like(os.path.join(root, "Texture", "herbe.bmp"))
    dummy_png_like(os.path.join(root, "Sceneryobjects", "Trees", "tree_wrong_case.SCO"))
    dummy_png_like(os.path.join(root, "Texture", "fond_editeur.bmp"))

    # --- Modèles 3D binaires (.o3d avec noms de textures embarqués) --------
    def fake_o3d(textures: list[str]) -> bytes:
        blob = b"OMSI3D" + bytes(range(64)) + b"\x00" * 16
        for t in textures:
            blob += b"MATL\x00" + t.encode("ascii") + b"\x00" + bytes(range(20))
        return blob + b"\xff" * 8

    _write_binary(os.path.join(root, "Sceneryobjects", "TestAddon", "model", "stop.o3d"),
                  fake_o3d(["stop.bmp", "stop_n.bmp"]))
    _write_binary(os.path.join(root, "Sceneryobjects", "TestAddon", "model", "house.o3d"),
                  fake_o3d(["wall.bmp", "roof.tga"]))
    _write_binary(os.path.join(root, "Sceneryobjects", "TestAddon", "model", "house_coll.o3d"),
                  fake_o3d(["wall.bmp"]))
    _write_binary(os.path.join(root, "Sceneryobjects", "TestAddon", "model", "lamp.o3d"),
                  fake_o3d(["lampmetal.bmp"]))
    _write_binary(os.path.join(root, "Sceneryobjects", "TestAddon", "model", "sign.o3d"),
                  fake_o3d(["sign_tex.bmp"]))
    _write_binary(os.path.join(root, "Sceneryobjects", "TestAddon", "texture", "wall.bmp"),
                  b"BM" + b"\x00" * 16)
    _write_binary(os.path.join(root, "Sceneryobjects", "TestAddon", "texture", "roof.tga"),
                  b"\x00" * 18)
    _write_binary(os.path.join(root, "Sceneryobjects", "TestAddon", "texture", "wall_bump.dds"),
                  b"\x00" * 18)

    # --- Véhicules -----------------------------------------------------------
    _write_ansi(os.path.join(root, "Vehicles", "TestBus", "testbus.bus"), """
[friendlyname]
Bus de test

[model]
model\\bus.cfg

[script]
script\\bus.osc

[sound]
sound\\sound.cfg

[number]
1
""")

    _write_ansi(os.path.join(root, "Vehicles", "TestBus", "model", "bus.cfg"), """
[mesh]
body.o3d

[matl]
bus_livery.bmp
0

[matl_nightmap]
bus_livery_n.bmp
0

[stringvarnamelist]
1
script\\strings.txt
""")

    _write_ansi(os.path.join(root, "Vehicles", "TestBus", "script", "bus.osc"), """
{ script de test }
(L.L.busspeed)
texture\\interior.bmp
""")

    _write_ansi(os.path.join(root, "Vehicles", "TestBus", "script", "strings.txt"), "var1\nvar2\n")

    _write_ansi(os.path.join(root, "Vehicles", "TestBus", "sound", "sound.cfg"), """
[sound]
engine.wav
1

[loopsound]
compressor.wav
44100
engine_n
600
1
""")

    _write_binary(os.path.join(root, "Vehicles", "TestBus", "model", "body.o3d"),
                  fake_o3d(["bus_livery.bmp", "bus_livery_n.bmp"]))
    _write_binary(os.path.join(root, "Vehicles", "TestBus", "texture", "bus_livery.bmp"),
                  b"BM" + b"\x00" * 16)
    _write_binary(os.path.join(root, "Vehicles", "TestBus", "texture", "bus_livery_n.bmp"),
                  b"BM" + b"\x00" * 16)
    _write_binary(os.path.join(root, "Vehicles", "TestBus", "texture", "interior.bmp"),
                  b"BM" + b"\x00" * 16)
    _write_binary(os.path.join(root, "Vehicles", "TestBus", "sound", "engine.wav"),
                  b"RIFF" + b"\x00" * 16)
    _write_binary(os.path.join(root, "Vehicles", "TestBus", "sound", "compressor.wav"),
                  b"RIFF" + b"\x00" * 16)

    # --- Humans --------------------------------------------------------------
    _write_ansi(os.path.join(root, "Humans", "adult", "man.hum"), """
[model]
model\\man.cfg

[seatheight]
0.45
""")
    _write_ansi(os.path.join(root, "Humans", "adult", "model", "man.cfg"), """
[mesh]
man.o3d

[matl]
clothes.bmp
0
""")
    _write_binary(os.path.join(root, "Humans", "adult", "model", "man.o3d"),
                  fake_o3d(["clothes.bmp"]))
    _write_binary(os.path.join(root, "Humans", "adult", "model", "clothes.bmp"),
                  b"BM" + b"\x00" * 16)

    return root


def get_global_cfg() -> str:
    return os.path.join(FIXTURE_ROOT, "Maps", "TestMap", "global.cfg")


if __name__ == "__main__":
    print(make_fixture())
    print(get_global_cfg())
