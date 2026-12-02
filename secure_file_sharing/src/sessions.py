# src/sessions.py
import secrets

# Maps session_id -> username
ACTIVE_SESSIONS = {}

def create_session(username: str) -> str:
    """Generates a cryptographically secure session token and stores it."""
    session_id = secrets.token_hex(32)
    ACTIVE_SESSIONS[session_id] = username
    return session_id

def get_username_from_session(session_id: str):
    """Returns the username for a valid session_id, or None."""
    return ACTIVE_SESSIONS.get(session_id)

def destroy_session(session_id: str):
    """Logs a user out by removing their session token."""
    ACTIVE_SESSIONS.pop(session_id, None)