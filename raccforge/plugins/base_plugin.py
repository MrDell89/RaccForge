"""
Base class for all RaccForge plugins.
"""
from abc import ABC, abstractmethod


class BasePlugin(ABC):
    name: str = "unnamed"
    version: str = "0.1.0"
    description: str = ""
    author: str = ""

    @abstractmethod
    def initialize(self):
        """Called when plugin is loaded."""

    def teardown(self):
        """Called when plugin is unloaded."""

    def get_widget_definitions(self) -> list:
        """Return additional widget definitions provided by this plugin."""
        return []

    def get_exporters(self) -> dict:
        """Return {framework_name: ExporterClass} provided by this plugin."""
        return {}

    def get_menu_actions(self) -> list:
        """Return QActions to add to the application menus."""
        return []
