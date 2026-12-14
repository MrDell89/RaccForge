"""
Application bootstrap — initializes services and launches the main window
behind an animated splash screen (logo + progress bar).
"""
from __future__ import annotations
import sys
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QLabel, QProgressBar,
)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QColor, QPainter, QFont, QPixmap

from raccforge.core.registry import registry
from raccforge.core.plugin_manager import PluginManager
from raccforge.widgets.definitions.catalog import build_catalog
from raccforge.utils.resources import app_icon, logo_pixmap


class SplashScreen(QWidget):
    """Frameless splash with the RaccForge logo, a title and a progress bar."""

    def __init__(self):
        super().__init__(None, Qt.WindowType.FramelessWindowHint | Qt.WindowType.SplashScreen)
        self.setFixedSize(460, 320)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(8)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        logo = QLabel()
        pix = logo_pixmap(140)
        if not pix.isNull():
            logo.setPixmap(pix)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(logo)

        title = QLabel("RaccForge")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet("color: #E0AF68; font-size: 30px; font-weight: bold;")
        layout.addWidget(title)

        subtitle = QLabel("Diseñador visual de interfaces Python")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: #AAAAAA; font-size: 12px;")
        layout.addWidget(subtitle)

        layout.addSpacing(6)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedHeight(8)
        self.progress.setStyleSheet("""
            QProgressBar { background: #2A2A2A; border: none; border-radius: 4px; }
            QProgressBar::chunk { background: #E0AF68; border-radius: 4px; }
        """)
        layout.addWidget(self.progress)

        self.status = QLabel("Iniciando...")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status.setStyleSheet("color: #888888; font-size: 11px;")
        layout.addWidget(self.status)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setBrush(QColor("#161616"))
        painter.setPen(QColor("#333333"))
        painter.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 12, 12)

    def set_progress(self, value: int, message: str):
        self.progress.setValue(value)
        self.status.setText(message)
        QApplication.processEvents()


def bootstrap_services():
    """Register all built-in services in the global registry."""
    catalog = build_catalog()
    for defn in catalog.values():
        registry.register_widget(defn)

    from raccforge.exporters.pyside6_exporter import PySide6Exporter
    from raccforge.exporters.pyqt6_exporter import PyQt6Exporter
    from raccforge.exporters.tkinter_exporter import TkinterExporter
    from raccforge.exporters.customtkinter_exporter import CustomTkinterExporter

    registry.register_exporter("pyside6", PySide6Exporter)
    registry.register_exporter("pyqt6", PyQt6Exporter)
    registry.register_exporter("tkinter", TkinterExporter)
    registry.register_exporter("customtkinter", CustomTkinterExporter)

    plugin_manager = PluginManager()
    plugin_manager.discover()
    registry.plugins = plugin_manager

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
    app.setWindowIcon(app_icon())

    splash = SplashScreen()
    splash.show()
    splash.set_progress(5, "Iniciando...")

    # Staged startup with visible progress
    def stage_widgets():
        splash.set_progress(30, "Cargando catálogo de widgets...")
        catalog = build_catalog()
        for defn in catalog.values():
            registry.register_widget(defn)

    def stage_exporters():
        splash.set_progress(55, "Registrando exportadores...")
        from raccforge.exporters.pyside6_exporter import PySide6Exporter
        from raccforge.exporters.pyqt6_exporter import PyQt6Exporter
        from raccforge.exporters.tkinter_exporter import TkinterExporter
        from raccforge.exporters.customtkinter_exporter import CustomTkinterExporter
        registry.register_exporter("pyside6", PySide6Exporter)
        registry.register_exporter("pyqt6", PyQt6Exporter)
        registry.register_exporter("tkinter", TkinterExporter)
        registry.register_exporter("customtkinter", CustomTkinterExporter)

    def stage_plugins():
        splash.set_progress(75, "Buscando plugins...")
        pm = PluginManager()
        pm.discover()
        registry.plugins = pm
        for plugin in pm.list_plugins():
            for defn in plugin.get_widget_definitions():
                registry.register_widget(defn)
            for fw, exporter_cls in plugin.get_exporters().items():
                registry.register_exporter(fw, exporter_cls)

    stage_widgets()
    stage_exporters()
    stage_plugins()

    splash.set_progress(90, "Preparando interfaz...")
    from raccforge.views.main_window import MainWindow
    window = MainWindow()
    window.setWindowIcon(app_icon())

    splash.set_progress(100, "¡Listo!")

    def show_main():
        window.show()
        splash.close()

    QTimer.singleShot(600, show_main)
    sys.exit(app.exec())
