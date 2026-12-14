"""
Asset manager — imports images/files into the project and tracks them so they
can be (a) previewed in the designer and (b) copied next to the exported code
with a stable relative path that the generated code references via a variable.
"""
from __future__ import annotations
import shutil
from pathlib import Path

from raccforge.core.registry import registry


IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".svg", ".ico", ".webp"}


class AssetManager:
    """
    Assets live in a sibling 'assets/' folder next to the .rfproj file while
    designing. The project stores {key: relative_path} in project.assets.
    """

    @staticmethod
    def assets_dir() -> Path | None:
        project = registry.project
        if not project or not project.file_path:
            # Fall back to a temp project-local assets folder
            return None
        base = Path(project.file_path).parent / "assets"
        base.mkdir(parents=True, exist_ok=True)
        return base

    @staticmethod
    def import_asset(source: Path) -> str | None:
        """
        Copy `source` into the project's assets folder and register it.
        Returns the asset key (filename), or None on failure.
        """
        project = registry.project
        if not project:
            return None
        source = Path(source)
        if not source.exists():
            return None

        key = source.name
        # Ensure unique key
        existing = set(project.assets.keys())
        if key in existing and project.assets.get(key) != f"assets/{key}":
            stem, suffix = source.stem, source.suffix
            i = 1
            while f"{stem}_{i}{suffix}" in existing:
                i += 1
            key = f"{stem}_{i}{suffix}"

        dest_dir = AssetManager.assets_dir()
        if dest_dir is not None:
            try:
                shutil.copy2(source, dest_dir / key)
            except (shutil.SameFileError, OSError):
                pass
            project.assets[key] = f"assets/{key}"
        else:
            # No saved project yet — store the absolute source path
            project.assets[key] = str(source)
        return key

    @staticmethod
    def resolve(key: str) -> Path | None:
        """Return the absolute path of an asset for previewing."""
        project = registry.project
        if not project or key not in project.assets:
            return None
        rel = project.assets[key]
        p = Path(rel)
        if p.is_absolute() and p.exists():
            return p
        if project.file_path:
            candidate = Path(project.file_path).parent / rel
            if candidate.exists():
                return candidate
        return p if p.exists() else None

    @staticmethod
    def export_relpath(key: str) -> str:
        """The relative path used inside generated code, e.g. 'assets/logo.png'."""
        project = registry.project
        if project and key in project.assets:
            rel = project.assets[key]
            if not Path(rel).is_absolute():
                return rel
        return f"assets/{key}"

    @staticmethod
    def copy_assets_to(output_dir: Path):
        """Copy all registered assets into <output_dir>/assets/ for export."""
        project = registry.project
        if not project or not project.assets:
            return
        dest = Path(output_dir) / "assets"
        dest.mkdir(parents=True, exist_ok=True)
        for key in project.assets:
            src = AssetManager.resolve(key)
            if src and src.exists():
                try:
                    shutil.copy2(src, dest / key)
                except OSError:
                    pass

    @staticmethod
    def remove_asset(key: str):
        project = registry.project
        if project and key in project.assets:
            del project.assets[key]

    @staticmethod
    def is_image(key: str) -> bool:
        return Path(key).suffix.lower() in IMAGE_EXTS
