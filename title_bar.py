# -*- coding: utf-8 -*-
"""抖音视频下载器 — frameless dark title bar (adapted from Flash Music title_bar.py).

Brand mark shown once, vector ─ □ ✕ window buttons, drag to move
(native system move => Aero snap still works), double-click to maximize.
"""

from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QLinearGradient, QMouseEvent, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QHBoxLayout, QLabel, QWidget

from glass_button import draw_icon


class BrandMark(QWidget):
    """Gradient glass tile with a download glyph."""

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setFixedSize(22, 22)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        r = QRectF(1, 1, 20, 20)
        g = QLinearGradient(r.topLeft(), r.bottomRight())
        g.setColorAt(0.0, QColor(34, 211, 238))
        g.setColorAt(0.5, QColor(99, 102, 241))
        g.setColorAt(1.0, QColor(168, 85, 247))
        p.setPen(QPen(QColor(255, 255, 255, 60), 1.0))
        p.setBrush(g)
        p.drawRoundedRect(r, 6.5, 6.5)
        sheen = QLinearGradient(0, r.top(), 0, r.center().y())
        sheen.setColorAt(0.0, QColor(255, 255, 255, 110))
        sheen.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(sheen)
        p.drawRoundedRect(QRectF(3, 2, 16, 9), 5, 5)
        draw_icon(p, "download", QPointF(11, 11.3), 14.0, QColor(255, 255, 255), weight=2.4)
        p.end()


class WindowButton(QAbstractButton):
    """Minimal vector window control (─ □ ✕)."""

    def __init__(self, icon: str, danger: bool = False, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self._icon = icon
        self._danger = danger
        self.setFixedSize(40, 28)
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

    def set_icon(self, name: str) -> None:
        self._icon = name
        self.update()

    def icon_name(self) -> str:
        return self._icon

    def enterEvent(self, e) -> None:  # noqa: N802
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e) -> None:  # noqa: N802
        self.update()
        super().leaveEvent(e)

    def paintEvent(self, _e) -> None:  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        hover = self.underMouse()
        if hover:
            p.setPen(Qt.PenStyle.NoPen)
            if self._danger:
                p.setBrush(QColor(244, 63, 94, 235 if self.isDown() else 210))
            else:
                p.setBrush(QColor(30, 41, 59, 200 if self.isDown() else 150))
            p.drawRoundedRect(QRectF(self.rect()).adjusted(1, 1, -1, -1), 10, 10)
        col = QColor(255, 255, 255) if hover else QColor(139, 155, 184)
        draw_icon(p, self._icon, QPointF(self.width() / 2, self.height() / 2), 15.0, col, weight=1.5)
        p.end()


class TitleBar(QWidget):
    """Custom title bar matching #0b1220 neon chrome."""

    minimize_requested = Signal()
    maximize_requested = Signal()
    close_requested = Signal()

    def __init__(self, title: str, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("titleBar")
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setFixedHeight(44)
        self.setMouseTracking(True)

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 0, 8, 0)
        lay.setSpacing(8)

        self.mark = BrandMark(self)
        lay.addWidget(self.mark)
        self.lbl_brand = QLabel(title)
        self.lbl_brand.setObjectName("titleBarBrand")
        self.lbl_brand.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        lay.addWidget(self.lbl_brand)
        lay.addStretch(1)

        self.btn_min = WindowButton("win_min", parent=self)
        self.btn_min.setToolTip("最小化")
        self.btn_min.clicked.connect(self.minimize_requested.emit)
        self.btn_max = WindowButton("win_max", parent=self)
        self.btn_max.setToolTip("最大化")
        self.btn_max.clicked.connect(self.maximize_requested.emit)
        self.btn_close = WindowButton("win_close", danger=True, parent=self)
        self.btn_close.setToolTip("关闭")
        self.btn_close.clicked.connect(self.close_requested.emit)
        lay.addSpacing(2)
        for b in (self.btn_min, self.btn_max, self.btn_close):
            lay.addWidget(b)
            lay.setSpacing(4)

    def set_maximized_state(self, maximized: bool) -> None:
        self.btn_max.set_icon("win_restore" if maximized else "win_max")
        self.btn_max.setToolTip("还原" if maximized else "最大化")

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            child = self.childAt(event.position().toPoint())
            if not isinstance(child, QAbstractButton):
                handle = self.window().windowHandle()
                if handle is not None and handle.startSystemMove():
                    event.accept()
                    return
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            child = self.childAt(event.position().toPoint())
            if not isinstance(child, QAbstractButton):
                self.maximize_requested.emit()
                event.accept()
                return
        super().mouseDoubleClickEvent(event)
