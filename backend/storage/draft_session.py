import json
import os
import time
from typing import Dict, Any, Optional

DRAFT_SESSIONS_DIR = os.path.join(
    os.path.dirname(__file__), "..", "data", "draft_sessions"
)

# Workflow states
STATE_DRAFT = "DRAFT"
STATE_CONFLICT_PENDING = "CONFLICT_PENDING"
STATE_UNDER_REVIEW = "UNDER_REVIEW"
STATE_FINALIZED = "FINALIZED"
STATE_REJECTED = "REJECTED"


class DraftSessionManager:
    @staticmethod
    def _get_path(draft_id: str) -> str:
        os.makedirs(DRAFT_SESSIONS_DIR, exist_ok=True)
        return os.path.join(DRAFT_SESSIONS_DIR, f"{draft_id}.json")

    @staticmethod
    def create_session(draft_id: str, structured_draft: Dict[str, Any]) -> Dict[str, Any]:
        """Creates a new draft session."""
        now = time.strftime("%Y-%m-%dT%H:%M:%SZ")
        session = {
            "draft_id": draft_id,
            "structured_draft": structured_draft,
            "workflow": STATE_DRAFT,
            "conflict_report": None,
            "resolution": None,
            "revision": 1,
            "created_at": now,
            "updated_at": now
        }
        DraftSessionManager.save_session(draft_id, session)
        return session

    @staticmethod
    def get_session(draft_id: str) -> Optional[Dict[str, Any]]:
        """Retrieves an existing draft session."""
        path = DraftSessionManager._get_path(draft_id)
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def save_session(draft_id: str, session_data: Dict[str, Any]) -> None:
        """Saves or updates a draft session."""
        session_data["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ")
        path = DraftSessionManager._get_path(draft_id)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(session_data, f, ensure_ascii=False, indent=4)

    @staticmethod
    def update_state(draft_id: str, new_state: str) -> bool:
        session = DraftSessionManager.get_session(draft_id)
        if session:
            session["workflow"] = new_state
            DraftSessionManager.save_session(draft_id, session)
            return True
        return False
