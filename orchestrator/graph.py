from langgraph.graph import StateGraph, END
from agents.planner_agent import planner_node
from agents.executor_agent import executor_node
from agents.forecaster_agent import forecaster_node
from agents.reporter_agent import reporter_node
from agents.error_agent import error_node
from utils.schemas import TradingState
from utils.logger import get_logger

logger = get_logger("orchestrator")


def route_after_planner(state: TradingState) -> str:
    """Route after planner: success → executor, error → error handler."""
    if state["status"] == "error":
        return "error_node"
    return "executor_node"


def route_after_executor(state: TradingState) -> str:
    """Route after executor: more subtasks → loop, all done → forecaster."""
    if state["status"] == "error":
        return "error_node"
    pending = [t for t in state["subtasks"] if not t.get("completed")]
    if pending:
        return "executor_node"
    return "forecaster_node"


def route_after_forecaster(state: TradingState) -> str:
    """Route after forecaster: success → reporter, error → error handler."""
    if state["status"] == "error":
        return "error_node"
    return "reporter_node"


def build_graph():
    """Build and compile the LangGraph state graph."""
    graph = StateGraph(TradingState)

    graph.add_node("planner_node", planner_node)
    graph.add_node("executor_node", executor_node)
    graph.add_node("forecaster_node", forecaster_node)
    graph.add_node("reporter_node", reporter_node)
    graph.add_node("error_node", error_node)

    graph.set_entry_point("planner_node")

    graph.add_conditional_edges("planner_node", route_after_planner)
    graph.add_conditional_edges("executor_node", route_after_executor)
    graph.add_conditional_edges("forecaster_node", route_after_forecaster)

    graph.add_edge("reporter_node", END)
    graph.add_edge("error_node", END)

    logger.info("graph_built", extra={"nodes": 5, "edges": 6})
    return graph.compile()
