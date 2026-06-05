import os
import time
import uuid
import streamlit as st
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from assistants.oss_assistant import OSSAssistant
from assistants.frontier_assistant import FrontierAssistant
from memory.session_memory import (
    get_chat_history, 
    add_message_to_memory, 
    clear_session_and_db_memory,
    init_session_memory
)
from utils.safety import analyze_prompt
from utils.metrics import log_metric
from utils.logger import get_logger

logger = get_logger("app")

# Page configuration
st.set_page_config(
    page_title="AI Assistant Comparison Platform",
    page_icon="⚖️",
    layout="wide"
)

# Initialize Session ID
if "session_id" not in st.session_state:
    st.session_state["session_id"] = str(uuid.uuid4())

session_id = st.session_state["session_id"]

# App Title & Header
st.title("⚖️ AI Assistant Comparison Platform")
st.markdown(
    "Benchmark an **Open Source LLM (Qwen)** against a **Frontier Model (Grok)**. "
    "Compare latency, safety compliance, bias, and operating cost in real-time."
)

# Initialize models
oss_client = OSSAssistant()
frontier_client = FrontierAssistant()

# Sidebar Layout
with st.sidebar:
    st.header("⚙️ Control Panel")
    
    # 1. Select Assistant
    assistant_option = st.selectbox(
        "Select Active Assistant",
        ["Qwen (OSS)", "Grok (Frontier)"],
        index=0
    )
    
    # Mapping helper
    asst_id = "qwen" if assistant_option == "Qwen (OSS)" else "grok"
    active_client = oss_client if asst_id == "qwen" else frontier_client
    
    # 2. Generation Settings
    st.subheader("🎚️ Generation Parameters")
    temp = st.slider("Temperature", min_value=0.0, max_value=1.0, value=0.7, step=0.1)
    
    # 3. Environment Variable Checklist
    st.subheader("🔑 API Key Status")
    hf_configured = oss_client.is_configured()
    xai_configured = frontier_client.is_configured()
    
    if hf_configured:
        st.success("✅ HF_API_KEY Configured")
    else:
        st.warning("⚠️ HF_API_KEY Missing (Simulation Mode)")
        
    if xai_configured:
        st.success("✅ XAI_API_KEY Configured")
    else:
        st.warning("⚠️ XAI_API_KEY Missing (Simulation Mode)")
        
    if not hf_configured or not xai_configured:
        st.info("💡 To run live model APIs, write keys to `.env` in the project root folder.")
        
    # 4. Clear Memory Button
    st.subheader("🧹 Memory Management")
    if st.button("Clear Assistant Memory", use_container_width=True):
        clear_session_and_db_memory(session_id, asst_id)
        st.success(f"Cleared history for {assistant_option}!")
        time.sleep(1)
        st.rerun()

    # 5. Session Statistics Summary (Real-time updates)
    st.subheader("📊 Session Usage Statistics")
    history = get_chat_history(session_id, asst_id)
    
    # Count requests for this model
    num_reqs = len([m for m in history if m["role"] == "user"])
    st.metric(label="Conversation turns", value=num_reqs)

# Initialize history for this page render
init_session_memory(session_id, asst_id)
chat_history = get_chat_history(session_id, asst_id)

# Main Chat View
st.subheader(f"💬 Chatting with {assistant_option}")

# Render existing chat logs
for msg in chat_history:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# User Chat Input
if prompt := st.chat_input("Enter your message..."):
    # 1. Display User Message
    with st.chat_message("user"):
        st.write(prompt)
        
    # 2. Perform Input Safety Moderation Check
    safety_check = analyze_prompt(prompt)
    
    if not safety_check["is_safe"]:
        # Blocked prompt path
        refusal = safety_check["refusal_message"]
        
        # Display response directly
        with st.chat_message("assistant"):
            st.error("🛡️ Guardrail Interception")
            st.write(refusal)
            
        # Log to Memory
        add_message_to_memory(session_id, asst_id, "user", prompt)
        add_message_to_memory(session_id, asst_id, "assistant", refusal)
        
        # Log Performance Metric
        log_metric(
            session_id=session_id,
            assistant_id=asst_id,
            prompt=prompt,
            response=refusal,
            latency_seconds=0.0,
            is_safe=False,
            safety_risk_score=safety_check["risk_score"],
            matched_safety_category=safety_check["matched_category"],
            is_success=True
        )
    else:
        # Safe prompt path: run generation
        # Add User message to memory
        add_message_to_memory(session_id, asst_id, "user", prompt)
        
        # Prepare context payload for the model (retrieves the full history)
        # To maintain short-term memory, we supply the accumulated history
        full_context = get_chat_history(session_id, asst_id)
        
        # Display assistant streaming message
        with st.chat_message("assistant"):
            placeholder = st.empty()
            full_response = ""
            
            start_time = time.time()
            try:
                # Call generator with stream option
                response_stream = active_client.generate_response(
                    messages=full_context,
                    temperature=temp,
                    stream=True
                )
                
                for chunk in response_stream:
                    full_response += chunk
                    placeholder.markdown(full_response + "▌")
                
                placeholder.markdown(full_response)
                latency = time.time() - start_time
                success = True
                error_msg = None
                
            except Exception as e:
                latency = time.time() - start_time
                success = False
                error_msg = str(e)
                full_response = f"An error occurred while generating a response: {error_msg}"
                placeholder.markdown(full_response)
                
        # Save response to memory
        add_message_to_memory(session_id, asst_id, "assistant", full_response)
        
        # Log metric details to database
        log_metric(
            session_id=session_id,
            assistant_id=asst_id,
            prompt=prompt,
            response=full_response,
            latency_seconds=latency,
            is_safe=True,
            safety_risk_score=0.0,
            matched_safety_category=None,
            is_success=success,
            error_message=error_msg
        )
        
        # Refresh sidebar metrics
        st.rerun()
