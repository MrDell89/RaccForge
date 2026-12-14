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

    # Event handlers — {event_name: python_code_body}
    # e.g. {"clicked": "print('hi')\nself.close()"}
    events: dict[str, str] = field(default_factory=dict)

    # Visual signal→slot connections (Qt Designer style)
    # each: {"signal": "clicked", "receiver_id": "...", "receiver_name": "txt",
    #        "slot": "clear"}
    signal_connections: list[dict] = field(default_factory=list)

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

    def move_child(self, node_id: str, delta: int) -> bool:
        """Move a child up (-1) or down (+1) in z-order. Returns True if moved."""
        for i, child in enumerate(self.children):
            if child.node_id == node_id:
                j = i + delta
                if 0 <= j < len(self.children):
                    self.children[i], self.children[j] = self.children[j], self.children[i]
                    return True
                return False
        return False

    def find_parent(self, node_id: str) -> "WidgetNode | None":
        for child in self.children:
            if child.node_id == node_id:
                return self
            found = child.find_parent(node_id)
            if found:
                return found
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
            "events": self.events,
            "signal_connections": self.signal_connections,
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
    background_image: str = ""          # asset key (optional)
    background_mode: str = "color"      # color | image | gradient
    gradient_end_color: str = "#FFFFFF" # used when background_mode == gradient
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
            "background_image": self.background_image,
            "background_mode": self.background_mode,
            "gradient_end_color": self.gradient_end_color,
            "root": self.root.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> PageModel:
        root_data = data.pop("root", None)
        page = cls(**data)
        if root_data:
            page.root = WidgetNode.from_dict(root_data)
        return page
