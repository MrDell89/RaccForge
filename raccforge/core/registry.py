"""
Global service registry — single point of access for core services.
"""
from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from raccforge.models.project_model import ProjectModel
    from raccforge.utils.history import HistoryManager
    from raccforge.core.plugin_manager import PluginManager


class Registry:
    _instance = None

    def __init__(self):
        self._project: "ProjectModel | None" = None
        self._history: "HistoryManager | None" = None
        self._plugins: "PluginManager | None" = None
        self._exporters: dict = {}
        self._importers: dict = {}
        self._widget_catalog: dict = {}

    @classmethod
    def instance(cls) -> "Registry":
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @property
    def project(self):
        return self._project

    @project.setter
    def project(self, value):
        self._project = value

    @property
    def history(self):
        return self._history

    @history.setter
    def history(self, value):
        self._history = value

    @property
    def plugins(self):
        return self._plugins

    @plugins.setter
    def plugins(self, value):
        self._plugins = value

    def register_exporter(self, framework: str, exporter):
        self._exporters[framework] = exporter

    def get_exporter(self, framework: str):
        return self._exporters.get(framework)

    def register_importer(self, name: str, importer):
        self._importers[name] = importer

    def get_importer(self, name: str):
        return self._importers.get(name)

    def register_widget(self, widget_def):
        self._widget_catalog[widget_def.widget_id] = widget_def

    def get_widget_def(self, widget_id: str):
        return self._widget_catalog.get(widget_id)

    def get_all_widgets(self) -> dict:
        return dict(self._widget_catalog)


registry = Registry.instance()
