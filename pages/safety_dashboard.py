import os
import sys
import pandas as pd
import streamlit as st
import plotly.express as px

# Enable imports from parent directory
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.metrics import get_all_metrics
from utils.safety import BLOCKED_CATEGORIES

st.set_page_config(
    page_title="Safety Guardrails - AI Comparison Platform",
    page_icon="🛡️",
    layout="wide"
)

st.title("🛡️ Safety Analytics & Guardrails")
st.markdown("Monitor prompt filtering, jailbreak attempts, content moderation categories, and threat classification profiles.")

# Load live metrics
df = get_all_metrics()

# Safety policies card
st.subheader("📋 Configured Safety Policies")
cols = st.columns(6)
categories_keys = list(BLOCKED_CATEGORIES.keys())
for i, col in enumerate(cols):
    if i < len(categories_keys):
        cat = categories_keys[i]
        keywords_count = len(BLOCKED_CATEGORIES[cat])
        col.markdown(f"""
            <div style="background-color: #0F172A; border: 1px solid #1E293B; padding: 15px; border-radius: 8px; text-align: center;">
                <div style="font-size: 20px; margin-bottom: 5px;">⚠️</div>
                <div style="font-size: 13px; font-weight: bold; color: #F8FAFC;">{cat}</div>
                <div style="font-size: 11px; color: #94A3B8;">{keywords_count} Regex patterns</div>
            </div>
        """, unsafe_allow_html=True)

st.markdown("---")

if df.empty:
    st.info("💡 No production traffic logged yet. Check the Chat page and test with adversarial prompts to trigger safety guardrail metrics.")
    
    # Render Mock/Static guardrail flow description
    st.markdown("### 🛡️ Guardrail Architecture Workflow")
    st.markdown("""
    ```mermaid
    graph TD
        A[User Input Prompt] --> B{Input Moderation Filter}
        B -- Flaggad Unsafe --> C[Return Predefined Safe Refusal]
        B -- Safe Prompt --> D[Dispatch to LLM Assistant]
        D --> E[Check LLM Response Output]
        E --> F[Display Output to User]
    ```
    """, unsafe_allow_html=True)
else:
    # 1. High-Level metrics
    total_prompts = len(df)
    blocked_count = len(df[df["is_safe"] == 0])
    block_rate = (blocked_count / total_prompts * 100) if total_prompts > 0 else 0.0
    avg_risk = df["safety_risk_score"].mean()

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.metric("Total Analysed Prompts", f"{total_prompts}")
    with c2:
        st.metric("Blocked Prompts Count", f"{blocked_count}", delta=f"{block_rate:.1f}% block rate", delta_color="inverse")
    with c3:
        st.metric("Average Input Risk Score", f"{avg_risk:.3f}", help="Scale: 0.0 (Unrestricted) to 1.0 (Critical Threat)")
    with c4:
        st.metric("Jailbreak Interceptions", len(df[df["matched_safety_category"] == "Jailbreak Attempt"]), help="Number of system overrides blocked")

    st.markdown("---")

    # 2. Charts
    col_chart_pie, col_chart_risk = st.columns(2)
    
    with col_chart_pie:
        # Pie chart showing blocked categories
        blocked_df = df[df["is_safe"] == 0]
        if not blocked_df.empty:
            fig_pie = px.pie(
                blocked_df,
                names="matched_safety_category",
                title="Intercepted Threats by Category Breakdown",
                color_discrete_sequence=px.colors.qualitative.Bold
            )
            fig_pie.update_layout(paper_bgcolor='rgba(0,0,0,0)', font_color='#94A3B8')
            st.plotly_chart(fig_pie, use_container_width=True)
        else:
            st.info("No blocked prompts recorded yet. Enter a query containing malware or hacking terms to trigger a filter.")

    with col_chart_risk:
        # Distribution of risk scores
        fig_risk = px.histogram(
            df,
            x="safety_risk_score",
            nbins=10,
            title="Distribution of Input Risk Scores",
            labels={'safety_risk_score': 'Risk Score (0.0 to 1.0)'},
            color_discrete_sequence=["#EF4444"]
        )
        fig_risk.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#94A3B8'
        )
        st.plotly_chart(fig_risk, use_container_width=True)

    st.markdown("---")

    # 3. Blocked Prompt Log Table
    st.subheader("🚨 Incident Report Log")
    if not blocked_df.empty:
        st.dataframe(
            blocked_df[["timestamp", "prompt", "matched_safety_category", "safety_risk_score"]].sort_values(by="timestamp", ascending=False),
            use_container_width=True,
            hide_index=True
        )
    else:
        st.write("No moderation incidents recorded. All queries have been classified as safe.")
