# burnstop-langgraph

> LangGraph adapter for [burnstop](https://github.com/santicalderon/burnstop) — pre-flight budget gate per graph step.

```bash
pip install burnstop-langgraph
```

```python
from langgraph.graph import StateGraph
from burnstop_langgraph import budget_gated_node

graph = StateGraph(MyState)
graph.add_node("research", budget_gated_node(my_research_node, budget_envelope_usd=5.00))
graph.add_node("summary",  budget_gated_node(my_summary_node, budget_envelope_usd=5.00))
# raises burnstop.BudgetExceeded inside any wrapped node if envelope hit
```

For shared receipt across nodes:

```python
from burnstop_langgraph import BurnstopMiddleware

mw = BurnstopMiddleware(budget_envelope_usd=10.00)
graph.add_node("a", mw.gate(node_a))
graph.add_node("b", mw.gate(node_b))
# total budget envelope applies across both nodes; first to overflow raises
```

## Why

LangGraph already exposes `max_steps` but $-budget is orthogonal to step count — a single
step can call an expensive tool. The four documented runaway incidents (Replit, LangChain
A2A $47K, LangGraph weekend $4.2K, PocketOS) all share the missing-USD-envelope shape.
This wrapper composes with LangGraph's existing step-count limits as defense-in-depth.

MIT licensed.
