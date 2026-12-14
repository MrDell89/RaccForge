"""
Widget catalog — defines all available widgets with their default properties,
display metadata, and framework compatibility.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any


@dataclass
class PropertyDef:
    name: str
    label: str
    prop_type: str          # str | int | float | bool | color | font | choice | file
    default: Any = None
    choices: list[str] = field(default_factory=list)
    min_val: float | None = None
    max_val: float | None = None
    group: str = "General"


@dataclass
class WidgetDefinition:
    widget_id: str                          # unique identifier
    display_name: str
    category: str                           # Layout | Input | Display | Container | Navigation
    icon: str = "widget"                    # icon key in resources
    compatible_frameworks: list[str] = field(default_factory=list)
    default_width: float = 120.0
    default_height: float = 36.0
    properties: list[PropertyDef] = field(default_factory=list)
    can_have_children: bool = False
    description: str = ""


# ------------------------------------------------------------------ helpers

def _common_props() -> list[PropertyDef]:
    return [
        PropertyDef("text", "Text", "str", "", group="Content"),
        PropertyDef("font_family", "Font Family", "str", "Arial", group="Font"),
        PropertyDef("font_size", "Font Size", "int", 12, min_val=6, max_val=72, group="Font"),
        PropertyDef("font_bold", "Bold", "bool", False, group="Font"),
        PropertyDef("font_italic", "Italic", "bool", False, group="Font"),
        PropertyDef("font_underline", "Underline", "bool", False, group="Font"),
        PropertyDef("fg_color", "Foreground Color", "color", "#000000", group="Appearance"),
        PropertyDef("bg_color", "Background Color", "color", "#FFFFFF", group="Appearance"),
    ] + _style_props() + [
        PropertyDef("tooltip", "Tooltip", "str", "", group="Behavior"),
        PropertyDef("enabled", "Enabled", "bool", True, group="Behavior"),
        PropertyDef("visible", "Visible", "bool", True, group="Behavior"),
        PropertyDef("cursor", "Cursor", "choice", "default",
                    choices=["default", "pointer", "text", "wait", "cross", "forbidden"],
                    group="Behavior"),
    ]


def _style_props() -> list[PropertyDef]:
    """Reusable visual-styling properties shared by most widgets."""
    return [
        PropertyDef("opacity", "Opacity (%)", "int", 100, min_val=0, max_val=100, group="Style"),
        PropertyDef("border_width", "Border Width", "int", 0, min_val=0, max_val=20, group="Style"),
        PropertyDef("border_color", "Border Color", "color", "#CCCCCC", group="Style"),
        PropertyDef("border_style", "Border Style", "choice", "solid",
                    choices=["solid", "dashed", "dotted", "double", "none"], group="Style"),
        PropertyDef("corner_radius", "Corner Radius", "int", 4, min_val=0, max_val=80, group="Style"),
        PropertyDef("shadow", "Drop Shadow", "bool", False, group="Style"),
        PropertyDef("padding", "Padding", "int", 0, min_val=0, max_val=80, group="Style"),
    ]


# ------------------------------------------------------------------ catalog

WIDGET_CATALOG: list[WidgetDefinition] = [
    # ── Layout ──────────────────────────────────────────────────────────────
    WidgetDefinition(
        widget_id="Frame",
        display_name="Frame",
        category="Layout",
        compatible_frameworks=["tkinter", "customtkinter", "pyside6", "pyqt6"],
        default_width=300,
        default_height=200,
        can_have_children=True,
        description="Generic container frame",
        properties=[
            PropertyDef("bg_color", "Background", "color", "#F5F5F5", group="Appearance"),
            PropertyDef("border_width", "Border Width", "int", 0, min_val=0, max_val=20, group="Appearance"),
            PropertyDef("border_color", "Border Color", "color", "#CCCCCC", group="Appearance"),
            PropertyDef("corner_radius", "Corner Radius", "int", 0, min_val=0, max_val=50, group="Appearance"),
            PropertyDef("layout_mode", "Layout Mode", "choice", "absolute",
                        choices=["absolute", "grid", "pack", "hbox", "vbox"], group="Layout"),
            PropertyDef("padding_x", "Padding X", "int", 0, min_val=0, group="Layout"),
            PropertyDef("padding_y", "Padding Y", "int", 0, min_val=0, group="Layout"),
            PropertyDef("spacing", "Spacing", "int", 4, min_val=0, group="Layout"),
        ],
    ),
    WidgetDefinition(
        widget_id="ScrollArea",
        display_name="Scroll Area",
        category="Layout",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=300,
        default_height=200,
        can_have_children=True,
        description="Scrollable container",
        properties=[
            PropertyDef("horizontal_scroll", "Horizontal Scroll", "choice", "auto",
                        choices=["auto", "always", "never"], group="Behavior"),
            PropertyDef("vertical_scroll", "Vertical Scroll", "choice", "auto",
                        choices=["auto", "always", "never"], group="Behavior"),
        ],
    ),
    WidgetDefinition(
        widget_id="TabWidget",
        display_name="Tab Widget",
        category="Layout",
        compatible_frameworks=["pyside6", "pyqt6", "tkinter"],
        default_width=400,
        default_height=300,
        can_have_children=True,
        description="Tabbed container",
        properties=[
            PropertyDef("tab_position", "Tab Position", "choice", "top",
                        choices=["top", "bottom", "left", "right"], group="Appearance"),
        ],
    ),
    WidgetDefinition(
        widget_id="Splitter",
        display_name="Splitter",
        category="Layout",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=400,
        default_height=200,
        can_have_children=True,
        description="Resizable splitter pane",
        properties=[
            PropertyDef("orientation", "Orientation", "choice", "horizontal",
                        choices=["horizontal", "vertical"], group="Layout"),
        ],
    ),

    # ── Input ────────────────────────────────────────────────────────────────
    WidgetDefinition(
        widget_id="Button",
        display_name="Button",
        category="Input",
        compatible_frameworks=["tkinter", "customtkinter", "pyside6", "pyqt6"],
        default_width=120,
        default_height=36,
        description="Clickable push button",
        properties=_common_props() + [
            PropertyDef("icon", "Icon", "file", "", group="Content"),
            PropertyDef("checkable", "Checkable", "bool", False, group="Behavior"),
            PropertyDef("corner_radius", "Corner Radius", "int", 6, min_val=0, max_val=50, group="Appearance"),
        ],
    ),
    WidgetDefinition(
        widget_id="LineEdit",
        display_name="Line Edit",
        category="Input",
        compatible_frameworks=["tkinter", "customtkinter", "pyside6", "pyqt6"],
        default_width=200,
        default_height=36,
        description="Single-line text input",
        properties=_common_props() + [
            PropertyDef("placeholder", "Placeholder", "str", "Enter text...", group="Content"),
            PropertyDef("echo_mode", "Echo Mode", "choice", "normal",
                        choices=["normal", "password", "no_echo"], group="Behavior"),
            PropertyDef("max_length", "Max Length", "int", 0, min_val=0, group="Behavior"),
            PropertyDef("read_only", "Read Only", "bool", False, group="Behavior"),
        ],
    ),
    WidgetDefinition(
        widget_id="TextEdit",
        display_name="Text Edit",
        category="Input",
        compatible_frameworks=["tkinter", "customtkinter", "pyside6", "pyqt6"],
        default_width=300,
        default_height=120,
        description="Multi-line text editor",
        properties=_common_props() + [
            PropertyDef("placeholder", "Placeholder", "str", "", group="Content"),
            PropertyDef("read_only", "Read Only", "bool", False, group="Behavior"),
            PropertyDef("word_wrap", "Word Wrap", "bool", True, group="Behavior"),
        ],
    ),
    WidgetDefinition(
        widget_id="ComboBox",
        display_name="Combo Box",
        category="Input",
        compatible_frameworks=["tkinter", "customtkinter", "pyside6", "pyqt6"],
        default_width=180,
        default_height=36,
        description="Dropdown combo box",
        properties=_common_props() + [
            PropertyDef("items", "Items", "str", "Option 1\nOption 2\nOption 3", group="Content"),
            PropertyDef("editable", "Editable", "bool", False, group="Behavior"),
            PropertyDef("current_index", "Current Index", "int", 0, min_val=0, group="Behavior"),
        ],
    ),
    WidgetDefinition(
        widget_id="CheckBox",
        display_name="Check Box",
        category="Input",
        compatible_frameworks=["tkinter", "customtkinter", "pyside6", "pyqt6"],
        default_width=140,
        default_height=28,
        description="Boolean checkbox",
        properties=_common_props() + [
            PropertyDef("checked", "Checked", "bool", False, group="Behavior"),
            PropertyDef("tristate", "Tri-state", "bool", False, group="Behavior"),
        ],
    ),
    WidgetDefinition(
        widget_id="RadioButton",
        display_name="Radio Button",
        category="Input",
        compatible_frameworks=["tkinter", "customtkinter", "pyside6", "pyqt6"],
        default_width=140,
        default_height=28,
        description="Exclusive radio button",
        properties=_common_props() + [
            PropertyDef("checked", "Checked", "bool", False, group="Behavior"),
            PropertyDef("group_name", "Group Name", "str", "group1", group="Behavior"),
        ],
    ),
    WidgetDefinition(
        widget_id="Slider",
        display_name="Slider",
        category="Input",
        compatible_frameworks=["tkinter", "customtkinter", "pyside6", "pyqt6"],
        default_width=200,
        default_height=28,
        description="Value slider",
        properties=[
            PropertyDef("orientation", "Orientation", "choice", "horizontal",
                        choices=["horizontal", "vertical"], group="Layout"),
            PropertyDef("minimum", "Minimum", "int", 0, group="Behavior"),
            PropertyDef("maximum", "Maximum", "int", 100, group="Behavior"),
            PropertyDef("value", "Value", "int", 50, group="Behavior"),
            PropertyDef("tick_interval", "Tick Interval", "int", 10, group="Appearance"),
            PropertyDef("fg_color", "Track Color", "color", "#1B6EC2", group="Appearance"),
        ],
    ),
    WidgetDefinition(
        widget_id="SpinBox",
        display_name="Spin Box",
        category="Input",
        compatible_frameworks=["tkinter", "pyside6", "pyqt6"],
        default_width=120,
        default_height=36,
        description="Numeric spin box",
        properties=_common_props() + [
            PropertyDef("minimum", "Minimum", "int", 0, group="Behavior"),
            PropertyDef("maximum", "Maximum", "int", 99, group="Behavior"),
            PropertyDef("value", "Value", "int", 0, group="Behavior"),
            PropertyDef("step", "Step", "int", 1, group="Behavior"),
        ],
    ),
    WidgetDefinition(
        widget_id="Switch",
        display_name="Switch",
        category="Input",
        compatible_frameworks=["customtkinter", "pyside6"],
        default_width=80,
        default_height=28,
        description="Toggle switch",
        properties=[
            PropertyDef("checked", "Checked", "bool", False, group="Behavior"),
            PropertyDef("on_color", "On Color", "color", "#1B6EC2", group="Appearance"),
            PropertyDef("off_color", "Off Color", "color", "#888888", group="Appearance"),
        ],
    ),

    # ── Display ──────────────────────────────────────────────────────────────
    WidgetDefinition(
        widget_id="Label",
        display_name="Label",
        category="Display",
        compatible_frameworks=["tkinter", "customtkinter", "pyside6", "pyqt6"],
        default_width=120,
        default_height=28,
        description="Static text label",
        properties=_common_props() + [
            PropertyDef("alignment", "Alignment", "choice", "left",
                        choices=["left", "center", "right", "justify"], group="Appearance"),
            PropertyDef("word_wrap", "Word Wrap", "bool", False, group="Behavior"),
            PropertyDef("selectable", "Selectable", "bool", False, group="Behavior"),
            PropertyDef("open_links", "Open Links", "bool", False, group="Behavior"),
        ],
    ),
    WidgetDefinition(
        widget_id="ImageLabel",
        display_name="Image",
        category="Display",
        compatible_frameworks=["tkinter", "customtkinter", "pyside6", "pyqt6"],
        default_width=150,
        default_height=150,
        description="Image display widget",
        properties=[
            PropertyDef("image_path", "Image Path", "file", "", group="Content"),
            PropertyDef("scale_mode", "Scale Mode", "choice", "keep_aspect",
                        choices=["keep_aspect", "stretch", "crop", "none"], group="Appearance"),
            PropertyDef("alignment", "Alignment", "choice", "center",
                        choices=["left", "center", "right"], group="Appearance"),
        ],
    ),
    WidgetDefinition(
        widget_id="ProgressBar",
        display_name="Progress Bar",
        category="Display",
        compatible_frameworks=["tkinter", "customtkinter", "pyside6", "pyqt6"],
        default_width=220,
        default_height=24,
        description="Progress indicator",
        properties=[
            PropertyDef("value", "Value", "int", 50, min_val=0, max_val=100, group="Behavior"),
            PropertyDef("minimum", "Minimum", "int", 0, group="Behavior"),
            PropertyDef("maximum", "Maximum", "int", 100, group="Behavior"),
            PropertyDef("text_visible", "Show Text", "bool", True, group="Appearance"),
            PropertyDef("orientation", "Orientation", "choice", "horizontal",
                        choices=["horizontal", "vertical"], group="Layout"),
            PropertyDef("fill_color", "Fill Color", "color", "#1B6EC2", group="Appearance"),
        ],
    ),
    WidgetDefinition(
        widget_id="Separator",
        display_name="Separator",
        category="Display",
        compatible_frameworks=["tkinter", "pyside6", "pyqt6"],
        default_width=200,
        default_height=4,
        description="Horizontal or vertical separator line",
        properties=[
            PropertyDef("orientation", "Orientation", "choice", "horizontal",
                        choices=["horizontal", "vertical"], group="Layout"),
            PropertyDef("color", "Color", "color", "#CCCCCC", group="Appearance"),
            PropertyDef("thickness", "Thickness", "int", 1, min_val=1, max_val=10, group="Appearance"),
        ],
    ),

    # ── Navigation ───────────────────────────────────────────────────────────
    WidgetDefinition(
        widget_id="MenuBar",
        display_name="Menu Bar",
        category="Navigation",
        compatible_frameworks=["tkinter", "pyside6", "pyqt6"],
        default_width=600,
        default_height=28,
        description="Application menu bar",
        properties=[
            PropertyDef("items", "Menu Items (JSON)", "str", '["File", "Edit", "View", "Help"]', group="Content"),
        ],
    ),
    WidgetDefinition(
        widget_id="ToolBar",
        display_name="Tool Bar",
        category="Navigation",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=600,
        default_height=40,
        description="Icon toolbar",
        properties=[
            PropertyDef("movable", "Movable", "bool", True, group="Behavior"),
            PropertyDef("icon_size", "Icon Size", "int", 24, min_val=12, max_val=64, group="Appearance"),
        ],
    ),
    WidgetDefinition(
        widget_id="StatusBar",
        display_name="Status Bar",
        category="Navigation",
        compatible_frameworks=["tkinter", "pyside6", "pyqt6"],
        default_width=600,
        default_height=24,
        description="Application status bar",
        properties=[
            PropertyDef("text", "Text", "str", "Ready", group="Content"),
        ],
    ),

    # ── Container ────────────────────────────────────────────────────────────
    WidgetDefinition(
        widget_id="GroupBox",
        display_name="Group Box",
        category="Container",
        compatible_frameworks=["tkinter", "pyside6", "pyqt6"],
        default_width=280,
        default_height=160,
        can_have_children=True,
        description="Labeled group container",
        properties=[
            PropertyDef("title", "Title", "str", "Group", group="Content"),
            PropertyDef("checkable", "Checkable", "bool", False, group="Behavior"),
            PropertyDef("flat", "Flat Style", "bool", False, group="Appearance"),
        ],
    ),
    WidgetDefinition(
        widget_id="TreeView",
        display_name="Tree View",
        category="Container",
        compatible_frameworks=["tkinter", "pyside6", "pyqt6"],
        default_width=250,
        default_height=300,
        description="Hierarchical tree view",
        properties=[
            PropertyDef("header_visible", "Show Header", "bool", True, group="Appearance"),
            PropertyDef("alternating_rows", "Alternating Rows", "bool", True, group="Appearance"),
        ],
    ),
    WidgetDefinition(
        widget_id="TableView",
        display_name="Table View",
        category="Container",
        compatible_frameworks=["tkinter", "pyside6", "pyqt6"],
        default_width=400,
        default_height=250,
        description="Tabular data view",
        properties=[
            PropertyDef("row_count", "Rows", "int", 5, min_val=1, group="Content"),
            PropertyDef("column_count", "Columns", "int", 4, min_val=1, group="Content"),
            PropertyDef("grid_style", "Grid Style", "choice", "solid",
                        choices=["solid", "dashed", "dotted", "none"], group="Appearance"),
            PropertyDef("alternating_rows", "Alternating Rows", "bool", True, group="Appearance"),
        ],
    ),
    WidgetDefinition(
        widget_id="ListWidget",
        display_name="List Widget",
        category="Container",
        compatible_frameworks=["tkinter", "pyside6", "pyqt6"],
        default_width=200,
        default_height=200,
        description="Scrollable list",
        properties=[
            PropertyDef("items", "Items", "str", "Item 1\nItem 2\nItem 3", group="Content"),
            PropertyDef("selection_mode", "Selection Mode", "choice", "single",
                        choices=["single", "multi", "extended", "none"], group="Behavior"),
        ],
    ),
    WidgetDefinition(
        widget_id="Calendar",
        display_name="Calendar",
        category="Container",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=320,
        default_height=240,
        description="Monthly calendar widget",
        properties=[
            PropertyDef("grid_visible", "Show Grid", "bool", True, group="Appearance"),
            PropertyDef("navigation_bar", "Navigation Bar", "bool", True, group="Appearance"),
        ],
    ),
]


WIDGET_CATALOG += [
    # ── Display (extra) ──────────────────────────────────────────────────────
    WidgetDefinition(
        widget_id="Hyperlink",
        display_name="Hyperlink",
        category="Display",
        compatible_frameworks=["pyside6", "pyqt6", "tkinter"],
        default_width=160, default_height=24,
        description="Clickable text link that opens a URL.",
        properties=_common_props() + [
            PropertyDef("text", "Text", "str", "Visit site", group="Content"),
            PropertyDef("url", "URL", "str", "https://", group="Content"),
        ],
    ),
    WidgetDefinition(
        widget_id="LCDNumber",
        display_name="LCD Number",
        category="Display",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=140, default_height=60,
        description="Seven-segment numeric display, ideal for counters/clocks.",
        properties=_style_props() + [
            PropertyDef("value", "Value", "int", 0, group="Content"),
            PropertyDef("digit_count", "Digit Count", "int", 5, min_val=1, max_val=20, group="Appearance"),
        ],
    ),
    WidgetDefinition(
        widget_id="Avatar",
        display_name="Avatar",
        category="Display",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=64, default_height=64,
        description="Circular image, typically for user profile pictures.",
        properties=_style_props() + [
            PropertyDef("image_path", "Image (asset)", "asset", "", group="Content"),
            PropertyDef("corner_radius", "Corner Radius", "int", 32, min_val=0, max_val=80, group="Style"),
        ],
    ),
    WidgetDefinition(
        widget_id="Badge",
        display_name="Badge",
        category="Display",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=44, default_height=24,
        description="Small rounded label for counts or statuses (e.g. notifications).",
        properties=_common_props() + [
            PropertyDef("text", "Text", "str", "9+", group="Content"),
            PropertyDef("bg_color", "Background Color", "color", "#F7768E", group="Appearance"),
            PropertyDef("fg_color", "Foreground Color", "color", "#FFFFFF", group="Appearance"),
            PropertyDef("corner_radius", "Corner Radius", "int", 12, min_val=0, max_val=40, group="Style"),
        ],
    ),

    # ── Input (extra) ────────────────────────────────────────────────────────
    WidgetDefinition(
        widget_id="Dial",
        display_name="Dial",
        category="Input",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=80, default_height=80,
        description="Rotary dial control for selecting a value in a range.",
        properties=[
            PropertyDef("minimum", "Minimum", "int", 0, group="Behavior"),
            PropertyDef("maximum", "Maximum", "int", 100, group="Behavior"),
            PropertyDef("value", "Value", "int", 25, group="Behavior"),
            PropertyDef("notches_visible", "Show Notches", "bool", True, group="Appearance"),
        ],
    ),
    WidgetDefinition(
        widget_id="DateEdit",
        display_name="Date Picker",
        category="Input",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=160, default_height=34,
        description="Pick a calendar date with a popup calendar.",
        properties=_style_props() + [
            PropertyDef("calendar_popup", "Calendar Popup", "bool", True, group="Behavior"),
            PropertyDef("display_format", "Format", "str", "yyyy-MM-dd", group="Content"),
        ],
    ),
    WidgetDefinition(
        widget_id="TimeEdit",
        display_name="Time Picker",
        category="Input",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=140, default_height=34,
        description="Pick a time of day (HH:MM:SS).",
        properties=_style_props() + [
            PropertyDef("display_format", "Format", "str", "HH:mm:ss", group="Content"),
        ],
    ),
    WidgetDefinition(
        widget_id="FontComboBox",
        display_name="Font Selector",
        category="Input",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=200, default_height=34,
        description="Dropdown that lists all installed system fonts.",
        properties=_style_props(),
    ),
    WidgetDefinition(
        widget_id="ToolButton",
        display_name="Tool Button",
        category="Input",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=40, default_height=40,
        description="Compact icon button, typically used inside toolbars.",
        properties=_common_props() + [
            PropertyDef("icon", "Icon (asset)", "asset", "", group="Content"),
            PropertyDef("checkable", "Checkable", "bool", False, group="Behavior"),
        ],
    ),
    WidgetDefinition(
        widget_id="CommandLinkButton",
        display_name="Command Link",
        category="Input",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=260, default_height=60,
        description="Large Vista-style button with a title and a description line.",
        properties=_common_props() + [
            PropertyDef("text", "Title", "str", "Continue", group="Content"),
            PropertyDef("description", "Description", "str", "Proceed to the next step", group="Content"),
        ],
    ),

    # ── Container (extra) ────────────────────────────────────────────────────
    WidgetDefinition(
        widget_id="Card",
        display_name="Card",
        category="Container",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=240, default_height=160,
        can_have_children=True,
        description="Elevated rounded container with a shadow — modern card layout.",
        properties=_style_props() + [
            PropertyDef("bg_color", "Background Color", "color", "#FFFFFF", group="Appearance"),
            PropertyDef("corner_radius", "Corner Radius", "int", 12, min_val=0, max_val=80, group="Style"),
            PropertyDef("shadow", "Drop Shadow", "bool", True, group="Style"),
        ],
    ),
    WidgetDefinition(
        widget_id="StackedWidget",
        display_name="Stacked Pages",
        category="Container",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=400, default_height=280,
        can_have_children=True,
        description="Holds multiple child pages but shows one at a time — used for in-window navigation.",
        properties=[
            PropertyDef("current_index", "Current Index", "int", 0, min_val=0, group="Behavior"),
        ],
    ),
]


# Short Spanish explanations shown in the palette tooltip and Help reference.
WIDGET_DESCRIPTIONS_ES: dict[str, str] = {
    "Frame": "Contenedor genérico para agrupar y organizar otros widgets.",
    "ScrollArea": "Área con barras de desplazamiento para contenido grande.",
    "TabWidget": "Contenedor con pestañas; cada pestaña muestra una vista.",
    "Splitter": "Divide el espacio en paneles que el usuario puede redimensionar.",
    "Button": "Botón que ejecuta una acción al hacer clic.",
    "LineEdit": "Campo de texto de una sola línea para entradas cortas.",
    "TextEdit": "Editor de texto de varias líneas (notas, descripciones).",
    "ComboBox": "Lista desplegable para elegir una opción.",
    "CheckBox": "Casilla de verificación para opciones activadas/desactivadas.",
    "RadioButton": "Botón de opción exclusivo dentro de un grupo.",
    "Slider": "Control deslizante para elegir un valor en un rango.",
    "SpinBox": "Campo numérico con flechas para subir/bajar el valor.",
    "Switch": "Interruptor de encendido/apagado al estilo móvil.",
    "Label": "Texto estático para títulos, etiquetas o descripciones.",
    "ImageLabel": "Muestra una imagen importada desde los Assets.",
    "ProgressBar": "Barra que indica el progreso de una tarea (0–100%).",
    "Separator": "Línea divisoria horizontal o vertical entre secciones.",
    "MenuBar": "Barra de menús superior (Archivo, Editar, Ayuda…).",
    "ToolBar": "Barra de herramientas con botones de acceso rápido.",
    "StatusBar": "Barra inferior para mensajes de estado.",
    "GroupBox": "Marco con título que agrupa controles relacionados.",
    "TreeView": "Vista jerárquica en árbol (carpetas, categorías).",
    "TableView": "Tabla de filas y columnas para datos tabulares.",
    "ListWidget": "Lista vertical de elementos seleccionables.",
    "Calendar": "Calendario mensual para elegir fechas.",
    "Hyperlink": "Texto enlazado que abre una URL en el navegador.",
    "LCDNumber": "Display numérico de 7 segmentos (relojes, contadores).",
    "Avatar": "Imagen circular, ideal para fotos de perfil.",
    "Badge": "Etiqueta redondeada pequeña para contadores o estados.",
    "Dial": "Mando giratorio para seleccionar un valor.",
    "DateEdit": "Selector de fecha con calendario emergente.",
    "TimeEdit": "Selector de hora (HH:MM:SS).",
    "FontComboBox": "Desplegable con todas las fuentes del sistema.",
    "ToolButton": "Botón compacto con icono, típico de barras de herramientas.",
    "CommandLinkButton": "Botón grande con título y descripción (estilo asistente).",
    "Card": "Tarjeta elevada con esquinas redondeadas y sombra.",
    "StackedWidget": "Apila varias páginas y muestra una a la vez (navegación interna).",
    "Heading": "Título grande para encabezar secciones.",
    "Paragraph": "Bloque de texto de varias líneas con ajuste automático.",
    "SearchBar": "Campo de búsqueda con texto de ayuda.",
    "PlainTextEdit": "Editor de texto plano eficiente (logs, código).",
    "DoubleSpinBox": "Campo numérico que admite decimales.",
    "DateTimeEdit": "Selecciona fecha y hora juntas.",
    "ScrollBar": "Barra de desplazamiento independiente.",
    "ToolBox": "Acordeón vertical de secciones plegables.",
    "Spacer": "Espacio flexible invisible para separar widgets en layouts.",
}


def description_es(widget_id: str, fallback: str = "") -> str:
    return WIDGET_DESCRIPTIONS_ES.get(widget_id, fallback)


# Short, runnable PySide6 usage examples shown in the Help reference.
WIDGET_EXAMPLES: dict[str, str] = {
    "Frame": (
        "frame = QFrame(parent)\n"
        "frame.setGeometry(20, 20, 300, 200)\n"
        "frame.setStyleSheet('background:#222; border-radius:8px;')"
    ),
    "ScrollArea": (
        "scroll = QScrollArea(parent)\n"
        "scroll.setWidgetResizable(True)\n"
        "scroll.setWidget(contenido)"
    ),
    "TabWidget": (
        "tabs = QTabWidget(parent)\n"
        "tabs.addTab(QWidget(), 'General')\n"
        "tabs.addTab(QWidget(), 'Avanzado')"
    ),
    "Splitter": (
        "split = QSplitter(Qt.Horizontal, parent)\n"
        "split.addWidget(panel_izq)\n"
        "split.addWidget(panel_der)"
    ),
    "Button": (
        "btn = QPushButton('Aceptar', parent)\n"
        "btn.clicked.connect(lambda: print('clic'))"
    ),
    "LineEdit": (
        "campo = QLineEdit(parent)\n"
        "campo.setPlaceholderText('Escribe tu nombre')\n"
        "texto = campo.text()"
    ),
    "TextEdit": (
        "editor = QTextEdit(parent)\n"
        "editor.setPlainText('Hola mundo')\n"
        "contenido = editor.toPlainText()"
    ),
    "ComboBox": (
        "combo = QComboBox(parent)\n"
        "combo.addItems(['Rojo', 'Verde', 'Azul'])\n"
        "combo.currentTextChanged.connect(print)"
    ),
    "CheckBox": (
        "chk = QCheckBox('Acepto los términos', parent)\n"
        "chk.setChecked(True)\n"
        "if chk.isChecked(): ..."
    ),
    "RadioButton": (
        "op = QRadioButton('Opción A', parent)\n"
        "op.toggled.connect(lambda on: print(on))"
    ),
    "Slider": (
        "s = QSlider(Qt.Horizontal, parent)\n"
        "s.setRange(0, 100); s.setValue(50)\n"
        "s.valueChanged.connect(print)"
    ),
    "SpinBox": (
        "sp = QSpinBox(parent)\n"
        "sp.setRange(0, 10); sp.setValue(3)\n"
        "valor = sp.value()"
    ),
    "Switch": (
        "# CustomTkinter:\n"
        "sw = ctk.CTkSwitch(master, text='Modo oscuro')\n"
        "sw.select()  # activar"
    ),
    "Label": (
        "lbl = QLabel('Bienvenido', parent)\n"
        "lbl.setStyleSheet('color:#E0AF68; font-size:18px;')"
    ),
    "ImageLabel": (
        "img = QLabel(parent)\n"
        "img.setPixmap(QPixmap('assets/logo.png'))\n"
        "img.setScaledContents(True)"
    ),
    "ProgressBar": (
        "bar = QProgressBar(parent)\n"
        "bar.setRange(0, 100)\n"
        "bar.setValue(72)"
    ),
    "Separator": (
        "linea = QFrame(parent)\n"
        "linea.setFrameShape(QFrame.HLine)\n"
        "linea.setFrameShadow(QFrame.Sunken)"
    ),
    "MenuBar": (
        "barra = self.menuBar()\n"
        "archivo = barra.addMenu('Archivo')\n"
        "archivo.addAction('Salir', self.close)"
    ),
    "ToolBar": (
        "tb = QToolBar('Herramientas', parent)\n"
        "tb.addAction('Guardar', self.guardar)"
    ),
    "StatusBar": (
        "self.statusBar().showMessage('Listo', 3000)"
    ),
    "GroupBox": (
        "grupo = QGroupBox('Ajustes', parent)\n"
        "lay = QVBoxLayout(grupo)\n"
        "lay.addWidget(QCheckBox('Opción'))"
    ),
    "TreeView": (
        "tree = QTreeWidget(parent)\n"
        "tree.setHeaderLabels(['Nombre'])\n"
        "QTreeWidgetItem(tree, ['Raíz'])"
    ),
    "TableView": (
        "tabla = QTableWidget(3, 2, parent)\n"
        "tabla.setItem(0, 0, QTableWidgetItem('Celda'))"
    ),
    "ListWidget": (
        "lista = QListWidget(parent)\n"
        "lista.addItems(['Uno', 'Dos', 'Tres'])\n"
        "lista.currentTextChanged.connect(print)"
    ),
    "Calendar": (
        "cal = QCalendarWidget(parent)\n"
        "cal.selectionChanged.connect(\n"
        "    lambda: print(cal.selectedDate().toString()))"
    ),
    "Hyperlink": (
        "link = QLabel('<a href=\"https://python.org\">Python</a>', parent)\n"
        "link.setOpenExternalLinks(True)"
    ),
    "LCDNumber": (
        "lcd = QLCDNumber(parent)\n"
        "lcd.setDigitCount(5)\n"
        "lcd.display(1234)"
    ),
    "Avatar": (
        "ava = QLabel(parent)\n"
        "ava.setPixmap(QPixmap('assets/perfil.png'))\n"
        "ava.setStyleSheet('border-radius:32px;')"
    ),
    "Badge": (
        "badge = QLabel('9+', parent)\n"
        "badge.setStyleSheet('background:#F7768E; color:white;'\n"
        "    'border-radius:12px; padding:2px 8px;')"
    ),
    "Dial": (
        "dial = QDial(parent)\n"
        "dial.setRange(0, 100); dial.setValue(25)\n"
        "dial.valueChanged.connect(print)"
    ),
    "DateEdit": (
        "fecha = QDateEdit(parent)\n"
        "fecha.setCalendarPopup(True)\n"
        "print(fecha.date().toString('yyyy-MM-dd'))"
    ),
    "TimeEdit": (
        "hora = QTimeEdit(parent)\n"
        "print(hora.time().toString('HH:mm'))"
    ),
    "FontComboBox": (
        "fuentes = QFontComboBox(parent)\n"
        "fuentes.currentFontChanged.connect(\n"
        "    lambda f: print(f.family()))"
    ),
    "ToolButton": (
        "tbtn = QToolButton(parent)\n"
        "tbtn.setIcon(QIcon('assets/save.png'))\n"
        "tbtn.clicked.connect(self.guardar)"
    ),
    "CommandLinkButton": (
        "cmd = QCommandLinkButton('Continuar', 'Ir al siguiente paso', parent)\n"
        "cmd.clicked.connect(self.siguiente)"
    ),
    "Card": (
        "card = QFrame(parent)\n"
        "card.setStyleSheet('background:white; border-radius:12px;')\n"
        "efecto = QGraphicsDropShadowEffect(); efecto.setBlurRadius(18)\n"
        "card.setGraphicsEffect(efecto)"
    ),
    "StackedWidget": (
        "stack = QStackedWidget(parent)\n"
        "stack.addWidget(pagina1)\n"
        "stack.addWidget(pagina2)\n"
        "stack.setCurrentIndex(1)  # cambiar de página"
    ),
    "Heading": (
        "titulo = QLabel('Mi Sección', parent)\n"
        "titulo.setStyleSheet('font-size:22px; font-weight:bold;')"
    ),
    "Paragraph": (
        "p = QLabel('Texto largo...', parent)\n"
        "p.setWordWrap(True)"
    ),
    "SearchBar": (
        "buscar = QLineEdit(parent)\n"
        "buscar.setPlaceholderText('Buscar...')\n"
        "buscar.textChanged.connect(filtrar)"
    ),
    "PlainTextEdit": (
        "log = QPlainTextEdit(parent)\n"
        "log.appendPlainText('Línea de registro')"
    ),
    "DoubleSpinBox": (
        "precio = QDoubleSpinBox(parent)\n"
        "precio.setRange(0, 9999.99); precio.setValue(19.99)"
    ),
    "DateTimeEdit": (
        "dt = QDateTimeEdit(parent)\n"
        "print(dt.dateTime().toString())"
    ),
    "ScrollBar": (
        "sb = QScrollBar(Qt.Horizontal, parent)\n"
        "sb.valueChanged.connect(print)"
    ),
    "ToolBox": (
        "box = QToolBox(parent)\n"
        "box.addItem(QWidget(), 'Sección 1')\n"
        "box.addItem(QWidget(), 'Sección 2')"
    ),
    "Spacer": (
        "from PySide6.QtWidgets import QSpacerItem, QSizePolicy\n"
        "layout.addStretch()  # empuja los widgets"
    ),
}


def widget_example(widget_id: str) -> str:
    return WIDGET_EXAMPLES.get(widget_id, "# Arrástralo al lienzo y ajusta sus propiedades.")


def widgets_for_framework(framework: str) -> list[WidgetDefinition]:
    """Return widgets compatible with a framework. 'mixed'/'all' returns everything."""
    if framework in ("mixed", "all", "", None):
        return list(WIDGET_CATALOG)
    return [wd for wd in WIDGET_CATALOG if framework in wd.compatible_frameworks]


WIDGET_CATALOG += [
    WidgetDefinition(
        widget_id="Heading", display_name="Heading (Título)", category="Display",
        compatible_frameworks=["tkinter", "customtkinter", "pyside6", "pyqt6"],
        default_width=240, default_height=40,
        description="Large heading text for section titles.",
        properties=[
            PropertyDef("text", "Text", "str", "Título", group="Content"),
            PropertyDef("font_size", "Font Size", "int", 22, min_val=10, max_val=72, group="Font"),
            PropertyDef("font_bold", "Bold", "bool", True, group="Font"),
            PropertyDef("fg_color", "Color", "color", "#222222", group="Appearance"),
            PropertyDef("alignment", "Alignment", "choice", "left",
                        choices=["left", "center", "right"], group="Appearance"),
        ],
    ),
    WidgetDefinition(
        widget_id="Paragraph", display_name="Paragraph (Párrafo)", category="Display",
        compatible_frameworks=["tkinter", "customtkinter", "pyside6", "pyqt6"],
        default_width=300, default_height=80,
        description="Multi-line wrapped body text.",
        properties=[
            PropertyDef("text", "Text", "str", "Texto de párrafo de ejemplo.", group="Content"),
            PropertyDef("font_size", "Font Size", "int", 12, min_val=6, max_val=40, group="Font"),
            PropertyDef("fg_color", "Color", "color", "#444444", group="Appearance"),
        ],
    ),
    WidgetDefinition(
        widget_id="SearchBar", display_name="Search Bar", category="Input",
        compatible_frameworks=["pyside6", "pyqt6", "tkinter"],
        default_width=240, default_height=34,
        description="Text field styled for searching with a placeholder.",
        properties=_style_props() + [
            PropertyDef("placeholder", "Placeholder", "str", "Buscar...", group="Content"),
        ],
    ),
    WidgetDefinition(
        widget_id="PlainTextEdit", display_name="Plain Text Edit", category="Input",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=320, default_height=140,
        description="Efficient multi-line plain text editor (logs, code).",
        properties=_style_props() + [
            PropertyDef("text", "Text", "str", "", group="Content"),
            PropertyDef("read_only", "Read Only", "bool", False, group="Behavior"),
        ],
    ),
    WidgetDefinition(
        widget_id="DoubleSpinBox", display_name="Decimal Spin Box", category="Input",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=120, default_height=34,
        description="Numeric input that accepts decimal values.",
        properties=[
            PropertyDef("minimum", "Minimum", "float", 0.0, group="Behavior"),
            PropertyDef("maximum", "Maximum", "float", 100.0, group="Behavior"),
            PropertyDef("value", "Value", "float", 0.0, group="Behavior"),
        ],
    ),
    WidgetDefinition(
        widget_id="DateTimeEdit", display_name="Date & Time Picker", category="Input",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=200, default_height=34,
        description="Pick a date and a time together.",
        properties=_style_props(),
    ),
    WidgetDefinition(
        widget_id="ScrollBar", display_name="Scroll Bar", category="Input",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=200, default_height=18,
        description="Standalone scroll bar control.",
        properties=[
            PropertyDef("orientation", "Orientation", "choice", "horizontal",
                        choices=["horizontal", "vertical"], group="Layout"),
        ],
    ),
    WidgetDefinition(
        widget_id="ToolBox", display_name="Tool Box", category="Container",
        compatible_frameworks=["pyside6", "pyqt6"],
        default_width=240, default_height=300, can_have_children=True,
        description="Vertical accordion of collapsible sections.",
        properties=[],
    ),
    WidgetDefinition(
        widget_id="Spacer", display_name="Spacer (Espaciador)", category="Layout",
        compatible_frameworks=["tkinter", "customtkinter", "pyside6", "pyqt6"],
        default_width=80, default_height=80,
        description="Invisible flexible space to push widgets apart in layouts.",
        properties=[],
    ),
]


def widget_help_entries() -> list[dict]:
    """Return [{name, category, description, frameworks}] for the Help reference."""
    entries = []
    for wd in WIDGET_CATALOG:
        entries.append({
            "name": wd.display_name,
            "id": wd.widget_id,
            "category": wd.category,
            "description": description_es(wd.widget_id, wd.description) or "(sin descripción)",
            "description_en": wd.description,
            "frameworks": ", ".join(wd.compatible_frameworks),
            "can_have_children": wd.can_have_children,
            "example": widget_example(wd.widget_id),
        })
    return entries


def build_catalog() -> dict[str, WidgetDefinition]:
    return {wd.widget_id: wd for wd in WIDGET_CATALOG}
