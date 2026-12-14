"""
Ready-to-use project templates. Each builder returns a fully populated
ProjectModel so users can start from a working UI (Login, Dashboard, CRUD…)
instead of a blank canvas.
"""
from __future__ import annotations
from dataclasses import dataclass
from typing import Callable

from raccforge.models.project_model import ProjectModel
from raccforge.models.ui_model import PageModel, WidgetNode
from raccforge.models.navigation import Transition, Condition


# ------------------------------------------------------------------ helper

def _n(widget_type, name, x, y, w, h, **props) -> WidgetNode:
    node = WidgetNode(widget_type=widget_type, name=name, x=x, y=y, width=w, height=h)
    node.properties.update(props)
    return node


# ================================================================== LOGIN

def build_login() -> ProjectModel:
    page = PageModel(name="Login", width=420, height=520, background_color="#1E1E2E")
    r = page.root
    r.add_child(_n("Heading", "lbl_title", 60, 50, 300, 50,
                   text="Iniciar sesión", font_size=26, font_bold=True,
                   fg_color="#E0AF68", alignment="center"))
    r.add_child(_n("Label", "lbl_sub", 60, 105, 300, 24,
                   text="Bienvenido de nuevo", font_size=12,
                   fg_color="#A0A0B0", alignment="center"))
    r.add_child(_n("Label", "lbl_user", 60, 160, 300, 22, text="Usuario", fg_color="#CCC"))
    r.add_child(_n("LineEdit", "txt_user", 60, 184, 300, 40,
                   placeholder="tu@correo.com", bg_color="#2A2A3C", fg_color="#FFF",
                   corner_radius=8))
    r.add_child(_n("Label", "lbl_pass", 60, 238, 300, 22, text="Contraseña", fg_color="#CCC"))
    r.add_child(_n("LineEdit", "txt_pass", 60, 262, 300, 40,
                   placeholder="••••••••", echo_mode="password",
                   bg_color="#2A2A3C", fg_color="#FFF", corner_radius=8))
    r.add_child(_n("CheckBox", "chk_remember", 60, 314, 200, 26,
                   text="Recordarme", checked=True, fg_color="#A0A0B0"))
    r.add_child(_n("Button", "btn_login", 60, 356, 300, 46,
                   text="Entrar", font_size=14, font_bold=True,
                   bg_color="#E0AF68", fg_color="#1E1E2E", corner_radius=8))
    r.add_child(_n("Hyperlink", "lnk_signup", 60, 420, 300, 22,
                   text="¿No tienes cuenta? Regístrate", url="#",
                   fg_color="#7AA2F7", alignment="center"))

    proj = ProjectModel(name="Login", target_framework="pyside6")
    proj.pages = [page]
    return proj


# ================================================================== DASHBOARD

def _dashboard_page() -> PageModel:
    page = PageModel(name="Dashboard", width=960, height=600, background_color="#1A1B26")
    r = page.root
    r.add_child(_n("Frame", "topbar", 0, 0, 960, 56, bg_color="#16161E", corner_radius=0))
    r.add_child(_n("Heading", "lbl_brand", 24, 12, 200, 32,
                   text="Mi Panel", font_size=18, font_bold=True, fg_color="#E0AF68"))
    r.add_child(_n("SearchBar", "txt_search", 360, 12, 280, 32,
                   placeholder="Buscar...", bg_color="#2A2A3C", fg_color="#FFF"))
    r.add_child(_n("Button", "btn_profile", 860, 12, 80, 32,
                   text="Perfil", bg_color="#7AA2F7", fg_color="#FFF", corner_radius=6))

    r.add_child(_n("Frame", "sidebar", 0, 56, 180, 544, bg_color="#16161E", corner_radius=0))
    for i, item in enumerate(["Inicio", "Proyectos", "Estadísticas", "Ajustes"]):
        r.add_child(_n("Button", f"nav_{i}", 12, 80 + i * 48, 156, 40,
                       text=item, bg_color="#1A1B26", fg_color="#C0CAF5", corner_radius=6))

    cards = [("Usuarios", "1,284", "#7AA2F7"), ("Ingresos", "$8,420", "#9ECE6A"),
             ("Sesiones", "342", "#E0AF68")]
    for i, (title, value, color) in enumerate(cards):
        cx = 210 + i * 245
        r.add_child(_n("Card", f"card_{i}", cx, 90, 225, 110,
                       bg_color="#24283B", corner_radius=12, shadow=True))
        r.add_child(_n("Label", f"card_t_{i}", cx + 16, 104, 190, 22,
                       text=title, font_size=11, fg_color="#A0A0B0"))
        r.add_child(_n("Heading", f"card_v_{i}", cx + 16, 130, 190, 40,
                       text=value, font_size=26, font_bold=True, fg_color=color))

    r.add_child(_n("Label", "lbl_prog", 210, 230, 300, 24,
                   text="Progreso mensual", font_size=13, font_bold=True, fg_color="#C0CAF5"))
    r.add_child(_n("ProgressBar", "prog", 210, 258, 730, 26, value=72, fill_color="#9ECE6A"))
    r.add_child(_n("TableView", "tbl", 210, 305, 730, 270,
                   row_count=8, column_count=4, alternating_rows=True))
    return page


def build_dashboard() -> ProjectModel:
    proj = ProjectModel(name="Dashboard", target_framework="pyside6")
    proj.pages = [_dashboard_page()]
    return proj


# ================================================================== CRUD

def build_crud() -> ProjectModel:
    # Page 1 — list
    listp = PageModel(name="Lista", width=820, height=560, background_color="#F4F5F7")
    r = listp.root
    r.add_child(_n("Heading", "lbl_title", 24, 20, 400, 40,
                   text="Registros", font_size=22, font_bold=True, fg_color="#222"))
    r.add_child(_n("SearchBar", "txt_filter", 24, 70, 400, 34, placeholder="Filtrar..."))
    r.add_child(_n("Button", "btn_new", 700, 70, 96, 34,
                   text="+ Nuevo", bg_color="#1B6EC2", fg_color="#FFF", corner_radius=6))
    r.add_child(_n("TableView", "tbl_items", 24, 120, 772, 380,
                   row_count=10, column_count=5, alternating_rows=True))
    r.add_child(_n("Button", "btn_edit", 24, 512, 96, 32, text="Editar", corner_radius=6))
    r.add_child(_n("Button", "btn_delete", 130, 512, 96, 32,
                   text="Eliminar", bg_color="#F7768E", fg_color="#FFF", corner_radius=6))

    # Page 2 — form
    formp = PageModel(name="Formulario", width=820, height=560, background_color="#F4F5F7")
    f = formp.root
    f.add_child(_n("Heading", "lbl_form", 24, 20, 400, 40,
                   text="Editar registro", font_size=22, font_bold=True, fg_color="#222"))
    fields = [("Nombre", "txt_name"), ("Correo", "txt_email"), ("Teléfono", "txt_phone")]
    for i, (label, name) in enumerate(fields):
        y = 90 + i * 70
        f.add_child(_n("Label", f"lbl_{name}", 24, y, 200, 22, text=label, fg_color="#444"))
        f.add_child(_n("LineEdit", name, 24, y + 26, 360, 34,
                       placeholder=label, corner_radius=6))
    f.add_child(_n("Label", "lbl_role", 24, 300, 200, 22, text="Rol", fg_color="#444"))
    f.add_child(_n("ComboBox", "cmb_role", 24, 326, 360, 34,
                   items="Admin\nEditor\nViewer"))
    f.add_child(_n("CheckBox", "chk_active", 24, 380, 200, 26, text="Activo", checked=True))
    f.add_child(_n("Button", "btn_save", 24, 430, 120, 40,
                   text="Guardar", bg_color="#9ECE6A", fg_color="#1A1B26",
                   font_bold=True, corner_radius=6))
    f.add_child(_n("Button", "btn_cancel", 156, 430, 120, 40, text="Cancelar", corner_radius=6))

    proj = ProjectModel(name="CRUD", target_framework="pyside6")
    proj.pages = [listp, formp]

    # Navigation: "Nuevo" -> form ; "Guardar"/"Cancelar" -> back to list
    btn_new = next(n for n in listp.root.flat_list() if n.name == "btn_new")
    btn_save = next(n for n in formp.root.flat_list() if n.name == "btn_save")
    btn_cancel = next(n for n in formp.root.flat_list() if n.name == "btn_cancel")
    proj.add_transition(Transition(name="Nuevo → Formulario",
                                   source_page_id=listp.page_id, target_page_id=formp.page_id,
                                   trigger_widget_id=btn_new.node_id,
                                   trigger_widget_name="btn_new", trigger_event="clicked"))
    proj.add_transition(Transition(name="Guardar → Lista",
                                   source_page_id=formp.page_id, target_page_id=listp.page_id,
                                   trigger_widget_id=btn_save.node_id,
                                   trigger_widget_name="btn_save", trigger_event="clicked"))
    proj.add_transition(Transition(name="Cancelar → Lista",
                                   source_page_id=formp.page_id, target_page_id=listp.page_id,
                                   trigger_widget_id=btn_cancel.node_id,
                                   trigger_widget_name="btn_cancel", trigger_event="clicked"))
    return proj


# ============================================================ LOGIN + DASHBOARD

def build_login_dashboard() -> ProjectModel:
    login = build_login().pages[0]
    dash = _dashboard_page()
    proj = ProjectModel(name="App (Login + Dashboard)", target_framework="pyside6")
    proj.pages = [login, dash]

    btn = next(n for n in login.root.flat_list() if n.name == "btn_login")
    txt = next(n for n in login.root.flat_list() if n.name == "txt_user")
    t = Transition(name="Login → Dashboard", source_page_id=login.page_id,
                   target_page_id=dash.page_id, trigger_widget_id=btn.node_id,
                   trigger_widget_name="btn_login", trigger_event="clicked")
    t.conditions.append(Condition(widget_id=txt.node_id, widget_name="txt_user",
                                  property="text", operator="not_empty"))
    proj.add_transition(t)
    return proj


# ------------------------------------------------------------------ registry

@dataclass
class TemplateInfo:
    key: str
    name: str
    description: str
    builder: Callable[[], ProjectModel]
    tags: str = ""


TEMPLATES: list[TemplateInfo] = [
    TemplateInfo("blank", "Proyecto en blanco",
                 "Empieza desde cero con una página vacía.",
                 lambda: ProjectModel(name="Untitled Project"), "básico"),
    TemplateInfo("login", "Login",
                 "Pantalla de inicio de sesión con usuario, contraseña y recordarme.",
                 build_login, "auth · 1 página"),
    TemplateInfo("dashboard", "Dashboard",
                 "Panel con barra superior, menú lateral, tarjetas de estadísticas y tabla.",
                 build_dashboard, "panel · 1 página"),
    TemplateInfo("crud", "CRUD (Lista + Formulario)",
                 "Lista con tabla y un formulario de alta/edición, ya conectados por navegación.",
                 build_crud, "datos · 2 páginas · navegación"),
    TemplateInfo("login_dashboard", "App: Login → Dashboard",
                 "Login que navega al Dashboard al validar el usuario (correlación incluida).",
                 build_login_dashboard, "app · 2 páginas · navegación"),
]


def get_template(key: str) -> TemplateInfo | None:
    return next((t for t in TEMPLATES if t.key == key), None)
