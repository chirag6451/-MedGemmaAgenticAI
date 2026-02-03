#!/usr/bin/env python
"""Simple test for job tool cancellation functionality."""

import sys
import os
import pytest
from unittest.mock import Mock, patch, MagicMock
import asyncio
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from clinifyAI.sub_agents.JobSearch.job_tools import _get_current_user_and_session, _send_websocket_notification_sync

def test_job_notifications():
    print("🧪 Testing job tool notifications...")
    
    # Get current user and session
    user_id, session_id, state = _get_current_user_and_session()
    print(f"📍 Found user: {user_id}, session: {session_id[:8] if session_id else None}...")
    
    if not user_id or not session_id:
        print("❌ No active session found")
        return
    
    # Test progress notification (don't cancel)
    print("📤 Sending progress notification (CONTINUE)...")
    _send_websocket_notification_sync(
        "⏳ Fetching jobs from database...", 
        session_id, 
        user_id, 
        cancel_pending_processing=False
    )
    
    # Test completion notification (cancel any pending)
    print("📤 Sending completion notification (CANCEL)...")
    _send_websocket_notification_sync(
        "✅ Job search complete! Found 15 positions.", 
        session_id, 
        user_id, 
        cancel_pending_processing=True
    )
    
    print("✅ Job notification test completed!")

if __name__ == "__main__":
    test_job_notifications() 