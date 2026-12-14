"""
Command pattern — Undo/Redo history manager.
"""
from __future__ import annotations
from abc import ABC, abstractmethod
from raccforge.core.event_bus import bus


class Command(ABC):
    description: str = "Command"

    @abstractmethod
    def execute(self):
        ...

    @abstractmethod
    def undo(self):
        ...


class HistoryManager:
    def __init__(self, max_steps: int = 200):
        self._undo_stack: list[Command] = []
        self._redo_stack: list[Command] = []
        self._max = max_steps

    def execute(self, command: Command):
        command.execute()
        self._undo_stack.append(command)
        self._redo_stack.clear()
        if len(self._undo_stack) > self._max:
            self._undo_stack.pop(0)
        self._emit()

    def undo(self):
        if not self._undo_stack:
            return
        cmd = self._undo_stack.pop()
        cmd.undo()
        self._redo_stack.append(cmd)
        self._emit()

    def redo(self):
        if not self._redo_stack:
            return
        cmd = self._redo_stack.pop()
        cmd.execute()
        self._undo_stack.append(cmd)
        self._emit()

    def can_undo(self) -> bool:
        return bool(self._undo_stack)

    def can_redo(self) -> bool:
        return bool(self._redo_stack)

    def clear(self):
        self._undo_stack.clear()
        self._redo_stack.clear()
        self._emit()

    def _emit(self):
        bus.undo_available.emit(self.can_undo())
        bus.redo_available.emit(self.can_redo())
        bus.history_changed.emit()

    def undo_description(self) -> str:
        return self._undo_stack[-1].description if self._undo_stack else ""

    def redo_description(self) -> str:
        return self._redo_stack[-1].description if self._redo_stack else ""


# ------------------------------------------------------------------ built-in commands

class AddWidgetCommand(Command):
    def __init__(self, page, widget_node, parent_node=None):
        self._page = page
        self._widget = widget_node
        self._parent = parent_node or page.root
        self.description = f"Add {widget_node.widget_type}"

    def execute(self):
        self._parent.add_child(self._widget)
        bus.widget_added.emit(self._widget)

    def undo(self):
        self._parent.remove_child(self._widget.node_id)
        bus.widget_removed.emit(self._widget.node_id)


class RemoveWidgetCommand(Command):
    def __init__(self, page, widget_node, parent_node):
        self._page = page
        self._widget = widget_node
        self._parent = parent_node
        self.description = f"Delete {widget_node.widget_type}"

    def execute(self):
        self._parent.remove_child(self._widget.node_id)
        bus.widget_removed.emit(self._widget.node_id)

    def undo(self):
        self._parent.add_child(self._widget)
        bus.widget_added.emit(self._widget)


class MoveWidgetCommand(Command):
    def __init__(self, widget_node, new_x: float, new_y: float):
        self._node = widget_node
        self._old_x, self._old_y = widget_node.x, widget_node.y
        self._new_x, self._new_y = new_x, new_y
        self.description = f"Move {widget_node.widget_type}"

    def execute(self):
        self._node.x, self._node.y = self._new_x, self._new_y
        bus.widget_moved.emit(self._node.node_id, self._new_x, self._new_y)

    def undo(self):
        self._node.x, self._node.y = self._old_x, self._old_y
        bus.widget_moved.emit(self._node.node_id, self._old_x, self._old_y)


class SetPropertyCommand(Command):
    def __init__(self, widget_node, prop: str, new_value):
        self._node = widget_node
        self._prop = prop
        self._old = widget_node.properties.get(prop)
        self._new = new_value
        self.description = f"Set {prop}"

    def execute(self):
        self._node.properties[self._prop] = self._new
        bus.widget_property_changed.emit(self._node.node_id, self._prop, self._new)

    def undo(self):
        if self._old is None:
            self._node.properties.pop(self._prop, None)
        else:
            self._node.properties[self._prop] = self._old
        bus.widget_property_changed.emit(self._node.node_id, self._prop, self._old)
