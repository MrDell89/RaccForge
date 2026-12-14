"""
Resource path helpers — resolves bundled assets (icons, themes, templates)
whether running from source or from a PyInstaller bundle.
"""
from __future__ import annotations
import sys
from pathlib import Path


def resource_root() -> Path:
    # PyInstaller sets sys._MEIPASS to the temp bundle dir
    base = getattr(sys, "_MEIPASS", None)
    if base:
        return Path(base) / "raccforge" / "resources"
    return Path(__file__).parent.parent / "resources"


def icon_path() -> Path | None:
    candidates = [
        resource_root() / "icons" / "RaccForge.ico",
        resource_root() / "icons" / "logo.png",
        Path(__file__).parent.parent.parent / "RaccForge.ico",
    ]
    for c in candidates:
        if c.exists():
            return c
    return None


def app_icon():
    """Return a QIcon for the application, or an empty QIcon."""
    from PySide6.QtGui import QIcon
    p = icon_path()
    return QIcon(str(p)) if p else QIcon()


def logo_pixmap(size: int = 128):
    """Return a scaled QPixmap of the logo for splash screens."""
    from PySide6.QtGui import QPixmap
    from PySide6.QtCore import Qt
    p = icon_path()
    if not p:
        return QPixmap()
    pix = QPixmap(str(p))
    if pix.isNull():
        return pix
    return pix.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio,
                      Qt.TransformationMode.SmoothTransformation)
