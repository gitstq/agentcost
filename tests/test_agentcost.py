"""Unit tests for AgentCost."""

import json
import os
import sys
import tempfile
import unittest

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

from agentcost.database import Database
from agentcost.pricing import calculate_cost, get_model_pricing, MODEL_PRICING
from agentcost.report import ReportGenerator
from agentcost.analytics import AnalyticsEngine


class TestPricing(unittest.TestCase):
    """Test pricing calculations."""

    def test_get_model_pricing_known(self):
        """Test getting pricing for known models."""
        pricing = get_model_pricing("claude-sonnet-4-20250514")
        self.assertEqual(pricing["input"], 3.0)
        self.assertEqual(pricing["output"], 15.0)

    def test_get_model_pricing_unknown(self):
        """Test fallback for unknown models."""
        pricing = get_model_pricing("unknown-model-xyz")
        self.assertIn("input", pricing)
        self.assertIn("output", pricing)

    def test_calculate_cost_claude(self):
        """Test cost calculation for Claude."""
        cost = calculate_cost(1000, 500, "claude-sonnet-4-20250514")
        # (1000/1000)*3.0 + (500/1000)*15.0 = 3.0 + 7.5 = 10.5
        self.assertAlmostEqual(cost, 10.5, places=4)

    def test_calculate_cost_gpt4o(self):
        """Test cost calculation for GPT-4o."""
        cost = calculate_cost(2000, 1000, "gpt-4o")
        # (2000/1000)*2.5 + (1000/1000)*10.0 = 5.0 + 10.0 = 15.0
        self.assertAlmostEqual(cost, 15.0, places=4)

    def test_calculate_cost_zero(self):
        """Test cost calculation with zero tokens."""
        cost = calculate_cost(0, 0, "claude-sonnet-4-20250514")
        self.assertAlmostEqual(cost, 0.0, places=4)

    def test_all_models_have_required_fields(self):
        """Test all models have required pricing fields."""
        for model_id, pricing in MODEL_PRICING.items():
            self.assertIn("input", pricing, f"Missing 'input' for {model_id}")
            self.assertIn("output", pricing, f"Missing 'output' for {model_id}")
            self.assertIn("name", pricing, f"Missing 'name' for {model_id}")
            self.assertIsInstance(pricing["input"], (int, float))
            self.assertIsInstance(pricing["output"], (int, float))


class TestDatabase(unittest.TestCase):
    """Test database operations."""

    def setUp(self):
        """Create a temporary database for testing."""
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        self.db = Database(self.db_path)

    def tearDown(self):
        """Clean up temporary database."""
        self.db.close()
        os.close(self.db_fd)
        os.unlink(self.db_path)

    def test_insert_and_get_session(self):
        """Test inserting and retrieving a session."""
        session = {
            "agent_name": "claude-code",
            "session_id": "test-session-1",
            "project_path": "/home/user/project",
            "model_id": "claude-sonnet-4-20250514",
            "start_time": "2026-05-19T10:00:00",
            "end_time": "2026-05-19T11:00:00",
            "input_tokens": 5000,
            "output_tokens": 3000,
            "total_tokens": 8000,
            "cost_usd": 60.0,
            "message_count": 15,
            "status": "completed",
        }
        sid = self.db.insert_session(session)
        self.assertIsNotNone(sid)

        sessions = self.db.get_sessions(agent_name="claude-code")
        self.assertEqual(len(sessions), 1)
        self.assertEqual(sessions[0]["session_id"], "test-session-1")

    def test_get_total_stats(self):
        """Test getting total statistics."""
        # Insert test sessions
        for i in range(3):
            self.db.insert_session({
                "agent_name": "cursor",
                "session_id": f"session-{i}",
                "input_tokens": 1000 * (i + 1),
                "output_tokens": 500 * (i + 1),
                "total_tokens": 1500 * (i + 1),
                "cost_usd": 10.0 * (i + 1),
                "message_count": 5 * (i + 1),
                "start_time": "2026-05-19T10:00:00",
            })

        stats = self.db.get_total_stats(30)
        self.assertEqual(stats["total_sessions"], 3)
        self.assertEqual(stats["total_messages"], 30)

    def test_agent_breakdown(self):
        """Test agent breakdown."""
        self.db.insert_session({
            "agent_name": "claude-code",
            "session_id": "s1",
            "total_tokens": 1000,
            "cost_usd": 5.0,
            "message_count": 10,
            "start_time": "2026-05-19T10:00:00",
        })
        self.db.insert_session({
            "agent_name": "cursor",
            "session_id": "s2",
            "total_tokens": 2000,
            "cost_usd": 10.0,
            "message_count": 20,
            "start_time": "2026-05-19T10:00:00",
        })

        breakdown = self.db.get_agent_breakdown(30)
        self.assertEqual(len(breakdown), 2)

    def test_budget_set_and_check(self):
        """Test budget setting and alert checking."""
        self.db.insert_session({
            "agent_name": "claude-code",
            "session_id": "s1",
            "cost_usd": 8.0,
            "start_time": "2026-05-19T10:00:00",
        })

        self.db.set_budget("claude-code", daily_budget=10.0)
        budget = self.db.get_budget("claude-code")
        self.assertEqual(budget["daily_budget"], 10.0)

        alerts = self.db.check_budget_alert("claude-code")
        self.assertIsNotNone(alerts)
        self.assertTrue(any(a["level"] == "warning" for a in alerts))

    def test_insert_message(self):
        """Test message insertion."""
        self.db.insert_session({
            "agent_name": "claude-code",
            "session_id": "s1",
            "start_time": "2026-05-19T10:00:00",
        })

        msg_id = self.db.insert_message({
            "session_id": 1,
            "role": "user",
            "content": "Hello, can you help me?",
            "timestamp": "2026-05-19T10:00:00",
        })
        self.assertIsNotNone(msg_id)


class TestReportGenerator(unittest.TestCase):
    """Test report generation."""

    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        self.db = Database(self.db_path)
        self.gen = ReportGenerator(self.db)

        # Insert test data
        for i in range(5):
            self.db.insert_session({
                "agent_name": "claude-code",
                "session_id": f"cc-{i}",
                "project_path": f"/projects/project-{i % 2}",
                "model_id": "claude-sonnet-4-20250514",
                "input_tokens": 2000 * (i + 1),
                "output_tokens": 1000 * (i + 1),
                "total_tokens": 3000 * (i + 1),
                "cost_usd": 21.0 * (i + 1),
                "message_count": 10 * (i + 1),
                "start_time": f"2026-05-{10 + i}T10:00:00",
            })

    def tearDown(self):
        self.db.close()
        os.close(self.db_fd)
        os.unlink(self.db_path)

    def test_markdown_report(self):
        """Test Markdown report generation."""
        report = self.gen.generate_markdown(30)
        self.assertIn("AgentCost", report)
        self.assertIn("Overview", report)
        self.assertIn("claude-code", report)

    def test_json_report(self):
        """Test JSON report generation."""
        report = self.gen.generate_json(30)
        data = json.loads(report)
        self.assertIn("summary", data)
        self.assertIn("by_agent", data)
        self.assertEqual(data["period_days"], 30)

    def test_csv_report(self):
        """Test CSV report generation."""
        report = self.gen.generate_csv(30)
        self.assertIn("Date", report)
        self.assertIn("Sessions", report)
        self.assertIn("Cost", report)


class TestAnalytics(unittest.TestCase):
    """Test analytics engine."""

    def setUp(self):
        self.db_fd, self.db_path = tempfile.mkstemp(suffix=".db")
        self.db = Database(self.db_path)
        self.engine = AnalyticsEngine(self.db)

        # Insert test data with daily pattern
        for i in range(7):
            self.db.insert_session({
                "agent_name": "claude-code",
                "session_id": f"daily-{i}",
                "total_tokens": 5000 + i * 1000,
                "cost_usd": 10.0 + i * 2.0,
                "message_count": 10,
                "start_time": f"2026-05-{12 + i}T10:00:00",
            })

    def tearDown(self):
        self.db.close()
        os.close(self.db_fd)
        os.unlink(self.db_path)

    def test_forecast(self):
        """Test cost forecasting."""
        result = self.engine.forecast_cost(7, 7)
        self.assertIn("forecast", result)
        self.assertEqual(len(result["forecast"]), 7)
        self.assertIn("trend", result)

    def test_usage_summary(self):
        """Test usage summary."""
        summary = self.engine.get_usage_summary(30)
        self.assertIn("total_cost", summary)
        self.assertIn("cost_trend", summary)
        self.assertGreater(summary["total_sessions"], 0)


if __name__ == "__main__":
    unittest.main()
