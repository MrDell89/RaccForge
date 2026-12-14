"""
Generates a demo RaccForge project (.rfproj) with two pages:
  - Login screen
  - Dashboard
Run: python examples/build_example.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from raccforge.models.ui_model import WidgetNode, PageModel
from raccforge.models.project_model import ProjectModel
from raccforge.serialization.serializer import ProjectSerializer


def _node(widget_type, name, x, y, w, h, **props):
    n = WidgetNode(widget_type=widget_type, name=name, x=x, y=y, width=w, height=h)
    n.properties.update(props)
    return n


def build_login_page() -> PageModel:
    page = PageModel(name="Login", width=420, height=520, background_color="#1E1E2E")
    root = page.root

    root.add_child(_node(
        "Label", "lbl_title", 60, 50, 300, 50,
        text="RaccForge", font_family="Segoe UI", font_size=32, font_bold=True,
        fg_color="#E0AF68", alignment="center",
    ))
    root.add_child(_node(
        "Label", "lbl_subtitle", 60, 105, 300, 28,
        text="Inicia sesión para continuar", font_size=12,
        fg_color="#A0A0B0", alignment="center",
    ))

    root.add_child(_node(
        "Label", "lbl_user", 60, 175, 300, 22,
        text="Usuario", font_size=11, fg_color="#CCCCCC",
    ))
    root.add_child(_node(
        "LineEdit", "txt_user", 60, 200, 300, 40,
        placeholder="tu@correo.com", bg_color="#2A2A3C", fg_color="#FFFFFF",
    ))

    root.add_child(_node(
        "Label", "lbl_pass", 60, 255, 300, 22,
        text="Contraseña", font_size=11, fg_color="#CCCCCC",
    ))
    root.add_child(_node(
        "LineEdit", "txt_pass", 60, 280, 300, 40,
        placeholder="••••••••", echo_mode="password",
        bg_color="#2A2A3C", fg_color="#FFFFFF",
    ))

    root.add_child(_node(
        "CheckBox", "chk_remember", 60, 335, 200, 26,
        text="Recordarme", checked=True, fg_color="#A0A0B0",
    ))

    root.add_child(_node(
        "Button", "btn_login", 60, 380, 300, 46,
        text="Entrar", font_size=14, font_bold=True,
        bg_color="#E0AF68", fg_color="#1E1E2E", corner_radius=8,
    ))
    root.add_child(_node(
        "Label", "lbl_signup", 60, 445, 300, 22,
        text="¿No tienes cuenta? Regístrate", font_size=10,
        fg_color="#7AA2F7", alignment="center",
    ))
    return page


def build_dashboard_page() -> PageModel:
    page = PageModel(name="Dashboard", width=900, height=600, background_color="#1A1B26")
    root = page.root

    # Top bar
    root.add_child(_node(
        "Frame", "topbar", 0, 0, 900, 56, bg_color="#16161E", corner_radius=0,
    ))
    root.add_child(_node(
        "Label", "lbl_brand", 24, 14, 200, 30,
        text="RaccForge", font_size=18, font_bold=True, fg_color="#E0AF68",
    ))
    root.add_child(_node(
        "LineEdit", "txt_search", 320, 12, 280, 32,
        placeholder="Buscar...", bg_color="#2A2A3C", fg_color="#FFFFFF",
    ))
    root.add_child(_node(
        "Button", "btn_profile", 800, 12, 80, 32,
        text="Perfil", bg_color="#7AA2F7", fg_color="#FFFFFF", corner_radius=6,
    ))

    # Sidebar
    root.add_child(_node(
        "Frame", "sidebar", 0, 56, 180, 544, bg_color="#16161E", corner_radius=0,
    ))
    items = ["Inicio", "Proyectos", "Estadísticas", "Ajustes"]
    for i, item in enumerate(items):
        root.add_child(_node(
            "Button", f"nav_{i}", 12, 80 + i * 48, 156, 40,
            text=item, bg_color="#1A1B26", fg_color="#C0CAF5", corner_radius=6,
        ))

    # Stat cards
    cards = [
        ("Usuarios", "1,284", "#7AA2F7"),
        ("Ingresos", "$8,420", "#9ECE6A"),
        ("Sesiones", "342", "#E0AF68"),
    ]
    for i, (title, value, color) in enumerate(cards):
        cx = 210 + i * 225
        root.add_child(_node(
            "Frame", f"card_{i}", cx, 90, 205, 110,
            bg_color="#24283B", corner_radius=12,
        ))
        root.add_child(_node(
            "Label", f"card_title_{i}", cx + 16, 104, 170, 22,
            text=title, font_size=11, fg_color="#A0A0B0",
        ))
        root.add_child(_node(
            "Label", f"card_value_{i}", cx + 16, 132, 170, 40,
            text=value, font_size=26, font_bold=True, fg_color=color,
        ))

    # Progress + table area
    root.add_child(_node(
        "Label", "lbl_progress", 210, 230, 300, 24,
        text="Progreso mensual", font_size=13, font_bold=True, fg_color="#C0CAF5",
    ))
    root.add_child(_node(
        "ProgressBar", "prog_month", 210, 260, 660, 26,
        value=72, fill_color="#9ECE6A",
    ))
    root.add_child(_node(
        "TableView", "tbl_data", 210, 310, 660, 250,
        row_count=6, column_count=4, alternating_rows=True,
    ))
    return page


def main():
    from raccforge.models.navigation import Transition, Condition

    project = ProjectModel(name="Demo App", target_framework="pyside6")
    project.author = "RaccForge"
    project.description = "Proyecto de ejemplo: Login + Dashboard"
    login_page = build_login_page()
    dashboard_page = build_dashboard_page()
    project.pages = [login_page, dashboard_page]
    project.active_page_index = 0

    # Demo correlation: clicking "Entrar" navigates to Dashboard if user not empty
    btn_login = next(n for n in login_page.root.flat_list() if n.name == "btn_login")
    txt_user = next(n for n in login_page.root.flat_list() if n.name == "txt_user")
    btn_login.events["clicked"] = "print('Intentando iniciar sesion...')"
    transition = Transition(
        name="Login -> Dashboard",
        source_page_id=login_page.page_id,
        target_page_id=dashboard_page.page_id,
        trigger_widget_id=btn_login.node_id,
        trigger_widget_name="btn_login",
        trigger_event="clicked",
    )
    transition.conditions.append(Condition(
        widget_id=txt_user.node_id, widget_name="txt_user",
        property="text", operator="not_empty",
    ))
    project.add_transition(transition)

    out = Path(__file__).parent / "demo_app.rfproj"
    ProjectSerializer.save(project, out)
    print(f"Proyecto de ejemplo generado: {out}")
    print(f"  Páginas: {len(project.pages)}")
    for p in project.pages:
        print(f"    - {p.name}: {len(p.root.children)} widgets")


if __name__ == "__main__":
    main()
