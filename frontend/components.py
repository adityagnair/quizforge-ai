"""Shared presentation helpers for QuizForge pages."""

import json
from html import escape

import streamlit as st

from backend.database import load_attempt_review
from frontend.lava_background import render_lava_background


def inject_global_styles() -> None:
    """Apply the lava reference background and shared QuizForge styling."""
    render_lava_background()
    st.markdown(
        """<style>
        @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;600;700&family=Geist:wght@400;500;600&family=Geist+Mono:wght@400;500&display=swap');
        @import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=block');

        :root {
          --qf-bg: #08090D;
          --qf-lowest: rgba(32,34,40,.64);
          --qf-low: rgba(24,26,32,.72);
          --qf-surface: rgba(46,48,54,.72);
          --qf-high: rgba(52,54,60,.76);
          --qf-highest: rgba(62,64,70,.82);
          --qf-text: #F8FAFC;
          --qf-muted: #A9B3C4;
          --qf-outline: #343B4B;
          --qf-amber: #FFB300;
          --qf-amber-container: #FF7700;
          --qf-blue: #FFB300;
          --qf-green: #34D399;
          --qf-red: #FB7185;
        }
        @keyframes qfGridDrift { from { transform: translate3d(0,0,0); } to { transform: translate3d(24px,24px,0); } }
        @keyframes qfAmbientShift {
          0% { opacity: .7; transform: translate3d(-1.5%,-1%,0) scale(1); }
          100% { opacity: 1; transform: translate3d(1.5%,1.5%,0) scale(1.08); }
        }
        @keyframes qfLavaFlow { from { background-position: 0% 50%; } to { background-position: 200% 50%; } }
        @keyframes qfFireDot { 0%,100% { transform: scale(1); opacity: 1; box-shadow: 0 0 8px #FF4500; } 50% { transform: scale(1.3); opacity: .75; box-shadow: 0 0 14px #FFB300; } }
        @keyframes qfEnter { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: translateY(0); } }
        @keyframes qfPop { 0% { opacity: .7; transform: scale(.985); } 100% { opacity: 1; transform: scale(1); } }

        html { scroll-behavior: smooth; background: var(--qf-bg); }
        body {
          background:
            radial-gradient(ellipse at 12% 18%, rgba(255,69,0,.34), transparent 34%),
            radial-gradient(ellipse at 84% 78%, rgba(255,119,0,.22), transparent 36%),
            var(--qf-bg);
          color: var(--qf-text);
        }
        .qf-lava-canvas { position: fixed; inset: 0; z-index: 0; display: block; width: 100vw; height: 100vh; pointer-events: none; }
        #root { position: relative; z-index: 1; isolation: isolate; }
        .stApp, [data-testid="stAppViewContainer"] { position: relative; z-index: 1; background: transparent !important; color: var(--qf-text); }
        .stApp { position: relative; z-index: 1; font-family: 'Geist', sans-serif; isolation: isolate; }
        .stApp::before, .stApp::after {
          content: ''; position: fixed; inset: 0; pointer-events: none; z-index: 0;
        }
        .stApp::before {
          background-image: radial-gradient(rgba(248,250,252,.035) 1px, transparent 1px);
          background-size: 28px 28px; animation: qfGridDrift 36s linear infinite; opacity: .34;
        }
        .stApp::after {
          background: radial-gradient(ellipse at center, transparent 28%, rgba(5,6,9,.36) 100%);
        }
        main, [data-testid="stSidebar"] { position: relative; z-index: 1; background: transparent; }
        [data-testid="stHeader"] { background: transparent; }
        [data-testid="stMainBlockContainer"] { max-width: 1480px; padding: 1.35rem 2rem 3rem; }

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
        .qf-appbar { display: flex; align-items: center; justify-content: space-between; gap: 20px; margin: 0 0 1.1rem; padding: 10px 14px 14px; border: 1px solid rgba(255,119,0,.24); border-radius: 12px; background: rgba(24,26,32,.72); backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px); box-shadow: 0 10px 36px rgba(0,0,0,.28); }
        .qf-appbar .qf-brand { padding: 0; }
        .qf-appbar-status { display: flex; align-items: center; gap: 10px; padding: 8px 12px; border: 1px solid rgba(255,119,0,.28); border-radius: 7px; background: rgba(52,54,60,.72); color: var(--qf-muted); font: 11px 'Geist Mono',monospace; letter-spacing: .04em; }
        .qf-status-led { width: 8px; height: 8px; border-radius: 50%; background: #FF4500; animation: qfFireDot 1.4s ease-in-out infinite; }
        .qf-brand-mark {
          width: 36px; height: 36px; border-radius: 8px; display: grid; place-items: center;
          color: #1B0E04; background: linear-gradient(135deg,#FF4500 0%,#FF7700 50%,#FFB300 100%); font-size: 20px;
          box-shadow: 0 0 24px rgba(255,106,0,.38), 0 4px 16px rgba(255,69,0,.22);
          transition: transform 100ms ease-out;
        }
        .qf-brand-mark:hover { transform: scale(1.05); }
        .qf-brand-mark .material-symbols-outlined { font-size: 20px; line-height: 1; }
        .qf-brand-name { background: linear-gradient(90deg,#FFB300,#FF7700 55%,#FF4500); -webkit-background-clip: text; background-clip: text; color: transparent; font: 700 17px/21px 'Space Grotesk', sans-serif; letter-spacing: .04em; }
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
        .qf-eyebrow { color: #FFB300; font: 12px/17px 'Geist Mono', monospace; letter-spacing: .08em; text-transform: uppercase; }
        .qf-page-title { margin: 0; color: var(--qf-text); font: 600 32px/38px 'Space Grotesk', sans-serif; letter-spacing: -.5px; }
        .qf-page-description { margin: 0; color: var(--qf-muted); font: 400 14px/21px 'Geist', sans-serif; }
        h1, h2, h3, [data-testid="stSubheader"] { font-family: 'Space Grotesk', sans-serif !important; color: var(--qf-text) !important; letter-spacing: -.2px; }
        h1 { font-size: 32px !important; }
        [data-testid="stCaptionContainer"], [data-testid="stMarkdownContainer"] p, label { color: var(--qf-muted); }
        code, pre, [data-testid="stCode"] { font-family: 'Geist Mono', monospace !important; }

        [data-testid="stVerticalBlockBorderWrapper"] {
          background: rgba(24,26,32,.72) !important; background-color: rgba(24,26,32,.72) !important;
          border-color: rgba(255,119,0,.30) !important; border-radius: 12px !important;
          backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px); box-shadow: 0 12px 36px rgba(0,0,0,.28); animation: qfEnter 220ms cubic-bezier(.2,0,0,1) both;
        }
        [class*="st-key-qf_card_"] {
          background: rgba(24,26,32,.72) !important; background-color: rgba(24,26,32,.72) !important;
          border: 1px solid rgba(255,119,0,.30); border-radius: 12px; padding: 10px;
          backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px);
          box-shadow: 0 12px 36px rgba(0,0,0,.28);
        }
        [class*="st-key-qf_card_"] [data-testid="stVerticalBlockBorderWrapper"] {
          background: transparent !important; background-color: transparent !important;
        }
        .qf-glass { background: rgba(24,26,32,.72) !important; backdrop-filter: blur(18px); -webkit-backdrop-filter: blur(18px); }
        .qf-amber-border { border-color: rgba(255,106,0,.55) !important; }
        .qf-amber-glow { box-shadow: 0 0 24px rgba(255,106,0,.16), inset 0 1px 0 rgba(255,179,0,.08); }
        .qf-cta-forge { background: linear-gradient(135deg,#FF4500,#FF7700 52%,#FFB300); box-shadow: 0 0 24px rgba(255,106,0,.38),0 4px 16px rgba(255,69,0,.23); }
        .qf-lava-tube { background: linear-gradient(90deg,#FF4500,#FF7700 45%,#FFB300 75%,#FF4500); background-size: 200% 100%; animation: qfLavaFlow 3s linear infinite; box-shadow: 0 0 14px rgba(255,119,0,.55); }
        .qf-fire-dot { animation: qfFireDot 1.4s ease-in-out infinite; }
        .qf-scroll-reveal { animation: qfEnter 220ms ease-out both; }
        [data-testid="stMetric"] { background: var(--qf-low) !important; border: 1px solid var(--qf-outline); border-radius: 8px; padding: 16px; backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); }
        [data-testid="stMetricLabel"] { color: var(--qf-muted) !important; }
        [data-testid="stMetricValue"] { color: var(--qf-amber) !important; font-family: 'Space Grotesk', sans-serif; }
        [data-testid="stDataFrame"] { background: var(--qf-low) !important; border: 1px solid var(--qf-outline); border-radius: 8px; overflow: hidden; }

        [data-baseweb="select"] > div, [data-baseweb="input"] > div,
        [data-testid="stTextInput"] input, [data-testid="stTextArea"] textarea {
          background: var(--qf-lowest) !important; color: var(--qf-text) !important; border-color: var(--qf-outline) !important; border-radius: 8px !important;
        }
        [data-baseweb="select"] > div:focus-within, [data-baseweb="input"] > div:focus-within,
        [data-testid="stTextInput"] input:focus, [data-testid="stTextArea"] textarea:focus { border-color: var(--qf-amber) !important; box-shadow: 0 0 0 1px var(--qf-amber) !important; }
        [data-testid="stRadio"] > div { gap: 10px; }
        [data-testid="stRadio"] label { min-height: 48px; padding: 10px 13px; border: 1px solid var(--qf-outline); border-radius: 8px; background: rgba(24,26,32,.78) !important; color: var(--qf-text) !important; transition: border-color 120ms ease,background 120ms ease,transform 120ms ease; }
        [data-testid="stRadio"] label * { color: var(--qf-text) !important; }
        [data-testid="stRadio"] label:hover { border-color: rgba(255,119,0,.65); transform: translateY(-1px); }
        [data-testid="stRadio"] label:has(input:checked) { border-color: #FF7700; background: rgba(43,20,6,.82); box-shadow: 0 0 18px rgba(255,106,0,.14); }
        [data-testid="stSlider"] [role="slider"] { background: var(--qf-amber-container) !important; border-color: var(--qf-amber) !important; }
        [data-testid="stSlider"] [data-baseweb="slider"] > div > div { background: var(--qf-amber-container) !important; }
        [data-testid="stSegmentedControl"] { background: var(--qf-lowest) !important; border: 1px solid var(--qf-outline); border-radius: 8px; padding: 4px; }
        [data-testid="stSegmentedControl"] button { color: var(--qf-muted) !important; border-radius: 6px !important; }
        [data-testid="stSegmentedControl"] button[aria-pressed="true"] { color: var(--qf-amber) !important; background: var(--qf-high) !important; box-shadow: inset 0 0 0 1px var(--qf-amber-container); }

        button[kind^="primary"], button[data-testid^="stBaseButton-primary"],
        [data-testid="stBaseButton-primary"], [data-testid="stFormSubmitButton"] button,
        [data-testid="stButton"] button[kind="primary"] {
          color: #08090D !important; -webkit-text-fill-color: #08090D !important;
          background: linear-gradient(135deg,#FF4500,#FF7700 52%,#FFB300) !important; border: 1px solid #FF7700 !important;
          border-radius: 8px !important; font-weight: 700 !important; transition: all 100ms ease-out !important;
          box-shadow: 0 0 22px rgba(255,106,0,.32),0 4px 14px rgba(255,69,0,.2);
        }
        button[kind^="primary"] *, button[data-testid^="stBaseButton-primary"] *,
        [data-testid="stBaseButton-primary"] *, [data-testid="stFormSubmitButton"] button * {
          color: #08090D !important; -webkit-text-fill-color: #08090D !important; opacity: 1 !important; font-weight: 700 !important;
        }
        button[kind^="primary"]:hover, button[data-testid^="stBaseButton-primary"]:hover, [data-testid="stBaseButton-primary"]:hover, [data-testid="stFormSubmitButton"] button:hover { filter: brightness(1.12); transform: translateY(-1px); }
        button[kind^="primary"]:active, button[data-testid^="stBaseButton-primary"]:active, [data-testid="stBaseButton-primary"]:active, [data-testid="stFormSubmitButton"] button:active { transform: scale(.98); }
        button[kind="secondary"], [data-testid="stBaseButton-secondary"], [data-testid="stPageLink"] a {
          border-radius: 8px !important; border-color: var(--qf-outline) !important; background: var(--qf-high) !important; color: var(--qf-text) !important;
          transition: background 100ms ease-out, transform 100ms ease-out;
        }
        [data-testid="stPageLink"] a { width: 100%; justify-content: flex-start; margin: 3px 0; background: transparent !important; border-color: transparent !important; color: var(--qf-muted) !important; }
        [data-testid="stPageLink"] a[aria-current="page"] { background: var(--qf-high) !important; border-color: var(--qf-outline) !important; color: var(--qf-amber) !important; }
        button[kind="secondary"]:hover, [data-testid="stBaseButton-secondary"]:hover { background: var(--qf-highest) !important; }
        [data-baseweb="tab-list"] { background: var(--qf-low); border: 1px solid rgba(255,119,0,.24); border-radius: 9px; padding: 4px; gap: 4px; backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px); }
        [data-baseweb="tab"] { color: var(--qf-muted); border-radius: 6px; }
        [data-baseweb="tab"][aria-selected="true"] { color: #FFB300 !important; background: rgba(48,22,7,.72); box-shadow: inset 0 0 0 1px rgba(255,119,0,.55),0 0 14px rgba(255,69,0,.16); }
        [data-testid="stProgress"] [role="progressbar"] > div { background: linear-gradient(90deg,#FF4500,#FF7700 45%,#FFB300 75%,#FF4500) !important; background-size: 200% 100% !important; animation: qfLavaFlow 3s linear infinite; box-shadow: 0 0 12px rgba(255,119,0,.45); }
        [data-testid="stCode"] { background: var(--qf-lowest) !important; border-radius: 0 0 10px 10px; }
        [data-testid="stAlert"] { background: var(--qf-low) !important; border-radius: 8px; }
        [data-baseweb="popover"], [data-baseweb="menu"], [role="listbox"] { background: var(--qf-low) !important; }
        a { color: var(--qf-blue); }

        @media (max-width: 760px) {
          [data-testid="stMainBlockContainer"] { padding: 1.25rem 1rem 2rem; }
          .qf-page-title { font-size: 25px; line-height: 31px; }
          [data-testid="stSidebar"] { min-width: unset; max-width: unset; }
          .qf-appbar { align-items: flex-start; flex-direction: column; gap: 12px; }
          .qf-appbar-status { align-self: stretch; }
        }
        @media (prefers-reduced-motion: reduce) {
          *, *::before, *::after { scroll-behavior: auto !important; animation: none !important; transition-duration: .01ms !important; }
          .qf-lava-canvas { display: none; }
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


def render_attempt_review(attempt_id: int, card_prefix: str = "review") -> None:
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
        chosen_option = answers.get(str(question["question_id"]))
        chosen = (
            question[f"option_{chosen_option.lower()}"]
            if chosen_option in {"A", "B", "C", "D"}
            else "Unanswered"
        )
        correct = question[f"option_{question['correct_option'].lower()}"]
        is_correct = chosen_option == question["correct_option"]
        with st.container(
            border=True,
            key=f"qf_card_{card_prefix}_answer_{attempt_id}_{index}",
        ):
            st.caption(f"TRIAL NODE {index:02d} · {'CORRECT' if is_correct else 'REVIEW'}")
            st.markdown(f"### {question['question_text']}")
            st.write(f"Your answer: {chosen}")
            st.write(f"Correct answer: {correct}")
            st.caption(question["explanation"])
