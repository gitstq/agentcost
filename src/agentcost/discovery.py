"""
Session discovery and parsing for various AI coding agents.
Supports: Claude Code, Cursor, Copilot, Aider, Windsurf, Continue, Codex CLI
"""

import json
import os
import re
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional, Any


class SessionParser:
    """Base parser for agent session data."""

    AGENT_NAME = "unknown"
    DATA_DIRS = []

    def discover_sessions(self) -> List[Dict[str, Any]]:
        """Discover and parse all available sessions."""
        sessions = []
        for data_dir in self.DATA_DIRS:
            expanded = os.path.expanduser(data_dir)
            if os.path.exists(expanded):
                sessions.extend(self._parse_directory(expanded))
        return sessions

    def _parse_directory(self, path: str) -> List[Dict[str, Any]]:
        """Parse session data from a directory. Override in subclasses."""
        return []

    def _extract_project_name(self, path: Optional[str]) -> Optional[str]:
        """Extract project name from a file path."""
        if not path:
            return None
        parts = path.replace("\\", "/").split("/")
        # Look for common project indicators
        for i, part in enumerate(parts):
            if part in (".git", "src", "project", "workspace", "code"):
                if i > 0:
                    return parts[i - 1]
        return parts[-1] if parts else None


class ClaudeCodeParser(SessionParser):
    """Parser for Claude Code (claude.ai/claude-code) sessions."""

    AGENT_NAME = "claude-code"
    DATA_DIRS = [
        "~/.claude/projects",
        "~/.claude",
    ]

    def _parse_directory(self, path: str) -> List[Dict[str, Any]]:
        sessions = []
        base = Path(path)

        # Claude Code stores projects with JSONL session files
        for project_dir in base.glob("*/"):
            if not project_dir.is_dir():
                continue
            project_path = project_dir.name

            # Look for JSONL conversation files
            for jsonl_file in project_dir.glob("*.jsonl"):
                try:
                    session = self._parse_jsonl_file(jsonl_file, project_path)
                    if session:
                        sessions.append(session)
                except (json.JSONDecodeError, IOError):
                    continue

            # Also check for subdirectories with session files
            for subdir in project_dir.glob("**/*.jsonl"):
                try:
                    session = self._parse_jsonl_file(subdir, project_path)
                    if session:
                        sessions.append(session)
                except (json.JSONDecodeError, IOError):
                    continue

        return sessions

    def _parse_jsonl_file(self, file_path: Path, project_path: str) -> Optional[Dict]:
        """Parse a Claude Code JSONL session file."""
        messages = []
        total_input = 0
        total_output = 0
        model_id = None
        first_time = None
        last_time = None

        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue

                # Extract model info
                if "model" in entry and entry["model"]:
                    model_id = entry["model"]

                # Extract timestamp
                ts = entry.get("timestamp") or entry.get("createdAt") or entry.get("time")
                if ts:
                    if first_time is None:
                        first_time = ts
                    last_time = ts

                # Extract token usage
                usage = entry.get("usage", {})
                if isinstance(usage, dict):
                    total_input += usage.get("input_tokens", 0)
                    total_output += usage.get("output_tokens", 0)

                # Count messages
                role = entry.get("role") or entry.get("type", "")
                if role in ("user", "assistant", "human", "ai"):
                    messages.append({
                        "role": role,
                        "content": entry.get("content", entry.get("text", ""))[:500],
                    })

        if not messages:
            return None

        session_id = file_path.stem

        return {
            "agent_name": self.AGENT_NAME,
            "session_id": session_id,
            "project_path": project_path,
            "model_id": model_id or "claude-sonnet-4-20250514",
            "start_time": first_time,
            "end_time": last_time,
            "input_tokens": total_input,
            "output_tokens": total_output,
            "total_tokens": total_input + total_output,
            "message_count": len(messages),
            "status": "completed",
            "metadata": {"source_file": str(file_path)},
        }


class CursorParser(SessionParser):
    """Parser for Cursor IDE sessions."""

    AGENT_NAME = "cursor"
    DATA_DIRS = [
        "~/.cursor",
        os.path.join(os.environ.get("APPDATA", ""), "Cursor"),
        "~/Library/Application Support/Cursor",
    ]

    def _parse_directory(self, path: str) -> List[Dict[str, Any]]:
        sessions = []
        base = Path(path)

        # Cursor stores conversation data in various locations
        for pattern in ["**/conversations/*.json", "**/sessions/*.json",
                        "**/history/*.json", "**/cline_*.json"]:
            for json_file in base.glob(pattern):
                try:
                    session = self._parse_cursor_file(json_file)
                    if session:
                        sessions.append(session)
                except (json.JSONDecodeError, IOError):
                    continue

        # Also check for Cline/Aider data within Cursor
        for pattern in ["**/cline*/**/*.json", "**/aider*/**/*.json"]:
            for json_file in base.glob(pattern):
                try:
                    session = self._parse_cursor_file(json_file)
                    if session:
                        sessions.append(session)
                except (json.JSONDecodeError, IOError):
                    continue

        return sessions

    def _parse_cursor_file(self, file_path: Path) -> Optional[Dict]:
        """Parse a Cursor session/conversation file."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                data = json.load(f)
        except (json.JSONDecodeError, IOError):
            return None

        # Handle both single object and array formats
        items = data if isinstance(data, list) else [data]

        total_input = 0
        total_output = 0
        model_id = None
        messages = []
        first_time = None
        last_time = None

        for item in items:
            if not isinstance(item, dict):
                continue

            # Extract model
            m = item.get("model") or item.get("modelId") or item.get("modelSlug")
            if m:
                model_id = m

            # Extract timestamps
            ts = item.get("timestamp") or item.get("createdAt") or item.get("time")
            if ts:
                if first_time is None:
                    first_time = ts
                last_time = ts

            # Extract usage
            usage = item.get("usage", {})
            if isinstance(usage, dict):
                total_input += usage.get("input_tokens", usage.get("promptTokens", 0))
                total_output += usage.get("output_tokens", usage.get("completionTokens", 0))

            # Count messages
            role = item.get("role") or item.get("type", "")
            if role:
                messages.append({"role": role})

        if not messages:
            return None

        return {
            "agent_name": self.AGENT_NAME,
            "session_id": file_path.stem,
            "project_path": self._extract_project_name(str(file_path)),
            "model_id": model_id or "gpt-4o",
            "start_time": first_time,
            "end_time": last_time,
            "input_tokens": total_input,
            "output_tokens": total_output,
            "total_tokens": total_input + total_output,
            "message_count": len(messages),
            "status": "completed",
            "metadata": {"source_file": str(file_path)},
        }


class CopilotParser(SessionParser):
    """Parser for GitHub Copilot sessions."""

    AGENT_NAME = "copilot"
    DATA_DIRS = [
        "~/.config/github-copilot",
        os.path.join(os.environ.get("APPDATA", ""), "GitHub Copilot"),
        "~/Library/Application Support/github-copilot",
    ]

    def _parse_directory(self, path: str) -> List[Dict[str, Any]]:
        sessions = []
        base = Path(path)

        for pattern in ["**/*.json", "**/*.jsonl"]:
            for f in base.glob(pattern):
                try:
                    with open(f, "r", encoding="utf-8", errors="ignore") as fh:
                        content = fh.read(100)  # Peek at content
                        if "copilot" in content.lower() or "completion" in content.lower():
                            session = self._parse_copilot_file(f)
                            if session:
                                sessions.append(session)
                except (IOError, OSError):
                    continue

        return sessions

    def _parse_copilot_file(self, file_path: Path) -> Optional[Dict]:
        """Parse a Copilot session file."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                data = json.load(f)
        except (json.JSONDecodeError, IOError):
            return None

        items = data if isinstance(data, list) else [data]
        total_input = 0
        total_output = 0
        messages = []

        for item in items:
            if not isinstance(item, dict):
                continue
            usage = item.get("usage", {})
            if isinstance(usage, dict):
                total_input += usage.get("input_tokens", usage.get("promptTokens", 0))
                total_output += usage.get("output_tokens", usage.get("completionTokens", 0))
            if item.get("role") or item.get("type"):
                messages.append({})

        if not messages:
            return None

        return {
            "agent_name": self.AGENT_NAME,
            "session_id": file_path.stem,
            "project_path": self._extract_project_name(str(file_path)),
            "model_id": "gpt-4o",
            "start_time": None,
            "end_time": None,
            "input_tokens": total_input,
            "output_tokens": total_output,
            "total_tokens": total_input + total_output,
            "message_count": len(messages),
            "status": "completed",
            "metadata": {"source_file": str(file_path)},
        }


class AiderParser(SessionParser):
    """Parser for Aider sessions."""

    AGENT_NAME = "aider"
    DATA_DIRS = [
        "~/.aider",
        ".aider",
    ]

    def _parse_directory(self, path: str) -> List[Dict[str, Any]]:
        sessions = []
        base = Path(path)

        # Aider stores chat history in .aider.chat.history.md and JSON files
        for pattern in ["**/*.json", "**/*.jsonl"]:
            for f in base.glob(pattern):
                try:
                    session = self._parse_aider_file(f)
                    if session:
                        sessions.append(session)
                except (json.JSONDecodeError, IOError):
                    continue

        # Also check for .aider.chat.history.md files
        for md_file in base.glob("**/*.md"):
            try:
                session = self._parse_aider_md(md_file)
                if session:
                    sessions.append(session)
            except IOError:
                continue

        return sessions

    def _parse_aider_file(self, file_path: Path) -> Optional[Dict]:
        """Parse an Aider JSON session file."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                data = json.load(f)
        except (json.JSONDecodeError, IOError):
            return None

        items = data if isinstance(data, list) else [data]
        total_input = 0
        total_output = 0
        model_id = None
        messages = []

        for item in items:
            if not isinstance(item, dict):
                continue
            model_id = item.get("model") or model_id
            usage = item.get("usage", {})
            if isinstance(usage, dict):
                total_input += usage.get("input_tokens", 0)
                total_output += usage.get("output_tokens", 0)
            if item.get("role"):
                messages.append({})

        if not messages:
            return None

        return {
            "agent_name": self.AGENT_NAME,
            "session_id": file_path.stem,
            "project_path": self._extract_project_name(str(file_path)),
            "model_id": model_id or "claude-sonnet-4-20250514",
            "start_time": None,
            "end_time": None,
            "input_tokens": total_input,
            "output_tokens": total_output,
            "total_tokens": total_input + total_output,
            "message_count": len(messages),
            "status": "completed",
            "metadata": {"source_file": str(file_path)},
        }

    def _parse_aider_md(self, file_path: Path) -> Optional[Dict]:
        """Parse Aider markdown chat history."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
        except IOError:
            return None

        # Count message-like blocks in markdown
        lines = [l.strip() for l in content.split("\n") if l.strip()]
        if len(lines) < 2:
            return None

        # Estimate tokens (rough: ~4 chars per token)
        estimated_tokens = len(content) // 4

        return {
            "agent_name": self.AGENT_NAME,
            "session_id": file_path.stem,
            "project_path": self._extract_project_name(str(file_path)),
            "model_id": "claude-sonnet-4-20250514",
            "start_time": None,
            "end_time": None,
            "input_tokens": estimated_tokens // 2,
            "output_tokens": estimated_tokens // 2,
            "total_tokens": estimated_tokens,
            "message_count": len(lines) // 3,  # Rough estimate
            "status": "completed",
            "metadata": {"source_file": str(file_path), "format": "markdown"},
        }


class WindsurfParser(SessionParser):
    """Parser for Windsurf (Codeium) sessions."""

    AGENT_NAME = "windsurf"
    DATA_DIRS = [
        "~/.windsurf",
        os.path.join(os.environ.get("APPDATA", ""), "Windsurf"),
        "~/Library/Application Support/Windsurf",
    ]

    def _parse_directory(self, path: str) -> List[Dict[str, Any]]:
        sessions = []
        base = Path(path)

        for pattern in ["**/*.json", "**/*.jsonl"]:
            for f in base.glob(pattern):
                try:
                    with open(f, "r", encoding="utf-8", errors="ignore") as fh:
                        content = fh.read(200)
                        if any(kw in content.lower() for kw in
                               ["cascade", "windsurf", "codeium", "completion"]):
                            session = self._parse_generic_file(f)
                            if session:
                                sessions.append(session)
                except (IOError, OSError):
                    continue

        return sessions

    def _parse_generic_file(self, file_path: Path) -> Optional[Dict]:
        """Parse a generic JSON session file."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                data = json.load(f)
        except (json.JSONDecodeError, IOError):
            return None

        items = data if isinstance(data, list) else [data]
        total_input = 0
        total_output = 0
        model_id = None
        messages = []

        for item in items:
            if not isinstance(item, dict):
                continue
            model_id = item.get("model") or item.get("modelId") or model_id
            usage = item.get("usage", {})
            if isinstance(usage, dict):
                total_input += usage.get("input_tokens", usage.get("promptTokens", 0))
                total_output += usage.get("output_tokens", usage.get("completionTokens", 0))
            if item.get("role") or item.get("type"):
                messages.append({})

        if not messages:
            return None

        return {
            "agent_name": self.AGENT_NAME,
            "session_id": file_path.stem,
            "project_path": self._extract_project_name(str(file_path)),
            "model_id": model_id or "claude-sonnet-4-20250514",
            "start_time": None,
            "end_time": None,
            "input_tokens": total_input,
            "output_tokens": total_output,
            "total_tokens": total_input + total_output,
            "message_count": len(messages),
            "status": "completed",
            "metadata": {"source_file": str(file_path)},
        }


class ContinueParser(SessionParser):
    """Parser for Continue dev sessions."""

    AGENT_NAME = "continue"
    DATA_DIRS = [
        "~/.continue",
        os.path.join(os.environ.get("APPDATA", ""), "Continue"),
        "~/Library/Application Support/Continue",
    ]

    def _parse_directory(self, path: str) -> List[Dict[str, Any]]:
        sessions = []
        base = Path(path)

        for pattern in ["**/*.json", "**/*.jsonl", "**/sessions/**"]:
            for f in base.glob(pattern):
                if f.is_file():
                    try:
                        session = self._parse_generic_file(f)
                        if session:
                            sessions.append(session)
                    except (json.JSONDecodeError, IOError):
                        continue

        return sessions

    def _parse_generic_file(self, file_path: Path) -> Optional[Dict]:
        """Parse a generic JSON session file."""
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                data = json.load(f)
        except (json.JSONDecodeError, IOError):
            return None

        items = data if isinstance(data, list) else [data]
        total_input = 0
        total_output = 0
        model_id = None
        messages = []

        for item in items:
            if not isinstance(item, dict):
                continue
            model_id = item.get("model") or model_id
            usage = item.get("usage", {})
            if isinstance(usage, dict):
                total_input += usage.get("input_tokens", 0)
                total_output += usage.get("output_tokens", 0)
            if item.get("role"):
                messages.append({})

        if not messages:
            return None

        return {
            "agent_name": self.AGENT_NAME,
            "session_id": file_path.stem,
            "project_path": self._extract_project_name(str(file_path)),
            "model_id": model_id or "gpt-4o",
            "start_time": None,
            "end_time": None,
            "input_tokens": total_input,
            "output_tokens": total_output,
            "total_tokens": total_input + total_output,
            "message_count": len(messages),
            "status": "completed",
            "metadata": {"source_file": str(file_path)},
        }


# Registry of all parsers
PARSERS = {
    "claude-code": ClaudeCodeParser,
    "cursor": CursorParser,
    "copilot": CopilotParser,
    "aider": AiderParser,
    "windsurf": WindsurfParser,
    "continue": ContinueParser,
}


def discover_all_sessions(agent_filter: Optional[str] = None) -> List[Dict]:
    """Discover sessions from all supported agents."""
    all_sessions = []

    for name, parser_cls in PARSERS.items():
        if agent_filter and name != agent_filter:
            continue
        try:
            parser = parser_cls()
            sessions = parser.discover_sessions()
            all_sessions.extend(sessions)
        except Exception:
            continue

    return all_sessions
