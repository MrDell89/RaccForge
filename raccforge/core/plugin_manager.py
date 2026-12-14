"""
Plugin discovery and lifecycle management.
"""
import importlib
import importlib.util
import sys
from pathlib import Path
from raccforge.plugins.base_plugin import BasePlugin


class PluginManager:
    def __init__(self, plugin_dirs: list[Path] | None = None):
        self._plugins: dict[str, BasePlugin] = {}
        self._plugin_dirs = plugin_dirs or []
        built_in = Path(__file__).parent.parent / "plugins"
        if built_in not in self._plugin_dirs:
            self._plugin_dirs.append(built_in)

    def discover(self):
        for plugin_dir in self._plugin_dirs:
            if not plugin_dir.exists():
                continue
            for path in plugin_dir.glob("*/plugin.py"):
                self._load_from_path(path)

    def _load_from_path(self, path: Path):
        module_name = f"_raccforge_plugin_{path.parent.name}"
        spec = importlib.util.spec_from_file_location(module_name, path)
        if spec is None:
            return
        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        try:
            spec.loader.exec_module(module)
            if hasattr(module, "Plugin"):
                plugin: BasePlugin = module.Plugin()
                self._plugins[plugin.name] = plugin
                plugin.initialize()
        except Exception as exc:
            print(f"[PluginManager] Failed to load {path}: {exc}")

    def get_plugin(self, name: str) -> BasePlugin | None:
        return self._plugins.get(name)

    def list_plugins(self) -> list[BasePlugin]:
        return list(self._plugins.values())

    def disable_plugin(self, name: str):
        plugin = self._plugins.get(name)
        if plugin:
            plugin.teardown()
            del self._plugins[name]
