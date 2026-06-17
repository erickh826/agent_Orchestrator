import sqlite3
import json
from typing import Dict, Any, List, Optional
from agents.state import OrchestratorState

class CheckpointStore:
    """Thin interface for state persistence"""
    def save_run_state(self, run_id: str, state: OrchestratorState) -> None:
        raise NotImplementedError
        
    def load_run_state(self, run_id: str) -> Optional[OrchestratorState]:
        raise NotImplementedError
        
    def append_event(self, run_id: str, event: Dict[str, Any]) -> None:
        raise NotImplementedError

class SQLiteStore(CheckpointStore):
    def __init__(self, db_path: str = "orchestrator_checkpoints.db"):
        self.db_path = db_path
        self._init_db()
        
    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute('''
                CREATE TABLE IF NOT EXISTS runs (
                    run_id TEXT PRIMARY KEY,
                    state_json TEXT,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            conn.execute('''
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id TEXT,
                    event_json TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (run_id) REFERENCES runs (run_id)
                )
            ''')
            
    def save_run_state(self, run_id: str, state: OrchestratorState) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO runs (run_id, state_json, updated_at) VALUES (?, ?, CURRENT_TIMESTAMP)",
                (run_id, json.dumps(state))
            )
            
    def load_run_state(self, run_id: str) -> Optional[OrchestratorState]:
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT state_json FROM runs WHERE run_id = ?", (run_id,))
            row = cursor.fetchone()
            if row:
                return json.loads(row[0])
            return None
            
    def append_event(self, run_id: str, event: Dict[str, Any]) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT INTO events (run_id, event_json) VALUES (?, ?)",
                (run_id, json.dumps(event))
            )
