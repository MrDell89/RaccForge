"""
Main application window — IDE-style docking layout.
"""
from __future__ import annotations
from pathlib import Path

from PySide6.QtWidgets import (
    QMainWindow, QDockWidget, QWidget, QLabel, QStatusBar,
    QMenuBar, QMenu, QToolBar, QFileDialog, QMessageBox, QInputDialog,
    QApplication, QSplitter, QVBoxLayout, QComboBox, QHBoxLayout,
)
from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QAction, QFont, QIcon, QKeySequence, QPixmap

from raccforge.views.canvas.canvas_scene import CanvasScene
from raccforge.views.canvas.canvas_view import CanvasView
from raccforge.views.panels.widget_palette import WidgetPalette
from raccforge.views.panels.properties_panel import PropertiesPanel
from raccforge.views.panels.hierarchy_tree import HierarchyTree
from raccforge.views.panels.pages_panel import PagesPanel
from raccforge.views.panels.preview_panel import PreviewPanel
from raccforge.views.dialogs.export_dialog import ExportDialog
from raccforge.models.project_model import ProjectModel
from raccforge.serialization.serializer import ProjectSerializer
from raccforge.core.event_bus import bus
from raccforge.core.registry import registry
from raccforge.utils.history import HistoryManager


_DARK_STYLESHEET = """
QMainWindow, QWidget {
    background: #1E1E1E;
    color: #CCCCCC;
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 12px;
}
QMenuBar {
    background: #2D2D2D;
    color: #CCCCCC;
    border-bottom: 1px solid #444;
}
QMenuBar::item:selected { background: #094771; }
QMenu {
    background: #252526;
    color: #CCCCCC;
    border: 1px solid #444;
}
QMenu::item:selected { background: #094771; }
QToolBar {
    background: #2D2D2D;
    border-bottom: 1px solid #444;
    spacing: 2px;
    padding: 2px;
}
QToolBar::separator { background: #555; width: 1px; margin: 4px 2px; }
QDockWidget {
    color: #CCCCCC;
    titlebar-close-icon: none;
}
QDockWidget::title {
    background: #2D2D2D;
    border-bottom: 1px solid #444;
    padding: 4px 6px;
    font-weight: bold;
    font-size: 11px;
}
QStatusBar {
    background: #007ACC;
    color: #FFFFFF;
}
QScrollBar:vertical {
    background: #252526;
    width: 10px;
}
QScrollBar::handle:vertical {
    background: #444;
    border-radius: 4px;
    min-height: 20px;
}
QScrollBar:horizontal {
    background: #252526;
    height: 10px;
}
QScrollBar::handle:horizontal {
    background: #444;
    border-radius: 4px;
}
QPushButton {
    background: #3C3C3C;
    border: 1px solid #555;
    border-radius: 4px;
    padding: 4px 12px;
    color: #CCCCCC;
}
QPushButton:hover { background: #094771; border-color: #007ACC; }
QPushButton:pressed { background: #005A9E; }
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background: #3C3C3C;
    border: 1px solid #555;
    border-radius: 3px;
    padding: 2px 4px;
    color: #CCCCCC;
}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus { border-color: #007ACC; }
QComboBox::drop-down { border: none; }
QComboBox QAbstractItemView {
    background: #252526;
    color: #CCCCCC;
    selection-background-color: #094771;
}
"""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("RaccForge — UI Designer")
        self.resize(1600, 950)
        self.setMinimumSize(1000, 600)
        self.setStyleSheet(_DARK_STYLESHEET)

        # Core services
        registry.history = HistoryManager()

        # Canvas
        self._scene = CanvasScene()
        self._canvas = CanvasView(self._scene)

        self._setup_menu()
        self._setup_toolbar()
        self._setup_panels()
        self._setup_statusbar()
        self._connect_events()

        # Start with a blank project
        self._new_project()

    # ------------------------------------------------------------------ UI setup

    def _setup_menu(self):
        mb = self.menuBar()

        # File
        file_menu = mb.addMenu("File")
        self._act_new = file_menu.addAction("New Project", self._new_project, QKeySequence.StandardKey.New)
        self._act_open = file_menu.addAction("Open Project...", self._open_project, QKeySequence.StandardKey.Open)
        file_menu.addAction("Open Demo Example", self._open_demo)
        file_menu.addSeparator()
        self._act_save = file_menu.addAction("Save", self._save_project, QKeySequence.StandardKey.Save)
        self._act_save_as = file_menu.addAction("Save As...", self._save_project_as,
                                                  QKeySequence("Ctrl+Shift+S"))
        file_menu.addSeparator()
        self._act_export = file_menu.addAction("Export Code...", self._export, QKeySequence("Ctrl+E"))
        file_menu.addSeparator()
        file_menu.addAction("Import Python File...", self._import_python, QKeySequence("Ctrl+I"))
        file_menu.addSeparator()
        file_menu.addAction("Exit", self.close, QKeySequence.StandardKey.Quit)

        # Edit
        edit_menu = mb.addMenu("Edit")
        self._act_undo = edit_menu.addAction("Undo", self._undo, QKeySequence.StandardKey.Undo)
        self._act_redo = edit_menu.addAction("Redo", self._redo, QKeySequence.StandardKey.Redo)
        edit_menu.addSeparator()
        edit_menu.addAction("Cut", self._cut, QKeySequence.StandardKey.Cut)
        edit_menu.addAction("Copy", self._copy, QKeySequence.StandardKey.Copy)
        edit_menu.addAction("Paste", self._paste, QKeySequence.StandardKey.Paste)
        edit_menu.addAction("Duplicate", self._duplicate, QKeySequence("Ctrl+D"))
        edit_menu.addSeparator()
        edit_menu.addAction("Select All", self._select_all, QKeySequence.StandardKey.SelectAll)
        edit_menu.addAction("Delete Selected", self._delete_selected, QKeySequence.StandardKey.Delete)

        # View
        view_menu = mb.addMenu("View")
        view_menu.addAction("Zoom In", self._canvas._zoom_in, QKeySequence("Ctrl+="))
        view_menu.addAction("Zoom Out", self._canvas._zoom_out, QKeySequence("Ctrl+-"))
        view_menu.addAction("Reset Zoom", self._canvas.reset_zoom, QKeySequence("Ctrl+0"))
        view_menu.addSeparator()
        self._act_grid = view_menu.addAction("Show Grid", self._toggle_grid, QKeySequence("Ctrl+G"))
        self._act_grid.setCheckable(True)
        self._act_grid.setChecked(True)
        self._act_snap = view_menu.addAction("Snap to Grid", self._toggle_snap, QKeySequence("Ctrl+Shift+G"))
        self._act_snap.setCheckable(True)
        self._act_snap.setChecked(True)

        # Project
        proj_menu = mb.addMenu("Project")
        proj_menu.addAction("Project Settings...", self._project_settings)
        proj_menu.addAction("Open in VSCode", self._open_vscode)
        proj_menu.addSeparator()
        proj_menu.addAction("Detect VSCode Project...", self._detect_vscode)

        # Help
        help_menu = mb.addMenu("Help")
        help_menu.addAction("About RaccForge", self._show_about)

    def _setup_toolbar(self):
        tb = QToolBar("Main Toolbar")
        tb.setMovable(False)
        tb.setIconSize(QSize(20, 20))
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, tb)

        tb.addAction(self._act_new)
        tb.addAction(self._act_open)
        tb.addAction(self._act_save)
        tb.addSeparator()
        tb.addAction(self._act_undo)
        tb.addAction(self._act_redo)
        tb.addSeparator()
        tb.addAction(self._act_export)
        tb.addSeparator()

        # Framework selector
        fw_label = QLabel("  Framework: ")
        tb.addWidget(fw_label)
        self._fw_combo = QComboBox()
        self._fw_combo.addItems(["pyside6", "pyqt6", "customtkinter", "tkinter"])
        self._fw_combo.setFixedWidth(140)
        self._fw_combo.currentTextChanged.connect(self._on_framework_changed)
        tb.addWidget(self._fw_combo)
        tb.addSeparator()

        # Zoom label
        self._zoom_label = QLabel("  100%")
        tb.addWidget(self._zoom_label)

    def _setup_panels(self):
        # Left dock — Widget Palette
        self._palette = WidgetPalette()
        left_dock = QDockWidget("Widget Palette")
        left_dock.setWidget(self._palette)
        left_dock.setAllowedAreas(
            Qt.DockWidgetArea.LeftDockWidgetArea | Qt.DockWidgetArea.RightDockWidgetArea
        )
        left_dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetFloatable
        )
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, left_dock)

        # Right dock — Properties + Hierarchy tabbed
        self._props = PropertiesPanel()
        right_dock_props = QDockWidget("Properties")
        right_dock_props.setWidget(self._props)
        right_dock_props.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetFloatable
        )
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, right_dock_props)

        self._hierarchy = HierarchyTree()
        right_dock_hier = QDockWidget("Hierarchy")
        right_dock_hier.setWidget(self._hierarchy)
        right_dock_hier.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetFloatable
        )
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, right_dock_hier)
        self.tabifyDockWidget(right_dock_props, right_dock_hier)
        right_dock_props.raise_()

        # Right dock — Live Preview (tabbed with properties/hierarchy)
        self._preview = PreviewPanel()
        right_dock_preview = QDockWidget("Live Preview")
        right_dock_preview.setWidget(self._preview)
        right_dock_preview.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetFloatable
        )
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, right_dock_preview)
        self.tabifyDockWidget(right_dock_hier, right_dock_preview)
        right_dock_props.raise_()

        # Bottom-right dock — Pages
        self._pages_panel = PagesPanel()
        self._pages_panel.page_selected.connect(self._on_page_selected)
        bottom_dock = QDockWidget("Pages")
        bottom_dock.setWidget(self._pages_panel)
        bottom_dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetFloatable
        )
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, bottom_dock)

        # Set dock sizes
        self.resizeDocks([left_dock], [220], Qt.Orientation.Horizontal)
        self.resizeDocks([right_dock_props], [280], Qt.Orientation.Horizontal)
        self.resizeDocks([bottom_dock], [130], Qt.Orientation.Vertical)

        # Central widget = canvas
        self.setCentralWidget(self._canvas)

    def _setup_statusbar(self):
        self._status = QStatusBar()
        self.setStatusBar(self._status)
        self._status.showMessage("RaccForge ready", 3000)
        self._coord_label = QLabel("")
        self._status.addPermanentWidget(self._coord_label)

    def _connect_events(self):
        bus.undo_available.connect(lambda ok: self._act_undo.setEnabled(ok))
        bus.redo_available.connect(lambda ok: self._act_redo.setEnabled(ok))
        bus.status_message.connect(self._status.showMessage)
        bus.canvas_zoom_changed.connect(self._on_zoom_changed)
        bus.canvas_page_changed.connect(self._on_page_selected)
        self._act_undo.setEnabled(False)
        self._act_redo.setEnabled(False)

    # ------------------------------------------------------------------ project ops

    def _new_project(self):
        project = ProjectModel(name="Untitled Project")
        registry.project = project
        registry.history.clear()
        self._load_project_into_ui(project)
        bus.project_opened.emit(project)
        bus.status_message.emit("New project created", 2000)

    def _open_project(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Project", "", "RaccForge Project (*.rfproj)"
        )
        if not path:
            return
        try:
            project = ProjectSerializer.load(Path(path))
            registry.project = project
            registry.history.clear()
            self._load_project_into_ui(project)
            bus.project_opened.emit(project)
            bus.status_message.emit(f"Opened: {path}", 3000)
        except Exception as e:
            QMessageBox.critical(self, "Open Failed", str(e))

    def _open_demo(self):
        demo = Path(__file__).parent.parent.parent / "examples" / "demo_app.rfproj"
        if not demo.exists():
            QMessageBox.warning(self, "Demo", f"Demo project not found:\n{demo}")
            return
        try:
            project = ProjectSerializer.load(demo)
            registry.project = project
            registry.history.clear()
            self._load_project_into_ui(project)
            bus.project_opened.emit(project)
            bus.status_message.emit("Demo example loaded", 3000)
        except Exception as e:
            QMessageBox.critical(self, "Open Failed", str(e))

    def _save_project(self):
        project = registry.project
        if not project:
            return
        if not project.file_path:
            self._save_project_as()
            return
        try:
            ProjectSerializer.save(project)
            bus.status_message.emit(f"Saved: {project.file_path}", 2000)
        except Exception as e:
            QMessageBox.critical(self, "Save Failed", str(e))

    def _save_project_as(self):
        project = registry.project
        if not project:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Project", f"{project.name}.rfproj",
            "RaccForge Project (*.rfproj)"
        )
        if not path:
            return
        try:
            ProjectSerializer.save(project, Path(path))
            bus.status_message.emit(f"Saved: {path}", 2000)
        except Exception as e:
            QMessageBox.critical(self, "Save Failed", str(e))

    def _export(self):
        if not registry.project:
            return
        dlg = ExportDialog(self)
        dlg.exec()

    def _import_python(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Import Python File", "", "Python Files (*.py)"
        )
        if not path:
            return
        try:
            from raccforge.importers.ast_parser import ASTParser
            parser = ASTParser()
            page = parser.parse_file(Path(path))
            project = registry.project
            if project:
                project.pages.append(page)
                self._load_page(page)
                bus.project_opened.emit(project)
                bus.status_message.emit(f"Imported: {path}", 3000)
        except Exception as e:
            QMessageBox.critical(self, "Import Failed", str(e))

    def _load_project_into_ui(self, project: ProjectModel):
        self.setWindowTitle(f"RaccForge — {project.name}")
        self._fw_combo.blockSignals(True)
        idx = self._fw_combo.findText(project.target_framework)
        if idx >= 0:
            self._fw_combo.setCurrentIndex(idx)
        self._fw_combo.blockSignals(False)
        self._load_page(project.active_page)

    def _load_page(self, page):
        self._scene.load_page(page)
        self._hierarchy.load_page(page)
        self._preview.load_page(page)

    # ------------------------------------------------------------------ actions

    def _undo(self):
        if registry.history:
            registry.history.undo()

    def _redo(self):
        if registry.history:
            registry.history.redo()

    def _copy(self):
        self._canvas.copy_selected()

    def _cut(self):
        self._canvas.cut_selected()

    def _paste(self):
        self._canvas.paste()

    def _duplicate(self):
        self._canvas.duplicate_selected()

    def _select_all(self):
        for item in self._scene.items():
            item.setSelected(True)

    def _delete_selected(self):
        self._canvas._delete_selected()

    def _toggle_grid(self):
        self._scene.grid.grid_visible = self._act_grid.isChecked()
        self._scene.update()

    def _toggle_snap(self):
        self._scene.grid.snap_enabled = self._act_snap.isChecked()

    def _on_framework_changed(self, fw: str):
        if registry.project:
            registry.project.target_framework = fw

    def _on_page_selected(self, index: int):
        project = registry.project
        if not project:
            return
        project.active_page_index = index
        self._load_page(project.active_page)

    def _on_zoom_changed(self, zoom: float):
        self._zoom_label.setText(f"  {int(zoom * 100)}%")

    # ------------------------------------------------------------------ VSCode

    def _open_vscode(self):
        project = registry.project
        if not project or not project.file_path:
            QMessageBox.warning(self, "VSCode", "Save the project first.")
            return
        from raccforge.vscode_integration.project_detector import VSCodeProjectDetector
        try:
            VSCodeProjectDetector(project.file_path.parent).open_in_vscode()
        except RuntimeError as e:
            QMessageBox.warning(self, "VSCode", str(e))

    def _detect_vscode(self):
        path = QFileDialog.getExistingDirectory(self, "Select Python Project Folder")
        if not path:
            return
        from raccforge.vscode_integration.project_detector import VSCodeProjectDetector
        info = VSCodeProjectDetector(Path(path)).detect()
        framework = info.get("framework", "unknown")
        has_git = info.get("has_git", False)
        entries = info.get("entry_points", [])
        venv = info.get("venv_path")
        msg = (
            f"Framework detected: {framework}\n"
            f"Entry points: {', '.join(entries) or 'none'}\n"
            f"Virtual env: {venv or 'not found'}\n"
            f"Git repository: {'yes' if has_git else 'no'}"
        )
        QMessageBox.information(self, "VSCode Project Info", msg)

    def _project_settings(self):
        project = registry.project
        if not project:
            return
        name, ok = QInputDialog.getText(self, "Project Settings", "Project Name:", text=project.name)
        if ok and name:
            project.name = name
            self.setWindowTitle(f"RaccForge — {name}")

    # ------------------------------------------------------------------ about

    def _show_about(self):
        QMessageBox.about(
            self,
            "About RaccForge",
            "<b>RaccForge</b> v0.1.0<br>"
            "Professional Python UI Designer<br><br>"
            "Design UIs visually. Export to:<br>"
            "PySide6 · PyQt6 · CustomTkinter · Tkinter<br><br>"
            "<i>Built with PySide6</i>"
        )

    def closeEvent(self, event):
        project = registry.project
        if project and registry.history and registry.history.can_undo():
            reply = QMessageBox.question(
                self, "Unsaved Changes",
                "You have unsaved changes. Exit anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.No:
                event.ignore()
                return
        event.accept()
