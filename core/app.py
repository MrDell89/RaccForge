"""
Application bootstrap — initializes services and launches the main window.
"""
from __future__ import annotations
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication, QSplashScreen
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPixmap, QPainter, QColor, QFont

from raccforge.core.registry import registry
from raccforge.core.plugin_manager import PluginManager
from raccforge.widgets.definitions.catalog import build_catalog


def _make_splash(app: QApplication) -> QSplashScreen:
    pix = QPixmap(480, 280)
    pix.fill(QColor("#1E1E1E"))
    painter = QPainter(pix)
    painter.setPen(QColor("#CCCCCC"))
    title_font = QFont("Arial", 28, QFont.Weight.Bold)
    painter.setFont(title_font)
    painter.drawText(pix.rect(), Qt.AlignmentFlag.AlignCenter, "RaccForge")
    sub_font = QFont("Arial", 12)
    painter.setFont(sub_font)
    painter.setPen(QColor("#888888"))
    from PySide6.QtCore import QRect
    painter.drawText(QRect(0, 160, 480, 40), Qt.AlignmentFlag.AlignCenter,
                     "Python UI Designer")
    painter.end()

    # Try to overlay the logo if it exists
    logo_path = Path(__file__).parent.parent.parent / "RaccForge.ico"
    if not logo_path.exists():
        logo_path = Path(__file__).parent.parent / "resources" / "icons" / "logo.png"
    if logo_path.exists():
        logo = QPixmap(str(logo_path)).scaled(80, 80, Qt.AspectRatioMode.KeepAspectRatio,
                                               Qt.TransformationMode.SmoothTransformation)
        final = QPixmap(pix.width(), pix.height())
        final.fill(Qt.GlobalColor.transparent)
        p2 = QPainter(final)
        p2.drawPixmap(0, 0, pix)
        p2.drawPixmap(200, 30, logo)
        p2.end()
        pix = final

    return QSplashScreen(pix)


def bootstrap_services():
    """Register all built-in services in the global registry."""
    # Register widget catalog
    catalog = build_catalog()
    for defn in catalog.values():
        registry.register_widget(defn)

    # Register exporters
    from raccforge.exporters.pyside6_exporter import PySide6Exporter
    from raccforge.exporters.pyqt6_exporter import PyQt6Exporter
    from raccforge.exporters.tkinter_exporter import TkinterExporter
    from raccforge.exporters.customtkinter_exporter import CustomTkinterExporter

    registry.register_exporter("pyside6", PySide6Exporter)
    registry.register_exporter("pyqt6", PyQt6Exporter)
    registry.register_exporter("tkinter", TkinterExporter)
    registry.register_exporter("customtkinter", CustomTkinterExporter)

    # Discover plugins
    plugin_manager = PluginManager()
    plugin_manager.discover()
    registry.plugins = plugin_manager

    # Apply plugin widgets and exporters
    for plugin in plugin_manager.list_plugins():
        for defn in plugin.get_widget_definitions():
            registry.register_widget(defn)
        for fw, exporter_cls in plugin.get_exporters().items():
            registry.register_exporter(fw, exporter_cls)


def run():
    app = QApplication(sys.argv)
    app.setApplicationName("RaccForge")
    app.setApplicationVersion("0.1.0")
    app.setOrganizationName("RaccForge")

    # Splash screen
    splash = _make_splash(app)
    splash.show()
    app.processEvents()

    # Bootstrap
    bootstrap_services()

    # Main window
    from raccforge.views.main_window import MainWindow
    window = MainWindow()

    QTimer.singleShot(1200, lambda: (splash.finish(window), window.show()))

    sys.exit(app.exec())
