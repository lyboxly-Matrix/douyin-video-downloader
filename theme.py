# -*- coding: utf-8 -*-
"""抖音视频下载器 — liquid glass dark neon theme (adapted from Flash Music theme.py)."""

from __future__ import annotations

# Palette (same as Flash Music)
BG = "#0b1220"
BG_DEEP = "#070d18"
BG_RAISED = "#111827"
SURFACE = "#151c2e"
SURFACE_HOVER = "#1c2540"
SURFACE_GLASS = "#161e32"
BORDER = "#243044"
TEXT = "#e8eef8"
TEXT_DIM = "#8b9bb8"
TEXT_FAINT = "#5d6b85"
ACCENT_CYAN = "#06b6d4"
ACCENT_PURPLE = "#8b5cf6"
ACCENT_GLOW = "#22d3ee"
ACCENT_SOFT = "#67e8f9"
DANGER = "#f43f5e"
SUCCESS = "#34d399"

FONT_FAMILY = '"Microsoft YaHei UI", "Segoe UI", "PingFang SC", sans-serif'

# Layout rhythm — every margin/gap in the window comes from here
OUTER_MARGIN = 18
CARD_PAD_H = 16
CARD_PAD_V = 14
CARD_GAP = 12
ROW_GAP = 10
CONTROL_H = 36


def app_stylesheet() -> str:
    return f"""
    QWidget {{
        color: {TEXT};
        font-family: {FONT_FAMILY};
        font-size: 13px;
    }}
    QMainWindow, QDialog, QMessageBox {{
        background-color: {BG_DEEP};
    }}
    QWidget#chromeRoot {{
        background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 {BG}, stop:0.55 {BG_DEEP}, stop:1 #100c22);
        border: 1px solid {BORDER};
        border-radius: 12px;
    }}
    QWidget#chromeRoot[maximized="true"] {{
        border: none;
        border-radius: 0;
    }}
    QWidget#titleBar {{
        background-color: rgba(11, 18, 32, 230);
        border-bottom: 1px solid {BORDER};
        border-top-left-radius: 12px;
        border-top-right-radius: 12px;
    }}
    QLabel#titleBarBrand {{
        background: transparent;
        color: {ACCENT_SOFT};
        font-size: 13px;
        font-weight: 700;
        letter-spacing: 0.3px;
    }}
    QWidget#body, QWidget#cardRow {{
        background: transparent;
    }}
    QFrame#glassCard {{
        background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 #152036, stop:0.5 #121a2c, stop:1 #181030);
        border: 1px solid #33415588;
        border-radius: 18px;
    }}
    QFrame#glassCard QLabel {{
        background: transparent;
        border: none;
    }}
    QLabel#sectionLabel {{
        color: {TEXT};
        font-size: 13px;
        font-weight: 600;
        letter-spacing: 0.2px;
    }}
    QLabel#fieldLabel {{
        color: {TEXT_DIM};
        font-size: 13px;
    }}
    QLabel#muted {{
        color: {TEXT_DIM};
        font-size: 12px;
    }}
    QLabel#hint {{
        color: {TEXT_FAINT};
        font-size: 12px;
    }}
    QLabel#title {{
        color: {TEXT};
        font-size: 16px;
        font-weight: 700;
    }}
    QLabel#status {{
        color: {ACCENT_SOFT};
        font-size: 12px;
    }}
    QLineEdit {{
        background-color: rgba(7, 13, 24, 170);
        border: 1px solid #2a3850;
        border-radius: 12px;
        padding: 0 12px;
        min-height: {CONTROL_H - 2}px;
        max-height: {CONTROL_H - 2}px;
        color: {TEXT};
        selection-background-color: #8b5cf688;
        selection-color: #ffffff;
    }}
    QLineEdit:hover {{
        border-color: #3b4d6b;
    }}
    QLineEdit:focus {{
        border-color: {ACCENT_CYAN};
        background-color: rgba(7, 13, 24, 220);
    }}
    QLineEdit:disabled {{
        color: {TEXT_FAINT};
        background-color: rgba(7, 13, 24, 90);
        border-color: #1e293b;
    }}
    QComboBox {{
        background-color: rgba(22, 30, 50, 200);
        border: 1px solid #2a3850;
        border-radius: 12px;
        padding: 0 34px 0 12px;
        min-height: {CONTROL_H - 2}px;
        max-height: {CONTROL_H - 2}px;
        color: {TEXT};
    }}
    QComboBox:hover {{
        border-color: {ACCENT_CYAN};
    }}
    QComboBox:disabled {{
        color: {TEXT_FAINT};
        background-color: rgba(22, 30, 50, 90);
        border-color: #1e293b;
    }}
    QComboBox::drop-down {{
        border: none;
        width: 30px;
        subcontrol-origin: padding;
        subcontrol-position: center right;
    }}
    QComboBox::down-arrow {{
        image: none;
        width: 0;
        height: 0;
    }}
    QComboBox QAbstractItemView {{
        background-color: {BG_RAISED};
        border: 1px solid {BORDER};
        border-radius: 10px;
        padding: 4px;
        outline: none;
        color: {TEXT};
        selection-background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 #06b6d466, stop:1 #8b5cf666);
        selection-color: #ffffff;
    }}
    QTableWidget {{
        background-color: rgba(7, 13, 24, 150);
        alternate-background-color: rgba(30, 41, 59, 70);
        border: 1px solid #2a385088;
        border-radius: 14px;
        gridline-color: transparent;
        outline: none;
        color: {TEXT};
        selection-background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 #06b6d440, stop:1 #8b5cf640);
        selection-color: #ffffff;
    }}
    QTableWidget::item {{
        padding: 0 10px;
        border: none;
    }}
    QTableWidget::item:hover {{
        background-color: rgba(103, 232, 249, 18);
    }}
    QTableWidget::item:selected {{
        background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 #06b6d440, stop:1 #8b5cf640);
        color: #ffffff;
    }}
    QHeaderView {{
        background: transparent;
        border: none;
    }}
    QHeaderView::section {{
        background-color: transparent;
        color: {TEXT_DIM};
        border: none;
        border-bottom: 1px solid #2a3850;
        padding: 0 10px;
        height: 32px;
        font-size: 12px;
        font-weight: 600;
    }}
    QTableCornerButton::section {{
        background: transparent;
        border: none;
    }}
    QPushButton {{
        background-color: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 #1c2538, stop:1 #141b2b);
        color: {TEXT};
        border: 1px solid #334155aa;
        border-radius: 15px;
        padding: 6px 18px;
        min-width: 64px;
    }}
    QPushButton:hover {{
        border-color: {ACCENT_CYAN};
        color: {ACCENT_SOFT};
    }}
    QPushButton:pressed {{
        background-color: {BG_DEEP};
    }}
    QPushButton:default {{
        background-color: qlineargradient(x1:0, y1:0, x2:1, y2:1,
            stop:0 {ACCENT_CYAN}, stop:0.45 #3b82f6, stop:1 {ACCENT_PURPLE});
        border: 1px solid #67e8f966;
        color: #ffffff;
        font-weight: 600;
    }}
    QDialog QLabel, QMessageBox QLabel {{
        background: transparent;
        color: {TEXT};
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 4px 2px;
    }}
    QScrollBar::handle:vertical {{
        background: qlineargradient(x1:0, y1:0, x2:0, y2:1,
            stop:0 #334155, stop:1 #4c1d95);
        border-radius: 3px;
        min-height: 28px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {ACCENT_PURPLE};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    QScrollBar:horizontal {{
        background: transparent;
        height: 8px;
        margin: 2px 4px;
    }}
    QScrollBar::handle:horizontal {{
        background: #334155;
        border-radius: 3px;
        min-width: 28px;
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
        width: 0;
    }}
    QScrollBar::add-page, QScrollBar::sub-page {{
        background: transparent;
    }}
    QMenu {{
        background-color: #0f172aee;
        border: 1px solid {BORDER};
        border-radius: 10px;
        color: {TEXT};
        padding: 6px;
    }}
    QMenu::item {{
        padding: 7px 18px;
        border-radius: 7px;
    }}
    QMenu::item:selected {{
        background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
            stop:0 {ACCENT_CYAN}, stop:1 {ACCENT_PURPLE});
        color: #ffffff;
    }}
    QToolTip {{
        background-color: #0f172a;
        color: {TEXT};
        border: 1px solid {ACCENT_CYAN};
        border-radius: 8px;
        padding: 6px 10px;
    }}
    """
