# -*- coding: utf-8 -*-
"""抖音视频下载器 — Apple-style liquid-glass buttons (adapted from Flash Music glass_button.py).

* Vector icons drawn with QPainterPath (SF Symbols-like), crisp at any DPI.
* Secondary pills: faint glass at rest; on hover a frosted glass blob grows
  from the cursor with a springy overshoot and a wobbling (gooey) edge, a
  specular highlight follows the mouse, the icon springs up ~1.08.
* Press: squish to ~0.94 + ripple.  Leave: blob melts back.
* Primary pill: cyan→indigo→violet gradient glass with top sheen + soft glow.
A per-button timer runs only while something is animating.
"""

from __future__ import annotations

import math
import time
from typing import Optional

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, QTimer
from PySide6.QtGui import (
    QColor, QFont, QFontMetrics, QIcon, QLinearGradient, QPainter, QPainterPath,
    QPen, QPixmap, QRadialGradient,
)
from PySide6.QtWidgets import QAbstractButton, QSizePolicy, QWidget

ICON = QColor(226, 232, 240, 225)
ICON_HOVER = QColor(255, 255, 255)
TEXT_DISABLED = QColor(148, 163, 184, 95)
ACCENT = QColor(103, 232, 249)


# --------------------------------------------------------------------------
# icons (24x24 design grid)
# --------------------------------------------------------------------------

def _tri(path: QPainterPath, pts) -> None:
    path.moveTo(*pts[0])
    for p in pts[1:]:
        path.lineTo(*p)
    path.closeSubpath()


def _folder(stroke: QPainterPath) -> None:
    stroke.moveTo(3.5, 8.0)
    stroke.lineTo(3.5, 6.6)
    stroke.quadTo(3.5, 5.0, 5.1, 5.0)
    stroke.lineTo(9.0, 5.0)
    stroke.lineTo(11.0, 7.2)
    stroke.lineTo(18.9, 7.2)
    stroke.quadTo(20.5, 7.2, 20.5, 8.8)
    stroke.lineTo(20.5, 17.4)
    stroke.quadTo(20.5, 19.0, 18.9, 19.0)
    stroke.lineTo(5.1, 19.0)
    stroke.quadTo(3.5, 19.0, 3.5, 17.4)
    stroke.closeSubpath()
    stroke.moveTo(3.5, 10.0)
    stroke.lineTo(20.5, 10.0)


def icon_paths(name: str) -> tuple[QPainterPath, QPainterPath]:
    """Return (fill_path, stroke_path) in 24x24 units."""
    fill, stroke = QPainterPath(), QPainterPath()
    if name == "gear":
        n, ro, ri = 8, 9.3, 7.2
        for i in range(n * 4):
            th = (i / (n * 4)) * math.tau - math.pi / 2
            r = ro if (i % 4) in (1, 2) else ri
            x, y = 12 + math.cos(th) * r, 12 + math.sin(th) * r
            stroke.moveTo(x, y) if i == 0 else stroke.lineTo(x, y)
        stroke.closeSubpath()
        stroke.addEllipse(QPointF(12, 12), 3.0, 3.0)
    elif name == "paste":
        stroke.addRoundedRect(QRectF(5.0, 4.8, 14.0, 16.2), 2.6, 2.6)
        fill.addRoundedRect(QRectF(8.8, 2.9, 6.4, 3.8), 1.5, 1.5)
        stroke.moveTo(8.8, 11.2); stroke.lineTo(15.2, 11.2)
        stroke.moveTo(8.8, 15.0); stroke.lineTo(13.0, 15.0)
    elif name == "play_rect":
        stroke.addRoundedRect(QRectF(3.0, 5.0, 18.0, 14.0), 3.4, 3.4)
        _tri(fill, [(10.2, 9.1), (15.4, 12.0), (10.2, 14.9)])
    elif name == "viewfinder":
        for (x, y, dx, dy) in ((3.5, 3.5, 1, 1), (20.5, 3.5, -1, 1),
                               (3.5, 20.5, 1, -1), (20.5, 20.5, -1, -1)):
            stroke.moveTo(x, y + dy * 4.5)
            stroke.lineTo(x, y + dy * 1.6)
            stroke.quadTo(x, y, x + dx * 1.6, y)
            stroke.lineTo(x + dx * 4.5, y)
        stroke.addEllipse(QPointF(11.3, 11.3), 3.6, 3.6)
        stroke.moveTo(13.9, 13.9); stroke.lineTo(16.4, 16.4)
    elif name == "folder":
        _folder(stroke)
    elif name == "folder_plus":
        _folder(stroke)
        stroke.moveTo(12.0, 12.0); stroke.lineTo(12.0, 17.0)
        stroke.moveTo(9.5, 14.5); stroke.lineTo(14.5, 14.5)
    elif name == "download":
        stroke.moveTo(12.0, 3.8); stroke.lineTo(12.0, 14.6)
        stroke.moveTo(7.4, 10.2); stroke.lineTo(12.0, 14.8); stroke.lineTo(16.6, 10.2)
        stroke.moveTo(4.2, 15.2); stroke.lineTo(4.2, 17.6)
        stroke.quadTo(4.2, 20.0, 6.6, 20.0); stroke.lineTo(17.4, 20.0)
        stroke.quadTo(19.8, 20.0, 19.8, 17.6); stroke.lineTo(19.8, 15.2)
    elif name == "pause":
        fill.addRoundedRect(QRectF(7.0, 5.4, 3.4, 13.2), 1.2, 1.2)
        fill.addRoundedRect(QRectF(13.6, 5.4, 3.4, 13.2), 1.2, 1.2)
    elif name == "link":
        stroke.moveTo(10.6, 13.4)
        stroke.quadTo(12.2, 15.2, 14.4, 13.4); stroke.lineTo(17.6, 10.2)
        stroke.quadTo(19.6, 7.8, 17.4, 5.8); stroke.quadTo(15.2, 4.0, 13.2, 6.0)
        stroke.lineTo(12.0, 7.2)
        stroke.moveTo(13.4, 10.6)
        stroke.quadTo(11.8, 8.8, 9.6, 10.6); stroke.lineTo(6.4, 13.8)
        stroke.quadTo(4.4, 16.2, 6.6, 18.2); stroke.quadTo(8.8, 20.0, 10.8, 18.0)
        stroke.lineTo(12.0, 16.8)
    elif name == "clock":
        stroke.addEllipse(QPointF(12, 12), 8.2, 8.2)
        stroke.moveTo(12, 7.6); stroke.lineTo(12, 12.2); stroke.lineTo(15.0, 14.0)
    elif name == "chevron_down":
        stroke.moveTo(7.0, 9.8); stroke.lineTo(12.0, 14.6); stroke.lineTo(17.0, 9.8)
    elif name == "win_min":
        stroke.moveTo(6.5, 12.0); stroke.lineTo(17.5, 12.0)
    elif name == "win_max":
        stroke.addRoundedRect(QRectF(6.5, 6.5, 11.0, 11.0), 2.2, 2.2)
    elif name == "win_restore":
        stroke.addRoundedRect(QRectF(6.0, 8.8, 9.2, 9.2), 2.0, 2.0)
        stroke.moveTo(9.0, 6.0); stroke.lineTo(16.0, 6.0)
        stroke.quadTo(18.0, 6.0, 18.0, 8.0); stroke.lineTo(18.0, 15.0)
    elif name == "win_close":
        stroke.moveTo(7.0, 7.0); stroke.lineTo(17.0, 17.0)
        stroke.moveTo(17.0, 7.0); stroke.lineTo(7.0, 17.0)
    # ---- added for the UI-style switch / Fluent window ----
    elif name == "ui_switch":  # paintpalette — "switch interface style"
        stroke.moveTo(12.0, 3.8)
        stroke.cubicTo(7.2, 3.8, 3.8, 7.4, 3.8, 12.0)
        stroke.cubicTo(3.8, 16.6, 7.4, 20.2, 12.0, 20.2)
        stroke.cubicTo(13.4, 20.2, 14.0, 19.2, 13.5, 18.1)
        stroke.cubicTo(13.0, 16.8, 13.8, 15.6, 15.3, 15.6)
        stroke.lineTo(16.6, 15.6)
        stroke.cubicTo(18.7, 15.6, 20.2, 14.1, 20.2, 12.0)
        stroke.cubicTo(20.2, 7.4, 16.6, 3.8, 12.0, 3.8)
        stroke.closeSubpath()
        for cx, cy in ((7.9, 11.6), (10.0, 7.9), (14.2, 7.9), (16.6, 11.0)):
            fill.addEllipse(QPointF(cx, cy), 1.05, 1.05)
    elif name == "reset":  # arrow.counterclockwise
        stroke.arcMoveTo(QRectF(5.0, 5.0, 14.0, 14.0), 150)
        stroke.arcTo(QRectF(5.0, 5.0, 14.0, 14.0), 150, -300)
        stroke.moveTo(5.2, 6.0); stroke.lineTo(5.8, 9.6); stroke.lineTo(9.3, 8.9)
    elif name == "checkmark":
        stroke.moveTo(5.5, 12.5); stroke.lineTo(10.0, 17.0); stroke.lineTo(18.5, 7.5)
    elif name == "search":
        stroke.addEllipse(QPointF(10.6, 10.6), 5.6, 5.6)
        stroke.moveTo(14.8, 14.8); stroke.lineTo(19.5, 19.5)
    elif name == "arrow_left":
        stroke.moveTo(19.0, 12.0); stroke.lineTo(5.5, 12.0)
        stroke.moveTo(11.0, 6.5); stroke.lineTo(5.5, 12.0); stroke.lineTo(11.0, 17.5)
    elif name == "hamburger":
        for y in (7.0, 12.0, 17.0):
            stroke.moveTo(4.5, y); stroke.lineTo(19.5, y)
    elif name == "external":
        stroke.moveTo(13.5, 4.5); stroke.lineTo(19.5, 4.5); stroke.lineTo(19.5, 10.5)
        stroke.moveTo(19.5, 4.5); stroke.lineTo(11.0, 13.0)
        stroke.moveTo(17.5, 14.0); stroke.lineTo(17.5, 17.5)
        stroke.quadTo(17.5, 19.5, 15.5, 19.5); stroke.lineTo(6.5, 19.5)
        stroke.quadTo(4.5, 19.5, 4.5, 17.5); stroke.lineTo(4.5, 8.5)
        stroke.quadTo(4.5, 6.5, 6.5, 6.5); stroke.lineTo(10.0, 6.5)
    return fill, stroke


def draw_icon(p: QPainter, name: str, center: QPointF, size: float, color: QColor,
              weight: float = 1.8) -> None:
    fill, stroke = icon_paths(name)
    p.save()
    p.translate(center)
    s = size / 24.0
    p.scale(s, s)
    p.translate(-12.0, -12.0)
    if not fill.isEmpty():
        pen = QPen(color, 1.6)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(color)
        p.drawPath(fill)
    if not stroke.isEmpty():
        pen = QPen(color, weight)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(stroke)
    p.restore()


def icon_pixmap(name: str, size: int = 18, color: QColor = QColor(139, 155, 184),
                dpr: float = 2.0) -> QIcon:
    pm = QPixmap(int(size * dpr), int(size * dpr))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    draw_icon(p, name, QPointF(size / 2, size / 2), size * 0.92, color)
    p.end()
    return QIcon(pm)


# --------------------------------------------------------------------------
# spring helper
# --------------------------------------------------------------------------

class _Spring:
    __slots__ = ("x", "v", "target", "k", "c")

    def __init__(self, x: float = 0.0, k: float = 240.0, c: float = 15.0) -> None:
        self.x = x
        self.v = 0.0
        self.target = x
        self.k, self.c = k, c

    def step(self, dt: float) -> None:
        a = self.k * (self.target - self.x) - self.c * self.v
        self.v += a * dt
        self.x += self.v * dt

    @property
    def settled(self) -> bool:
        return abs(self.target - self.x) < 0.002 and abs(self.v) < 0.01


class _Animated:
    """Shared spring/timer plumbing for glass widgets."""

    def _init_anim(self) -> None:
        self._blob = _Spring(0.0, k=230.0, c=13.0)
        self._iconk = _Spring(1.0, k=320.0, c=16.0)
        self._press = _Spring(1.0, k=420.0, c=20.0)
        c = QPointF(self.width() / 2, self.height() / 2)
        self._origin = QPointF(c)
        self._mouse = QPointF(c)
        self._hl = QPointF(c)
        self._ripple = -1.0
        self._ripple_at = QPointF(c)
        self._t = 0.0
        self._last = time.perf_counter()
        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)

    def _kick(self) -> None:
        if not self._timer.isActive():
            self._last = time.perf_counter()
            self._timer.start()

    def _tick(self) -> None:
        now = time.perf_counter()
        dt = min(max(now - self._last, 0.001), 1 / 30)
        self._last = now
        self.advance(dt)
        busy = not (self._blob.settled and self._iconk.settled and self._press.settled) \
            or self._ripple >= 0 or self.underMouse()
        self.update()
        if not busy:
            self._timer.stop()

    def advance(self, dt: float) -> None:
        self._t += dt
        for s in (self._blob, self._iconk, self._press):
            s.step(dt)
        k = min(1.0, dt * 14.0)
        self._hl = QPointF(self._hl.x() + (self._mouse.x() - self._hl.x()) * k,
                           self._hl.y() + (self._mouse.y() - self._hl.y()) * k)
        if self._ripple >= 0:
            self._ripple += dt / 0.45
            if self._ripple >= 1.0:
                self._ripple = -1.0

    def reset_hover(self) -> None:
        for s, v in ((self._blob, 0.0), (self._iconk, 1.0), (self._press, 1.0)):
            s.x = s.target = v
            s.v = 0.0
        self._ripple = -1.0
        self.update()

    def _blob_path(self, c: QPointF, rx: float, ry: float, wobble: float) -> QPainterPath:
        path = QPainterPath()
        n = 64
        t = self._t
        for i in range(n + 1):
            th = i / n * math.tau
            k = 1.0 + wobble * (0.055 * math.sin(3 * th + t * 5.0)
                                + 0.035 * math.sin(5 * th - t * 3.7)
                                + 0.02 * math.sin(2 * th + t * 2.3))
            x = c.x() + math.cos(th) * rx * k
            y = c.y() + math.sin(th) * ry * k
            path.moveTo(x, y) if i == 0 else path.lineTo(x, y)
        path.closeSubpath()
        return path

    def _paint_ripple(self, p: QPainter, R: float) -> None:
        if self._ripple < 0:
            return
        k = self._ripple
        p.setPen(QPen(QColor(255, 255, 255, int(100 * (1 - k))), 1.4))
        p.setBrush(QColor(255, 255, 255, int(26 * (1 - k))))
        p.drawEllipse(self._ripple_at, R * (0.3 + 0.9 * k), R * (0.3 + 0.9 * k))


# --------------------------------------------------------------------------
# pill button (icon + text)
# --------------------------------------------------------------------------

class GlassPill(_Animated, QAbstractButton):
    """Liquid-glass pill button with an SF-Symbols-like icon and label.

    Size is fixed (computed from the widest label it may ever show) so rows
    never reflow or overlap.  primary=True gives the gradient glass pill.
    """

    HEIGHT = 36

    def __init__(self, text: str, icon: str = "", primary: bool = False,
                 labels: tuple = (), parent: Optional[QWidget] = None) -> None:
        QAbstractButton.__init__(self, parent)
        self._icon = icon
        self.primary = primary
        self.setText(text)
        self._glow = 6 if primary else 0
        f = QFont(self.font())
        f.setPixelSize(13)
        if primary:
            f.setWeight(QFont.Weight.DemiBold)
        self._font = f
        fm = QFontMetrics(f)
        widest = max(fm.horizontalAdvance(s) for s in (text,) + tuple(labels))
        w = widest + (18 + 7 if icon else 0) + 2 * 16 + 2 * self._glow
        self.setFixedSize(int(w), self.HEIGHT + 2 * self._glow)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self._init_anim()

    # ---- API ----
    def set_icon(self, name: str) -> None:
        if name != self._icon:
            self._icon = name
            self.update()

    def icon_name(self) -> str:
        return self._icon

    def sizeHint(self) -> QSize:  # noqa: N802
        return self.size()

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.size()

    def setText(self, text: str) -> None:  # noqa: N802
        super().setText(text)
        self.update()

    def pill_rect(self) -> QRectF:
        g = self._glow
        return QRectF(g + 0.5, g + 0.5, self.width() - 2 * g - 1, self.height() - 2 * g - 1)

    # ---- events ----
    def enterEvent(self, e) -> None:  # noqa: N802
        pos = e.position() if hasattr(e, "position") else QPointF(self.width() / 2, self.height() / 2)
        self._origin = QPointF(pos)
        self._mouse = QPointF(pos)
        self._hl = QPointF(pos)
        if self._blob.x < 0.05:
            self._blob.x = 0.0
        if self.isEnabled():
            self._blob.target = 1.0
            self._iconk.target = 1.08
        self._kick()
        super().enterEvent(e)

    def leaveEvent(self, e) -> None:  # noqa: N802
        self._blob.target = 0.0
        self._iconk.target = 1.0
        self._press.target = 1.0
        self._mouse = QPointF(self.width() / 2, self.height() / 2)
        self._kick()
        super().leaveEvent(e)

    def mouseMoveEvent(self, e) -> None:  # noqa: N802
        self._mouse = QPointF(e.position())
        self._kick()
        super().mouseMoveEvent(e)

    def mousePressEvent(self, e) -> None:  # noqa: N802
        if e.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self._press.target = 0.94
            self._ripple = 0.0
            self._ripple_at = QPointF(e.position())
            self._kick()
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e) -> None:  # noqa: N802
        self._press.target = 1.0
        self._press.v += 1.8
        self._kick()
        super().mouseReleaseEvent(e)

    def focusInEvent(self, e) -> None:  # noqa: N802
        # focus ring only for keyboard navigation (Tab / Shift+Tab)
        self._kbd_focus = e.reason() in (Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason)
        super().focusInEvent(e)
        self.update()

    def focusOutEvent(self, e) -> None:  # noqa: N802
        self._kbd_focus = False
        super().focusOutEvent(e)
        self.update()

    def changeEvent(self, e) -> None:  # noqa: N802
        super().changeEvent(e)
        from PySide6.QtCore import QEvent
        if e.type() == QEvent.Type.EnabledChange:
            if not self.isEnabled():
                self.reset_hover()
            elif self.underMouse():
                self._blob.target = 1.0
                self._kick()
            self.update()

    # ---- painting ----
    def _pill_path(self, r: QRectF) -> QPainterPath:
        path = QPainterPath()
        rad = r.height() / 2
        path.addRoundedRect(r, rad, rad)
        return path

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        base = self.pill_rect()
        sq = self._press.x
        # squish around the centre (slightly more vertically: jelly feel)
        c = base.center()
        sx, sy = 1 - (1 - sq) * 0.7, 1 - (1 - sq) * 1.3
        r = QRectF(c.x() - base.width() * sx / 2, c.y() - base.height() * sy / 2,
                   base.width() * sx, base.height() * sy)
        if self.primary:
            self._paint_primary(p, r)
        else:
            self._paint_secondary(p, r)
        self._paint_content(p, r)
        if self.hasFocus() and getattr(self, '_kbd_focus', False):
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(103, 232, 249, 160), 1.2))
            p.drawPath(self._pill_path(r.adjusted(-2, -2, 2, 2)))
        p.end()

    def _paint_secondary(self, p: QPainter, r: QRectF) -> None:
        on = self.isEnabled()
        pill = self._pill_path(r)
        # faint glass at rest — no hard outline
        g = QLinearGradient(0, r.top(), 0, r.bottom())
        g.setColorAt(0.0, QColor(255, 255, 255, 16 if on else 7))
        g.setColorAt(1.0, QColor(255, 255, 255, 6 if on else 3))
        p.setBrush(g)
        p.setPen(QPen(QColor(148, 163, 184, 38 if on else 18), 1.0))
        p.drawPath(pill)
        b = max(0.0, self._blob.x)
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
            p.save()
            p.setClipPath(pill)
            alpha = min(1.0, b)
            rg = QRadialGradient(bc.x(), bc.y() - ry * 0.4, max(rx, ry) * 1.2)
            rg.setColorAt(0.0, QColor(255, 255, 255, int(48 * alpha)))
            rg.setColorAt(0.55, QColor(165, 243, 252, int(26 * alpha)))
            rg.setColorAt(1.0, QColor(167, 139, 250, int(22 * alpha)))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(rg)
            p.drawPath(blob)
            hl = QRadialGradient(self._hl, r.height() * 1.1)
            hl.setColorAt(0.0, QColor(255, 255, 255, int(46 * alpha)))
            hl.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.setBrush(hl)
            p.drawEllipse(self._hl, r.height() * 1.1, r.height() * 1.1)
            sheen = QLinearGradient(0, r.top(), 0, r.center().y())
            sheen.setColorAt(0.0, QColor(255, 255, 255, int(30 * alpha)))
            sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.setBrush(sheen)
            p.drawRect(QRectF(r.left(), r.top(), r.width(), r.height() / 2))
            p.restore()
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(165, 243, 252, int(70 * alpha)), 1.0))
            p.drawPath(pill)
        p.save()
        p.setClipPath(pill)
        self._paint_ripple(p, r.width() * 0.5)
        p.restore()

    def _paint_primary(self, p: QPainter, r: QRectF) -> None:
        on = self.isEnabled()
        b = max(0.0, self._blob.x)
        rad = r.height() / 2
        if on:  # soft outer glow
            for i, a in enumerate((26, 18, 10)):
                k = 2 + i * 2
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(QColor(129, 140, 248, int(a * (1 + 0.6 * b))))
                p.drawRoundedRect(r.adjusted(-k, -k + 1.5, k, k + 1.5), rad + k, rad + k)
        pill = self._pill_path(r)
        g = QLinearGradient(r.topLeft(), r.bottomRight())
        if on:
            lift = int(18 * b)
            g.setColorAt(0.0, QColor(min(255, 34 + lift), 211, 238))
            g.setColorAt(0.5, QColor(99 + lift, 102 + lift, 241))
            g.setColorAt(1.0, QColor(168, 85 + lift, 247))
        else:
            g.setColorAt(0.0, QColor(34, 211, 238, 60))
            g.setColorAt(1.0, QColor(139, 92, 246, 60))
        p.setBrush(g)
        p.setPen(QPen(QColor(255, 255, 255, 70 if on else 25), 1.0))
        p.drawPath(pill)
        p.save()
        p.setClipPath(pill)
        sheen = QLinearGradient(0, r.top(), 0, r.top() + r.height() * 0.55)
        sheen.setColorAt(0.0, QColor(255, 255, 255, 110 if on else 30))
        sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(sheen)
        p.drawRoundedRect(QRectF(r.left() + 3, r.top() + 1.5, r.width() - 6, r.height() * 0.5),
                          rad * 0.8, rad * 0.8)
        if on:
            shade = QLinearGradient(0, r.center().y(), 0, r.bottom())
            shade.setColorAt(0.0, QColor(30, 10, 60, 0))
            shade.setColorAt(1.0, QColor(30, 10, 60, 60))
            p.setBrush(shade)
            p.drawRect(QRectF(r.left(), r.center().y(), r.width(), r.height() / 2))
        if b > 0.02:
            hl = QRadialGradient(self._hl, r.height() * 1.2)
            hl.setColorAt(0.0, QColor(255, 255, 255, int(60 * min(1.0, b))))
            hl.setColorAt(1.0, QColor(255, 255, 255, 0))
            p.setBrush(hl)
            p.drawEllipse(self._hl, r.height() * 1.2, r.height() * 1.2)
        self._paint_ripple(p, r.width() * 0.5)
        p.restore()

    def _paint_content(self, p: QPainter, r: QRectF) -> None:
        on = self.isEnabled()
        if self.primary:
            col = QColor(255, 255, 255) if on else QColor(226, 232, 240, 110)
        else:
            col = (ICON_HOVER if self._blob.x > 0.3 else ICON) if on else TEXT_DISABLED
        p.setFont(self._font)
        fm = QFontMetrics(self._font)
        text = self.text()
        tw = fm.horizontalAdvance(text)
        isz = 17.0 * self._iconk.x * (1 - (1 - self._press.x) * 0.6)
        gap = 7 if self._icon else 0
        total = tw + (18 + gap if self._icon else 0)
        x = r.center().x() - total / 2
        cy = r.center().y()
        if self._icon:
            draw_icon(p, self._icon, QPointF(x + 9, cy), isz, col,
                      weight=2.0 if self.primary else 1.8)
            x += 18 + gap
        p.setPen(col)
        p.drawText(QRectF(x, r.top(), tw + 2, r.height()),
                   int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), text)
