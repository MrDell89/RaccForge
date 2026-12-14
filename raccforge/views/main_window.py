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
from raccforge.views.panels.assets_panel import AssetsPanel
from raccforge.views.panels.connections_view import ConnectionsView
from raccforge.views.panels.console_panel import ConsolePanel
from raccforge.utils.run_manager import RunManager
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
        from raccforge.utils.resources import app_icon
        self.setWindowIcon(app_icon())
        # Fit the window to the available screen so it never opens larger than
        # the monitor (the previous fixed 1600x950 overflowed small screens).
        self._fit_to_screen()
        self.setStyleSheet(_DARK_STYLESHEET)

        # Core services
        registry.history = HistoryManager()
        self._run_manager = RunManager(self)

        # Canvas
        self._scene = CanvasScene()
        self._canvas = CanvasView(self._scene)

        self.setObjectName("RaccForgeMainWindow")
        self._setup_menu()
        self._setup_toolbar()
        self._setup_panels()
        self._setup_statusbar()
        self._connect_events()

        # Snapshot the default layout (for "restablecer") BEFORE restoring saved
        self._default_geometry = self.saveGeometry()
        self._default_state = self.saveState()

        # Start with a blank project
        self._new_project()

        # Restore the user's saved panel layout from the previous session
        self._restore_layout()

    def _fit_to_screen(self):
        from PySide6.QtWidgets import QApplication
        screen = QApplication.primaryScreen()
        if not screen:
            self.resize(1280, 800)
            return
        avail = screen.availableGeometry()
        w = min(1600, int(avail.width() * 0.92))
        h = min(950, int(avail.height() * 0.90))
        # Minimum adapts to small screens so the window always fits
        min_w = min(700, avail.width() - 20)
        min_h = min(480, avail.height() - 20)
        self.setMinimumSize(min_w, min_h)
        self.resize(max(w, min_w), max(h, min_h))
        # Center on the working area
        x = avail.x() + (avail.width() - self.width()) // 2
        y = avail.y() + (avail.height() - self.height()) // 2
        self.move(x, y)

    # ------------------------------------------------------------------ UI setup

    def _setup_menu(self):
        mb = self.menuBar()

        # File
        file_menu = mb.addMenu("File")
        self._act_new = file_menu.addAction("New Project", self._new_project, QKeySequence.StandardKey.New)
        self._act_template = file_menu.addAction("Nuevo desde plantilla...", self._new_from_template,
                                                 QKeySequence("Ctrl+Shift+N"))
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
        view_menu.addSeparator()
        self._act_remember = view_menu.addAction("Recordar distribución de paneles")
        self._act_remember.setCheckable(True)
        self._act_remember.setChecked(True)
        self._act_remember.toggled.connect(self._on_remember_toggled)
        view_menu.addAction("Restablecer distribución por defecto", self._reset_layout)

        # Project
        proj_menu = mb.addMenu("Project")
        proj_menu.addAction("Project Settings...", self._project_settings)
        proj_menu.addAction("Tamaño del área de trabajo...", self._edit_page_size)
        proj_menu.addAction("Fondo de página...", self._edit_page_background)
        proj_menu.addAction("Open in VSCode", self._open_vscode)
        proj_menu.addSeparator()
        proj_menu.addAction("Detect VSCode Project...", self._detect_vscode)

        # Run / Hot reload
        run_menu = mb.addMenu("Ejecutar")
        run_menu.addAction("▶ Ejecutar (Live)", self._run_live, QKeySequence("F5"))
        run_menu.addAction("⟳ Recargar (Hot Reload)", self._reload_live, QKeySequence("F6"))
        run_menu.addAction("■ Detener", self._stop_live, QKeySequence("Shift+F5"))
        run_menu.addSeparator()
        self._act_autoreload = run_menu.addAction("Auto-reload al cambiar el diseño")
        self._act_autoreload.setCheckable(True)
        self._act_autoreload.toggled.connect(self._toggle_autoreload)

        # Canvas
        canvas_menu = mb.addMenu("Canvas")
        canvas_menu.addAction("Tamaño del canvas...", self._edit_page_size)
        canvas_menu.addAction("Color / fondo del canvas...", self._edit_page_background)
        canvas_menu.addSeparator()
        canvas_menu.addAction("Aplicar tamaño a TODAS las páginas", self._apply_size_to_all)
        canvas_menu.addAction("Aplicar fondo a TODAS las páginas", self._apply_bg_to_all)

        # Correlations / Navigation
        corr_menu = mb.addMenu("Correlaciones")
        corr_menu.addAction("Ver diagrama de vínculos", self._show_connections)
        corr_menu.addAction("Modo vincular páginas", self._toggle_link_mode)
        corr_menu.addSeparator()
        self._act_nav_mode = corr_menu.addAction("Navegación: ventana apilada (StackedWidget)")
        self._act_nav_mode.setCheckable(True)
        self._act_nav_mode.setChecked(True)
        self._act_nav_mode.toggled.connect(self._on_nav_mode_toggled)

        # Help
        help_menu = mb.addMenu("Help")
        help_menu.addAction("Referencia de Widgets", self._show_widget_reference)
        help_menu.addSeparator()
        help_menu.addAction("About RaccForge", self._show_about)

    def _setup_toolbar(self):
        tb = QToolBar("Main Toolbar")
        tb.setObjectName("MainToolbar")
        tb.setMovable(False)
        tb.setIconSize(QSize(20, 20))
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, tb)

        tb.addAction(self._act_new)
        tb.addAction(self._act_template)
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
        self._fw_combo.addItems(["mixed", "pyside6", "pyqt6", "customtkinter", "tkinter"])
        self._fw_combo.setFixedWidth(150)
        self._fw_combo.setToolTip(
            "mixed = todos los widgets disponibles (recomendado al diseñar).\n"
            "Elige una librería concreta para ver solo sus widgets compatibles."
        )
        self._fw_combo.currentTextChanged.connect(self._on_framework_changed)
        tb.addWidget(self._fw_combo)
        tb.addSeparator()

        # Zoom label
        self._zoom_label = QLabel("  100%")
        tb.addWidget(self._zoom_label)

    def _make_dock(self, title: str, widget) -> QDockWidget:
        dock = QDockWidget(title)
        dock.setWidget(widget)
        dock.setObjectName(title)
        dock.setFeatures(
            QDockWidget.DockWidgetFeature.DockWidgetMovable |
            QDockWidget.DockWidgetFeature.DockWidgetFloatable
        )
        return dock

    def _setup_panels(self):
        # ── LEFT: Widget Palette (+ Assets tabbed) ────────────────────────────
        self._palette = WidgetPalette()
        left_dock = self._make_dock("Widget Palette", self._palette)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, left_dock)

        self._assets = AssetsPanel()
        assets_dock = self._make_dock("Assets", self._assets)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, assets_dock)
        self.tabifyDockWidget(left_dock, assets_dock)
        left_dock.raise_()

        # ── RIGHT: Properties + Hierarchy + Live Preview (tabbed) ─────────────
        self._props = PropertiesPanel()
        right_dock_props = self._make_dock("Properties", self._props)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, right_dock_props)

        self._hierarchy = HierarchyTree()
        right_dock_hier = self._make_dock("Hierarchy", self._hierarchy)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, right_dock_hier)
        self.tabifyDockWidget(right_dock_props, right_dock_hier)

        self._preview = PreviewPanel()
        right_dock_preview = self._make_dock("Live Preview", self._preview)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, right_dock_preview)
        self.tabifyDockWidget(right_dock_hier, right_dock_preview)
        right_dock_props.raise_()

        # ── BOTTOM: Pages + Correlaciones + Terminal (tabbed) ─────────────────
        self._pages_panel = PagesPanel()
        self._pages_panel.page_selected.connect(self._on_page_selected)
        bottom_dock = self._make_dock("Pages", self._pages_panel)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, bottom_dock)

        self._connections = ConnectionsView()
        self._connections_dock = self._make_dock("Correlaciones", self._connections)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self._connections_dock)
        self.tabifyDockWidget(bottom_dock, self._connections_dock)

        self._console = ConsolePanel()
        console_dock = self._make_dock("Terminal", self._console)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, console_dock)
        self.tabifyDockWidget(self._connections_dock, console_dock)
        bottom_dock.raise_()

        # Default dock sizes
        self.resizeDocks([left_dock], [220], Qt.Orientation.Horizontal)
        self.resizeDocks([right_dock_props], [280], Qt.Orientation.Horizontal)
        self.resizeDocks([bottom_dock], [140], Qt.Orientation.Vertical)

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
        bus.request_canvas_size.connect(self._edit_page_size)
        bus.request_canvas_color.connect(self._edit_page_background)
        bus.history_changed.connect(self._run_manager.on_design_changed)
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

    def _new_from_template(self):
        from raccforge.views.dialogs.template_dialog import TemplateDialog
        dlg = TemplateDialog(self)
        if dlg.exec() and dlg.selected_project is not None:
            project = dlg.selected_project
            registry.project = project
            registry.history.clear()
            self._load_project_into_ui(project)
            bus.project_opened.emit(project)
            self._connections.rebuild()
            bus.status_message.emit(f"Proyecto creado desde plantilla: {project.name}", 3000)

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

    def _run_live(self):
        self._console_dock_raise()
        bus.status_message.emit("Ejecutando la app (Live)...", 2000)
        self._run_manager.run()

    def _reload_live(self):
        self._console_dock_raise()
        self._run_manager.reload()

    def _stop_live(self):
        self._run_manager.stop()
        bus.status_message.emit("App detenida", 2000)

    def _toggle_autoreload(self, on: bool):
        self._run_manager.auto_reload = on
        bus.status_message.emit(
            "Auto-reload activado" if on else "Auto-reload desactivado", 2000)

    def _console_dock_raise(self):
        for dock in self.findChildren(QDockWidget):
            if dock.windowTitle() == "Terminal":
                dock.show(); dock.raise_()
                break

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
        bus.framework_changed.emit(fw)
        if fw == "mixed":
            bus.status_message.emit("Modo mixto: todos los widgets disponibles", 2500)
        else:
            bus.status_message.emit(f"Mostrando solo widgets de {fw}", 2500)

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

    def _edit_page_size(self):
        from PySide6.QtWidgets import (
            QDialog, QFormLayout, QSpinBox, QComboBox, QDialogButtonBox, QVBoxLayout, QLabel
        )
        project = registry.project
        if not project:
            return
        page = project.active_page

        dlg = QDialog(self)
        dlg.setWindowTitle("Tamaño del área de trabajo")
        v = QVBoxLayout(dlg)
        v.addWidget(QLabel(f"Página: <b>{page.name}</b>"))
        form = QFormLayout()

        presets = QComboBox()
        preset_map = {
            "Personalizado": None,
            "Ventana de escritorio (1280×720)": (1280, 720),
            "Ventana pequeña (800×600)": (800, 600),
            "Móvil vertical (390×844)": (390, 844),
            "Móvil horizontal (844×390)": (844, 390),
            "Tablet (1024×768)": (1024, 768),
            "Full HD (1920×1080)": (1920, 1080),
            "Login compacto (420×520)": (420, 520),
        }
        presets.addItems(list(preset_map.keys()))
        form.addRow("Preajuste:", presets)

        w_spin = QSpinBox(); w_spin.setRange(100, 6000); w_spin.setValue(int(page.width))
        h_spin = QSpinBox(); h_spin.setRange(100, 6000); h_spin.setValue(int(page.height))
        form.addRow("Ancho (px):", w_spin)
        form.addRow("Alto (px):", h_spin)
        v.addLayout(form)

        def on_preset(name):
            dims = preset_map.get(name)
            if dims:
                w_spin.setValue(dims[0]); h_spin.setValue(dims[1])
        presets.currentTextChanged.connect(on_preset)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        bb.accepted.connect(dlg.accept)
        bb.rejected.connect(dlg.reject)
        v.addWidget(bb)

        if dlg.exec():
            page.width = float(w_spin.value())
            page.height = float(h_spin.value())
            self._scene.load_page(page)
            self._preview.load_page(page)
            bus.page_size_changed.emit(page)
            bus.status_message.emit(f"Área de trabajo: {int(page.width)}×{int(page.height)}", 2500)

    def _apply_size_to_all(self):
        project = registry.project
        if not project:
            return
        ref = project.active_page
        for page in project.pages:
            page.width = ref.width
            page.height = ref.height
        self._scene.load_page(project.active_page)
        self._preview.load_page(project.active_page)
        bus.status_message.emit(
            f"Tamaño {int(ref.width)}×{int(ref.height)} aplicado a {len(project.pages)} páginas", 3000)

    def _apply_bg_to_all(self):
        project = registry.project
        if not project:
            return
        ref = project.active_page
        for page in project.pages:
            page.background_mode = ref.background_mode
            page.background_color = ref.background_color
            page.gradient_end_color = ref.gradient_end_color
            page.background_image = ref.background_image
        self._scene.load_page(project.active_page)
        self._preview.load_page(project.active_page)
        bus.status_message.emit("Fondo aplicado a todas las páginas", 3000)

    def _edit_page_background(self):
        from PySide6.QtWidgets import QColorDialog
        project = registry.project
        if not project:
            return
        page = project.active_page
        modes = ["color", "gradient", "image"]
        mode, ok = QInputDialog.getItem(
            self, "Fondo de página", "Modo:", modes,
            modes.index(page.background_mode) if page.background_mode in modes else 0, False)
        if not ok:
            return
        page.background_mode = mode
        if mode in ("color", "gradient"):
            c = QColorDialog.getColor(QColor(page.background_color), self, "Color base")
            if c.isValid():
                page.background_color = c.name()
        if mode == "gradient":
            c2 = QColorDialog.getColor(QColor(page.gradient_end_color), self, "Color final del degradado")
            if c2.isValid():
                page.gradient_end_color = c2.name()
        if mode == "image":
            from raccforge.utils.asset_manager import AssetManager
            keys = list(project.assets.keys())
            if not keys:
                QMessageBox.information(self, "Fondo", "Importa primero una imagen en el panel Assets.")
                return
            key, ok2 = QInputDialog.getItem(self, "Imagen de fondo", "Asset:", keys, 0, False)
            if ok2:
                page.background_image = key
        # Refresh canvas + preview
        self._scene.load_page(page)
        self._preview.load_page(page)
        bus.status_message.emit("Fondo de página actualizado", 2500)

    def _project_settings(self):
        project = registry.project
        if not project:
            return
        name, ok = QInputDialog.getText(self, "Project Settings", "Project Name:", text=project.name)
        if ok and name:
            project.name = name
            self.setWindowTitle(f"RaccForge — {name}")

    # ------------------------------------------------------------------ about

    def _show_widget_reference(self):
        from raccforge.views.dialogs.widget_reference_dialog import WidgetReferenceDialog
        # Non-modal: keep a single instance open so you can consult the reference
        # WHILE designing the UI.
        if getattr(self, "_widget_ref", None) is None:
            self._widget_ref = WidgetReferenceDialog(self)
        self._widget_ref.show()
        self._widget_ref.raise_()
        self._widget_ref.activateWindow()

    def _show_connections(self):
        self._connections_dock.show()
        self._connections_dock.raise_()
        self._connections.rebuild()

    def _toggle_link_mode(self):
        self._show_connections()
        self._connections._link_btn.setChecked(not self._connections.link_mode)

    def _on_nav_mode_toggled(self, checked: bool):
        if registry.project:
            registry.project.navigation_mode = "stacked" if checked else "windows"
        self._act_nav_mode.setText(
            "Navegación: ventana apilada (StackedWidget)" if checked
            else "Navegación: ventanas separadas"
        )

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

    # ------------------------------------------------------------------ layout persistence

    def _settings(self):
        from PySide6.QtCore import QSettings
        return QSettings("RaccForge", "RaccForge")

    # Bump this whenever the DEFAULT panel arrangement changes, so previously
    # saved layouts from an older arrangement are discarded instead of restored.
    LAYOUT_VERSION = 3

    def _save_layout(self):
        if not getattr(self, "_remember_layout", True):
            return
        s = self._settings()
        s.setValue("layout/version", self.LAYOUT_VERSION)
        s.setValue("layout/geometry", self.saveGeometry())
        s.setValue("layout/windowState", self.saveState())
        s.setValue("layout/remember", True)

    def _restore_layout(self):
        s = self._settings()
        self._remember_layout = s.value("layout/remember", True, type=bool)
        if hasattr(self, "_act_remember"):
            self._act_remember.blockSignals(True)
            self._act_remember.setChecked(self._remember_layout)
            self._act_remember.blockSignals(False)
        # Discard layouts saved under a different (older) default arrangement
        saved_version = s.value("layout/version", 0, type=int)
        if saved_version != self.LAYOUT_VERSION:
            s.remove("layout/geometry")
            s.remove("layout/windowState")
            return
        if not self._remember_layout:
            return
        geo = s.value("layout/geometry")
        state = s.value("layout/windowState")
        if geo is not None:
            self.restoreGeometry(geo)
        if state is not None:
            self.restoreState(state)

    def _reset_layout(self):
        # Restore the default dock arrangement captured at startup
        self.restoreState(self._default_state)
        self.restoreGeometry(self._default_geometry)
        s = self._settings()
        s.remove("layout/geometry")
        s.remove("layout/windowState")
        bus.status_message.emit("Distribución restablecida por defecto", 2500)

    def _on_remember_toggled(self, on: bool):
        self._remember_layout = on
        s = self._settings()
        s.setValue("layout/remember", on)
        if not on:
            s.remove("layout/geometry")
            s.remove("layout/windowState")
        bus.status_message.emit(
            "Se recordará la distribución" if on else "No se recordará la distribución", 2500)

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
        # Persist the panel layout for next launch
        self._save_layout()
        event.accept()
