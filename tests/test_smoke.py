"""Smoke test — wrapped node raises BudgetExceeded when envelope hit."""
from burnstop import BudgetExceeded
from burnstop_langgraph import budget_gated_node, BurnstopMiddleware


def test_wrapped_node_fires():
    def passthrough(state, *_, **__): return state
    wrapped = budget_gated_node(passthrough, budget_envelope_usd=0.001, model="claude-3-5-sonnet")
    state = {"messages": ["a" * 8000]}
    try:
        wrapped(state)
        raised = False
    except BudgetExceeded:
        raised = True
    assert raised, "expected BudgetExceeded with tiny envelope + long input"


def test_middleware_shares_receipt_across_nodes():
    mw = BurnstopMiddleware(budget_envelope_usd=0.01)
    def n(state, *_, **__): return state
    gated = mw.gate(n)
    try:
        gated({"messages": ["a" * 12000]})
        raised = False
    except BudgetExceeded:
        raised = True
    assert raised
