import json
import uuid
import os
import time
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
from utils.schemas import TradingState
from utils.logger import get_logger

logger = get_logger("planner_node")

SYSTEM_PROMPT = """You are a cryptocurrency trading analyst assistant.
Given a portfolio of holdings, generate a JSON list of analysis subtasks needed to produce a trading recommendation.

Each subtask must have:
- id: unique string
- type: one of ["fetch_price", "fetch_history", "fetch_news"]
- params: dict of parameters (e.g., {"symbols": ["bitcoin","ethereum"]} or {"symbol": "bitcoin", "days": 30} or {"query": "Bitcoin price trend sentiment"})
- completed: false

Always include:
1. One fetch_price subtask covering ALL symbols
2. One fetch_history per symbol (30 days)
3. One fetch_news per symbol

Respond ONLY with a valid JSON array. No preamble."""


def planner_node(state: TradingState) -> dict:
    """Planner agent: decomposes portfolio analysis into subtasks."""
    logger.info("entry", extra={"task_id": state["task_id"], "step": state["step"]})

    llm = ChatGoogleGenerativeAI(
        model=os.getenv("GOOGLE_MODEL", "gemini-1.5-flash"),
        temperature=0,
        api_key=os.getenv("GOOGLE_API_KEY"),
    )

    symbols = [h["symbol"] for h in state["holdings"]]
    coingecko_ids = [h["coingecko_id"] for h in state["holdings"]]

    try:
        # Retry logic for rate limits
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = llm.invoke(
                    [
                        SystemMessage(content=SYSTEM_PROMPT),
                        HumanMessage(
                            content=f"Portfolio holdings: {json.dumps(state['holdings'])}\nSymbols: {symbols}"
                        ),
                    ]
                )
                break
            except Exception as e:
                if "503" in str(e) or "UNAVAILABLE" in str(e):
                    if attempt < max_retries - 1:
                        wait_time = 5 * (attempt + 1)
                        logger.warning(
                            "rate_limit_hit",
                            extra={"attempt": attempt + 1, "wait_seconds": wait_time},
                        )
                        time.sleep(wait_time)
                    else:
                        raise
                else:
                    raise

        # Handle Gemini's list response format
        content = response.content
        if isinstance(content, list):
            # Gemini returns [{type: 'text', text: '...', extras: {...}}]
            content = content[0]['text'] if isinstance(content[0], dict) else content[0]

        subtasks = json.loads(content)

        subtasks_with_ids = [
            {
                "id": t.get("id", str(uuid.uuid4())),
                "type": t["type"],
                "params": t["params"],
                "completed": False,
                "result": None,
            }
            for t in subtasks
        ]

        logger.info(
            "plan_ready",
            extra={
                "subtask_count": len(subtasks_with_ids),
                "tokens_input": response.response_metadata.get("usage", {}).get(
                    "prompt_tokens", 0
                ),
                "tokens_output": response.response_metadata.get("usage", {}).get(
                    "completion_tokens", 0
                ),
            },
        )

        return {
            "subtasks": subtasks_with_ids,
            "status": "success",
            "step": state["step"] + 1,
        }

    except json.JSONDecodeError as e:
        logger.error("planner_json_error", extra={"error": str(e)})
        return {
            "status": "error",
            "errors": state.get("errors", []) + [f"Planner JSON error: {str(e)}"],
            "step": state["step"] + 1,
        }
    except Exception as e:
        logger.error("planner_failure", extra={"error": str(e)})
        return {
            "status": "error",
            "errors": state.get("errors", []) + [f"Planner error: {str(e)}"],
            "step": state["step"] + 1,
        }
