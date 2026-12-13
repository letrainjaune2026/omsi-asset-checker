# -*- mode: python ; coding: utf-8 -*-
# Fichier de spécification PyInstaller pour OMSI Asset Checker.
#
# Compilation :
#   pyinstaller --clean --noconfirm OMSI_Asset_Checker.spec
#
# Résultat : dossier dist/OMSI-Asset-Checker/ contenant OMSI-Asset-Checker.exe
# (mode « onedir » : démarrage rapide, compatible Windows 10 et 11, aucun
# Python à installer sur la machine cible).

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[
        # PySide6 est détecté automatiquement ; openpyxl a parfois besoin
        # d'être déclaré explicitement selon les versions de PyInstaller.
        'openpyxl',
        'app.analyzer',
        'app.parsers',
        'app.resolver',
        'app.exports',
        'app.storage',
        'gui.main_window',
        'gui.workers',
        'gui.theme',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['tkinter', 'matplotlib', 'numpy'],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='OMSI-Asset-Checker',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,          # application graphique : pas de console
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='OMSI-Asset-Checker',
)
