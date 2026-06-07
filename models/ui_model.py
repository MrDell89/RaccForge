"""
Universal UI Model — framework-agnostic tree of widget nodes.
This is the single source of truth for the designer canvas.
"""
from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from typing import Any


@dataclass
class WidgetNode:
    """A single widget in the UI tree."""
    widget_type: str                          # e.g. "Button", "Label", "Frame"
    framework_hint: str = "generic"           # tkinter | customtkinter | pyside6 | pyqt6
    node_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""                            # variable name in generated code
    parent_id: str | None = None

    # Geometry (canvas coordinates)
    x: float = 0.0
    y: float = 0.0
    width: float = 120.0
    height: float = 36.0

    # Properties bag — framework-specific values
    properties: dict[str, Any] = field(default_factory=dict)

    # Layout metadata
    layout_mode: str = "absolute"             # absolute | grid | pack | flex
    layout_props: dict[str, Any] = field(default_factory=dict)

    # Children (ordered)
    children: list[WidgetNode] = field(default_factory=list)

    # Visual hints for the designer only (not exported)
    designer_meta: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        if not self.name:
            self.name = f"{self.widget_type.lower()}_{self.node_id[:6]}"

    # ------------------------------------------------------------------ tree ops
    def add_child(self, child: WidgetNode):
        child.parent_id = self.node_id
        self.children.append(child)

    def remove_child(self, node_id: str) -> WidgetNode | None:
        for i, child in enumerate(self.children):
            if child.node_id == node_id:
                self.children.pop(i)
                return child
        return None

    def find(self, node_id: str) -> WidgetNode | None:
        if self.node_id == node_id:
            return self
        for child in self.children:
            result = child.find(node_id)
            if result:
                return result
        return None

    def flat_list(self) -> list[WidgetNode]:
        result = [self]
        for child in self.children:
            result.extend(child.flat_list())
        return result

    def to_dict(self) -> dict:
        return {
            "node_id": self.node_id,
            "widget_type": self.widget_type,
            "framework_hint": self.framework_hint,
            "name": self.name,
            "parent_id": self.parent_id,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
            "properties": self.properties,
            "layout_mode": self.layout_mode,
            "layout_props": self.layout_props,
            "children": [c.to_dict() for c in self.children],
            "designer_meta": self.designer_meta,
        }

    @classmethod
    def from_dict(cls, data: dict) -> WidgetNode:
        children_data = data.pop("children", [])
        node = cls(**{k: v for k, v in data.items() if k != "children"})
        for cd in children_data:
            node.children.append(cls.from_dict(cd))
        return node


@dataclass
class PageModel:
    """A single page/screen in a multi-page project."""
    page_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "Page 1"
    width: float = 1280.0
    height: float = 720.0
    background_color: str = "#F0F0F0"
    root: WidgetNode = field(default_factory=lambda: WidgetNode(
        widget_type="Window", name="root"
    ))

    def to_dict(self) -> dict:
        return {
            "page_id": self.page_id,
            "name": self.name,
            "width": self.width,
            "height": self.height,
            "background_color": self.background_color,
            "root": self.root.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> PageModel:
        root_data = data.pop("root", None)
        page = cls(**data)
        if root_data:
            page.root = WidgetNode.from_dict(root_data)
        return page
