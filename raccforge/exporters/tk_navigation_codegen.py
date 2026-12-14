"""
Navigation + signal/slot connection code generation for Tkinter and
CustomTkinter, using the classic "stacked frames" pattern:

  * every page is a Frame subclass placed in the same container cell
  * a controller raises (`tkraise`) the active page
  * buttons drive transitions/connections through `command=` dispatchers

Both dialects share the logic; only the widget/base classes and a few API
calls differ (captured in the `dialect` dict).
"""
from __future__ import annotations
import re
from raccforge.models.project_model import ProjectModel
from raccforge.models.ui_model import WidgetNode, PageModel


def _sanitize(name: str) -> str:
    name = re.sub(r"[^a-zA-Z0-9_]", "_", name)
    if name and name[0].isdigit():
        name = "_" + name
    return name or "widget"


def _class_name(page_name: str) -> str:
    return _sanitize(page_name).title().replace("_", "")


def _module_name(page_name: str) -> str:
    return _sanitize(page_name).lower()


# ---------------------------------------------------------------------------- dialects

TK_WIDGET_MAP = {
    "Frame": "tk.Frame", "Button": "tk.Button", "Label": "tk.Label",
    "LineEdit": "tk.Entry", "TextEdit": "tk.Text", "ComboBox": "ttk.Combobox",
    "CheckBox": "tk.Checkbutton", "RadioButton": "tk.Radiobutton",
    "Slider": "tk.Scale", "SpinBox": "tk.Spinbox", "ProgressBar": "ttk.Progressbar",
    "ListWidget": "tk.Listbox", "GroupBox": "tk.LabelFrame", "Card": "tk.Frame",
    "ImageLabel": "tk.Label", "Avatar": "tk.Label", "Hyperlink": "tk.Label",
}

CTK_WIDGET_MAP = {
    "Frame": "ctk.CTkFrame", "Button": "ctk.CTkButton", "Label": "ctk.CTkLabel",
    "LineEdit": "ctk.CTkEntry", "TextEdit": "ctk.CTkTextbox",
    "ComboBox": "ctk.CTkComboBox", "CheckBox": "ctk.CTkCheckBox",
    "RadioButton": "ctk.CTkRadioButton", "Slider": "ctk.CTkSlider",
    "ProgressBar": "ctk.CTkProgressBar", "Switch": "ctk.CTkSwitch",
    "Card": "ctk.CTkFrame", "ImageLabel": "ctk.CTkLabel", "Avatar": "ctk.CTkLabel",
}


def _slot_code_tk(receiver_var: str, slot: str) -> str:
    m = {
        "clear": f"self.{receiver_var}.delete(0, 'end')",
        "show": f"self.{receiver_var}.lift()",
        "hide": f"self.{receiver_var}.place_forget()",
        "setEnabled(True)": f"self.{receiver_var}.configure(state='normal')",
        "setEnabled(False)": f"self.{receiver_var}.configure(state='disabled')",
        "setVisible(True)": f"self.{receiver_var}.lift()",
        "setVisible(False)": f"self.{receiver_var}.place_forget()",
        "setFocus": f"self.{receiver_var}.focus_set()",
        "selectAll": f"self.{receiver_var}.select_range(0, 'end')",
        "toggle": f"self.{receiver_var}.toggle()",
        "close": "self.controller.destroy()",
    }
    return m.get(slot, f"# slot '{slot}' no soportado en este framework")


TK_DIALECT = {
    "id": "tkinter",
    "imports": ["import tkinter as tk", "import tkinter.ttk as ttk",
                "from tkinter import messagebox"],
    "frame_base": "tk.Frame",
    "root_base": "tk.Tk",
    "widget_map": TK_WIDGET_MAP,
    "slot_code": _slot_code_tk,
    "value_getter": lambda var: f"self.frames['{{cls}}'].{var}.get()",
}

CTK_DIALECT = {
    "id": "customtkinter",
    "imports": ["import customtkinter as ctk", "from tkinter import messagebox"],
    "frame_base": "ctk.CTkFrame",
    "root_base": "ctk.CTk",
    "widget_map": CTK_WIDGET_MAP,
    "slot_code": _slot_code_tk,   # same APIs for the supported slots
    "value_getter": lambda var: f"self.frames['{{cls}}'].{var}.get()",
}


# ---------------------------------------------------------------------------- page gen

def _generate_frame_page(page: PageModel, dialect: dict, project: ProjectModel) -> str:
    wmap = dialect["widget_map"]
    cls = _class_name(page.name)
    lines: list[str] = list(dialect["imports"]) + ["", ""]
    lines.append(f"class {cls}({dialect['frame_base']}):")
    lines.append("    def __init__(self, parent, controller):")
    lines.append("        super().__init__(parent)")
    lines.append("        self.controller = controller")
    lines.append("        self._setup_ui()")
    lines.append("")
    lines.append("    def _setup_ui(self):")

    setup: list[str] = []
    # transitions that fire from this page on click, keyed by trigger widget id
    trig_to_transitions: dict[str, list[int]] = {}
    for idx, t in enumerate(project.transitions):
        if t.source_page_id == page.page_id and t.trigger_event == "clicked":
            trig_to_transitions.setdefault(t.trigger_widget_id, []).append(idx)

    dispatcher_methods: list[str] = []

    def visit(node: WidgetNode):
        if node.widget_type == "Window":
            for c in node.children:
                visit(c)
            return
        var = _sanitize(node.name)
        klass = wmap.get(node.widget_type, dialect["frame_base"])
        setup.append(f"        self.{var} = {klass}(self)")
        x, y, w, h = int(node.x), int(node.y), int(node.width), int(node.height)
        setup.append(f"        self.{var}.place(x={x}, y={y}, width={w}, height={h})")
        text = node.properties.get("text")
        if text and node.widget_type in ("Button", "Label", "CheckBox", "RadioButton",
                                          "Hyperlink", "GroupBox"):
            safe = str(text).replace("'", "\\'")
            setup.append(f"        self.{var}.configure(text='{safe}')")

        # Does this widget need a click dispatcher? (transition or connections)
        has_conn = bool(getattr(node, "signal_connections", None))
        is_trigger = node.node_id in trig_to_transitions
        if (has_conn or is_trigger) and node.widget_type in ("Button",):
            setup.append(f"        self.{var}.configure(command=self._dispatch_{var})")
            dispatcher_methods.append(_build_dispatcher(node, var, dialect,
                                                        trig_to_transitions.get(node.node_id, [])))

    visit(page.root)
    lines.extend(setup if setup else ["        pass"])
    if dispatcher_methods:
        lines.append("")
        lines.append("\n\n".join(dispatcher_methods))
    return "\n".join(lines) + "\n"


def _build_dispatcher(node: WidgetNode, var: str, dialect: dict,
                      transition_indices: list[int]) -> str:
    body = [f"    def _dispatch_{var}(self):"]
    # signal -> slot connections (same page receivers)
    for conn in getattr(node, "signal_connections", []):
        receiver = _sanitize(conn.get("receiver_name", ""))
        slot = conn.get("slot", "")
        if receiver and slot:
            body.append(f"        {dialect['slot_code'](receiver, slot)}")
    # transitions -> delegate to controller
    for idx in transition_indices:
        body.append(f"        self.controller.transition_{idx}()")
    if len(body) == 1:
        body.append("        pass")
    return "\n".join(body)


# ---------------------------------------------------------------------------- controller

def _condition_expr(cond, dialect: dict, source_cls: str) -> str:
    getter = dialect["value_getter"](_sanitize(cond.widget_name)).format(cls=source_cls)
    op = cond.operator
    if op == "not_empty":
        return f"str({getter}).strip() != ''"
    if op == "is_empty":
        return f"str({getter}).strip() == ''"
    if op in ("is_checked", "not_checked"):
        neg = "not " if op == "not_checked" else ""
        return f"{neg}bool({getter})"
    value = cond.value
    try:
        float(value)
        return f"{getter} {op} {value}"
    except (TypeError, ValueError):
        return f"str({getter}) {op} {value!r}"


def _generate_controller(project: ProjectModel, dialect: dict) -> str:
    lines = list(dialect["imports"])
    for page in project.pages:
        lines.append(f"from {_module_name(page.name)} import {_class_name(page.name)}")
    lines += ["", ""]
    lines.append(f"class AppController({dialect['root_base']}):")
    lines.append("    def __init__(self):")
    lines.append("        super().__init__()")
    lines.append(f"        self.title('{project.name}')")
    first = project.pages[0]
    # Canvas = largest page so all pages share one window size (uniform transitions)
    canvas_w = max((int(p.width) for p in project.pages), default=800)
    canvas_h = max((int(p.height) for p in project.pages), default=600)
    lines.append(f"        self.geometry('{canvas_w}x{canvas_h}')")
    lines.append("        container = " + dialect["frame_base"] + "(self)")
    lines.append("        container.pack(fill='both', expand=True)")
    lines.append("        self.frames = {}")
    page_classes = ", ".join(_class_name(p.name) for p in project.pages)
    lines.append(f"        for Page in ({page_classes},):")
    lines.append("            frame = Page(container, self)")
    lines.append("            self.frames[Page.__name__] = frame")
    lines.append("            frame.place(x=0, y=0, relwidth=1, relheight=1)")
    lines.append(f"        self.show('{_class_name(first.name)}')")
    lines.append("")
    lines.append("    def show(self, name):")
    lines.append("        self.frames[name].tkraise()")

    # transition handlers
    for idx, t in enumerate(project.transitions):
        src = project.page_by_id(t.source_page_id)
        tgt = project.page_by_id(t.target_page_id)
        if not src or not tgt:
            continue
        src_cls = _class_name(src.name)
        tgt_cls = _class_name(tgt.name)
        lines.append("")
        lines.append(f"    def transition_{idx}(self):  # {t.name}")
        if t.conditions:
            exprs = [f"({_condition_expr(c, dialect, src_cls)})" for c in t.conditions]
            joiner = " and " if t.condition_logic == "AND" else " or "
            lines.append(f"        if {joiner.join(exprs)}:")
            lines.append(f"            self.show('{tgt_cls}')")
            lines.append("        else:")
            lines.append("            messagebox.showwarning('Validacion', "
                         "'No se cumplen las condiciones para continuar.')")
        else:
            lines.append(f"        self.show('{tgt_cls}')")

    lines += ["", "", "def main():", "    app = AppController()", "    app.mainloop()",
              "", "", "if __name__ == '__main__':", "    main()", ""]
    return "\n".join(lines)


# ---------------------------------------------------------------------------- entry

def needs_navigation(project: ProjectModel) -> bool:
    if project.transitions:
        return True
    for page in project.pages:
        for node in page.root.flat_list():
            if getattr(node, "signal_connections", None):
                return True
    return False


def generate_navigation_project(project: ProjectModel, dialect: dict) -> dict[str, str]:
    """Return {filename: source} for a frame-based navigable tkinter/ctk app."""
    files: dict[str, str] = {}
    for page in project.pages:
        files[_module_name(page.name) + ".py"] = _generate_frame_page(page, dialect, project)
    files["app_controller.py"] = _generate_controller(project, dialect)
    files["main.py"] = ("from app_controller import main\n\n"
                        "if __name__ == '__main__':\n    main()\n")
    return files
