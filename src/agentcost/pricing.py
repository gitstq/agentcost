"""
Model pricing data for various AI coding agents.
All prices are per 1K tokens in USD.
"""

# Pricing data: {model_id: {input_cost_per_1k, output_cost_per_1k}}
MODEL_PRICING = {
    # Claude models (Anthropic)
    "claude-sonnet-4-20250514": {"input": 3.0, "output": 15.0, "name": "Claude Sonnet 4"},
    "claude-3-5-sonnet-20241022": {"input": 3.0, "output": 15.0, "name": "Claude 3.5 Sonnet"},
    "claude-3-5-haiku-20241022": {"input": 1.0, "output": 5.0, "name": "Claude 3.5 Haiku"},
    "claude-3-opus-20240229": {"input": 15.0, "output": 75.0, "name": "Claude 3 Opus"},
    "claude-3-haiku-20240307": {"input": 0.25, "output": 1.25, "name": "Claude 3 Haiku"},
    "claude-3-sonnet-20240229": {"input": 3.0, "output": 15.0, "name": "Claude 3 Sonnet"},

    # GPT models (OpenAI)
    "gpt-4o": {"input": 2.5, "output": 10.0, "name": "GPT-4o"},
    "gpt-4o-mini": {"input": 0.15, "output": 0.6, "name": "GPT-4o Mini"},
    "gpt-4-turbo": {"input": 10.0, "output": 30.0, "name": "GPT-4 Turbo"},
    "gpt-4": {"input": 30.0, "output": 60.0, "name": "GPT-4"},
    "gpt-3.5-turbo": {"input": 0.5, "output": 1.5, "name": "GPT-3.5 Turbo"},
    "o1": {"input": 15.0, "output": 60.0, "name": "o1"},
    "o1-mini": {"input": 3.0, "output": 12.0, "name": "o1-mini"},
    "o1-preview": {"input": 15.0, "output": 60.0, "name": "o1-preview"},
    "o3-mini": {"input": 1.1, "output": 4.4, "name": "o3-mini"},
    "codex-mini": {"input": 1.5, "output": 6.0, "name": "Codex Mini"},

    # Gemini models (Google)
    "gemini-2.5-pro": {"input": 1.25, "output": 10.0, "name": "Gemini 2.5 Pro"},
    "gemini-2.5-flash": {"input": 0.15, "output": 0.6, "name": "Gemini 2.5 Flash"},
    "gemini-2.0-flash": {"input": 0.1, "output": 0.4, "name": "Gemini 2.0 Flash"},
    "gemini-1.5-pro": {"input": 1.25, "output": 5.0, "name": "Gemini 1.5 Pro"},
    "gemini-1.5-flash": {"input": 0.075, "output": 0.3, "name": "Gemini 1.5 Flash"},

    # DeepSeek models
    "deepseek-chat": {"input": 0.14, "output": 0.28, "name": "DeepSeek Chat"},
    "deepseek-coder": {"input": 0.14, "output": 0.28, "name": "DeepSeek Coder"},
    "deepseek-reasoner": {"input": 0.55, "output": 2.19, "name": "DeepSeek Reasoner"},
}

# Agent tool to model mapping
AGENT_MODEL_MAP = {
    "claude-code": ["claude-sonnet-4-20250514", "claude-3-5-sonnet-20241022", "claude-3-5-haiku-20241022"],
    "cursor": ["gpt-4o", "gpt-4o-mini", "claude-sonnet-4-20250514", "claude-3-5-sonnet-20241022"],
    "copilot": ["gpt-4o", "gpt-4o-mini", "claude-3-5-sonnet-20241022"],
    "codex": ["codex-mini", "gpt-4o", "o3-mini"],
    "windsurf": ["claude-sonnet-4-20250514", "gpt-4o", "gemini-2.5-pro"],
    "aider": ["claude-sonnet-4-20250514", "gpt-4o", "deepseek-coder"],
    "continue": ["gpt-4o", "claude-3-5-sonnet-20241022", "gemini-2.5-flash"],
}

# Budget alert thresholds
BUDGET_THRESHOLDS = {
    "warning": 0.7,   # Alert at 70% of budget
    "critical": 0.9,  # Alert at 90% of budget
    "exceeded": 1.0,  # Alert at 100% of budget
}


def get_model_pricing(model_id: str) -> dict:
    """Get pricing info for a model, with fuzzy matching."""
    if model_id in MODEL_PRICING:
        return MODEL_PRICING[model_id]
    # Try fuzzy match
    model_lower = model_id.lower()
    for key, val in MODEL_PRICING.items():
        if key in model_lower or model_lower in key:
            return val
    # Default fallback pricing
    return {"input": 3.0, "output": 15.0, "name": model_id}


def calculate_cost(input_tokens: int, output_tokens: int, model_id: str) -> float:
    """Calculate cost for given token usage."""
    pricing = get_model_pricing(model_id)
    input_cost = (input_tokens / 1000) * pricing["input"]
    output_cost = (output_tokens / 1000) * pricing["output"]
    return round(input_cost + output_cost, 6)
