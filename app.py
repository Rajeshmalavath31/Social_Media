import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta
import uuid

# ── Try importing data_loader; fall back gracefully if not present ────────────
try:
    from data_loader import load_all, summary_kpis
    DATA_AVAILABLE = True
except ImportError:
    DATA_AVAILABLE = False

st.set_page_config(
    page_title="INSTAscribe",
    page_icon="🔮",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ══════════════════════════════════════════════════════════════════════════════
#  CREDENTIALS  —  Admin accounts + default user
# ══════════════════════════════════════════════════════════════════════════════
CREDENTIALS = {
    # ── Admin accounts ────────────────────────────────────────────────────────
    "admin001": {"password": "admin@123", "role": "admin", "display": "Admin 001"},
    "admin002": {"password": "admin@123", "role": "admin", "display": "Admin 002"},
    "admin003": {"password": "admin@123", "role": "admin", "display": "Admin 003"},
    "admin004": {"password": "admin@123", "role": "admin", "display": "Admin 004"},
    # ── Legacy demo admin (kept for backward compat) ──────────────────────────
    "admin":    {"password": "admin123",  "role": "admin", "display": "Admin"},
    # ── Standard user ─────────────────────────────────────────────────────────
    "user":     {"password": "user123",   "role": "user",  "display": "Demo User"},
}

# ══════════════════════════════════════════════════════════════════════════════
#  SESSION STATE INIT
# ══════════════════════════════════════════════════════════════════════════════
_defaults = {
    "logged_in":    False,
    "role":         None,
    "username":     None,
    "display_name": None,
    "login_error":  "",
    "login_mode":   "user",
    "session_id":   None,
    "login_time":   None,
    # persistent activity log (list of dicts)
    "activity_log": [],
}
for k, v in _defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# ══════════════════════════════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════════════════════════════
def log_event(event: str, detail: str = ""):
    st.session_state.activity_log.append({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "user":      st.session_state.username or "—",
        "role":      st.session_state.role or "—",
        "event":     event,
        "detail":    detail,
        "session":   (st.session_state.session_id or "")[:8],
    })

def do_logout():
    log_event("LOGOUT", f"Session ended for @{st.session_state.username}")
    for k in ["logged_in", "role", "username", "display_name",
              "login_error", "session_id", "login_time"]:
        st.session_state[k] = _defaults.get(k, None)
    st.session_state.login_mode = "user"
    st.rerun()

def require_role(required: str):
    """Call at top of any restricted section. Shows Access Denied and stops."""
    if not st.session_state.logged_in:
        st.error("🔒 You must be logged in to view this page.")
        st.stop()
    if st.session_state.role != required:
        st.markdown("""
        <div style='text-align:center;padding:5rem 2rem'>
          <div style='font-size:72px;margin-bottom:20px'>🚫</div>
          <div style='font-size:26px;font-weight:700;color:#1E1B4B;margin-bottom:10px'>Access Denied</div>
          <div style='font-size:14px;color:#9CA3AF;max-width:440px;margin:0 auto;line-height:1.8'>
            You don't have permission to view this page.<br>
            Please contact your administrator.
          </div>
        </div>""", unsafe_allow_html=True)
        st.stop()

# ══════════════════════════════════════════════════════════════════════════════
#  LOGIN PAGE
# ══════════════════════════════════════════════════════════════════════════════
def show_login():
    mode = st.session_state.login_mode

    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:ital,wght@0,300;0,400;0,500;0,600;0,700;1,400&display=swap');

    section[data-testid="stSidebar"],
    header[data-testid="stHeader"],
    [data-testid="stToolbar"],
    [data-testid="stDecoration"],
    [data-testid="stStatusWidget"],
    footer, #MainMenu { display:none !important; }

    html, body { margin:0 !important; padding:0 !important; }
    .stApp > div:first-child, section.main, section.main > div, .block-container {
      padding:0 !important; margin:0 !important;
      max-width:100% !important; min-height:0 !important;
    }
    div[data-testid="stVerticalBlock"] { gap:0 !important; }
    div[data-testid="stVerticalBlock"] > div { padding:0 !important; }

    html, body, .stApp { font-family:'Inter',sans-serif !important; }
    .stApp {
      background: linear-gradient(160deg,#fafafa 0%,#f0f2f5 40%,#e8eaf0 100%) !important;
      min-height:100vh !important;
    }

    .ig-page {
      position:fixed; top:0; left:0; right:0; bottom:0;
      display:flex; align-items:center; justify-content:center;
      padding:16px;
      background:linear-gradient(160deg,#fafafa 0%,#f0f2f5 40%,#e8eaf0 100%);
    }
    .ig-card {
      width:100%; max-width:380px;
      background:#ffffff; border:1px solid #dbdbdb;
      border-radius:4px; padding:40px 40px 28px;
      box-shadow:0 2px 18px rgba(0,0,0,.07);
    }
    .ig-logo { text-align:center; margin-bottom:28px; }
    .ig-logo-icon {
      width:52px; height:52px;
      background:linear-gradient(45deg,#f09433 0%,#e6683c 25%,#dc2743 50%,#cc2366 75%,#bc1888 100%);
      border-radius:14px;
      display:inline-flex; align-items:center; justify-content:center;
      font-size:26px; margin-bottom:10px;
      box-shadow:0 4px 14px rgba(220,39,67,.28);
    }
    .ig-logo-name { font-size:26px; font-weight:700; letter-spacing:-.5px; color:#262626; line-height:1; }
    .ig-logo-sub  { font-size:11px; color:#8e8e8e; letter-spacing:.05em; text-transform:uppercase; margin-top:5px; font-weight:500; }

    .stTextInput > label { display:none !important; }
    .stTextInput > div > div > input {
      background:#fafafa !important; border:1px solid #dbdbdb !important;
      border-radius:6px !important; color:#262626 !important;
      font-family:'Inter',sans-serif !important; font-size:13px !important;
      padding:10px 12px !important; height:40px !important; transition:border-color .15s !important;
    }
    .stTextInput > div > div > input:focus {
      background:#fff !important; border-color:#a8a8a8 !important;
      box-shadow:none !important; outline:none !important;
    }
    .stTextInput > div > div > input::placeholder { color:#aaa !important; font-size:13px !important; }
    .stTextInput { margin-bottom:6px !important; }

    .stForm [data-testid="stFormSubmitButton"] > button {
      width:100% !important;
      background:linear-gradient(135deg,#405DE6,#5851DB,#833AB4,#C13584,#E1306C,#FD1D1D) !important;
      border:none !important; border-radius:8px !important; color:#fff !important;
      font-family:'Inter',sans-serif !important; font-size:14px !important; font-weight:600 !important;
      letter-spacing:.2px !important; padding:10px !important; margin-top:8px !important;
      transition:opacity .15s !important;
    }
    .stForm [data-testid="stFormSubmitButton"] > button:hover { opacity:.88 !important; }

    div[data-testid="stForm"] {
      border:none !important; background:transparent !important;
      padding:0 !important; width:100% !important;
    }
    .ig-or {
      display:flex; align-items:center; gap:14px;
      margin:16px 0 14px; color:#8e8e8e; font-size:12px; font-weight:600;
      letter-spacing:.06em; text-transform:uppercase;
    }
    .ig-or::before,.ig-or::after { content:''; flex:1; height:1px; background:#dbdbdb; }

    .ig-forgot { text-align:center; margin-top:14px; font-size:12px; color:#00376b; font-weight:500; }

    .ig-bottom { width:100%; max-width:380px; margin-top:10px; }
    .ig-signup-box {
      background:#fff; border:1px solid #dbdbdb; border-radius:4px;
      padding:16px; text-align:center; font-size:13px; color:#262626;
      box-shadow:0 1px 8px rgba(0,0,0,.05);
    }
    .ig-signup-box span { color:#405DE6; font-weight:700; }

    .ig-demo {
      background:#fff; border:1px solid #dbdbdb; border-radius:4px;
      padding:16px 18px; margin-top:10px; box-shadow:0 1px 8px rgba(0,0,0,.05);
    }
    .ig-demo-title {
      font-size:10px; font-weight:700; letter-spacing:.12em; text-transform:uppercase;
      color:#8e8e8e; text-align:center; margin-bottom:12px;
    }
    .ig-demo-row {
      display:flex; align-items:center; justify-content:space-between;
      padding:8px 10px; border-radius:6px; background:#fafafa;
      border:1px solid #efefef; margin-bottom:6px;
    }
    .ig-demo-row:last-child { margin-bottom:0; }
    .ig-demo-left { display:flex; align-items:center; gap:9px; }
    .ig-demo-av {
      width:30px; height:30px; border-radius:50%;
      display:flex; align-items:center; justify-content:center; font-size:14px; flex-shrink:0;
    }
    .ig-demo-av.admin { background:linear-gradient(135deg,#405DE6,#833AB4); }
    .ig-demo-av.user  { background:linear-gradient(135deg,#FD1D1D,#E1306C); }
    .ig-demo-uname { font-size:13px; font-weight:600; color:#262626; }
    .ig-demo-role  { font-size:11px; color:#8e8e8e; }
    .ig-demo-cred  {
      font-family:monospace; font-size:11px; color:#8e8e8e;
      background:#efefef; border-radius:4px; padding:2px 7px;
    }
    .ig-apps { text-align:center; margin-top:18px; font-size:12px; color:#8e8e8e; }
    .stAlert { border-radius:8px !important; font-size:13px !important; }
    div[data-testid="stHorizontalBlock"] { gap:0 !important; padding:0 !important; margin:0 !important; }
    div[data-testid="stHorizontalBlock"] > div { padding:0 !important; }

    /* Admin mode badge */
    .admin-mode-badge {
      background:linear-gradient(135deg,#405DE6,#833AB4);
      color:#fff; font-size:10px; font-weight:700; letter-spacing:.1em;
      text-transform:uppercase; border-radius:20px; padding:3px 10px;
      display:inline-block; margin-bottom:10px;
    }
    </style>
    """, unsafe_allow_html=True)

    st.markdown('<div class="ig-page">', unsafe_allow_html=True)

    admin_badge = '<div class="admin-mode-badge">🛡️ Admin Mode</div>' if mode == "admin" else ""
    st.markdown(f"""
    <div style="display:flex;flex-direction:column;align-items:center;width:100%;max-width:380px">
    <div class="ig-card">
      <div class="ig-logo">
        {admin_badge}
        <div class="ig-logo-icon">🔮</div>
        <div class="ig-logo-name">INSTAscribe</div>
        <div class="ig-logo-sub">Influencer Intelligence</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <style>
    div[data-testid="stForm"] {
      background:#fff !important;
      border-left:1px solid #dbdbdb !important; border-right:1px solid #dbdbdb !important;
      border-bottom:none !important; border-top:none !important;
      padding:0 40px !important; width:380px !important; max-width:100vw !important;
      margin:0 auto !important; border-radius:0 !important; box-shadow:none !important;
    }
    </style>
    """, unsafe_allow_html=True)

    with st.form("login_form"):
        uid = st.text_input("uid", placeholder="Username", label_visibility="collapsed")
        pwd = st.text_input("pwd", placeholder="Password", type="password", label_visibility="collapsed")

        if st.session_state.login_error:
            st.error(st.session_state.login_error)

        mode_txt = "🛡️ Sign in as Admin" if mode == "admin" else "Sign In"
        submitted = st.form_submit_button(mode_txt, use_container_width=True)

        st.markdown('<div class="ig-or">or</div>', unsafe_allow_html=True)

        if submitted:
            creds = CREDENTIALS.get(uid)
            if creds and creds["password"] == pwd:
                if mode == "admin" and creds["role"] != "admin":
                    st.session_state.login_error = "❌ This account doesn't have admin access."
                    st.rerun()
                elif mode == "user" and creds["role"] == "admin":
                    st.session_state.login_error = "❌ Admin accounts must use Admin Login."
                    st.rerun()
                else:
                    sid = str(uuid.uuid4())
                    st.session_state.logged_in    = True
                    st.session_state.role         = creds["role"]
                    st.session_state.username     = uid
                    st.session_state.display_name = creds["display"]
                    st.session_state.session_id   = sid
                    st.session_state.login_time   = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    st.session_state.login_error  = ""
                    log_event("LOGIN", f"Successful login · role={creds['role']} · session={sid[:8]}")
                    st.rerun()
            else:
                st.session_state.login_error = "❌ Incorrect username or password."
                log_event("FAILED LOGIN", f"Bad credentials for username: {uid!r}")
                st.rerun()

    st.markdown("""
    <style>
    div[data-testid="stVerticalBlock"] > div:has(button[kind="secondary"]) {
      background:#fff; border-left:1px solid #dbdbdb; border-right:1px solid #dbdbdb;
      padding:0 40px 28px !important; width:380px; max-width:100vw;
      margin:0 auto; box-sizing:border-box;
    }
    div[data-testid="stVerticalBlock"] > div:has(button[kind="secondary"]) button {
      width:100% !important; background:transparent !important;
      border:1px solid #c7c7c7 !important; border-radius:8px !important;
      font-size:13px !important; font-weight:600 !important; color:#405DE6 !important;
      padding:9px !important; font-family:'Inter',sans-serif !important;
    }
    </style>
    """, unsafe_allow_html=True)

    if mode == "user":
        if st.button("🛡️  Switch to Admin Login", key="switch_admin", use_container_width=True):
            st.session_state.login_mode  = "admin"
            st.session_state.login_error = ""
            st.rerun()
    else:
        if st.button("👤  Switch to User Login", key="switch_user", use_container_width=True):
            st.session_state.login_mode  = "user"
            st.session_state.login_error = ""
            st.rerun()

    st.markdown("""
    <div style="width:380px;max-width:100vw;margin:0 auto;background:#fff;
                border:1px solid #dbdbdb;border-top:none;border-radius:0 0 4px 4px;
                padding:14px 40px 20px;box-sizing:border-box;">
      <div class="ig-forgot">Forgot password? Contact your administrator.</div>
    </div>
    """, unsafe_allow_html=True)

    # Demo accounts section
    admin_rows = "".join([
        f"""<div class="ig-demo-row">
          <div class="ig-demo-left">
            <div class="ig-demo-av admin">🛡️</div>
            <div>
              <div class="ig-demo-uname">{uid_}</div>
              <div class="ig-demo-role">Administrator · Full access</div>
            </div>
          </div>
          <div class="ig-demo-cred">admin@123</div>
        </div>"""
        for uid_ in ["admin001","admin002","admin003","admin004"]
    ])

    st.markdown(f"""
    <div style="display:flex;flex-direction:column;align-items:center;width:100%;max-width:380px;margin-top:0">
      <div class="ig-signup-box">Don't have an account? &nbsp;<span>Contact Admin</span></div>
      <div class="ig-demo">
        <div class="ig-demo-title">Available Demo Accounts</div>
        {admin_rows}
        <div class="ig-demo-row">
          <div class="ig-demo-left">
            <div class="ig-demo-av user">👤</div>
            <div>
              <div class="ig-demo-uname">user</div>
              <div class="ig-demo-role">Standard User · Dashboard access</div>
            </div>
          </div>
          <div class="ig-demo-cred">user123</div>
        </div>
      </div>
      <div class="ig-apps">
        <span style="color:#8e8e8e">INSTAscribe Pro · v3.0 · 2024–2025</span>
      </div>
    </div>
    </div>
    </div>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
#  GATE  —  Show login if not authenticated
# ══════════════════════════════════════════════════════════════════════════════
if not st.session_state.logged_in:
    show_login()
    st.stop()

# ══════════════════════════════════════════════════════════════════════════════
#  GLOBAL THEME  ·  Sunrise Light
# ══════════════════════════════════════════════════════════════════════════════
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&family=Fira+Code:wght@400;500;600&display=swap');

*, *::before, *::after { box-sizing:border-box; }
html, body, [class*="css"] {
  font-family:'Space Grotesk',sans-serif !important;
  background:#F8F7FF !important; color:#1E1B4B !important;
}
.stApp {
  background:#F8F7FF !important;
  background-image:
    radial-gradient(ellipse 90% 55% at 10% 5%,  rgba(99,102,241,.08) 0%,transparent 65%),
    radial-gradient(ellipse 70% 50% at 90% 95%,  rgba(251,113,133,.06) 0%,transparent 60%),
    radial-gradient(ellipse 55% 55% at 55% 50%,  rgba(167,139,250,.04) 0%,transparent 65%) !important;
}
section[data-testid="stSidebar"] {
  background:rgba(238,236,255,.98) !important;
  border-right:1px solid rgba(99,102,241,.18) !important;
  width:220px !important;
}
section[data-testid="stSidebar"] .block-container { padding:0 !important; }
.block-container { padding:1.4rem 2.2rem 3rem !important; max-width:100% !important; }
::-webkit-scrollbar { width:4px; height:4px; }
::-webkit-scrollbar-track { background:transparent; }
::-webkit-scrollbar-thumb { background:rgba(99,102,241,.40); border-radius:2px; }

.sb-logo { padding:22px 20px 16px; border-bottom:1px solid rgba(99,102,241,.18); margin-bottom:8px; }
.sb-logo-mark {
  width:38px; height:38px; border-radius:10px;
  background:linear-gradient(135deg,#6366F1,#F43F5E);
  display:flex; align-items:center; justify-content:center;
  font-size:20px; margin-bottom:10px; box-shadow:0 0 18px rgba(99,102,241,.35);
}
.sb-logo-name {
  font-size:16px; font-weight:700; letter-spacing:-.02em;
  background:linear-gradient(90deg,#6366F1,#F43F5E);
  -webkit-background-clip:text; -webkit-text-fill-color:transparent;
}
.sb-logo-ver { font-size:9.5px; color:#A5B4FC; font-weight:500; letter-spacing:.1em; text-transform:uppercase; margin-top:1px; }
.sb-section { font-size:9px; font-weight:700; letter-spacing:.16em; text-transform:uppercase; color:#A5B4FC; padding:12px 20px 6px; }
[data-testid="stSidebarNav"] { display:none !important; }
.sb-chips { padding:16px 20px; border-top:1px solid rgba(99,102,241,.15); margin-top:auto; }
.sb-chip {
  background:rgba(255,255,255,.85); border:1px solid rgba(99,102,241,.20);
  border-radius:7px; padding:7px 11px; margin-bottom:7px;
  font-size:11px; color:#6B7280; display:flex; align-items:center; gap:8px;
}
.sb-chip strong { color:#4338CA; }

[data-testid="metric-container"] { display:none !important; }
.kpi-row { display:grid; gap:13px; margin-bottom:1.8rem; }
.kpi-row-6 { grid-template-columns:repeat(6,1fr); }
.kpi-row-4 { grid-template-columns:repeat(4,1fr); }
.kc {
  background:#FFFFFF; border:1px solid rgba(99,102,241,.12);
  border-radius:15px; padding:18px 20px;
  position:relative; overflow:hidden; transition:transform .2s, border-color .2s;
}
.kc:hover { transform:translateY(-3px); }
.kc::after { content:''; position:absolute; top:0; left:0; right:0; height:2px; border-radius:15px 15px 0 0; }
.kc-v::after  { background:linear-gradient(90deg,#6366F1,#818CF8); }
.kc-c::after  { background:linear-gradient(90deg,#F43F5E,#FB7185); }
.kc-g::after  { background:linear-gradient(90deg,#10B981,#34D399); }
.kc-a::after  { background:linear-gradient(90deg,#F59E0B,#FBBF24); }
.kc-r::after  { background:linear-gradient(90deg,#EF4444,#F87171); }
.kc-p::after  { background:linear-gradient(90deg,#EC4899,#F472B6); }
.kc-icon { width:34px; height:34px; border-radius:9px; display:flex; align-items:center; justify-content:center; font-size:16px; margin-bottom:14px; }
.kci-v { background:rgba(99,102,241,.12); }
.kci-c { background:rgba(244,63,94,.10); }
.kci-g { background:rgba(16,185,129,.15); }
.kci-a { background:rgba(245,158,11,.15); }
.kci-r { background:rgba(239,68,68,.15); }
.kci-p { background:rgba(236,72,153,.15); }
.kc-label { font-size:9.5px; font-weight:700; text-transform:uppercase; letter-spacing:.1em; color:#9CA3AF; margin-bottom:4px; }
.kc-value { font-family:'Fira Code',monospace; font-size:28px; font-weight:600; color:#1E1B4B; letter-spacing:-.02em; line-height:1; }
.kc-sub { font-size:11px; color:#9CA3AF; margin-top:6px; }
.kc-sub .up   { color:#10B981; }
.kc-sub .down { color:#EF4444; }
.kc-sub .neu  { color:#6B7280; }

.sec {
  font-size:9.5px; font-weight:700; letter-spacing:.16em; text-transform:uppercase;
  color:#6366F1; display:flex; align-items:center; gap:10px; margin:1.6rem 0 .9rem;
}
.sec::after { content:''; flex:1; height:1px; background:linear-gradient(90deg,rgba(99,102,241,.25),transparent); }

.gp { background:#FFFFFF; border:1px solid rgba(99,102,241,.10); border-radius:15px; padding:18px 20px; margin-bottom:14px; }
.gp-title {
  font-size:11px; font-weight:700; text-transform:uppercase; letter-spacing:.08em; color:#6366F1;
  display:flex; align-items:center; justify-content:space-between; margin-bottom:14px;
}
.tag { font-size:8.5px; font-weight:700; text-transform:uppercase; letter-spacing:.1em; padding:2px 8px; border-radius:20px; }
.tag-live  { background:rgba(16,185,129,.15); color:#34D399; border:1px solid rgba(16,185,129,.25); }
.tag-ai    { background:rgba(99,102,241,.10); color:#6366F1; border:1px solid rgba(99,102,241,.25); }
.tag-alert { background:rgba(239,68,68,.15);  color:#FCA5A5; border:1px solid rgba(239,68,68,.25); }
.tag-new   { background:rgba(251,191,36,.12); color:#D97706; border:1px solid rgba(251,191,36,.30); }

.ic { background:#FFFFFF; border:1px solid rgba(99,102,241,.10); border-radius:13px; padding:15px 17px; margin-bottom:11px; position:relative; overflow:hidden; }
.ic::before { content:''; position:absolute; left:0; top:0; bottom:0; width:3px; border-radius:13px 0 0 13px; }
.ic-v::before { background:linear-gradient(180deg,#6366F1,#818CF8); }
.ic-c::before { background:linear-gradient(180deg,#F43F5E,#FB7185); }
.ic-g::before { background:linear-gradient(180deg,#10B981,#34D399); }
.ic-a::before { background:linear-gradient(180deg,#F59E0B,#FBBF24); }
.ic-r::before { background:linear-gradient(180deg,#EF4444,#F87171); }
.ic-emoji { font-size:22px; float:right; margin:-2px 0 8px 8px; }
.ic-title { font-size:12.5px; font-weight:700; color:#1E1B4B; margin-bottom:5px; clear:both; }
.ic-body  { font-size:11.5px; color:#6B7280; line-height:1.65; }
.ic-body strong { color:#6366F1; }

.formula {
  background:rgba(99,102,241,.05); border:1px solid rgba(99,102,241,.20);
  border-radius:12px; padding:14px 18px;
  font-family:'Fira Code',monospace; font-size:11.5px; color:#4338CA;
  line-height:1.8; margin-bottom:1.4rem;
}
.formula span { color:#F43F5E; }

.stTabs [data-baseweb="tab-list"] {
  background:rgba(238,236,255,.60) !important; border:1px solid rgba(99,102,241,.15) !important;
  border-radius:11px !important; padding:4px !important; gap:2px !important; margin-bottom:1.4rem !important;
}
.stTabs [data-baseweb="tab"] {
  background:transparent !important; color:#818CF8 !important;
  border-radius:8px !important; font-size:12px !important; font-weight:600 !important;
  padding:7px 15px !important; border:none !important;
  font-family:'Space Grotesk',sans-serif !important;
}
.stTabs [aria-selected="true"] {
  background:linear-gradient(135deg,rgba(99,102,241,.20),rgba(244,63,94,.10)) !important;
  color:#4338CA !important; border:1px solid rgba(99,102,241,.30) !important;
}
[data-testid="stDataFrame"] { border-radius:12px !important; overflow:hidden !important; }

.stDownloadButton>button {
  background:linear-gradient(135deg,#6366F1,#F43F5E) !important;
  color:#fff !important; border:none !important; border-radius:10px !important;
  font-weight:700 !important; padding:10px 22px !important; font-size:13px !important;
  transition:opacity .18s !important; font-family:'Space Grotesk',sans-serif !important;
}
.stDownloadButton>button:hover { opacity:.84 !important; }

.stTextInput>div>div>input, .stTextArea>div>div>textarea {
  background:#FFFFFF !important; border:1px solid rgba(99,102,241,.25) !important;
  color:#1E1B4B !important; border-radius:9px !important;
  font-family:'Space Grotesk',sans-serif !important;
}
.stForm [data-testid="stFormSubmitButton"]>button {
  background:linear-gradient(135deg,#6366F1,#F43F5E) !important;
  color:#fff !important; border:none !important; border-radius:10px !important;
  font-weight:700 !important; width:100% !important; padding:12px !important;
}
hr { border-color:rgba(99,102,241,.12) !important; }

div[data-testid="stSidebar"] button[kind="secondary"] {
  background:rgba(244,63,94,.08) !important; border:1px solid rgba(244,63,94,.25) !important;
  color:#F43F5E !important; border-radius:10px !important; font-weight:700 !important;
  font-size:12px !important; font-family:'Space Grotesk',sans-serif !important;
  transition:all .18s !important;
}
div[data-testid="stSidebar"] button[kind="secondary"]:hover { background:rgba(244,63,94,.15) !important; }

.pg-header { padding:1.8rem 0 1.4rem; border-bottom:1px solid rgba(99,102,241,.15); margin-bottom:1.8rem; }
.pg-eyebrow {
  font-size:9.5px; font-weight:700; letter-spacing:.18em; text-transform:uppercase;
  color:#6366F1; margin-bottom:8px; display:flex; align-items:center; gap:8px;
}
.pg-eyebrow::before { content:''; width:20px; height:2px; background:linear-gradient(90deg,#6366F1,transparent); border-radius:1px; }
.pg-title { font-size:32px; font-weight:700; letter-spacing:-.04em; color:#1E1B4B; line-height:1.1; margin-bottom:6px; }
.pg-title .hl { background:linear-gradient(90deg,#6366F1 0%,#F43F5E 60%,#F59E0B 100%); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
.pg-sub { font-size:12.5px; color:#6B7280; line-height:1.6; }

.hero { text-align:center; padding:4rem 0 2.5rem; }
.hero-badge {
  display:inline-flex; align-items:center; gap:8px;
  background:rgba(99,102,241,.08); border:1px solid rgba(99,102,241,.25);
  border-radius:30px; padding:5px 16px; font-size:10.5px; font-weight:700;
  text-transform:uppercase; letter-spacing:.12em; color:#6366F1; margin-bottom:22px;
}
.hero-badge::before { content:'●'; color:#F43F5E; animation:pulse 2s infinite; }
@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.4} }
.hero-h1 { font-size:56px; font-weight:700; letter-spacing:-.05em; color:#1E1B4B; line-height:1.05; margin-bottom:18px; }
.hero-h1 .g1 { background:linear-gradient(90deg,#6366F1 0%,#F43F5E 55%,#F59E0B 100%); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }
.hero-sub { font-size:15px; color:#6B7280; line-height:1.75; max-width:580px; margin:0 auto 36px; }
.hero-sub strong { color:#4338CA; }

.stat-strip { display:grid; grid-template-columns:repeat(4,1fr); gap:13px; margin:2rem 0 1.8rem; }
.stat-box { background:#FFFFFF; border:1px solid rgba(99,102,241,.12); border-radius:14px; padding:22px; text-align:center; }
.stat-num {
  font-family:'Fira Code',monospace; font-size:32px; font-weight:600;
  background:linear-gradient(135deg,#6366F1,#F43F5E);
  -webkit-background-clip:text; -webkit-text-fill-color:transparent; letter-spacing:-.03em;
}
.stat-desc { font-size:11.5px; color:#6B7280; margin-top:5px; font-weight:500; }

.svc-row {
  background:#FFFFFF; border:1px solid rgba(99,102,241,.10);
  border-radius:10px; padding:11px 15px; margin-bottom:8px;
  display:flex; gap:13px; align-items:flex-start;
}
.svc-title { color:#6366F1; font-size:13px; font-weight:700; }
.svc-desc  { color:#6B7280; font-size:11.5px; line-height:1.5; }

.tech {
  background:#FFFFFF; border:1px solid rgba(99,102,241,.10);
  border-left:3px solid; border-radius:0 9px 9px 0;
  padding:9px 15px; margin-bottom:8px;
  display:flex; align-items:center; justify-content:space-between;
}
.tech-n { font-size:13px; font-weight:700; color:#1E1B4B; }
.tech-d { font-size:11px; color:#6B7280; }

.ctr {
  background:#FFFFFF; border:1px solid rgba(99,102,241,.10);
  border-radius:11px; padding:11px 16px; margin-bottom:9px;
  display:flex; gap:14px; align-items:center;
}
.ctr-lbl { font-size:9px; text-transform:uppercase; letter-spacing:.12em; color:#6366F1; font-weight:700; }
.ctr-val { font-size:13px; color:#374151; }

/* Admin panel specific */
.admin-stat {
  background:#FFFFFF; border:1px solid rgba(99,102,241,.15);
  border-radius:14px; padding:20px; text-align:center;
}
.admin-stat-n {
  font-family:'Fira Code',monospace; font-size:30px; font-weight:700;
  background:linear-gradient(135deg,#6366F1,#F43F5E);
  -webkit-background-clip:text; -webkit-text-fill-color:transparent;
}
.admin-stat-l { font-size:11px; color:#9CA3AF; margin-top:4px; font-weight:600; }

.user-card {
  background:#FFFFFF; border:1px solid rgba(99,102,241,.12);
  border-radius:13px; padding:14px 18px; margin-bottom:10px;
  display:flex; align-items:center; gap:16px;
}
.user-av {
  width:40px; height:40px; border-radius:50%;
  display:flex; align-items:center; justify-content:center; font-size:18px; flex-shrink:0;
}
.user-av.admin { background:linear-gradient(135deg,#405DE6,#833AB4); }
.user-av.user  { background:linear-gradient(135deg,#FD1D1D,#E1306C); }
.user-name { font-size:13px; font-weight:700; color:#1E1B4B; }
.user-role { font-size:11px; color:#9CA3AF; }
.user-status {
  margin-left:auto; font-size:10px; font-weight:700; letter-spacing:.08em;
  text-transform:uppercase; padding:3px 10px; border-radius:20px;
}
.status-active { background:rgba(16,185,129,.12); color:#10B981; border:1px solid rgba(16,185,129,.25); }
.status-idle   { background:rgba(245,158,11,.12);  color:#F59E0B; border:1px solid rgba(245,158,11,.25); }
</style>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
#  LOAD DATA  (only for users; admins get panel data instead)
# ══════════════════════════════════════════════════════════════════════════════
is_admin = st.session_state.role == "admin"

if not is_admin and DATA_AVAILABLE:
    leads, posts, dim_cat = load_all()
    CATS  = sorted(leads["Category_Name"].dropna().unique())
    QUALS = ["High", "Medium", "Low"]
    TIERS = ["Nano", "Micro", "Mid", "Macro", "Mega"]
    YEARS = sorted(posts["Year"].dropna().astype(int).unique())
    KPI_ALL = summary_kpis(leads, posts)
    CAT_COLORS = {"Tech":"#6366F1","Fashion":"#EC4899","Fitness":"#F43F5E","Travel":"#10B981","Food":"#F59E0B"}
    Q_COLORS   = {"High":"#10B981","Medium":"#F59E0B","Low":"#EF4444"}
    T_COLORS   = {"Nano":"#E0E7FF","Micro":"#A5B4FC","Mid":"#6366F1","Macro":"#4338CA","Mega":"#F43F5E"}
    S_COLORS   = {"Positive":"#10B981","Neutral":"#6366F1","Negative":"#EF4444"}
    BG   = "rgba(0,0,0,0)"
    GRID = "rgba(99,102,241,.08)"
    FC   = "#6B7280"

# ══════════════════════════════════════════════════════════════════════════════
#  CHART HELPERS
# ══════════════════════════════════════════════════════════════════════════════
def cly(fig, h=340, title=""):
    BG_   = "rgba(0,0,0,0)"
    GRID_ = "rgba(99,102,241,.08)"
    FC_   = "#6B7280"
    fig.update_layout(
        title=dict(text=title, font=dict(color="#4B5563",size=11,family="Space Grotesk"), x=0),
        paper_bgcolor=BG_, plot_bgcolor=BG_,
        font=dict(color=FC_, family="Space Grotesk", size=11),
        height=h, margin=dict(l=8,r=8,t=32 if title else 10,b=8),
        legend=dict(bgcolor="rgba(0,0,0,0)", bordercolor="rgba(0,0,0,0)", font=dict(color=FC_, size=10)),
        xaxis=dict(gridcolor=GRID_, linecolor=GRID_, showgrid=True, tickfont=dict(color="#4B5563"), zerolinecolor=GRID_),
        yaxis=dict(gridcolor=GRID_, linecolor=GRID_, showgrid=True, tickfont=dict(color="#4B5563"), zerolinecolor=GRID_),
    )
    return fig

def kc(icon, label, value, sub, sub_cls, accent):
    return f"""<div class="kc kc-{accent}">
<div class="kc-icon kci-{accent}">{icon}</div>
<div class="kc-label">{label}</div>
<div class="kc-value">{value}</div>
<div class="kc-sub"><span class="{sub_cls}">{sub}</span></div></div>"""

def ic(cls, emoji, title, body):
    return f"""<div class="ic ic-{cls}">
<div class="ic-emoji">{emoji}</div>
<div class="ic-title">{title}</div>
<div class="ic-body">{body}</div></div>"""

def sec(label):
    st.markdown(f"<div class='sec'>{label}</div>", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
#  SIDEBAR  —  Role-based navigation
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("""
    <div class="sb-logo">
      <div class="sb-logo-mark">🔮</div>
      <div class="sb-logo-name">INSTAscribe</div>
      <div class="sb-logo-ver">Pro · v3.0 · 2024–2025</div>
    </div>
    """, unsafe_allow_html=True)

    role_icon  = "🛡️" if is_admin else "👤"
    role_label = "Administrator" if is_admin else "User"
    role_color = "#6366F1" if is_admin else "#10B981"
    st.markdown(f"""
    <div style="margin:0 12px 10px;background:rgba(255,255,255,.85);
                border:1px solid {role_color}30;border-radius:10px;
                padding:9px 14px;display:flex;align-items:center;gap:10px">
      <span style="font-size:18px">{role_icon}</span>
      <div>
        <div style="font-size:12px;font-weight:700;color:#1E1B4B">@{st.session_state.username}</div>
        <div style="font-size:10px;font-weight:700;letter-spacing:.08em;text-transform:uppercase;color:{role_color}">{role_label}</div>
        <div style="font-size:9px;color:#A5B4FC;margin-top:1px">Session: {(st.session_state.session_id or '')[:8]}</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<div class='sb-section'>Navigation</div>", unsafe_allow_html=True)

    # ── Admin sees ONLY admin pages ───────────────────────────────────────────
    if is_admin:
        nav_options = [
            "🛡️  Admin Panel",
            "📋  Sessions",
            # Logout handled separately below
        ]
    else:
        # ── User sees all dashboard pages ─────────────────────────────────────
        nav_options = [
            "🌌  Command Center",
            "📡  Lead Radar",
            "📊  Analytics Hub",
            "🤖  Score Engine",
            "💡  Intelligence",
            "ℹ️  About",
            "📞  Contact",
        ]

    page = st.radio("", nav_options, label_visibility="collapsed")

    # ── User sidebar extras ───────────────────────────────────────────────────
    if not is_admin and DATA_AVAILABLE:
        st.markdown("<div class='sb-section' style='margin-top:8px'>Data Filters</div>", unsafe_allow_html=True)
        cat_f   = st.multiselect("Categories", CATS, default=CATS, key="cf", label_visibility="collapsed")
        qual_f  = st.multiselect("Quality", QUALS, default=QUALS, key="qf", label_visibility="collapsed")
        score_f = st.slider("Min Score", 0, 80, 0, key="sf", label_visibility="collapsed")
        yr_f    = st.slider("Year", int(min(YEARS)), int(max(YEARS)), (int(min(YEARS)), int(max(YEARS))), key="yf", label_visibility="collapsed")

        fl  = leads[leads["Category_Name"].isin(cat_f) &
                    leads["Lead_Quality"].isin(qual_f) &
                    (leads["Lead_Score"] >= score_f)]
        fp  = posts[posts["Category_Name"].isin(cat_f) &
                    posts["Year"].isin(range(yr_f[0], yr_f[1]+1))]
        KPI = summary_kpis(fl, fp)

        st.markdown(f"""
        <div class="sb-chips">
          <div class="sb-chip">👤 <strong>{KPI_ALL['n_leads']:,}</strong>&nbsp;Influencers</div>
          <div class="sb-chip">📝 <strong>{KPI_ALL['n_posts']:,}</strong>&nbsp;Posts</div>
          <div class="sb-chip">🎯 <strong>{KPI_ALL['hq_rate']}%</strong>&nbsp;HQ Rate</div>
        </div>
        """, unsafe_allow_html=True)

    # ── Login time info ───────────────────────────────────────────────────────
    if st.session_state.login_time:
        st.markdown(f"""
        <div style="margin:8px 12px 6px;padding:7px 12px;background:rgba(99,102,241,.06);
                    border:1px solid rgba(99,102,241,.15);border-radius:8px;font-size:9.5px;color:#9CA3AF">
          🕐 Logged in: {st.session_state.login_time}
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='padding:0 12px 16px'>", unsafe_allow_html=True)
    if st.button("🚪  Sign Out", use_container_width=True, key="logout_btn"):
        do_logout()
    st.markdown("</div>", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
#  ADMIN PANEL  (admin only)
# ══════════════════════════════════════════════════════════════════════════════
if is_admin and "Admin Panel" in page:
    require_role("admin")
    log_event("PAGE VIEW", "Admin Panel")

    st.markdown("""<div class="pg-header">
      <div class="pg-eyebrow">🛡️ Administrator Console</div>
      <div class="pg-title">Admin <span class="hl">Panel</span></div>
      <div class="pg-sub">User management · system overview · access control · activity monitoring</div>
    </div>""", unsafe_allow_html=True)

    # ── KPI strip ─────────────────────────────────────────────────────────────
    total_users  = len(CREDENTIALS)
    admin_users  = sum(1 for v in CREDENTIALS.values() if v["role"] == "admin")
    std_users    = total_users - admin_users
    total_events = len(st.session_state.activity_log)

    st.markdown(f"""
    <div style="display:grid;grid-template-columns:repeat(4,1fr);gap:13px;margin-bottom:1.8rem">
      <div class="admin-stat">
        <div style="font-size:24px;margin-bottom:8px">👥</div>
        <div class="admin-stat-n">{total_users}</div>
        <div class="admin-stat-l">Total Accounts</div>
      </div>
      <div class="admin-stat">
        <div style="font-size:24px;margin-bottom:8px">🛡️</div>
        <div class="admin-stat-n">{admin_users}</div>
        <div class="admin-stat-l">Admin Accounts</div>
      </div>
      <div class="admin-stat">
        <div style="font-size:24px;margin-bottom:8px">👤</div>
        <div class="admin-stat-n">{std_users}</div>
        <div class="admin-stat-l">Standard Users</div>
      </div>
      <div class="admin-stat">
        <div style="font-size:24px;margin-bottom:8px">📋</div>
        <div class="admin-stat-n">{total_events}</div>
        <div class="admin-stat-l">Activity Events</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    tabs = st.tabs(["👥 User Directory", "🔐 Access Control", "📊 System Info"])

    with tabs[0]:
        sec("All Registered Accounts")
        for uid_, creds_ in CREDENTIALS.items():
            role_     = creds_["role"]
            av_class  = "admin" if role_ == "admin" else "user"
            av_emoji  = "🛡️" if role_ == "admin" else "👤"
            is_me     = uid_ == st.session_state.username
            badge     = "<span style='font-size:9px;background:#6366F1;color:#fff;border-radius:10px;padding:1px 7px;margin-left:6px'>YOU</span>" if is_me else ""
            st.markdown(f"""
            <div class="user-card">
              <div class="user-av {av_class}">{av_emoji}</div>
              <div style="flex:1">
                <div class="user-name">@{uid_} {badge}</div>
                <div class="user-role">{creds_['display']} · {role_.capitalize()}</div>
              </div>
              <span class="user-status {'status-active' if is_me else 'status-idle'}">
                {'● Active' if is_me else '○ Idle'}
              </span>
            </div>
            """, unsafe_allow_html=True)

    with tabs[1]:
        sec("Role-Based Access Matrix")
        st.markdown("""
        <div class="gp">
          <table style="width:100%;border-collapse:collapse;font-size:12.5px">
            <thead>
              <tr style="border-bottom:2px solid rgba(99,102,241,.15)">
                <th style="text-align:left;padding:10px 8px;color:#6366F1;font-size:10px;letter-spacing:.1em;text-transform:uppercase">Page / Feature</th>
                <th style="padding:10px 14px;color:#6366F1;font-size:10px;letter-spacing:.1em;text-transform:uppercase;text-align:center">Admin</th>
                <th style="padding:10px 14px;color:#6366F1;font-size:10px;letter-spacing:.1em;text-transform:uppercase;text-align:center">User</th>
              </tr>
            </thead>
            <tbody>
        """ + "".join([
            f"""<tr style="border-bottom:1px solid rgba(99,102,241,.07)">
                <td style="padding:9px 8px;color:#374151;font-weight:500">{page_}</td>
                <td style="text-align:center;padding:9px 14px">{a_}</td>
                <td style="text-align:center;padding:9px 14px">{u_}</td>
              </tr>"""
            for page_, a_, u_ in [
                ("🛡️ Admin Panel",      "✅", "🚫"),
                ("📋 Sessions",         "✅", "🚫"),
                ("🌌 Command Center",   "🚫", "✅"),
                ("📡 Lead Radar",       "🚫", "✅"),
                ("📊 Analytics Hub",   "🚫", "✅"),
                ("🤖 Score Engine",     "🚫", "✅"),
                ("💡 Intelligence",     "🚫", "✅"),
                ("ℹ️ About",           "🚫", "✅"),
                ("📞 Contact",         "🚫", "✅"),
                ("Data Filters",        "🚫", "✅"),
                ("CSV Export",          "🚫", "✅ (admin accounts)"),
                ("Activity Log",        "✅", "🚫"),
            ]
        ]) + """
            </tbody>
          </table>
        </div>
        """, unsafe_allow_html=True)

    with tabs[2]:
        sec("Current Session Info")
        st.markdown(f"""
        <div class="gp">
          <table style="width:100%;border-collapse:collapse;font-size:12.5px">
            {''.join(f'<tr style="border-bottom:1px solid rgba(99,102,241,.08)"><td style="padding:9px 6px;color:#9CA3AF;font-weight:600;width:40%">{k}</td><td style="padding:9px 6px;color:#1E1B4B;font-weight:600;font-family:\'Fira Code\',monospace;font-size:12px">{v}</td></tr>' for k, v in [
                ("Username",    f"@{st.session_state.username}"),
                ("Role",        st.session_state.role.capitalize()),
                ("Display Name",st.session_state.display_name),
                ("Session ID",  st.session_state.session_id),
                ("Login Time",  st.session_state.login_time),
                ("Platform",    "INSTAscribe Pro v3.0"),
                ("Auth Method", "Password (role-based)"),
            ])}
          </table>
        </div>
        """, unsafe_allow_html=True)

        sec("Quick Actions")
        col_a, col_b = st.columns(2)
        with col_a:
            if st.button("🔄  Refresh Session Info", use_container_width=True):
                log_event("ADMIN ACTION", "Refreshed session info")
                st.rerun()
        with col_b:
            if st.button("🗑️  Clear Activity Log", use_container_width=True):
                st.session_state.activity_log = []
                log_event("ADMIN ACTION", "Activity log cleared")
                st.success("✅ Activity log cleared.")


# ══════════════════════════════════════════════════════════════════════════════
#  SESSIONS PAGE  (admin only)
# ══════════════════════════════════════════════════════════════════════════════
elif is_admin and "Sessions" in page:
    require_role("admin")
    log_event("PAGE VIEW", "Sessions")

    st.markdown("""<div class="pg-header">
      <div class="pg-eyebrow">📋 Session Management</div>
      <div class="pg-title">Active <span class="hl">Sessions</span></div>
      <div class="pg-sub">Live session monitor · activity log · authentication events</div>
    </div>""", unsafe_allow_html=True)

    # ── Current session card ──────────────────────────────────────────────────
    sec("Current Active Session")
    login_dt  = datetime.strptime(st.session_state.login_time, "%Y-%m-%d %H:%M:%S") if st.session_state.login_time else datetime.now()
    duration  = datetime.now() - login_dt
    dur_str   = f"{int(duration.total_seconds() // 60)}m {int(duration.total_seconds() % 60)}s"

    st.markdown(f"""
    <div style="background:linear-gradient(135deg,rgba(99,102,241,.08),rgba(244,63,94,.05));
                border:1.5px solid rgba(99,102,241,.25);border-radius:16px;padding:22px 26px;margin-bottom:20px">
      <div style="display:flex;align-items:center;gap:18px;flex-wrap:wrap">
        <div style="width:54px;height:54px;border-radius:50%;background:linear-gradient(135deg,#405DE6,#833AB4);
                    display:flex;align-items:center;justify-content:center;font-size:22px;flex-shrink:0">🛡️</div>
        <div style="flex:1">
          <div style="font-size:16px;font-weight:700;color:#1E1B4B">@{st.session_state.username}
            <span style="font-size:10px;background:#10B981;color:#fff;border-radius:10px;
                         padding:1px 8px;margin-left:8px;vertical-align:middle">● ACTIVE</span>
          </div>
          <div style="font-size:11px;color:#9CA3AF;margin-top:3px">
            Session ID: <code style="background:rgba(99,102,241,.1);padding:1px 6px;border-radius:4px">{st.session_state.session_id}</code>
          </div>
        </div>
        <div style="display:flex;gap:18px;text-align:center;flex-wrap:wrap">
          <div>
            <div style="font-size:10px;color:#9CA3AF;font-weight:700;text-transform:uppercase;letter-spacing:.1em">Login Time</div>
            <div style="font-family:'Fira Code',monospace;font-size:13px;color:#1E1B4B;font-weight:600;margin-top:3px">{st.session_state.login_time}</div>
          </div>
          <div>
            <div style="font-size:10px;color:#9CA3AF;font-weight:700;text-transform:uppercase;letter-spacing:.1em">Duration</div>
            <div style="font-family:'Fira Code',monospace;font-size:13px;color:#6366F1;font-weight:700;margin-top:3px">{dur_str}</div>
          </div>
          <div>
            <div style="font-size:10px;color:#9CA3AF;font-weight:700;text-transform:uppercase;letter-spacing:.1em">Events</div>
            <div style="font-family:'Fira Code',monospace;font-size:13px;color:#F43F5E;font-weight:700;margin-top:3px">{len(st.session_state.activity_log)}</div>
          </div>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Activity log ──────────────────────────────────────────────────────────
    sec("Activity Log")
    if st.session_state.activity_log:
        log_df = pd.DataFrame(st.session_state.activity_log[::-1])  # newest first
        st.dataframe(log_df, use_container_width=True, height=360)

        st.download_button(
            "⬇️  Export Activity Log (CSV)",
            data=log_df.to_csv(index=False),
            file_name="instascribe_activity_log.csv",
            mime="text/csv",
        )
    else:
        st.info("No activity recorded yet in this session.")

    # ── Event breakdown ───────────────────────────────────────────────────────
    if len(st.session_state.activity_log) > 1:
        sec("Event Type Breakdown")
        log_df2 = pd.DataFrame(st.session_state.activity_log)
        ev_counts = log_df2["event"].value_counts().reset_index()
        ev_counts.columns = ["Event", "Count"]
        fig = go.Figure(go.Bar(
            x=ev_counts["Count"], y=ev_counts["Event"], orientation="h",
            marker=dict(color="#6366F1", opacity=0.80, line=dict(width=0)),
            text=ev_counts["Count"], textposition="outside",
            textfont=dict(color="#9CA3AF", size=11)
        ))
        cly(fig, h=max(200, len(ev_counts)*50))
        st.plotly_chart(fig, use_container_width=True)

    # ── Refresh button ────────────────────────────────────────────────────────
    if st.button("🔄  Refresh", use_container_width=False):
        st.rerun()


# ══════════════════════════════════════════════════════════════════════════════
#  USER PAGES  —  All existing dashboard pages, completely unchanged
# ══════════════════════════════════════════════════════════════════════════════

# Block admin from user pages
elif is_admin:
    st.markdown("""
    <div style='text-align:center;padding:5rem 2rem'>
      <div style='font-size:72px;margin-bottom:20px'>🚫</div>
      <div style='font-size:24px;font-weight:700;color:#1E1B4B;margin-bottom:10px'>Access Denied</div>
      <div style='font-size:14px;color:#9CA3AF;max-width:440px;margin:0 auto;line-height:1.8'>
        Admin accounts do not have access to user dashboard pages.<br>
        Use the Admin Panel and Sessions pages instead.
      </div>
    </div>""", unsafe_allow_html=True)

elif not DATA_AVAILABLE:
    st.warning("⚠️  `data_loader.py` not found. Please ensure `data_loader.py` is in the same directory as `app.py`.")
    st.info("Once `data_loader.py` is available, all dashboard pages will render correctly.")

# ──────────────────────────────────────────────────────────────────────────────
#  PAGE 1 — COMMAND CENTER
# ──────────────────────────────────────────────────────────────────────────────
elif "Command Center" in page:
    log_event("PAGE VIEW", "Command Center")
    top_cat  = leads.groupby("Category_Name")["Engagement"].sum().idxmax()
    top_er   = leads.groupby("Category_Name")["Engagement_Rate"].mean().idxmax()
    top_er_v = leads.groupby("Category_Name")["Engagement_Rate"].mean().max()
    best_q   = leads.groupby("Category_Name").apply(lambda x:(x["Lead_Quality"]=="High").mean()).idxmax()

    st.markdown(f"""
    <div class="hero">
      <div class="hero-badge">● Live Intelligence  ·  20K Influencers  ·  20K Posts</div>
      <div class="hero-h1">Influence at<br><span class="g1">Machine Speed.</span></div>
      <div class="hero-sub">
        INSTAscribe Pro surfaces <strong>{KPI_ALL['hq_leads']:,} outreach-ready creators</strong>
        from 20,000 influencers across 5 categories — scored by an AI engine
        weighing engagement, reach, and SaaS relevance in real time.
      </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="kpi-row kpi-row-6">
      {kc("👤","Total Influencers",f"{KPI['n_leads']:,}","↑ Full dataset","up","v")}
      {kc("📝","Total Posts",f"{KPI['n_posts']:,}","↑ All records","up","c")}
      {kc("📈","Avg Eng. Rate",f"{KPI['avg_er']:.1f}%","↑ Overall","up","g")}
      {kc("🎯","HQ Leads",f"{KPI['hq_leads']:,}",f"↑ {KPI['hq_rate']}% of total","up","a")}
      {kc("🤖","Avg Lead Score",f"{KPI['avg_score']:.1f}","Out of 100","neu","v")}
      {kc("⚡","YoY Growth",f"{KPI['yoy_growth']:+.1f}%","vs prior year","up" if KPI['yoy_growth']>=0 else "down","c")}
    </div>
    """, unsafe_allow_html=True)

    sec("Engagement Landscape")
    c1, c2, c3 = st.columns([1.1, 1.6, 1])
    with c1:
        st.markdown("<div class='gp'><div class='gp-title'>Lead Quality Pipeline <span class='tag tag-live'>Live</span></div>", unsafe_allow_html=True)
        lq = fl["Lead_Quality"].value_counts().reset_index(); lq.columns = ["Quality","Count"]
        fig = go.Figure(go.Pie(labels=lq["Quality"], values=lq["Count"], hole=0.64,
            marker=dict(colors=[Q_COLORS.get(x,"#555") for x in lq["Quality"]], line=dict(color="#F8F7FF", width=2.5)),
            textinfo="label+percent", textfont=dict(size=10, color="#9CA3AF")))
        fig.update_layout(showlegend=False)
        cly(fig, h=280)
        fig.add_annotation(text=f"<b style='font-size:16px'>{len(fl):,}</b><br><span style='font-size:9px;color:#4B5563'>TOTAL</span>",
                           x=0.5, y=0.5, showarrow=False, font=dict(size=13, color="#1E1B4B"))
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with c2:
        st.markdown("<div class='gp'><div class='gp-title'>Monthly Engagement Trend <span class='tag tag-live'>Live</span></div>", unsafe_allow_html=True)
        monthly = fp.groupby("Month")["Engagement"].sum().reset_index()
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=monthly["Month"], y=monthly["Engagement"], mode="lines",
            line=dict(color="#6366F1", width=2.5, shape="spline", smoothing=1.2),
            fill="tozeroy", fillcolor="rgba(99,102,241,.06)", name="Engagement"))
        if len(monthly) > 3:
            monthly["Roll"] = monthly["Engagement"].rolling(3, min_periods=1).mean()
            fig.add_trace(go.Scatter(x=monthly["Month"], y=monthly["Roll"], mode="lines",
                line=dict(color="#F43F5E", width=1.5, dash="dot"), name="3M Avg"))
        cly(fig, h=280)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with c3:
        st.markdown("<div class='gp'><div class='gp-title'>Influencers by Category</div>", unsafe_allow_html=True)
        cc = fl["Category_Name"].value_counts().reset_index(); cc.columns = ["Cat","N"]
        fig = px.bar(cc, x="N", y="Cat", orientation="h", color="Cat", color_discrete_map=CAT_COLORS)
        fig.update_layout(showlegend=False, yaxis_title="", xaxis_title="")
        fig.update_traces(marker_line_width=0)
        cly(fig, h=280)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    sec("Category Benchmarks")
    c4, c5, c6 = st.columns(3)
    with c4:
        st.markdown("<div class='gp'><div class='gp-title'>Avg ER by Category</div>", unsafe_allow_html=True)
        avg_er = fl.groupby("Category_Name")["Engagement_Rate"].mean().sort_values()
        fig = go.Figure(go.Bar(x=avg_er.values, y=avg_er.index, orientation="h",
            marker=dict(color=[CAT_COLORS.get(c,"#555") for c in avg_er.index], opacity=0.85, line=dict(width=0))))
        cly(fig, h=250); st.plotly_chart(fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with c5:
        st.markdown("<div class='gp'><div class='gp-title'>Total Engagement by Category</div>", unsafe_allow_html=True)
        te = fl.groupby("Category_Name")["Engagement"].sum().reset_index()
        fig = px.bar(te, x="Category_Name", y="Engagement", color="Category_Name", color_discrete_map=CAT_COLORS)
        fig.update_traces(marker_line_width=0); fig.update_layout(showlegend=False, xaxis_title="", yaxis_title="")
        cly(fig, h=250); st.plotly_chart(fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with c6:
        st.markdown("<div class='gp'><div class='gp-title'>Avg Followers by Category</div>", unsafe_allow_html=True)
        af = fl.groupby("Category_Name")["Follower_Count"].mean().sort_values()
        fig = go.Figure(go.Bar(x=af.values, y=af.index, orientation="h",
            marker=dict(color=[CAT_COLORS.get(c,"#555") for c in af.index], opacity=0.85, line=dict(width=0))))
        cly(fig, h=250); st.plotly_chart(fig, use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(f"""
    <div class="stat-strip">
      <div class="stat-box"><div class="stat-num">{top_cat}</div><div class="stat-desc">Top Engagement Category</div></div>
      <div class="stat-box"><div class="stat-num">{top_er_v:.1f}%</div><div class="stat-desc">Peak Avg ER ({top_er})</div></div>
      <div class="stat-box"><div class="stat-num">{best_q}</div><div class="stat-desc">Best Lead Quality Category</div></div>
      <div class="stat-box"><div class="stat-num">{KPI_ALL['pos_sent_pct']:.0f}%</div><div class="stat-desc">Brand-Safe Posts</div></div>
    </div>
    """, unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────────────
#  PAGE 2 — LEAD RADAR
# ──────────────────────────────────────────────────────────────────────────────
elif "Lead Radar" in page:
    log_event("PAGE VIEW", "Lead Radar")
    st.markdown("""<div class="pg-header">
      <div class="pg-eyebrow">📡 Lead Intelligence Hub</div>
      <div class="pg-title">Creator <span class="hl">Radar</span></div>
      <div class="pg-sub">Follower tiers · ER scatter · authenticity signals · top creator tables</div>
    </div>""", unsafe_allow_html=True)

    sec("Audience Architecture")
    r1, r2 = st.columns(2)
    with r1:
        st.markdown("<div class='gp'><div class='gp-title'>Follower Tier Distribution <span class='tag tag-ai'>AI</span></div>", unsafe_allow_html=True)
        tc = fl.groupby(["Category_Name","Tier"]).size().reset_index(name="Count")
        fig = px.bar(tc, x="Category_Name", y="Count", color="Tier", barmode="stack",
                     color_discrete_map=T_COLORS, category_orders={"Tier":TIERS})
        fig.update_traces(marker_line_width=0); cly(fig, h=320)
        st.plotly_chart(fig, use_container_width=True); st.markdown("</div>", unsafe_allow_html=True)

    with r2:
        st.markdown("<div class='gp'><div class='gp-title'>Followers vs Engagement Rate <span class='tag tag-ai'>AI</span></div>", unsafe_allow_html=True)
        samp = fl.sample(min(500, len(fl)), random_state=42)
        fig = px.scatter(samp, x="Follower_Count", y="Engagement_Rate", size="Engagement",
                         color="Category_Name", color_discrete_map=CAT_COLORS, size_max=28, opacity=0.72,
                         hover_data=["Handle","Lead_Quality","Lead_Score"],
                         labels={"Follower_Count":"Followers","Engagement_Rate":"ER %"})
        cly(fig, h=320); st.plotly_chart(fig, use_container_width=True); st.markdown("</div>", unsafe_allow_html=True)

    sec("Creator Tables")
    t1, t2 = st.columns(2)
    with t1:
        st.markdown("<div class='gp'><div class='gp-title'>Top 20 by Engagement <span class='tag tag-live'>Live</span></div>", unsafe_allow_html=True)
        top20 = fl.nlargest(20,"Engagement")[["Handle","Category_Name","Follower_Count","Engagement_Rate",
             "Engagement","Lead_Score","Lead_Quality"]].reset_index(drop=True)
        st.dataframe(top20, use_container_width=True, height=340); st.markdown("</div>", unsafe_allow_html=True)

    with t2:
        st.markdown("<div class='gp'><div class='gp-title'>High-ER Leaders (ER > 10%) <span class='tag tag-alert'>Hot</span></div>", unsafe_allow_html=True)
        her = fl[fl["Engagement_Rate"]>10].nlargest(15,"Engagement_Rate")[
            ["Handle","Category_Name","Engagement_Rate","Follower_Count","Lead_Score","Priority_Level"]
        ].reset_index(drop=True)
        st.dataframe(her, use_container_width=True, height=340); st.markdown("</div>", unsafe_allow_html=True)

    sec("Authenticity Scanner")
    a1, a2 = st.columns([1.6, 1])
    with a1:
        st.markdown("<div class='gp'><div class='gp-title'>Following / Follower Ratio — Gradient Authenticity Map</div>", unsafe_allow_html=True)
        ff = fl.groupby("Category_Name")["FF_Ratio"].mean().reset_index()
        fig = go.Figure(go.Bar(x=ff["Category_Name"], y=ff["FF_Ratio"],
            marker=dict(color=ff["FF_Ratio"], colorscale=[[0,"#10B981"],[0.4,"#F59E0B"],[1,"#EF4444"]],
                showscale=True, colorbar=dict(title="FF Ratio", tickfont=dict(color="#4B5563"), bgcolor="rgba(0,0,0,0)"),
                line=dict(width=0)),
            text=ff["FF_Ratio"].round(3), textposition="outside", textfont=dict(color="#9CA3AF", size=11)))
        cly(fig, h=280); fig.update_yaxes(title="Avg FF Ratio")
        st.plotly_chart(fig, use_container_width=True); st.markdown("</div>", unsafe_allow_html=True)

    with a2:
        st.markdown(ic("g","🛡️","Low FF Ratio = Authentic",
            f"<strong>{(fl['FF_Ratio']<0.05).sum():,}</strong> creators maintain FF Ratio < 0.05 — genuine organic growth."), unsafe_allow_html=True)
        st.markdown(ic("a","🔥",f"{(fl['Engagement_Rate']>10).sum():,} Creators ER > 10%",
            "These are the <strong>high-ROI tier</strong> — top candidates for brand outreach."), unsafe_allow_html=True)
        micro_er = fl[fl["Tier"]=="Micro"]["Engagement_Rate"].mean() if (fl["Tier"]=="Micro").any() else 0
        mega_er  = fl[fl["Tier"]=="Mega"]["Engagement_Rate"].mean()  if (fl["Tier"]=="Mega").any()  else 0
        st.markdown(ic("c","📐","Micro Beats Mega on ER",
            f"Micro avg ER: <strong>{micro_er:.2f}%</strong> — Mega avg ER: <strong>{mega_er:.2f}%</strong>."), unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────────────
#  PAGE 3 — ANALYTICS HUB
# ──────────────────────────────────────────────────────────────────────────────
elif "Analytics Hub" in page:
    log_event("PAGE VIEW", "Analytics Hub")
    st.markdown("""<div class="pg-header">
      <div class="pg-eyebrow">📊 Post Analytics & Sentiment</div>
      <div class="pg-title">Content <span class="hl">Intelligence</span></div>
      <div class="pg-sub">Post performance · sentiment trends · hashtag intelligence · 2024–2025</div>
    </div>""", unsafe_allow_html=True)

    st.markdown(f"""
    <div class="kpi-row kpi-row-4">
      {kc("❤️","Avg Likes",f"{KPI['avg_likes']:,.0f}","Per post","up","v")}
      {kc("💬","Avg Comments",f"{KPI['avg_comments']:,.0f}","Per post","up","c")}
      {kc("😊" if KPI['avg_sent']>0 else ("😐" if KPI['avg_sent']==0 else "😟"),"Avg Sentiment",
          "Positive" if KPI['avg_sent']>0 else ("Neutral" if KPI['avg_sent']==0 else "Negative"),
          "Sentiment score","up" if KPI['avg_sent']>0 else ("neu" if KPI['avg_sent']==0 else "down"),"g")}
      {kc("✅","Positive Posts",f"{KPI['pos_sent_pct']:.1f}%","Brand-safe","up","a")}
    </div>
    """, unsafe_allow_html=True)

    sec("Time Series")
    p1, p2 = st.columns(2)
    with p1:
        st.markdown("<div class='gp'><div class='gp-title'>Monthly Engagement Trend</div>", unsafe_allow_html=True)
        me = fp.groupby("Month")["Engagement"].sum().reset_index()
        fig = go.Figure(go.Scatter(x=me["Month"], y=me["Engagement"], mode="lines",
            line=dict(color="#6366F1", width=2.5, shape="spline"),
            fill="tozeroy", fillcolor="rgba(99,102,241,.06)"))
        cly(fig, h=290); st.plotly_chart(fig, use_container_width=True); st.markdown("</div>", unsafe_allow_html=True)

    with p2:
        st.markdown("<div class='gp'><div class='gp-title'>Posts Published Per Month</div>", unsafe_allow_html=True)
        mp = fp.groupby("Month").size().reset_index(name="Posts")
        fig = px.bar(mp, x="Month", y="Posts", color_discrete_sequence=["#6366F1"])
        fig.update_traces(marker_line_width=0); cly(fig, h=290)
        st.plotly_chart(fig, use_container_width=True); st.markdown("</div>", unsafe_allow_html=True)

    sec("Sentiment Intelligence")
    s1, s2, s3 = st.columns(3)
    with s1:
        st.markdown("<div class='gp'><div class='gp-title'>Sentiment Distribution</div>", unsafe_allow_html=True)
        sd = fp["Sent_Label"].value_counts().reset_index(); sd.columns = ["Sentiment","Count"]
        fig = go.Figure(go.Pie(labels=sd["Sentiment"], values=sd["Count"], hole=0.58,
            marker=dict(colors=[S_COLORS.get(s,"#555") for s in sd["Sentiment"]], line=dict(color="#F8F7FF", width=2)),
            textinfo="label+percent", textfont=dict(size=10, color="#9CA3AF")))
        fig.update_layout(showlegend=False); cly(fig, h=280)
        st.plotly_chart(fig, use_container_width=True); st.markdown("</div>", unsafe_allow_html=True)

    with s2:
        st.markdown("<div class='gp'><div class='gp-title'>Avg Sentiment Trend</div>", unsafe_allow_html=True)
        st2 = fp.groupby("Month")["Sentiment_Score"].mean().reset_index()
        fig = go.Figure()
        fig.add_hrect(y0=0.2, y1=1.0, fillcolor="rgba(20,184,166,.05)", line_width=0)
        fig.add_hrect(y0=-1.0, y1=-0.2, fillcolor="rgba(239,68,68,.04)", line_width=0)
        fig.add_trace(go.Scatter(x=st2["Month"], y=st2["Sentiment_Score"], mode="lines+markers",
            line=dict(color="#F43F5E", width=2.5, shape="spline"),
            marker=dict(size=5, color="#FCD34D", line=dict(color="#F8F7FF", width=1.5))))
        cly(fig, h=280); st.plotly_chart(fig, use_container_width=True); st.markdown("</div>", unsafe_allow_html=True)

    with s3:
        st.markdown("<div class='gp'><div class='gp-title'>Sentiment by Category</div>", unsafe_allow_html=True)
        sc_cat = fp.groupby("Category_Name")["Sentiment_Score"].mean().reset_index()
        fig = go.Figure(go.Bar(x=sc_cat["Category_Name"], y=sc_cat["Sentiment_Score"],
            marker=dict(color=[CAT_COLORS.get(c,"#555") for c in sc_cat["Category_Name"]], line=dict(width=0), opacity=0.85)))
        cly(fig, h=280); st.plotly_chart(fig, use_container_width=True); st.markdown("</div>", unsafe_allow_html=True)

    sec("Content Signals")
    h1, h2 = st.columns(2)
    with h1:
        st.markdown("<div class='gp'><div class='gp-title'>Top 15 Hashtags <span class='tag tag-new'>Trending</span></div>", unsafe_allow_html=True)
        tags = pd.Series(" ".join(fp["Hashtags"].dropna()).split()).value_counts().head(15).reset_index()
        tags.columns = ["Hashtag","Count"]
        fig = px.bar(tags, x="Count", y="Hashtag", orientation="h", color="Count",
                     color_continuous_scale=["#EDE9FE","#6366F1","#4338CA"])
        fig.update_traces(marker_line_width=0); fig.update_layout(coloraxis_showscale=False)
        cly(fig, h=370); st.plotly_chart(fig, use_container_width=True); st.markdown("</div>", unsafe_allow_html=True)

    with h2:
        st.markdown("<div class='gp'><div class='gp-title'>Likes vs Comments — Coloured by Sentiment</div>", unsafe_allow_html=True)
        smp = fp.sample(min(600, len(fp)), random_state=42)
        fig = px.scatter(smp, x="Likes", y="Comments", color="Sentiment_Score",
                         color_continuous_scale=["#EF4444","#6366F1","#10B981"],
                         opacity=0.5, hover_data=["Handle","Sent_Label"])
        fig.update_traces(marker=dict(size=4, line=dict(width=0)))
        cly(fig, h=370); st.plotly_chart(fig, use_container_width=True); st.markdown("</div>", unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────────────
#  PAGE 4 — SCORE ENGINE
# ──────────────────────────────────────────────────────────────────────────────
elif "Score Engine" in page:
    log_event("PAGE VIEW", "Score Engine")
    st.markdown("""<div class="pg-header">
      <div class="pg-eyebrow">🤖 AI Lead Scoring Engine</div>
      <div class="pg-title">How We <span class="hl">Score Influencers</span></div>
      <div class="pg-sub">Step-by-step AI scoring · live example walkthrough · pipeline results · export</div>
    </div>""", unsafe_allow_html=True)

    st.markdown(f"""
    <div class="kpi-row kpi-row-4">
      {kc("🚀","High Leads",f"{KPI['hq_leads']:,}",f"↑ {KPI['hq_rate']}% of total","up","g")}
      {kc("📩","Medium Leads",f"{KPI['med_leads']:,}","Nurture pipeline","neu","a")}
      {kc("👁","Low Leads",f"{KPI['low_leads']:,}","Skip for now","down","r")}
      {kc("🤖","Avg Score",f"{KPI['avg_score']:.1f}","Out of 100","neu","v")}
    </div>
    """, unsafe_allow_html=True)

    sec("STEP 1 — What Is Lead Scoring?")
    st.markdown("""
    <div class="gp">
      <div style="font-size:14px;font-weight:700;color:#1E1B4B;margin-bottom:12px">🎯 Why Do We Score Influencers?</div>
      <div style="font-size:13px;color:#6B7280;line-height:1.9;margin-bottom:16px">
        With <strong style="color:#6366F1">20,000 influencers</strong> in our database, it's impossible to manually review each one.
        The <strong style="color:#6366F1">Lead Scoring Engine</strong> automatically ranks every influencer on a scale of
        <strong style="color:#F43F5E">0 → 100</strong> — so your team knows exactly who to contact first, who to nurture, and who to skip.
      </div>
      <div style="display:grid;grid-template-columns:repeat(3,1fr);gap:14px">
        <div style="background:rgba(99,102,241,.06);border:1px solid rgba(99,102,241,.20);border-radius:12px;padding:16px;text-align:center">
          <div style="font-size:28px;margin-bottom:6px">📈</div>
          <div style="font-size:12px;font-weight:700;color:#6366F1;margin-bottom:4px">ENGAGEMENT RATE</div>
          <div style="font-size:22px;font-weight:700;color:#1E1B4B">40%</div>
          <div style="font-size:11px;color:#9CA3AF;margin-top:4px">Biggest factor — how actively the audience interacts</div>
        </div>
        <div style="background:rgba(244,63,94,.06);border:1px solid rgba(244,63,94,.20);border-radius:12px;padding:16px;text-align:center">
          <div style="font-size:28px;margin-bottom:6px">👥</div>
          <div style="font-size:12px;font-weight:700;color:#F43F5E;margin-bottom:4px">FOLLOWER COUNT</div>
          <div style="font-size:22px;font-weight:700;color:#1E1B4B">30%</div>
          <div style="font-size:11px;color:#9CA3AF;margin-top:4px">Reach potential — how wide the audience is</div>
        </div>
        <div style="background:rgba(16,185,129,.06);border:1px solid rgba(16,185,129,.20);border-radius:12px;padding:16px;text-align:center">
          <div style="font-size:28px;margin-bottom:6px">💻</div>
          <div style="font-size:12px;font-weight:700;color:#10B981;margin-bottom:4px">SAAS RELEVANCE</div>
          <div style="font-size:22px;font-weight:700;color:#1E1B4B">10%</div>
          <div style="font-size:11px;color:#9CA3AF;margin-top:4px">How well the creator's niche fits B2B SaaS</div>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    sec("STEP 2 — The Scoring Formula")
    st.markdown("""
    <div class="formula" style="font-size:13px;line-height:2.2">
      <div style="color:#9CA3AF;font-size:10px;letter-spacing:.12em;margin-bottom:8px">LEAD SCORE FORMULA</div>
      Lead_Score = <span>( ER / max_ER × 40 )</span> ← Engagement Rate (max 40 pts)<br>
      &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; + <span>( Followers / max_Followers × 30 )</span> ← Follower Count (max 30 pts)<br>
      &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; + <span>( SaaS_Relevance × 10 )</span> ← SaaS Relevance (max 10 pts)<br>
      &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp; + Score_Range_Midpoint ← Baseline band<br><br>
      <span style="color:#10B981">High ≥ 80</span> → 🚀 Contact Immediately &nbsp;|&nbsp;
      <span style="color:#F59E0B">Medium ≥ 40</span> → 📩 Nurture &nbsp;|&nbsp;
      <span style="color:#EF4444">Low &lt; 40</span> → 👁 Ignore
    </div>
    """, unsafe_allow_html=True)

    sec("STEP 3 — Live Example Walkthrough")
    all_handles = sorted(fl["Handle"].dropna().unique())
    default_handle = fl.nlargest(1, "Lead_Score")["Handle"].iloc[0]
    default_idx = list(all_handles).index(default_handle) if default_handle in all_handles else 0
    sel_handle = st.selectbox("🔍 Select an influencer handle:", all_handles, index=default_idx)

    ex = fl[fl["Handle"] == sel_handle].iloc[0]
    max_er  = fl["Engagement_Rate"].max()
    max_fol = fl["Follower_Count"].max()
    er_pts   = ex["Engagement_Rate"] / max_er * 40
    fol_pts  = ex["Follower_Count"]  / max_fol * 30
    saas_pts = ex["SaaS_W"] * 10
    total_pts = er_pts + fol_pts + saas_pts
    q_color  = {"High":"#10B981","Medium":"#F59E0B","Low":"#EF4444"}
    q_action = {"High":"🚀 Contact Immediately","Medium":"📩 Add to Nurture Campaign","Low":"👁 Skip for Now"}
    q_col = q_color.get(ex["Lead_Quality"],"#6366F1")
    q_act = q_action.get(ex["Lead_Quality"],"–")

    st.markdown(f"""
    <div style="background:#FFFFFF;border:2px solid rgba(99,102,241,.20);border-radius:16px;padding:22px 26px;margin-bottom:16px">
      <div style="display:flex;align-items:center;gap:18px;flex-wrap:wrap">
        <div style="width:58px;height:58px;border-radius:50%;background:linear-gradient(135deg,#6366F1,#F43F5E);
                    display:flex;align-items:center;justify-content:center;font-size:24px;flex-shrink:0">👤</div>
        <div style="flex:1">
          <div style="font-size:20px;font-weight:700;color:#1E1B4B">@{ex['Handle']}</div>
          <div style="font-size:12px;color:#9CA3AF;margin-top:2px">{ex['Category_Name']} · {ex['Tier']} Tier · Priority: {ex['Priority_Level']}</div>
        </div>
        <div style="background:{q_col}18;border:2px solid {q_col}50;border-radius:12px;padding:10px 20px;text-align:center">
          <div style="font-size:10px;font-weight:700;letter-spacing:.12em;color:{q_col};text-transform:uppercase">Lead Quality</div>
          <div style="font-size:22px;font-weight:700;color:{q_col}">{ex['Lead_Quality']}</div>
          <div style="font-size:11px;color:{q_col};margin-top:2px">{q_act}</div>
        </div>
        <div style="background:rgba(99,102,241,.06);border:2px solid rgba(99,102,241,.20);border-radius:12px;padding:10px 20px;text-align:center">
          <div style="font-size:10px;font-weight:700;letter-spacing:.12em;color:#6366F1;text-transform:uppercase">Lead Score</div>
          <div style="font-family:'Fira Code',monospace;font-size:32px;font-weight:700;color:#1E1B4B">{ex['Lead_Score']:.1f}</div>
          <div style="font-size:11px;color:#9CA3AF">out of 100</div>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    ex_c1, ex_c2 = st.columns(2)
    with ex_c1:
        st.markdown("<div class='gp'><div class='gp-title'>📋 Raw Influencer Data</div>", unsafe_allow_html=True)
        st.markdown(f"""
        <table style="width:100%;border-collapse:collapse;font-size:12.5px">
          {''.join(f'<tr style="border-bottom:1px solid rgba(99,102,241,.10)"><td style="padding:9px 6px;color:#9CA3AF;font-weight:600;width:55%">{k}</td><td style="padding:9px 6px;color:#1E1B4B;font-weight:700">{v}</td></tr>' for k,v in [
            ("Handle", f"@{ex['Handle']}"),("Category", ex['Category_Name']),
            ("Follower Count", f"{int(ex['Follower_Count']):,}"),
            ("Engagement Rate", f"{ex['Engagement_Rate']:.2f}%"),
            ("Total Engagement", f"{int(ex['Engagement']):,}"),
            ("SaaS Weight", f"{ex['SaaS_W']:.2f}"),("Tier", ex['Tier']),("FF Ratio", f"{ex['FF_Ratio']:.4f}"),
          ])}
        </table>""", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with ex_c2:
        st.markdown("<div class='gp'><div class='gp-title'>🧮 Score Calculation</div>", unsafe_allow_html=True)
        st.markdown(f"""
        <div style="font-size:12.5px">
          <div style="background:rgba(99,102,241,.06);border-left:3px solid #6366F1;border-radius:0 10px 10px 0;padding:12px 14px;margin-bottom:10px">
            <div style="font-weight:700;color:#6366F1;margin-bottom:4px">① Engagement Rate &nbsp;<span style="background:#6366F1;color:#fff;border-radius:6px;padding:1px 8px;font-size:10px">MAX 40 pts</span></div>
            <div style="color:#6B7280">{ex['Engagement_Rate']:.2f}% ÷ {max_er:.2f}% × 40</div>
            <div style="font-family:'Fira Code',monospace;font-size:15px;font-weight:700;color:#1E1B4B;margin-top:4px">= {er_pts:.2f} pts</div>
          </div>
          <div style="background:rgba(244,63,94,.06);border-left:3px solid #F43F5E;border-radius:0 10px 10px 0;padding:12px 14px;margin-bottom:10px">
            <div style="font-weight:700;color:#F43F5E;margin-bottom:4px">② Follower Count &nbsp;<span style="background:#F43F5E;color:#fff;border-radius:6px;padding:1px 8px;font-size:10px">MAX 30 pts</span></div>
            <div style="color:#6B7280">{int(ex['Follower_Count']):,} ÷ {int(max_fol):,} × 30</div>
            <div style="font-family:'Fira Code',monospace;font-size:15px;font-weight:700;color:#1E1B4B;margin-top:4px">= {fol_pts:.2f} pts</div>
          </div>
          <div style="background:rgba(16,185,129,.06);border-left:3px solid #10B981;border-radius:0 10px 10px 0;padding:12px 14px;margin-bottom:10px">
            <div style="font-weight:700;color:#10B981;margin-bottom:4px">③ SaaS Relevance &nbsp;<span style="background:#10B981;color:#fff;border-radius:6px;padding:1px 8px;font-size:10px">MAX 10 pts</span></div>
            <div style="color:#6B7280">{ex['SaaS_W']:.2f} × 10</div>
            <div style="font-family:'Fira Code',monospace;font-size:15px;font-weight:700;color:#1E1B4B;margin-top:4px">= {saas_pts:.2f} pts</div>
          </div>
          <div style="background:rgba(99,102,241,.10);border:2px solid rgba(99,102,241,.30);border-radius:10px;padding:14px;text-align:center">
            <div style="font-size:11px;font-weight:700;letter-spacing:.1em;color:#6366F1;text-transform:uppercase;margin-bottom:4px">Total Components</div>
            <div style="font-family:'Fira Code',monospace;font-size:28px;font-weight:700;color:#1E1B4B">{total_pts:.1f} <span style="font-size:14px;color:#9CA3AF">/ ~80</span></div>
            <div style="font-size:11px;color:#9CA3AF;margin-top:4px">Final Lead Score (with baseline): <strong style="color:#6366F1">{ex['Lead_Score']:.1f}</strong></div>
          </div>
        </div>""", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown(f"<div class='gp'><div class='gp-title'>📊 Score Gauge — @{ex['Handle']}</div>", unsafe_allow_html=True)
    g1, g2 = st.columns([2, 1])
    with g1:
        BG_ = "rgba(0,0,0,0)"
        fig_g = go.Figure(go.Indicator(
            mode="gauge+number+delta", value=ex["Lead_Score"],
            delta={"reference": KPI["avg_score"], "valueformat": ".1f",
                   "increasing":{"color":"#10B981"}, "decreasing":{"color":"#EF4444"}},
            title={"text": f"@{ex['Handle']}<br><span style='font-size:12px;color:#9CA3AF'>vs avg {KPI['avg_score']:.1f}</span>",
                   "font": {"color":"#1E1B4B","size":14,"family":"Space Grotesk"}},
            gauge={"axis":{"range":[0,100],"tickcolor":"#9CA3AF","tickfont":{"color":"#9CA3AF","size":10}},
                   "bar":{"color":q_col,"thickness":0.28},
                   "bgcolor":"rgba(0,0,0,0)","bordercolor":"rgba(0,0,0,0)",
                   "steps":[{"range":[0,40],"color":"rgba(239,68,68,.12)"},
                             {"range":[40,80],"color":"rgba(245,158,11,.12)"},
                             {"range":[80,100],"color":"rgba(16,185,129,.12)"}],
                   "threshold":{"line":{"color":q_col,"width":3},"thickness":0.85,"value":ex["Lead_Score"]}},
            number={"font":{"color":q_col,"size":36,"family":"Fira Code"},"suffix":"/100"}))
        fig_g.update_layout(paper_bgcolor=BG_, plot_bgcolor=BG_, height=260,
            margin=dict(l=20,r=20,t=40,b=10), font=dict(family="Space Grotesk"))
        st.plotly_chart(fig_g, use_container_width=True)
    with g2:
        st.markdown(f"""
        <div style="padding:10px 0">
          <div style="background:rgba(16,185,129,.10);border:1px solid rgba(16,185,129,.30);border-radius:10px;padding:12px 14px;margin-bottom:8px">
            <div style="font-size:10px;font-weight:700;letter-spacing:.1em;color:#10B981">🚀 HIGH ≥ 80</div>
            <div style="font-size:11.5px;color:#6B7280;margin-top:4px">Contact immediately.</div>
          </div>
          <div style="background:rgba(245,158,11,.10);border:1px solid rgba(245,158,11,.30);border-radius:10px;padding:12px 14px;margin-bottom:8px">
            <div style="font-size:10px;font-weight:700;letter-spacing:.1em;color:#F59E0B">📩 MEDIUM 40–79</div>
            <div style="font-size:11.5px;color:#6B7280;margin-top:4px">Nurture via email or DM.</div>
          </div>
          <div style="background:rgba(239,68,68,.10);border:1px solid rgba(239,68,68,.30);border-radius:10px;padding:12px 14px">
            <div style="font-size:10px;font-weight:700;letter-spacing:.1em;color:#EF4444">👁 LOW &lt; 40</div>
            <div style="font-size:11.5px;color:#6B7280;margin-top:4px">Skip for now.</div>
          </div>
        </div>""", unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)

    sec("STEP 4 — Action Recommendations & Export")
    rec = fl.copy()
    rec["Recommendation"] = rec["Lead_Quality"].map({"High":"🚀 Contact Immediately","Medium":"📩 Nurture","Low":"👁 Ignore"})
    at = rec.nlargest(30,"Lead_Score")[["Handle","Category_Name","Lead_Score","Recommendation","Follower_Count","Engagement_Rate","Priority_Level"]].reset_index(drop=True)
    st.dataframe(at, use_container_width=True, height=320)

    st.markdown("<br>", unsafe_allow_html=True)
    sec("Priority Outreach List — Top 25 High-Quality Leads")
    pl = fl[fl["Lead_Quality"]=="High"].nlargest(25,"Lead_Score")[
        ["Handle","Category_Name","Lead_Score","Follower_Count","Engagement_Rate","Engagement","Priority_Level","Bio_Text"]
    ].reset_index(drop=True)
    st.dataframe(pl, use_container_width=True, height=320)
    st.download_button("⬇️  Export Priority Outreach List  (CSV)", data=pl.to_csv(index=False),
                       file_name="instascribe_pro_outreach.csv", mime="text/csv")


# ──────────────────────────────────────────────────────────────────────────────
#  PAGE 5 — INTELLIGENCE
# ──────────────────────────────────────────────────────────────────────────────
elif "Intelligence" in page:
    log_event("PAGE VIEW", "Intelligence")
    st.markdown("""<div class="pg-header">
      <div class="pg-eyebrow">💡 Auto-Generated Intelligence</div>
      <div class="pg-title">Key <span class="hl">Findings</span></div>
      <div class="pg-sub">Data-driven insights from 20K influencers · 20K posts · 5 categories · 2024–2025</div>
    </div>""", unsafe_allow_html=True)

    top_cat   = leads.groupby("Category_Name")["Engagement"].sum().idxmax()
    top_cat_p = leads.groupby("Category_Name")["Engagement"].sum().max()/leads["Engagement"].sum()*100
    top_er    = leads.groupby("Category_Name")["Engagement_Rate"].mean().idxmax()
    top_er_v  = leads.groupby("Category_Name")["Engagement_Rate"].mean().max()
    best_q    = leads.groupby("Category_Name").apply(lambda x:(x["Lead_Quality"]=="High").mean()).idxmax()
    best_q_v  = leads.groupby("Category_Name").apply(lambda x:(x["Lead_Quality"]=="High").mean()).max()*100
    micro_er  = leads[leads["Tier"]=="Micro"]["Engagement_Rate"].mean()
    mega_er   = leads[leads["Tier"]=="Mega"]["Engagement_Rate"].mean()
    lff       = (leads["FF_Ratio"]<0.05).sum()
    hi_er_n   = (leads["Engagement_Rate"]>10).sum()
    top_tag   = pd.Series(" ".join(posts["Hashtags"].dropna()).split()).value_counts().idxmax()
    peak_mo   = posts.groupby("Month").size().idxmax().strftime("%b %Y")
    sl        = leads.groupby("Category_Name")["SaaS_W"].mean().idxmax()
    top_cr    = leads.nlargest(1,"Lead_Score").iloc[0]
    pos_s     = KPI_ALL["pos_sent_pct"]

    tabs = st.tabs(["📊 Overview","🔍 Leads","📝 Posts","🏷 Categories","🤖 AI Scoring"])

    with tabs[0]:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(ic("v","👑",f"{top_cat} Dominates Engagement", f"<strong>{top_cat}</strong> drives <strong>{top_cat_p:.1f}%</strong> of all network engagement."), unsafe_allow_html=True)
            st.markdown(ic("c","📈",f"{top_er} Leads on ER", f"<strong>{top_er}</strong> averages <strong>{top_er_v:.2f}%</strong> ER vs platform mean <strong>{KPI_ALL['avg_er']:.2f}%</strong>."), unsafe_allow_html=True)
            st.markdown(ic("g","🎯",f"{KPI_ALL['hq_rate']}% Pipeline Ready", f"<strong>{KPI_ALL['hq_leads']:,}</strong> High-Quality leads are export-ready for immediate outreach."), unsafe_allow_html=True)
            st.markdown(ic("a","📅","2024–2025 Live Coverage", f"<strong>{KPI_ALL['n_posts']:,}</strong> posts across <strong>{KPI_ALL['n_leads']:,}</strong> influencers tracked."), unsafe_allow_html=True)
        with c2:
            lq2 = leads["Lead_Quality"].value_counts().reset_index(); lq2.columns=["Q","N"]
            fig = go.Figure(go.Pie(labels=lq2["Q"],values=lq2["N"],hole=0.55,
                marker=dict(colors=[Q_COLORS.get(x,"#555") for x in lq2["Q"]], line=dict(color="#F8F7FF",width=2)),
                textinfo="label+percent",textfont=dict(size=10,color="#9CA3AF")))
            cly(fig,h=240,title="Lead Quality Mix"); st.plotly_chart(fig,use_container_width=True)
            ce = leads.groupby("Category_Name")["Engagement"].sum().reset_index()
            fig2 = px.bar(ce,x="Category_Name",y="Engagement",color="Category_Name",color_discrete_map=CAT_COLORS)
            fig2.update_layout(showlegend=False); fig2.update_traces(marker_line_width=0)
            cly(fig2,h=200,title="Engagement by Category"); st.plotly_chart(fig2,use_container_width=True)

    with tabs[1]:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(ic("v","🔍","Micro Beats Mega on ER", f"Micro avg: <strong>{micro_er:.2f}%</strong> · Mega avg: <strong>{mega_er:.2f}%</strong>."), unsafe_allow_html=True)
            st.markdown(ic("g","🔥",f"{hi_er_n:,} Creators ER > 10%", "The <strong>high-ROI outreach tier</strong> — strong audience engagement per follower."), unsafe_allow_html=True)
            st.markdown(ic("c","✅","Authentic Organic Growth", f"<strong>{lff:,}</strong> creators hold FF Ratio < 0.05."), unsafe_allow_html=True)
            st.markdown(ic("a","📊","Mid & Macro Dominate Tier Mix", "Optimal balance of reach and engagement quality."), unsafe_allow_html=True)
        with c2:
            td = leads["Tier"].value_counts().reset_index(); td.columns=["T","N"]
            fig = px.pie(td,names="T",values="N",color="T",color_discrete_map=T_COLORS,hole=0.52)
            fig.update_traces(textfont=dict(color="#9CA3AF"))
            cly(fig,h=340,title="Tier Distribution"); st.plotly_chart(fig,use_container_width=True)

    with tabs[2]:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(ic("v","❤️",f"Avg {KPI_ALL['avg_likes']:,.0f} Likes Per Post", "Top-tier creators regularly push <strong>100K+ likes</strong>."), unsafe_allow_html=True)
            st.markdown(ic("g","😊",f"{pos_s:.0f}% Brand-Safe", f"<strong>{pos_s:.0f}%</strong> of 20K posts score positive sentiment."), unsafe_allow_html=True)
            st.markdown(ic("c","🏷️",f"'{top_tag}' Is #1 Hashtag", f"<strong>{top_tag}</strong> has the highest frequency — maximum discovery reach."), unsafe_allow_html=True)
            st.markdown(ic("a","📅",f"{peak_mo} Was Peak Month", f"Align campaign launches to <strong>{peak_mo}</strong>."), unsafe_allow_html=True)
        with c2:
            m2 = posts.groupby("Month")["Engagement"].sum().reset_index()
            fig = go.Figure(go.Scatter(x=m2["Month"],y=m2["Engagement"],mode="lines",
                line=dict(color="#E05A2B",width=2.5,shape="spline"),
                fill="tozeroy",fillcolor="rgba(99,102,241,.06)"))
            cly(fig,h=300,title="Total Monthly Engagement"); st.plotly_chart(fig,use_container_width=True)

    with tabs[3]:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(ic("g","🏆",f"{best_q} Best Lead Quality", f"<strong>{best_q}</strong> tops all with <strong>{best_q_v:.1f}%</strong> High-Quality creators."), unsafe_allow_html=True)
            st.markdown(ic("v","💻",f"{sl} Leads SaaS Relevance", f"<strong>{sl}</strong> carries the highest SaaS Weight."), unsafe_allow_html=True)
            st.markdown(ic("c","📊","Wide ER Range Across Categories", "ER varies 2× between categories — vertical selection is critical."), unsafe_allow_html=True)
            st.markdown(ic("a","🌿","Niche Categories Offer Upside", "Smaller categories show less saturation."), unsafe_allow_html=True)
        with c2:
            s2p = leads.groupby("Category_Name").agg(Avg_ER=("Engagement_Rate","mean"),Avg_Sc=("Lead_Score","mean")).reset_index()
            fig = px.scatter(s2p,x="Avg_ER",y="Avg_Sc",text="Category_Name",color="Category_Name",color_discrete_map=CAT_COLORS)
            fig.update_traces(marker=dict(size=18),textposition="top center",textfont=dict(size=9,color="#9CA3AF"))
            cly(fig,h=340,title="Avg ER vs Avg Score"); st.plotly_chart(fig,use_container_width=True)

    with tabs[4]:
        c1, c2 = st.columns(2)
        with c1:
            st.markdown(ic("g","🚀",f"{KPI_ALL['hq_leads']:,} Leads Export-Ready", f"<strong>{KPI_ALL['hq_leads']:,}</strong> influencers score ≥80 — ready for immediate outreach."), unsafe_allow_html=True)
            st.markdown(ic("v","🤖","ER Carries 40% Score Weight", "<strong>ER > 10%</strong> almost always = Medium or High quality."), unsafe_allow_html=True)
            st.markdown(ic("c","📊","Score Composition Varies by Niche", "Tech scores highest on SaaS relevance. Fashion leads on follower volume."), unsafe_allow_html=True)
            st.markdown(ic("a","🎯",f"Top Creator: {top_cr['Handle']}", f"<strong>{top_cr['Handle']}</strong> ({top_cr['Category_Name']}) holds peak score <strong>{top_cr['Lead_Score']:.1f}</strong>."), unsafe_allow_html=True)
        with c2:
            f3 = leads["Lead_Quality"].value_counts().reindex(["High","Medium","Low"]).fillna(0)
            fig = go.Figure(go.Funnel(y=["High","Medium","Low"],x=f3.values,
                textinfo="value+percent initial", textfont=dict(color="#E2E8F0",size=11),
                marker=dict(color=["#10B981","#F59E0B","#EF4444"],line=dict(color="#F8F7FF",width=1.5)),
                connector=dict(line=dict(color="rgba(255,255,255,.05)",width=1))))
            fig.update_layout(paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
                font=dict(color="#6B7280",size=11), height=280,margin=dict(l=8,r=8,t=8,b=8))
            st.plotly_chart(fig,use_container_width=True)


# ──────────────────────────────────────────────────────────────────────────────
#  PAGE 6 — ABOUT
# ──────────────────────────────────────────────────────────────────────────────
elif "About" in page:
    log_event("PAGE VIEW", "About")
    st.markdown("""<div class="pg-header">
      <div class="pg-eyebrow">ℹ️ Platform Overview</div>
      <div class="pg-title">About <span class="hl">INSTAscribe Pro</span></div>
      <div class="pg-sub">What we built · what it does · what it concluded</div>
    </div>""", unsafe_allow_html=True)

    c1, c2 = st.columns([1.1, 1])
    with c1:
        sec("Platform Summary")
        st.markdown("""<div class="gp">
          <div style='font-size:14px;font-weight:700;color:#1E1B4B;margin-bottom:10px'>INSTAscribe Pro — AI Influencer Intelligence Platform</div>
          <div style='font-size:12.5px;color:#6B7280;line-height:1.75'>
            A full-stack analytics platform transforming raw creator data into actionable lead intelligence.
            Analyses <strong style='color:#6366F1'>20,000 influencers</strong> across 5 categories and
            <strong style='color:#6366F1'>20,000 post records</strong> using a multi-factor AI scoring engine
            calibrated on SaaS relevance weights — covering <strong style='color:#6366F1'>2024–2025</strong> live data.
          </div>
        </div>""", unsafe_allow_html=True)
        sec("Services Provided")
        for svc, ic_e, desc in [
            ("Executive KPI Monitoring","📊","Track influencers, engagement rates, lead quality, and pipeline health."),
            ("AI Lead Quality Scoring","🤖","Multi-factor score: ER (40%) · Followers (30%) · SaaS Relevance (10%)."),
            ("Post Analytics & Sentiment","📝","Content trends, hashtag intelligence, and audience mood tracking."),
            ("Category Benchmarking","🏷️","Compare Tech · Fashion · Fitness · Travel · Food across all metrics."),
            ("Authenticity Detection","✅","FF Ratio analysis and tier-level ER benchmarks to flag fake engagement."),
            ("Export-Ready Outreach","📋","Ranked CSV exports filtered by quality, category, and lead score."),
        ]:
            st.markdown(f'<div class="svc-row"><span style="font-size:20px;flex-shrink:0">{ic_e}</span><div><div class="svc-title">{svc}</div><div class="svc-desc">{desc}</div></div></div>', unsafe_allow_html=True)

    with c2:
        sec("Key Conclusions")
        for cls, em, title, body in [
            ("v","📈","ER Is the Primary Lead Driver","40% weight makes Engagement Rate the dominant factor. <strong>ER > 10%</strong> is the primary filter."),
            ("r","⚠️","Follower Count Is Misleading Alone","Mega influencers show lower ER than Micro-tier — raw counts waste campaign budget."),
            ("c","💻","Tech = Best SaaS Fit","Tech carries SaaS Weight of <strong>0.92</strong> — optimal for B2B software and developer tools."),
            ("g","😊","Sentiment Is Overwhelmingly Safe",f"<strong>{KPI_ALL['pos_sent_pct']:.0f}%</strong> brand-safe sentiment across 20K posts."),
            ("a","🔮","20K Records = Statistical Confidence","At this scale every insight is statistically robust. Real, not synthetic, data."),
        ]: st.markdown(ic(cls,em,title,body), unsafe_allow_html=True)
        sec("Technology Stack")
        for name, desc, col in [
            ("Power BI","Original dashboards · DAX measures","#F2C811"),
            ("Python + Streamlit","Web application framework","#EF4444"),
            ("Plotly","Interactive charts & visualisations","#636EFA"),
            ("Pandas / NumPy","Data processing & scoring engine","#10B981"),
            ("Space Grotesk","UI typography · sunrise light theme","#6366F1"),
        ]:
            st.markdown(f'<div class="tech" style="border-left-color:{col}"><div><div class="tech-n" style="color:{col}">{name}</div><div class="tech-d">{desc}</div></div></div>', unsafe_allow_html=True)


# ──────────────────────────────────────────────────────────────────────────────
#  PAGE 7 — CONTACT
# ──────────────────────────────────────────────────────────────────────────────
elif "Contact" in page:
    log_event("PAGE VIEW", "Contact")
    st.markdown("""<div class="pg-header">
      <div class="pg-eyebrow">📞 Get In Touch</div>
      <div class="pg-title">Contact <span class="hl">INSTAscribe Pro</span></div>
      <div class="pg-sub">Partnerships · data queries · custom lead lists · platform feedback</div>
    </div>""", unsafe_allow_html=True)

    c1, c2 = st.columns([1.3, 1])
    with c1:
        sec("Send a Message")
        with st.form("cform"):
            n = st.text_input("Full Name", placeholder="Your name")
            e = st.text_input("Email", placeholder="your@email.com")
            o = st.text_input("Organisation", placeholder="Company / Agency (optional)")
            t = st.selectbox("Topic",["Influencer Data Query","Dashboard Access","Agency Partnership",
                "Custom Lead List","Feedback","Technical Issue","Other"])
            m = st.text_area("Message", placeholder="Tell us your query…", height=120)
            sb = st.form_submit_button("📤  Send Message", use_container_width=True)
            if sb:
                if n and e and m:
                    log_event("CONTACT FORM", f"From: {n} <{e}> · Topic: {t}")
                    st.success(f"✅ Thank you {n}! We'll reply to {e} within 2 business days.")
                else:
                    st.warning("Please fill in Name, Email, and Message.")

    with c2:
        sec("Contact Details")
        for em, lbl, val in [
            ("📧","Email","hello@instascribe.ai"),("🌐","Website","www.instascribe.ai"),
            ("📍","Location","Bengaluru, India"),("📞","Phone","+91 80 4567 8900"),
            ("🕐","Hours","Mon–Fri · 09:00–18:00 IST"),
        ]:
            st.markdown(f'<div class="ctr"><span style="font-size:20px">{em}</span><div><div class="ctr-lbl">{lbl}</div><div class="ctr-val">{val}</div></div></div>', unsafe_allow_html=True)

        sec("Connect")
        for em, platform, handle, col in [
            ("💼","LinkedIn","INSTAscribe Analytics","#0077B5"),
            ("🐦","Twitter","@INSTAscribeAI","#1DA1F2"),
            ("💻","GitHub","github.com/instascribe","#99F6E4"),
        ]:
            st.markdown(f"""
            <div style='background:rgba(255,255,255,.022);border:1px solid rgba(255,255,255,.055);
                border-radius:10px;padding:10px 16px;margin-bottom:8px;
                display:flex;gap:12px;align-items:center'>
              <span style='font-size:18px'>{em}</span>
              <span style='color:#374151;font-size:11px;width:68px'>{platform}</span>
              <span style='color:{col};font-size:13px;font-weight:700'>{handle}</span>
            </div>""", unsafe_allow_html=True)