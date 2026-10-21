# -*- coding: utf-8 -*-
"""抖音视频下载器 — Windows 11 Fluent window (second, switchable UI).

Same layout as the classic window (title bar, 视频链接 card, video/progress card, 下载记录 card),
drawn with Fluent controls on an Acrylic blur backdrop (SetWindowCompositionAttribute) or Mica.
Fluent-only options (材质 / 主题 / 缓存目录 / Windows 颜色设置) live in the 设置 dialog. The
title-bar palette button switches back to the classic style. All behaviour comes from
common.Behavior, exactly like the classic window.
"""
from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import QEvent, QPointF, QRectF, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QFontMetrics, QIcon, QPainter, QPen, QLinearGradient, QRadialGradient
from PySide6.QtWidgets import (
    QAbstractButton, QAbstractItemView, QApplication, QComboBox, QDialog, QFileDialog, QFrame, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMainWindow, QProgressBar, QPushButton, QSizePolicy, QSlider, QStyledItemDelegate,
    QTableWidget, QVBoxLayout, QWidget,
)

import fluent_theme as ft
import win_backdrop
from common import Behavior, EdgeResizer, ElideLabel
from glass_button import draw_icon, icon_pixmap
from fluent_button import FluentPill

TITLE_H = 44


def _c(css: str) -> QColor:
    return ft.qcolor(css)


# --------------------------------------------------------------------------- small widgets

class Glyph(QWidget):
    def __init__(self, name: str, size: int = 20, parent=None):
        super().__init__(parent)
        self._name = name
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, _e):
        p = QPainter(self)
        ft.paint_glyph(p, self._name, QPointF(self.width() / 2, self.height() / 2), float(self.width()))
        p.end()


class CaptionButton(QAbstractButton):
    """Windows 11 caption button (46 px wide, red hover on close)."""

    def __init__(self, kind: str, parent=None):
        super().__init__(parent)
        self.kind = kind
        self.setFixedSize(46, TITLE_H - 4)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

    def enterEvent(self, e):
        self.update(); super().enterEvent(e)

    def leaveEvent(self, e):
        self.update(); super().leaveEvent(e)

    def paintEvent(self, _e):
        pal = ft.CURRENT
        p = QPainter(self)
        hover, down = self.underMouse(), self.isDown()
        fg = _c(pal.text)
        if self.kind == "close" and (hover or down):
            p.fillRect(self.rect(), QColor(196, 43, 28) if hover and not down else QColor(200, 64, 49))
            fg = QColor(255, 255, 255)
        elif hover or down:
            p.fillRect(self.rect(), _c(pal.caption_press if down else pal.caption_hover))
        if not self.window().isActiveWindow() and not hover:
            fg = _c(pal.text3)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        pen = QPen(fg, 1.0); pen.setCosmetic(True)
        p.setPen(pen); p.setBrush(Qt.BrushStyle.NoBrush)
        cx, cy, s = self.width() / 2, self.height() / 2, 5.0
        if self.kind == "min":
            p.drawLine(QPointF(cx - s, cy), QPointF(cx + s, cy))
        elif self.kind == "max":
            p.drawRoundedRect(QRectF(cx - s, cy - s, 2 * s, 2 * s), 1.5, 1.5)
        elif self.kind == "restore":
            p.drawRoundedRect(QRectF(cx - s, cy - s + 2, 2 * s - 2, 2 * s - 2), 1.3, 1.3)
            p.drawLine(QPointF(cx - s + 2, cy - s), QPointF(cx + s - 1.5, cy - s))
            p.drawLine(QPointF(cx + s, cy - s + 1.5), QPointF(cx + s, cy + s - 2))
            p.drawArc(QRectF(cx + s - 3, cy - s, 3, 3), 0, 90 * 16)
        else:
            p.drawLine(QPointF(cx - s, cy - s), QPointF(cx + s, cy + s))
            p.drawLine(QPointF(cx + s, cy - s), QPointF(cx - s, cy + s))
        p.end()


class IconButton(QAbstractButton):
    """Subtle (transparent) icon button: title-bar style switch, external link."""

    def __init__(self, icon: str, tip: str = "", parent=None, size=(40, 36), glyph: float = 17.0, caption: bool = False):
        super().__init__(parent)
        self._icon = icon
        self._caption = caption
        self._glyph = glyph
        self.setToolTip(tip)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(*size)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def enterEvent(self, e):
        self.update(); super().enterEvent(e)

    def leaveEvent(self, e):
        self.update(); super().leaveEvent(e)

    def paintEvent(self, _e):
        pal = ft.CURRENT
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        if self.isEnabled() and (self.underMouse() or self.isDown()):
            if self._caption:  # same flat hover as the Win11 caption buttons next to it
                p.fillRect(self.rect(), _c(pal.caption_press if self.isDown() else pal.caption_hover))
            else:
                p.setPen(Qt.PenStyle.NoPen); p.setBrush(_c(pal.subtle_press if self.isDown() else pal.subtle_hover))
                p.drawRoundedRect(QRectF(self.rect()).adjusted(2, 2, -2, -2), 4, 4)
        col = _c(pal.text if self.isEnabled() else pal.text_disabled)
        if self._caption and not self.window().isActiveWindow() and not self.underMouse():
            col = _c(pal.text3)
        draw_icon(p, self._icon, QPointF(self.width() / 2, self.height() / 2), self._glyph, col, weight=1.35)
        p.end()


class FluentCard(QFrame):
    def __init__(self, parent=None, margins=(16, 14, 16, 14), spacing=10):
        super().__init__(parent)
        self.setObjectName("fluentCard")
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(*margins)
        self.lay.setSpacing(spacing)


def _label(text: str, name: str) -> QLabel:
    l = QLabel(text); l.setObjectName(name); return l


def card_header(glyph: str, title_widget: QWidget, subtitle_widget: QWidget, right: QWidget | None = None) -> QHBoxLayout:
    row = QHBoxLayout(); row.setSpacing(14); row.setContentsMargins(0, 0, 0, 0)
    row.addWidget(Glyph(glyph), 0, Qt.AlignmentFlag.AlignVCenter)
    col = QVBoxLayout(); col.setSpacing(1); col.setContentsMargins(0, 0, 0, 0)
    col.addWidget(title_widget); col.addWidget(subtitle_widget)
    row.addLayout(col, 1)
    if right is not None:
        row.addWidget(right, 0, Qt.AlignmentFlag.AlignVCenter)
    return row


class SettingRow(FluentCard):
    """Win11 Settings-style row: glyph, title + grey subtitle, control(s) on the right."""

    def __init__(self, glyph: str, title: str, subtitle: str, controls=(), parent=None):
        super().__init__(parent, margins=(16, 11, 16, 11), spacing=0)
        self.setMinimumHeight(64)
        self.title = _label(title, "cardTitle")
        self.subtitle = ElideLabel(subtitle); self.subtitle.setObjectName("cardSubtitle")
        self._subtitle_text = subtitle
        row = QHBoxLayout(); row.setSpacing(14)
        row.addWidget(Glyph(glyph), 0, Qt.AlignmentFlag.AlignVCenter)
        col = QVBoxLayout(); col.setSpacing(1); col.addWidget(self.title); col.addWidget(self.subtitle)
        row.addLayout(col, 1)
        for c in controls:
            row.addWidget(c, 0, Qt.AlignmentFlag.AlignVCenter)
        self.lay.addLayout(row)

    def flash(self, message: str, ms: int = 4500):
        self.subtitle.setText(message)
        QTimer.singleShot(ms, lambda: self.subtitle.setText(self._subtitle_text))


class _PillDelegate(QStyledItemDelegate):
    """Fluent list selection: small rounded accent pill at the left of the selected item."""

    def __init__(self, parent, is_selected):
        super().__init__(parent); self._is_selected = is_selected

    def paint(self, p, option, index):
        super().paint(p, option, index)
        if self._is_selected(index):
            r = option.rect
            p.save(); p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(ft.CURRENT.accent))
            h = min(16.0, r.height() - 12.0)
            p.drawRoundedRect(QRectF(r.left() + 3, r.center().y() - h / 2 + 0.5, 3, h), 1.5, 1.5)
            p.restore()


class FluentLineEdit(QLineEdit):
    """QLineEdit whose placeholder starts a few px after the caret (Qt draws the caret on top of
    the first placeholder glyph, which looks cramped next to a leading icon)."""

    def __init__(self, text: str = "", placeholder: str = "", parent=None):
        super().__init__(text, parent)
        self._ph = placeholder
        self.setAccessibleDescription(placeholder)

    def placeholder(self) -> str:
        return self._ph

    def paintEvent(self, e):
        super().paintEvent(e)
        if self.text() or not self._ph:
            return
        p = QPainter(self)
        p.setPen(_c(ft.CURRENT.text3 if self.isEnabled() else ft.CURRENT.text_disabled))
        p.setFont(self.font())
        cr = self.cursorRect()
        x = cr.center().x() + 7
        r = QRectF(x, 0, max(0, self.width() - x - 30), self.height())
        p.drawText(r, int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
                   self.fontMetrics().elidedText(self._ph, Qt.TextElideMode.ElideRight, int(r.width())))
        p.end()


class FluentCombo(QComboBox):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setItemDelegate(_PillDelegate(self, lambda idx: idx.row() == self.currentIndex()))
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(6)
        popup = self.view().window()
        popup.setObjectName("comboPopup")
        if isinstance(popup, QFrame):
            popup.setFrameShape(QFrame.Shape.NoFrame)

    def showPopup(self):
        super().showPopup()
        # Let DWM round the popup and give it the native Win11 border + shadow (like WinUI menus).
        win_backdrop.round_corners(int(self.view().window().winId()), small=False)

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        col = _c(ft.CURRENT.text2 if self.isEnabled() else ft.CURRENT.text_disabled)
        draw_icon(p, "chevron_down", QPointF(self.width() - 17, self.height() / 2), 13.0, col, weight=1.4)
        p.end()


# --------------------------------------------------------------------------- floating glass widgets

def _capsule_colors():
    pal = ft.CURRENT
    if pal.dark:
        return QColor(255, 255, 255, 20), QColor(255, 255, 255, 34), QColor(0, 0, 0, 70)
    return QColor(255, 255, 255, 170), QColor(255, 255, 255, 230), QColor(15, 23, 42, 34)


def paint_capsule(p: QPainter, r: QRectF, hover: bool, focus: bool, enabled: bool = True) -> None:
    """Borderless frosted capsule floating on a soft shadow; focus = cyan→purple glow ring only."""
    fill, sheen, shadow = _capsule_colors()
    rad = r.height() / 2
    p.setPen(Qt.PenStyle.NoPen)
    for i, a in enumerate((0.55, 0.32, 0.16)):  # soft drop shadow (below)
        k = 1.5 + i * 1.8
        c = QColor(shadow); c.setAlpha(int(shadow.alpha() * a))
        p.setBrush(c); p.drawRoundedRect(r.adjusted(-k * 0.5, k * 0.6 + 1, k * 0.5, k + 2), rad + k, rad + k)
    if focus:
        for i, a in enumerate((46, 24, 10)):  # outer glow
            k = 1.5 + i * 1.7
            g = QLinearGradient(r.left(), 0, r.right(), 0)
            g.setColorAt(0.0, QColor(34, 211, 238, a)); g.setColorAt(1.0, QColor(168, 85, 247, a))
            p.setBrush(g); p.drawRoundedRect(r.adjusted(-k, -k, k, k), rad + k, rad + k)
    f = QColor(fill)
    if not enabled:
        f.setAlpha(int(f.alpha() * 0.55))
    elif hover or focus:
        f.setAlpha(min(255, int(f.alpha() * 1.45)))
    p.setBrush(f); p.drawRoundedRect(r, rad, rad)
    s = QLinearGradient(0, r.top(), 0, r.bottom())  # glass sheen, no outline
    s.setColorAt(0.0, sheen); c2 = QColor(sheen); c2.setAlpha(0); s.setColorAt(0.6, c2)
    p.setBrush(s); p.drawRoundedRect(r.adjusted(1, 1, -1, -r.height() * 0.35), rad - 1, rad - 1)
    if focus:
        g = QLinearGradient(r.left(), 0, r.right(), 0)
        g.setColorAt(0.0, QColor(34, 211, 238, 230)); g.setColorAt(1.0, QColor(168, 85, 247, 230))
        p.setPen(QPen(g, 1.4)); p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(r.adjusted(0.7, 0.7, -0.7, -0.7), rad - 0.7, rad - 0.7)


class FloatField(FluentLineEdit):
    """Link / save-path input as a floating frosted capsule (shadow room around the capsule)."""
    MARGINS = (6, 4, 6, 8)  # left, top, right, bottom (room for glow + shadow)
    CAPSULE_H = 40

    def __init__(self, text: str = "", placeholder: str = "", parent=None):
        super().__init__(text, placeholder, parent)
        self.setObjectName("floatField")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        l, tp, rt, b = self.MARGINS
        self.setContentsMargins(l + 6, tp, rt + 6, b)
        self.setFixedHeight(self.CAPSULE_H + tp + b)

    def capsule_rect(self) -> QRectF:
        l, tp, rt, b = self.MARGINS
        return QRectF(l, tp, self.width() - l - rt, self.height() - tp - b)

    def enterEvent(self, e):
        self.update(); super().enterEvent(e)

    def leaveEvent(self, e):
        self.update(); super().leaveEvent(e)

    def focusInEvent(self, e):
        super().focusInEvent(e); self.update()

    def focusOutEvent(self, e):
        super().focusOutEvent(e); self.update()

    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        paint_capsule(p, self.capsule_rect(), self.underMouse(), self.hasFocus(), self.isEnabled())
        p.end()
        super().paintEvent(e)


class FloatCombo(FluentCombo):
    """Quality picker as a floating glass capsule."""
    MARGINS = (4, 4, 4, 8)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("floatCombo")
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setFixedHeight(52)

    def capsule_rect(self) -> QRectF:
        l, tp, rt, b = self.MARGINS
        return QRectF(l, tp, self.width() - l - rt, self.height() - tp - b)

    def enterEvent(self, e):
        self.update(); super().enterEvent(e)

    def leaveEvent(self, e):
        self.update(); super().leaveEvent(e)

    def paintEvent(self, e):
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        paint_capsule(p, self.capsule_rect(), self.underMouse() and self.isEnabled(), self.view().isVisible(), self.isEnabled())
        p.end()
        # text + chevron (QSS keeps the native frame transparent)
        QComboBox.paintEvent(self, e)
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        col = _c(ft.CURRENT.text2 if self.isEnabled() else ft.CURRENT.text_disabled)
        cr = self.capsule_rect()
        draw_icon(p, "chevron_down", QPointF(cr.right() - 20, cr.center().y()), 13.0, col, weight=1.5)
        p.end()


class OrbPill(FluentPill):
    """下载: floating gradient glass orb (Flash Music primary style: cyan→purple, sheen, glow)."""
    HEIGHT = 42

    def __init__(self, text: str, icon: str = "", labels: tuple = (), parent=None):
        super().__init__(text, icon, primary=True, labels=labels, parent=parent)
        self._glow = 9
        fm = QFontMetrics(self._font)
        widest = max(fm.horizontalAdvance(s) for s in (text,) + tuple(labels))
        w = widest + (17 + 6 if icon else 0) + 2 * 22 + 2 * self._glow
        self.setFixedSize(int(w), self.HEIGHT + 2 * self._glow)

    def _paint_primary(self, p: QPainter, r: QRectF) -> None:
        on = self.isEnabled()
        b = max(0.0, self._blob.x)
        rad = r.height() / 2
        cyan, purple = QColor(34, 211, 238), QColor(168, 85, 247)
        p.setPen(Qt.PenStyle.NoPen)
        if on:  # soft neon glow, swells on hover
            for i, a in enumerate((44, 26, 13, 6)):
                k = 2 + i * 2.2
                g = QLinearGradient(r.left(), 0, r.right(), 0)
                g.setColorAt(0.0, QColor(34, 211, 238, int(a * (1 + 0.8 * b))))
                g.setColorAt(1.0, QColor(168, 85, 247, int(a * (1 + 0.8 * b))))
                p.setBrush(g); p.drawRoundedRect(r.adjusted(-k, -k + 2, k, k + 2), rad + k, rad + k)
        pill = self._pill_path(r)
        g = QLinearGradient(r.left(), 0, r.right(), 0)
        if on:
            lift = int(100 + 18 * b)
            g.setColorAt(0.0, cyan.lighter(lift)); g.setColorAt(0.5, QColor(99, 102, 241).lighter(lift)); g.setColorAt(1.0, purple.lighter(lift))
        else:
            g.setColorAt(0.0, QColor(34, 211, 238, 60)); g.setColorAt(1.0, QColor(168, 85, 247, 60))
        p.setBrush(g); p.drawPath(pill)
        p.save(); p.setClipPath(pill)
        sheen = QLinearGradient(0, r.top(), 0, r.top() + r.height() * 0.6)
        sheen.setColorAt(0.0, QColor(255, 255, 255, 130 if on else 40)); sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setBrush(sheen)
        p.drawRoundedRect(QRectF(r.left() + 4, r.top() + 1.5, r.width() - 8, r.height() * 0.52), rad * 0.8, rad * 0.8)
        if b > 0.02:
            hl = QRadialGradient(self._hl, r.height() * 1.3)
            hl.setColorAt(0.0, QColor(255, 255, 255, int(80 * min(1.0, b)))); hl.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.setBrush(hl); p.drawEllipse(self._hl, r.height() * 1.3, r.height() * 1.3)
        self._paint_ripple_fluent(p, r.width() * 0.5, white=True)
        p.restore()

    def _paint_content(self, p: QPainter, r: QRectF) -> None:
        if not self.isEnabled():
            return super()._paint_content(p, r)
        # always white on the neon orb (light + dark theme)
        saved = ft.CURRENT.on_accent
        try:
            ft.CURRENT.on_accent = "#FFFFFF"
            super()._paint_content(p, r)
        finally:
            ft.CURRENT.on_accent = saved


class FluentProgress(QProgressBar):
    """Win11 ProgressBar: 3 px rounded track, 3 px rounded accent indicator."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setTextVisible(False); self.setFixedHeight(8)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, _e):
        pal = ft.CURRENT
        p = QPainter(self); p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        cy = self.height() / 2
        p.setPen(Qt.PenStyle.NoPen)
        span = max(1, self.maximum() - self.minimum())
        f = max(0.0, min(1.0, (self.value() - self.minimum()) / span))
        if f <= 0:  # no line at rest — whitespace only
            p.end(); return
        tr = QColor(_c(pal.track)); tr.setAlpha(int(tr.alpha() * 0.5))
        p.setBrush(tr); p.drawRoundedRect(QRectF(0, cy - 1.5, self.width(), 3), 1.5, 1.5)
        w = max(3.0, self.width() * f)
        g = QLinearGradient(0, 0, max(1.0, w), 0)
        g.setColorAt(0.0, QColor(34, 211, 238)); g.setColorAt(1.0, QColor(168, 85, 247))
        for i, a in enumerate((40, 18)):
            k = 1.5 + i * 1.5
            gg = QLinearGradient(0, 0, max(1.0, w), 0)
            gg.setColorAt(0.0, QColor(34, 211, 238, a)); gg.setColorAt(1.0, QColor(168, 85, 247, a))
            p.setBrush(gg); p.drawRoundedRect(QRectF(-k, cy - 1.5 - k, w + 2 * k, 3 + 2 * k), 1.5 + k, 1.5 + k)
        p.setBrush(g); p.drawRoundedRect(QRectF(0, cy - 1.5, w, 3), 1.5, 1.5)
        p.end()


class FluentHistoryTable(QTableWidget):
    empty_text = "暂无下载记录"

    def paintEvent(self, e):
        super().paintEvent(e)
        visible = any(not self.isRowHidden(i) for i in range(self.rowCount()))
        if not visible:
            pal = ft.CURRENT
            p = QPainter(self.viewport()); p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
            r = self.viewport().rect(); c = QPointF(r.center().x(), r.center().y() - 14)
            draw_icon(p, "clock", c, 28.0, _c(pal.text3), weight=1.4)
            p.setPen(_c(pal.text2))
            p.drawText(QRectF(r.left(), c.y() + 20, r.width(), 24), int(Qt.AlignmentFlag.AlignCenter),
                       self.empty_text if self.rowCount() == 0 else "没有匹配的记录")
            p.end()


class TitleRow(QWidget):
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and not isinstance(self.childAt(event.position().toPoint()), QAbstractButton):
            h = self.window().windowHandle()
            if h is not None and h.startSystemMove():
                event.accept(); return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if (event.button() == Qt.MouseButton.LeftButton and hasattr(self.window(), "_toggle_maximize")
                and not isinstance(self.childAt(event.position().toPoint()), QAbstractButton)):
            self.window()._toggle_maximize(); event.accept(); return
        super().mouseDoubleClickEvent(event)


_NOISE = {}


def noise_pixmap(dark: bool):
    """Tiled acrylic-style grain (generated once per theme)."""
    from PySide6.QtGui import QImage, QPixmap
    import random
    if dark not in _NOISE:
        n = 128
        img = QImage(n, n, QImage.Format.Format_ARGB32_Premultiplied)
        rnd = random.Random(7)
        for y in range(n):
            for x in range(n):
                v = rnd.random()
                a = int(255 * v * v)
                c = QColor(255, 255, 255, a) if (dark or rnd.random() < 0.35) else QColor(0, 0, 0, a)
                img.setPixelColor(x, y, c)
        _NOISE[dark] = QPixmap.fromImage(img)
    return _NOISE[dark]


class FluentRoot(QWidget):
    """Root widget of a Fluent window/dialog: lets the backdrop through or paints a solid fallback."""

    def __init__(self, win):
        super().__init__(); self.win = win
        self.setObjectName("fluentRoot")

    def paintEvent(self, _e):
        pal = ft.CURRENT
        p = QPainter(self)
        if self.win.backdrop_on:
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
            # Fully see-through (the tint is part of the backdrop); alpha 1 keeps the window hit-testable.
            r, g, b = (int(x) for x in pal.tint.split(","))
            p.fillRect(self.rect(), QColor(r, g, b, 1))
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            # slightly dim the blurred desktop colours behind the floating controls
            p.fillRect(self.rect(), QColor(6, 8, 14, 52) if pal.dark else QColor(255, 255, 255, 40))
        else:
            g = QLinearGradient(0, 0, self.width(), self.height())
            g.setColorAt(0.0, QColor(pal.solid_top)); g.setColorAt(1.0, QColor(pal.solid_bottom))
            p.fillRect(self.rect(), g)
        self._paint_frost(p, pal)
        p.end()

    def _paint_frost(self, p, pal):
        """磨砂感: a milky luminosity veil above the default plus acrylic-style grain."""
        frost = self.win.frost_value()
        if frost <= 0:
            return
        extra = max(0, frost - ft.DEFAULT_FROST) / (100 - ft.DEFAULT_FROST)
        if extra > 0:
            veil = QColor(70, 70, 70, int(110 * extra)) if pal.dark else QColor(255, 255, 255, int(150 * extra))
            p.fillRect(self.rect(), veil)
        p.setOpacity(min(1.0, frost / 100 * (0.16 if pal.dark else 0.12)))
        p.drawTiledPixmap(self.rect(), noise_pixmap(pal.dark))
        p.setOpacity(1.0)


# --------------------------------------------------------------------------- backdrop helper

class BackdropMixin:
    """Shared by the main window and the settings dialog: frameless + translucent + backdrop."""
    material = "acrylic"
    backdrop_on = False
    tint_boost = 0

    def _main(self):
        return getattr(self, "win", None) or self

    def frost_value(self) -> int:
        return self._main().frost

    def _alpha_scale(self) -> float:
        m = self._main()
        return ft.transparency_scale(m.transparency) * ft.frost_tint_scale(m.frost)

    def _init_backdrop(self):
        self.translucent = win_backdrop.supported()
        if self.translucent:
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

    def _reapply_backdrop(self):
        if self.translucent:
            self.backdrop_on = win_backdrop.apply(int(self.winId()), self.material, ft.CURRENT.dark, self.tint_boost, self._alpha_scale())
        else:
            self.backdrop_on = False
            win_backdrop.apply(int(self.winId()), "none", ft.CURRENT.dark)
        self.root.update()


def _title_row(owner, title: str, closable_only: bool = False) -> TitleRow:
    tr = TitleRow(); tr.setObjectName("titleRow"); tr.setFixedHeight(TITLE_H)
    tl = QHBoxLayout(tr); tl.setContentsMargins(16, 0, 0, 0); tl.setSpacing(0)
    owner.app_icon = QLabel(); owner.app_icon.setFixedSize(16, 16)
    ico = QIcon(str(Path(__file__).resolve().parent / "app.ico"))
    owner.app_icon.setPixmap(ico.pixmap(QSize(16, 16), 2.0) if not ico.isNull() else icon_pixmap("download", 16).pixmap(16, 16))
    tl.addWidget(owner.app_icon, 0, Qt.AlignmentFlag.AlignVCenter); tl.addSpacing(12)
    owner.app_title = _label(title, "appTitle"); tl.addWidget(owner.app_title, 0, Qt.AlignmentFlag.AlignVCenter)
    tl.addStretch(1)
    owner.title_layout = tl
    return tr


# --------------------------------------------------------------------------- settings dialog

class FluentSettingsDialog(BackdropMixin, QDialog):
    """Fluent 设置 dialog: one setting per card row (材质 / 主题 / 额外缓存目录 / Windows 颜色设置)."""
    tint_boost = 0x50

    def __init__(self, win: "FluentWindow"):
        super().__init__(win)
        self.win = win
        self.setWindowTitle("设置"); self.setObjectName("fluentDialog")
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.material = win.material
        self._init_backdrop()
        self.root = FluentRoot(self); self.root.setObjectName("fluentRoot")
        outer = QVBoxLayout(self); outer.setContentsMargins(0, 0, 0, 0); outer.addWidget(self.root)
        rl = QVBoxLayout(self.root); rl.setContentsMargins(0, 0, 0, 0); rl.setSpacing(0)
        tr = _title_row(self, "设置")
        self.cap_close = CaptionButton("close"); self.cap_close.setToolTip("关闭"); self.cap_close.clicked.connect(self.accept)
        self.title_layout.addWidget(self.cap_close, 0, Qt.AlignmentFlag.AlignTop)
        rl.addWidget(tr)
        body = QWidget(); body.setObjectName("page"); rl.addWidget(body, 1)
        l = QVBoxLayout(body); l.setContentsMargins(18, 6, 18, 18); l.setSpacing(6)

        self.cmb_material = FluentCombo(); self.cmb_material.setFixedWidth(180)
        for key, text in ft.MATERIALS:
            self.cmb_material.addItem(text, key)
        self.cmb_material.setCurrentIndex([k for k, _ in ft.MATERIALS].index(win.material))
        sub = "Acrylic：透出并模糊背后的桌面；Mica：淡淡的壁纸色调" if win_backdrop.supported() else "当前系统不支持，使用纯色背景"
        self.cmb_material.setEnabled(win_backdrop.supported())
        self.row_material = SettingRow("material", "材质", sub, [self.cmb_material]); l.addWidget(self.row_material)

        self.cmb_theme = FluentCombo(); self.cmb_theme.setFixedWidth(180)
        for key, text in ft.THEMES:
            self.cmb_theme.addItem(text, key)
        self.cmb_theme.setCurrentIndex([k for k, _ in ft.THEMES].index(win.theme_mode))
        self.row_theme = SettingRow("theme", "主题", "选择浅色或深色外观", [self.cmb_theme]); l.addWidget(self.row_theme)

        self.sld_transparency, self.lbl_transparency = self._slider(win.transparency)
        self.row_transparency = SettingRow("transparency", "透明度", "桌面透出的程度（卡片与窗口一起调节）",
                                           [self.sld_transparency, self.lbl_transparency])
        l.addWidget(self.row_transparency)
        self.sld_frost, self.lbl_frost = self._slider(win.frost)
        self.row_frost = SettingRow("frost", "磨砂感", "左：更清透；右：更朦胧、带细腻颗粒", [self.sld_frost, self.lbl_frost])
        l.addWidget(self.row_frost)

        self.capture_mode = FluentCombo(); self.capture_mode.setFixedWidth(230)
        self.capture_mode.addItem('浏览器实时捕获（推荐）','realtime'); self.capture_mode.addItem('系统浏览器缓存','cache')
        self.capture_mode.setCurrentIndex(1 if win.config.get('capture_mode')=='cache' else 0)
        l.addWidget(SettingRow('cache','打开视频的方式','独立 Edge / Chrome 捕获，保留缓存识别',[self.capture_mode]))
        self.cache_edit = FluentLineEdit(";".join(win.config["cache_dirs"]), "Cache_Data 目录，多个用 ; 分隔")
        self.cache_edit.setMinimumWidth(200)
        self.cache_edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.cache_browse = FluentPill("选择", "folder_plus")
        self.row_cache = SettingRow("cache", "额外缓存目录", "默认自动查找 Edge、Chrome、Codex", [self.cache_edit, self.cache_browse])
        l.addWidget(self.row_cache)

        self.colors_link = FluentPill("", "external", icon_only_size=QSize(40, 34)); self.colors_link.setToolTip("打开 Windows 颜色设置")
        self.row_colors = SettingRow("colors", "Windows 颜色设置", "更改 Windows 主题色（强调色）", [self.colors_link])
        self.row_colors.setCursor(Qt.CursorShape.PointingHandCursor)
        self.row_colors.mouseReleaseEvent = lambda e: win.open_color_settings()
        l.addWidget(self.row_colors)
        l.addSpacing(8)
        row = QHBoxLayout(); row.setSpacing(10)
        self.btn_reset = FluentPill("恢复默认", "reset"); self.btn_reset.setToolTip("透明度与磨砂感恢复默认值")
        row.addWidget(self.btn_reset); row.addStretch(1)
        self.btn_done = FluentPill("完成", "checkmark", primary=True); self.btn_done.clicked.connect(self.accept)
        row.addWidget(self.btn_done); l.addLayout(row)

        self.cmb_material.currentIndexChanged.connect(self._material_changed)
        self.cmb_theme.currentIndexChanged.connect(self._theme_changed)
        self.sld_transparency.valueChanged.connect(self._transparency_changed)
        self.sld_frost.valueChanged.connect(self._frost_changed)
        self.btn_reset.clicked.connect(self.reset_look)
        self._sync_slider_state()
        self.cache_browse.clicked.connect(self._choose_cache)
        self.colors_link.clicked.connect(win.open_color_settings)
        self.resize(680, self.sizeHint().height())
        self.setMinimumWidth(520)

    @staticmethod
    def _slider(value: int):
        s = QSlider(Qt.Orientation.Horizontal); s.setRange(0, 100); s.setValue(int(value)); s.setFixedWidth(170)
        s.setCursor(Qt.CursorShape.PointingHandCursor); s.setPageStep(10)
        lab = QLabel(f"{int(value)}%"); lab.setObjectName("sliderValue")
        lab.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return s, lab

    def _transparency_changed(self, v: int):
        self.lbl_transparency.setText(f"{v}%"); self.win.set_look(transparency=v); self._preview()

    def _frost_changed(self, v: int):
        self.lbl_frost.setText(f"{v}%"); self.win.set_look(frost=v); self._preview()

    def _preview(self):
        self._reapply_backdrop(); self.root.update()

    def reset_look(self):
        self.sld_transparency.setValue(ft.DEFAULT_TRANSPARENCY); self.sld_frost.setValue(ft.DEFAULT_FROST)

    def _sync_slider_state(self):
        acrylic = win_backdrop.supported() and win_backdrop.is_acrylic(self.win.material)
        self.sld_transparency.setEnabled(acrylic); self.lbl_transparency.setEnabled(acrylic)
        self.row_transparency.subtitle.setText("桌面透出的程度（卡片与窗口一起调节）" if acrylic else "仅 Acrylic / Acrylic Thin 材质可调")

    def _material_changed(self, _i):
        self.win.set_material(self.cmb_material.currentData())
        self.material = self.win.material
        self._sync_slider_state()
        QTimer.singleShot(60, self._reapply_backdrop)

    def _theme_changed(self, _i):
        self.win.set_theme(self.cmb_theme.currentData())
        QTimer.singleShot(60, self._reapply_backdrop)

    def _choose_cache(self):
        p = QFileDialog.getExistingDirectory(self, "选择 Cache_Data 目录")
        if p:
            self.cache_edit.setText(";".join(filter(None, [self.cache_edit.text(), p])))

    def done(self, result):  # noqa: D401 - QDialog.done override: persist cache dirs on close
        self.win.config['capture_mode']=self.capture_mode.currentData()
        self.win.set_cache_dirs(self.cache_edit.text())
        super().done(result)

    def showEvent(self, e):
        super().showEvent(e)
        if self.parentWidget() is not None:  # centre over the main window
            r = self.frameGeometry(); r.moveCenter(self.parentWidget().frameGeometry().center()); self.move(r.topLeft())
        QTimer.singleShot(0, self._reapply_backdrop)


# --------------------------------------------------------------------------- window

class FluentWindow(BackdropMixin, Behavior, QMainWindow):
    def __init__(self, config, base_palette=None):
        super().__init__()
        self.setWindowTitle("抖音视频下载器"); self.resize(880, 730)
        self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self._init_backdrop()
        self.setMouseTracking(True)
        self.job = None; self.media = None; self.last_path = ""; self.closing = False
        self.config = config
        self.base_palette = base_palette or QApplication.instance().palette()
        # v2 default is Acrylic (real blur). Configs written by the first Fluent build carry the old
        # default 'mica' - migrate those once; afterwards Mica stays selectable.
        if config.get("fluent_material_rev", 0) < 2:
            if config.get("fluent_material", "mica") == "mica":
                config["fluent_material"] = "acrylic"
            config["fluent_material_rev"] = 2
        self.material = config.get("fluent_material", "acrylic")
        if self.material not in dict(ft.MATERIALS):
            self.material = "acrylic"
        self.theme_mode = config.get("fluent_theme", "system")
        if self.theme_mode not in dict(ft.THEMES):
            self.theme_mode = "system"
        self.transparency = self._clamp(config.get("fluent_transparency", ft.DEFAULT_TRANSPARENCY), ft.DEFAULT_TRANSPARENCY)
        self.frost = self._clamp(config.get("fluent_frost", ft.DEFAULT_FROST), ft.DEFAULT_FROST)
        self._look_timer = QTimer(self); self._look_timer.setSingleShot(True); self._look_timer.setInterval(40)
        self._look_timer.timeout.connect(self._apply_look_live)
        self._save_timer = QTimer(self); self._save_timer.setSingleShot(True); self._save_timer.setInterval(600)
        self._save_timer.timeout.connect(self._save_quiet)
        self.backdrop_on = False
        self.dialog = None
        self._resolve_palette()  # build widgets with the right palette already
        self._build_ui()
        self._wire()
        self.refresh_history()
        self.apply_look()
        self.resizer = EdgeResizer(self); QApplication.instance().installEventFilter(self.resizer)
        try:
            QApplication.styleHints().colorSchemeChanged.connect(self._system_scheme_changed)
        except AttributeError:
            pass
        self.link.setFocus()

    # ---------------------------------------------------------------- look
    def is_dark(self) -> bool:
        if self.theme_mode == "dark":
            return True
        if self.theme_mode == "light":
            return False
        try:
            scheme = QApplication.styleHints().colorScheme()
            if scheme == Qt.ColorScheme.Dark:
                return True
            if scheme == Qt.ColorScheme.Light:
                return False
        except AttributeError:
            pass
        return bool(win_backdrop.system_dark())

    def _resolve_palette(self):
        glass = self.translucent and win_backdrop.is_acrylic(self.material)
        # Fixed Windows-blue accent (#0067C0 / #4CC2FF) - not the system accent, which can be grey.
        ft.CURRENT = ft.make_palette(self.is_dark(), glass=glass, transparency=self.transparency, frost=self.frost)

    def apply_look(self):
        self._resolve_palette()
        app = QApplication.instance()
        app.setPalette(ft.qpalette(ft.CURRENT, self.base_palette))
        app.setStyleSheet(ft.stylesheet(ft.CURRENT))
        self._reapply_backdrop()
        self._recolor_icons()
        if self.dialog is not None:
            self.dialog._reapply_backdrop()
        for w in [self] + self.findChildren(QWidget):
            w.update()
        if self.isVisible():
            QTimer.singleShot(60, self._reapply_backdrop)

    def _recolor_icons(self):
        pal = ft.CURRENT
        col = _c(pal.text); dim = _c(pal.text2)
        self._link_action.setIcon(icon_pixmap("link", 16, dim))
        self._dest_action.setIcon(icon_pixmap("folder", 16, dim))

    def _system_scheme_changed(self, *_):
        if self.theme_mode == "system":
            self.apply_look()
            if self.dialog is not None:
                QTimer.singleShot(60, self.dialog._reapply_backdrop)

    # ---------------------------------------------------------------- layout
    @staticmethod
    def _clamp(v, default: int) -> int:
        try:
            return max(0, min(100, int(v)))
        except (TypeError, ValueError):
            return default

    def _button(self, text: str, icon: str, accent: bool = False, labels: tuple = ()) -> FluentPill:
        return FluentPill(text, icon, primary=accent, labels=labels)

    def _build_ui(self):
        root = FluentRoot(self); root.setMouseTracking(True); self.root = root; self.setCentralWidget(root)
        rl = QVBoxLayout(root); rl.setContentsMargins(0, 0, 0, 0); rl.setSpacing(0)

        # title bar: icon + title | style switch, Win11 caption buttons
        tr = _title_row(self, "抖音视频下载器"); self.title_row = tr; tl = self.title_layout
        self.btn_style = FluentPill("", "ui_switch", icon_only_size=QSize(44, 34)); self.btn_style.setToolTip("切换到液态玻璃风格")
        tl.addWidget(self.btn_style, 0, Qt.AlignmentFlag.AlignVCenter); tl.addSpacing(4)
        self.cap_min = CaptionButton("min"); self.cap_max = CaptionButton("max"); self.cap_close = CaptionButton("close")
        self.cap_min.setToolTip("最小化"); self.cap_max.setToolTip("最大化"); self.cap_close.setToolTip("关闭")
        for b in (self.cap_min, self.cap_max, self.cap_close):
            tl.addWidget(b, 0, Qt.AlignmentFlag.AlignTop)
        rl.addWidget(tr)

        body = QWidget(); body.setObjectName("page"); body.setMouseTracking(True); rl.addWidget(body, 1)
        lay = QVBoxLayout(body); lay.setContentsMargins(26, 10, 26, 18); lay.setSpacing(18)
        gap = 10

        # section 1 — link (no card: whitespace + bold section title)
        c1 = FluentCard(margins=(0, 0, 0, 0), spacing=6); c1.setObjectName("floatSection"); self.card_link = c1
        row = QHBoxLayout(); row.setSpacing(gap)
        self.link = FloatField(placeholder="粘贴抖音链接"); self.link.setClearButtonEnabled(True)
        self._link_action = self.link.addAction(icon_pixmap("link", 16), QLineEdit.ActionPosition.LeadingPosition)
        self.link.setTextMargins(4, 0, 0, 0); self.link.setMinimumWidth(160); row.addWidget(self.link, 1)
        self.paste = self._button("粘贴", "paste"); self.openvideo = self._button("打开视频", "play_rect"); self.scan = self._button("识别", "viewfinder")
        self.settings = self._button("设置", "gear")
        for b in (self.paste, self.openvideo, self.scan, self.settings):
            row.addWidget(b, 0, Qt.AlignmentFlag.AlignVCenter)
        c1.lay.addLayout(row)
        self.hint = ElideLabel("打开视频后自动捕获；登录或验证请在捕获窗口完成。"); self.hint.setObjectName("hint")
        self.hint.setContentsMargins(14, 0, 0, 0)
        c1.lay.addWidget(self.hint)
        lay.addWidget(c1)

        # section 2 — video, destination, progress, actions
        c2 = FluentCard(margins=(0, 0, 0, 0), spacing=8); c2.setObjectName("floatSection"); self.card_video = c2
        row = QHBoxLayout(); row.setSpacing(gap)
        col = QVBoxLayout(); col.setSpacing(2)
        self.title = ElideLabel("尚未识别视频"); self.title.setObjectName("videoName"); col.addWidget(self.title)
        self.info = ElideLabel("—"); self.info.setObjectName("cardSubtitle"); col.addWidget(self.info)
        row.addLayout(col, 1)
        self.title.hide(); self.info.hide()  # nothing recognised yet
        self.quality = FloatCombo(); self.quality.setFixedWidth(280); self.quality.addItem("自动选择最高画质"); self.quality.setEnabled(False)
        row.addWidget(self.quality, 0, Qt.AlignmentFlag.AlignVCenter); c2.lay.addLayout(row)
        row = QHBoxLayout(); row.setSpacing(gap)
        row.addWidget(_label("保存到", "fieldLabel"), 0, Qt.AlignmentFlag.AlignVCenter)
        self.dest = FloatField(self.config["save_dir"])
        self._dest_action = self.dest.addAction(icon_pixmap("folder", 16), QLineEdit.ActionPosition.LeadingPosition)
        self.dest.setTextMargins(4, 0, 0, 0); self.dest.setMinimumWidth(160); row.addWidget(self.dest, 1)
        self.browse = self._button("选择", "folder_plus"); row.addWidget(self.browse, 0, Qt.AlignmentFlag.AlignVCenter)
        c2.lay.addLayout(row)
        self.bar = FluentProgress(); self.bar.setRange(0, 100); self.bar.setValue(0); c2.lay.addWidget(self.bar)
        row = QHBoxLayout(); row.setSpacing(gap)
        self.status = ElideLabel("就绪"); self.status.setObjectName("status"); row.addWidget(self.status, 1)
        self.start = OrbPill("下载", "download", labels=("继续下载",)); self.start.setEnabled(False)
        self.pause = self._button("暂停", "pause"); self.pause.setEnabled(False)
        self.folder = self._button("打开文件夹", "folder")
        for b in (self.start, self.pause, self.folder):
            row.addWidget(b, 0, Qt.AlignmentFlag.AlignVCenter)
        c2.lay.addLayout(row)
        lay.addWidget(c2)

        # section 3 — history (no header line, no row lines, faint hover only)
        c3 = FluentCard(margins=(0, 0, 0, 0), spacing=6); c3.setObjectName("floatSection"); self.card_history = c3
        t = FluentHistoryTable(0, 3); self.table = t
        t.setHorizontalHeaderLabels(["视频", "画质", "完成时间"]); t.verticalHeader().hide(); t.setShowGrid(False)
        t.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows); t.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        hh = t.horizontalHeader(); hh.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        hh.setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed); hh.setSectionResizeMode(2, QHeaderView.ResizeMode.Fixed)
        t.setColumnWidth(1, 128); t.setColumnWidth(2, 130)
        hh.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter); hh.setHighlightSections(False); hh.setFixedHeight(30)
        t.verticalHeader().setDefaultSectionSize(40); t.setWordWrap(False); t.setTextElideMode(Qt.TextElideMode.ElideRight)
        t.setFocusPolicy(Qt.FocusPolicy.NoFocus); t.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        t.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel); t.setCursor(Qt.CursorShape.PointingHandCursor)
        t.setMinimumHeight(118); t.viewport().setAutoFillBackground(False); t.setAlternatingRowColors(False)
        t.setMouseTracking(True); t.viewport().setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        t.setObjectName("floatTable"); t.setToolTip("双击打开视频")
        t.setItemDelegateForColumn(0, _PillDelegate(t, lambda idx: t.selectionModel() is not None and t.selectionModel().isRowSelected(idx.row(), idx.parent())))
        c3.lay.addWidget(t, 1)
        lay.addWidget(c3, 1)

        ms = root.minimumSizeHint(); self.setMinimumSize(max(720, ms.width()), max(620, ms.height()))

    def _wire(self):
        self.scan.clicked.connect(self.identify); self.link.returnPressed.connect(self.identify)
        self.paste.clicked.connect(self.paste_link); self.openvideo.clicked.connect(self.open_video)
        self.start.clicked.connect(self.start_download); self.pause.clicked.connect(self.stop_job)
        self.browse.clicked.connect(self.choose); self.folder.clicked.connect(self.open_folder)
        self.settings.clicked.connect(self.configure)
        self.table.cellDoubleClicked.connect(self.open_history); self.link.textChanged.connect(self.invalidate); self.setup_auto_identify()
        for lab in self.findChildren(QLabel):  # labels float: never fill a rectangle behind the text
            lab.setAutoFillBackground(False); lab.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
            lab.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)
        self.cap_min.clicked.connect(self.showMinimized); self.cap_max.clicked.connect(self._toggle_maximize); self.cap_close.clicked.connect(self.close)
        self.btn_style.clicked.connect(self._switch_to_classic)

    def _sync_title(self):
        on = self.media is not None
        self.title.setVisible(on and bool(self.title.text().strip()))
        self.info.setVisible(on and self.info.text().strip() not in ("", "—"))

    def invalidate(self):
        Behavior.invalidate(self); self._sync_title()

    def identified(self, m):
        Behavior.identified(self, m); self._sync_title()

    # ---------------------------------------------------------------- settings
    def _switch_to_classic(self):
        if self.request_style:
            self.request_style(self, "classic")

    def make_settings_dialog(self) -> FluentSettingsDialog:
        self.dialog = FluentSettingsDialog(self)
        self.dialog.finished.connect(lambda _r: setattr(self, "dialog", None))
        return self.dialog

    def configure(self):
        self.make_settings_dialog().exec()

    def set_material(self, material: str):
        self.material = material; self.config["fluent_material"] = material
        self._save_quiet(); self.apply_look()

    def set_look(self, transparency: int | None = None, frost: int | None = None):
        """Live preview from the sliders: backdrop now, stylesheet coalesced, config saved debounced."""
        if transparency is not None:
            self.transparency = int(transparency); self.config["fluent_transparency"] = self.transparency
        if frost is not None:
            self.frost = int(frost); self.config["fluent_frost"] = self.frost
        self._reapply_backdrop()
        self._look_timer.start(); self._save_timer.start()

    def _apply_look_live(self):
        self.apply_look()

    def set_theme(self, mode: str):
        self.theme_mode = mode; self.config["fluent_theme"] = mode
        self._save_quiet(); self.apply_look()

    def _save_quiet(self):
        try:
            self.save()
        except OSError:
            logging.exception("Settings save failed")

    def open_color_settings(self):
        QDesktopServices.openUrl(QUrl("ms-settings:colors"))

    def _busy_widgets(self):
        return [self.link, self.paste, self.scan, self.openvideo, self.dest, self.browse, self.settings]

    # ---------------------------------------------------------------- chrome
    def _toggle_maximize(self):
        self.showNormal() if self.isMaximized() else self.showMaximized()

    def changeEvent(self, event):
        super().changeEvent(event)
        t = event.type()
        if t == QEvent.Type.WindowStateChange and hasattr(self, "cap_max"):
            self.cap_max.kind = "restore" if self.isMaximized() else "max"
            self.cap_max.setToolTip("还原" if self.isMaximized() else "最大化"); self.cap_max.update()
        elif t == QEvent.Type.ActivationChange and hasattr(self, "cap_max"):
            for b in (self.cap_min, self.cap_max, self.cap_close):
                b.update()

    def showEvent(self, e):
        super().showEvent(e)
        # backdrop attributes are per-HWND; re-apply once the native window is really shown.
        QTimer.singleShot(0, self._reapply_backdrop)
