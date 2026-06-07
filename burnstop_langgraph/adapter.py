"""LangGraph node wrapper that enforces a burnstop budget gate per step."""
from __future__ import annotations
from typing import Any, Callable
from burnstop import Receipt, BudgetExceeded

__all__ = ["budget_gated_node", "BurnstopMiddleware"]


def budget_gated_node(node_fn: Callable, *, budget_envelope_usd: float = 5.00,
                      model: str = "claude-3-5-sonnet") -> Callable:
    """Wrap a LangGraph node so each invocation is budget-gated.

    Each call to the wrapped node:
      1. checks the burnstop Receipt envelope before running
      2. lets the node execute
      3. records observed token usage if state contains it

    Raises BudgetExceeded if envelope is hit. Compose at the StateGraph level:

        graph.add_node("my_node", budget_gated_node(my_node, budget_envelope_usd=5.00))
    """
    receipt = Receipt(budget_envelope_usd=budget_envelope_usd, model=model)

    def wrapped(state: dict, *args, **kwargs) -> dict:
        # rough input estimation from state messages
        msgs = state.get("messages", []) if isinstance(state, dict) else []
        in_chars = sum(len(getattr(m, "content", "") if hasattr(m, "content") else str(m)) for m in msgs)
        receipt.check(input_tokens=in_chars // 4, max_output=1024)
        result = node_fn(state, *args, **kwargs)
        # record actual if usage surfaced in state delta
        usage = (result.get("token_usage") if isinstance(result, dict) else None) or {}
        if usage:
            receipt.record(actual_response_body={"usage": usage})
        return result

    wrapped.receipt = receipt
    return wrapped


class BurnstopMiddleware:
    """Receipt-shared middleware for graphs with multiple nodes."""

    def __init__(self, budget_envelope_usd: float = 5.00, model: str = "claude-3-5-sonnet"):
        self.receipt = Receipt(budget_envelope_usd=budget_envelope_usd, model=model)

    def gate(self, node_fn: Callable) -> Callable:
        def wrapped(state: dict, *args, **kwargs):
            msgs = state.get("messages", []) if isinstance(state, dict) else []
            in_chars = sum(len(getattr(m, "content", "") if hasattr(m, "content") else str(m)) for m in msgs)
            self.receipt.check(input_tokens=in_chars // 4, max_output=1024)
            return node_fn(state, *args, **kwargs)
        return wrapped

    @property
    def spent_usd(self) -> float:
        return self.receipt.spent_usd
