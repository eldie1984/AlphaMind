from utils.schemas import TradingState
from utils.logger import get_logger

logger = get_logger("error_node")


def error_node(state: TradingState) -> dict:
    """Error handler: gracefully report accumulated errors."""
    logger.error(
        "error_node_reached",
        extra={"error_count": len(state.get("errors", [])), "task_id": state["task_id"]},
    )

    errors = state.get("errors", ["Unknown error in pipeline"])
    report = "# ⚠️ CrytptoBros — Pipeline Error\n\n"
    report += "The following errors occurred:\n\n"
    report += "\n".join(f"- `{e}`" for e in errors)
    report += "\n\nPlease check your API keys, database connection, and input."

    return {"final_report": report, "status": "error", "step": state["step"] + 1}
