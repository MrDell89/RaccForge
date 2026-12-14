"""
Widget clipboard — copy/cut/paste of WidgetNode subtrees.
Deep-clones nodes with fresh ids so pasted widgets are independent.
"""
from __future__ import annotations
import copy
import uuid
from raccforge.models.ui_model import WidgetNode


class WidgetClipboard:
    _instance = None

    def __init__(self):
        self._buffer: list[WidgetNode] = []

    @classmethod
    def instance(cls) -> "WidgetClipboard":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def copy(self, nodes: list[WidgetNode]):
        """Store deep copies of the given nodes."""
        self._buffer = [self._clone(n) for n in nodes]

    def has_content(self) -> bool:
        return bool(self._buffer)

    def paste(self, offset: float = 16.0) -> list[WidgetNode]:
        """Return fresh clones (new ids) of the buffered nodes, offset slightly."""
        result = []
        for node in self._buffer:
            clone = self._clone(node)
            clone.x += offset
            clone.y += offset
            result.append(clone)
        return result

    # ------------------------------------------------------------------ helpers

    def _clone(self, node: WidgetNode) -> WidgetNode:
        clone = copy.deepcopy(node)
        self._reassign_ids(clone)
        return clone

    def _reassign_ids(self, node: WidgetNode, parent_id: str | None = None):
        node.node_id = str(uuid.uuid4())
        node.parent_id = parent_id
        # give a fresh variable name suffix to avoid collisions
        base = node.name.rsplit("_", 1)[0] if "_" in node.name else node.name
        node.name = f"{base}_{node.node_id[:6]}"
        for child in node.children:
            self._reassign_ids(child, node.node_id)


clipboard = WidgetClipboard.instance()
