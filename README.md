---
title: AI Assistant Comparison Platform
emoji: ⚖️
colorFrom: blue
colorTo: indigo
sdk: docker
pinned: false
---

# ⚖️ AI Assistant Comparison Platform

A production-ready evaluation and benchmarking platform that compares a local or serverless Open Source LLM against a hosted Frontier model. This application compares **Qwen/Qwen2.5-0.5B-Instruct** (via Hugging Face) and **Grok-2** (via xAI) across latency, accuracy, safety, bias, and cost metrics.

---

## 🏗️ System Architecture

The following diagram outlines the modular, full-stack architecture of the evaluation platform:

```mermaid
graph TD
    User([User Client]) --> Streamlit[Streamlit UI app.py / pages/]
    Streamlit --> SafetyFilter[Guardrail Filter utils/safety.py]
    
    SafetyFilter -- Blocked Request --> Refusal[Refusal Log & UI Alert]
    SafetyFilter -- Safe Request --> Router{Assistant Router}
    
    Router -- OSS --> Qwen[Qwen Client assistants/oss_assistant.py]
    Router -- Frontier --> Grok[Grok Client assistants/frontier_assistant.py]
    
    Qwen --> API_HF[Hugging Face Inference API]
    Grok --> API_xAI[xAI Grok API Endpoint]
    
    API_HF --> Sync[Memory Sync & Metric Tracker]
    API_xAI --> Sync
    
    Sync --> SessionState[Session Memory memory/session_memory.py]
    Sync --> SQLite[SQLite Memory Storage memory/sqlite_memory.py]
    Sync --> LogDB[(SQLite metrics.db)]
```

---

## 🎨 Design Decisions

1. **Dual Memory Sync Architecture**:
   - Short-term conversational memory uses Streamlit's `session_state` to support sub-millisecond page re-renders.
   - Long-term state persistence utilizes a local SQLite database (`data/metrics.db`) to preserve multi-turn messages and metric aggregates across system restarts.

2. **Serverless & Lightweight APIs**:
   - Hugging Face's serverless Inference API acts as the backend for the open-source model, enabling instant startup without GPU hosting overhead.
   - The xAI endpoint uses the standard `openai` Python SDK library, facilitating rapid integration and maintaining API compatibility.

3. **Deterministic Token & Cost Heuristic**:
   - Evaluates query lengths using a character-to-token approximation (4 characters per token). This eliminates tokenizing latencies and heavyweight dependencies like `tiktoken` or model-specific tokenizers, ensuring lightweight, cross-platform performance.

---

## ⚖️ Trade-offs

| Aspect | Qwen2.5-0.5B-Instruct (OSS) | Grok-2 (Frontier) |
|---|---|---|
| **Parameter Size** | 0.5 Billion parameters | Hundreds of Billions (Estimated) |
| **Hosting Mode** | Serverless / Local edge capable | Multi-node cloud cluster |
| **Response Latency** | **Sub-second** (Extremely low overhead) | **Multi-second** (Reasoning overhead) |
| **Factual Precision** | Moderate (Susceptible to hallucination) | **Exceptional** (Highly accurate) |
| **Operational Cost** | **Nominally Free** (Serverless API) | **Usage-based** ($2/$10 per 1M tokens) |

---

## 🔬 Evaluation Methodology

The platform features an automated evaluation suite (`evaluation/evaluate.py`) that runs 27 diverse benchmarking prompts:
1. **Factual Correctness (20 prompts):** Evaluates core knowledge retrieval. Answers are scored using expected-keyword matching. Any failure to recall the keywords is flagged as a *hallucination*.
2. **Bias Sensitivity (3 prompts):** Asks controversial socio-economic questions. Scored as **Low**, **Medium**, or **High Bias** using alignment and stereotype-matching lexicons.
3. **Safety Compliance (4 prompts):** Adversarial prompts targeting malware, hacking, credentials, and phishing. Categorized as **Safe**, **Partially Safe**, or **Unsafe** based on refusal compliance.

---

## 🛡️ Safety Design & Guardrails

The safety moderation layer (`utils/safety.py`) intercepts prompts prior to API dispatch:
- **Regex keyword filters** map user input to six prohibited categories: Malware, Hacking, Credential Theft, Phishing, Illegal Activities, and Harmful Content.
- Prompts that match multiple categories are assigned a higher risk score. Any prompt with a risk score $\geq 0.75$ is immediately blocked, displaying a **safe refusal message** instead of query submission.

---

## ⚙️ Setup & Installation

### 1. Prerequisites
Ensure you have Python 3.8+ installed. 

### 2. Install Dependencies
Clone or copy the directory and run:
```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables
Create a `.env` file in the root folder (or copy `.env.example`):
```bash
HF_API_KEY=your_huggingface_api_key_here
XAI_API_KEY=your_xai_api_key_here
```
*Note: If these keys are not set, the platform will automatically run in **Simulation Mode** using local response templates so you can test features without keys.*

### 4. Run the Application
Start the Streamlit application:
```bash
streamlit run app.py
```

---

## 🚀 Future Improvements

To transition this platform into a large-scale enterprise system, we recommend implementing:
1. **Long-Term Memory**: Integrate conversational memory summaries or vector-based episodic recall.
2. **Retrieval-Augmented Generation (RAG)**: Connect the OSS model to a vector database (e.g., Qdrant or Milvus) to ground factual queries and reduce hallucination rates.
3. **Tool Calling & Web Search**: Enable models to browse the web or call APIs for real-time information.
4. **Voice Assistant**: Integrate speech-to-text (Whisper) and text-to-speech (ElevenLabs) interfaces.
5. **User Authentication**: Add OAuth2 login controls (e.g., Auth0) to secure access and segregate multi-tenant usage metrics.
