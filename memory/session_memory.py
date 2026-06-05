import streamlit as st
from typing import List, Dict
from memory.sqlite_memory import save_message, get_messages, clear_memory
from utils.logger import get_logger

logger = get_logger("session_memory")

def init_session_memory(session_id: str, assistant_id: str):
    """
    Initializes memory for a given session and assistant.
    If session state doesn't have it, tries to load it from SQLite.
    """
    state_key = f"chat_history_{session_id}_{assistant_id}"
    
    if state_key not in st.session_state:
        # Load from SQLite database to populate Session State
        sqlite_history = get_messages(session_id, assistant_id)
        st.session_state[state_key] = sqlite_history
        logger.info("Loaded chat history for key %s from SQLite", state_key)

def add_message_to_memory(session_id: str, assistant_id: str, role: str, content: str):
    """
    Adds a message to both Streamlit session state memory and SQLite memory storage.
    """
    state_key = f"chat_history_{session_id}_{assistant_id}"
    
    # 1. Initialize if not present
    init_session_memory(session_id, assistant_id)
    
    # 2. Append to session state
    st.session_state[state_key].append({"role": role, "content": content})
    
    # 3. Save to SQLite database for persistence
    save_message(session_id, assistant_id, role, content)
    logger.debug("Added message to session state and SQLite for assistant %s", assistant_id)

def get_chat_history(session_id: str, assistant_id: str) -> List[Dict[str, str]]:
    """
    Retrieves the chat history for a session and assistant from session state.
    """
    state_key = f"chat_history_{session_id}_{assistant_id}"
    init_session_memory(session_id, assistant_id)
    return st.session_state[state_key]

def clear_session_and_db_memory(session_id: str, assistant_id: str):
    """
    Clears the chat history from both Streamlit session state and the SQLite database.
    """
    state_key = f"chat_history_{session_id}_{assistant_id}"
    
    # 1. Clear session state
    st.session_state[state_key] = []
    
    # 2. Clear SQLite memory
    clear_memory(session_id, assistant_id)
    logger.info("Memory cleared for key %s in session state and SQLite", state_key)
