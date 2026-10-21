# -*- coding: utf-8 -*-
"""抖音视频下载器 — Windows 11 Fluent palette, stylesheet and small colour glyphs.

Values follow the WinUI 3 / Windows 11 design tokens (TextFillColor*, ControlFillColor*,
CardBackgroundFillColorDefault, LayerFillColorDefault, ...). The classic theme lives in theme.py.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPalette

FONT_FAMILY = '"Segoe UI Variable Text", "Segoe UI", "Microsoft YaHei UI", "PingFang SC", sans-serif'
FONT_FAMILIES = ["Segoe UI Variable Text", "Segoe UI", "Microsoft YaHei UI"]

STYLES = [("classic", "液态玻璃（经典）"), ("fluent", "Fluent")]
MATERIALS = [("mica", "Mica"), ("acrylic", "Acrylic"), ("acrylic_thin", "Acrylic Thin"), ("none", "无")]
THEMES = [("system", "跟随系统"), ("light", "浅色"), ("dark", "深色")]


@dataclass
class Palette:
    dark: bool
    accent: str
    accent_hover: str
    accent_press: str
    on_accent: str
    text: str
    text2: str
    text3: str
    text_disabled: str
    solid_top: str          # painted background when no system backdrop
    solid_bottom: str
    tint: str               # overlay painted over Acrylic (rgb)
    layer: str              # content area (NavigationView content) fill
    layer_border: str
    card: str
    card_hover: str
    card_border: str
    ctrl: str
    ctrl_hover: str
    ctrl_press: str
    ctrl_disabled: str
    ctrl_border: str
    ctrl_border_bottom: str
    edit_focus: str
    edit_bottom: str
    subtle_hover: str
    subtle_press: str
    popup: str
    popup_border: str
    track: str
    divider: str
    caption_hover: str
    caption_press: str
    row_alt: str = "transparent"
    row_selected: str = "rgba(0,0,0,16)"


def _shift(hex_color: str, alpha: float) -> str:
    c = QColor(hex_color)
    return f"rgba({c.red()},{c.green()},{c.blue()},{int(alpha * 255)})"


DEFAULT_TRANSPARENCY = 50
DEFAULT_FROST = 30


def transparency_scale(t: int) -> float:
    """Multiplier for the acrylic tint alpha: 0 -> nearly opaque, 50 -> default, 100 -> almost clear."""
    t = max(0, min(100, int(t)))
    return 1 + (50 - t) / 50 * 1.8 if t <= 50 else 1 - (t - 50) / 50 * 0.89


def frost_tint_scale(f: int) -> float:
    """Below the default the glass gets clearer (less tint); above it the veil/grain take over."""
    f = max(0, min(100, int(f)))
    return 1 - (DEFAULT_FROST - f) / DEFAULT_FROST * 0.5 if f < DEFAULT_FROST else 1.0


def card_scale(t: int) -> float:
    t = max(0, min(100, int(t)))
    return 1 + (50 - t) / 50 * 0.6 if t <= 50 else 1 - (t - 50) / 50 * 0.42


def _alpha(css: str, scale: float = 1.0, add: float = 0.0, lo: int = 0, hi: int = 255) -> str:
    c = qcolor(css)
    a = int(max(lo, min(hi, c.alpha() * scale + add)))
    return f"rgba({c.red()},{c.green()},{c.blue()},{a})"


def make_palette(dark: bool, accent_light: str = "#0067C0", accent_dark: str = "#4CC2FF", glass: bool = False,
                 transparency: int = DEFAULT_TRANSPARENCY, frost: int = DEFAULT_FROST) -> Palette:
    """glass=True: tints for a strong Acrylic blur behind the window - every layer stays see-through
    (cards ~58 % white / ~45 % #2B2B2B at the defaults). transparency / frost (0-100) scale the card
    and control opacity together with the window tint, clamped so text stays readable."""
    p = _base_palette(dark, accent_light, accent_dark)
    if not glass:
        return p
    p = _glass_palette(p, dark)
    k = card_scale(transparency)
    fr = (int(frost) - DEFAULT_FROST) * (0.35 if not dark else 0.3)  # frostier cards above the default
    lo_card, hi_card = (70, 240) if not dark else (60, 225)
    return replace(p,
                   card=_alpha(p.card, k, fr, lo_card, hi_card),
                   card_hover=_alpha(p.card_hover, k, fr, lo_card, hi_card),
                   ctrl=_alpha(p.ctrl, 0.5 + 0.5 * k, fr * 0.5, 120 if not dark else 14, 250 if not dark else 60),
                   ctrl_hover=_alpha(p.ctrl_hover, 0.5 + 0.5 * k, fr * 0.5, 110 if not dark else 18, 245 if not dark else 70),
                   row_alt=_alpha(p.row_alt, k, 0, 0, 120))


def _glass_palette(p: Palette, dark: bool) -> Palette:
    if dark:
        return replace(p, layer="rgba(255,255,255,6)", layer_border="rgba(255,255,255,14)",
                       card="rgba(43,43,43,115)", card_hover="rgba(50,50,50,130)", card_border="rgba(255,255,255,20)",
                       ctrl="rgba(255,255,255,20)", ctrl_hover="rgba(255,255,255,28)", ctrl_press="rgba(255,255,255,12)",
                       ctrl_disabled="rgba(255,255,255,12)", edit_focus="rgba(28,28,28,200)", text2="rgba(255,255,255,210)",
                       text3="rgba(255,255,255,150)", divider="rgba(255,255,255,24)",
                       row_alt="rgba(255,255,255,8)", row_selected="rgba(76,194,255,40)", subtle_hover="rgba(255,255,255,18)")
    return replace(p, layer="rgba(255,255,255,40)", layer_border="rgba(255,255,255,90)",
                   card="rgba(255,255,255,148)", card_hover="rgba(255,255,255,165)", card_border="rgba(255,255,255,150)",
                   ctrl="rgba(255,255,255,205)", ctrl_hover="rgba(255,255,255,180)", ctrl_press="rgba(255,255,255,150)",
                   ctrl_disabled="rgba(255,255,255,120)", ctrl_border="rgba(0,0,0,18)", ctrl_border_bottom="rgba(0,0,0,45)",
                   text2="rgba(0,0,0,170)", text3="rgba(0,0,0,135)", divider="rgba(0,0,0,20)",
                   row_alt="rgba(255,255,255,70)", row_selected="rgba(0,103,192,28)", subtle_hover="rgba(0,0,0,12)")


def _base_palette(dark: bool, accent_light: str, accent_dark: str) -> Palette:
    if dark:
        a = accent_dark
        return Palette(
            dark=True, accent=a, accent_hover="#47B1E8", accent_press="#42A1D2", on_accent="#000000",
            text="#FFFFFF", text2="rgba(255,255,255,200)", text3="rgba(255,255,255,139)", text_disabled="rgba(255,255,255,93)",
            solid_top="#202020", solid_bottom="#1C1C1C", tint="32,32,32",
            layer="rgba(58,58,58,77)", layer_border="rgba(0,0,0,40)",
            card="rgba(255,255,255,13)", card_hover="rgba(255,255,255,21)", card_border="rgba(0,0,0,48)",
            ctrl="rgba(255,255,255,15)", ctrl_hover="rgba(255,255,255,21)", ctrl_press="rgba(255,255,255,8)",
            ctrl_disabled="rgba(255,255,255,11)", ctrl_border="rgba(255,255,255,18)", ctrl_border_bottom="rgba(255,255,255,12)",
            edit_focus="rgba(30,30,30,179)", edit_bottom="rgba(255,255,255,139)",
            subtle_hover="rgba(255,255,255,15)", subtle_press="rgba(255,255,255,10)",
            popup="#2C2C2C", popup_border="rgba(0,0,0,90)", track="rgba(255,255,255,46)", divider="rgba(255,255,255,21)",
            caption_hover="rgba(255,255,255,15)", caption_press="rgba(255,255,255,10)",
            row_alt="rgba(255,255,255,6)", row_selected="rgba(255,255,255,22)",
        )
    a = accent_light
    return Palette(
        dark=False, accent=a, accent_hover="#1975C5", accent_press="#3183CA", on_accent="#FFFFFF",
        text="rgba(0,0,0,228)", text2="rgba(0,0,0,155)", text3="rgba(0,0,0,114)", text_disabled="rgba(0,0,0,92)",
        solid_top="#F3F3F3", solid_bottom="#EDF1F6", tint="243,243,243",
        layer="rgba(255,255,255,128)", layer_border="rgba(0,0,0,15)",
        card="rgba(255,255,255,179)", card_hover="rgba(249,249,249,128)", card_border="rgba(0,0,0,15)",
        ctrl="rgba(255,255,255,179)", ctrl_hover="rgba(249,249,249,128)", ctrl_press="rgba(249,249,249,77)",
        ctrl_disabled="rgba(249,249,249,77)", ctrl_border="rgba(0,0,0,15)", ctrl_border_bottom="rgba(0,0,0,41)",
        edit_focus="#FFFFFF", edit_bottom="rgba(0,0,0,114)",
        subtle_hover="rgba(0,0,0,10)", subtle_press="rgba(0,0,0,6)",
        popup="#F9F9F9", popup_border="rgba(0,0,0,30)", track="rgba(0,0,0,30)", divider="rgba(0,0,0,15)",
        caption_hover="rgba(0,0,0,10)", caption_press="rgba(0,0,0,6)",
        row_alt="rgba(0,0,0,7)", row_selected="rgba(0,0,0,16)",
    )


CURRENT: Palette = make_palette(False)


def qcolor(css: str) -> QColor:
    css = css.strip()
    if css.startswith("rgba("):
        r, g, b, a = (int(float(x)) for x in css[5:-1].split(","))
        return QColor(r, g, b, a)
    return QColor(css)


def qpalette(p: Palette, base: QPalette) -> QPalette:
    pal = QPalette(base)
    text = qcolor(p.text)
    for role, col in ((QPalette.ColorRole.WindowText, text), (QPalette.ColorRole.Text, text), (QPalette.ColorRole.ButtonText, text),
                      (QPalette.ColorRole.Window, QColor(p.solid_top)), (QPalette.ColorRole.Base, QColor(p.popup)),
                      (QPalette.ColorRole.Button, QColor(p.popup)), (QPalette.ColorRole.Highlight, QColor(p.accent)),
                      (QPalette.ColorRole.HighlightedText, QColor(p.on_accent)), (QPalette.ColorRole.PlaceholderText, qcolor(p.text3)),
                      (QPalette.ColorRole.ToolTipBase, QColor(p.popup)), (QPalette.ColorRole.ToolTipText, text),
                      (QPalette.ColorRole.Link, QColor(p.accent))):
        pal.setColor(role, col)
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, qcolor(p.text_disabled))
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.WindowText, qcolor(p.text_disabled))
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, qcolor(p.text_disabled))
    return pal


def stylesheet(p: Palette) -> str:
    sel_text = p.on_accent
    return f"""
    QWidget {{
        color: {p.text};
        font-family: {FONT_FAMILY};
        font-size: 14px;
    }}
    QMainWindow, QWidget#fluentRoot, QWidget#titleRow, QWidget#navPane, QStackedWidget, QScrollArea, QWidget#scrollViewport, QWidget#page {{
        background: transparent;
        border: none;
    }}
    QDialog, QMessageBox {{
        background-color: {p.solid_top};
    }}
    QDialog#fluentDialog {{ background: transparent; }}
    QFrame#fluentContent {{
        background-color: {p.layer};
        border: 1px solid {p.layer_border};
        border-right: none;
        border-bottom: none;
        border-top-left-radius: 8px;
    }}
    QFrame#fluentContent[maximized="true"] {{
        border-top-left-radius: 8px;
    }}
    QFrame#fluentCard {{
        background-color: {p.card};
        border: 1px solid {p.card_border};
        border-radius: 8px;
    }}
    QFrame#fluentCard QLabel, QWidget#titleRow QLabel {{
        background: transparent;
        border: none;
    }}
    QLabel#appTitle {{ font-size: 12px; color: {p.text}; }}
    QLabel#cardTitle {{ font-size: 14px; color: {p.text}; }}
    QLabel#cardSubtitle {{ font-size: 12px; color: {p.text2}; }}
    QLabel#videoTitle {{ font-size: 14px; font-weight: 600; color: {p.text}; }}
    QLabel#fieldLabel {{ font-size: 14px; color: {p.text}; }}
    QLabel#hint {{ font-size: 12px; color: {p.text3}; }}
    QLabel#status {{ font-size: 12px; color: {p.text2}; }}
    QLabel#pageTitle {{ font-size: 20px; font-weight: 600; color: {p.text}; }}
    QLabel#sectionTitle {{ font-size: 14px; font-weight: 600; color: {p.text}; }}

    QLineEdit {{
        background-color: {p.ctrl};
        border: 1px solid {p.ctrl_border};
        border-bottom: 1px solid {p.edit_bottom};
        border-radius: 4px;
        padding: 0 10px;
        min-height: 32px;
        max-height: 32px;
        color: {p.text};
        selection-background-color: {p.accent};
        selection-color: {sel_text};
    }}
    QLineEdit:hover {{ background-color: {p.ctrl_hover}; }}
    QLineEdit:focus {{
        background-color: {p.edit_focus};
        border-bottom: 2px solid {p.accent};
    }}
    QLineEdit:disabled {{
        background-color: {p.ctrl_disabled};
        color: {p.text_disabled};
        border-bottom: 1px solid {p.ctrl_border};
    }}

    QPushButton {{
        background-color: {p.ctrl};
        border: 1px solid {p.ctrl_border};
        border-bottom: 1px solid {p.ctrl_border_bottom};
        border-radius: 4px;
        padding: 0 14px;
        min-height: 32px;
        max-height: 32px;
        min-width: 56px;
        color: {p.text};
    }}
    QPushButton:hover {{ background-color: {p.ctrl_hover}; }}
    QPushButton:pressed {{ background-color: {p.ctrl_press}; color: {p.text2}; border-bottom: 1px solid {p.ctrl_border}; }}
    QPushButton:disabled {{ background-color: {p.ctrl_disabled}; color: {p.text_disabled}; border-bottom: 1px solid {p.ctrl_border}; }}
    QPushButton#accent {{
        background-color: {p.accent};
        color: {p.on_accent};
        border: 1px solid {p.accent};
        border-bottom: 1px solid {"rgba(0,0,0,102)" if not p.dark else "rgba(0,0,0,36)"};
    }}
    QPushButton#accent:hover {{ background-color: {p.accent_hover}; border-color: {p.accent_hover}; }}
    QPushButton#accent:pressed {{ background-color: {p.accent_press}; border-color: {p.accent_press}; color: {p.on_accent}; }}
    QPushButton#accent:disabled {{
        background-color: {p.ctrl_disabled};
        border: 1px solid {p.ctrl_border};
        color: {p.text_disabled};
    }}

    QComboBox {{
        background-color: {p.ctrl};
        border: 1px solid {p.ctrl_border};
        border-bottom: 1px solid {p.ctrl_border_bottom};
        border-radius: 4px;
        padding: 0 32px 0 11px;
        min-height: 32px;
        max-height: 32px;
        color: {p.text};
    }}
    QComboBox:hover {{ background-color: {p.ctrl_hover}; }}
    QComboBox:on {{ background-color: {p.ctrl_press}; }}
    QComboBox:disabled {{ background-color: {p.ctrl_disabled}; color: {p.text_disabled}; }}
    QComboBox::drop-down {{ border: none; width: 30px; subcontrol-origin: padding; subcontrol-position: center right; }}
    QComboBox::down-arrow {{ image: none; width: 0; height: 0; }}
    QFrame#comboPopup {{ background-color: {p.popup}; border: none; }}
    QComboBox QAbstractItemView {{
        background-color: {p.popup};
        border: none;
        border-radius: 0px;
        padding: 4px;
        outline: none;
        color: {p.text};
    }}
    QComboBox QAbstractItemView::item {{
        min-height: 34px;
        padding: 0 14px;
        border-radius: 4px;
        color: {p.text};
    }}
    QComboBox QAbstractItemView::item:hover {{ background-color: {p.subtle_hover}; }}
    QComboBox QAbstractItemView::item:selected {{ background-color: {p.subtle_hover}; color: {p.text}; }}

    QTableWidget {{
        background: transparent;
        alternate-background-color: {p.row_alt};
        border: none;
        gridline-color: transparent;
        outline: none;
        color: {p.text};
        selection-background-color: {p.subtle_hover};
        selection-color: {p.text};
    }}
    QTableWidget::item {{
        padding: 0 12px;
        border: none;
    }}
    QTableWidget::item:hover {{ background-color: {p.subtle_hover}; }}
    QTableWidget::item:selected {{ background-color: {p.row_selected}; color: {p.text}; }}
    QTableWidget::item:selected:hover {{ background-color: {p.row_selected}; }}
    QHeaderView {{ background: transparent; border: none; }}
    QHeaderView::section {{
        background-color: transparent;
        color: {p.text2};
        border: none;
        border-bottom: 1px solid {p.divider};
        padding: 0 12px;
        font-size: 12px;
    }}
    QTableCornerButton::section {{ background: transparent; border: none; }}

    QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px 1px 2px 0; }}
    QScrollBar::handle:vertical {{ background: {p.text3}; border-radius: 1px; min-height: 28px; margin: 0 3px 0 3px; }}
    QScrollBar::handle:vertical:hover, QScrollBar::handle:vertical:pressed {{ background: {p.text2}; border-radius: 3px; margin: 0 1px; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; width: 0; }}
    QScrollBar:horizontal {{ background: transparent; height: 8px; margin: 0 2px 1px 2px; }}
    QScrollBar::handle:horizontal {{ background: {p.text3}; border-radius: 1px; min-width: 28px; margin: 3px 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

    QSlider {{ background: transparent; min-height: 26px; }}
    QSlider::groove:horizontal {{ height: 4px; border-radius: 2px; background: {p.track}; }}
    QSlider::sub-page:horizontal {{ height: 4px; border-radius: 2px; background: {p.accent}; }}
    QSlider::add-page:horizontal {{ height: 4px; border-radius: 2px; background: {p.track}; }}
    QSlider::handle:horizontal {{
        width: 18px; height: 18px; margin: -8px 0; border-radius: 10px;
        background: {"#FFFFFF" if not p.dark else "#454545"};
        border: 1px solid {"rgba(0,0,0,38)" if not p.dark else "rgba(255,255,255,30)"};
    }}
    QSlider::handle:horizontal:hover {{ border: 1px solid {p.accent}; }}
    QSlider::sub-page:horizontal:disabled, QSlider::handle:horizontal:disabled {{ background: {p.ctrl_disabled}; }}
    QLabel#sliderValue {{ font-size: 13px; color: {p.text2}; min-width: 40px; }}
    QMenu {{
        background-color: {p.popup};
        border: 1px solid {p.popup_border};
        border-radius: 8px;
        padding: 4px;
        color: {p.text};
    }}
    QMenu::item {{ padding: 6px 16px; border-radius: 4px; }}
    QMenu::item:selected {{ background-color: {p.subtle_hover}; }}
    /* ---- floating main window (no cards, no lines) ---- */
    QWidget#fluentRoot QLabel, QFrame#floatSection QLabel#sectionTitle, QFrame#floatSection QLabel#videoTitle {{ background: transparent; background-color: transparent; border: none; }}
    QFrame#floatSection {{ background: transparent; border: none; }}
    QFrame#floatSection QLabel#videoName {{ font-size: 14px; font-weight: 400; color: {p.text}; }}
    QFrame#floatSection QLabel {{ background: transparent; border: none; }}
    QFrame#floatSection QLabel#sectionTitle {{ font-size: 17px; font-weight: 700; color: {p.text}; }}
    QFrame#floatSection QLabel#videoTitle {{ font-size: 16px; font-weight: 700; color: {p.text}; }}
    QLineEdit#floatField, QLineEdit#floatField:hover, QLineEdit#floatField:focus, QLineEdit#floatField:disabled {{
        background: transparent;
        border: none;
        border-radius: 0;
        padding: 0 4px;
        min-height: 52px;
        max-height: 52px;
    }}
    QComboBox#floatCombo, QComboBox#floatCombo:hover, QComboBox#floatCombo:on, QComboBox#floatCombo:disabled {{
        background: transparent;
        border: none;
        padding: 0 40px 4px 22px;
        min-height: 52px;
        max-height: 52px;
    }}
    QTableWidget#floatTable {{ alternate-background-color: transparent; }}
    QTableWidget#floatTable::item {{ border: none; }}
    QTableWidget#floatTable::item:hover {{ background-color: {"rgba(255,255,255,10)" if p.dark else "rgba(0,0,0,8)"}; }}
    QTableWidget#floatTable::item:selected, QTableWidget#floatTable::item:selected:hover {{
        background-color: {"rgba(255,255,255,16)" if p.dark else "rgba(0,0,0,12)"};
    }}
    QTableWidget#floatTable QHeaderView::section {{ border: none; border-bottom: none; color: {p.text3}; }}
    QToolTip {{
        background-color: {p.popup};
        color: {p.text};
        border: 1px solid {p.popup_border};
        border-radius: 4px;
        padding: 4px 8px;
        font-size: 12px;
    }}
    """


# --------------------------------------------------------------------------
# colourful glyphs (Fluent "colour" icon flavour), drawn in a 20x20 box
# --------------------------------------------------------------------------

def _grad(r: QRectF, c1: str, c2: str) -> QLinearGradient:
    g = QLinearGradient(r.topLeft(), r.bottomRight())
    g.setColorAt(0.0, QColor(c1))
    g.setColorAt(1.0, QColor(c2))
    return g


def paint_glyph(p: QPainter, name: str, center: QPointF, size: float = 20.0) -> None:
    from glass_button import draw_icon
    pal = CURRENT
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    s = size / 20.0
    p.translate(center.x() - size / 2, center.y() - size / 2)
    p.scale(s, s)
    p.setPen(Qt.PenStyle.NoPen)
    if name == "download":       # blue tile + white arrow
        r = QRectF(2, 2, 16, 16)
        p.setBrush(_grad(r, "#29C3FF", "#0F6CBD")); p.drawRoundedRect(r, 4, 4)
        draw_icon(p, "download", QPointF(10, 10.3), 12.5, QColor("#FFFFFF"), weight=2.2)
    elif name == "history":      # orange clock
        r = QRectF(2, 2, 16, 16)
        p.setBrush(_grad(r, "#FFB547", "#F7630C")); p.drawEllipse(r)
        pen = QPen(QColor("#FFFFFF"), 1.6); pen.setCapStyle(Qt.PenCapStyle.RoundCap); pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen); path = QPainterPath(QPointF(10, 5.6)); path.lineTo(10, 10.4); path.lineTo(13.2, 12.2); p.drawPath(path)
    elif name == "settings":     # outline gear in text colour (like the reference)
        draw_icon(p, "gear", QPointF(10, 10), 18.0, qcolor(pal.text2), weight=1.3)
    elif name == "style":        # two overlapping tiles (blue + pink)
        p.setBrush(_grad(QRectF(2, 4, 11, 11), "#3AA0FF", "#5B5FC7")); p.drawRoundedRect(QRectF(2, 5, 10.5, 10.5), 2.6, 2.6)
        p.setBrush(_grad(QRectF(7, 3, 11, 11), "#FF6FA8", "#E3008C")); path = QPainterPath()
        path.moveTo(7.5, 6.0); path.lineTo(17.5, 10.0); path.lineTo(7.5, 14.0); path.closeSubpath(); p.drawPath(path)
    elif name == "material":     # purple glass cube
        p.setBrush(_grad(QRectF(3, 3, 14, 14), "#C69CFF", "#8A4BE8")); p.drawRoundedRect(QRectF(3, 5, 12, 12), 2.5, 2.5)
        p.setBrush(QColor(255, 255, 255, 120)); p.drawRoundedRect(QRectF(6, 2.5, 11.5, 11.5), 2.5, 2.5)
    elif name == "theme":        # half sun / half moon
        r = QRectF(3, 3, 14, 14)
        p.setBrush(_grad(r, "#FFD75E", "#F7A21B")); p.drawEllipse(r)
        p.setBrush(QColor("#3B3F6B")); path = QPainterPath(); path.moveTo(10, 3); path.arcTo(r, 90, -180); path.closeSubpath(); p.drawPath(path)
    elif name == "cache":        # Windows-yellow folder
        p.setBrush(QColor("#E8A82E")); p.drawRoundedRect(QRectF(2, 4, 8, 4), 1.5, 1.5)
        p.setBrush(_grad(QRectF(2, 6, 16, 11), "#FFD764", "#F5B83D")); p.drawRoundedRect(QRectF(2, 6, 16, 11), 2, 2)
    elif name == "transparency":  # checkerboard fading into a solid tile
        for i in range(4):
            for j in range(4):
                if (i + j) % 2 == 0:
                    p.setBrush(QColor(140, 150, 170, 200)); p.drawRect(QRectF(3 + i * 3.5, 3 + j * 3.5, 3.5, 3.5))
        p.setBrush(_grad(QRectF(3, 3, 14, 14), "#7FD0FF", "#0067C0")); p.setOpacity(0.75)
        path = QPainterPath(); path.moveTo(17, 3); path.lineTo(17, 17); path.lineTo(3, 17); path.closeSubpath(); p.drawPath(path)
        p.setOpacity(1.0)
    elif name == "frost":        # frosted disc with sparkle dots
        r = QRectF(2.5, 2.5, 15, 15)
        p.setBrush(_grad(r, "#E6F4FF", "#8EC9F2")); p.drawEllipse(r)
        p.setBrush(QColor(255, 255, 255, 230))
        for x, y, s in ((7, 7, 1.6), (12.5, 8, 1.1), (9, 12.5, 1.3), (13, 13, 0.9)):
            p.drawEllipse(QPointF(x, y), s, s)
    elif name == "colors":       # palette dots
        for i, c in enumerate(("#E81123", "#FFB900", "#107C10", "#0078D4")):
            a = math.radians(225 - i * 90)
            p.setBrush(QColor(c)); p.drawEllipse(QPointF(10 + math.cos(a) * 4.6, 10 - math.sin(a) * 4.6), 3.1, 3.1)
    elif name == "link":
        r = QRectF(2, 2, 16, 16)
        p.setBrush(_grad(r, "#4FD1C5", "#0E9F9A")); p.drawRoundedRect(r, 4, 4)
        draw_icon(p, "link", QPointF(10, 10), 13.0, QColor("#FFFFFF"), weight=2.0)
    elif name == "video":
        r = QRectF(2, 3.5, 16, 13)
        p.setBrush(_grad(r, "#FF5C93", "#D61F69")); p.drawRoundedRect(r, 3.5, 3.5)
        p.setBrush(QColor("#FFFFFF")); path = QPainterPath(); path.moveTo(8.3, 7.0); path.lineTo(13.2, 10.0); path.lineTo(8.3, 13.0); path.closeSubpath(); p.drawPath(path)
    elif name == "progress":
        r = QRectF(2, 2, 16, 16)
        p.setBrush(_grad(r, "#7EE07A", "#13A10E")); p.drawEllipse(r)
        pen = QPen(QColor("#FFFFFF"), 1.8); pen.setCapStyle(Qt.PenCapStyle.RoundCap); pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen); path = QPainterPath(QPointF(6.4, 10.2)); path.lineTo(8.9, 12.6); path.lineTo(13.8, 7.6); p.drawPath(path)
    p.restore()
