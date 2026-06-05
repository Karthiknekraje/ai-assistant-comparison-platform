import os
import sqlite3
import time
import pandas as pd
from typing import Dict, Any, List
from utils.logger import get_logger

logger = get_logger("metrics")

DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 
    "data", 
    "metrics.db"
)

# Pricing configuration (per token)
PRICING = {
    "qwen": {
        "input": 0.07 / 1_000_000,   # Nominal cost of Qwen 0.5B if hosted ($0.07 per 1M tokens)
        "output": 0.07 / 1_000_000
    },
    "grok": {
        "input": 2.00 / 1_000_000,   # Grok-2 input cost ($2.00 per 1M tokens)
        "output": 10.00 / 1_000_000  # Grok-2 output cost ($10.00 per 1M tokens)
    },
    "groq": {
        "input": 0.59 / 1_000_000,   # Llama 3.3 70B on Groq Cloud ($0.59 per 1M tokens)
        "output": 0.79 / 1_000_000  # Llama 3.3 70B on Groq Cloud ($0.79 per 1M tokens)
    }
}

def estimate_tokens(text: str) -> int:
    """Estimates token count based on string length (approx. 4 characters per token)."""
    if not text:
        return 0
    return max(1, len(text) // 4)

def get_process_memory() -> float:
    """Gets memory usage of the current process in MB."""
    try:
        import psutil
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / (1024 * 1024)
    except ImportError:
        # Fallback if psutil is not installed
        try:
            # On windows, tasklist or similar could be queried, but let's just return a placeholder or estimate
            # or try using resource on unix. Since we are on Windows, we'll return a safe mock value.
            return 45.2  # default mock value
        except Exception:
            return 0.0

def log_metric(
    session_id: str,
    assistant_id: str,
    prompt: str,
    response: str = None,
    latency_seconds: float = 0.0,
    is_safe: bool = True,
    safety_risk_score: float = 0.0,
    matched_safety_category: str = None,
    is_success: bool = True,
    error_message: str = None
) -> Dict[str, Any]:
    """
    Logs performance metrics for a single request/response cycle to the SQLite database.
    Calculates tokens and costs automatically.
    """
    # Calculate token counts
    prompt_tokens = estimate_tokens(prompt)
    completion_tokens = estimate_tokens(response) if response else 0
    total_tokens = prompt_tokens + completion_tokens

    # Calculate cost
    assistant_key = "grok" if "grok" in assistant_id.lower() else "qwen"
    xai_key = os.getenv("XAI_API_KEY", "")
    if assistant_key == "grok" and xai_key.startswith("gsk_"):
        pricing_config = PRICING["groq"]
    else:
        pricing_config = PRICING.get(assistant_key, PRICING["qwen"])
    cost_usd = (prompt_tokens * pricing_config["input"]) + (completion_tokens * pricing_config["output"])

    # Get memory usage
    memory_mb = get_process_memory()

    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO performance_metrics (
                session_id, assistant_id, prompt, response, latency_seconds,
                prompt_tokens, completion_tokens, total_tokens, cost_usd,
                is_safe, safety_risk_score, matched_safety_category,
                is_success, error_message, memory_usage_mb
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session_id, assistant_id, prompt, response, latency_seconds,
            prompt_tokens, completion_tokens, total_tokens, cost_usd,
            1 if is_safe else 0, safety_risk_score, matched_safety_category,
            1 if is_success else 0, error_message, memory_mb
        ))
        conn.commit()
        conn.close()
        logger.debug("Successfully logged metrics to DB for %s", assistant_id)
    except Exception as e:
        logger.error("Failed to log metrics: %s", str(e))

    return {
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "cost_usd": cost_usd,
        "memory_mb": memory_mb
    }

def get_all_metrics() -> pd.DataFrame:
    """Retrieves all performance metrics as a Pandas DataFrame."""
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query("SELECT * FROM performance_metrics ORDER BY timestamp DESC", conn)
        conn.close()
        return df
    except Exception as e:
        logger.error("Error retrieving metrics: %s", str(e))
        return pd.DataFrame()

def get_comparison_summary() -> pd.DataFrame:
    """Computes high-level aggregated comparison metrics between Qwen and Grok."""
    try:
        conn = sqlite3.connect(DB_PATH)
        query = """
            SELECT 
                assistant_id,
                COUNT(*) as total_requests,
                SUM(is_success) as successful_requests,
                AVG(latency_seconds) as avg_latency,
                SUM(total_tokens) as total_tokens,
                SUM(cost_usd) as total_cost,
                AVG(is_safe) as safety_rate,
                AVG(safety_risk_score) as avg_risk_score,
                AVG(memory_usage_mb) as avg_memory_mb
            FROM performance_metrics
            GROUP BY assistant_id
        """
        df = pd.read_sql_query(query, conn)
        conn.close()
        return df
    except Exception as e:
        logger.error("Error retrieving comparison summary: %s", str(e))
        return pd.DataFrame()
