import json
import os
import time
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
from utils.schemas import TradingState, TradingSignal
from utils.logger import get_logger

logger = get_logger("forecaster_node")

FORECASTER_PROMPT = """You are a quantitative cryptocurrency trading analyst.

You will receive:
1. The user's current portfolio (symbol, quantity held, average buy price)
2. Current market prices for each asset
3. 30-day price history summary (trend direction, volatility, % change)
4. Recent news and sentiment for each asset

Your task: For each asset, produce a trading recommendation.

Rules:
- BUY: if trend is positive, sentiment is bullish, and there is upside potential
- SELL: if trend is negative, sentiment is bearish, or significant profit-taking opportunity
- HOLD: if signals are mixed or unclear
- quantity for BUY must not result in total position > 2x current holding
- quantity for SELL must not exceed current holding quantity
- Provide rationale of 1-2 sentences per asset

Respond ONLY with a valid JSON array of signal objects. No preamble.

Signal object schema:
{
  "symbol": "BTC",
  "current_price": 67500.0,
  "avg_buy_price": 42000.0,
  "pnl_pct": 60.7,
  "signal": "HOLD",
  "quantity": 0,
  "confidence": "MEDIUM",
  "rationale": "Price consolidating near ATH. Mixed sentiment.",
  "price_target": null,
  "stop_loss": null
}"""


def build_context(state: TradingState) -> str:
    """Build a human-readable context string for the forecaster."""
    holdings_info = []
    for h in state["holdings"]:
        holdings_info.append(
            f"- {h['symbol']}: {h['quantity']} units, avg buy price: ${h['avg_buy_price']}"
        )

    results_info = []
    for r in state.get("execution_results", []):
        results_info.append(f"\n{json.dumps(r, indent=2)}")

    return f"""Current Holdings:
{chr(10).join(holdings_info)}

Execution Results (prices, history, news):
{chr(10).join(results_info)}"""


def forecaster_node(state: TradingState) -> dict:
    """Forecaster agent: generates BUY/SELL/HOLD signals."""
    logger.info(
        "forecaster_entry",
        extra={"task_id": state["task_id"], "step": state["step"]},
    )

    llm = ChatGoogleGenerativeAI(
        model=os.getenv("GOOGLE_MODEL", "gemini-1.5-flash"),
        temperature=0,
        api_key=os.getenv("GOOGLE_API_KEY"),
    )

    context = build_context(state)

    try:
        # Retry logic for rate limits
        max_retries = 3
        for attempt in range(max_retries):
            try:
                response = llm.invoke(
                    [
                        SystemMessage(content=FORECASTER_PROMPT),
                        HumanMessage(content=context),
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

        signals_raw = json.loads(content)

        signals: list[TradingSignal] = []
        for sig in signals_raw:
            signals.append(
                {
                    "symbol": sig["symbol"],
                    "current_price": sig["current_price"],
                    "avg_buy_price": sig["avg_buy_price"],
                    "pnl_pct": sig["pnl_pct"],
                    "signal": sig["signal"],
                    "quantity": sig.get("quantity", 0),
                    "confidence": sig.get("confidence", "MEDIUM"),
                    "rationale": sig.get("rationale", ""),
                    "price_target": sig.get("price_target"),
                    "stop_loss": sig.get("stop_loss"),
                }
            )

        logger.info(
            "signals_ready",
            extra={
                "signal_count": len(signals),
                "tokens_input": response.response_metadata.get("usage", {}).get(
                    "prompt_tokens", 0
                ),
                "tokens_output": response.response_metadata.get("usage", {}).get(
                    "completion_tokens", 0
                ),
            },
        )

        return {
            "trading_signals": signals,
            "status": "success",
            "step": state["step"] + 1,
        }

    except json.JSONDecodeError as e:
        logger.error("forecaster_json_error", extra={"error": str(e)})
        return {
            "status": "error",
            "errors": state.get("errors", [])
            + [f"Forecaster JSON error: {str(e)}"],
            "step": state["step"] + 1,
        }
    except Exception as e:
        logger.error("forecaster_failure", extra={"error": str(e)})
        return {
            "status": "error",
            "errors": state.get("errors", []) + [f"Forecaster error: {str(e)}"],
            "step": state["step"] + 1,
        }
