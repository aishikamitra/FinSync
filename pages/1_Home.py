from turtle import position

import streamlit as st
import os
import json
import time
import base64

st.set_page_config(
    page_title="FinSync Home",
    page_icon="☁️",
    layout="wide"
)

DATA_DIR = "finsync_data"
SESSIONS_FILE = os.path.join(DATA_DIR, "sessions.json")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO_PATH = os.path.join(BASE_DIR, "assets", "FinSync_logo.png")


def get_logo_base64(path):
    try:
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except FileNotFoundError:
        return ""


logo_base64 = get_logo_base64(LOGO_PATH)


def load_json(path, default):
    if not os.path.exists(path):
        return default

    try:
        with open(path, "r") as f:
            return json.load(f)
    except:
        return default


def save_json(path, data):
    os.makedirs(DATA_DIR, exist_ok=True)

    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def load_sessions():
    sessions = load_json(SESSIONS_FILE, {})
    now = time.time()

    valid = {}

    for token, session in sessions.items():
        if session.get("expires_at", 0) > now:
            valid[token] = session

    if len(valid) != len(sessions):
        save_json(SESSIONS_FILE, valid)

    return valid


def validate_session(token):
    record = load_sessions().get(token)

    if record:
        return record["username"]

    return None


def delete_session(token):
    sessions = load_sessions()

    if token in sessions:
        del sessions[token]
        save_json(SESSIONS_FILE, sessions)


if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""

if "session_token" not in st.session_state:
    st.session_state.session_token = None


if not st.session_state.logged_in:
    token = st.query_params.get("token")

    if token:
        remembered_user = validate_session(token)

        if remembered_user:
            st.session_state.logged_in = True
            st.session_state.username = remembered_user
            st.session_state.session_token = token


if not st.session_state.logged_in:
    st.switch_page("Login.py")


st.markdown(
    f"""
    <style>

    .stApp {{
        background: linear-gradient(180deg, #f8fafc 0%, #eef2f7 100%);
    }}

    section[data-testid="stSidebar"] {{
        background: #0f172a !important;
        border-right: 1px solid rgba(255,255,255,0.08);
    }}

    section[data-testid="stSidebar"] * {{
        color: white !important;
    }}

    [data-testid="stSidebarNav"] {{
        background-image: url("data:image/png;base64,{logo_base64}");
        background-repeat: no-repeat;
        background-position: center 18px;
        background-size: 65px;
        padding-top: 165px;
        position: relative;
    }}

    [data-testid="stSidebarNav"]::before {{
        content: "FinSync";
        position: absolute;
        top: 92px;
        left: 0;
        right: 0;

        text-align: center;

        font-size: 26px;
        font-weight: 900;
        letter-spacing: -1px;

        color: white;
    }}

    [data-testid="stSidebarNav"]::after {{
        content: "CLOUD FINOPS INTELLIGENCE";
        position: absolute;

        top: 128px;
        left: 0;
        right: 0;

        text-align: center;

        font-size: 10px;
        font-weight: 800;

        letter-spacing: 1.5px;
        text-transform: uppercase;

        color: #bfdbfe;
    }}

    [data-testid="stSidebarNav"] ul {{
        padding-top: 32px;
        border-top: 1px solid rgba(255,255,255,0.10);
        margin-top: 0;
    }}

    [data-testid="stSidebarNav"] ul li:first-child {{
    display: none !important;
    }}

    [data-testid="stSidebarNav"] li {{
        margin-bottom: 8px;
    }}

    [data-testid="stSidebarNav"] a {{
        border-radius: 12px;
        padding: 9px 12px;
        font-weight: 700;
    }}

    .main .block-container {{
        padding-top: 1.5rem;
        padding-left: 3rem;
        padding-right: 3rem;
        max-width: 1400px;
    }}

    .top-brand {{
        font-size: 34px;
        font-weight: 900;
        color: #0f172a;
        letter-spacing: -1px;
        margin-bottom: 10px;
    }}

    .hero {{
        background: linear-gradient(135deg, #0f172a 0%, #1e3a8a 55%, #2563eb 100%);
        padding: 44px;
        border-radius: 28px;
        color: white;
        margin-bottom: 28px;
        box-shadow: 0 14px 36px rgba(15,23,42,0.18);
    }}

    .hero h1 {{
        font-size: 50px;
        margin: 0;
        color: white;
        letter-spacing: -2px;
    }}

    .hero p {{
        font-size: 18px;
        color: #dbeafe;
        margin-top: 14px;
        max-width: 900px;
        line-height: 1.7;
    }}

    .user-badge {{
        background: #eff6ff;
        border: 1px solid #bfdbfe;
        color: #1e40af;
        padding: 11px 18px;
        border-radius: 14px;
        font-weight: 700;
        font-size: 14px;
        display: inline-block;
        margin-bottom: 24px;
    }}

    .section-card {{
        background: white;
        padding: 28px;
        border-radius: 22px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 8px 24px rgba(15,23,42,0.06);
        min-height: 220px;
    }}

    .section-card h3 {{
        color: #0f172a;
        margin-bottom: 12px;
        font-size: 22px;
        font-weight: 800;
    }}

    .section-card p {{
        color: #475569;
        font-size: 15px;
        line-height: 1.7;
    }}

    .work-card {{
        background: white;
        padding: 24px;
        border-radius: 20px;
        border: 1px solid #e2e8f0;
        box-shadow: 0 8px 24px rgba(15,23,42,0.05);
        min-height: 150px;
    }}

    .work-card h4 {{
        color: #0f172a;
        margin: 0 0 8px 0;
        font-size: 18px;
        font-weight: 800;
    }}

    .work-card p {{
        color: #64748b;
        margin: 0;
        font-size: 14px;
        line-height: 1.6;
    }}

    .sidebar-user {{
        background: rgba(255,255,255,0.08);
        border: 1px solid rgba(255,255,255,0.12);
        border-radius: 16px;
        padding: 14px 16px;
        margin-top: 22px;
        margin-bottom: 16px;
        color: #cbd5e1 !important;
        font-size: 13px;
        line-height: 1.5;
    }}

    .sidebar-user strong {{
        color: white !important;
        font-size: 15px;
    }}

    .sidebar-footer {{
        position: relative;
        margin-top: 18px;
        padding-left: 4px;
        color: #cbd5e1;
        font-size: 12px;
        line-height: 1.8;
        text-align: left;
        clear: both;
    }}

    div[data-testid="stButton"] button {{
        background: #2563eb !important;
        color: white !important;
        border-radius: 12px !important;
        border: none !important;
        font-weight: 800 !important;
    }}

    div[data-testid="stButton"] button:hover {{
        background: #1d4ed8 !important;
        color: white !important;
    }}

    </style>
    """,
    unsafe_allow_html=True
)


with st.sidebar:
    st.markdown(
        f"""
        <div class="sidebar-user">
            Logged in as<br>
            <strong>{st.session_state.username}</strong>
        </div>
        """,
        unsafe_allow_html=True
    )

    if st.button("Logout", use_container_width=True):
        if st.session_state.session_token:
            delete_session(st.session_state.session_token)

        st.session_state.logged_in = False
        st.session_state.username = ""
        st.session_state.session_token = None
        st.query_params.clear()

        st.switch_page("Login.py")
    
    st.markdown("<br>", unsafe_allow_html=True)

    st.markdown(
        """
        <div class="sidebar-footer">
            © 2026 Aishika Mitra<br>
            All Rights Reserved.
        </div>
        """,
        unsafe_allow_html=True
    )


top_left, top_right = st.columns([4, 1])

with top_left:
    st.markdown('<div class="top-brand">FinSync</div>', unsafe_allow_html=True)

with top_right:
    if st.button("Go to Dashboard", use_container_width=True):
        st.switch_page("pages/2_Dashboard.py")


st.markdown(
    """
    <div class="hero">
        <h1>Cloud Cost Optimizer</h1>
        <p>
            FinSync is an AI-powered FinOps platform that analyzes cloud billing and resource data,
            detects cost leakage, classifies risky resources, estimates savings, and generates
            intelligent optimization recommendations.
        </p>
    </div>
    """,
    unsafe_allow_html=True
)

st.markdown(
    f"""
    <div class="user-badge">
        Logged in as <strong>{st.session_state.username}</strong>
    </div>
    """,
    unsafe_allow_html=True
)


c1, c2 = st.columns(2)

with c1:
    st.markdown(
        """
        <div class="section-card">
            <h3>What is FinOps?</h3>
            <p>
                FinOps is a cloud financial management practice that enables organizations to gain greater control over cloud spending while maximizing business value. It fosters collaboration between engineering, finance, operations, and business teams to improve cost visibility, optimize resource utilization, and ensure accountability for cloud investments.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

with c2:
    st.markdown(
        """
        <div class="section-card">
            <h3>Why Do Organizations Need FinSync</h3>
            <p>
                Managing cloud costs becomes increasingly difficult as cloud environments grow in scale and complexity. Resources may become underutilized, oversized, idle, or financially inefficient, leading to unnecessary expenditure. FinSync helps organizations identify these inefficiencies, uncover cost-saving opportunities, and optimize cloud resource usage through a centralized, data-driven approach.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

st.markdown("<br>", unsafe_allow_html=True)

c3, c4 = st.columns(2)

with c3:
    st.markdown(
        """
        <div class="section-card">
            <h3>Who Can Benefit from Using FinSync?</h3>
            <p>
                FinSync is designed for organizations that rely on cloud infrastructure and need greater visibility into cloud spending and resource performance. It is particularly valuable for cloud engineers, DevOps teams, FinOps practitioners, finance departments, product owners, and business leaders responsible for managing cloud operations, budgets, and optimization initiatives.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

with c4:
    st.markdown(
        """
        <div class="section-card">
            <h3>What Business Benefits Does FinSync Provide?</h3>
            <p>
                FinSync enables organizations to improve cloud cost transparency, reduce unnecessary spending, strengthen governance practices, and enhance financial accountability. By delivering actionable insights and optimization recommendations, the platform supports more accurate forecasting, informed decision-making, and improved cloud efficiency and operational performance.            </p>
        </div>
        """,
        unsafe_allow_html=True
    )


st.markdown("<br><br>", unsafe_allow_html=True)

st.subheader("How FinSync Works")

w1, w2, w3, w4 = st.columns(4)

with w1:
    st.markdown(
        """
        <div class="work-card">
            <h4>1. Data Input</h4>
            <p>Loads cloud billing and utilization data from the processed dataset or uploaded CSV.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

with w2:
    st.markdown(
        """
        <div class="work-card">
            <h4>2. Detection</h4>
            <p>Applies rule-based logic and Isolation Forest anomaly detection to classify resources.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

with w3:
    st.markdown(
        """
        <div class="work-card">
            <h4>3. Risk Scoring</h4>
            <p>Calculates risk score, risk tier, estimated leakage, and possible savings.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

with w4:
    st.markdown(
        """
        <div class="work-card">
            <h4>4. Recommendation</h4>
            <p>Generates recommended actions and AI-powered FinOps suggestions.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

st.markdown("<br>", unsafe_allow_html=True)

if st.button("Open Dashboard", use_container_width=True):
    st.switch_page("pages/2_Dashboard.py")