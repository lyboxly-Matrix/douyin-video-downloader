# -*- coding: utf-8 -*-
"""Windows 11 system backdrop (Mica / Acrylic) + system accent colour helpers.

All functions are no-ops (returning False / defaults) on non-Windows or pre-Windows-11 systems,
so the Fluent window can fall back to a painted solid background.
"""
from __future__ import annotations

import sys

IS_WIN = sys.platform == "win32"
BUILD = sys.getwindowsversion().build if IS_WIN else 0
WIN11 = BUILD >= 22000

DWMWA_USE_IMMERSIVE_DARK_MODE = 20
DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWA_BORDER_COLOR = 34
DWMWA_SYSTEMBACKDROP_TYPE = 38
DWMWA_MICA_EFFECT = 1029          # undocumented, Windows 11 21H2 (build < 22621)
DWMSBT = {"none": 1, "mica": 2, "acrylic": 3, "acrylic_thin": 3, "tabbed": 4}

if IS_WIN:
    import ctypes
    from ctypes import wintypes

    class _MARGINS(ctypes.Structure):
        _fields_ = [("l", ctypes.c_int), ("r", ctypes.c_int), ("t", ctypes.c_int), ("b", ctypes.c_int)]

    _dwm = ctypes.windll.dwmapi
    _dwm.DwmSetWindowAttribute.argtypes = [wintypes.HWND, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD]
    _dwm.DwmSetWindowAttribute.restype = ctypes.c_long
    _dwm.DwmExtendFrameIntoClientArea.argtypes = [wintypes.HWND, ctypes.c_void_p]
    _dwm.DwmExtendFrameIntoClientArea.restype = ctypes.c_long


def _set(hwnd: int, attr: int, value: int) -> bool:
    v = ctypes.c_int(value)
    return _dwm.DwmSetWindowAttribute(wintypes.HWND(hwnd), attr, ctypes.byref(v), ctypes.sizeof(v)) == 0


def _frame_changed(hwnd: int) -> None:
    # SWP_NOSIZE|SWP_NOMOVE|SWP_NOZORDER|SWP_NOACTIVATE|SWP_FRAMECHANGED
    ctypes.windll.user32.SetWindowPos(wintypes.HWND(hwnd), None, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0004 | 0x0010 | 0x0020)


def round_corners(hwnd: int, small: bool = False) -> bool:
    """Ask DWM to round a (popup) window's corners; Windows 11 then also draws its native border."""
    if not (IS_WIN and WIN11):
        return False
    try:
        return _set(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, 3 if small else 2)
    except Exception:
        return False


def supported() -> bool:
    """Translucent window backdrops: Acrylic needs Windows 10 1803+, Mica needs Windows 11."""
    return IS_WIN and BUILD >= 17134


# SetWindowCompositionAttribute accent (undocumented but stable since Windows 10 1803).
ACCENT_DISABLED = 0
ACCENT_ENABLE_BLURBEHIND = 3  # renders black on current Windows 11 builds - not used
ACCENT_ENABLE_ACRYLICBLURBEHIND = 4
WCA_ACCENT_POLICY = 19

# Acrylic tints, ARGB alpha + RGB (converted to the ABGR the API wants).
ACRYLIC_TINT = {
    ("acrylic", False): (0x48, 0xF3F3F3),
    ("acrylic_thin", False): (0x16, 0xF6F6F6),
    ("acrylic", True): (0x88, 0x202020),
    ("acrylic_thin", True): (0x50, 0x1C1C1C),
}

if IS_WIN:
    class _ACCENT_POLICY(ctypes.Structure):
        _fields_ = [("AccentState", ctypes.c_int), ("AccentFlags", ctypes.c_int),
                    ("GradientColor", ctypes.c_uint), ("AnimationId", ctypes.c_int)]

    class _WCA_DATA(ctypes.Structure):
        _fields_ = [("Attribute", ctypes.c_int), ("Data", ctypes.POINTER(_ACCENT_POLICY)), ("SizeOfData", ctypes.c_size_t)]


def _abgr(alpha: int, rgb: int) -> int:
    r, g, b = (rgb >> 16) & 0xFF, (rgb >> 8) & 0xFF, rgb & 0xFF
    return (alpha << 24) | (b << 16) | (g << 8) | r


def set_accent(hwnd: int, state: int, alpha: int = 0, rgb: int = 0) -> bool:
    try:
        fn = ctypes.windll.user32.SetWindowCompositionAttribute
    except AttributeError:
        return False
    policy = _ACCENT_POLICY(state, 2 if state else 0, _abgr(max(1, alpha), rgb) if state else 0, 0)
    data = _WCA_DATA(WCA_ACCENT_POLICY, ctypes.pointer(policy), ctypes.sizeof(policy))
    return bool(fn(wintypes.HWND(hwnd), ctypes.byref(data)))


def is_acrylic(material: str) -> bool:
    return material in ("acrylic", "acrylic_thin")


def apply(hwnd: int, material: str, dark: bool, tint_boost: int = 0, alpha_scale: float = 1.0) -> bool:
    """Apply backdrop `material` ('mica'|'acrylic'|'acrylic_thin'|'none'). True if a real backdrop is active.

    * acrylic / acrylic_thin: SetWindowCompositionAttribute(ACCENT_ENABLE_ACRYLICBLURBEHIND) with a
      tint - a strong blur of whatever is behind the window, and unlike the DWM system-backdrop
      Acrylic it stays blurred when the window is inactive and works on frameless windows.
    * mica: DWM system backdrop (Windows 11 only; a faint wallpaper tint by design).
    """
    if not IS_WIN:
        return False
    try:
        _set(hwnd, DWMWA_USE_IMMERSIVE_DARK_MODE, 1 if dark else 0)
        if WIN11:
            _set(hwnd, DWMWA_WINDOW_CORNER_PREFERENCE, 2)  # DWMWCP_ROUND
        if is_acrylic(material):
            if BUILD >= 22621:
                _set(hwnd, DWMWA_SYSTEMBACKDROP_TYPE, 1)
            _dwm.DwmExtendFrameIntoClientArea(wintypes.HWND(hwnd), ctypes.byref(_MARGINS(0, 0, 0, 0)))
            alpha, rgb = ACRYLIC_TINT[(material, dark)]
            # tint_boost: secondary windows (dialogs) sit over our own blurred window, so they get a
            # denser tint to read like the main window instead of a paler double blur.
            return set_accent(hwnd, ACCENT_ENABLE_ACRYLICBLURBEHIND, max(4, min(250, int(alpha * alpha_scale) + tint_boost)), rgb)
        set_accent(hwnd, ACCENT_DISABLED)
        if material == "none" or not WIN11:
            if BUILD >= 22621:
                _set(hwnd, DWMWA_SYSTEMBACKDROP_TYPE, 1)
            _dwm.DwmExtendFrameIntoClientArea(wintypes.HWND(hwnd), ctypes.byref(_MARGINS(0, 0, 0, 0)))
            return False
        _dwm.DwmExtendFrameIntoClientArea(wintypes.HWND(hwnd), ctypes.byref(_MARGINS(-1, -1, -1, -1)))
        if BUILD >= 22621:
            # Re-select the backdrop (none -> wanted) so DWM re-reads the light/dark choice;
            # setting the same type again is ignored and would keep a light Mica in dark mode.
            _set(hwnd, DWMWA_SYSTEMBACKDROP_TYPE, 1)
            ok = _set(hwnd, DWMWA_SYSTEMBACKDROP_TYPE, DWMSBT.get(material, 2))
            _frame_changed(hwnd)
            return ok
        return _set(hwnd, DWMWA_MICA_EFFECT, 1)  # 21H2 only knows the private Mica flag
    except Exception:  # pragma: no cover - defensive, never break the UI
        return False


def system_dark() -> bool | None:
    """Apps theme from the registry (None if unknown)."""
    if not IS_WIN:
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 0
    except OSError:
        return None


def accent_colors() -> tuple[str, str]:
    """(accent for light theme, accent for dark theme) from the user's Windows accent palette.

    AccentPalette holds 8 RGBA entries: Light3, Light2, Light1, Base, Dark1, Dark2, Dark3, (unused).
    Windows 11 uses Dark1 on light surfaces and Light2 on dark surfaces.
    """
    light, dark = "#0067C0", "#4CC2FF"
    if not IS_WIN:
        return light, dark
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\Accent") as k:
            pal = bytes(winreg.QueryValueEx(k, "AccentPalette")[0])
        if len(pal) >= 32:
            hexc = lambda i: "#%02X%02X%02X" % (pal[i * 4], pal[i * 4 + 1], pal[i * 4 + 2])
            light, dark = hexc(4), hexc(1)
    except OSError:
        pass
    return light, dark
