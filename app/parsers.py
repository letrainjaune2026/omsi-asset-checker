# -*- coding: utf-8 -*-
"""Registre des analyseurs (parsers) de fichiers OMSI 2.

Chaque parser prend un fichier décodé et produit une liste de
``RawReference`` : références brutes vers d'autres fichiers, avec le
mot-clé d'origine. L'analyseur principal (``analyzer.py``) se charge
ensuite de la résolution des chemins et du parcours en cascade.

Parsers implémentés :
- global.cfg      : nom de la map, tuiles [map], textures de sol,
                    image de fond, pack de tickets ;
- tuiles .map     : [object], [spline], [spline_h], [splineAttachement],
                    [splineAttachement_repeater], [attachObj], [typ] (chrono) ;
- .sco / model.cfg / .bus / .ovh : [mesh], [matl*], [model], [script],
                    [sound], [texchanges], [CTCTexture], listes de variables...
- .sli            : [texture] ;
- sound.cfg       : [sound], [loopsound] ;
- .o3d (binaire)  : extraction des noms de textures intégrés au maillage ;
- fichiers divers : collecte générique des chemins (.txt, .osc, .cti...).
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass

from . import omsi_syntax
from .encoding import read_text
from .models import AssetType

# ---------------------------------------------------------------------------
# Référence brute produite par un parser
# ---------------------------------------------------------------------------

@dataclass
class RawReference:
    """Référence vers un fichier, telle qu'écrite dans un fichier source."""
    value: str                # texte brut de la référence
    asset_type: AssetType     # type attendu (peut être corrigé par l'extension réelle)
    keyword: str              # mot-clé d'origine
    base_dir: str             # dossier de base suggéré pour la résolution
    dynamic: bool = False     # True = référence construite à l'exécution (non vérifiable)


# ---------------------------------------------------------------------------
# Table des mots-clés des fichiers de configuration type model.cfg
# (utilisé en ligne dans les .sco, dans model.cfg, .bus, .ovh...)
# ---------------------------------------------------------------------------

# mot-clé -> (index du paramètre contenant le chemin, type d'asset)
CFG_KEYWORDS: dict[str, tuple[int, AssetType]] = {
    # Maillages 3D
    "[mesh]": (0, AssetType.MODELE_3D),
    "[collision_mesh]": (0, AssetType.MODELE_3D),
    "[terrainhole]": (0, AssetType.MODELE_3D),
    # Matériaux / textures
    "[matl]": (0, AssetType.TEXTURE),
    "[matl_change]": (0, AssetType.TEXTURE),
    "[matl_item]": (0, AssetType.TEXTURE),
    "[matl_nightmap]": (0, AssetType.TEXTURE),
    "[matl_lightmap]": (0, AssetType.TEXTURE),
    "[matl_bumpmap]": (0, AssetType.TEXTURE),
    "[matl_envmap]": (0, AssetType.TEXTURE),
    "[matl_envmap_mask]": (0, AssetType.TEXTURE),
    "[matl_transmap]": (0, AssetType.TEXTURE),
    # Modèle externe (model.cfg séparé)
    "[model]": (0, AssetType.CONFIG),
    # Scripts et listes de variables
    "[script]": (0, AssetType.SCRIPT),
    "[constfile]": (0, AssetType.CONFIG),
    "[varnamelist]": (0, AssetType.CONFIG),
    "[stringvarnamelist]": (0, AssetType.CONFIG),
    "[stringvarlist]": (0, AssetType.CONFIG),
    "[scriptshare]": (0, AssetType.CONFIG),
    # Sons (sound.cfg référencé par .bus/.sco)
    "[sound]": (0, AssetType.CONFIG),
    # Permutation de textures (chtex_*.cfg)
    "[texchanges]": (0, AssetType.CONFIG),
    # Textures par script : [CTCTexture] nom fichier_par_défaut
    "[ctctexture]": (1, AssetType.TEXTURE),
    # Polices bitmap : [newfont] nom bitmap alpha hauteur écart
    "[newfont]": (1, AssetType.TEXTURE),
}

# Mots-clés dynamiques : la valeur est une variable de script, pas un fichier
DYNAMIC_KEYWORDS = {"[matl_freetex]"}

# Extensions considérées comme "fichiers de jeu" pour la collecte générique
_GENERIC_EXT_RE = re.compile(
    r"\.(sco|sli|bus|ovh|zug|o3d|bmp|dds|tga|png|jpg|jpeg|wav|ogg|cfg|txt|osc|olu|hum|oft|cti|hof|sii|map|rep|lua)\b",
    re.IGNORECASE,
)


def _clean_ref(value: str | None) -> str:
    """Nettoie une référence brute (guillemets, espaces, séparateurs)."""
    if not value:
        return ""
    v = value.strip().strip('"').strip("'").strip()
    return v


def _ref_from_cfg_blocks(blocks, base_dir: str, source_root: str | None = None):
    """Extrait les références d'un fichier à mots-clés générique.

    :param blocks: blocs parsés (omsi_syntax.parse_blocks).
    :param base_dir: dossier du fichier source.
    :param source_root: racine du pack (dossier du .bus pour les véhicules),
                        utilisée pour préparer les candidats de résolution.
    """
    refs: list[RawReference] = []
    for block in blocks:
        key = block.keyword.lower()
        if key in DYNAMIC_KEYWORDS:
            # [matl_freetex] texture variable : fichier construit au runtime
            value = _clean_ref(block.param(0))
            if value:
                refs.append(RawReference(value, AssetType.TEXTURE, block.keyword,
                                         base_dir, dynamic=True))
            continue
        if key in CFG_KEYWORDS:
            index, atype = CFG_KEYWORDS[key]
            value = _clean_ref(block.param(index))
            if not value:
                continue
            # [sound] et [loopsound] d'un sound.cfg : fichier audio
            # mais [sound] d'un .sco/.bus : sound.cfg -> précisé par l'extension réelle
            refs.append(RawReference(value, atype, block.keyword, base_dir))
            continue
    return refs


def _generic_harvest(text: str, base_dir: str) -> list[RawReference]:
    """Collecte générique : tout jeton du texte ressemblant à un chemin
    de fichier de jeu. Utilisée pour les scripts .osc, .txt, .cti, etc.
    Prudente : ne retient que des jetons avec une extension connue."""
    refs: list[RawReference] = []
    seen: set[str] = set()
    for match in _GENERIC_EXT_RE.finditer(text):
        # Élargit à gauche jusqu'au séparateur de chemin ou délimiteur
        start = match.start()
        left = start
        while left > 0 and (text[left - 1].isalnum() or text[left - 1] in "_.-\\/ ()"):
            left -= 1
        token = text[left:match.end()].strip(" ()\"',")
        token = _clean_ref(token)
        if not token or token.lower() in seen:
            continue
        if len(token) < 5 or len(token) > 200:
            continue
        # Évite les faux positifs : "variable.txt" déclarés seuls sans arborescence
        # sont quand même acceptés (OMSI les résout relativement au fichier).
        seen.add(token.lower())
        atype = AssetType.from_extension(match.group(1))
        refs.append(RawReference(token, atype, "(collecte)", base_dir))
    return refs


# ---------------------------------------------------------------------------
# Parsers par type de fichier
# ---------------------------------------------------------------------------

def parse_global_cfg(path: str, text: str) -> tuple[str, list[RawReference]]:
    """Parse un global.cfg. Retourne (nom_de_map, références).

    Le global.cfg liste les tuiles via [map], les textures de sol via
    [groundtex] (texture + texture de détail), l'image d'édition via
    [backgroundimage] et le pack de tickets via [ticketpack].
    """
    refs: list[RawReference] = []
    map_name = ""
    map_dir = os.path.dirname(path)
    blocks = omsi_syntax.parse_blocks(text)
    for block in blocks:
        key = block.keyword.lower()
        if key in ("[name]", "[friendlyname]") and not map_name and block.params:
            map_name = block.params[0].strip()
        elif key == "[map]":
            # Paramètres : position (x, y) puis nom de fichier de tuile.
            # On retient le paramètre ressemblant à un fichier .map.
            for p in block.params:
                v = _clean_ref(p)
                if v.lower().endswith(".map"):
                    refs.append(RawReference(v, AssetType.CONFIG, "[map]", map_dir))
                    break
            else:
                # Anciens formats : le nom de tuile peut être sans extension
                for p in block.params:
                    v = _clean_ref(p)
                    if v and not v.replace(".", "").replace("-", "").isdigit():
                        refs.append(RawReference(v + ".map", AssetType.CONFIG, "[map]", map_dir))
                        break
        elif key == "[groundtex]":
            # texture, texture de détail, puis 3 nombres
            for i in (0, 1):
                v = _clean_ref(block.param(i))
                if v and omsi_syntax.looks_like_path(v):
                    refs.append(RawReference(v, AssetType.TEXTURE, "[groundtex]", map_dir))
        elif key == "[backgroundimage]":
            v = _clean_ref(block.param(0))
            if v:
                refs.append(RawReference(v, AssetType.TEXTURE, "[backgroundimage]", map_dir))
        elif key == "[ticketpack]":
            v = _clean_ref(block.param(0))
            if v and omsi_syntax.looks_like_path(v):
                refs.append(RawReference(v, AssetType.CONFIG, "[ticketpack]", map_dir))
    return map_name, refs


# Disposition des enregistrements de tuile : index du paramètre contenant
# le chemin, validé par omsi_syntax.looks_like_path avec repli.
TILE_KEYWORDS: dict[str, AssetType] = {
    "[object]": AssetType.OBJET,                        # 0, chemin, id, x, y, z, ...
    "[attachobj]": AssetType.OBJET,                     # 0, chemin, id, parent, ...
    "[spline]": AssetType.SPLINE,                       # 0, chemin, id, prev, next, ...
    "[spline_h]": AssetType.SPLINE,
    "[splineattachement]": AssetType.OBJET,             # 0, chemin, id, index spline, ...
    "[splineattachement_repeater]": AssetType.OBJET,    # 0, tuile maître, 1er obj, chemin, ...
    "[typ]": AssetType.OBJET,                           # chrono : remplace le fichier d'un objet
}


def parse_tile_map(path: str, text: str) -> list[RawReference]:
    """Parse une tuile .map (ou un patch chrono .map)."""
    refs: list[RawReference] = []
    tile_dir = os.path.dirname(path)
    blocks = omsi_syntax.parse_blocks(text)
    for block in blocks:
        atype = TILE_KEYWORDS.get(block.keyword.lower())
        if atype is None:
            continue
        # Recherche du paramètre "chemin" : index documenté d'abord, validé
        # par la forme du paramètre ; repli sur les premiers paramètres.
        candidate_indexes: list[int]
        key = block.keyword.lower()
        if key == "[object]" or key == "[attachobj]" or key == "[spline]" \
                or key == "[spline_h]" or key == "[splineattachement]":
            candidate_indexes = [1, 2, 3]
        elif key == "[splineattachement_repeater]":
            candidate_indexes = [3, 1, 2]
        elif key == "[typ]":
            candidate_indexes = list(range(0, min(5, len(block.params))))
        else:
            candidate_indexes = list(range(0, min(5, len(block.params))))
        chosen = None
        for i in candidate_indexes:
            v = _clean_ref(block.param(i))
            if v and omsi_syntax.looks_like_path(v):
                chosen = v
                break
        if chosen is None:
            # Dernier repli : premier paramètre non numérique non vide
            for p in block.params[:5]:
                v = _clean_ref(p)
                if v and not v.replace(".", "").replace("-", "").isdigit():
                    chosen = v
                    break
        if chosen:
            refs.append(RawReference(chosen, atype, block.keyword, tile_dir))
    return refs


def parse_sco(path: str, text: str) -> list[RawReference]:
    """Parse un .sco : vocabulaire model.cfg en ligne + [model] externe."""
    base_dir = os.path.dirname(path)
    blocks = omsi_syntax.parse_blocks(text)
    return _ref_from_cfg_blocks(blocks, base_dir)


def parse_model_cfg(path: str, text: str) -> list[RawReference]:
    """Parse un model.cfg (maillages, matériaux, scripts, sons)."""
    return parse_sco(path, text)


def parse_sli(path: str, text: str) -> list[RawReference]:
    """Parse un .sli : [texture] nom_fichier (relatif au dossier texture)."""
    refs: list[RawReference] = []
    base_dir = os.path.dirname(path)
    blocks = omsi_syntax.parse_blocks(text)
    for block in blocks:
        if block.keyword.lower() == "[texture]":
            v = _clean_ref(block.param(0))
            if v:
                refs.append(RawReference(v, AssetType.TEXTURE, "[texture]", base_dir))
    return refs


def parse_sound_cfg(path: str, text: str) -> list[RawReference]:
    """Parse un sound.cfg : [sound] fichier volume, [loopsound] fichier freq..."""
    refs: list[RawReference] = []
    base_dir = os.path.dirname(path)
    blocks = omsi_syntax.parse_blocks(text)
    for block in blocks:
        key = block.keyword.lower()
        if key in ("[sound]", "[loopsound]"):
            v = _clean_ref(block.param(0))
            if not v:
                continue
            # Un nombre à la place du fichier = son passé par un trigger
            try:
                float(v)
                continue
            except ValueError:
                pass
            refs.append(RawReference(v, AssetType.SON, block.keyword, base_dir))
    return refs


def parse_bus(path: str, text: str) -> list[RawReference]:
    """Parse un .bus/.ovh : comme un model.cfg, + champs propres aux véhicules."""
    base_dir = os.path.dirname(path)
    blocks = omsi_syntax.parse_blocks(text)
    refs = _ref_from_cfg_blocks(blocks, base_dir)
    return refs


def parse_hum(path: str, text: str) -> list[RawReference]:
    """Parse un .hum : [model] model\\homme.cfg."""
    base_dir = os.path.dirname(path)
    blocks = omsi_syntax.parse_blocks(text)
    refs: list[RawReference] = []
    for block in blocks:
        if block.keyword.lower() == "[model]":
            v = _clean_ref(block.param(0))
            if v:
                refs.append(RawReference(v, AssetType.CONFIG, "[model]", base_dir))
    return refs


def parse_generic_text(path: str, text: str) -> list[RawReference]:
    """Parser de repli pour les fichiers texte sans format dédié
    (scripts .osc, .txt, .cti, parklist, humans.txt, ailists.cfg...)."""
    base_dir = os.path.dirname(path)
    # humans.txt / parklist / ailists : une référence par ligne
    line_refs: list[RawReference] = []
    name = os.path.basename(path).lower()
    if name in ("humans.txt",) or name.startswith("parklist_p") or name == "ailists.cfg":
        for line in text.splitlines():
            v = _clean_ref(line.split("\t")[0])
            if v and omsi_syntax.looks_like_path(v):
                line_refs.append(RawReference(v, AssetType.from_extension(
                    v.rsplit(".", 1)[-1]), "(liste)", base_dir))
        return line_refs
    return _generic_harvest(text, base_dir)


# ---------------------------------------------------------------------------
# Fichiers binaires : .o3d
# ---------------------------------------------------------------------------

_BINARY_STRING_RE = re.compile(rb"[ -~]{4,200}")


def parse_o3d(path: str) -> list[RawReference]:
    """Extrait les noms de textures embarqués dans un .o3d (binaire).

    Le format .o3d stocke les noms de textures des matériaux sous forme de
    chaînes ASCII ; un balayage des chaînes terminées par une extension
    d'image les retrouve sans interpréter tout le format."""
    refs: list[RawReference] = []
    base_dir = os.path.dirname(path)
    try:
        with open(path, "rb") as fh:
            data = fh.read(8 * 1024 * 1024)  # garde-fou : 8 Mo suffisent largement
    except OSError:
        return refs
    exts = (b".bmp", b".tga", b".dds", b".png", b".jpg", b".jpeg")
    seen: set[str] = set()
    for match in _BINARY_STRING_RE.finditer(data):
        token = match.group(0)
        low = token.lower()
        if not any(low.endswith(e) for e in exts):
            continue
        text = token.decode("ascii", errors="ignore").strip()
        if text.lower() in seen:
            continue
        seen.add(text.lower())
        refs.append(RawReference(text, AssetType.TEXTURE, "(o3d)", base_dir))
    return refs


# ---------------------------------------------------------------------------
# Registre : extension -> fonction de parsing
# ---------------------------------------------------------------------------

def parse_file(path: str) -> tuple[str | None, list[RawReference]]:
    """Point d'entrée unique : détecte le format et parse le fichier.

    Retourne (nom_de_map_éventuel, références). Les erreurs de lecture
    sont remontées à l'appelant via l'exception.
    """
    ext = os.path.splitext(path)[1].lower().lstrip(".")
    map_name = None
    if ext == "o3d":
        return None, parse_o3d(path)
    # Fichiers texte UTF-16 (map) ou ANSI
    prefer_utf16 = ext in ("map",) or os.path.basename(path).lower() == "global.cfg"
    try:
        text = read_text(path, prefer_utf16=prefer_utf16)
    except OSError:
        raise
    if os.path.basename(path).lower() == "global.cfg":
        map_name, refs = parse_global_cfg(path, text)
        return map_name, refs
    if ext == "map":
        return None, parse_tile_map(path, text)
    if ext == "sco":
        return None, parse_sco(path, text)
    if ext == "sli":
        return None, parse_sli(path, text)
    if ext in ("bus", "ovh", "zug"):
        return None, parse_bus(path, text)
    if ext == "hum":
        return None, parse_hum(path, text)
    name = os.path.basename(path).lower()
    if name == "model.cfg" or (ext == "cfg" and name.startswith("model")):
        return None, parse_model_cfg(path, text)
    if name == "sound.cfg" or (ext == "cfg" and name.startswith("sound")):
        return None, parse_sound_cfg(path, text)
    # .cfg génériques, .txt, .osc, .cti... : parser à mots-clés puis collecte
    blocks = omsi_syntax.parse_blocks(text)
    refs = _ref_from_cfg_blocks(blocks, os.path.dirname(path))
    refs.extend(parse_generic_text(path, text))
    return None, refs
