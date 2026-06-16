#!/usr/bin/env python3

from dotenv import load_dotenv
load_dotenv()

import uuid
import argparse
import time
from pathlib import Path
from db.portfolio_db import init_db, get_holdings
from orchestrator.graph import build_graph
from utils.logger import get_logger

logger = get_logger("main")


def render_dashboard_update(state: dict, node_name: str, elapsed: float) -> None:
    """Print a status line for each node completion."""
    status = state.get("status", "pending")

    detail = ""
    if node_name == "planner_node":
        subtasks = len(state.get("subtasks", []))
        detail = f"({subtasks} subtasks)"
    elif node_name == "executor_node":
        completed = len([t for t in state.get("subtasks", []) if t.get("completed")])
        total = len(state.get("subtasks", []))
        detail = f"({completed}/{total})"
    elif node_name == "forecaster_node":
        signals = len(state.get("trading_signals", []))
        detail = f"({signals} signals)"

    status_icon = "✅" if status == "success" else "⏳" if status == "pending" else "⚠️"
    print(f"[{elapsed:.1f}s] {status_icon} {node_name}: {detail}")


def calculate_token_usage(state: dict) -> tuple[int, int]:
    """Extract token usage from all LLM calls in execution results."""
    total_input = 0
    total_output = 0

    for r in state.get("execution_results", []):
        if "tokens_input" in r:
            total_input += r["tokens_input"]
        if "tokens_output" in r:
            total_output += r["tokens_output"]

    return total_input, total_output


def main():
    parser = argparse.ArgumentParser(
        description="CrytptoBros — Autonomous Crypto Trading Advisor"
    )
    parser.add_argument(
        "--symbols",
        nargs="+",
        help="Filter holdings by symbol (e.g. BTC ETH)",
    )
    parser.add_argument(
        "--save", action="store_true", help="Save report to outputs/"
    )
    parser.add_argument(
        "--verbose", action="store_true", help="Show live progress dashboard"
    )
    args = parser.parse_args()

    init_db()
    holdings = get_holdings(args.symbols)

    if not holdings:
        print("❌ No holdings found in database. Check CrytptoBros.db.")
        return

    print(
        f"\n🚀 CrytptoBros starting... analyzing {len(holdings)} asset(s): {', '.join(h['symbol'] for h in holdings)}"
    )
    print()

    app = build_graph()
    task_id = str(uuid.uuid4())[:8]

    initial_state = {
        "task_id": task_id,
        "portfolio": [h["symbol"] for h in holdings],
        "holdings": holdings,
        "subtasks": [],
        "execution_results": [],
        "trading_signals": [],
        "portfolio_summary": None,
        "final_report": None,
        "status": "pending",
        "errors": [],
        "step": 0,
    }

    start = time.time()
    final_state = None

    try:
        for chunk in app.stream(initial_state):
            node_name = list(chunk.keys())[0]
            final_state = chunk[node_name]
            elapsed = time.time() - start

            if args.verbose:
                render_dashboard_update(final_state, node_name, elapsed)

    except Exception as e:
        logger.error("graph_execution_failed", extra={"error": str(e)})
        print(f"\n❌ Pipeline error: {e}")
        return

    if final_state is None:
        print("❌ No final state returned from graph")
        return

    elapsed = time.time() - start

    print()
    print(final_state.get("final_report", "No report generated"))
    print()

    total_input, total_output = calculate_token_usage(final_state)
    total_tokens = total_input + total_output
    est_cost = (total_input * 0.075 + total_output * 0.300) / 1_000_000

    print(f"⏱️  Total time: {elapsed:.1f}s")
    print(f"🧠 LLM tokens: {total_input} input + {total_output} output = {total_tokens} total")
    print(f"💰 Estimated cost (Gemini): ${est_cost:.4f}")

    if args.save:
        output_dir = Path("outputs")
        output_dir.mkdir(exist_ok=True)
        report_path = output_dir / f"{task_id}.md"
        with open(report_path, "w") as f:
            f.write(final_state.get("final_report", ""))
        print(f"📁 Report saved to {report_path}")


if __name__ == "__main__":
    main()
