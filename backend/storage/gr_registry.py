import json
import os
import time
from typing import Dict, Any, List

REGISTRY_PATH = os.path.join(
    os.path.dirname(__file__), "..", "data", "gr_registry.json"
)


class GRRegistry:
    @staticmethod
    def _load_registry() -> List[Dict[str, Any]]:
        if not os.path.exists(REGISTRY_PATH):
            return []
        with open(REGISTRY_PATH, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return []

    @staticmethod
    def _save_registry(data: List[Dict[str, Any]]) -> None:
        os.makedirs(os.path.dirname(REGISTRY_PATH), exist_ok=True)
        with open(REGISTRY_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)

    @staticmethod
    def register_gr(
        gr_id: str,
        department: str,
        date: str,
        pdf_path: str,
        json_path: str,
        supersedes: str = None
    ) -> None:
        registry = GRRegistry._load_registry()
        
        # Check if already exists
        for gr in registry:
            if gr["gr_id"] == gr_id:
                return

        now = time.strftime("%Y-%m-%dT%H:%M:%SZ")
        backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
        rel_pdf = os.path.relpath(pdf_path, backend_dir) if os.path.isabs(pdf_path) else pdf_path
        rel_json = os.path.relpath(json_path, backend_dir) if os.path.isabs(json_path) else json_path

        entry = {
            "gr_id": gr_id,
            "status": "ACTIVE",
            "version": 1,
            "department": department,
            "date": date,
            "pdf_path": rel_pdf.replace("\\", "/"),
            "json_path": rel_json.replace("\\", "/"),
            "supersedes": supersedes,
            "superseded_by": None,
            "created_at": now,
            "updated_at": now
        }
        registry.append(entry)
        GRRegistry._save_registry(registry)

    @staticmethod
    def deprecate_gr(gr_id: str, superseded_by: str) -> bool:
        registry = GRRegistry._load_registry()
        updated = False
        for gr in registry:
            if gr["gr_id"] == gr_id:
                gr["status"] = "OBSOLETE"
                gr["superseded_by"] = superseded_by
                gr["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ")
                updated = True
                break
        
        if updated:
            GRRegistry._save_registry(registry)
        return updated

    @staticmethod
    def get_gr(gr_id: str) -> Dict[str, Any]:
        registry = GRRegistry._load_registry()
        for gr in registry:
            if gr["gr_id"] == gr_id:
                return gr
        return None
