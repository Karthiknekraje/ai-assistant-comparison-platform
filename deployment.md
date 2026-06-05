# 🚀 Hugging Face Spaces Deployment Guide

Deploy this comparison platform to Hugging Face Spaces in minutes. Follow these instructions to set up, configure, and troubleshoot the deployment.

---

## 📦 Deployment Steps

### 1. Create a Hugging Face Space
1. Log in to [Hugging Face](https://huggingface.co/).
2. Click on your profile image in the top-right corner and select **New Space**.
3. Configure the Space settings:
   - **Space Name:** `ai-assistant-comparison` (or any preferred name).
   - **SDK:** Select **Docker** (Hugging Face has deprecated the direct Streamlit SDK option).
   - **Template:** Choose **Blank**.
   - **Hardware:** Choose **CPU basic (Free)** or higher.
   - **Visibility:** Public (recommended to share) or Private.

### 2. Configure Environment Secrets
To make live API requests, you must configure your API keys as Secrets on Hugging Face:
1. Navigate to the **Settings** tab of your newly created Space.
2. Scroll down to the **Variables and secrets** section.
3. Click **New secret** to add:
   - **Key:** `HF_API_KEY` / **Value:** Your Hugging Face API key.
4. Click **New secret** again to add:
   - **Key:** `XAI_API_KEY` / **Value:** Your xAI/Grok API key.

### 3. Push Files to the Space
You can upload the project files directly to Hugging Face via the Web UI or Git CLI:
```bash
# Clone your Space repo
git clone https://huggingface.co/spaces/YOUR_USERNAME/YOUR_SPACE_NAME
cd YOUR_SPACE_NAME

# Copy all platform files into the cloned repository
# (Ensure app.py is in the root directory)

# Commit and push
git add .
git commit -m "Initial commit of AI Comparison Platform"
git push
```

---

## 🛠️ Troubleshooting Guide

### 🔴 The App Displays "No Module Named..."
**Reason:** Streamlit is running before the dependencies in `requirements.txt` are fully installed.  
**Solution:** Check the build log in your Space console. Ensure there are no typos in `requirements.txt`. Hugging Face Spaces automatically reads this file on startup.

### 🟡 The Chat Responses are Prefixing [Simulated...]
**Reason:** The app did not find `HF_API_KEY` or `XAI_API_KEY` in the execution environment, triggering the fallback simulation mode.  
**Solution:** Double-check that your Secrets are spelled correctly (`HF_API_KEY` and `XAI_API_KEY`) under Space Settings. Re-trigger a build or restart the Space if changes were made.

### 🔵 SQLite Database Locks or Write Errors
**Reason:** Multiple concurrent users attempting to write metrics to the SQLite database simultaneously can trigger lock errors in multi-tenant environments.  
**Solution:** The database is stored at `data/metrics.db` in the Space's ephemeral container. Since Hugging Face Space containers are read-write, this file is fully mutable. However, if multiple requests collide, SQLite handles queues gracefully. In high-traffic public deployments, we recommend wrapping writes with `sqlite3` connection timeouts (e.g. `sqlite3.connect(path, timeout=30)`).
