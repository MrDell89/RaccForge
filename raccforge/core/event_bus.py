"""
Centralized event bus using Qt signals for decoupled communication.
"""
from PySide6.QtCore import QObject, Signal


class EventBus(QObject):
    # Project lifecycle
    project_opened = Signal(object)       # ProjectModel
    project_saved = Signal(str)           # path
    project_closed = Signal()

    # Widget operations
    widget_added = Signal(object)         # WidgetNode
    widget_removed = Signal(str)          # widget_id
    widget_selected = Signal(object)      # WidgetNode or None
    widget_moved = Signal(str, float, float)   # id, x, y
    widget_resized = Signal(str, float, float)  # id, w, h
    widget_property_changed = Signal(str, str, object)  # id, prop, value

    # Canvas
    canvas_zoom_changed = Signal(float)
    canvas_page_changed = Signal(int)
    canvas_grid_toggled = Signal(bool)
    canvas_snap_toggled = Signal(bool)

    # Export/Import
    export_requested = Signal(str, str)   # framework, output_path
    import_requested = Signal(str)        # path

    # Undo/Redo
    undo_available = Signal(bool)
    redo_available = Signal(bool)
    history_changed = Signal()

    # VSCode integration
    vscode_project_detected = Signal(dict)
    vscode_sync_requested = Signal()

    # UI state
    status_message = Signal(str, int)     # message, timeout_ms
    theme_changed = Signal(str)           # theme_name
    framework_changed = Signal(str)       # framework_id (or "mixed")
    page_size_changed = Signal(object)    # PageModel
    layers_reordered = Signal()           # z-order changed, reload canvas
    request_canvas_size = Signal()        # open canvas-size editor
    request_canvas_color = Signal()       # open canvas-color editor
    run_log = Signal(str)                 # text appended to integrated console

    _instance = None

    @classmethod
    def instance(cls) -> "EventBus":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance


bus = EventBus.instance()
