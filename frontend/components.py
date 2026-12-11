"""Shared presentation helpers for QuizForge pages."""

import json
from html import escape

import streamlit as st

from backend.database import load_attempt_review


def inject_global_styles() -> None:
    """Apply the shared QuizForge design tokens and restrained motion."""
    st.markdown(
        """<style>
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500&display=swap');
        @import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=block');

        :root {
          --qf-bg: #141311;
          --qf-lowest: #0F0E0C;
          --qf-low: #1D1B19;
          --qf-surface: #211F1D;
          --qf-high: #2B2A27;
          --qf-highest: #363432;
          --qf-text: #E6E2DE;
          --qf-muted: #D8C3AD;
          --qf-outline: #534434;
          --qf-amber: #FFC174;
          --qf-amber-container: #F59E0B;
          --qf-blue: #7BD0FF;
          --qf-green: #6EE7B7;
          --qf-red: #FFB4AB;
        }
        @keyframes qfGridDrift { from { transform: translate3d(0,0,0); } to { transform: translate3d(24px,24px,0); } }
        @keyframes qfAmbientShift {
          0% { opacity: .72; transform: translate3d(-1.5%,-1%,0) scale(1); }
          100% { opacity: 1; transform: translate3d(1.5%,1.5%,0) scale(1.04); }
        }
        @keyframes qfEnter { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
        @keyframes qfPop { 0% { opacity: .7; transform: scale(.985); } 100% { opacity: 1; transform: scale(1); } }

        html { scroll-behavior: smooth; }
        body, .stApp, [data-testid="stAppViewContainer"] { background: var(--qf-bg) !important; color: var(--qf-text); }
        .stApp { font-family: 'Geist', sans-serif; isolation: isolate; }
        .stApp::before, .stApp::after {
          content: ''; position: fixed; inset: 0; pointer-events: none; z-index: -1;
        }
        .stApp::before {
          background-image: radial-gradient(rgba(230,226,222,.08) 1px, transparent 1px);
          background-size: 24px 24px; animation: qfGridDrift 24s linear infinite; opacity: .42;
        }
        .stApp::after {
          background-image: radial-gradient(circle at 18% 18%, rgba(245,158,11,.08), transparent 44%), radial-gradient(circle at 82% 78%, rgba(56,189,248,.06), transparent 44%);
          animation: qfAmbientShift 16s ease-in-out infinite alternate;
        }
        main, [data-testid="stSidebar"] { position: relative; z-index: 1; }
        [data-testid="stHeader"] { background: transparent; }
        [data-testid="stMainBlockContainer"] { max-width: 1440px; padding: 2rem 2rem 3rem; }

        [data-testid="stSidebar"] { min-width: 240px; max-width: 240px; }
        [data-testid="stSidebar"] > div:first-child {
          background: var(--qf-lowest); border-right: 1px solid var(--qf-outline);
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color: var(--qf-muted); }
        [data-testid="stSidebarNav"] { padding-top: 1rem; }
        [data-testid="stSidebarNav"] a {
          border: 1px solid transparent; border-radius: 8px; margin: 3px 0;
          color: var(--qf-muted); transition: background 100ms ease-out, color 100ms ease-out, border-color 100ms ease-out;
        }
        [data-testid="stSidebarNav"] a:hover { background: var(--qf-surface); color: var(--qf-text); }
        [data-testid="stSidebarNav"] a[aria-current="page"] {
          background: var(--qf-high); border-color: var(--qf-outline); color: var(--qf-amber);
        }

        .qf-brand { display: flex; align-items: center; gap: 10px; padding: 2px 0 20px; }
        .qf-brand-mark {
          width: 36px; height: 36px; border-radius: 8px; display: grid; place-items: center;
          color: #613B00; background: var(--qf-amber-container); font-size: 20px;
          transition: transform 100ms ease-out;
        }
        .qf-brand-mark:hover { transform: scale(1.05); }
        .qf-brand-mark .material-symbols-outlined { font-size: 20px; line-height: 1; }
        .qf-brand-name { color: var(--qf-text); font: 600 16px/21px 'Space Grotesk', sans-serif; }
        .qf-brand-sub { color: var(--qf-muted); font: 400 12px/17px 'Geist Mono', monospace; }
        .qf-nav { display: flex; flex-direction: column; gap: 4px; }
        .qf-nav-link {
          display: flex; align-items: center; gap: 9px; padding: 10px 12px; border: 1px solid transparent;
          border-radius: 8px; color: var(--qf-muted) !important; text-decoration: none !important;
          font: 500 14px/20px 'Geist', sans-serif; transition: background 100ms ease-out, color 100ms ease-out, border-color 100ms ease-out;
        }
        .qf-nav-link .material-symbols-outlined { font-size: 18px; }
        .qf-nav-link:hover { background: var(--qf-surface); color: var(--qf-text) !important; }
        .qf-nav-link[aria-current="page"] { background: var(--qf-high); border-color: var(--qf-outline); color: var(--qf-amber) !important; }
        .qf-side-status { margin-top: max(1.25rem, calc(100vh - 530px)); padding: 12px; border: 1px solid var(--qf-outline); border-radius: 8px; background: var(--qf-low); }
        .qf-side-status-top { display: flex; justify-content: space-between; gap: 8px; color: var(--qf-text); font: 12px 'Geist Mono', monospace; }
        .qf-side-status-top span:last-child { color: var(--qf-green); }
        .qf-side-status-bottom { margin-top: 6px; color: var(--qf-muted); font: 12px 'Geist Mono', monospace; }

        .qf-page-header {
          display: flex; flex-direction: column; gap: 5px; margin: 0 0 24px; padding: 0 0 22px;
          border-bottom: 1px solid var(--qf-outline); animation: qfEnter 200ms cubic-bezier(.2,0,0,1) both;
        }
        .qf-eyebrow { color: var(--qf-blue); font: 12px/17px 'Geist Mono', monospace; letter-spacing: .02em; }
        .qf-page-title { margin: 0; color: var(--qf-text); font: 600 32px/38px 'Space Grotesk', sans-serif; letter-spacing: -.5px; }
        .qf-page-description { margin: 0; color: var(--qf-muted); font: 400 14px/21px 'Geist', sans-serif; }
        h1, h2, h3, [data-testid="stSubheader"] { font-family: 'Space Grotesk', sans-serif !important; color: var(--qf-text) !important; letter-spacing: -.2px; }
        h1 { font-size: 32px !important; }
        [data-testid="stCaptionContainer"], [data-testid="stMarkdownContainer"] p, label { color: var(--qf-muted); }
        code, pre, [data-testid="stCode"] { font-family: 'Geist Mono', monospace !important; }

        [data-testid="stVerticalBlockBorderWrapper"] {
          background: rgba(29,27,25,.88); border-color: var(--qf-outline) !important; border-radius: 10px !important;
          animation: qfEnter 200ms cubic-bezier(.2,0,0,1) both;
        }
        [data-testid="stMetric"] { background: var(--qf-low); border: 1px solid var(--qf-outline); border-radius: 8px; padding: 16px; }
        [data-testid="stMetricLabel"] { color: var(--qf-muted) !important; }
        [data-testid="stMetricValue"] { color: var(--qf-amber) !important; font-family: 'Space Grotesk', sans-serif; }
        [data-testid="stDataFrame"] { border: 1px solid var(--qf-outline); border-radius: 8px; overflow: hidden; }

        [data-baseweb="select"] > div, [data-baseweb="input"] > div,
        [data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea {
          background: var(--qf-lowest) !important; color: var(--qf-text) !important; border-color: var(--qf-outline) !important; border-radius: 8px !important;
        }
        [data-baseweb="select"] > div:focus-within, [data-baseweb="input"] > div:focus-within,
        [data-testid="stTextInput"] input:focus, [data-testid="stTextArea"] textarea:focus { border-color: var(--qf-amber) !important; box-shadow: 0 0 0 1px var(--qf-amber) !important; }
        [data-testid="stSlider"] [role="slider"] { background: var(--qf-amber-container) !important; border-color: var(--qf-amber) !important; }
        [data-testid="stSlider"] [data-baseweb="slider"] > div > div { background: var(--qf-amber-container) !important; }
        [data-testid="stSegmentedControl"] { background: var(--qf-lowest) !important; border: 1px solid var(--qf-outline); border-radius: 8px; padding: 4px; }
        [data-testid="stSegmentedControl"] button { color: var(--qf-muted) !important; border-radius: 6px !important; }
        [data-testid="stSegmentedControl"] button[aria-pressed="true"] { color: var(--qf-amber) !important; background: var(--qf-high) !important; box-shadow: inset 0 0 0 1px var(--qf-amber-container); }

        button[kind^="primary"], button[data-testid^="stBaseButton-primary"],
        [data-testid="stBaseButton-primary"], [data-testid="stFormSubmitButton"] button,
        [data-testid="stButton"] button[kind="primary"] {
          color: #0F0E0C !important; -webkit-text-fill-color: #0F0E0C !important;
          background: var(--qf-amber) !important; border: 1px solid var(--qf-amber) !important;
          border-radius: 8px !important; font-weight: 600 !important; transition: all 100ms ease-out !important;
        }
        button[kind^="primary"] *, button[data-testid^="stBaseButton-primary"] *,
        [data-testid="stBaseButton-primary"] *, [data-testid="stFormSubmitButton"] button * {
          color: #0F0E0C !important; -webkit-text-fill-color: #0F0E0C !important; opacity: 1 !important; font-weight: 700 !important;
        }
        button[kind^="primary"]:hover, button[data-testid^="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primary"]:hover, [data-testid="stFormSubmitButton"] button:hover { background: var(--qf-amber-container) !important; transform: translateY(-1px); }
        button[kind^="primary"]:active, button[data-testid^="stBaseButton-primary"]:active, [data-testid="stBaseButton-primary"]:active, [data-testid="stFormSubmitButton"] button:active { transform: scale(.98); }
        button[kind="secondary"], [data-testid="stBaseButton-secondary"], [data-testid="stPageLink"] a {
          border-radius: 8px !important; border-color: var(--qf-outline) !important; background: var(--qf-high) !important; color: var(--qf-text) !important;
          transition: background 100ms ease-out, transform 100ms ease-out;
        }
        [data-testid="stPageLink"] a { width: 100%; justify-content: flex-start; margin: 3px 0; background: transparent !important; border-color: transparent !important; color: var(--qf-muted) !important; }
        [data-testid="stPageLink"] a[aria-current="page"] { background: var(--qf-high) !important; border-color: var(--qf-outline) !important; color: var(--qf-amber) !important; }
        button[kind="secondary"]:hover, [data-testid="stBaseButton-secondary"]:hover { background: var(--qf-highest) !important; }
        [data-baseweb="tab-list"] { background: var(--qf-lowest); border: 1px solid var(--qf-outline); border-radius: 8px; padding: 4px; gap: 4px; }
        [data-baseweb="tab"] { color: var(--qf-muted); border-radius: 6px; }
        [data-baseweb="tab"][aria-selected="true"] { color: var(--qf-amber) !important; background: var(--qf-high); }
        [data-testid="stCode"] { background: var(--qf-lowest) !important; border-radius: 0 0 10px 10px; }
        [data-testid="stAlert"] { border-radius: 8px; }
        a { color: var(--qf-blue); }

        @media (max-width: 760px) {
          [data-testid="stMainBlockContainer"] { padding: 1.25rem 1rem 2rem; }
          .qf-page-title { font-size: 25px; line-height: 31px; }
          [data-testid="stSidebar"] { min-width: unset; max-width: unset; }
        }
        @media (prefers-reduced-motion: reduce) {
          *, *::before, *::after { scroll-behavior: auto !important; animation: none !important; transition-duration: .01ms !important; }
        }
        </style>""",
        unsafe_allow_html=True,
    )


def render_page_header(eyebrow: str, title: str, description: str) -> None:
    st.markdown(
        '<header class="qf-page-header">'
        f'<div class="qf-eyebrow">{escape(eyebrow)}</div>'
        f'<h1 class="qf-page-title">{escape(title)}</h1>'
        f'<p class="qf-page-description">{escape(description)}</p>'
        "</header>",
        unsafe_allow_html=True,
    )


def render_attempt_review(attempt_id: int) -> None:
    attempt, questions = load_attempt_review(attempt_id)
    if not attempt:
        st.error("Attempt could not be found.")
        return

    answers = json.loads(attempt["answers_json"])
    st.subheader(f"{attempt['subject']} · {attempt['topic']}")
    score_cols = st.columns(3)
    score_cols[0].metric(
        "Score",
        f"{attempt['correct_count']} / {attempt['total_count']}",
        f"{attempt['percentage']:.0f}%",
    )
    score_cols[1].metric("Correct", attempt["correct_count"])
    score_cols[2].metric(
        "Incorrect", attempt["total_count"] - attempt["correct_count"]
    )

    for index, question in enumerate(questions, 1):
        chosen = answers.get(str(question["question_id"])) or "Unanswered"
        correct = question["correct_option"]
        with st.container(border=True):
            st.markdown(f"**{index}. {question['question_text']}**")
            st.write(f"Your answer: {chosen} · Correct answer: {correct}")
            st.caption(question["explanation"])
