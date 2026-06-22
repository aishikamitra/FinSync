import streamlit as st
import streamlit.components.v1 as components
import hashlib
import hmac
import secrets
import json
import os
import re
import time
import base64
from datetime import datetime

st.set_page_config(
    page_title="FinSync Login",
    page_icon="☁️",
    layout="wide"
)

DATA_DIR = "finsync_data"
USERS_FILE = os.path.join(DATA_DIR, "users.json")
SESSIONS_FILE = os.path.join(DATA_DIR, "sessions.json")
LOCKOUTS_FILE = os.path.join(DATA_DIR, "lockouts.json")

SESSION_LIFETIME_SECONDS = 7 * 24 * 60 * 60
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_SECONDS = 5 * 60

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(BASE_DIR, "assets", "FinSync_logo.png")


def get_logo_base64(path):
    try:
        with open(path, "rb") as f:
            return base64.b64encode(f.read()).decode()
    except FileNotFoundError:
        return ""


logo_base64 = get_logo_base64(LOGO_PATH)


def ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def load_json(path, default):
    ensure_data_dir()

    if not os.path.exists(path):
        return default

    try:
        with open(path, "r") as f:
            return json.load(f)
    except:
        return default


def save_json(path, data):
    ensure_data_dir()

    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def hash_password(password, salt):
    return hashlib.sha256((salt + password).encode("utf-8")).hexdigest()


def generate_salt():
    return secrets.token_hex(16)


def load_users():
    return load_json(USERS_FILE, {})


def save_users(users):
    save_json(USERS_FILE, users)


def init_default_admin():
    users = load_users()

    if "admin" not in users:
        salt = generate_salt()

        users["admin"] = {
            "password_hash": hash_password("admin123", salt),
            "salt": salt,
            "email": "admin@finsync.local",
            "created_at": datetime.utcnow().isoformat()
        }

        save_users(users)


def create_user(username, password, email):
    users = load_users()
    salt = generate_salt()

    users[username] = {
        "password_hash": hash_password(password, salt),
        "salt": salt,
        "email": email,
        "created_at": datetime.utcnow().isoformat()
    }

    save_users(users)


def verify_user(username, password):
    users = load_users()
    record = users.get(username)

    if not record:
        return False

    expected = record.get("password_hash", "")
    candidate = hash_password(password, record.get("salt", ""))

    return hmac.compare_digest(expected, candidate)


def user_exists(username):
    return username in load_users()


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


def create_session(username):
    sessions = load_sessions()
    token = secrets.token_urlsafe(32)

    sessions[token] = {
        "username": username,
        "expires_at": time.time() + SESSION_LIFETIME_SECONDS
    }

    save_json(SESSIONS_FILE, sessions)

    return token


def validate_session(token):
    record = load_sessions().get(token)

    if record:
        return record["username"]

    return None


def load_lockouts():
    return load_json(LOCKOUTS_FILE, {})


def save_lockouts(data):
    save_json(LOCKOUTS_FILE, data)


def is_locked_out(username):
    record = load_lockouts().get(username)

    if not record:
        return False, 0

    locked_until = record.get("locked_until", 0)

    if locked_until > time.time():
        return True, int(locked_until - time.time())

    return False, 0


def record_failed_attempt(username):
    lockouts = load_lockouts()

    record = lockouts.get(
        username,
        {
            "attempts": 0,
            "locked_until": 0
        }
    )

    record["attempts"] = record.get("attempts", 0) + 1

    if record["attempts"] >= MAX_LOGIN_ATTEMPTS:
        record["locked_until"] = time.time() + LOCKOUT_SECONDS
        record["attempts"] = 0

    lockouts[username] = record
    save_lockouts(lockouts)


def reset_attempts(username):
    lockouts = load_lockouts()

    if username in lockouts:
        lockouts[username] = {
            "attempts": 0,
            "locked_until": 0
        }

        save_lockouts(lockouts)


def validate_username_format(username):
    if not (3 <= len(username) <= 20):
        return False, "Username must be 3 to 20 characters."

    if not re.match(r"^[A-Za-z0-9_]+$", username):
        return False, "Username can contain only letters, numbers, and underscores."

    return True, ""


def validate_email_format(email):
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return False, "Please enter a valid email address."

    return True, ""


def validate_password_strength(password):
    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    if not re.search(r"[A-Z]", password):
        return False, "Password must contain at least one uppercase letter."

    if not re.search(r"[a-z]", password):
        return False, "Password must contain at least one lowercase letter."

    if not re.search(r"[0-9]", password):
        return False, "Password must contain at least one number."

    return True, ""


init_default_admin()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "username" not in st.session_state:
    st.session_state.username = ""

if "session_token" not in st.session_state:
    st.session_state.session_token = None

if st.session_state.logged_in:
    st.switch_page("pages/1_Home.py")

if not st.session_state.logged_in:
    token = st.query_params.get("token")

    if token:
        remembered_user = validate_session(token)

        if remembered_user:
            st.session_state.logged_in = True
            st.session_state.username = remembered_user
            st.session_state.session_token = token
            st.switch_page("pages/1_Home.py")


st.markdown(
    """
<style>
section[data-testid="stSidebar"],
[data-testid="collapsedControl"] {
    display: none !important;
}

.stApp {
    background: #eef3f8;
}

.main .block-container {
    padding: 0rem !important;
    max-width: 100% !important;
}

div[data-testid="stHorizontalBlock"] {
    width: 1120px !important;
    height: 680px !important;
    margin: 42px auto 0 auto !important;
    border-radius: 26px !important;
    overflow: hidden !important;
    background: white !important;
    box-shadow: 0 26px 70px rgba(15, 23, 42, 0.22);
    gap: 0rem !important;
}

div[data-testid="stHorizontalBlock"] > div {
    height: 680px !important;
    padding: 0rem !important;
}

div[data-testid="column"] {
    height: 680px !important;
    padding: 0rem !important;
}

iframe {
    display: block !important;
}


div[data-testid="stTextInput"] label p,
div[data-testid="stCheckbox"] label p {
    font-weight: 700 !important;
    color: #334155 !important;
    font-size: 14px !important;
}

div[data-testid="stTextInput"] input {
    border-radius: 12px !important;
    height: 48px !important;
    font-size: 15px !important;
    border: 1px solid #cbd5e1 !important;
}

div[data-testid="stRadio"] {
    background: #f1f5f9 !important;
    border-radius: 14px !important;
    padding: 8px 10px !important;
    margin-bottom: 34px !important;
    width: fit-content !important;
}

div[data-testid="stRadio"] {
    margin-left: 64px !important;
}

div[data-testid="stTextInput"] {
    width: 360px !important;
    margin-left: 64px !important;
}

div[data-testid="stCheckbox"] {
    width: 360px !important;
    margin-left: 64px !important;
}

div[data-testid="stButton"] {
    width: 360px !important;
    margin-left: 64px !important;
}

div[data-testid="stButton"] button {
    background: #2563eb !important;
    color: white !important;
    border-radius: 12px !important;
    border: none !important;
    height: 48px !important;
    font-size: 16px !important;
    font-weight: 800 !important;
}

div[data-testid="stButton"] button:hover {
    background: #1d4ed8 !important;
    color: white !important;
}

@media (max-width: 1200px) {
    div[data-testid="stHorizontalBlock"] {
        width: 94vw !important;
    }

    .right-content {
        padding: 56px 46px;
    }
}
</style>
    """,
    unsafe_allow_html=True
)


logo_html = ""

if logo_base64:
    logo_html = f'<img class="logo" src="data:image/png;base64,{logo_base64}">'


left_html = f"""
<!DOCTYPE html>
<html>
<head>
<style>
html,
body {{
    margin: 0;
    padding: 0;
    height: 680px;
    overflow: hidden;
    font-family: Arial, sans-serif;
}}

.left-panel {{
    height: 680px;
    background: linear-gradient(160deg, #0a1628 0%, #0f2460 52%, #1a4ab5 100%);
    padding: 46px 58px;
    box-sizing: border-box;
    color: white;
}}

.logo {{
    width: 64px;
    height: 64px;
    object-fit: contain;
    margin-bottom: 20px;
}}

.brand-name {{
    font-size: 48px;
    font-weight: 900;
    letter-spacing: -1.8px;
    margin-bottom: 8px;
}}

.brand-tagline {{
    color: #93c5fd;
    font-size: 15px;
    font-weight: 800;
    letter-spacing: 1px;
    text-transform: uppercase;
    margin-bottom: 38px;
}}

.feature-list {{
    display: flex;
    flex-direction: column;
    gap: 22px;
}}

.feature-item {{
    display: flex;
    gap: 15px;
    align-items: flex-start;
}}

.feature-icon {{
    width: 42px;
    height: 42px;
    border-radius: 14px;
    background: rgba(255,255,255,0.10);
    border: 1px solid rgba(255,255,255,0.16);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 20px;
    flex-shrink: 0;
}}

.feature-text h4 {{
    margin: 0 0 5px 0;
    font-size: 18px;
    color: #ffffff;
}}

.feature-text p {{
    margin: 0;
    color: #cbd5e1;
    font-size: 14px;
    line-height: 1.5;
}}

.footer {{
    margin-top: 34px;
    color: #94a3b8;
    font-size: 13px;
}}
</style>
</head>
<body>
<div class="left-panel">
    {logo_html}

    <div class="brand-name">FinSync</div>
    <div class="brand-tagline">Cloud FinOps Intelligence Platform</div>

    <div class="feature-list">
        <div class="feature-item">
            <div class="feature-icon">📊</div>
            <div class="feature-text">
                <h4>Cost Visibility</h4>
                <p>Full breakdown of cloud spend across services, resources, teams, and time periods.</p>
            </div>
        </div>

        <div class="feature-item">
            <div class="feature-icon">🔍</div>
            <div class="feature-text">
                <h4>Leakage Detection</h4>
                <p>Identifies idle, zombie, oversized, bursty, and high-risk resources draining your budget.</p>
            </div>
        </div>

        <div class="feature-item">
            <div class="feature-icon">⚡</div>
            <div class="feature-text">
                <h4>Risk Scoring</h4>
                <p>Combines rule detection and Isolation Forest anomaly scoring to assign risk tiers.</p>
            </div>
        </div>

        <div class="feature-item">
            <div class="feature-icon">🤖</div>
            <div class="feature-text">
                <h4>AI Recommendations</h4>
                <p>Generates optimization suggestions using a local LLM through LM Studio.</p>
            </div>
        </div>
    </div>

    <div class="footer">© 2026 Aishika Mitra · All Rights Reserved</div>
</div>
</body>
</html>
"""


col_left, col_right = st.columns([1.05, 0.95], gap="small")

with col_left:
    components.html(left_html, height=680, scrolling=False)

with col_right:

    st.markdown(
        """
        <h1 style="
            font-size:56px;
            font-weight:800;
            color:#0f172a;
            margin-bottom:8px;
            padding:62px 64px 0px 64px;
        ">
            Welcome
        </h1>
        """,
        unsafe_allow_html=True
    )

    st.markdown(
        """
        <p style="
            font-size:18px;
            color:#64748b;
            padding:0px 64px 20px 64px;
            margin:0;
        ">
            Sign in to your account or create a new one.
        </p>
        """,
        unsafe_allow_html=True
    )

    auth_mode = st.radio(
        "",
        ["Login", "Sign Up"],
        horizontal=True,
        label_visibility="collapsed"
    )

    if auth_mode == "Login":
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        remember_me = st.checkbox("Remember me on this device", value=True)

        if st.button("Sign in", use_container_width=True):
            if not username.strip() or not password.strip():
                st.error("Please enter both username and password.")
            else:
                locked, remaining = is_locked_out(username)

                if locked:
                    st.error(f"Account locked. Try again in {max(1, remaining // 60)} minute(s).")

                elif verify_user(username, password):
                    reset_attempts(username)

                    st.session_state.logged_in = True
                    st.session_state.username = username

                    if remember_me:
                        token = create_session(username)
                        st.session_state.session_token = token
                        st.query_params["token"] = token
                    else:
                        st.session_state.session_token = None
                        st.query_params.clear()

                    st.switch_page("pages/1_Home.py")
                else:
                    record_failed_attempt(username)
                    st.error("Invalid username or password.")

    else:
        new_username = st.text_input("Choose a Username")
        new_email = st.text_input("Email Address")
        new_password = st.text_input("Create Password", type="password")
        confirm_password = st.text_input("Confirm Password", type="password")

        st.caption("Minimum 8 characters, one uppercase letter, one lowercase letter, and one number.")

        if st.button("Create Account", use_container_width=True):
            username_ok, username_msg = validate_username_format(new_username)
            email_ok, email_msg = validate_email_format(new_email)
            password_ok, password_msg = validate_password_strength(new_password)

            if not username_ok:
                st.error(username_msg)
            elif user_exists(new_username):
                st.error("That username is already taken.")
            elif not email_ok:
                st.error(email_msg)
            elif not password_ok:
                st.error(password_msg)
            elif new_password != confirm_password:
                st.error("Passwords do not match.")
            else:
                create_user(new_username, new_password, new_email)
                st.success("Account created successfully. Switch to Login to sign in.")