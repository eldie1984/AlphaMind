from tools.coingecko_tool import fetch_price, fetch_history
from tools.news_tool import fetch_news
from utils.schemas import TradingState
from utils.logger import get_logger

logger = get_logger("executor_node")

DISPATCH = {
    "fetch_price": fetch_price,
    "fetch_history": fetch_history,
    "fetch_news": fetch_news,
}


def dispatch_subtask(subtask: dict) -> dict:
    """Dispatch a subtask to the appropriate tool."""
    tool_fn = DISPATCH.get(subtask["type"])
    if not tool_fn:
        return {
            "subtask_id": subtask["id"],
            "type": subtask["type"],
            "error": f"Unknown type: {subtask['type']}",
        }
    try:
        result = tool_fn(**subtask["params"])
        return {
            "subtask_id": subtask["id"],
            "type": subtask["type"],
            "data": result,
        }
    except Exception as e:
        return {
            "subtask_id": subtask["id"],
            "type": subtask["type"],
            "error": str(e),
        }


def executor_node(state: TradingState) -> dict:
    """Executor agent: processes one subtask per invocation."""
    pending = [t for t in state["subtasks"] if not t.get("completed")]

    if not pending:
        logger.info(
            "executor_complete",
            extra={"task_id": state["task_id"], "total_subtasks": len(state["subtasks"])},
        )
        return {"status": "success", "step": state["step"] + 1}

    subtask = pending[0]
    logger.info(
        "executing_subtask",
        extra={
            "task_id": state["task_id"],
            "subtask_type": subtask["type"],
            "subtask_id": subtask["id"],
        },
    )

    result = dispatch_subtask(subtask)

    updated_subtasks = [
        {**t, "completed": True, "result": result} if t["id"] == subtask["id"] else t
        for t in state["subtasks"]
    ]
    updated_results = (state.get("execution_results") or []) + [result]

    has_error = "error" in result
    logger.info(
        "subtask_done",
        extra={
            "subtask_id": subtask["id"],
            "has_error": has_error,
        },
    )

    return {
        "subtasks": updated_subtasks,
        "execution_results": updated_results,
        "status": "success",
        "step": state["step"] + 1,
    }
