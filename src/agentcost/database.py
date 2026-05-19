"""
Database layer for AgentCost using SQLite.
Handles session storage, querying, and analytics.
"""

import json
import sqlite3
import os
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any


class Database:
    """SQLite database manager for agent session data."""

    def __init__(self, db_path: str = "~/.agentcost/agentcost.db"):
        self.db_path = os.path.expanduser(db_path)
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self._init_tables()

    def _init_tables(self):
        """Initialize database tables."""
        cursor = self.conn.cursor()

        cursor.executescript("""
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_name TEXT NOT NULL,
                session_id TEXT,
                project_path TEXT,
                model_id TEXT,
                start_time TEXT,
                end_time TEXT,
                input_tokens INTEGER DEFAULT 0,
                output_tokens INTEGER DEFAULT 0,
                total_tokens INTEGER DEFAULT 0,
                cost_usd REAL DEFAULT 0.0,
                message_count INTEGER DEFAULT 0,
                status TEXT DEFAULT 'completed',
                metadata TEXT DEFAULT '{}',
                created_at TEXT DEFAULT (datetime('now')),
                UNIQUE(agent_name, session_id)
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT,
                input_tokens INTEGER DEFAULT 0,
                output_tokens INTEGER DEFAULT 0,
                model_id TEXT,
                timestamp TEXT,
                tool_calls TEXT DEFAULT '[]',
                FOREIGN KEY (session_id) REFERENCES sessions(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS daily_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                agent_name TEXT NOT NULL,
                total_sessions INTEGER DEFAULT 0,
                total_tokens INTEGER DEFAULT 0,
                total_cost_usd REAL DEFAULT 0.0,
                total_messages INTEGER DEFAULT 0,
                avg_session_duration REAL DEFAULT 0.0,
                UNIQUE(date, agent_name)
            );

            CREATE TABLE IF NOT EXISTS budget_config (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                agent_name TEXT NOT NULL UNIQUE,
                daily_budget REAL DEFAULT 0.0,
                monthly_budget REAL DEFAULT 0.0,
                alert_enabled INTEGER DEFAULT 1,
                created_at TEXT DEFAULT (datetime('now')),
                updated_at TEXT DEFAULT (datetime('now'))
            );

            CREATE INDEX IF NOT EXISTS idx_sessions_agent ON sessions(agent_name);
            CREATE INDEX IF NOT EXISTS idx_sessions_time ON sessions(start_time);
            CREATE INDEX IF NOT EXISTS idx_sessions_model ON sessions(model_id);
            CREATE INDEX IF NOT EXISTS idx_messages_session ON messages(session_id);
            CREATE INDEX IF NOT EXISTS idx_daily_stats_date ON daily_stats(date);
        """)

        self.conn.commit()

    def insert_session(self, session_data: Dict[str, Any]) -> int:
        """Insert or update a session record."""
        cursor = self.conn.cursor()
        metadata = json.dumps(session_data.get("metadata", {}), ensure_ascii=False)

        cursor.execute("""
            INSERT OR REPLACE INTO sessions
            (agent_name, session_id, project_path, model_id, start_time, end_time,
             input_tokens, output_tokens, total_tokens, cost_usd, message_count,
             status, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            session_data.get("agent_name", "unknown"),
            session_data.get("session_id"),
            session_data.get("project_path"),
            session_data.get("model_id"),
            session_data.get("start_time"),
            session_data.get("end_time"),
            session_data.get("input_tokens", 0),
            session_data.get("output_tokens", 0),
            session_data.get("total_tokens", 0),
            session_data.get("cost_usd", 0.0),
            session_data.get("message_count", 0),
            session_data.get("status", "completed"),
            metadata,
        ))
        self.conn.commit()
        return cursor.lastrowid

    def insert_message(self, msg_data: Dict[str, Any]) -> int:
        """Insert a message record."""
        cursor = self.conn.cursor()
        tool_calls = json.dumps(msg_data.get("tool_calls", []), ensure_ascii=False)

        cursor.execute("""
            INSERT INTO messages (session_id, role, content, input_tokens,
                                 output_tokens, model_id, timestamp, tool_calls)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            msg_data.get("session_id"),
            msg_data.get("role", "user"),
            msg_data.get("content", "")[:10000],  # Truncate very long content
            msg_data.get("input_tokens", 0),
            msg_data.get("output_tokens", 0),
            msg_data.get("model_id"),
            msg_data.get("timestamp"),
            tool_calls,
        ))
        self.conn.commit()
        return cursor.lastrowid

    def upsert_daily_stats(self, date: str, agent_name: str, stats: Dict[str, Any]):
        """Insert or update daily statistics."""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO daily_stats
            (date, agent_name, total_sessions, total_tokens, total_cost_usd,
             total_messages, avg_session_duration)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            date, agent_name,
            stats.get("total_sessions", 0),
            stats.get("total_tokens", 0),
            stats.get("total_cost_usd", 0.0),
            stats.get("total_messages", 0),
            stats.get("avg_session_duration", 0.0),
        ))
        self.conn.commit()

    def get_sessions(self, agent_name: Optional[str] = None,
                     days: int = 30, limit: int = 100,
                     order_by: str = "start_time") -> List[Dict]:
        """Query sessions with optional filters."""
        cursor = self.conn.cursor()
        since = (datetime.now() - timedelta(days=days)).isoformat()

        query = "SELECT * FROM sessions WHERE start_time >= ?"
        params: list = [since]

        if agent_name:
            query += " AND agent_name = ?"
            params.append(agent_name)

        valid_orders = {"start_time", "cost_usd", "total_tokens", "message_count"}
        if order_by not in valid_orders:
            order_by = "start_time"
        query += f" ORDER BY {order_by} DESC LIMIT ?"
        params.append(limit)

        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]

    def get_total_stats(self, days: int = 30) -> Dict[str, Any]:
        """Get aggregated statistics."""
        cursor = self.conn.cursor()
        since = (datetime.now() - timedelta(days=days)).isoformat()

        cursor.execute("""
            SELECT
                COUNT(*) as total_sessions,
                COALESCE(SUM(input_tokens), 0) as total_input_tokens,
                COALESCE(SUM(output_tokens), 0) as total_output_tokens,
                COALESCE(SUM(total_tokens), 0) as total_tokens,
                COALESCE(SUM(cost_usd), 0) as total_cost,
                COALESCE(SUM(message_count), 0) as total_messages,
                COUNT(DISTINCT agent_name) as agent_count,
                COUNT(DISTINCT model_id) as model_count,
                AVG(cost_usd) as avg_cost_per_session,
                AVG(total_tokens) as avg_tokens_per_session
            FROM sessions WHERE start_time >= ?
        """, (since,))

        row = cursor.fetchone()
        return dict(row) if row else {}

    def get_agent_breakdown(self, days: int = 30) -> List[Dict]:
        """Get cost breakdown by agent."""
        cursor = self.conn.cursor()
        since = (datetime.now() - timedelta(days=days)).isoformat()

        cursor.execute("""
            SELECT
                agent_name,
                COUNT(*) as session_count,
                COALESCE(SUM(total_tokens), 0) as total_tokens,
                COALESCE(SUM(cost_usd), 0) as total_cost,
                COALESCE(AVG(cost_usd), 0) as avg_cost,
                COALESCE(SUM(message_count), 0) as total_messages
            FROM sessions WHERE start_time >= ?
            GROUP BY agent_name
            ORDER BY total_cost DESC
        """, (since,))

        return [dict(row) for row in cursor.fetchall()]

    def get_model_breakdown(self, days: int = 30) -> List[Dict]:
        """Get cost breakdown by model."""
        cursor = self.conn.cursor()
        since = (datetime.now() - timedelta(days=days)).isoformat()

        cursor.execute("""
            SELECT
                model_id,
                COUNT(*) as session_count,
                COALESCE(SUM(total_tokens), 0) as total_tokens,
                COALESCE(SUM(cost_usd), 0) as total_cost,
                COALESCE(SUM(input_tokens), 0) as input_tokens,
                COALESCE(SUM(output_tokens), 0) as output_tokens
            FROM sessions WHERE start_time >= ?
            GROUP BY model_id
            ORDER BY total_cost DESC
        """, (since,))

        return [dict(row) for row in cursor.fetchall()]

    def get_daily_trend(self, days: int = 30) -> List[Dict]:
        """Get daily cost trend data."""
        cursor = self.conn.cursor()
        since = (datetime.now() - timedelta(days=days)).isoformat()

        cursor.execute("""
            SELECT
                DATE(start_time) as date,
                COUNT(*) as sessions,
                COALESCE(SUM(total_tokens), 0) as tokens,
                COALESCE(SUM(cost_usd), 0) as cost,
                COALESCE(SUM(message_count), 0) as messages
            FROM sessions WHERE start_time >= ?
            GROUP BY DATE(start_time)
            ORDER BY date ASC
        """, (since,))

        return [dict(row) for row in cursor.fetchall()]

    def get_project_breakdown(self, days: int = 30) -> List[Dict]:
        """Get cost breakdown by project."""
        cursor = self.conn.cursor()
        since = (datetime.now() - timedelta(days=days)).isoformat()

        cursor.execute("""
            SELECT
                project_path,
                COUNT(*) as session_count,
                COALESCE(SUM(total_tokens), 0) as total_tokens,
                COALESCE(SUM(cost_usd), 0) as total_cost
            FROM sessions WHERE start_time >= ? AND project_path IS NOT NULL
            GROUP BY project_path
            ORDER BY total_cost DESC
            LIMIT 20
        """, (since,))

        return [dict(row) for row in cursor.fetchall()]

    def get_hourly_distribution(self, days: int = 30) -> List[Dict]:
        """Get usage distribution by hour of day."""
        cursor = self.conn.cursor()
        since = (datetime.now() - timedelta(days=days)).isoformat()

        cursor.execute("""
            SELECT
                CAST(strftime('%H', start_time) AS INTEGER) as hour,
                COUNT(*) as session_count,
                COALESCE(SUM(cost_usd), 0) as total_cost
            FROM sessions WHERE start_time >= ?
            GROUP BY hour
            ORDER BY hour ASC
        """, (since,))

        return [dict(row) for row in cursor.fetchall()]

    def search_sessions(self, keyword: str, limit: int = 50) -> List[Dict]:
        """Search sessions by content keyword."""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT DISTINCT s.* FROM sessions s
            JOIN messages m ON m.session_id = s.id
            WHERE m.content LIKE ?
            ORDER BY s.start_time DESC
            LIMIT ?
        """, (f"%{keyword}%", limit))

        return [dict(row) for row in cursor.fetchall()]

    def set_budget(self, agent_name: str, daily_budget: float = 0.0,
                   monthly_budget: float = 0.0, alert_enabled: bool = True):
        """Set budget configuration for an agent."""
        cursor = self.conn.cursor()
        cursor.execute("""
            INSERT OR REPLACE INTO budget_config
            (agent_name, daily_budget, monthly_budget, alert_enabled, updated_at)
            VALUES (?, ?, ?, ?, datetime('now'))
        """, (agent_name, daily_budget, monthly_budget, int(alert_enabled)))
        self.conn.commit()

    def get_budget(self, agent_name: str) -> Optional[Dict]:
        """Get budget configuration for an agent."""
        cursor = self.conn.cursor()
        cursor.execute(
            "SELECT * FROM budget_config WHERE agent_name = ?",
            (agent_name,)
        )
        row = cursor.fetchone()
        return dict(row) if row else None

    def check_budget_alert(self, agent_name: str) -> Optional[Dict]:
        """Check if budget alert should be triggered."""
        budget = self.get_budget(agent_name)
        if not budget or not budget["alert_enabled"]:
            return None

        today = datetime.now().strftime("%Y-%m-%d")
        month_start = datetime.now().replace(day=1).strftime("%Y-%m-%d")

        alerts = []

        # Check daily budget
        if budget["daily_budget"] > 0:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT COALESCE(SUM(cost_usd), 0) as today_cost
                FROM sessions
                WHERE agent_name = ? AND DATE(start_time) = ?
            """, (agent_name, today))
            row = cursor.fetchone()
            today_cost = dict(row)["today_cost"]
            ratio = today_cost / budget["daily_budget"] if budget["daily_budget"] > 0 else 0

            if ratio >= 1.0:
                alerts.append({"level": "exceeded", "type": "daily",
                               "spent": today_cost, "budget": budget["daily_budget"],
                               "message": f"Daily budget exceeded! ${today_cost:.2f} / ${budget['daily_budget']:.2f}"})
            elif ratio >= 0.9:
                alerts.append({"level": "critical", "type": "daily",
                               "spent": today_cost, "budget": budget["daily_budget"],
                               "message": f"Daily budget critical: ${today_cost:.2f} / ${budget['daily_budget']:.2f} (90%)"})
            elif ratio >= 0.7:
                alerts.append({"level": "warning", "type": "daily",
                               "spent": today_cost, "budget": budget["daily_budget"],
                               "message": f"Daily budget warning: ${today_cost:.2f} / ${budget['daily_budget']:.2f} (70%)"})

        # Check monthly budget
        if budget["monthly_budget"] > 0:
            cursor = self.conn.cursor()
            cursor.execute("""
                SELECT COALESCE(SUM(cost_usd), 0) as month_cost
                FROM sessions
                WHERE agent_name = ? AND DATE(start_time) >= ?
            """, (agent_name, month_start))
            row = cursor.fetchone()
            month_cost = dict(row)["month_cost"]
            ratio = month_cost / budget["monthly_budget"] if budget["monthly_budget"] > 0 else 0

            if ratio >= 1.0:
                alerts.append({"level": "exceeded", "type": "monthly",
                               "spent": month_cost, "budget": budget["monthly_budget"],
                               "message": f"Monthly budget exceeded! ${month_cost:.2f} / ${budget['monthly_budget']:.2f}"})
            elif ratio >= 0.9:
                alerts.append({"level": "critical", "type": "monthly",
                               "spent": month_cost, "budget": budget["monthly_budget"],
                               "message": f"Monthly budget critical: ${month_cost:.2f} / ${budget['monthly_budget']:.2f} (90%)"})
            elif ratio >= 0.7:
                alerts.append({"level": "warning", "type": "monthly",
                               "spent": month_cost, "budget": budget["monthly_budget"],
                               "message": f"Monthly budget warning: ${month_cost:.2f} / ${budget['monthly_budget']:.2f} (70%)"})

        return alerts if alerts else None

    def get_session_count(self) -> int:
        """Get total session count."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT COUNT(*) as cnt FROM sessions")
        return cursor.fetchone()["cnt"]

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()
