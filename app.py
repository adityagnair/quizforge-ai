"""Streamlit entry point and shared navigation for QuizForge AI."""

import streamlit as st

from backend.database import get_dashboard_stats, initialize_db
from frontend.components import inject_global_styles


st.set_page_config(page_title="QuizForge AI", page_icon="⚡", layout="wide")
inject_global_styles()
initialize_db()

app_pages = [
    st.Page(
        "frontend/app_pages/dashboard.py",
        title="Dashboard",
        icon=":material/dashboard:",
        url_path="dashboard",
        default=False,
    ),
    st.Page(
        "frontend/app_pages/quiz_builder.py",
        title="Quiz Builder",
        icon=":material/tune:",
        url_path="builder",
        default=True,
    ),
    st.Page(
        "frontend/app_pages/quiz_session.py",
        title="Quiz Session",
        icon=":material/quiz:",
        url_path="session",
    ),
    st.Page(
        "frontend/app_pages/results.py",
        title="Results",
        icon=":material/assessment:",
        url_path="results",
    ),
    st.Page(
        "frontend/app_pages/history_review.py",
        title="History & Review",
        icon=":material/history:",
        url_path="history",
    ),
]
page = st.navigation(app_pages, position="hidden")

with st.sidebar:
    st.markdown(
        '<div class="qf-brand"><div class="qf-brand-mark">'
        '<span class="material-symbols-outlined">bolt</span></div>'
        '<div><div class="qf-brand-name">QuizForge</div>'
        '<div class="qf-brand-sub">Pydantic + SQLite</div></div></div>',
        unsafe_allow_html=True,
    )
    nav_items = [
        ("dashboard", "Dashboard", "dashboard"),
        ("", "Quiz Builder", "tune"),
        ("session", "Quiz Session", "quiz"),
        ("results", "Results", "assessment"),
        ("history", "History & Review", "history"),
    ]
    nav_links = []
    for path, label, icon in nav_items:
        href = f"/{path}" if path else "/"
        active = " aria-current=\"page\"" if page.url_path == path else ""
        nav_links.append(
            f'<a class="qf-nav-link" href="{href}"{active}>'
            f'<span class="material-symbols-outlined">{icon}</span>'
            f'<span>{label}</span></a>'
        )
    st.markdown(
        '<nav class="qf-nav" aria-label="Primary navigation">'
        + "".join(nav_links)
        + "</nav>",
        unsafe_allow_html=True,
    )
    st.divider()
    stats = get_dashboard_stats()
    st.markdown(
        '<div class="qf-side-status"><div class="qf-side-status-top">'
        '<span>quiz_app.db</span><span>SQLITE3</span></div>'
        f'<div class="qf-side-status-bottom">{stats["attempt_count"]} saved attempts</div></div>',
        unsafe_allow_html=True,
    )
page.run()
