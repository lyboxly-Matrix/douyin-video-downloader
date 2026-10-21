# -*- coding: utf-8 -*-
"""Apple-style buttons for the Fluent UI.

Same mechanics as the classic GlassPill (spring hover bubble that swells from the cursor with a
liquid wobbly edge, squash + ripple on press, SF-Symbols-like line icons), repainted for the
light/dark frosted Fluent palette:

* secondary: icon + text only at rest (no box); hover grows a frosted bubble.
* primary:   Windows-blue gradient glass pill with top highlight and soft glow.
* checked:   accent colour + small dot under the label.
* disabled:  dimmed, no bubble.
"""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QCursor, QFont, QFontMetrics, QLinearGradient, QPainter, QPen, QRadialGradient
from PySide6.QtWidgets import QSizePolicy

import fluent_theme as ft
from glass_button import GlassPill, draw_icon


def _c(css: str) -> QColor:
    return ft.qcolor(css)


def _with_alpha(c: QColor, a: int) -> QColor:
    c = QColor(c); c.setAlpha(max(0, min(255, a))); return c


class FluentPill(GlassPill):
    HEIGHT = 34

    def __init__(self, text: str, icon: str = "", primary: bool = False, labels: tuple = (),
                 parent=None, icon_only_size: QSize | None = None):
        super().__init__(text, icon, primary, labels, parent)
        f = QFont(self.font())
        f.setFamilies(ft.FONT_FAMILIES)
        f.setPixelSize(14)
        if primary:
            f.setWeight(QFont.Weight.DemiBold)
        self._font = f
        if icon_only_size is not None:
            self._glow = 0
            self.setFixedSize(icon_only_size)
        else:
            fm = QFontMetrics(f)
            widest = max(fm.horizontalAdvance(s) for s in (text,) + tuple(labels))
            pad = 16 if primary else 12
            w = widest + (17 + 6 if icon else 0) + 2 * pad + 2 * self._glow
            self.setFixedSize(int(w), self.HEIGHT + 2 * self._glow)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    # ---- painting -----------------------------------------------------------------
    def _bubble_colors(self):
        p = ft.CURRENT
        if p.dark:
            return QColor(255, 255, 255, 34), QColor(255, 255, 255, 60), QColor(255, 255, 255, 46)
        return QColor(255, 255, 255, 205), QColor(0, 0, 0, 22), QColor(255, 255, 255, 255)

    def _hovered(self) -> bool:
        return self.isVisible() and self.rect().contains(self.mapFromGlobal(QCursor.pos()))

    def _tick(self) -> None:
        if not self.primary and self._blob.target > 0 and not self._hovered():
            self._blob.target = 0.0; self._iconk.target = 1.0; self._press.target = 1.0
        super()._tick()

    def hideEvent(self, e) -> None:  # noqa: N802
        self.reset_hover(); super().hideEvent(e)

    def _paint_secondary(self, p: QPainter, r: QRectF) -> None:
        if not self.isEnabled():
            return
        if self._blob.target > 0 and not self._hovered():  # missed leaveEvent (dialog, clipboard, focus change)
            self._blob.target = 0.0; self._iconk.target = 1.0; self._kick()
        pill = self._pill_path(r)
        b = max(0.0, self._blob.x)
        fill, edge, hi = self._bubble_colors()
        if b > 0.01:
            m = min(1.0, b)
            center = r.center()
            bc = QPointF(self._origin.x() + (center.x() - self._origin.x()) * m,
                         self._origin.y() + (center.y() - self._origin.y()) * m)
            wobble = min(1.0, 0.15 + abs(self._blob.v) * 0.3)
            grow = b ** 0.5
            rx = (r.width() * 0.62 + 6) * grow
            ry = (r.height() * 0.9 + 4) * grow
            blob = self._blob_path(bc, rx, ry, wobble)
            p.save(); p.setClipPath(pill)
            p.setPen(Qt.PenStyle.NoPen)
            # soft drop shadow under the bubble (light mode only)
            if not ft.CURRENT.dark:
                p.setBrush(QColor(0, 0, 0, int(14 * m)))
                p.drawPath(blob.translated(0, 1.2))
            rg = QRadialGradient(bc.x(), bc.y() - ry * 0.45, max(rx, ry) * 1.25)
            rg.setColorAt(0.0, _with_alpha(hi, int(hi.alpha() * m)))
            rg.setColorAt(1.0, _with_alpha(fill, int(fill.alpha() * m)))
            p.setBrush(rg); p.drawPath(blob)
            hl = QRadialGradient(self._hl, r.height() * 1.1)
            hl.setColorAt(0.0, QColor(255, 255, 255, int((70 if ft.CURRENT.dark else 120) * m)))
            hl.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.setBrush(hl); p.drawEllipse(self._hl, r.height() * 1.1, r.height() * 1.1)
            p.restore()
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(_with_alpha(edge, int(edge.alpha() * m)), 1.0))
            p.drawPath(pill)
        p.save(); p.setClipPath(pill)
        self._paint_ripple_fluent(p, r.width() * 0.5)
        p.restore()

    def _accent_stops(self):
        if ft.CURRENT.dark:
            return QColor("#8FDBFF"), QColor("#4CC2FF"), QColor("#2A9FE0")
        return QColor("#3A9AF0"), QColor("#0A72D1"), QColor("#0058A8")

    def _paint_primary(self, p: QPainter, r: QRectF) -> None:
        on = self.isEnabled()
        b = max(0.0, self._blob.x)
        rad = r.height() / 2
        top, mid, bot = self._accent_stops()
        if on:  # soft outer glow
            for i, a in enumerate((30, 18, 9)):
                k = 2 + i * 2
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(_with_alpha(mid, int(a * (1 + 0.7 * b))))
                p.drawRoundedRect(r.adjusted(-k, -k + 2, k, k + 2), rad + k, rad + k)
        pill = self._pill_path(r)
        g = QLinearGradient(0, r.top(), 0, r.bottom())
        if on:
            lift = 0.12 * b
            g.setColorAt(0.0, top.lighter(int(100 + 100 * lift)))
            g.setColorAt(0.55, mid.lighter(int(100 + 60 * lift)))
            g.setColorAt(1.0, bot)
        else:
            dim = 70 if not ft.CURRENT.dark else 55
            g.setColorAt(0.0, _with_alpha(top, dim)); g.setColorAt(1.0, _with_alpha(bot, dim))
        p.setBrush(g)
        p.setPen(QPen(QColor(255, 255, 255, 90 if on else 30), 1.0))
        p.drawPath(pill)
        p.save(); p.setClipPath(pill)
        sheen = QLinearGradient(0, r.top(), 0, r.top() + r.height() * 0.55)
        sheen.setColorAt(0.0, QColor(255, 255, 255, 120 if on else 35))
        sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(sheen)
        p.drawRoundedRect(QRectF(r.left() + 3, r.top() + 1.5, r.width() - 6, r.height() * 0.5), rad * 0.8, rad * 0.8)
        if b > 0.02:
            hl = QRadialGradient(self._hl, r.height() * 1.2)
            hl.setColorAt(0.0, QColor(255, 255, 255, int(70 * min(1.0, b))))
            hl.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.setBrush(hl); p.drawEllipse(self._hl, r.height() * 1.2, r.height() * 1.2)
        self._paint_ripple_fluent(p, r.width() * 0.5, white=True)
        p.restore()

    def _paint_ripple_fluent(self, p: QPainter, R: float, white: bool = False) -> None:
        if self._ripple < 0:
            return
        k = self._ripple
        if white or ft.CURRENT.dark:
            ring, fill = QColor(255, 255, 255, int(110 * (1 - k))), QColor(255, 255, 255, int(30 * (1 - k)))
        else:
            a = QColor(ft.CURRENT.accent)
            ring, fill = _with_alpha(a, int(90 * (1 - k))), _with_alpha(a, int(22 * (1 - k)))
        p.setPen(QPen(ring, 1.4)); p.setBrush(fill)
        rr = R * (0.3 + 0.9 * k)
        p.drawEllipse(self._ripple_at, rr, rr)

    def _paint_content(self, p: QPainter, r: QRectF) -> None:
        pal = ft.CURRENT
        on = self.isEnabled()
        checked = self.isCheckable() and self.isChecked()
        if self.primary:
            col = _c(pal.on_accent) if on else _c(pal.text_disabled)
            if on and not pal.dark:
                col = QColor(255, 255, 255)
        elif not on:
            col = _c(pal.text_disabled)
        elif checked:
            col = QColor(pal.accent)
        else:
            col = _c(pal.text)
        p.setFont(self._font)
        fm = QFontMetrics(self._font)
        text = self.text()
        tw = fm.horizontalAdvance(text) if text else 0
        isz = 17.0 * self._iconk.x * (1 - (1 - self._press.x) * 0.6)
        gap = 6 if (self._icon and text) else 0
        total = tw + (17 + gap if self._icon else 0)
        x = r.center().x() - total / 2
        cy = r.center().y()
        if self._icon:
            draw_icon(p, self._icon, QPointF(x + 8.5, cy), isz, col, weight=1.9 if self.primary else 1.55)
            x += 17 + gap
        if text:
            p.setPen(col)
            p.drawText(QRectF(x, r.top(), tw + 2, r.height()), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), text)
        if checked:  # mode-on dot
            p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor(pal.accent))
            p.drawEllipse(QPointF(r.center().x(), r.bottom() - 2.5), 2.0, 2.0)

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        base = self.pill_rect()
        sq = self._press.x
        c = base.center()
        sx, sy = 1 - (1 - sq) * 0.7, 1 - (1 - sq) * 1.3
        r = QRectF(c.x() - base.width() * sx / 2, c.y() - base.height() * sy / 2, base.width() * sx, base.height() * sy)
        if self.primary:
            self._paint_primary(p, r)
        else:
            self._paint_secondary(p, r)
        self._paint_content(p, r)
        if self.hasFocus() and getattr(self, "_kbd_focus", False):
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(ft.CURRENT.accent), 1.4))
            p.drawPath(self._pill_path(r.adjusted(-2, -2, 2, 2)))
        p.end()
