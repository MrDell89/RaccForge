"""
JSON serialization/deserialization for .rfproj files.
"""
import json
from pathlib import Path
from raccforge.models.project_model import ProjectModel


class ProjectSerializer:
    EXTENSION = ".rfproj"

    @staticmethod
    def save(project: ProjectModel, path: Path | None = None) -> Path:
        target = path or project.file_path
        if target is None:
            raise ValueError("No file path specified")
        target = Path(target)
        if target.suffix != ProjectSerializer.EXTENSION:
            target = target.with_suffix(ProjectSerializer.EXTENSION)
        target.parent.mkdir(parents=True, exist_ok=True)
        data = project.to_dict()
        with open(target, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        project.file_path = target
        return target

    @staticmethod
    def load(path: Path) -> ProjectModel:
        path = Path(path)
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        project = ProjectModel.from_dict(data)
        project.file_path = path
        return project

    @staticmethod
    def export_page_json(page, path: Path):
        path = Path(path)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(page.to_dict(), f, indent=2)
