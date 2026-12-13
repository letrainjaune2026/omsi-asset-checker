# -*- coding: utf-8 -*-
"""Configuration pytest : construction unique du jeu d'essai OMSI 2."""
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from make_fixture import FIXTURE_ROOT, get_global_cfg, make_fixture  # noqa: E402


@pytest.fixture(scope="session")
def omsi_root() -> str:
    """Racine du faux OMSI 2 (construite une seule fois par session)."""
    return make_fixture()


@pytest.fixture(scope="session")
def global_cfg() -> str:
    return get_global_cfg()


@pytest.fixture(scope="session")
def analysis_result(omsi_root, global_cfg):
    """Analyse complète du jeu d'essai (une seule fois par session)."""
    from app.analyzer import Analyzer
    return Analyzer(global_cfg, omsi_root=omsi_root).run()
