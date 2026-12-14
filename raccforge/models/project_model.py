"""
Project model — top-level container for a RaccForge design project.
"""
from __future__ import annotations
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from raccforge.models.ui_model import PageModel
from raccforge.models.navigation import Transition


SCHEMA_VERSION = "1.0"


@dataclass
class ProjectModel:
    name: str = "Untitled Project"
    project_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    schema_version: str = SCHEMA_VERSION

    # Target framework for export.
    # "mixed" = design with all widgets available (default); pick a concrete
    # framework at export time.
    target_framework: str = "mixed"         # mixed | tkinter | customtkinter | pyside6 | pyqt6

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

    # Navigation / correlations between pages
    transitions: list[Transition] = field(default_factory=list)

    # Navigation strategy used on export
    navigation_mode: str = "stacked"   # stacked (QStackedWidget) | windows

    def __post_init__(self):
        if not self.pages:
            self.pages.append(PageModel())

    # ------------------------------------------------------------------ transitions
    def add_transition(self, transition: Transition):
        self.transitions.append(transition)

    def remove_transition(self, transition_id: str) -> bool:
        before = len(self.transitions)
        self.transitions = [t for t in self.transitions if t.transition_id != transition_id]
        return len(self.transitions) < before

    def transitions_from(self, page_id: str) -> list[Transition]:
        return [t for t in self.transitions if t.source_page_id == page_id]

    def page_by_id(self, page_id: str) -> PageModel | None:
        for p in self.pages:
            if p.page_id == page_id:
                return p
        return None

    def find_widget(self, node_id: str):
        for page in self.pages:
            found = page.root.find(node_id)
            if found:
                return found, page
        return None, None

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
            "navigation_mode": self.navigation_mode,
            "transitions": [t.to_dict() for t in self.transitions],
        }

    @classmethod
    def from_dict(cls, data: dict) -> ProjectModel:
        pages_data = data.pop("pages", [])
        transitions_data = data.pop("transitions", [])
        venv_raw = data.pop("venv_path", None)
        out_raw = data.pop("output_dir", None)
        proj = cls(**{k: v for k, v in data.items()
                      if k not in ("pages", "venv_path", "output_dir", "transitions")})
        proj.pages = [PageModel.from_dict(pd) for pd in pages_data]
        if not proj.pages:
            proj.pages = [PageModel()]
        proj.transitions = [Transition.from_dict(td) for td in transitions_data]
        proj.venv_path = Path(venv_raw) if venv_raw else None
        proj.output_dir = Path(out_raw) if out_raw else None
        return proj
