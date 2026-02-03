"""
Configuration settings for the ClinifyAI medical application.
"""

import os
import logging
from typing import Dict, Any
from google.adk.agents import Agent, LlmAgent
# Use the built-in Gemini model from google.adk.models
from google.adk.models import Gemini
from dotenv import load_dotenv
load_dotenv()

from google.adk.agents import LlmAgent
# from google.adk.models.lite_llm import LiteLlm  # Removed to avoid dependency checks
# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Disable litellm's automatic price fetching to improve startup time
# os.environ["LITELLM_DISABLE_AUTOMATIC_PRICE_FETCHING"] = "true" # No longer needed

# API settings
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:3333")
BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:3333")
MEDASR_URL = os.getenv("MEDASR_URL", "http://localhost:8002")

# Database settings
DB_PATH = "clinifyAI/clinifyAI_sessions.db"
MAX_SESSIONS_PER_USER = 10
MAX_MESSAGES_PER_SESSION = 100

# Authentication settings
DEFAULT_TEST_EMAIL = "user@example.com"
DEFAULT_TEST_PASSWORD = "password123"

# Model configuration
MODEL_NAME = "gemini-pro"
API_KEY = os.getenv("GOOGLE_API_KEY")
# Switch to Gemini 1.5 Pro as the primary model for ClinifyAI
LlmModel = Gemini(
    model_name="gemini-1.5-pro",
    api_key=os.getenv("GOOGLE_API_KEY")
)
if not os.getenv("GOOGLE_API_KEY"):
    logger.warning("GOOGLE_API_KEY not found in environment variables! Agents may fail.")

# Alias for backward compatibility
model = LlmModel

# Function to set API key at runtime for testing
def set_api_key(new_key):
    """Set the API key at runtime."""
    global API_KEY
    API_KEY = new_key
    logger.info("API key updated")

# Initial session state
INITIAL_SESSION_STATE = {
    "user_name": "",
    "interaction_history": [],
    "last_query": None,
    "last_response": None,
    "is_authenticated": False,
    "user_id": None,
    "token": None,
    "tenant_id": None,
    "tenant_name": None,
    "role": None,
    "is_admin": False,
    "login_failed": False,
    "login_error_message": None
}

# Agent settings
APP_NAME = "clinifyAI"

# Export settings
EXPORT_BASE_DIR = "exports"  # Base directory for all exports
EXPORT_TEMP_DIR = "/tmp/clinifyAI_exports"  # Temporary directory for processing

# Company Info configuration
COMPANY_INFO = {
    "name": "ClinifyAI",
    "url": "https://www.clinifyAI.com",
    "description": "ClinifyAI is an advanced AI-powered medical assistant providing doctor support, patient assistance, and medical media processing.",
    "address": "ClinifyAI Medical Tech Plaza",
    "phone": "+1 (555) CLINIFY",
    "email": "contact@clinifyAI.com",
    "founded": "2026",
    "founders": "ClinifyAI Team"
}

# Agent authentication configuration
# List of agents that can be accessed without authentication
# Root agent and login-related agents are always accessible without authentication
OPEN_AGENTS = [
    # Examples of agents that could be accessed without login:
    # "clinifyAI_public_jobs",
    "clinifyAI_company_info",
    "CandidateSearchAgent",  # Allow candidate searches without authentication
    "clinifyAI_job_search"         # Allow job searches without authentication
]

# These agents are always allowed without authentication
ALWAYS_ALLOWED_AGENTS = [
    "clinifyAI_manager",  # Root agent
    "clinifyAI_login"     # Login agent
]

def is_agent_accessible_without_auth(agent_name: str) -> bool:
    """Check if an agent is accessible without authentication."""
    # Root agent and login agents are always accessible
    if agent_name in ALWAYS_ALLOWED_AGENTS:
        return True
    
    # Login-related agents by naming convention
    if agent_name.lower().endswith("_login"):
        return True
    
    # Check configurable open agents list
    if agent_name in OPEN_AGENTS:
        return True
    
    # Otherwise, require authentication
    return False

def get_export_directory(user_id: str, session_id: str) -> str:
    """
    Get the export directory path for a specific user and session.
    Creates the directory structure if it doesn't exist.
    
    Args:
        user_id: The user identifier
        session_id: The session identifier
        
    Returns:
        str: Full path to the export directory
    """
    import os
    
    # Create the directory structure: exports/{user_id}/{session_id}/
    export_dir = os.path.join(EXPORT_BASE_DIR, user_id, session_id)
    
    # Create directories if they don't exist
    os.makedirs(export_dir, exist_ok=True)
    
    return export_dir

def get_temp_export_directory() -> str:
    """
    Get the temporary export directory path.
    Creates the directory if it doesn't exist.
    
    Returns:
        str: Full path to the temporary export directory
    """
    import os
    
    # Create temp directory if it doesn't exist
    os.makedirs(EXPORT_TEMP_DIR, exist_ok=True)
    
    return EXPORT_TEMP_DIR

def cleanup_old_exports(days_old: int = 30) -> Dict[str, Any]:
    """
    Clean up export files older than specified days.
    
    Args:
        days_old: Number of days to keep exports (default: 30)
        
    Returns:
        Dict with cleanup statistics
    """
    import os
    import time
    from pathlib import Path
    
    current_time = time.time()
    cutoff_time = current_time - (days_old * 24 * 60 * 60)  # Convert days to seconds
    
    deleted_files = []
    deleted_dirs = []
    errors = []
    
    if not os.path.exists(EXPORT_BASE_DIR):
        return {
            "status": "success",
            "message": f"Export directory {EXPORT_BASE_DIR} does not exist",
            "deleted_files": 0,
            "deleted_directories": 0,
            "errors": []
        }
    
    try:
        # Walk through all files in the export directory
        for root, dirs, files in os.walk(EXPORT_BASE_DIR):
            for file in files:
                file_path = os.path.join(root, file)
                try:
                    file_mtime = os.path.getmtime(file_path)
                    if file_mtime < cutoff_time:
                        os.remove(file_path)
                        deleted_files.append(file_path)
                except Exception as e:
                    errors.append(f"Error deleting file {file_path}: {str(e)}")
        
        # Remove empty directories
        for root, dirs, files in os.walk(EXPORT_BASE_DIR, topdown=False):
            for dir_name in dirs:
                dir_path = os.path.join(root, dir_name)
                try:
                    if not os.listdir(dir_path):  # Directory is empty
                        os.rmdir(dir_path)
                        deleted_dirs.append(dir_path)
                except Exception as e:
                    errors.append(f"Error deleting directory {dir_path}: {str(e)}")
        
        return {
            "status": "success",
            "message": f"Cleanup completed. Deleted files older than {days_old} days",
            "deleted_files": len(deleted_files),
            "deleted_directories": len(deleted_dirs),
            "deleted_file_list": deleted_files,
            "deleted_directory_list": deleted_dirs,
            "errors": errors
        }
        
    except Exception as e:
        return {
            "status": "error",
            "message": f"Error during cleanup: {str(e)}",
            "deleted_files": len(deleted_files),
            "deleted_directories": len(deleted_dirs),
            "errors": errors + [str(e)]
        }

def get_export_statistics() -> Dict[str, Any]:
    """
    Get statistics about export files.
    
    Returns:
        Dict with export statistics
    """
    import os
    from datetime import datetime, timedelta
    
    if not os.path.exists(EXPORT_BASE_DIR):
        return {
            "total_users": 0,
            "total_sessions": 0,
            "total_files": 0,
            "total_size_bytes": 0,
            "by_user": {},
            "recent_activity": []
        }
    
    stats = {
        "total_users": 0,
        "total_sessions": 0,
        "total_files": 0,
        "total_size_bytes": 0,
        "by_user": {},
        "recent_activity": []
    }
    
    current_time = datetime.now()
    recent_cutoff = current_time - timedelta(days=7)  # Last 7 days
    
    try:
        # Count users (top-level directories)
        user_dirs = [d for d in os.listdir(EXPORT_BASE_DIR) 
                    if os.path.isdir(os.path.join(EXPORT_BASE_DIR, d))]
        stats["total_users"] = len(user_dirs)
        
        for user_id in user_dirs:
            user_path = os.path.join(EXPORT_BASE_DIR, user_id)
            user_stats = {
                "sessions": 0,
                "files": 0,
                "size_bytes": 0,
                "recent_files": 0
            }
            
            # Count sessions for this user
            session_dirs = [d for d in os.listdir(user_path) 
                           if os.path.isdir(os.path.join(user_path, d))]
            user_stats["sessions"] = len(session_dirs)
            stats["total_sessions"] += len(session_dirs)
            
            # Count files and sizes for this user
            for session_id in session_dirs:
                session_path = os.path.join(user_path, session_id)
                for file in os.listdir(session_path):
                    file_path = os.path.join(session_path, file)
                    if os.path.isfile(file_path):
                        file_size = os.path.getsize(file_path)
                        file_mtime = datetime.fromtimestamp(os.path.getmtime(file_path))
                        
                        user_stats["files"] += 1
                        user_stats["size_bytes"] += file_size
                        stats["total_files"] += 1
                        stats["total_size_bytes"] += file_size
                        
                        if file_mtime >= recent_cutoff:
                            user_stats["recent_files"] += 1
                            stats["recent_activity"].append({
                                "user_id": user_id,
                                "session_id": session_id,
                                "filename": file,
                                "size_bytes": file_size,
                                "created_at": file_mtime.isoformat()
                            })
            
            stats["by_user"][user_id] = user_stats
        
        # Sort recent activity by creation time
        stats["recent_activity"].sort(key=lambda x: x["created_at"], reverse=True)
        
    except Exception as e:
        stats["error"] = str(e)
    
    return stats 
