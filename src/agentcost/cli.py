"""
CLI entry point for AgentCost.
Zero external dependencies - uses only Python standard library.
"""

import argparse
import os
import sys
import json
from datetime import datetime

# Add src to path for development
src_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
if os.path.exists(src_dir):
    sys.path.insert(0, src_dir)

from agentcost import __version__
from agentcost.database import Database
from agentcost.discovery import discover_all_sessions, PARSERS
from agentcost.pricing import MODEL_PRICING, calculate_cost, AGENT_MODEL_MAP
from agentcost.report import ReportGenerator
from agentcost.analytics import AnalyticsEngine


# ─── Terminal Colors ───────────────────────────────────────────────────────────

class Colors:
    """ANSI color codes for terminal output."""
    RESET = "\033[0m"
    BOLD = "\033[1m"
    DIM = "\033[2m"
    RED = "\033[91m"
    GREEN = "\033[92m"
    YELLOW = "\033[93m"
    BLUE = "\033[94m"
    MAGENTA = "\033[95m"
    CYAN = "\033[96m"
    WHITE = "\033[97m"

    @classmethod
    def style(cls, text: str, *styles) -> str:
        """Apply styles to text."""
        codes = "".join(getattr(cls, s.upper(), "") for s in styles)
        return f"{codes}{text}{cls.RESET}"


# ─── Helper Functions ──────────────────────────────────────────────────────────

def print_banner():
    """Print AgentCost banner."""
    banner = f"""
{Colors.CYAN}{Colors.BOLD}╔══════════════════════════════════════════════════╗
║                                              ║
║   💰 AgentCost v{__version__}                        ║
║   AI Coding Agent Cost Tracking Engine        ║
║                                              ║
╚══════════════════════════════════════════════════╝{Colors.RESET}
"""
    print(banner)


def print_table(headers: list, rows: list, col_widths: list = None):
    """Print a formatted table in terminal."""
    if not rows:
        print(Colors.DIM + "  No data available." + Colors.RESET)
        return

    if not col_widths:
        col_widths = [max(len(str(h)), max(len(str(r[i])) for r in rows))
                      for i, h in enumerate(headers)]

    # Header
    header_line = " | ".join(
        Colors.BOLD + str(h).ljust(col_widths[i]) + Colors.RESET
        for i, h in enumerate(headers)
    )
    separator = "-+-".join("-" * w for w in col_widths)

    print(f"  {header_line}")
    print(f"  {separator}")

    # Rows
    for row in rows:
        line = " | ".join(
            str(row[i]).ljust(col_widths[i]) if i < len(row) else ""
            for i in range(len(headers))
        )
        print(f"  {line}")


def format_number(n) -> str:
    """Format large numbers with commas."""
    try:
        return f"{int(n):,}"
    except (ValueError, TypeError):
        return str(n)


def format_cost(cost) -> str:
    """Format cost with dollar sign."""
    try:
        return f"${float(cost):.4f}"
    except (ValueError, TypeError):
        return str(cost)


# ─── Command Handlers ──────────────────────────────────────────────────────────

def cmd_scan(args):
    """Scan and index AI agent sessions."""
    print(Colors.CYAN + Colors.BOLD + "🔍 Scanning for AI agent sessions..." + Colors.RESET)
    print()

    agent_filter = args.agent if hasattr(args, 'agent') and args.agent else None
    sessions = discover_all_sessions(agent_filter)

    if not sessions:
        print(Colors.YELLOW + "  ⚠ No sessions found." + Colors.RESET)
        print()
        print("  Supported agents and their data directories:")
        for name, parser_cls in PARSERS.items():
            print(f"    • {Colors.GREEN}{name}{Colors.RESET}: {', '.join(parser_cls.DATA_DIRS)}")
        print()
        print("  Make sure your AI coding agent has been used at least once.")
        return

    # Group by agent
    by_agent = {}
    for s in sessions:
        agent = s["agent_name"]
        by_agent.setdefault(agent, []).append(s)

    print(f"  {Colors.GREEN}✓{Colors.RESET} Found {Colors.BOLD}{len(sessions)}{Colors.RESET} sessions across "
          f"{Colors.BOLD}{len(by_agent)}{Colors.RESET} agents")
    print()

    for agent_name, agent_sessions in sorted(by_agent.items()):
        total_tokens = sum(s["total_tokens"] for s in agent_sessions)
        total_cost = sum(
            calculate_cost(s["input_tokens"], s["output_tokens"], s.get("model_id", ""))
            for s in agent_sessions
        )
        print(f"  {Colors.BOLD}{agent_name}{Colors.RESET}: "
              f"{len(agent_sessions)} sessions, "
              f"{format_number(total_tokens)} tokens, "
              f"{format_cost(total_cost)}")

    # Store in database
    if not args.dry_run:
        print()
        print(Colors.CYAN + "  💾 Storing in database..." + Colors.RESET)
        db = Database(args.db if hasattr(args, 'db') else None)
        for session in sessions:
            cost = calculate_cost(
                session["input_tokens"], session["output_tokens"],
                session.get("model_id", "")
            )
            session["cost_usd"] = cost
            db.insert_session(session)
        print(f"  {Colors.GREEN}✓{Colors.RESET} {len(sessions)} sessions indexed successfully")
        db.close()

    print()


def cmd_stats(args):
    """Show cost statistics."""
    db = Database(args.db if hasattr(args, 'db') else None)
    days = args.days if hasattr(args, 'days') else 30
    agent_name = args.agent if hasattr(args, 'agent') and args.agent else None

    stats = db.get_total_stats(days)
    agent_breakdown = db.get_agent_breakdown(days)
    model_breakdown = db.get_model_breakdown(days)

    print()
    print(Colors.CYAN + Colors.BOLD + f"📊 Cost Statistics (Last {days} days)" + Colors.RESET)
    print()

    if stats.get("total_sessions", 0) == 0:
        print(Colors.DIM + "  No session data found. Run 'agentcost scan' first." + Colors.RESET)
        db.close()
        return

    # Summary
    print(f"  {Colors.BOLD}Overview{Colors.RESET}")
    print(f"  ┌─────────────────────────────────────────┐")
    print(f"  │ Sessions:      {format_number(stats.get('total_sessions', 0)):>15}          │")
    print(f"  │ Messages:      {format_number(stats.get('total_messages', 0)):>15}          │")
    print(f"  │ Input Tokens:  {format_number(stats.get('total_input_tokens', 0)):>15}          │")
    print(f"  │ Output Tokens: {format_number(stats.get('total_output_tokens', 0)):>15}          │")
    print(f"  │ Total Tokens:  {format_number(stats.get('total_tokens', 0)):>15}          │")
    print(f"  │ {Colors.GREEN}{Colors.BOLD}Total Cost:    {format_cost(stats.get('total_cost', 0)):>15}{Colors.RESET}          │")
    print(f"  │ Avg/Session:   {format_cost(stats.get('avg_cost_per_session', 0)):>15}          │")
    print(f"  │ Active Agents: {stats.get('agent_count', 0):>15}          │")
    print(f"  └─────────────────────────────────────────┘")
    print()

    # Agent breakdown
    if agent_breakdown:
        print(f"  {Colors.BOLD}Cost by Agent{Colors.RESET}")
        headers = ["Agent", "Sessions", "Tokens", "Cost", "Avg Cost"]
        rows = []
        for a in agent_breakdown:
            rows.append([
                a["agent_name"],
                format_number(a["session_count"]),
                format_number(a["total_tokens"]),
                format_cost(a["total_cost"]),
                format_cost(a["avg_cost"]),
            ])
        print_table(headers, rows)
        print()

    # Model breakdown
    if model_breakdown:
        print(f"  {Colors.BOLD}Cost by Model{Colors.RESET}")
        headers = ["Model", "Sessions", "Input", "Output", "Cost"]
        rows = []
        for m in model_breakdown:
            rows.append([
                (m["model_id"] or "unknown")[:25],
                format_number(m["session_count"]),
                format_number(m["input_tokens"]),
                format_number(m["output_tokens"]),
                format_cost(m["total_cost"]),
            ])
        print_table(headers, rows)
        print()

    db.close()


def cmd_report(args):
    """Generate and export reports."""
    db = Database(args.db if hasattr(args, 'db') else None)
    days = args.days if hasattr(args, 'days') else 30
    fmt = args.format if hasattr(args, 'format') else "markdown"
    output = args.output if hasattr(args, 'output') and args.output else None
    agent_name = args.agent if hasattr(args, 'agent') and args.agent else None

    print()
    print(Colors.CYAN + Colors.BOLD + f"📝 Generating {fmt.upper()} report..." + Colors.RESET)
    print()

    gen = ReportGenerator(db)

    if output:
        path = gen.save_report(fmt, days, output, agent_name)
        print(f"  {Colors.GREEN}✓{Colors.RESET} Report saved to: {Colors.BOLD}{path}{Colors.RESET}")
    else:
        if fmt in ("markdown", "md"):
            content = gen.generate_markdown(days, agent_name)
            print(content)
        elif fmt == "json":
            content = gen.generate_json(days)
            print(content)
        elif fmt == "csv":
            content = gen.generate_csv(days)
            print(content)

    print()
    db.close()


def cmd_forecast(args):
    """Forecast future costs."""
    db = Database(args.db if hasattr(args, 'db') else None)
    days = args.days if hasattr(args, 'days') else 14
    forecast_days = args.forecast if hasattr(args, 'forecast') else 7

    print()
    print(Colors.CYAN + Colors.BOLD + f"🔮 Cost Forecast" + Colors.RESET)
    print()

    engine = AnalyticsEngine(db)
    result = engine.forecast_cost(days, forecast_days)

    if result.get("method") == "insufficient_data":
        print(Colors.YELLOW + f"  ⚠ {result['message']}" + Colors.RESET)
        db.close()
        return

    print(f"  Based on {Colors.BOLD}{result['historical_days']}{Colors.RESET} days of data:")
    print(f"  • Avg daily cost: {Colors.GREEN}{format_cost(result['avg_daily_cost'])}{Colors.RESET}")
    print(f"  • Total historical: {format_cost(result['total_historical_cost'])}")
    print(f"  • Trend: {Colors.BOLD}{result['trend'].upper()}{Colors.RESET}")
    print(f"  • R² fit: {result['r_squared']:.3f}")
    print()
    print(f"  {Colors.BOLD}7-Day Forecast:{Colors.RESET}")

    headers = ["Day", "Predicted Cost", "Lower Bound", "Upper Bound"]
    rows = []
    for f in result["forecast"]:
        rows.append([
            f"Day +{f['day_offset']}",
            format_cost(f["predicted_cost"]),
            format_cost(f["lower_bound"]),
            format_cost(f["upper_bound"]),
        ])
    print_table(headers, rows)

    total_fc = result["forecasted_total"]
    print(f"\n  {Colors.BOLD}Forecasted 7-day total: {Colors.GREEN}{format_cost(total_fc)}{Colors.RESET}")
    print()
    db.close()


def cmd_budget(args):
    """Manage budget alerts."""
    db = Database(args.db if hasattr(args, 'db') else None)

    if args.action == "set":
        agent = args.agent
        daily = args.daily if hasattr(args, 'daily') else 0
        monthly = args.monthly if hasattr(args, 'monthly') else 0

        db.set_budget(agent, daily, monthly)
        print()
        print(Colors.GREEN + f"  ✓ Budget set for {Colors.BOLD}{agent}{Colors.RESET}")
        if daily > 0:
            print(f"    Daily limit: {format_cost(daily)}")
        if monthly > 0:
            print(f"    Monthly limit: {format_cost(monthly)}")
        print()

    elif args.action == "check":
        agent = args.agent if hasattr(args, 'agent') else None
        if agent:
            alerts = db.check_budget_alert(agent)
            if alerts:
                print()
                for alert in alerts:
                    icon = {"exceeded": "🔴", "critical": "🟠", "warning": "🟡"}.get(
                        alert["level"], "⚪"
                    )
                    print(f"  {icon} {Colors.BOLD}{alert['level'].upper()}{Colors.RESET}: {alert['message']}")
                print()
            else:
                print()
                print(Colors.GREEN + f"  ✓ No budget alerts for {agent}" + Colors.RESET)
                print()
        else:
            # Check all agents with budgets
            cursor = db.conn.cursor()
            cursor.execute("SELECT agent_name FROM budget_config")
            agents = [row["agent_name"] for row in cursor.fetchall()]
            if not agents:
                print()
                print(Colors.DIM + "  No budgets configured. Use 'agentcost budget set <agent>'" + Colors.RESET)
                print()
            else:
                print()
                for agent_name in agents:
                    alerts = db.check_budget_alert(agent_name)
                    if alerts:
                        for alert in alerts:
                            icon = {"exceeded": "🔴", "critical": "🟠", "warning": "🟡"}.get(
                                alert["level"], "⚪"
                            )
                            print(f"  {icon} [{agent_name}] {alert['message']}")
                    else:
                        print(f"  {Colors.GREEN}✓{Colors.RESET} [{agent_name}] Within budget")
                print()

    elif args.action == "list":
        cursor = db.conn.cursor()
        cursor.execute("SELECT * FROM budget_config ORDER BY agent_name")
        budgets = [dict(row) for row in cursor.fetchall()]

        if not budgets:
            print()
            print(Colors.DIM + "  No budgets configured." + Colors.RESET)
            print()
        else:
            print()
            headers = ["Agent", "Daily Budget", "Monthly Budget", "Alerts"]
            rows = []
            for b in budgets:
                rows.append([
                    b["agent_name"],
                    format_cost(b["daily_budget"]) if b["daily_budget"] > 0 else "—",
                    format_cost(b["monthly_budget"]) if b["monthly_budget"] > 0 else "—",
                    "ON" if b["alert_enabled"] else "OFF",
                ])
            print_table(headers, rows)
            print()

    db.close()


def cmd_pricing(args):
    """Show model pricing information."""
    print()
    print(Colors.CYAN + Colors.BOLD + "💰 Supported Model Pricing (per 1K tokens)" + Colors.RESET)
    print()

    headers = ["Model", "Name", "Input ($)", "Output ($)"]
    rows = []
    for model_id, pricing in MODEL_PRICING.items():
        rows.append([
            model_id[:30],
            pricing["name"][:25],
            f"${pricing['input']:.2f}",
            f"${pricing['output']:.2f}",
        ])
    print_table(headers, rows)
    print()


def cmd_agents(args):
    """List supported agents."""
    print()
    print(Colors.CYAN + Colors.BOLD + "🤖 Supported AI Coding Agents" + Colors.RESET)
    print()

    headers = ["Agent", "Data Directories", "Default Models"]
    rows = []
    for name, parser_cls in PARSERS.items():
        dirs = ", ".join(os.path.basename(d.replace("~", "")) for d in parser_cls.DATA_DIRS)
        models = ", ".join(AGENT_MODEL_MAP.get(name, [])[:3])
        rows.append([name, dirs[:40], models[:40]])
    print_table(headers, rows)
    print()


def cmd_version(args):
    """Show version information."""
    print()
    print(f"  {Colors.BOLD}AgentCost{Colors.RESET} v{__version__}")
    print(f"  Python {sys.version.split()[0]}")
    print(f"  Zero external dependencies")
    print()


# ─── Main Entry Point ──────────────────────────────────────────────────────────

def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="agentcost",
        description="💰 AgentCost - Lightweight AI Coding Agent Session Analysis & Cost Tracking Engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  agentcost scan                    # Scan and index all agent sessions
  agentcost scan --agent claude-code  # Scan only Claude Code sessions
  agentcost stats --days 7          # Show stats for last 7 days
  agentcost report --format md      # Generate Markdown report
  agentcost report --format json -o report.json  # Export JSON report
  agentcost forecast                # Forecast next 7 days cost
  agentcost budget set cursor --daily 5.0 --monthly 50.0
  agentcost budget check            # Check all budget alerts
  agentcost pricing                 # Show model pricing
        """
    )

    parser.add_argument("-v", "--version", action="version", version=f"AgentCost v{__version__}")
    parser.add_argument("--db", help="Custom database path", default=None)

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # scan
    scan_parser = subparsers.add_parser("scan", help="Scan and index AI agent sessions")
    scan_parser.add_argument("--agent", help="Filter by agent name")
    scan_parser.add_argument("--dry-run", action="store_true", help="Scan without storing")

    # stats
    stats_parser = subparsers.add_parser("stats", help="Show cost statistics")
    stats_parser.add_argument("--days", type=int, default=30, help="Number of days")
    stats_parser.add_argument("--agent", help="Filter by agent name")

    # report
    report_parser = subparsers.add_parser("report", help="Generate analysis report")
    report_parser.add_argument("--format", choices=["markdown", "md", "json", "csv"],
                               default="markdown", help="Report format")
    report_parser.add_argument("--days", type=int, default=30, help="Number of days")
    report_parser.add_argument("-o", "--output", help="Output file path")
    report_parser.add_argument("--agent", help="Filter by agent name")

    # forecast
    forecast_parser = subparsers.add_parser("forecast", help="Forecast future costs")
    forecast_parser.add_argument("--days", type=int, default=14, help="Historical days")
    forecast_parser.add_argument("--forecast", type=int, default=7, help="Forecast days")

    # budget
    budget_parser = subparsers.add_parser("budget", help="Manage budget alerts")
    budget_sub = budget_parser.add_subparsers(dest="action")

    budget_set = budget_sub.add_parser("set", help="Set budget for an agent")
    budget_set.add_argument("agent", help="Agent name")
    budget_set.add_argument("--daily", type=float, default=0, help="Daily budget (USD)")
    budget_set.add_argument("--monthly", type=float, default=0, help="Monthly budget (USD)")

    budget_check = budget_sub.add_parser("check", help="Check budget alerts")
    budget_check.add_argument("--agent", help="Agent name (optional)")

    budget_list = budget_sub.add_parser("list", help="List all budgets")

    # pricing
    subparsers.add_parser("pricing", help="Show model pricing")

    # agents
    subparsers.add_parser("agents", help="List supported agents")

    args = parser.parse_args()

    if not args.command:
        print_banner()
        parser.print_help()
        return

    # Route to command handler
    handlers = {
        "scan": cmd_scan,
        "stats": cmd_stats,
        "report": cmd_report,
        "forecast": cmd_forecast,
        "budget": cmd_budget,
        "pricing": cmd_pricing,
        "agents": cmd_agents,
    }

    handler = handlers.get(args.command)
    if handler:
        handler(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
