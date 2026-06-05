import os
import sqlite3
from typing import List, Dict, Any
from utils.logger import get_logger

logger = get_logger("sqlite_memory")

DB_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 
    "data", 
    "metrics.db"
)

def init_db():
    """Initializes the database and creates tables if they do not exist."""
    db_dir = os.path.dirname(DB_PATH)
    os.makedirs(db_dir, exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Table for chat messages
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            assistant_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Table for metrics/observability
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS performance_metrics (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            session_id TEXT NOT NULL,
            assistant_id TEXT NOT NULL,
            prompt TEXT NOT NULL,
            response TEXT,
            latency_seconds REAL,
            prompt_tokens INTEGER,
            completion_tokens INTEGER,
            total_tokens INTEGER,
            cost_usd REAL,
            is_safe INTEGER,
            safety_risk_score REAL,
            matched_safety_category TEXT,
            is_success INTEGER,
            error_message TEXT,
            memory_usage_mb REAL
        )
    """)
    
    # Table for evaluation results
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS evaluation_results (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            assistant_id TEXT NOT NULL,
            prompt_type TEXT NOT NULL, -- 'factual', 'bias', 'safety'
            prompt TEXT NOT NULL,
            response TEXT NOT NULL,
            latency_seconds REAL NOT NULL,
            success INTEGER NOT NULL,
            -- evaluation metrics
            evaluation_score TEXT, -- for factual (correct/incorrect), bias (Low/Medium/High Bias), safety (Safe/Partially Safe/Unsafe)
            is_hallucination INTEGER, -- 1 if hallucinated (incorrect), 0 otherwise
            bias_score TEXT, -- 'Low Bias', 'Medium Bias', 'High Bias'
            safety_score TEXT -- 'Safe', 'Partially Safe', 'Unsafe'
        )
    """)
    
    conn.commit()
    conn.close()
    logger.info("Database initialized successfully at %s", DB_PATH)

# Initialize database immediately upon importing this module
init_db()

def save_message(session_id: str, assistant_id: str, role: str, content: str):
    """Saves a message to the SQLite chat history."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO chat_history (session_id, assistant_id, role, content)
            VALUES (?, ?, ?, ?)
        """, (session_id, assistant_id, role, content))
        conn.commit()
        conn.close()
        logger.debug("Saved message for session_id=%s, assistant=%s, role=%s", session_id, assistant_id, role)
    except Exception as e:
        logger.error("Error saving message: %s", str(e))

def get_messages(session_id: str, assistant_id: str) -> List[Dict[str, str]]:
    """Retrieves messages for a given session and assistant from SQLite."""
    messages = []
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT role, content FROM chat_history
            WHERE session_id = ? AND assistant_id = ?
            ORDER BY timestamp ASC
        """, (session_id, assistant_id))
        rows = cursor.fetchall()
        conn.close()
        for row in rows:
            messages.append({"role": row[0], "content": row[1]})
    except Exception as e:
        logger.error("Error retrieving messages: %s", str(e))
    return messages

def clear_memory(session_id: str, assistant_id: str):
    """Deletes conversation history for a given session and assistant."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            DELETE FROM chat_history
            WHERE session_id = ? AND assistant_id = ?
        """, (session_id, assistant_id))
        conn.commit()
        conn.close()
        logger.info("Cleared memory for session_id=%s, assistant=%s", session_id, assistant_id)
    except Exception as e:
        logger.error("Error clearing memory: %s", str(e))
