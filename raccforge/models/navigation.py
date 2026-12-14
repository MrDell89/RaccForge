"""
Navigation / correlation model — links pages together through triggers
(button clicks / actions) guarded by optional conditions.

A Transition says: "When <trigger_event> fires on <source widget>, if all
<conditions> are met, navigate from <source_page> to <target_page>."
"""
from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from typing import Any


# Supported comparison operators for conditions
OPERATORS = ["==", "!=", ">", "<", ">=", "<=", "is_empty", "not_empty", "is_checked", "not_checked"]

# Events that can trigger a transition, per widget kind
TRIGGER_EVENTS = ["clicked", "submitted", "toggled", "changed", "double_clicked"]


@dataclass
class Condition:
    """A single guard condition evaluated against a widget's runtime value."""
    widget_id: str = ""             # node_id of the widget to inspect
    widget_name: str = ""           # cached for display / codegen
    property: str = "text"          # which runtime property: text | checked | value | current_text
    operator: str = "not_empty"     # one of OPERATORS
    value: Any = ""                 # comparison value (ignored for unary ops)

    def to_dict(self) -> dict:
        return {
            "widget_id": self.widget_id,
            "widget_name": self.widget_name,
            "property": self.property,
            "operator": self.operator,
            "value": self.value,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Condition":
        return cls(**data)

    def describe(self) -> str:
        unary = {"is_empty": "está vacío", "not_empty": "no está vacío",
                 "is_checked": "está marcado", "not_checked": "no está marcado"}
        if self.operator in unary:
            return f"{self.widget_name}.{self.property} {unary[self.operator]}"
        return f"{self.widget_name}.{self.property} {self.operator} {self.value!r}"


@dataclass
class Transition:
    """A navigation link from one page to another."""
    transition_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = "Transición"
    source_page_id: str = ""
    target_page_id: str = ""
    trigger_widget_id: str = ""     # the button/widget that fires it
    trigger_widget_name: str = ""   # cached for display / codegen
    trigger_event: str = "clicked"
    conditions: list[Condition] = field(default_factory=list)
    condition_logic: str = "AND"    # AND | OR — how to combine multiple conditions

    def to_dict(self) -> dict:
        return {
            "transition_id": self.transition_id,
            "name": self.name,
            "source_page_id": self.source_page_id,
            "target_page_id": self.target_page_id,
            "trigger_widget_id": self.trigger_widget_id,
            "trigger_widget_name": self.trigger_widget_name,
            "trigger_event": self.trigger_event,
            "condition_logic": self.condition_logic,
            "conditions": [c.to_dict() for c in self.conditions],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Transition":
        conds = data.pop("conditions", [])
        t = cls(**data)
        t.conditions = [Condition.from_dict(c) for c in conds]
        return t
