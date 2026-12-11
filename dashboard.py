"""
AI Infrastructure Monitoring - Streamlit Dashboard
Real-time visualization of server metrics and anomalies.

Run: streamlit run dashboard.py
"""
import os
import time
from datetime import datetime, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st


# Configuration
API_BASE = os.getenv("API_BASE", "http://localhost:8000")


st.set_page_config(
    page_title="AI Infrastructure Monitoring",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(ttl=5)
def fetch_health():
    try:
        resp = requests.get(f"{API_BASE}/health", timeout=3)
        return resp.json() if resp.status_code == 200 else None
    except Exception:
        return None


@st.cache_data(ttl=5)
def fetch_servers():
    try:
        resp = requests.get(f"{API_BASE}/servers", timeout=3)
        return resp.json().get("servers", []) if resp.status_code == 200 else []
    except Exception:
        return []


@st.cache_data(ttl=5)
def fetch_metrics(server_id: str | None = None, limit: int = 100):
    try:
        params = {"limit": limit}
        if server_id:
            params["server_id"] = server_id
        resp = requests.get(f"{API_BASE}/metrics", params=params, timeout=3)
        return resp.json().get("metrics", []) if resp.status_code == 200 else []
    except Exception:
        return []


@st.cache_data(ttl=5)
def fetch_anomalies(server_id: str | None = None, limit: int = 100):
    try:
        params = {"limit": limit}
        if server_id:
            params["server_id"] = server_id
        resp = requests.get(f"{API_BASE}/anomalies", params=params, timeout=3)
        return resp.json().get("anomalies", []) if resp.status_code == 200 else []
    except Exception:
        return []


def metric_to_df(metrics: list) -> pd.DataFrame:
    if not metrics:
        return pd.DataFrame()
    df = pd.DataFrame(metrics)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df.sort_values("timestamp")


def plot_cpu_timeline(df: pd.DataFrame, anomalies_df: pd.DataFrame):
    fig = go.Figure()

    # CPU line
    fig.add_trace(go.Scatter(
        x=df["timestamp"], y=df["cpu_percent"],
        mode="lines", name="CPU %",
        line=dict(color="#1f77b4", width=2),
        hovertemplate="%{x}<br>CPU: %{y:.1f}%<extra></extra>",
    ))

    # Anomaly markers
    if not anomalies_df.empty:
        fig.add_trace(go.Scatter(
            x=anomalies_df["timestamp"], y=anomalies_df["cpu_percent"],
            mode="markers", name="Anomaly",
            marker=dict(color="red", size=10, symbol="x"),
            hovertemplate="%{x}<br>ANOMALY CPU: %{y:.1f}%<extra></extra>",
        ))

    fig.update_layout(
        title="CPU Usage Over Time",
        xaxis_title="Time", yaxis_title="CPU %",
        hovermode="x unified",
        template="plotly_white",
        height=400,
        margin=dict(l=40, r=20, t=40, b=40),
    )
    return fig


def plot_ram_timeline(df: pd.DataFrame):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["timestamp"], y=df["ram_percent"],
        mode="lines", name="RAM %",
        line=dict(color="#2ca02c", width=2),
        hovertemplate="%{x}<br>RAM: %{y:.1f}%<extra></extra>",
    ))
    fig.update_layout(
        title="RAM Usage Over Time",
        xaxis_title="Time", yaxis_title="RAM %",
        template="plotly_white",
        height=300,
        margin=dict(l=40, r=20, t=40, b=40),
    )
    return fig


def plot_response_time(df: pd.DataFrame):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df["timestamp"], y=df["response_time_ms"],
        mode="lines", name="Response Time",
        line=dict(color="#ff7f0e", width=2),
        hovertemplate="%{x}<br>Response: %{y:.1f}ms<extra></extra>",
    ))
    fig.update_layout(
        title="Response Time Over Time",
        xaxis_title="Time", yaxis_title="ms",
        template="plotly_white",
        height=300,
        margin=dict(l=40, r=20, t=40, b=40),
    )
    return fig


def plot_anomaly_distribution(anomalies: list):
    if not anomalies:
        return None
    df = pd.DataFrame(anomalies)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    fig = px.histogram(
        df, x="server_id", color="server_id",
        title="Anomaly Count by Server",
        template="plotly_white",
        height=300,
    )
    return fig


# Sidebar
with st.sidebar:
    st.title("📊 AI Infra Monitor")
    st.caption("Real-time server metrics & anomaly detection")

    # Health check
    health = fetch_health()
    if health:
        status_color = "🟢" if health["status"] == "healthy" else "🔴"
        st.metric("API Status", f"{status_color} {health['status'].title()}")
        st.metric("MongoDB", health["mongodb"].title())
        st.metric("Tracked Servers", health["tracked_servers"])
    else:
        st.error("❌ API Unreachable")

    st.divider()

    # Server selector
    servers = fetch_servers()
    server_options = ["All Servers"] + [s["server_id"] for s in servers]
    selected_server = st.selectbox("Select Server", server_options)

    st.divider()

    # Auto-refresh
    auto_refresh = st.checkbox("Auto-refresh (5s)", value=True)
    if st.button("🔄 Refresh Now"):
        st.cache_data.clear()

    st.caption(f"API: {API_BASE}")


# Main content
server_id = None if selected_server == "All Servers" else selected_server

# Fetch data
metrics = fetch_metrics(server_id, limit=200)
anomalies = fetch_anomalies(server_id, limit=200)

if not metrics:
    st.warning("No metrics data yet. Send some data to /ingest endpoint.")
    st.code(f"""
# Example: Send test metrics
curl -X POST {API_BASE}/ingest -H "Content-Type: application/json" \\
  -d '{{\"server_id\":\"srv-1\",\"cpu_percent\":85,\"ram_percent\":70}}'
""")
    st.stop()

df = metric_to_df(metrics)
anomalies_df = metric_to_df(anomalies)

# Header metrics
col1, col2, col3, col4 = st.columns(4)
latest = df.iloc[-1] if not df.empty else None

with col1:
    st.metric("Current CPU", f"{latest['cpu_percent']:.1f}%" if latest is not None else "N/A")
with col2:
    st.metric("Current RAM", f"{latest['ram_percent']:.1f}%" if latest is not None else "N/A")
with col3:
    st.metric("Response Time", f"{latest['response_time_ms']:.1f}ms" if latest is not None else "N/A")
with col4:
    st.metric("Total Anomalies", len(anomalies))

st.divider()

# Charts
tab1, tab2, tab3, tab4 = st.tabs(["📈 CPU Timeline", "🧠 RAM", "⚡ Response Time", "🚨 Anomalies"])

with tab1:
    fig = plot_cpu_timeline(df, anomalies_df)
    st.plotly_chart(fig, use_container_width=True)

    # Window stats
    if latest is not None:
        c1, c2, c3 = st.columns(3)
        with c1:
            st.metric("Window Mean (20)", f"{latest['window_mean']:.1f}%")
        with c2:
            st.metric("Window Std Dev", f"{latest['window_std']:.1f}%")
        with c3:
            threshold = latest['window_mean'] + 2 * latest['window_std']
            st.metric("Anomaly Threshold", f"{threshold:.1f}%")

with tab2:
    fig = plot_ram_timeline(df)
    st.plotly_chart(fig, use_container_width=True)

with tab3:
    fig = plot_response_time(df)
    st.plotly_chart(fig, use_container_width=True)

with tab4:
    if anomalies_df.empty:
        st.info("No anomalies detected yet.")
    else:
        fig = plot_anomaly_distribution(anomalies)
        if fig:
            st.plotly_chart(fig, use_container_width=True)

        # Anomaly table
        st.subheader("Recent Anomalies")
        display_cols = ["timestamp", "server_id", "cpu_percent", "window_mean", "window_std"]
        st.dataframe(
            anomalies_df[display_cols].head(20),
            use_container_width=True,
            hide_index=True,
        )

# Auto-refresh logic
if auto_refresh:
    time.sleep(5)
    st.rerun()