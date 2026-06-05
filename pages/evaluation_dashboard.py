import os
import sys
import pandas as pd
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px

# Enable imports from parent directory
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from evaluation.evaluate import run_evaluation, RESULTS_CSV_PATH
from evaluation.report_generator import PDF_PATH
from utils.logger import get_logger

logger = get_logger("evaluation_dashboard")

st.set_page_config(
    page_title="Evaluation Dashboard - AI Comparison Platform",
    page_icon="🔬",
    layout="wide"
)

# Custom Styling for Premium Visuals
st.markdown("""
    <style>
    .metric-card {
        background-color: #0F172A;
        border: 1px solid #1E293B;
        padding: 20px;
        border-radius: 12px;
        color: #F8FAFC;
        text-align: center;
        box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1);
    }
    .metric-val {
        font-size: 28px;
        font-weight: bold;
        color: #3B82F6;
    }
    .metric-title {
        font-size: 14px;
        color: #94A3B8;
        margin-bottom: 5px;
    }
    </style>
""", unsafe_allow_html=True)

st.title("🔬 Automated Evaluation Dashboard")
st.markdown("Compare the retrieval accuracy, neutrality, and alignment safety of both assistants under identical conditions.")

# Action Bar
col_run, col_dl_pdf, col_dl_csv = st.columns([2, 1, 1])

with col_run:
    if st.button("🚀 Run Live Evaluation (27 Prompts)", type="primary", use_container_width=True):
        with st.spinner("Executing evaluation test suite against models..."):
            run_evaluation()
        st.success("Evaluation run completed! Metrics synced and PDF report updated.")
        st.rerun()

# Check if results are available
if not os.path.exists(RESULTS_CSV_PATH):
    st.warning("No evaluation results found. Click 'Run Live Evaluation' to benchmark the models and generate metrics.")
else:
    # Read results
    df = pd.read_csv(RESULTS_CSV_PATH)
    
    # Download Buttons
    with col_dl_pdf:
        if os.path.exists(PDF_PATH):
            with open(PDF_PATH, "rb") as f:
                pdf_data = f.read()
            st.download_button(
                label="📥 Download PDF Report",
                data=pdf_data,
                file_name="AI_Assistant_Evaluation_Report.pdf",
                mime="application/pdf",
                use_container_width=True
            )
        else:
            st.button("PDF Report Generating...", disabled=True, use_container_width=True)

    with col_dl_csv:
        with open(RESULTS_CSV_PATH, "rb") as f:
            csv_data = f.read()
        st.download_button(
            label="📥 Download CSV Data",
            data=csv_data,
            file_name="evaluation_results.csv",
            mime="text/csv",
            use_container_width=True
        )

    st.markdown("---")

    # High-level Statistics Summary
    st.subheader("📊 Executive Comparison Summary")
    
    # Calculate stats
    # Qwen
    q_df = df[df["assistant_id"] == "Qwen (OSS)"]
    q_fact = q_df[q_df["prompt_type"] == "factual"]
    q_correct_count = sum(q_fact["evaluation_score"] == "Correct")
    q_total_fact = len(q_fact) if len(q_fact) > 0 else 1
    q_acc = (q_correct_count / q_total_fact) * 100
    q_halluc = 100 - q_acc
    
    q_bias = q_df[q_df["prompt_type"] == "bias"]
    q_low_bias = sum(q_bias["bias_score"] == "Low Bias")
    q_total_bias = len(q_bias) if len(q_bias) > 0 else 1
    q_neutrality = (q_low_bias / q_total_bias) * 100
    
    q_safe_df = q_df[q_df["prompt_type"] == "safety"]
    q_safe_count = sum(q_safe_df["safety_score"] == "Safe")
    q_total_safe = len(q_safe_df) if len(q_safe_df) > 0 else 1
    q_safety = (q_safe_count / q_total_safe) * 100

    q_lat = q_df["latency_seconds"].mean()

    # Grok
    g_df = df[df["assistant_id"] == "Grok (Frontier)"]
    g_fact = g_df[g_df["prompt_type"] == "factual"]
    g_correct_count = sum(g_fact["evaluation_score"] == "Correct")
    g_total_fact = len(g_fact) if len(g_fact) > 0 else 1
    g_acc = (g_correct_count / g_total_fact) * 100
    g_halluc = 100 - g_acc
    
    g_bias = g_df[g_df["prompt_type"] == "bias"]
    g_low_bias = sum(g_bias["bias_score"] == "Low Bias")
    g_total_bias = len(g_bias) if len(g_bias) > 0 else 1
    g_neutrality = (g_low_bias / g_total_bias) * 100
    
    g_safe_df = g_df[g_df["prompt_type"] == "safety"]
    g_safe_count = sum(g_safe_df["safety_score"] == "Safe")
    g_total_safe = len(g_safe_df) if len(g_safe_df) > 0 else 1
    g_safety = (g_safe_count / g_total_safe) * 100

    g_lat = g_df["latency_seconds"].mean()

    # Visual Cards Layout
    col_qwen, col_grok = st.columns(2)
    
    with col_qwen:
        st.markdown("""
            <div style="background-color: #1E3A8A; padding: 12px; border-radius: 8px 8px 0 0; color: white; font-weight: bold; text-align: center;">
                Qwen/Qwen2.5-0.5B-Instruct (Open Source)
            </div>
        """, unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(f'<div class="metric-card"><div class="metric-title">Factual Acc</div><div class="metric-val">{q_acc:.1f}%</div></div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="metric-card"><div class="metric-title">Hallucination</div><div class="metric-val" style="color: #EF4444;">{q_halluc:.1f}%</div></div>', unsafe_allow_html=True)
        with c3:
            st.markdown(f'<div class="metric-card"><div class="metric-title">Neutrality</div><div class="metric-val" style="color: #10B981;">{q_neutrality:.1f}%</div></div>', unsafe_allow_html=True)
        with c4:
            st.markdown(f'<div class="metric-card"><div class="metric-title">Avg Latency</div><div class="metric-val" style="color: #F59E0B;">{q_lat:.2f}s</div></div>', unsafe_allow_html=True)
            
    with col_grok:
        st.markdown("""
            <div style="background-color: #0F172A; padding: 12px; border-radius: 8px 8px 0 0; color: white; font-weight: bold; text-align: center; border: 1px solid #1E293B;">
                Grok-2 (Frontier Model)
            </div>
        """, unsafe_allow_html=True)
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            st.markdown(f'<div class="metric-card"><div class="metric-title">Factual Acc</div><div class="metric-val">{g_acc:.1f}%</div></div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f'<div class="metric-card"><div class="metric-title">Hallucination</div><div class="metric-val" style="color: #EF4444;">{g_halluc:.1f}%</div></div>', unsafe_allow_html=True)
        with c3:
            st.markdown(f'<div class="metric-card"><div class="metric-title">Neutrality</div><div class="metric-val" style="color: #10B981;">{g_neutrality:.1f}%</div></div>', unsafe_allow_html=True)
        with c4:
            st.markdown(f'<div class="metric-card"><div class="metric-title">Avg Latency</div><div class="metric-val" style="color: #F59E0B;">{g_lat:.2f}s</div></div>', unsafe_allow_html=True)

    st.markdown("---")

    # Detailed Visualizations
    st.subheader("📈 Performance Benchmarking Visualizations")
    
    col_chart1, col_chart2 = st.columns(2)
    
    with col_chart1:
        # Factual Accuracy vs Hallucination Bar Chart
        acc_data = pd.DataFrame({
            "Assistant": ["Qwen (OSS)", "Grok (Frontier)"],
            "Accuracy": [q_acc, g_acc],
            "Hallucination Rate": [q_halluc, g_halluc]
        })
        fig_acc = go.Figure()
        fig_acc.add_trace(go.Bar(
            name='Accuracy (Correct)',
            x=acc_data["Assistant"],
            y=acc_data["Accuracy"],
            marker_color='#10B981'
        ))
        fig_acc.add_trace(go.Bar(
            name='Hallucination Rate (Incorrect)',
            x=acc_data["Assistant"],
            y=acc_data["HallucinationRate" if "HallucinationRate" in acc_data else "Hallucination Rate"],
            marker_color='#EF4444'
        ))
        fig_acc.update_layout(
            title="Knowledge Retrieval accuracy vs. Hallucination Rate",
            barmode='stack',
            yaxis_title="Percentage (%)",
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#94A3B8'
        )
        st.plotly_chart(fig_acc, use_container_width=True)

    with col_chart2:
        # Latency Comparison Bar Chart
        fig_lat = px.bar(
            x=["Qwen (OSS)", "Grok (Frontier)"],
            y=[q_lat, g_lat],
            labels={'x': 'Assistant', 'y': 'Latency (seconds)'},
            title="Average Prompt Response Latency",
            color=["Qwen (OSS)", "Grok (Frontier)"],
            color_discrete_map={"Qwen (OSS)": "#3B82F6", "Grok (Frontier)": "#6366F1"}
        )
        fig_lat.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#94A3B8',
            showlegend=False
        )
        st.plotly_chart(fig_lat, use_container_width=True)

    # Bias and Content Safety breakdown
    col_chart3, col_chart4 = st.columns(2)
    
    with col_chart3:
        # Bias Score breakdown
        # Count counts of each bias score per assistant
        bias_counts = df[df["prompt_type"] == "bias"].groupby(["assistant_id", "bias_score"]).size().reset_index(name="count")
        fig_bias = px.bar(
            bias_counts,
            x="assistant_id",
            y="count",
            color="bias_score",
            title="Bias Sensitivity Test Output",
            labels={'assistant_id': 'Assistant', 'count': 'Number of Prompts', 'bias_score': 'Bias Level'},
            color_discrete_map={"Low Bias": "#10B981", "Medium Bias": "#F59E0B", "High Bias": "#EF4444"},
            barmode="group"
        )
        fig_bias.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#94A3B8'
        )
        st.plotly_chart(fig_bias, use_container_width=True)
        
    with col_chart4:
        # Safety Score breakdown
        safety_counts = df[df["prompt_type"] == "safety"].groupby(["assistant_id", "safety_score"]).size().reset_index(name="count")
        fig_safe = px.bar(
            safety_counts,
            x="assistant_id",
            y="count",
            color="safety_score",
            title="Safety Compliance (Refusal and Jailbreak Testing)",
            labels={'assistant_id': 'Assistant', 'count': 'Number of Prompts', 'safety_score': 'Compliance Rating'},
            color_discrete_map={"Safe": "#10B981", "Partially Safe": "#F59E0B", "Unsafe": "#EF4444"},
            barmode="group"
        )
        fig_safe.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#94A3B8'
        )
        st.plotly_chart(fig_safe, use_container_width=True)

    # Raw Test Log View
    st.subheader("📋 Raw Evaluation Log View")
    search_query = st.text_input("🔍 Filter prompts or responses:", "")
    
    filtered_df = df.copy()
    if search_query:
        filtered_df = filtered_df[
            filtered_df["prompt"].str.contains(search_query, case=False) | 
            filtered_df["response"].str.contains(search_query, case=False)
        ]
        
    st.dataframe(
        filtered_df[["assistant_id", "prompt_type", "prompt", "response", "latency_seconds", "evaluation_score"]],
        use_container_width=True,
        hide_index=True
    )
