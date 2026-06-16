from datetime import datetime, timezone
from utils.schemas import TradingState
from utils.logger import get_logger

logger = get_logger("reporter_node")


def reporter_node(state: TradingState) -> dict:
    """Reporter agent: formats the trading brief as Markdown."""
    logger.info(
        "reporter_entry", extra={"task_id": state["task_id"], "step": state["step"]}
    )

    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")

    lines = [
        "# 📊 CrytptoBros Trading Brief",
        f"**Task ID:** {state['task_id']} | **Generated:** {timestamp}",
        "",
        "## Portfolio Summary",
        "",
        "| Symbol | Held | Avg Buy | Current Price | P&L |",
        "|--------|------|---------|---------------|-----|",
    ]

    for signal in state.get("trading_signals", []):
        pnl_str = f"+{signal['pnl_pct']:.1f}%" if signal["pnl_pct"] >= 0 else f"{signal['pnl_pct']:.1f}%"
        lines.append(
            f"| {signal['symbol']} | {signal['quantity']} | ${signal['avg_buy_price']:,.0f} | ${signal['current_price']:,.0f} | {pnl_str} |"
        )

    lines.append("")
    lines.append("## Trading Signals")
    lines.append("")

    for signal in state.get("trading_signals", []):
        signal_icon = {
            "BUY": "🟢",
            "SELL": "🔴",
            "HOLD": "🟡",
        }.get(signal["signal"], "⚪")

        lines.append(
            f"### {signal_icon} {signal['symbol']} — {signal['signal']}"
        )

        if signal["quantity"] > 0 and signal["signal"] != "HOLD":
            lines.append(
                f"**Action:** {signal['signal']} {signal['quantity']} {signal['symbol']} @ ~${signal['current_price']:,.0f}"
            )

        lines.append(f"**Confidence:** {signal['confidence']}")
        lines.append(f"**Rationale:** {signal['rationale']}")

        if signal.get("price_target"):
            lines.append(f"**Target:** ${signal['price_target']:,.0f}")
        if signal.get("stop_loss"):
            lines.append(f"**Stop Loss:** ${signal['stop_loss']:,.0f}")

        lines.append("")

    lines.append("---")
    lines.append(
        "*This is advisory output only. Perform your own due diligence before trading.*"
    )

    final_report = "\n".join(lines)
    logger.info(
        "report_ready", extra={"chars": len(final_report), "task_id": state["task_id"]}
    )

    return {
        "final_report": final_report,
        "status": "success",
        "step": state["step"] + 1,
    }
