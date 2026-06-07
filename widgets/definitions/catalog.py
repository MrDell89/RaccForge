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
        PropertyDef("fg_color", "Foreground Color", "color", "#000000", group="Appearance"),
        PropertyDef("bg_color", "Background Color", "color", "#FFFFFF", group="Appearance"),
        PropertyDef("tooltip", "Tooltip", "str", "", group="Behavior"),
        PropertyDef("enabled", "Enabled", "bool", True, group="Behavior"),
        PropertyDef("visible", "Visible", "bool", True, group="Behavior"),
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


def build_catalog() -> dict[str, WidgetDefinition]:
    return {wd.widget_id: wd for wd in WIDGET_CATALOG}
