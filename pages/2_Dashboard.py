import os
import sys
import pandas as pd
import numpy as np
import streamlit as st
import plotly.express as px
import base64

def get_logo_base64(path):
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()
import html

try:
    from streamlit_float import float_init
    FLOAT_AVAILABLE = True
except Exception:
    FLOAT_AVAILABLE = False

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO_PATH = os.path.join(BASE_DIR, "assets", "FinSync_logo.png")
logo_base64 = get_logo_base64(LOGO_PATH)
st.markdown(
    f"""
    <style>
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
    </style>
    """,
    unsafe_allow_html=True
)
DATA_DIR = os.path.join(BASE_DIR, "data")
OUTPUT_DIR = os.path.join(BASE_DIR, "outputs")

sys.path.append(BASE_DIR)

from models.rule_detector import apply_rules
from models.ml_detector import train_isolation_forest, get_anomaly_scores
from models.risk_scoring import add_risk_and_leakage
from utils.llm_advisor import generate_recommendations
from utils.chatbot import query_finops_chatbot


DEMO_RESULTS_PATH = os.path.join(DATA_DIR, "final_results.csv")
EVAL_PATH = os.path.join(OUTPUT_DIR, "evaluation_report.txt")

WASTEFUL_LABELS = ["Zombie", "Idle", "Oversized", "DevBox"]

REQUIRED_UPLOAD_COLUMNS = [
    "timestamp",
    "instance_id",
    "instance_type",
    "region",
    "cpu_utilization",
    "memory_utilization",
    "network_in",
    "network_out",
    "monthly_cost",
]


st.set_page_config(
    page_title="Cloud Cost Leak Detector",
    page_icon="☁️",
    layout="wide",
    initial_sidebar_state="expanded"
)

if FLOAT_AVAILABLE:
    float_init()

# =========================================================
# PROFESSIONAL UI THEME
# =========================================================

px.defaults.template = "plotly_white"

st.markdown(
    """
    <style>
    :root {
        --card-bg:#ffffff;
        --primary:#0f172a;
        --muted:#64748b;
        --border:#e2e8f0;
        --accent:#2563eb;
        --shadow:0 12px 30px rgba(15,23,42,0.08);
    }

    .stApp {
        background:linear-gradient(180deg,#f8fafc 0%,#eef2f7 100%);
    }

    section[data-testid="stSidebar"] {
        background:#0f172a;
        border-right:1px solid rgba(255,255,255,0.08);
    }

    section[data-testid="stSidebar"] * {
        color:#e5e7eb !important;
    }

    section[data-testid="stSidebar"] label {
        color:#f8fafc !important;
        font-weight:600;
    }
    

    section[data-testid="stSidebar"] div[data-testid="stFileUploader"] {
        background:white;
        border-radius:14px;
        padding:10px;
    }

    section[data-testid="stSidebar"] div[data-testid="stFileUploader"] section {
        padding:12px;
        min-height:80px;
    }

    section[data-testid="stSidebar"] div[data-testid="stFileUploader"] * {
        color:#0f172a !important;
    }

    section[data-testid="stSidebar"] small {
        color:#475569 !important;
        font-size:12px !important;
    }
        
    .main .block-container {
        padding-top:1.6rem;
        padding-left:2rem;
        padding-right:2rem;
        max-width:1500px;
    }

    .dashboard-hero {
        background:linear-gradient(135deg,#0f172a 0%,#1e3a8a 52%,#2563eb 100%);
        padding:30px 34px;
        border-radius:26px;
        color:white;
        box-shadow:var(--shadow);
        margin-bottom:22px;
        border:1px solid rgba(255,255,255,0.18);
    }

    .dashboard-hero h1 {
        margin:0;
        font-size:2.15rem;
        line-height:1.15;
        letter-spacing:-0.04em;
        color:white;
    }

    .dashboard-hero p {
        margin:10px 0 0 0;
        color:#dbeafe;
        font-size:1.02rem;
    }

    .status-pill {
        display:inline-flex;
        align-items:center;
        gap:8px;
        padding:8px 13px;
        border-radius:999px;
        background:rgba(255,255,255,0.14);
        border:1px solid rgba(255,255,255,0.22);
        color:#ffffff;
        font-size:0.82rem;
        font-weight:700;
        letter-spacing:0.02em;
        text-transform:uppercase;
        margin-bottom:14px;
    }

    div[data-testid="stMetric"] {
        background:var(--card-bg);
        border:1px solid var(--border);
        padding:18px 18px;
        border-radius:18px;
        box-shadow:0 8px 24px rgba(15,23,42,0.055);
    }

    div[data-testid="stMetric"] label {
        color:var(--muted) !important;
        font-weight:700;
        font-size:0.82rem !important;
    }

    div[data-testid="stMetric"] [data-testid="stMetricValue"] {
        color:var(--primary);
        font-weight:800;
        letter-spacing:-0.03em;
    }

    div[data-testid="stTabs"] button {
        font-weight:700;
        color:#475569;
    }

    div[data-testid="stTabs"] button[aria-selected="true"] {
        color:#1d4ed8;
        border-bottom-color:#1d4ed8;
    }

    div[data-testid="stDataFrame"] {
        border-radius:18px;
        overflow:hidden;
        border:1px solid var(--border);
        box-shadow:0 8px 24px rgba(15,23,42,0.045);
    }

    div[data-testid="stPlotlyChart"] {
        background:var(--card-bg);
        border:1px solid var(--border);
        border-radius:20px;
        padding:12px;
        box-shadow:0 8px 24px rgba(15,23,42,0.045);
    }

    h2, h3 {
        color:#0f172a;
        letter-spacing:-0.02em;
    }

    .priority-card {
        background:#ffffff;
        border:1px solid #dbeafe;
        border-left:5px solid #2563eb;
        border-radius:18px;
        padding:18px 20px;
        box-shadow:0 8px 24px rgba(15,23,42,0.045);
        margin-bottom:12px;
    }

    .priority-card .label {
        color:#64748b;
        font-size:0.78rem;
        font-weight:800;
        text-transform:uppercase;
        letter-spacing:0.04em;
    }

    .priority-card .value {
        color:#0f172a;
        font-size:1.02rem;
        font-weight:800;
        margin-top:3px;
    }

    .stAlert {
        border-radius:16px;
    }

    div[data-testid="stButton"] button {
        background: #2563eb !important;
        color: white !important;
        border-radius: 12px !important;
        border: none !important;
        font-weight: 800 !important;
    }

    div[data-testid="stButton"] button:hover {
        background: #1d4ed8 !important;
        color: white !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="dashboard-hero">
        <div class="status-pill">Cloud FinOps Intelligence</div>
        <h1>AI-Based Cloud Cost Leak Detector</h1>
        <p>Demo dashboard and personalized dashboard for uploaded cloud utilization data.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

with st.sidebar:

    st.markdown("### Dashboard Controls")

    if st.session_state.logged_in:
        mode = st.radio(
            "Select Dashboard Mode",
            ["Demo Dataset", "Upload Your Dataset"]
        )

        if st.button("Logout", use_container_width=True):
            st.session_state.logged_in = False
            st.rerun()

    else:
        st.switch_page("Login.py")
        
    use_llm = st.checkbox(
        "Generate LLM Recommendations",
        value=False,
        help="Turn this on only if LM Studio is running."
    )


PLOT_CONFIG = {
    "displayModeBar": False,
    "responsive": True,
}

def style_plot(fig, height=480):
    """
    Professional Plotly styling with safe spacing.
    Important: legend is placed below the plotting area so it never overlaps
    chart titles, axis labels, or Plotly toolbar icons.
    """
    fig.update_layout(
        height=height,
        margin=dict(l=28, r=28, t=90, b=135),
        title=dict(
            font=dict(size=18, color="#0f172a"),
            x=0.02,
            xanchor="left",
            y=0.96,
            yanchor="top",
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#334155", size=12),
        hoverlabel=dict(
            bgcolor="#ffffff",
            font_size=12,
            font_color="#0f172a",
            bordercolor="#e2e8f0",
        ),
        legend=dict(
            orientation="h",
            yanchor="top",
            y=-0.22,
            xanchor="center",
            x=0.5,
            title_text="",
            bgcolor="rgba(255,255,255,0)",
            font=dict(size=12),
            itemwidth=70,
        ),
        uniformtext_minsize=10,
        uniformtext_mode="hide",
    )

    fig.update_xaxes(
        showgrid=False,
        linecolor="#e2e8f0",
        tickfont=dict(size=11),
        title_standoff=18,
        automargin=True,
    )
    fig.update_yaxes(
        gridcolor="#e2e8f0",
        linecolor="#e2e8f0",
        tickfont=dict(size=11),
        title_standoff=18,
        automargin=True,
    )

    return fig


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = df.columns.str.strip()

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df["hour_of_day"] = df["timestamp"].dt.hour
    df["day_of_week"] = df["timestamp"].dt.dayofweek

    df["is_work_hour"] = (
        (df["hour_of_day"] >= 9)
        & (df["hour_of_day"] <= 18)
        & (df["day_of_week"] < 5)
    ).astype(int)

    df["is_idle_hour"] = (df["cpu_utilization"] < 5).astype(int)

    features = []

    for instance_id, grp in df.groupby("instance_id"):
        cpu = grp["cpu_utilization"]
        mem = grp["memory_utilization"]
        net = grp["network_in"] + grp["network_out"]

        work = grp[grp["is_work_hour"] == 1]["cpu_utilization"]
        off = grp[grp["is_work_hour"] == 0]["cpu_utilization"]

        row = {
            "instance_id": instance_id,
            "instance_type": grp["instance_type"].iloc[0],
            "region": grp["region"].iloc[0],
            "monthly_cost": grp["monthly_cost"].iloc[0],

            "cpu_mean": round(cpu.mean(), 3),
            "cpu_median": round(cpu.median(), 3),
            "cpu_max": round(cpu.max(), 3),
            "cpu_min": round(cpu.min(), 3),
            "cpu_std": round(cpu.std(), 3),
            "cpu_p95": round(np.percentile(cpu, 95), 3),
            "cpu_p5": round(np.percentile(cpu, 5), 3),

            "memory_mean": round(mem.mean(), 3),
            "memory_max": round(mem.max(), 3),

            "network_mean": round(net.mean(), 4),
            "network_max": round(net.max(), 4),
            "network_in_mean": round(grp["network_in"].mean(), 4),
            "network_out_mean": round(grp["network_out"].mean(), 4),

            "idle_hour_pct": round(grp["is_idle_hour"].mean() * 100, 2),

            "work_cpu_mean": round(work.mean(), 3) if len(work) > 0 else 0,
            "off_cpu_mean": round(off.mean(), 3) if len(off) > 0 else 0,
            "work_off_ratio": round(
                work.mean() / (off.mean() + 0.001), 3
            ) if len(work) > 0 and len(off) > 0 else 1.0,

            "burst_ratio": round(cpu.max() / (cpu.mean() + 0.001), 3),
        }

        if "ground_truth_label" in grp.columns:
            row["ground_truth_label"] = grp["ground_truth_label"].iloc[0]

        features.append(row)

    return pd.DataFrame(features)


def validate_uploaded_data(df_raw: pd.DataFrame) -> pd.DataFrame:
    df_raw = df_raw.copy()
    df_raw.columns = df_raw.columns.str.strip()

    missing = [col for col in REQUIRED_UPLOAD_COLUMNS if col not in df_raw.columns]

    if missing:
        st.error(f"Uploaded CSV is missing required columns: {missing}")
        st.write("Columns found in uploaded file:")
        st.write(df_raw.columns.tolist())
        st.stop()

    df_raw["timestamp"] = pd.to_datetime(df_raw["timestamp"], errors="coerce")

    numeric_cols = [
        "cpu_utilization",
        "memory_utilization",
        "network_in",
        "network_out",
        "monthly_cost",
    ]

    for col in numeric_cols:
        df_raw[col] = pd.to_numeric(df_raw[col], errors="coerce")

    if df_raw["timestamp"].isna().any():
        st.error("Some timestamp values are invalid.")
        st.stop()

    if df_raw[numeric_cols].isna().any().any():
        st.error("Some numeric values are invalid.")
        st.stop()

    return df_raw


def run_dynamic_pipeline(df_raw: pd.DataFrame, use_llm_flag: bool) -> pd.DataFrame:
    df_feat = engineer_features(df_raw)

    rule_results = df_feat.apply(
        apply_rules,
        axis=1,
        result_type="expand"
    )

    df_rule = pd.concat([df_feat, rule_results], axis=1)

    model, scaler = train_isolation_forest(df_rule)
    df_ml = get_anomaly_scores(df_rule, model, scaler)

    df_final = add_risk_and_leakage(df_ml)

    df_final = generate_recommendations(
        df_final,
        use_llm=use_llm_flag
    )

    return df_final


def load_dashboard_data():
    if mode == "Demo Dataset":
        if not os.path.exists(DEMO_RESULTS_PATH):
            st.error("Demo final_results.csv not found. Run your pipeline first.")
            st.stop()

        df_demo = pd.read_csv(DEMO_RESULTS_PATH)
        df_demo.columns = df_demo.columns.str.strip()

        if "llm_recommendation" not in df_demo.columns:
            df_demo["llm_recommendation"] = "AI recommendation not generated."

        return df_demo, "demo"

    uploaded_file = st.sidebar.file_uploader(
        "Upload Cloud Utilization CSV",
        type=["csv"]
    )

    if uploaded_file is None:
        st.info("Upload a CSV file to generate your personalized dashboard.")
        st.markdown("Required columns:")
        st.code(",".join(REQUIRED_UPLOAD_COLUMNS))
        st.stop()

    df_raw = pd.read_csv(uploaded_file)
    df_raw = validate_uploaded_data(df_raw)

    with st.spinner("Running feature engineering, rule detection, ML anomaly scoring, risk scoring, and recommendations..."):
        df_dynamic = run_dynamic_pipeline(df_raw, use_llm)

    return df_dynamic, "upload"


df, data_mode = load_dashboard_data()

with st.sidebar:
    st.markdown("---")

    st.markdown(
        """
        <div style="
            color:#cbd5e1;
            font-size:12px;
            line-height:1.6;
            text-align:left;
        ">
            © 2026 Aishika Mitra<br>
            All Rights Reserved.<br>
        </div>
        """,
        unsafe_allow_html=True
    )

required_final_cols = [
    "instance_id",
    "instance_type",
    "region",
    "predicted_label",
    "monthly_cost",
    "estimated_monthly_leakage",
    "risk_score",
    "risk_tier",
    "recommended_action",
]

missing_final = [col for col in required_final_cols if col not in df.columns]

if missing_final:
    st.error(f"Missing processed columns: {missing_final}")
    st.stop()


numeric_cols = [
    "monthly_cost",
    "estimated_monthly_leakage",
    "risk_score",
    "cpu_mean",
    "cpu_median",
    "cpu_max",
    "cpu_p95",
    "memory_mean",
    "memory_max",
    "network_mean",
    "network_max",
    "idle_hour_pct",
    "work_cpu_mean",
    "off_cpu_mean",
    "work_off_ratio",
    "burst_ratio",
    "ml_score_norm",
    "ml_anomaly_flag",
    "leakage_pct",
    "confidence",
]

for col in numeric_cols:
    if col in df.columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")


has_ground_truth = "ground_truth_label" in df.columns

if data_mode == "demo":
    st.info("Demo Dataset Mode: Showing the synthetic demo results.")
else:
    st.info("Upload Dataset Mode: Showing personalized results from uploaded data.")


total_vms = len(df)
total_cost = df["monthly_cost"].sum()
total_leakage = df["estimated_monthly_leakage"].sum()
wasteful_vms = df[df["predicted_label"].isin(WASTEFUL_LABELS)].shape[0]
healthy_vms = total_vms - wasteful_vms
avg_risk = df["risk_score"].mean()
leakage_rate = (total_leakage / total_cost * 100) if total_cost > 0 else 0
quarterly_savings = total_leakage * 3
annual_savings = total_leakage * 12

highest_risk_vm = df.sort_values("risk_score", ascending=False).iloc[0]
highest_leakage_vm = df.sort_values("estimated_monthly_leakage", ascending=False).iloc[0]
most_expensive_vm = df.sort_values("monthly_cost", ascending=False).iloc[0]


st.divider()

c1, c2, c3 = st.columns(3)

c1.metric("Total VMs", total_vms)
c2.metric("Monthly Spend", f"${total_cost:,.2f}")
c3.metric("Monthly Leakage", f"${total_leakage:,.2f}")

st.markdown("<br>", unsafe_allow_html=True)

c4, c5, c6 = st.columns(3)

c4.metric("Leakage Rate", f"{leakage_rate:.1f}%")
c5.metric("Annual Savings", f"${annual_savings:,.2f}")
c6.metric("Average Risk", f"{avg_risk:.1f}/100")

st.divider()


tab_names = [
    "Executive Summary",
    "Financial Impact",
    "Waste Classification",
    "Risk Analysis",
    "Resource Analysis",
    "Detection Pipeline",
    "Recommendations",
]

if has_ground_truth and data_mode == "demo":
    tab_names.append("Model Performance")

tab_names.append("Raw Data")

tabs = st.tabs(tab_names)


with tabs[0]:
    st.subheader("Executive Summary")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("### Cloud Spend Overview")
        st.metric("Total Monthly Cost", f"${total_cost:,.2f}")
        st.metric("Estimated Monthly Leakage", f"${total_leakage:,.2f}")
        st.metric("Quarterly Savings", f"${quarterly_savings:,.2f}")
        st.metric("Annual Savings", f"${annual_savings:,.2f}")

    with col2:
        st.markdown("### Resource Health")
        st.metric("Total VMs Analyzed", total_vms)
        st.metric("Wasteful VMs", wasteful_vms)
        st.metric("Healthy / Non-Wasteful VMs", healthy_vms)
        st.metric("Wasteful VM %", f"{(wasteful_vms / total_vms * 100):.1f}%")

    with col3:
        st.markdown("### Highest Priority Items")
        st.markdown(
            f"""
            <div class="priority-card">
                <div class="label">Highest Risk VM</div>
                <div class="value">{highest_risk_vm['instance_id']} · {highest_risk_vm['risk_score']}/100</div>
            </div>
            <div class="priority-card">
                <div class="label">Highest Leakage VM</div>
                <div class="value">{highest_leakage_vm['instance_id']} · ${highest_leakage_vm['estimated_monthly_leakage']:.2f}</div>
            </div>
            <div class="priority-card">
                <div class="label">Most Expensive VM</div>
                <div class="value">{most_expensive_vm['instance_id']} · ${most_expensive_vm['monthly_cost']:.2f}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    left, right = st.columns(2)

    with left:
        label_count = df["predicted_label"].value_counts().reset_index()
        label_count.columns = ["Detected Label", "Count"]

        fig = px.pie(
            label_count,
            names="Detected Label",
            values="Count",
            title="Detected VM Categories"
        )
        st.plotly_chart(style_plot(fig), use_container_width=True, config=PLOT_CONFIG)

    with right:
        risk_count = df["risk_tier"].value_counts().reset_index()
        risk_count.columns = ["Risk Tier", "Count"]

        fig = px.bar(
            risk_count,
            x="Risk Tier",
            y="Count",
            text="Count",
            title="Risk Tier Distribution"
        )
        st.plotly_chart(style_plot(fig), use_container_width=True, config=PLOT_CONFIG)

    summary = (
        df.groupby("predicted_label")
        .agg(
            vm_count=("instance_id", "count"),
            total_monthly_cost=("monthly_cost", "sum"),
            total_estimated_leakage=("estimated_monthly_leakage", "sum"),
            average_risk=("risk_score", "mean"),
        )
        .reset_index()
        .sort_values("total_estimated_leakage", ascending=False)
    )

    st.subheader("Executive Cost Summary by Detected Label")
    st.dataframe(summary, use_container_width=True)


with tabs[1]:
    st.subheader("Financial Impact Analysis")

    col1, col2, col3 = st.columns(3)
    col1.metric("Monthly Leakage", f"${total_leakage:,.2f}")
    col2.metric("Quarterly Savings", f"${quarterly_savings:,.2f}")
    col3.metric("Annual Savings", f"${annual_savings:,.2f}")

    left, right = st.columns(2)

    with left:
        leakage_by_label = (
            df.groupby("predicted_label")
            .agg(
                total_leakage=("estimated_monthly_leakage", "sum"),
                total_cost=("monthly_cost", "sum"),
                vm_count=("instance_id", "count"),
            )
            .reset_index()
            .sort_values("total_leakage", ascending=False)
        )

        fig = px.bar(
            leakage_by_label,
            x="predicted_label",
            y="total_leakage",
            text="total_leakage",
            title="Leakage by Detected Category"
        )
        st.plotly_chart(style_plot(fig), use_container_width=True, config=PLOT_CONFIG)

    with right:
        top_leakage = df.sort_values(
            "estimated_monthly_leakage",
            ascending=False
        ).head(10)

        fig = px.bar(
            top_leakage,
            x="instance_id",
            y="estimated_monthly_leakage",
            color="predicted_label",
            title="Top 10 Leakage VMs",
            hover_data=[
                "instance_type",
                "region",
                "monthly_cost",
                "risk_score",
                "recommended_action",
            ]
        )
        st.plotly_chart(style_plot(fig), use_container_width=True, config=PLOT_CONFIG)

    financial_cols = [
        "instance_id",
        "instance_type",
        "region",
        "predicted_label",
        "monthly_cost",
        "estimated_monthly_leakage",
        "leakage_pct",
        "risk_score",
        "risk_tier",
        "recommended_action",
    ]

    financial_cols = [col for col in financial_cols if col in df.columns]

    st.subheader("Detailed Financial Breakdown")
    st.dataframe(
        df[financial_cols].sort_values("estimated_monthly_leakage", ascending=False),
        use_container_width=True,
        height=500
    )


with tabs[2]:
    st.subheader("Waste Classification")

    left, right = st.columns(2)

    with left:
        fig = px.histogram(
            df,
            x="predicted_label",
            title="VM Count by Detected Label"
        )
        st.plotly_chart(style_plot(fig), use_container_width=True, config=PLOT_CONFIG)

    with right:
        fig = px.box(
            df,
            x="predicted_label",
            y="risk_score",
            title="Risk Score Distribution by Detected Label"
        )
        st.plotly_chart(style_plot(fig), use_container_width=True, config=PLOT_CONFIG)

    classification_summary = (
        df.groupby("predicted_label")
        .agg(
            vm_count=("instance_id", "count"),
            avg_cpu_mean=("cpu_mean", "mean"),
            avg_idle_hour_pct=("idle_hour_pct", "mean"),
            avg_risk_score=("risk_score", "mean"),
            total_monthly_cost=("monthly_cost", "sum"),
            total_leakage=("estimated_monthly_leakage", "sum"),
        )
        .reset_index()
    )

    st.subheader("Classification Summary")
    st.dataframe(classification_summary, use_container_width=True)


with tabs[3]:
    st.subheader("Risk Analysis")

    left, right = st.columns(2)

    with left:
        fig = px.scatter(
            df,
            x="monthly_cost",
            y="risk_score",
            size="estimated_monthly_leakage",
            color="predicted_label",
            hover_data=[
                "instance_id",
                "instance_type",
                "region",
                "risk_tier",
                "recommended_action",
            ],
            title="Risk Score vs Monthly Cost"
        )
        st.plotly_chart(style_plot(fig), use_container_width=True, config=PLOT_CONFIG)

    with right:
        risk_financial = (
            df.groupby("risk_tier")
            .agg(
                vm_count=("instance_id", "count"),
                total_leakage=("estimated_monthly_leakage", "sum"),
                avg_risk=("risk_score", "mean"),
            )
            .reset_index()
            .sort_values("avg_risk", ascending=False)
        )

        fig = px.bar(
            risk_financial,
            x="risk_tier",
            y="total_leakage",
            text="total_leakage",
            title="Leakage by Risk Tier"
        )
        st.plotly_chart(style_plot(fig), use_container_width=True, config=PLOT_CONFIG)

    top_risk_cols = [
        "instance_id",
        "instance_type",
        "region",
        "predicted_label",
        "risk_score",
        "risk_tier",
        "monthly_cost",
        "estimated_monthly_leakage",
        "recommended_action",
        "rule_fired",
    ]

    top_risk_cols = [col for col in top_risk_cols if col in df.columns]

    st.subheader("Top Risk VMs")
    st.dataframe(
        df[top_risk_cols].sort_values("risk_score", ascending=False).head(15),
        use_container_width=True
    )

    if "confidence" in df.columns:
        fig = px.histogram(
            df,
            x="confidence",
            nbins=20,
            title="Rule Confidence Distribution"
        )
        st.plotly_chart(style_plot(fig), use_container_width=True, config=PLOT_CONFIG)


with tabs[4]:
    st.subheader("Resource Analysis")

    region_summary = (
        df.groupby("region")
        .agg(
            vm_count=("instance_id", "count"),
            total_monthly_cost=("monthly_cost", "sum"),
            total_leakage=("estimated_monthly_leakage", "sum"),
            avg_risk=("risk_score", "mean"),
        )
        .reset_index()
        .sort_values("total_leakage", ascending=False)
    )

    instance_summary = (
        df.groupby("instance_type")
        .agg(
            vm_count=("instance_id", "count"),
            total_monthly_cost=("monthly_cost", "sum"),
            total_leakage=("estimated_monthly_leakage", "sum"),
            avg_risk=("risk_score", "mean"),
        )
        .reset_index()
        .sort_values("total_leakage", ascending=False)
    )

    left, right = st.columns(2)

    with left:
        fig = px.bar(
            region_summary,
            x="region",
            y="total_leakage",
            text="total_leakage",
            title="Leakage by Region"
        )
        st.plotly_chart(style_plot(fig), use_container_width=True, config=PLOT_CONFIG)

    with right:
        fig = px.bar(
            instance_summary,
            x="instance_type",
            y="total_leakage",
            text="total_leakage",
            title="Leakage by Instance Type"
        )
        st.plotly_chart(style_plot(fig), use_container_width=True, config=PLOT_CONFIG)

    st.subheader("Region Summary")
    st.dataframe(region_summary, use_container_width=True)

    st.subheader("Instance Type Summary")
    st.dataframe(instance_summary, use_container_width=True)


with tabs[5]:
    st.subheader("Detection Pipeline Explainability")

    selected_vm = st.selectbox(
        "Select a VM for pipeline explanation",
        df["instance_id"].tolist(),
        key="pipeline_vm"
    )

    vm = df[df["instance_id"] == selected_vm].iloc[0]

    pipeline_rows = [
        {
            "Stage": "Input VM",
            "Output": vm["instance_id"],
            "Explanation": "The selected VM is analyzed using engineered features."
        },
        {
            "Stage": "Rule-Based Detector",
            "Output": vm["predicted_label"],
            "Explanation": vm["rule_fired"] if "rule_fired" in df.columns else "Rule explanation not available."
        },
    ]

    if "ml_anomaly_flag" in df.columns:
        pipeline_rows.append(
            {
                "Stage": "Isolation Forest Flag",
                "Output": int(vm["ml_anomaly_flag"]),
                "Explanation": "1 means anomalous, 0 means normal."
            }
        )

    if "ml_score_norm" in df.columns:
        pipeline_rows.append(
            {
                "Stage": "Isolation Forest Score",
                "Output": round(float(vm["ml_score_norm"]), 2),
                "Explanation": "Higher score means more anomalous."
            }
        )

    pipeline_rows.extend(
        [
            {
                "Stage": "Risk Scoring",
                "Output": f"{vm['risk_score']}/100",
                "Explanation": f"Final risk tier: {vm['risk_tier']}"
            },
            {
                "Stage": "Cost Leakage Estimation",
                "Output": f"${vm['estimated_monthly_leakage']:.2f}",
                "Explanation": "Estimated monthly waste based on detected pattern and VM cost."
            },
            {
                "Stage": "Recommended Action",
                "Output": vm["recommended_action"],
                "Explanation": "Action suggested to reduce cloud cost leakage."
            }
        ]
    )

    st.dataframe(pd.DataFrame(pipeline_rows), use_container_width=True)

    detail_cols = [
        "instance_id",
        "instance_type",
        "region",
        "ground_truth_label",
        "predicted_label",
        "cpu_mean",
        "cpu_median",
        "cpu_max",
        "cpu_p95",
        "memory_mean",
        "memory_max",
        "network_mean",
        "network_max",
        "idle_hour_pct",
        "work_cpu_mean",
        "off_cpu_mean",
        "work_off_ratio",
        "burst_ratio",
        "monthly_cost",
        "ml_anomaly_flag",
        "ml_score_norm",
        "risk_score",
        "risk_tier",
        "estimated_monthly_leakage",
        "leakage_pct",
        "recommended_action",
        "rule_fired",
        "confidence",
    ]

    details = {col: vm[col] for col in detail_cols if col in df.columns}

    st.subheader("Selected VM Feature Details")
    st.dataframe(
        pd.DataFrame(details.items(), columns=["Metric", "Value"]),
        use_container_width=True
    )


with tabs[6]:
    st.subheader("AI Powered Recommendations")

    selected_vm = st.selectbox(
        "Select a VM",
        df["instance_id"].tolist(),
        key="recommendation_vm"
    )

    vm = df[df["instance_id"] == selected_vm].iloc[0]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Detected Label", vm["predicted_label"])
    col2.metric("Risk Score", f"{vm['risk_score']}/100")
    col3.metric("Monthly Cost", f"${vm['monthly_cost']:.2f}")
    col4.metric("Estimated Leakage", f"${vm['estimated_monthly_leakage']:.2f}")

    left, right = st.columns(2)

    with left:
        st.markdown("### Why This VM Was Flagged")
        st.info(vm["rule_fired"] if "rule_fired" in df.columns else "Rule explanation not available.")

        st.markdown("### Recommended Action")
        st.success(vm["recommended_action"])

        st.markdown("### Estimated Savings")
        st.info(f"Estimated Monthly Leakage: ${vm['estimated_monthly_leakage']:.2f}")

    with right:
        st.markdown("### AI Recommendation")
        st.write(vm["llm_recommendation"])

    recommendation_cols = [
        "instance_id",
        "instance_type",
        "region",
        "predicted_label",
        "risk_score",
        "risk_tier",
        "monthly_cost",
        "estimated_monthly_leakage",
        "recommended_action",
        "llm_recommendation",
    ]

    recommendation_cols = [col for col in recommendation_cols if col in df.columns]

    st.subheader("Recommendation Table")
    st.dataframe(
        df[recommendation_cols].sort_values("risk_score", ascending=False),
        use_container_width=True,
        height=500
    )


raw_tab_index = 7

if has_ground_truth and data_mode == "demo":
    with tabs[7]:
        st.subheader("Model Performance")

        if os.path.exists(EVAL_PATH):
            eval_df = pd.read_csv(EVAL_PATH)

            accuracy_row = eval_df[eval_df["Class"].str.lower() == "accuracy"]
            macro_row = eval_df[eval_df["Class"].str.lower() == "macro avg"]

            accuracy = accuracy_row["precision"].iloc[0] if not accuracy_row.empty else 0
            macro_precision = macro_row["precision"].iloc[0] if not macro_row.empty else 0
            macro_recall = macro_row["recall"].iloc[0] if not macro_row.empty else 0
            macro_f1 = macro_row["f1-score"].iloc[0] if not macro_row.empty else 0

            col1, col2, col3, col4 = st.columns(4)

            col1.metric("Accuracy", f"{accuracy * 100:.1f}%")
            col2.metric("Macro Precision", f"{macro_precision * 100:.1f}%")
            col3.metric("Macro Recall", f"{macro_recall * 100:.1f}%")
            col4.metric("Macro F1 Score", f"{macro_f1 * 100:.1f}%")

            st.markdown("### Evaluation Report")
            st.dataframe(eval_df, use_container_width=True, hide_index=True)

            comparison = (
                df.groupby(["ground_truth_label", "predicted_label"])
                .size()
                .reset_index(name="count")
            )

            fig = px.bar(
                comparison,
                x="ground_truth_label",
                y="count",
                color="predicted_label",
                title="Ground Truth vs Predicted Label Count"
            )

            st.plotly_chart(style_plot(fig), use_container_width=True, config=PLOT_CONFIG)

        else:
            st.warning("evaluation_report.txt not found.")

    raw_tab_index = 8


with tabs[raw_tab_index]:
    st.subheader("Complete VM Inventory")

    selected_label = st.multiselect(
        "Filter by Predicted Label",
        sorted(df["predicted_label"].dropna().unique()),
        default=sorted(df["predicted_label"].dropna().unique())
    )

    selected_region = st.multiselect(
        "Filter by Region",
        sorted(df["region"].dropna().unique()),
        default=sorted(df["region"].dropna().unique())
    )

    selected_risk = st.multiselect(
        "Filter by Risk Tier",
        sorted(df["risk_tier"].dropna().unique()),
        default=sorted(df["risk_tier"].dropna().unique())
    )

    filtered_df = df[
        (df["predicted_label"].isin(selected_label))
        & (df["region"].isin(selected_region))
        & (df["risk_tier"].isin(selected_risk))
    ]

    st.dataframe(
        filtered_df,
        use_container_width=True,
        height=600
    )

    csv = filtered_df.to_csv(index=False).encode("utf-8")

    st.download_button(
        label="Download Filtered Results",
        data=csv,
        file_name="filtered_final_results.csv",
        mime="text/csv"
    )


# =========================================================
# FLOATING CHATBOT AFTER TABS
# =========================================================

import base64

if "finops_chat_history" not in st.session_state:
    st.session_state.finops_chat_history = []

if "chat_open" not in st.session_state:
    st.session_state.chat_open = False

if "chat_thinking" not in st.session_state:
    st.session_state.chat_thinking = False

if "pending_question" not in st.session_state:
    st.session_state.pending_question = None


def get_base64_image(image_path):
    with open(image_path, "rb") as f:
        return base64.b64encode(f.read()).decode()


icon_path = os.path.join(BASE_DIR, "utils", "chatbot_design.png")
icon_base64 = get_base64_image(icon_path)


st.markdown(
    f"""
    <style>
    .finops-chat-btn button {{
        background-color:white !important;
        border-radius:50% !important;
        width:82px !important;
        height:82px !important;
        border:none !important;
        box-shadow:0px 14px 36px rgba(15,23,42,0.24) !important;
        color:transparent !important;
        font-size:0 !important;
    }}

    .finops-chat-btn button::before {{
        content:"";
        display:block;
        width:72px;
        height:72px;
        margin:auto;
        background-image:url("data:image/png;base64,{icon_base64}");
        background-size:contain;
        background-repeat:no-repeat;
        background-position:center;
    }}

    .finops-chat-panel div[data-testid="stVerticalBlockBorderWrapper"] {{
        background:white !important;
        border-radius:22px !important;
        box-shadow:0px 18px 48px rgba(15,23,42,0.22) !important;
        border:1px solid #dbeafe !important;
        max-height:520px !important;
        overflow:hidden !important;
    }}

    .finops-chat-panel {{
        max-width:calc(100vw - 40px) !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


st.markdown('<div class="finops-chat-btn">', unsafe_allow_html=True)
button_container = st.container()

with button_container:
    if st.button("chat", key="floating_chatbot_button"):
        st.session_state.chat_open = not st.session_state.chat_open
        st.rerun()

st.markdown("</div>", unsafe_allow_html=True)

if FLOAT_AVAILABLE:
    from streamlit_float import float_css_helper

    button_container.float(
        float_css_helper(
            bottom="25px",
            right="25px",
            width="90px",
            z_index="999999"
        )
    )


if st.session_state.chat_open:

    st.markdown('<div class="finops-chat-panel">', unsafe_allow_html=True)
    chat_container = st.container(border=True)

    with chat_container:

        col1, col2 = st.columns([8, 1])

        with col1:
            st.subheader("FinOps Assistant")
            st.caption("Ask about cost leakage, savings, VM optimization, or risk scores.")

        with col2:
            if st.button("✕", key="close_chat_btn"):
                st.session_state.chat_open = False
                st.session_state.chat_thinking = False
                st.session_state.pending_question = None
                st.rerun()

        st.markdown("<hr style='margin:8px 0px;'>", unsafe_allow_html=True)

        chat_box = st.container(height=220)

        with chat_box:
            for msg in st.session_state.finops_chat_history:
                role = msg.get("role", "assistant")
                content = str(msg.get("content", ""))

                with st.chat_message(role):
                    st.write(content)

            if st.session_state.chat_thinking:
                with st.chat_message("assistant"):
                    st.write("...")

        if st.session_state.finops_chat_history:
            if st.button("🗑 Clear chat", key="clear_chat_btn"):
                st.session_state.finops_chat_history = []
                st.session_state.chat_thinking = False
                st.session_state.pending_question = None
                st.rerun()

        input_col, send_col = st.columns([5, 1])

        with input_col:
            user_input = st.text_input(
                "question",
                label_visibility="collapsed",
                placeholder="Ask a FinOps question...",
                key="chat_text_input",
                disabled=st.session_state.chat_thinking,
            )

        with send_col:
            send_clicked = st.button(
                "➤",
                key="send_chat_btn",
                disabled=st.session_state.chat_thinking,
            )

        if send_clicked and user_input.strip():
            question = user_input.strip()

            st.session_state.finops_chat_history.append(
                {
                    "role": "user",
                    "content": question
                }
            )

            st.session_state.pending_question = question
            st.session_state.chat_thinking = True
            st.rerun()

        if st.session_state.chat_thinking and st.session_state.pending_question:
            answer = query_finops_chatbot(
                st.session_state.pending_question,
                df,
                st.session_state.finops_chat_history,
            )

            st.session_state.finops_chat_history.append(
                {
                    "role": "assistant",
                    "content": answer
                }
            )

            
            st.session_state.pending_question = None
            st.session_state.chat_thinking = False
            st.rerun()

    st.markdown("</div>", unsafe_allow_html=True)

    if FLOAT_AVAILABLE:
        chat_container.float(
            float_css_helper(
                bottom="85px",
                right="25px",
                width="420px",
                max_width="calc(100vw - 40px)",
                background="white",
                z_index="999999"
            )
        )