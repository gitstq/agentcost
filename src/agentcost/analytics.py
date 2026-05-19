"""
Analytics engine for AgentCost.
Provides cost forecasting, session quality scoring, and trend analysis.
"""

import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple


class AnalyticsEngine:
    """Advanced analytics for agent usage data."""

    def __init__(self, db):
        self.db = db

    def forecast_cost(self, days: int = 7, forecast_days: int = 7) -> Dict:
        """
        Forecast future cost using linear regression on historical data.
        Returns forecast with confidence indicators.
        """
        daily_trend = self.db.get_daily_trend(days)

        if len(daily_trend) < 3:
            return {
                "method": "insufficient_data",
                "message": "Need at least 3 days of data for forecasting",
                "daily_trend": daily_trend,
            }

        # Extract cost values
        costs = [d["cost"] for d in daily_trend]
        n = len(costs)

        # Linear regression: y = mx + b
        x_mean = (n - 1) / 2
        y_mean = sum(costs) / n

        numerator = sum((i - x_mean) * (costs[i] - y_mean) for i in range(n))
        denominator = sum((i - x_mean) ** 2 for i in range(n))

        if denominator == 0:
            slope = 0
        else:
            slope = numerator / denominator

        intercept = y_mean - slope * x_mean

        # Calculate R-squared
        ss_res = sum((costs[i] - (slope * i + intercept)) ** 2 for i in range(n))
        ss_tot = sum((costs[i] - y_mean) ** 2 for i in range(n))
        r_squared = 1 - (ss_res / ss_tot) if ss_tot > 0 else 0

        # Calculate standard error
        std_error = math.sqrt(ss_res / (n - 2)) if n > 2 else 0

        # Generate forecast
        forecast = []
        for i in range(forecast_days):
            future_x = n + i
            predicted = slope * future_x + intercept
            predicted = max(0, predicted)  # Cost can't be negative
            forecast.append({
                "day_offset": i + 1,
                "predicted_cost": round(predicted, 4),
                "lower_bound": round(max(0, predicted - 1.96 * std_error), 4),
                "upper_bound": round(predicted + 1.96 * std_error, 4),
            })

        # Trend direction
        if slope > 0.1:
            trend = "increasing"
        elif slope < -0.1:
            trend = "decreasing"
        else:
            trend = "stable"

        return {
            "method": "linear_regression",
            "historical_days": n,
            "forecast_days": forecast_days,
            "slope": round(slope, 4),
            "intercept": round(intercept, 4),
            "r_squared": round(r_squared, 4),
            "std_error": round(std_error, 4),
            "trend": trend,
            "avg_daily_cost": round(y_mean, 4),
            "total_historical_cost": round(sum(costs), 4),
            "forecasted_total": round(sum(f["predicted_cost"] for f in forecast), 4),
            "forecast": forecast,
        }

    def score_session_quality(self, session_id: int) -> Dict:
        """
        Score a session's quality based on multiple dimensions.
        Returns a composite score (0-100) with breakdown.
        """
        # Get session data
        cursor = self.db.conn.cursor()
        cursor.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
        session = cursor.fetchone()

        if not session:
            return {"error": "Session not found"}

        session = dict(session)

        # Get messages for this session
        cursor.execute(
            "SELECT * FROM messages WHERE session_id = ? ORDER BY timestamp",
            (session_id,)
        )
        messages = [dict(m) for m in cursor.fetchall()]

        scores = {}

        # 1. Efficiency Score (token usage vs message count)
        msg_count = session["message_count"]
        total_tokens = session["total_tokens"]
        if msg_count > 0:
            tokens_per_msg = total_tokens / msg_count
            # Optimal range: 500-5000 tokens per message
            if 500 <= tokens_per_msg <= 5000:
                scores["efficiency"] = 90
            elif tokens_per_msg < 500:
                scores["efficiency"] = 60
            elif tokens_per_msg <= 10000:
                scores["efficiency"] = 75
            else:
                scores["efficiency"] = 50
        else:
            scores["efficiency"] = 0

        # 2. Cost Efficiency (cost vs tokens)
        cost = session["cost_usd"]
        if total_tokens > 0:
            cost_per_1k = (cost / total_tokens) * 1000
            if cost_per_1k <= 0.5:
                scores["cost_efficiency"] = 95
            elif cost_per_1k <= 2.0:
                scores["cost_efficiency"] = 80
            elif cost_per_1k <= 5.0:
                scores["cost_efficiency"] = 65
            else:
                scores["cost_efficiency"] = 45
        else:
            scores["cost_efficiency"] = 100

        # 3. Interactivity Score (conversation balance)
        if messages:
            user_msgs = sum(1 for m in messages if m["role"] in ("user", "human"))
            assistant_msgs = sum(1 for m in messages if m["role"] in ("assistant", "ai"))
            total = user_msgs + assistant_msgs
            if total > 0:
                balance = 1 - abs(user_msgs - assistant_msgs) / total
                scores["interactivity"] = int(balance * 100)
            else:
                scores["interactivity"] = 50
        else:
            scores["interactivity"] = 50

        # 4. Depth Score (session length and message count)
        if msg_count >= 20:
            scores["depth"] = 90
        elif msg_count >= 10:
            scores["depth"] = 80
        elif msg_count >= 5:
            scores["depth"] = 65
        elif msg_count >= 2:
            scores["depth"] = 50
        else:
            scores["depth"] = 30

        # 5. Token Utilization (output/input ratio)
        inp = session["input_tokens"]
        out = session["output_tokens"]
        if inp > 0:
            ratio = out / inp
            if 0.5 <= ratio <= 3:
                scores["token_utilization"] = 85
            elif ratio < 0.5:
                scores["token_utilization"] = 60
            else:
                scores["token_utilization"] = 70
        else:
            scores["token_utilization"] = 50

        # Calculate composite score (weighted average)
        weights = {
            "efficiency": 0.25,
            "cost_efficiency": 0.25,
            "interactivity": 0.15,
            "depth": 0.15,
            "token_utilization": 0.20,
        }

        composite = sum(scores[k] * weights[k] for k in weights)

        # Grade
        if composite >= 85:
            grade = "A"
        elif composite >= 70:
            grade = "B"
        elif composite >= 55:
            grade = "C"
        else:
            grade = "D"

        return {
            "session_id": session_id,
            "agent": session["agent_name"],
            "model": session["model_id"],
            "composite_score": round(composite, 1),
            "grade": grade,
            "breakdown": scores,
            "weights": weights,
            "details": {
                "messages": msg_count,
                "total_tokens": total_tokens,
                "cost": cost,
                "input_tokens": inp,
                "output_tokens": out,
            },
        }

    def get_top_sessions(self, metric: str = "cost", limit: int = 10,
                         days: int = 30) -> List[Dict]:
        """Get top sessions by a given metric."""
        valid_metrics = {"cost": "cost_usd", "tokens": "total_tokens",
                         "messages": "message_count"}
        col = valid_metrics.get(metric, "cost_usd")

        cursor = self.db.conn.cursor()
        since = (datetime.now() - timedelta(days=days)).isoformat()

        cursor.execute(
            f"SELECT * FROM sessions WHERE start_time >= ? ORDER BY {col} DESC LIMIT ?",
            (since, limit)
        )

        return [dict(row) for row in cursor.fetchall()]

    def get_usage_summary(self, days: int = 30) -> Dict:
        """Get a comprehensive usage summary."""
        stats = self.db.get_total_stats(days)
        agent_breakdown = self.db.get_agent_breakdown(days)
        model_breakdown = self.db.get_model_breakdown(days)
        forecast = self.forecast_cost(days, 7)

        # Peak usage day
        daily = self.db.get_daily_trend(days)
        peak_day = max(daily, key=lambda x: x.get("cost", 0)) if daily else None

        # Most used model
        most_used_model = max(model_breakdown, key=lambda x: x.get("total_cost", 0)) if model_breakdown else None

        return {
            "period": f"Last {days} days",
            "total_cost": stats.get("total_cost", 0),
            "total_tokens": stats.get("total_tokens", 0),
            "total_sessions": stats.get("total_sessions", 0),
            "avg_daily_cost": stats.get("total_cost", 0) / max(days, 1),
            "peak_day": peak_day,
            "most_used_model": most_used_model,
            "cost_trend": forecast.get("trend", "unknown"),
            "forecast_7day": forecast.get("forecasted_total", 0),
            "active_agents": len(agent_breakdown),
        }
