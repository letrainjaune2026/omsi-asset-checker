# -*- coding: utf-8 -*-
"""Thème sombre d'OMSI Asset Checker (feuille de style Qt).

Palette sobre inspirée des logiciels professionnels :
fond anthracite, accents bleu-cyan, textes gris clair.
"""
from __future__ import annotations

DARK_QSS = """
* {
    font-family: "Segoe UI", "Noto Sans", Arial, sans-serif;
    font-size: 13px;
    color: #d8dee9;
    selection-background-color: #3daee9;
    selection-color: #ffffff;
}
QMainWindow, QDialog { background-color: #1b1e25; }
QWidget#sidebar {
    background-color: #14161c;
    border-right: 1px solid #262a33;
}
QLabel#appTitle {
    font-size: 16px; font-weight: 600; color: #ffffff;
    padding: 18px 14px 4px 14px;
}
QLabel#appSubtitle { color: #6b7484; font-size: 11px; padding: 0 14px 12px 14px; }
QPushButton#navButton {
    text-align: left; padding: 10px 16px; border: none;
    border-radius: 6px; margin: 2px 8px; background: transparent;
    color: #9aa3b2;
}
QPushButton#navButton:hover { background-color: #1f232d; color: #ffffff; }
QPushButton#navButton:checked { background-color: #2b3242; color: #4fc3f7; }
QWidget#page { background-color: #1b1e25; }
QLabel#pageTitle { font-size: 18px; font-weight: 600; color: #ffffff; }
QLabel#h2 { font-size: 14px; font-weight: 600; color: #cfd6e4; }

QFrame#dropZone {
    border: 2px dashed #3a4152; border-radius: 10px;
    background-color: #20242e;
}
QFrame#dropZoneDrag {
    border: 2px dashed #4fc3f7; border-radius: 10px;
    background-color: #233043;
}
QLabel#dropTitle { font-size: 16px; font-weight: 600; color: #cfd6e4; }
QLabel#dropHint  { color: #6b7484; }

QPushButton {
    background-color: #2b3242; color: #d8dee9;
    border: 1px solid #39415222; border-radius: 6px; padding: 8px 16px;
}
QPushButton:hover { background-color: #343d52; }
QPushButton:pressed { background-color: #273043; }
QPushButton:disabled { color: #5c6474; background-color: #232733; }
QPushButton#primary {
    background-color: #1d7ed6; color: white; font-weight: 600;
    border: none; padding: 10px 22px;
}
QPushButton#primary:hover { background-color: #2a8fe8; }
QPushButton#primary:disabled { background-color: #274b6e; color: #7d95ad; }

QProgressBar {
    background-color: #232733; border: none; border-radius: 6px;
    height: 14px; text-align: center; color: #d8dee9; font-size: 11px;
}
QProgressBar::chunk { background-color: #1d7ed6; border-radius: 6px; }

QLabel#counterValue { font-size: 26px; font-weight: 700; }
QLabel#counterFound { color: #2ecc71; }
QLabel#counterMissing { color: #e74c3c; }
QLabel#counterTotal { color: #4fc3f7; }
QLabel#counterOther { color: #f39c12; }
QLabel#counterLabel { color: #8a93a5; font-size: 11px; }
QLabel#mapName { font-size: 15px; font-weight: 600; color: #ffffff; }

QLineEdit, QComboBox, QSpinBox {
    background-color: #232733; border: 1px solid #333a4a;
    border-radius: 6px; padding: 6px 10px;
}
QLineEdit:focus, QComboBox:focus { border-color: #1d7ed6; }
QComboBox::drop-down { border: none; width: 22px; }
QComboBox QAbstractItemView {
    background-color: #232733; border: 1px solid #333a4a;
    selection-background-color: #2b3242;
}

QTableWidget {
    background-color: #1e222b; alternate-background-color: #212631;
    gridline-color: #2a2f3b; border: 1px solid #2a2f3b; border-radius: 6px;
}
QHeaderView::section {
    background-color: #262b36; color: #aab3c5; font-weight: 600;
    border: none; padding: 8px 6px; border-right: 1px solid #2a2f3b;
}
QTableWidget::item { padding: 4px 6px; }
QTableWidget::item:selected { background-color: #2b3242; }

QScrollBar:vertical { background: #1b1e25; width: 11px; margin: 0; }
QScrollBar::handle:vertical { background: #333a4a; border-radius: 5px; min-height: 30px; }
QScrollBar::handle:vertical:hover { background: #414b61; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal { background: #1b1e25; height: 11px; margin: 0; }
QScrollBar::handle:horizontal { background: #333a4a; border-radius: 5px; min-width: 30px; }
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

QMenu { background-color: #232733; border: 1px solid #333a4a; }
QMenu::item:selected { background-color: #2b3242; }
QToolTip { background-color: #232733; color: #d8dee9; border: 1px solid #333a4a; }

QCheckBox { spacing: 8px; }
QCheckBox::indicator {
    width: 16px; height: 16px; border-radius: 4px;
    border: 1px solid #39415a; background: #232733;
}
QCheckBox::indicator:checked { background: #1d7ed6; border-color: #1d7ed6; }
"""
