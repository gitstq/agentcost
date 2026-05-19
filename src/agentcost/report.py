"""
Report generator for AgentCost.
Supports Markdown, JSON, and CSV export formats.
"""

import csv
import io
import json
import os
from datetime import datetime
from typing import Dict, List, Any, Optional


class ReportGenerator:
    """Generate analysis reports in multiple formats."""

    def __init__(self, db):
        self.db = db

    def generate_markdown(self, days: int = 30, agent_name: Optional[str] = None) -> str:
        """Generate a Markdown format report."""
        stats = self.db.get_total_stats(days)
        agent_breakdown = self.db.get_agent_breakdown(days)
        model_breakdown = self.db.get_model_breakdown(days)
        daily_trend = self.db.get_daily_trend(days)
        project_breakdown = self.db.get_project_breakdown(days)
        hourly_dist = self.db.get_hourly_distribution(days)

        # Budget alerts
        budget_alerts = []
        if agent_name:
            alerts = self.db.check_budget_alert(agent_name)
            if alerts:
                budget_alerts = alerts
        else:
            for agent in agent_breakdown:
                alerts = self.db.check_budget_alert(agent["agent_name"])
                if alerts:
                    budget_alerts.extend(alerts)

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        lines = [
            f"# 📊 AgentCost Analysis Report",
            f"",
            f"> Generated: {now} | Period: Last {days} days",
            f"",
        ]

        # Budget alerts section
        if budget_alerts:
            lines.append("---")
            lines.append("## 🚨 Budget Alerts")
            lines.append("")
            for alert in budget_alerts:
                icon = {"exceeded": "🔴", "critical": "🟠", "warning": "🟡"}.get(
                    alert["level"], "⚪"
                )
                lines.append(f"- {icon} **[{alert['level'].upper()}]** {alert['message']}")
            lines.append("")

        # Overview
        lines.append("---")
        lines.append("## 📈 Overview")
        lines.append("")
        lines.append(f"| Metric | Value |")
        lines.append(f"|--------|-------|")
        lines.append(f"| Total Sessions | **{stats.get('total_sessions', 0):,}** |")
        lines.append(f"| Total Messages | **{stats.get('total_messages', 0):,}** |")
        lines.append(f"| Total Input Tokens | **{stats.get('total_input_tokens', 0):,}** |")
        lines.append(f"| Total Output Tokens | **{stats.get('total_output_tokens', 0):,}** |")
        lines.append(f"| Total Tokens | **{stats.get('total_tokens', 0):,}** |")
        lines.append(f"| 💰 Total Cost | **${stats.get('total_cost', 0):.4f}** |")
        lines.append(f"| Avg Cost/Session | **${stats.get('avg_cost_per_session', 0):.4f}** |")
        lines.append(f"| Avg Tokens/Session | **{stats.get('avg_tokens_per_session', 0):,}** |")
        lines.append(f"| Active Agents | **{stats.get('agent_count', 0)}** |")
        lines.append(f"| Models Used | **{stats.get('model_count', 0)}** |")
        lines.append("")

        # Agent breakdown
        if agent_breakdown:
            lines.append("---")
            lines.append("## 🤖 Cost by Agent")
            lines.append("")
            lines.append("| Agent | Sessions | Tokens | Cost | Avg Cost | Messages |")
            lines.append("|-------|----------|--------|------|----------|----------|")
            for agent in agent_breakdown:
                lines.append(
                    f"| {agent['agent_name']} | {agent['session_count']:,} | "
                    f"{agent['total_tokens']:,} | ${agent['total_cost']:.4f} | "
                    f"${agent['avg_cost']:.4f} | {agent['total_messages']:,} |"
                )
            lines.append("")

        # Model breakdown
        if model_breakdown:
            lines.append("---")
            lines.append("## 🧠 Cost by Model")
            lines.append("")
            lines.append("| Model | Sessions | Input Tokens | Output Tokens | Cost |")
            lines.append("|-------|----------|-------------|--------------|------|")
            for model in model_breakdown:
                lines.append(
                    f"| {model['model_id'] or 'unknown'} | {model['session_count']:,} | "
                    f"{model['input_tokens']:,} | {model['output_tokens']:,} | "
                    f"${model['total_cost']:.4f} |"
                )
            lines.append("")

        # Project breakdown
        if project_breakdown:
            lines.append("---")
            lines.append("## 📁 Cost by Project")
            lines.append("")
            lines.append("| Project | Sessions | Tokens | Cost |")
            lines.append("|---------|----------|--------|------|")
            for proj in project_breakdown[:15]:
                name = proj['project_path'] or 'unknown'
                if len(name) > 40:
                    name = "..." + name[-37:]
                lines.append(
                    f"| `{name}` | {proj['session_count']:,} | "
                    f"{proj['total_tokens']:,} | ${proj['total_cost']:.4f} |"
                )
            lines.append("")

        # Daily trend
        if daily_trend:
            lines.append("---")
            lines.append("## 📅 Daily Trend")
            lines.append("")
            lines.append("| Date | Sessions | Tokens | Cost | Messages |")
            lines.append("|------|----------|--------|------|----------|")
            for day in daily_trend:
                lines.append(
                    f"| {day['date']} | {day['sessions']} | "
                    f"{day['tokens']:,} | ${day['cost']:.4f} | {day['messages']:,} |"
                )
            lines.append("")

            # Sparkline-style cost bar
            lines.append("### Cost Trend (visual)")
            lines.append("")
            if daily_trend:
                max_cost = max(d["cost"] for d in daily_trend) or 1
                for day in daily_trend:
                    bar_len = int((day["cost"] / max_cost) * 30)
                    bar = "█" * bar_len + "░" * (30 - bar_len)
                    lines.append(f"| {day['date']} | {bar} ${day['cost']:.2f} |")
                lines.append("")

        # Hourly distribution
        if hourly_dist:
            lines.append("---")
            lines.append("## ⏰ Usage by Hour")
            lines.append("")
            lines.append("| Hour | Sessions | Cost | Activity |")
            lines.append("|------|----------|------|----------|")
            max_sessions = max(h["session_count"] for h in hourly_dist) or 1
            for h in hourly_dist:
                bar_len = int((h["session_count"] / max_sessions) * 20)
                bar = "▓" * bar_len + "░" * (20 - bar_len)
                lines.append(
                    f"| {h['hour']:02d}:00 | {h['session_count']} | "
                    f"${h['total_cost']:.2f} | {bar} |"
                )
            lines.append("")

        # Cost optimization tips
        lines.append("---")
        lines.append("## 💡 Cost Optimization Tips")
        lines.append("")
        tips = self._generate_tips(stats, agent_breakdown, model_breakdown)
        for tip in tips:
            lines.append(f"- {tip}")
        lines.append("")

        lines.append("---")
        lines.append(f"*Report generated by [AgentCost](https://github.com/gitstq/agentcost) v1.0.0*")
        lines.append("")

        return "\n".join(lines)

    def generate_json(self, days: int = 30) -> str:
        """Generate a JSON format report."""
        stats = self.db.get_total_stats(days)
        agent_breakdown = self.db.get_agent_breakdown(days)
        model_breakdown = self.db.get_model_breakdown(days)
        daily_trend = self.db.get_daily_trend(days)
        project_breakdown = self.db.get_project_breakdown(days)
        hourly_dist = self.db.get_hourly_distribution(days)

        report = {
            "generated_at": datetime.now().isoformat(),
            "period_days": days,
            "summary": stats,
            "by_agent": agent_breakdown,
            "by_model": model_breakdown,
            "daily_trend": daily_trend,
            "by_project": project_breakdown,
            "hourly_distribution": hourly_dist,
            "optimization_tips": self._generate_tips(stats, agent_breakdown, model_breakdown),
        }

        return json.dumps(report, indent=2, ensure_ascii=False, default=str)

    def generate_csv(self, days: int = 30) -> str:
        """Generate a CSV format report with daily data."""
        daily_trend = self.db.get_daily_trend(days)
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(["Date", "Sessions", "Tokens", "Cost (USD)", "Messages"])

        for day in daily_trend:
            writer.writerow([
                day["date"],
                day["sessions"],
                day["tokens"],
                f"{day['cost']:.4f}",
                day["messages"],
            ])

        return output.getvalue()

    def _generate_tips(self, stats: Dict, agent_breakdown: List[Dict],
                       model_breakdown: List[Dict]) -> List[str]:
        """Generate cost optimization tips based on usage data."""
        tips = []

        total_cost = stats.get("total_cost", 0)
        total_tokens = stats.get("total_tokens", 0)

        if total_cost == 0:
            tips.append("💡 No usage data found. Start using AI coding agents to see optimization tips!")
            return tips

        # Check for expensive models
        if model_breakdown:
            expensive = [m for m in model_breakdown if m.get("total_cost", 0) > 0]
            if len(expensive) > 1:
                cheapest = min(expensive, key=lambda x: x.get("total_cost", 0))
                tips.append(
                    f"💰 Consider routing more tasks to **{cheapest['model_id']}** "
                    f"(${cheapest['total_cost']:.2f}) for cost savings on simpler tasks"
                )

            # Check output/input ratio
            for model in model_breakdown:
                inp = model.get("input_tokens", 0)
                out = model.get("output_tokens", 0)
                if inp > 0 and out > inp * 5:
                    tips.append(
                        f"⚠️ **{model['model_id']}** has high output/input ratio "
                        f"({out/inp:.1f}x). Consider using smaller context windows"
                    )

        # Check session patterns
        avg_cost = stats.get("avg_cost_per_session", 0)
        if avg_cost > 5:
            tips.append(
                f"📊 Average session cost is **${avg_cost:.2f}**. "
                f"Consider breaking complex tasks into smaller, focused sessions"
            )

        # Agent-specific tips
        if agent_breakdown:
            top_agent = max(agent_breakdown, key=lambda x: x.get("total_cost", 0))
            tips.append(
                f"🎯 **{top_agent['agent_name']}** accounts for "
                f"${top_agent['total_cost']:.2f} ({top_agent['total_cost']/total_cost*100:.0f}% of total). "
                f"Review if all sessions are productive"
            )

        tips.append("🔄 Regularly review and clean up idle sessions to maintain accurate cost tracking")
        tips.append("📈 Set up budget alerts with `agentcost budget set <agent> --daily <amount>` to avoid overspending")

        return tips

    def save_report(self, format_type: str, days: int = 30,
                    output_path: Optional[str] = None,
                    agent_name: Optional[str] = None) -> str:
        """Save report to file."""
        if format_type == "markdown" or format_type == "md":
            content = self.generate_markdown(days, agent_name)
            ext = "md"
        elif format_type == "json":
            content = self.generate_json(days)
            ext = "json"
        elif format_type == "csv":
            content = self.generate_csv(days)
            ext = "csv"
        else:
            raise ValueError(f"Unsupported format: {format_type}")

        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"agentcost_report_{timestamp}.{ext}"

        os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else ".", exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(content)

        return os.path.abspath(output_path)
