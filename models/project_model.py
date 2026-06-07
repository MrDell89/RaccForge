"""
Project model — top-level container for a RaccForge design project.
"""
from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from raccforge.models.ui_model import PageModel


SCHEMA_VERSION = "1.0"


@dataclass
class ProjectModel:
    name: str = "Untitled Project"
    project_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    schema_version: str = SCHEMA_VERSION

    # Target framework for export
    target_framework: str = "pyside6"       # tkinter | customtkinter | pyside6 | pyqt6

    # File paths
    file_path: Path | None = None           # .rfproj file path
    output_dir: Path | None = None          # where code is exported

    # Pages
    pages: list[PageModel] = field(default_factory=list)
    active_page_index: int = 0

    # Project metadata
    author: str = ""
    description: str = ""
    python_version: str = "3.11"
    venv_path: Path | None = None

    # Assets
    assets: dict[str, str] = field(default_factory=dict)   # name -> relative path

    def __post_init__(self):
        if not self.pages:
            self.pages.append(PageModel())

    @property
    def active_page(self) -> PageModel:
        return self.pages[self.active_page_index]

    def add_page(self, name: str | None = None) -> PageModel:
        page = PageModel(name=name or f"Page {len(self.pages) + 1}")
        self.pages.append(page)
        return page

    def remove_page(self, page_id: str) -> bool:
        if len(self.pages) <= 1:
            return False
        self.pages = [p for p in self.pages if p.page_id != page_id]
        self.active_page_index = min(self.active_page_index, len(self.pages) - 1)
        return True

    def to_dict(self) -> dict:
        return {
            "schema_version": self.schema_version,
            "project_id": self.project_id,
            "name": self.name,
            "target_framework": self.target_framework,
            "author": self.author,
            "description": self.description,
            "python_version": self.python_version,
            "venv_path": str(self.venv_path) if self.venv_path else None,
            "output_dir": str(self.output_dir) if self.output_dir else None,
            "active_page_index": self.active_page_index,
            "pages": [p.to_dict() for p in self.pages],
            "assets": self.assets,
        }

    @classmethod
    def from_dict(cls, data: dict) -> ProjectModel:
        pages_data = data.pop("pages", [])
        venv_raw = data.pop("venv_path", None)
        out_raw = data.pop("output_dir", None)
        proj = cls(**{k: v for k, v in data.items()
                      if k not in ("pages", "venv_path", "output_dir")})
        proj.pages = [PageModel.from_dict(pd) for pd in pages_data]
        if not proj.pages:
            proj.pages = [PageModel()]
        proj.venv_path = Path(venv_raw) if venv_raw else None
        proj.output_dir = Path(out_raw) if out_raw else None
        return proj
