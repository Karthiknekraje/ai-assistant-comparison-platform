import os
import sys
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

# Enable imports from parent directory
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.metrics import get_all_metrics, get_comparison_summary
from utils.logger import get_logger

logger = get_logger("analytics_page")

st.set_page_config(
    page_title="Performance Analytics - AI Comparison Platform",
    page_icon="📈",
    layout="wide"
)

st.title("📈 Observability & Performance Analytics")
st.markdown("Monitor API request volume, sub-second latency profiles, resource allocation, and operational costs in real-time.")

# Fetch metrics
metrics_df = get_all_metrics()
summary_df = get_comparison_summary()

if metrics_df.empty:
    st.info("💡 No production traffic logged yet. Interact with the chat assistants on the main page to populate live usage analytics.")
    
    # Render Mock/Baseline data for visual reference so it looks premium immediately
    st.markdown("### 📊 Baseline Platform Estimates (Pre-load Preview)")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric(label="Nominal Qwen Latency", value="0.45s", delta="-75% compared to Grok")
    with col2:
        st.metric(label="Nominal Grok Latency", value="1.82s", delta="+300% compared to Qwen")
    with col3:
        st.metric(label="Cost Savings Ratio (OSS vs. Frontier)", value="96.5%", delta="OSS Host Advantage")
        
    st.markdown("---")
else:
    # 1. High-Level Metrics Row
    total_reqs = len(metrics_df)
    success_rate = (metrics_df["is_success"].sum() / total_reqs) * 100 if total_reqs > 0 else 100
    avg_latency = metrics_df["latency_seconds"].mean()
    total_cost = metrics_df["cost_usd"].sum()

    col_stat1, col_stat2, col_stat3, col_stat4 = st.columns(4)
    with col_stat1:
        st.metric("Total API Requests", f"{total_reqs}", help="Accumulated chat requests since launch")
    with col_stat2:
        st.metric("Success Rate", f"{success_rate:.1f}%", help="Percentage of requests with successful generation", delta=f"{100 - success_rate:.1f}% error rate", delta_color="inverse")
    with col_stat3:
        st.metric("Average Response Latency", f"{avg_latency:.2f}s", help="Average round-trip response latency across all models")
    with col_stat4:
        st.metric("Total Operational Cost", f"${total_cost:.5f}", help="Accumulated cost in USD based on estimated token usage")

    st.markdown("---")

    # 2. Cost Analysis Section
    st.subheader("💰 Cost Tracking & Comparison")
    
    col_table, col_cost_chart = st.columns([1, 1])
    
    with col_table:
        st.markdown("##### Assistant Financial Metrics")
        
        # Build comparison summary table
        rows = []
        # Qwen stats
        qwen_traffic = metrics_df[metrics_df["assistant_id"].str.contains("qwen", case=False)]
        if not qwen_traffic.empty:
            q_avg_lat = qwen_traffic["latency_seconds"].mean()
            q_sum_cost = qwen_traffic["cost_usd"].sum()
            q_req_count = len(qwen_traffic)
            q_cost_per_k = (q_sum_cost / q_req_count * 1000) if q_req_count > 0 else 0.0
            rows.append({
                "Assistant": "Qwen2.5-0.5B (OSS)",
                "Total Requests": q_req_count,
                "Avg Latency (s)": f"{q_avg_lat:.3f}s",
                "Cost per 1k requests": f"${q_cost_per_k:.6f}",
                "Accumulated Cost": f"${q_sum_cost:.5f}"
            })
        else:
            rows.append({
                "Assistant": "Qwen2.5-0.5B (OSS)",
                "Total Requests": 0,
                "Avg Latency (s)": "N/A",
                "Cost per 1k requests": "$0.000070",
                "Accumulated Cost": "$0.00000"
            })
            
        # Grok stats
        grok_traffic = metrics_df[metrics_df["assistant_id"].str.contains("grok", case=False)]
        if not grok_traffic.empty:
            g_avg_lat = grok_traffic["latency_seconds"].mean()
            g_sum_cost = grok_traffic["cost_usd"].sum()
            g_req_count = len(grok_traffic)
            g_cost_per_k = (g_sum_cost / g_req_count * 1000) if g_req_count > 0 else 0.0
            rows.append({
                "Assistant": "Grok-2 (Frontier)",
                "Total Requests": g_req_count,
                "Avg Latency (s)": f"{g_avg_lat:.3f}s",
                "Cost per 1k requests": f"${g_cost_per_k:.6f}",
                "Accumulated Cost": f"${g_sum_cost:.5f}"
            })
        else:
            rows.append({
                "Assistant": "Grok-2 (Frontier)",
                "Total Requests": 0,
                "Avg Latency (s)": "N/A",
                "Cost per 1k requests": "$1.800000",
                "Accumulated Cost": "$0.00000"
            })
            
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        st.caption("ℹ️ Note: Qwen pricing is based on a serverless HF endpoint. Grok pricing is based on xAI Grok-2 developer rates.")

    with col_cost_chart:
        # Pie chart showing total cost distribution
        if total_cost > 0:
            fig_cost = px.pie(
                metrics_df,
                names="assistant_id",
                values="cost_usd",
                title="Accumulated Cost Distribution (USD)",
                color="assistant_id",
                color_discrete_map={"qwen": "#3B82F6", "grok": "#6366F1", "Qwen (OSS)": "#3B82F6", "Grok (Frontier)": "#6366F1"}
            )
            fig_cost.update_layout(paper_bgcolor='rgba(0,0,0,0)', font_color='#94A3B8')
            st.plotly_chart(fig_cost, use_container_width=True)
        else:
            st.info("Accumulated cost is $0.00 (all requests free or too short to register).")

    st.markdown("---")

    # 3. Latency Distribution Analysis
    st.subheader("⏱️ Latency & Response Profiles")
    
    col_lat_dist, col_lat_time = st.columns(2)
    
    with col_lat_dist:
        # Box plot showing latency ranges per assistant
        fig_box = px.box(
            metrics_df,
            x="assistant_id",
            y="latency_seconds",
            points="all",
            title="Latency Spread (Seconds)",
            labels={'assistant_id': 'Assistant', 'latency_seconds': 'Latency (s)'},
            color="assistant_id",
            color_discrete_map={"qwen": "#3B82F6", "grok": "#6366F1", "Qwen (OSS)": "#3B82F6", "Grok (Frontier)": "#6366F1"}
        )
        fig_box.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#94A3B8',
            showlegend=False
        )
        st.plotly_chart(fig_box, use_container_width=True)
        
    with col_lat_time:
        # Line chart showing latency trend over time
        metrics_df["timestamp"] = pd.to_datetime(metrics_df["timestamp"])
        metrics_sorted = metrics_df.sort_values(by="timestamp")
        fig_line = px.line(
            metrics_sorted,
            x="timestamp",
            y="latency_seconds",
            color="assistant_id",
            title="Response Latency Over Time",
            labels={'timestamp': 'Request Time', 'latency_seconds': 'Latency (s)', 'assistant_id': 'Assistant'},
            color_discrete_map={"qwen": "#3B82F6", "grok": "#6366F1", "Qwen (OSS)": "#3B82F6", "Grok (Frontier)": "#6366F1"}
        )
        fig_line.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#94A3B8'
        )
        st.plotly_chart(fig_line, use_container_width=True)

    st.markdown("---")

    # 4. Token Metrics & Memory Footprint
    st.subheader("🖥️ Token Counts & App Memory footprint")
    
    col_tokens, col_memory = st.columns(2)
    
    with col_tokens:
        # Grouped bar chart comparing tokens per request
        fig_tokens = px.histogram(
            metrics_df,
            x="total_tokens",
            color="assistant_id",
            marginal="box", # Draw a box plot on top
            title="Token Generation Volume Distribution",
            labels={'total_tokens': 'Tokens Count', 'assistant_id': 'Assistant'},
            color_discrete_map={"qwen": "#3B82F6", "grok": "#6366F1", "Qwen (OSS)": "#3B82F6", "Grok (Frontier)": "#6366F1"}
        )
        fig_tokens.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#94A3B8'
        )
        st.plotly_chart(fig_tokens, use_container_width=True)
        
    with col_memory:
        # Line chart showing process memory usage over time
        fig_mem = px.line(
            metrics_sorted,
            x="timestamp",
            y="memory_usage_mb",
            title="Application RAM Allocation Footprint (MB)",
            labels={'timestamp': 'Time', 'memory_usage_mb': 'Memory usage (MB)'},
            color_discrete_sequence=["#10B981"]
        )
        fig_mem.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#94A3B8'
        )
        st.plotly_chart(fig_mem, use_container_width=True)
