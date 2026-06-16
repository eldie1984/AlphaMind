# Software Design Document (SDD)
## CrytptoBros — Autonomous Cryptocurrency Trading Agent
**Project:** Multi-Agent Crypto Trading POC — Spec-Driven Development  
**Pattern:** Planner → Executor  
**Framework:** LangGraph  
**Version:** 2.1  
**Status:** Draft  

---

## Table of Contents

1. [Overview](#1-overview)
2. [Goals & Scope](#2-goals--scope)
3. [Constraints & Non-Goals](#3-constraints--non-goals)
4. [System Architecture](#4-system-architecture)
5. [LangGraph Graph Design](#5-langgraph-graph-design)
6. [Agent Node Specifications](#6-agent-node-specifications)
7. [Shared State Schema](#7-shared-state-schema)
8. [Database Schema](#8-database-schema)
9. [External Tool & API Integration](#9-external-tool--api-integration)
10. [Observability & Logging](#10-observability--logging)
11. [Data Flow](#11-data-flow)
12. [File & Repository Structure](#12-file--repository-structure)
13. [Mandatory Excellence Requirements](#13-mandatory-excellence-requirements)
14. [Deliverables Checklist](#14-deliverables-checklist)
15. [Evaluation Criteria Mapping](#15-evaluation-criteria-mapping)
16. [Open Questions & Risks](#16-open-questions--risks)

---

## 1. Overview

**CrytptoBros** is a proof-of-concept multi-agent system that acts as an autonomous cryptocurrency trading advisor. It follows the **Planner → Executor** agentic pattern:

- The **Planner agent** reads the user's current portfolio from a local database, determines which subtasks are needed (fetch market data, research sentiment, run forecasting), and emits a structured execution plan.
- The **Executor agent** runs each subtask in the plan sequentially, gathering real market prices, historical trends, and news sentiment, then returns structured results back to the graph.
- A **Forecasting node** consumes all gathered data and uses an LLM to generate a BUY / SELL / HOLD recommendation with quantity and rationale for each held asset.
- A **Report node** formats the final trading brief as a human-readable Markdown document.

**Framework:** LangGraph — chosen for explicit typed state, conditional routing between planner and executor loops, and native checkpointing that lets the system resume if an executor subtask fails.

---

## 2. Goals & Scope

### Primary Goals

| # | Goal |
|---|------|
| G1 | Read current crypto holdings from a local SQLite database |
| G2 | Planner agent decomposes the trading analysis into concrete subtasks |
| G3 | Executor agent runs each subtask (price fetch, history fetch, news sentiment) |
| G4 | Forecasting node produces BUY / SELL / HOLD signals with quantity recommendations |
| G5 | Final report node renders a structured trading brief |
| G6 | All inter-agent communication flows through typed LangGraph state |
| G7 | Structured logging + LangSmith tracing |
| G8 | GitHub repo with README and Mermaid architecture diagram |
| G9 | 3–5 slide PDF executive presentation |

### Agent Pattern: Planner → Executor

```
Portfolio DB
     │
     ▼
┌─────────────┐     subtask list      ┌──────────────────┐
│   PLANNER   │ ──────────────────►   │    EXECUTOR      │
│  (strategist)│ ◄─────────────────── │  (data gatherer) │
└─────────────┘     results           └──────────────────┘
                                               │
                              (loop until all subtasks done)
                                               │
                                               ▼
                                      ┌─────────────────┐
                                      │   FORECASTER    │
                                      │  (LLM analyst)  │
                                      └─────────────────┘
                                               │
                                               ▼
                                      ┌─────────────────┐
                                      │  REPORT NODE    │
                                      └─────────────────┘
```

The Planner and Executor form a **feedback loop** inside the graph: the Executor returns results for each subtask, and the graph routes back if there are remaining subtasks. Once all subtasks are complete, it advances to Forecasting.

---

## 3. Constraints & Non-Goals

### Hard Constraints
- Framework: **LangGraph** (decided)
- Language: **Python 3.11+**
- Database: **SQLite** (local, zero-infrastructure — contains portfolio holdings)
- Market data: **CoinGecko API** (free tier, no API key required for basic endpoints)
- News/sentiment: **Tavily Search API** or **DuckDuckGo** (fallback, no key)
- LLM: **OpenAI GPT-4o-mini** (dev) / **GPT-4o** (demo)
- Must run **locally** with a single command

### Non-Goals
- Live order execution on a real exchange (no Binance/Coinbase API trading)
- Real-time streaming prices (polling on demand is sufficient for POC)
- Fine-tuned financial models
- Portfolio management UI
- Production database (SQLite only)

> ⚠️ **Disclaimer:** This system produces advisory output only. It does not execute real trades.

---

## 4. System Architecture

### 4.1 High-Level Architecture Diagram

```mermaid
flowchart TD
    User([👤 User / CLI]) --> Main

    subgraph Main ["python main.py --portfolio BTC,ETH,SOL"]
        INIT["🚀 Initialize State\n(load portfolio from DB)"]
    end

    INIT --> Graph

    subgraph Graph ["LangGraph StateGraph — CrytptoBros"]
        direction TB
        START(["__start__"])
        planner["🧠 planner_node\n(Planner Agent)\nDecomposes analysis into subtasks"]
        executor["⚙️ executor_node\n(Executor Agent)\nRuns one subtask per iteration"]
        forecaster["📈 forecaster_node\n(Forecasting Agent)\nBUY / SELL / HOLD signals"]
        reporter["📄 reporter_node\n(Report Formatter)"]
        error["⚠️ error_node"]
        END(["__end__"])

        START --> planner
        planner -->|"subtasks ready"| executor
        planner -->|"error"| error
        executor -->|"more subtasks pending"| executor
        executor -->|"all subtasks done"| forecaster
        executor -->|"error"| error
        forecaster -->|"success"| reporter
        forecaster -->|"error"| error
        reporter --> END
        error --> END
    end

    DB[("🗄️ SQLite DB\nportfolio holdings")]
    CoinGecko["🌐 CoinGecko API\nprice + OHLCV history"]
    News["📰 Tavily / DDG\nnews + sentiment"]
    LLM["🤖 OpenAI GPT-4o\nPlanner, Forecaster, Reporter"]
    Logger["📋 JSON Logger\n+ LangSmith"]

    INIT <-->|"SELECT holdings"| DB
    executor <-->|"GET /simple/price"| CoinGecko
    executor <-->|"GET /coins/history"| CoinGecko
    executor <-->|"search query"| News
    planner <-->|"LLM call"| LLM
    forecaster <-->|"LLM call"| LLM
    reporter <-->|"LLM call"| LLM
    Logger -. "traces all transitions" .-> Graph
```

### 4.2 Runtime Sequence Diagram

```mermaid
sequenceDiagram
    actor User
    participant DB as SQLite DB
    participant G as StateGraph
    participant P as planner_node
    participant E as executor_node
    participant F as forecaster_node
    participant R as reporter_node
    participant CG as CoinGecko API
    participant NW as News/Tavily

    User->>G: invoke({portfolio: ["BTC","ETH","SOL"], task_id: "uuid"})
    G->>DB: SELECT symbol, quantity, avg_buy_price FROM holdings
    DB-->>G: [{BTC, 0.5, 42000}, {ETH, 3.0, 2200}, {SOL, 20, 95}]

    G->>P: pass state (step 0)
    Note over P: LLM decomposes into subtasks:<br/>1. fetch_price(BTC,ETH,SOL)<br/>2. fetch_history(BTC,ETH,SOL, 30d)<br/>3. fetch_news(BTC sentiment)<br/>4. fetch_news(ETH sentiment)<br/>5. fetch_news(SOL sentiment)
    P-->>G: update state {subtasks: [...], status: "success"}

    loop For each pending subtask
        G->>E: pass state (executor loop)
        alt subtask type == fetch_price
            E->>CG: GET /simple/price?ids=bitcoin,ethereum,solana
            CG-->>E: {BTC: 67500, ETH: 3800, SOL: 142}
        else subtask type == fetch_history
            E->>CG: GET /coins/bitcoin/market_chart?days=30
            CG-->>E: OHLCV data array
        else subtask type == fetch_news
            E->>NW: search("Bitcoin price sentiment 2025")
            NW-->>E: news articles + snippets
        end
        E-->>G: update state {completed_subtasks++, results[]}
    end

    G->>F: pass state (all subtasks done)
    Note over F: LLM analyzes: portfolio value,<br/>P&L per asset, 30d trend,<br/>news sentiment → signals
    F-->>G: {signals: [{BTC: HOLD}, {ETH: BUY, qty: 1.5}, {SOL: SELL, qty: 10}]}

    G->>R: pass state
    R-->>G: {final_report: "# CrytptoBros Trading Brief..."}
    G-->>User: print final_report
```

### 4.3 Technology Stack

| Layer | Choice | Justification |
|-------|--------|---------------|
| Orchestration | **LangGraph 0.2.x** | Conditional looping for executor pattern, typed state, checkpointing |
| LLM | **OpenAI GPT-4o-mini / GPT-4o** | Strong financial reasoning, JSON structured output |
| Portfolio DB | **SQLite + sqlite3** | Zero-infrastructure, local, perfect for POC |
| Market Data | **CoinGecko Free API** | No API key required, covers price + OHLCV history |
| News/Sentiment | **Tavily API** or `DuckDuckGoSearchRun` | Current news for sentiment analysis |
| Language | **Python 3.11+** | Best LangGraph support |
| Logging | `logging` + JSON formatter + LangSmith (optional) | Zero-dependency base; one env var enables cloud tracing |
| CLI | `argparse` + `rich` | Standard + bonus dashboard |

---

## 5. LangGraph Graph Design

### 5.1 Graph Construction

```python
# orchestrator/graph.py

from langgraph.graph import StateGraph, END
from agents.planner_agent  import planner_node
from agents.executor_agent import executor_node
from agents.forecaster_agent import forecaster_node
from agents.reporter_agent import reporter_node
from agents.error_agent    import error_node
from utils.schemas import TradingState

def route_after_planner(state: TradingState) -> str:
    if state["status"] == "error":
        return "error_node"
    return "executor_node"

def route_after_executor(state: TradingState) -> str:
    if state["status"] == "error":
        return "error_node"
    pending = [t for t in state["subtasks"] if not t["completed"]]
    if pending:
        return "executor_node"   # loop: more subtasks remain
    return "forecaster_node"     # all done → advance

def route_after_forecaster(state: TradingState) -> str:
    return "error_node" if state["status"] == "error" else "reporter_node"

def build_graph():
    graph = StateGraph(TradingState)

    graph.add_node("planner_node",    planner_node)
    graph.add_node("executor_node",   executor_node)
    graph.add_node("forecaster_node", forecaster_node)
    graph.add_node("reporter_node",   reporter_node)
    graph.add_node("error_node",      error_node)

    graph.set_entry_point("planner_node")
    graph.add_conditional_edges("planner_node",    route_after_planner)
    graph.add_conditional_edges("executor_node",   route_after_executor)
    graph.add_conditional_edges("forecaster_node", route_after_forecaster)
    graph.add_edge("reporter_node", END)
    graph.add_edge("error_node",    END)

    return graph.compile()
```

### 5.2 Node Signature Contract

```python
def node_name(state: TradingState) -> dict:
    """
    - Reads fields from state (never mutates directly)
    - Performs its work (LLM call / API call / DB read)
    - Returns ONLY the fields it updates
    - Always updates `status` and `step`
    - Never raises unhandled exceptions
    """
    ...
    return {
        "field_updated": value,
        "status": "success" | "error",
        "step": state["step"] + 1,
    }
```

### 5.3 Executor Loop Logic

The Executor picks the **first uncompleted subtask** from the list, executes it, marks it complete, and returns. The router checks again — if more remain, it re-enters `executor_node`. This is a **LangGraph self-loop** and requires no recursion or threading.

```python
def executor_node(state: TradingState) -> dict:
    pending = [t for t in state["subtasks"] if not t["completed"]]
    if not pending:
        return {"status": "success", "step": state["step"] + 1}

    subtask = pending[0]   # take the first pending subtask
    result  = dispatch_subtask(subtask)  # → calls CoinGecko or News API

    updated_subtasks = [
        {**t, "completed": True, "result": result} if t["id"] == subtask["id"] else t
        for t in state["subtasks"]
    ]
    updated_results = state.get("execution_results", []) + [result]

    return {
        "subtasks":          updated_subtasks,
        "execution_results": updated_results,
        "status":            "success",
        "step":              state["step"] + 1,
    }
```

---

## 6. Agent Node Specifications

### 6.1 `planner_node` — Planner Agent

| Attribute | Value |
|-----------|-------|
| **Role** | Strategist / Task Decomposer |
| **Pattern role** | PLANNER |
| **Input state** | `portfolio`, `holdings`, `task_id`, `step` |
| **Output state** | `subtasks`, `status`, `step` |
| **LLM calls** | 1 (structured JSON output) |
| **Tools** | None (reasoning only) |
| **Failure mode** | LLM parse error → `status="error"`, append to `errors` |

**Responsibility:** Given the portfolio holdings, the Planner uses an LLM to produce a structured list of subtasks that the Executor must complete. Subtask types are constrained to a known set.

**Subtask types the Planner may emit:**

| Subtask Type | Description | Tool Called |
|---|---|---|
| `fetch_price` | Get current USD price for a list of symbols | CoinGecko `/simple/price` |
| `fetch_history` | Get 30-day OHLCV data for a symbol | CoinGecko `/coins/{id}/market_chart` |
| `fetch_news` | Get recent news + sentiment for a symbol | Tavily / DuckDuckGo |

**Implementation sketch:**

```python
# agents/planner_agent.py

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from utils.schemas import TradingState
from utils.logger import get_logger
import json, uuid

logger = get_logger("planner_node")
llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

SYSTEM_PROMPT = """You are a cryptocurrency trading analyst assistant.
Given a portfolio of holdings, generate a JSON list of analysis subtasks needed to produce a trading recommendation.

Each subtask must have:
- id: unique string
- type: one of ["fetch_price", "fetch_history", "fetch_news"]
- params: dict of parameters (e.g., {"symbols": ["BTC","ETH"]} or {"symbol": "BTC", "days": 30} or {"query": "Bitcoin price trend sentiment 2025"})
- completed: false

Always include:
1. One fetch_price subtask covering ALL symbols
2. One fetch_history per symbol (30 days)
3. One fetch_news per symbol

Respond ONLY with a valid JSON array. No preamble."""

def planner_node(state: TradingState) -> dict:
    logger.info("entry", extra={"task_id": state["task_id"], "step": state["step"]})
    symbols = [h["symbol"] for h in state["holdings"]]
    try:
        response = llm.invoke([
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"Portfolio holdings: {json.dumps(state['holdings'])}\nSymbols: {symbols}")
        ])
        subtasks = json.loads(response.content)
        logger.info("plan_ready", extra={"subtask_count": len(subtasks)})
        return {"subtasks": subtasks, "status": "success", "step": state["step"] + 1}
    except Exception as e:
        logger.error("planner_failure", extra={"error": str(e)})
        return {"status": "error", "errors": state.get("errors", []) + [str(e)], "step": state["step"] + 1}
```

**Acceptance Criteria:**
- [ ] Produces at least `1 + N + N` subtasks (1 price, N history, N news) for N held symbols
- [ ] Output is a valid JSON array parseable into list of dicts
- [ ] Each subtask has `id`, `type`, `params`, `completed: false`
- [ ] Logs LLM token usage

---

### 6.2 `executor_node` — Executor Agent

| Attribute | Value |
|-----------|-------|
| **Role** | Data Gatherer / Task Runner |
| **Pattern role** | EXECUTOR |
| **Input state** | `subtasks`, `execution_results`, `step` |
| **Output state** | `subtasks` (updated), `execution_results` (appended), `status`, `step` |
| **LLM calls** | 0 (tool-only; no LLM needed for data fetching) |
| **Tools** | `CoinGeckoPriceTool`, `CoinGeckoHistoryTool`, `NewsSearchTool` |
| **Failure mode** | If tool call fails → mark subtask as `completed: true, error: true`; continue |
| **Loop behavior** | Processes ONE subtask per invocation; graph re-routes until all done |

**Subtask dispatch logic:**

```python
# agents/executor_agent.py

from tools.coingecko_tool import fetch_price, fetch_history
from tools.news_tool import fetch_news
from utils.schemas import TradingState
from utils.logger import get_logger

logger = get_logger("executor_node")

DISPATCH = {
    "fetch_price":   fetch_price,
    "fetch_history": fetch_history,
    "fetch_news":    fetch_news,
}

def dispatch_subtask(subtask: dict) -> dict:
    tool_fn = DISPATCH.get(subtask["type"])
    if not tool_fn:
        return {"subtask_id": subtask["id"], "error": f"Unknown type: {subtask['type']}"}
    try:
        result = tool_fn(**subtask["params"])
        return {"subtask_id": subtask["id"], "type": subtask["type"], "data": result}
    except Exception as e:
        return {"subtask_id": subtask["id"], "type": subtask["type"], "error": str(e)}

def executor_node(state: TradingState) -> dict:
    pending = [t for t in state["subtasks"] if not t.get("completed")]
    if not pending:
        return {"status": "success", "step": state["step"] + 1}

    subtask = pending[0]
    logger.info("executing_subtask", extra={"task_id": state["task_id"], "subtask_type": subtask["type"], "subtask_id": subtask["id"]})

    result = dispatch_subtask(subtask)

    updated_subtasks = [
        {**t, "completed": True, "result": result} if t["id"] == subtask["id"] else t
        for t in state["subtasks"]
    ]
    updated_results = (state.get("execution_results") or []) + [result]

    logger.info("subtask_done", extra={"subtask_id": subtask["id"], "has_error": "error" in result})
    return {
        "subtasks":          updated_subtasks,
        "execution_results": updated_results,
        "status":            "success",
        "step":              state["step"] + 1,
    }
```

**Acceptance Criteria:**
- [ ] Processes exactly one subtask per invocation
- [ ] Marks subtask `completed: true` regardless of success or failure
- [ ] Tool errors are captured in result dict, not raised
- [ ] Logs each subtask type and ID before execution
- [ ] Graph loops back correctly until all subtasks are complete

---

### 6.3 `forecaster_node` — Forecasting Agent

| Attribute | Value |
|-----------|-------|
| **Role** | Trading Signal Generator |
| **Pattern role** | Consumer of Executor results |
| **Input state** | `holdings`, `execution_results`, `task_id`, `step` |
| **Output state** | `trading_signals`, `portfolio_summary`, `status`, `step` |
| **LLM calls** | 1 (structured JSON output) |
| **Tools** | None (reasoning over gathered data) |
| **Failure mode** | Parse error → `status="error"` |

**LLM prompt drives the core intelligence** — it receives current prices, 30-day trend, news sentiment per asset, and the user's current holdings (symbol, quantity, avg buy price), then outputs structured signals.

**Output signal schema:**

```python
# Per-asset signal
{
    "symbol":          "ETH",
    "current_price":   3800.0,
    "avg_buy_price":   2200.0,
    "pnl_pct":         72.7,
    "signal":          "BUY",          # "BUY" | "SELL" | "HOLD"
    "quantity":        1.5,            # how much to BUY or SELL (0 for HOLD)
    "confidence":      "HIGH",         # "HIGH" | "MEDIUM" | "LOW"
    "rationale":       "Strong uptrend confirmed by 30d history and positive sentiment. Current dip presents buying opportunity.",
    "price_target":    4500.0,         # optional
    "stop_loss":       3400.0,         # optional
}
```

**Implementation sketch:**

```python
# agents/forecaster_agent.py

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

Respond ONLY with a valid JSON array of signal objects. No preamble."""
```

**Acceptance Criteria:**
- [ ] Produces one signal per held asset
- [ ] Each signal includes `symbol`, `signal`, `quantity`, `confidence`, `rationale`
- [ ] SELL quantity never exceeds held quantity (validated post-parse)
- [ ] Logs LLM token usage and number of signals generated

---

### 6.4 `reporter_node` — Report Formatter

| Attribute | Value |
|-----------|-------|
| **Role** | Output Formatter |
| **Input state** | `holdings`, `trading_signals`, `portfolio_summary`, `task_id` |
| **Output state** | `final_report`, `status` |
| **LLM calls** | 1 (formatting only) |
| **Tools** | `FileWriterTool` (optional) |

**Output example:**

```markdown
# 📊 CrytptoBros Trading Brief
**Task ID:** abc-123 | **Generated:** 2025-01-15 10:30 UTC

## Portfolio Summary
| Symbol | Held | Avg Buy | Current Price | P&L |
|--------|------|---------|---------------|-----|
| BTC    | 0.5  | $42,000 | $67,500       | +60.7% |
| ETH    | 3.0  | $2,200  | $3,800        | +72.7% |
| SOL    | 20   | $95     | $142          | +49.5% |

## Trading Signals

### 🟡 BTC — HOLD
**Confidence:** MEDIUM
**Rationale:** Price consolidating near ATH. Mixed sentiment. Hold current position.

### 🟢 ETH — BUY 1.5 ETH @ ~$3,800
**Confidence:** HIGH
**Rationale:** Strong uptrend, bullish news around ETH ETF approvals. Dip is a buying opportunity.
**Target:** $4,500 | **Stop Loss:** $3,400

### 🔴 SOL — SELL 10 SOL @ ~$142
**Confidence:** MEDIUM
**Rationale:** Bearish divergence on 30d chart. Take partial profits after 49% gain.
```

**Acceptance Criteria:**
- [ ] Report contains a portfolio summary table
- [ ] One section per asset with signal, quantity, rationale
- [ ] Writes to `outputs/<task_id>.md` if `--save` flag is passed
- [ ] Logs final character count

---

### 6.5 `error_node` — Error Handler

```python
def error_node(state: TradingState) -> dict:
    errors = state.get("errors", ["Unknown error in pipeline"])
    report = "# ⚠️ CrytptoBros — Pipeline Error\n\n"
    report += "The following errors occurred:\n\n"
    report += "\n".join(f"- `{e}`" for e in errors)
    report += "\n\nPlease check your API keys, database connection, and input."
    return {"final_report": report, "status": "error"}
```

---

## 7. Shared State Schema

```python
# utils/schemas.py

from typing import Optional, TypedDict

class Holding(TypedDict):
    symbol:        str    # e.g. "BTC"
    coingecko_id:  str    # e.g. "bitcoin"
    quantity:      float  # e.g. 0.5
    avg_buy_price: float  # e.g. 42000.0

class Subtask(TypedDict):
    id:        str    # unique subtask id
    type:      str    # "fetch_price" | "fetch_history" | "fetch_news"
    params:    dict   # tool call parameters
    completed: bool   # False initially
    result:    dict   # populated by executor

class TradingSignal(TypedDict):
    symbol:        str
    current_price: float
    avg_buy_price: float
    pnl_pct:       float
    signal:        str    # "BUY" | "SELL" | "HOLD"
    quantity:      float
    confidence:    str    # "HIGH" | "MEDIUM" | "LOW"
    rationale:     str
    price_target:  Optional[float]
    stop_loss:     Optional[float]

class TradingState(TypedDict):
    # Input
    task_id:           str
    portfolio:         list[str]      # ["BTC", "ETH", "SOL"]

    # Loaded from DB
    holdings:          list[Holding]  # full holding records

    # Planner output
    subtasks:          list[Subtask]  # execution plan

    # Executor output
    execution_results: list[dict]     # all gathered data

    # Forecaster output
    trading_signals:   list[TradingSignal]
    portfolio_summary: Optional[dict]

    # Reporter output
    final_report:      Optional[str]

    # Control fields
    status:            str            # "pending" | "success" | "error"
    errors:            list[str]
    step:              int
```

### State Transition Table

| After Node | `status` | Key Fields Populated | Next Node |
|------------|----------|----------------------|-----------|
| `planner_node` | `"success"` | `subtasks` | `executor_node` |
| `planner_node` | `"error"` | `errors` | `error_node` |
| `executor_node` | `"success"` + pending subtasks | `subtasks[n].completed=True` | `executor_node` (loop) |
| `executor_node` | `"success"` + all done | `execution_results` fully populated | `forecaster_node` |
| `executor_node` | `"error"` | `errors` | `error_node` |
| `forecaster_node` | `"success"` | `trading_signals` | `reporter_node` |
| `forecaster_node` | `"error"` | `errors` | `error_node` |
| `reporter_node` | `"success"` | `final_report` | `END` |
| `error_node` | `"error"` | `final_report` (error msg) | `END` |

---

## 8. Database Schema

### SQLite — `CrytptoBros.db`

```sql
-- Table: holdings
-- Stores the user's current cryptocurrency portfolio

CREATE TABLE IF NOT EXISTS holdings (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    symbol         TEXT NOT NULL UNIQUE,   -- e.g. "BTC"
    coingecko_id   TEXT NOT NULL,          -- e.g. "bitcoin"  (used for API calls)
    quantity       REAL NOT NULL,          -- how many units held
    avg_buy_price  REAL NOT NULL,          -- average purchase price in USD
    last_updated   TEXT DEFAULT (datetime('now'))
);

-- Seed data for POC
INSERT OR IGNORE INTO holdings (symbol, coingecko_id, quantity, avg_buy_price) VALUES
    ('BTC', 'bitcoin',  0.5,  42000.0),
    ('ETH', 'ethereum', 3.0,  2200.0),
    ('SOL', 'solana',   20.0, 95.0);
```

### DB Access Layer

```python
# db/portfolio_db.py

import sqlite3
from utils.schemas import Holding

DB_PATH = "CrytptoBros.db"

def get_holdings(symbols: list[str] | None = None) -> list[Holding]:
    """Load holdings from SQLite. Optionally filter by symbol list."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    if symbols:
        placeholders = ",".join("?" * len(symbols))
        rows = cur.execute(
            f"SELECT symbol, coingecko_id, quantity, avg_buy_price FROM holdings WHERE symbol IN ({placeholders})",
            symbols
        ).fetchall()
    else:
        rows = cur.execute(
            "SELECT symbol, coingecko_id, quantity, avg_buy_price FROM holdings"
        ).fetchall()

    conn.close()
    return [dict(row) for row in rows]

def init_db():
    """Create and seed the database if it doesn't exist."""
    conn = sqlite3.connect(DB_PATH)
    with open("db/schema.sql") as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()
```

---

## 9. External Tool & API Integration

### 9.1 CoinGecko API (Free Tier — No API Key)

**Base URL:** `https://api.coingecko.com/api/v3`

```python
# tools/coingecko_tool.py

import requests
from utils.logger import get_logger

logger = get_logger("coingecko_tool")
BASE = "https://api.coingecko.com/api/v3"

def fetch_price(symbols: list[str]) -> dict:
    """Fetch current USD prices for a list of CoinGecko IDs."""
    ids = ",".join(symbols)  # e.g. "bitcoin,ethereum,solana"
    resp = requests.get(f"{BASE}/simple/price", params={"ids": ids, "vs_currencies": "usd"}, timeout=10)
    resp.raise_for_status()
    logger.info("price_fetched", extra={"symbols": symbols, "status": resp.status_code})
    return resp.json()
    # Returns: {"bitcoin": {"usd": 67500}, "ethereum": {"usd": 3800}, ...}

def fetch_history(symbol: str, days: int = 30) -> dict:
    """Fetch daily OHLCV data for a single CoinGecko ID over N days."""
    resp = requests.get(
        f"{BASE}/coins/{symbol}/market_chart",
        params={"vs_currency": "usd", "days": days, "interval": "daily"},
        timeout=15
    )
    resp.raise_for_status()
    data = resp.json()
    prices = data.get("prices", [])
    if not prices:
        return {"symbol": symbol, "trend": "unknown", "change_pct": 0}

    first, last = prices[0][1], prices[-1][1]
    change_pct = ((last - first) / first) * 100
    trend = "bullish" if change_pct > 5 else "bearish" if change_pct < -5 else "neutral"

    logger.info("history_fetched", extra={"symbol": symbol, "days": days, "change_pct": round(change_pct, 2)})
    return {"symbol": symbol, "trend": trend, "change_pct": round(change_pct, 2),
            "price_start": round(first, 2), "price_end": round(last, 2), "data_points": len(prices)}
```

### 9.2 News / Sentiment Tool

```python
# tools/news_tool.py

# Primary: Tavily (requires API key)
from langchain_community.tools.tavily_search import TavilySearchResults

# Fallback: DuckDuckGo (no key required)
from langchain_community.tools import DuckDuckGoSearchRun

def fetch_news(query: str, max_results: int = 5) -> dict:
    """Fetch recent news for a crypto asset. Auto-fallback to DuckDuckGo."""
    import os
    if os.getenv("TAVILY_API_KEY"):
        tool   = TavilySearchResults(max_results=max_results)
        results = tool.invoke(query)
        return {"query": query, "source": "tavily", "results": results}
    else:
        tool   = DuckDuckGoSearchRun()
        result = tool.invoke(query)
        return {"query": query, "source": "duckduckgo", "results": result}
```

### 9.3 Environment Configuration (`.env.example`)

```env
# LLM (required)
OPENAI_API_KEY=sk-...

# News search (optional — DuckDuckGo used as fallback if absent)
TAVILY_API_KEY=tvly-...

# LangSmith tracing (optional — enables cloud trace dashboard)
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=ls__...
LANGCHAIN_PROJECT=CrytptoBros-poc

# Database
DB_PATH=CrytptoBros.db
```

---

## 10. Observability & Logging

### 10.1 Structured JSON Logger

```python
# utils/logger.py

import logging, json
from datetime import datetime, timezone

class JSONFormatter(logging.Formatter):
    def format(self, record):
        log = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level":     record.levelname,
            "agent":     record.name,
            "message":   record.getMessage(),
        }
        extras = {k: v for k, v in record.__dict__.items()
                  if k not in logging.LogRecord.__dict__ and k != "message"}
        log.update(extras)
        return json.dumps(log)

def get_logger(name: str) -> logging.Logger:
    logger  = logging.getLogger(name)
    handler = logging.StreamHandler()
    handler.setFormatter(JSONFormatter())
    logger.addHandler(handler)
    logger.setLevel(logging.DEBUG)
    return logger
```

### 10.2 Sample Log Trace

```json
{"timestamp": "2025-01-15T10:30:00Z", "level": "INFO", "agent": "planner_node",    "message": "entry",             "task_id": "abc-123", "step": 0}
{"timestamp": "2025-01-15T10:30:02Z", "level": "INFO", "agent": "planner_node",    "message": "plan_ready",         "task_id": "abc-123", "subtask_count": 7}
{"timestamp": "2025-01-15T10:30:02Z", "level": "INFO", "agent": "executor_node",   "message": "executing_subtask",  "subtask_type": "fetch_price",   "subtask_id": "t1"}
{"timestamp": "2025-01-15T10:30:03Z", "level": "INFO", "agent": "coingecko_tool",  "message": "price_fetched",      "symbols": ["bitcoin","ethereum","solana"], "status": 200}
{"timestamp": "2025-01-15T10:30:03Z", "level": "INFO", "agent": "executor_node",   "message": "subtask_done",       "subtask_id": "t1", "has_error": false}
{"timestamp": "2025-01-15T10:30:03Z", "level": "INFO", "agent": "executor_node",   "message": "executing_subtask",  "subtask_type": "fetch_history", "subtask_id": "t2"}
{"timestamp": "2025-01-15T10:30:05Z", "level": "INFO", "agent": "coingecko_tool",  "message": "history_fetched",    "symbol": "bitcoin", "change_pct": 12.4}
{"timestamp": "2025-01-15T10:30:12Z", "level": "INFO", "agent": "forecaster_node", "message": "signals_ready",      "signal_count": 3, "tokens": {"input": 1842, "output": 312}}
{"timestamp": "2025-01-15T10:30:14Z", "level": "INFO", "agent": "reporter_node",   "message": "report_ready",       "chars": 2108}
```

### 10.3 LangSmith Tracing (Bonus)

Add to `.env`:
```env
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=ls__...
LANGCHAIN_PROJECT=CrytptoBros-poc
```
LangGraph sends full node-by-node traces to the LangSmith dashboard automatically — zero code changes needed.

### 10.4 Rich CLI Dashboard (Bonus)

```python
# main.py

from rich.live   import Live
from rich.table  import Table
from rich.console import Console

def render_status(state: dict) -> Table:
    table = Table(title="CrytptoBros Pipeline")
    table.add_column("Node"); table.add_column("Status"); table.add_column("Detail")
    steps = [("planner_node","Planner"),("executor_node","Executor"),
             ("forecaster_node","Forecaster"),("reporter_node","Reporter")]
    for node, label in steps:
        if state.get("step", 0) > steps.index((node,label)):
            table.add_row(label, "✅ Done", "")
        elif state.get("current_node") == node:
            table.add_row(label, "⏳ Running", "")
        else:
            table.add_row(label, "⬜ Waiting", "")
    return table
```

---

## 11. Data Flow

### 11.1 Entry Point

```python
# main.py

import uuid, argparse
from db.portfolio_db import init_db, get_holdings
from orchestrator.graph import build_graph

def main():
    parser = argparse.ArgumentParser(description="CrytptoBros — Autonomous Crypto Trading Advisor")
    parser.add_argument("--symbols", nargs="+", help="Filter holdings by symbol (e.g. BTC ETH)")
    parser.add_argument("--save",    action="store_true", help="Save report to outputs/")
    args = parser.parse_args()

    init_db()
    holdings = get_holdings(args.symbols)
    if not holdings:
        print("No holdings found in database. Check CrytptoBros.db.")
        return

    app = build_graph()
    initial_state = {
        "task_id":           str(uuid.uuid4()),
        "portfolio":         [h["symbol"] for h in holdings],
        "holdings":          holdings,
        "subtasks":          [],
        "execution_results": [],
        "trading_signals":   [],
        "portfolio_summary": None,
        "final_report":      None,
        "status":            "pending",
        "errors":            [],
        "step":              0,
    }

    final_state = app.invoke(initial_state)
    print(final_state["final_report"])

    if args.save:
        path = f"outputs/{initial_state['task_id']}.md"
        with open(path, "w") as f:
            f.write(final_state["final_report"])
        print(f"\nReport saved to {path}")

if __name__ == "__main__":
    main()
```

**Run command:**
```bash
python main.py                        # analyze all holdings
python main.py --symbols BTC ETH      # analyze specific assets
python main.py --symbols BTC --save   # save report to file
```

### 11.2 Full State Lifecycle

```
DB → holdings = [{BTC, 0.5, $42k}, {ETH, 3.0, $2.2k}, {SOL, 20, $95}]
        │
        ▼ planner_node (1 LLM call)
subtasks = [fetch_price(BTC,ETH,SOL), fetch_history(BTC,30d), fetch_history(ETH,30d),
            fetch_history(SOL,30d), fetch_news(BTC), fetch_news(ETH), fetch_news(SOL)]
        │
        ▼ executor_node × 7 (loop — 1 tool call per iteration)
execution_results = [
  {type:"fetch_price",   data:{BTC:67500, ETH:3800, SOL:142}},
  {type:"fetch_history", data:{BTC, trend:"bullish", change_pct:12.4}},
  {type:"fetch_history", data:{ETH, trend:"bullish", change_pct:18.2}},
  {type:"fetch_history", data:{SOL, trend:"neutral", change_pct:3.1}},
  {type:"fetch_news",    data:{BTC, results:[...]}},
  {type:"fetch_news",    data:{ETH, results:[...]}},
  {type:"fetch_news",    data:{SOL, results:[...]}},
]
        │
        ▼ forecaster_node (1 LLM call)
trading_signals = [
  {BTC, HOLD,  qty:0,   confidence:MEDIUM},
  {ETH, BUY,   qty:1.5, confidence:HIGH},
  {SOL, SELL,  qty:10,  confidence:MEDIUM},
]
        │
        ▼ reporter_node (1 LLM call)
final_report = "# 📊 CrytptoBros Trading Brief ..."
        │
        ▼ END → stdout + optional file
```

---

## 12. File & Repository Structure

```
CrytptoBros/
├── README.md                        # Full documentation with Mermaid diagrams
├── main.py                          # Entry point
├── .env.example                     # All required env vars documented
├── requirements.txt                 # Pinned dependencies
│
├── db/
│   ├── __init__.py
│   ├── schema.sql                   # CREATE TABLE + seed data
│   └── portfolio_db.py              # get_holdings(), init_db()
│
├── agents/
│   ├── __init__.py
│   ├── planner_agent.py             # planner_node — LLM task decomposition
│   ├── executor_agent.py            # executor_node — subtask dispatch loop
│   ├── forecaster_agent.py          # forecaster_node — BUY/SELL/HOLD signals
│   ├── reporter_agent.py            # reporter_node — Markdown formatter
│   └── error_agent.py              # error_node — graceful error output
│
├── tools/
│   ├── __init__.py
│   ├── coingecko_tool.py            # fetch_price(), fetch_history()
│   └── news_tool.py                 # fetch_news() with Tavily/DDG fallback
│
├── orchestrator/
│   ├── __init__.py
│   └── graph.py                     # StateGraph, conditional edges, compile()
│
├── utils/
│   ├── __init__.py
│   ├── logger.py                    # JSON structured logger
│   └── schemas.py                   # TradingState, Holding, Subtask, TradingSignal
│
├── docs/
│   ├── architecture.md              # Mermaid diagram source
│   └── architecture.png             # Exported PNG (for README + slides)
│
├── outputs/                         # Generated reports (gitignored)
│   └── .gitkeep
│
└── presentation/
    └── CrytptoBros_POC.pdf           # 3–5 slide executive deck
```

### `requirements.txt`

```
langgraph>=0.2.0
langchain>=0.3.0
langchain-openai>=0.2.0
langchain-community>=0.3.0
tavily-python>=0.3.0
requests>=2.31.0
python-dotenv>=1.0.0
rich>=13.0.0
```

---

## 13. Mandatory Excellence Requirements

> These five requirements were previously "bonus" items. They are now **mandatory** — every item below must be implemented and verifiable before the project is considered complete. Each has explicit acceptance criteria and a designated implementation location.

---

### 13.1 🧩 Evolutionary Design
**Requirement:** The system must allow adding new agent nodes or new subtask types with zero modifications to existing code.

**Why it matters:** Evaluators will specifically look for whether the architecture is open for extension without requiring rewrites. A system that requires editing 4 files to add one feature fails this criterion.

**Implementation contract:**

The `DISPATCH` dictionary in `executor_agent.py` is the **single extension point** for new subtask types:

```python
# agents/executor_agent.py

# To add a new data source, add ONE entry here — nothing else changes.
DISPATCH: dict[str, Callable] = {
    "fetch_price":      fetch_price,
    "fetch_history":    fetch_history,
    "fetch_news":       fetch_news,
    # "fetch_onchain":  fetch_onchain_metrics,   ← add here to extend
    # "fetch_fear_greed": fetch_fear_greed_index, ← add here to extend
}
```

Adding a new **agent node** to the graph requires only:
1. A new function `my_node(state: TradingState) -> dict` in `agents/`
2. `graph.add_node("my_node", my_node)` in `orchestrator/graph.py`
3. One new conditional edge pointing to it

The `TradingState` TypedDict is extended via a new optional field — existing nodes that don't use it are unaffected.

**Documented extension examples** (must appear in README under "Extending CrytptoBros"):

| Extension | Files touched | Changes to existing code |
|-----------|--------------|--------------------------|
| Add `fetch_onchain` subtask | `tools/onchain_tool.py` + 1 line in `DISPATCH` | None |
| Add `risk_node` after forecaster | `agents/risk_agent.py` + 2 lines in `graph.py` | None |
| Add new state field | `utils/schemas.py` — add `Optional` field | None |
| Support new portfolio DB | `db/portfolio_db.py` — new loader function | None |

**Acceptance Criteria:**
- [ ] `DISPATCH` dict is the sole place to register new subtask types — documented in README
- [ ] `build_graph()` in `graph.py` adds nodes and edges without touching agent files
- [ ] A "How to extend" section in README demonstrates adding a hypothetical `fetch_fear_greed` subtask in ≤ 5 lines
- [ ] No existing node function contains hardcoded references to other nodes

---

### 13.2 ⚙️ Observability
**Requirement:** Every agent transition, tool call, LLM invocation, and error must be logged in a structured, machine-readable format. A human-readable progress view must be available during execution.

**Why it matters:** Evaluators will run the system and inspect what happens between nodes. "It works" is not enough — they must be able to trace exactly what each agent did, what data it received, and how long it took.

**Three-layer observability stack — all three layers are mandatory:**

#### Layer 1: Structured JSON Logs (mandatory, zero dependencies)

Every log line must be valid JSON and contain at minimum:

```json
{
  "timestamp": "2025-01-15T10:30:02.341Z",
  "level": "INFO",
  "agent": "executor_node",
  "task_id": "abc-123",
  "step": 3,
  "event": "subtask_complete",
  "subtask_type": "fetch_history",
  "subtask_id": "t2",
  "latency_ms": 843,
  "has_error": false
}
```

Mandatory events to log per node:

| Event | Fields required |
|-------|----------------|
| Node entry | `agent`, `task_id`, `step` |
| LLM call complete | `agent`, `tokens_input`, `tokens_output`, `latency_ms` |
| Tool call complete | `agent`, `tool_name`, `latency_ms`, `status_code` |
| Subtask dispatched | `subtask_type`, `subtask_id`, `params_summary` |
| Subtask complete | `subtask_id`, `has_error`, `latency_ms` |
| Node exit | `agent`, `status`, `step` |
| Error caught | `agent`, `error_type`, `error_msg`, `step` |

#### Layer 2: LangSmith Cloud Tracing (mandatory — one env var, zero code)

```env
# .env — these three lines enable full cloud tracing
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=ls__...
LANGCHAIN_PROJECT=CrytptoBros-poc
```

LangGraph sends per-node state diffs, LLM prompts/responses, and timing automatically. Include a LangSmith trace screenshot in the README and in slide 4.

#### Layer 3: Rich CLI Dashboard (mandatory)

The `--verbose` flag must render a live `rich` table showing pipeline progress:

```
╔══════════════════════════════════════════╗
║      CrytptoBros  |  task: abc-123        ║
╠══════════════════╦══════════╦════════════╣
║ Agent            ║ Status   ║ Detail     ║
╠══════════════════╬══════════╬════════════╣
║ planner_node     ║ ✅ Done  ║ 7 subtasks ║
║ executor_node    ║ ⏳ 4/7   ║ fetch_news ║
║ forecaster_node  ║ ⬜ Wait  ║            ║
║ reporter_node    ║ ⬜ Wait  ║            ║
╚══════════════════╩══════════╩════════════╝
  Elapsed: 4.2s  |  LLM tokens used: 412
```

Implementation using `app.stream()`:

```python
# main.py

from rich.live  import Live
from rich.table import Table
from rich.text  import Text

def build_dashboard(completed: list, current: str, token_total: int, elapsed: float) -> Table:
    table = Table(title=f"CrytptoBros  |  task: {task_id[:8]}...", show_header=True)
    table.add_column("Agent",  style="bold")
    table.add_column("Status", justify="center")
    table.add_column("Detail")

    nodes = [
        ("planner_node",    "Planner"),
        ("executor_node",   "Executor"),
        ("forecaster_node", "Forecaster"),
        ("reporter_node",   "Reporter"),
    ]
    for node_id, label in nodes:
        if node_id in completed:
            table.add_row(label, "✅ Done",   completed[node_id].get("detail", ""))
        elif node_id == current:
            table.add_row(label, "⏳ Running", "")
        else:
            table.add_row(label, "⬜ Waiting", "")

    table.caption = f"Elapsed: {elapsed:.1f}s  |  LLM tokens: {token_total}"
    return table

def run_with_dashboard(app, initial_state: dict) -> dict:
    completed, final = {}, {}
    import time; start = time.time()
    with Live(refresh_per_second=4) as live:
        for chunk in app.stream(initial_state):
            node_name = list(chunk.keys())[0]
            node_state = chunk[node_name]
            completed[node_name] = {"detail": _detail(node_name, node_state)}
            live.update(build_dashboard(completed, "", 0, time.time() - start))
            final = node_state
    return final
```

**Acceptance Criteria:**
- [ ] JSON logs written to stderr (or a log file with `--log-file` flag); one line per event
- [ ] `LANGCHAIN_TRACING_V2` documented in `.env.example` with instructions
- [ ] `--verbose` flag activates the `rich` live table
- [ ] README includes a screenshot or ASCII copy of a full log trace
- [ ] README includes a LangSmith trace screenshot (or note that it requires an API key)
- [ ] Total LLM tokens consumed is printed at end of every run (even without `--verbose`)

---

### 13.3 🧠 LLM Coordination Efficiency
**Requirement:** The system must minimize LLM calls to the absolute minimum needed for reasoning. All data-fetching and formatting work that does not require language understanding must be handled by tools or Python code — not LLMs.

**Why it matters:** Unnecessary LLM calls inflate cost, latency, and unpredictability. Evaluators will check whether the orchestration is intelligent or if it naively calls the LLM for operations that don't need it.

**LLM call budget — hard ceiling:**

| Node | LLM Calls | Justification |
|------|-----------|---------------|
| `planner_node` | **1** | Task decomposition requires language reasoning |
| `executor_node` | **0** | Tool dispatch is deterministic — no LLM needed |
| `forecaster_node` | **1** | Signal generation requires financial reasoning |
| `reporter_node` | **1** | Narrative formatting benefits from LLM polish |
| `error_node` | **0** | Template string — no LLM needed |
| **Total per run** | **≤ 3** | Hard ceiling regardless of portfolio size |

**Efficiency rules enforced in code:**

```python
# Rule 1: Executor never calls an LLM — enforced by architecture
# executor_node dispatches via DISPATCH dict (pure Python functions)

# Rule 2: Planner prompt is pre-structured to avoid back-and-forth
# — single call with all portfolio context → returns complete subtask list

# Rule 3: Portfolio size does not increase LLM calls
# — fetch_price covers ALL symbols in ONE API call (not one per symbol)
# — Forecaster receives all execution_results in ONE prompt (not one per asset)

# Rule 4: Caching — CoinGecko results are stored in state; never fetched twice
# — If the same symbol appears in multiple subtasks, executor reads from state cache

# Rule 5: gpt-4o-mini for dev; gpt-4o only for final demo recording
LLM_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")  # override in .env for demo
```

**Token budget targets (not hard limits, but tracked and logged):**

| Call | Target input tokens | Target output tokens |
|------|--------------------|--------------------|
| Planner | < 500 | < 400 |
| Forecaster | < 2000 | < 600 |
| Reporter | < 1500 | < 800 |
| **Total per run** | **< 4000** | **< 1800** |

**Acceptance Criteria:**
- [ ] `executor_node` contains zero `llm.invoke()` or `chat()` calls
- [ ] `error_node` contains zero LLM calls
- [ ] Token usage is logged after every LLM call
- [ ] Final summary line prints: `Total LLM calls: 3 | Total tokens: XXXX | Estimated cost: $X.XXXX`
- [ ] `OPENAI_MODEL` is configurable via `.env` (default `gpt-4o-mini`)
- [ ] README documents the LLM call budget explicitly

---

### 13.4 🚀 Creative Application
**Requirement:** The system must solve a real, original problem with a simple but clever architecture. The domain must be self-explanatory in a 30-second demo, and the output must be immediately useful to a non-technical audience.

**Why it matters:** Evaluators see many generic "search → summarize → report" demos. CrytptoBros must stand out by solving a concrete problem that evaluators can relate to, with output that speaks for itself.

**What makes CrytptoBros creative and original:**

| Dimension | Generic POC | CrytptoBros |
|-----------|-------------|------------|
| Data source | Mock data or Wikipedia | Live market prices (CoinGecko, no key) |
| Domain | Generic Q&A | Personal portfolio analysis |
| Output | Text summary | Actionable BUY/SELL/HOLD signal with quantity |
| State | Simple string | Typed financial schema with P&L calculations |
| Loop | Linear pipeline | True Planner→Executor loop (dynamic task count) |
| DB | None | SQLite with user's real holdings |

**The "clever" architectural insight to emphasize in the presentation:**

> The Executor's self-loop means the number of API calls is **data-driven, not hardcoded**. A 2-asset portfolio triggers 5 subtasks; a 5-asset portfolio triggers 11. The Planner decides; the Executor adapts. This is the core of the agentic pattern — and it's visible in the logs.

**Demo script (30 seconds):**
1. Show `CrytptoBros.db` with holdings (BTC: 0.5, ETH: 3.0, SOL: 20)
2. Run `python main.py --verbose`
3. Watch the dashboard show Planner → Executor × 7 iterations → Forecaster → Reporter
4. Show the final report with P&L table and BUY/SELL/HOLD signals

**Acceptance Criteria:**
- [ ] The system uses real live data (CoinGecko) — not mocked or hardcoded prices
- [ ] The output report includes a P&L table (current value vs avg buy price)
- [ ] The BUY/SELL/HOLD signal includes a specific quantity, not just direction
- [ ] The demo works end-to-end with only `OPENAI_API_KEY` set (all other APIs are free/fallback)
- [ ] The README opens with a one-paragraph problem statement a non-technical reader understands

---

### 13.5 🧭 Clear Visual Documentation
**Requirement:** The repository must contain at least three distinct visual artifacts that together explain the full system end-to-end — from user input to final output — without requiring the reader to read code.

**Why it matters:** The diagram is often the first (and sometimes only) thing evaluators look at. It must be self-contained, accurate, and tell the complete story of agent collaboration.

**Three required diagrams — all in `docs/` and embedded in README:**

#### Diagram 1: High-Level Architecture Flowchart
Shows all nodes, external systems, conditional edges, and the executor self-loop. Already specified in §4.1. Must be exported as `docs/architecture.png`.

```bash
# Export command (add to README setup section)
npx -y @mermaid-js/mermaid-cli mmdc -i docs/architecture.md -o docs/architecture.png
```

#### Diagram 2: Runtime Sequence Diagram
Shows the time-ordered message exchange between all actors including the DB, CoinGecko, news API, and LLM. Already specified in §4.2.

#### Diagram 3: State Lifecycle Diagram (NEW — required)
Shows how `TradingState` evolves field by field through each node. This is the diagram that proves agents are genuinely collaborating through shared state, not just passing strings.

```mermaid
stateDiagram-v2
    [*] --> Initial: user invokes graph

    state Initial {
        query ✓
        task_id ✓
        holdings ✓
        subtasks: []
        execution_results: []
        trading_signals: []
        final_report: null
        status: pending
    }

    Initial --> AfterPlanner: planner_node

    state AfterPlanner {
        subtasks: [7 items, completed=false]
        status: success
    }

    AfterPlanner --> AfterExecutor: executor_node ×7

    state AfterExecutor {
        subtasks: [7 items, completed=true]
        execution_results: [7 results]
        status: success
    }

    AfterExecutor --> AfterForecaster: forecaster_node

    state AfterForecaster {
        trading_signals: [{BTC:HOLD},{ETH:BUY,1.5},{SOL:SELL,10}]
        status: success
    }

    AfterForecaster --> Final: reporter_node

    state Final {
        final_report: "# CrytptoBros Trading Brief..."
        status: success
    }

    Final --> [*]
```

**README structure for visual documentation:**

```markdown
## How It Works

### Architecture Overview
[architecture.png embedded here]

### Agent Collaboration — Step by Step
[sequence diagram embedded or linked]

### State Evolution
[state lifecycle diagram embedded or linked]

### Sample Output
[copy-paste of a real terminal run output]
```

**Acceptance Criteria:**
- [ ] `docs/architecture.md` contains all three diagrams in Mermaid syntax
- [ ] `docs/architecture.png` is committed (exported from Diagram 1)
- [ ] All three diagrams are embedded or linked in README
- [ ] Sequence diagram includes the executor loop iteration (shows "executor_node ×N")
- [ ] State lifecycle diagram shows which fields each node reads and writes
- [ ] A "Sample Output" section in README shows a real terminal run (not lorem ipsum)
- [ ] Slide 2 of the presentation uses `architecture.png` directly (not redrawn)

---

## 14. Deliverables Checklist

### A. Functional POC
- [ ] `python main.py` runs end-to-end locally
- [ ] Database initializes with seed data on first run
- [ ] Planner generates ≥ 7 subtasks for a 3-asset portfolio
- [ ] Executor loops and completes all subtasks
- [ ] CoinGecko price + history calls succeed
- [ ] News/sentiment fetched for each asset
- [ ] Forecaster outputs BUY/SELL/HOLD signal per asset with quantity and rationale
- [ ] Final report includes P&L table + signal section
- [ ] Final report printed to stdout
- [ ] `--save` writes to `outputs/<task_id>.md`
- [ ] `--symbols` filters to specific assets
- [ ] `--verbose` activates `rich` live dashboard
- [ ] Total token count and estimated cost printed at end of every run

### B. Mandatory Excellence (from §13 — all required)
- [ ] **§13.1 Evolutionary Design**
  - [ ] `DISPATCH` dict is the sole extension point for new subtask types
  - [ ] "How to extend" section in README with ≤ 5-line example
  - [ ] No cross-node hardcoded references
- [ ] **§13.2 Observability**
  - [ ] JSON logs for all required events (see §13.2 table)
  - [ ] LangSmith documented in `.env.example`
  - [ ] `--verbose` rich dashboard implemented
  - [ ] Token summary printed on every run
- [ ] **§13.3 LLM Efficiency**
  - [ ] Executor has zero LLM calls — verified by code review
  - [ ] Error node has zero LLM calls
  - [ ] Token budget logged per call
  - [ ] `OPENAI_MODEL` configurable via `.env`
- [ ] **§13.4 Creative Application**
  - [ ] Live CoinGecko data (not mocked)
  - [ ] P&L table in output
  - [ ] BUY/SELL/HOLD with specific quantity
  - [ ] Works with only `OPENAI_API_KEY` set
- [ ] **§13.5 Visual Documentation**
  - [ ] 3 Mermaid diagrams in `docs/`
  - [ ] `docs/architecture.png` committed
  - [ ] State lifecycle diagram shows per-field evolution
  - [ ] Sample terminal output in README

### C. GitHub Repository
- [ ] **Private** repo with access for `@meryboth` and `@marianoFlock`
- [ ] `README.md` includes:
  - [ ] Problem statement (non-technical audience)
  - [ ] Framework: LangGraph — why chosen over CrewAI
  - [ ] Agent node descriptions (roles, inputs/outputs, tools)
  - [ ] All three architecture diagrams
  - [ ] Setup instructions: install → `.env` → `python main.py`
  - [ ] "How to extend" section (§13.1)
  - [ ] Sample output copy-paste
  - [ ] Limitations and next steps
- [ ] `db/schema.sql` committed with seed data
- [ ] `.env.example` committed with all vars documented
- [ ] Code is typed and follows node signature contract (§5.2)

### D. Executive Presentation (PDF, 3–5 slides)
- [ ] **Slide 1:** Problem — manual crypto decisions are slow and data-blind
- [ ] **Slide 2:** Architecture — Planner→Executor loop using `docs/architecture.png`
- [ ] **Slide 3:** Technical stack — LangGraph, CoinGecko, SQLite, GPT-4o, LangSmith
- [ ] **Slide 4:** Results — P&L table, signals, log trace, LangSmith screenshot
- [ ] **Slide 5:** Next steps — live exchange, fear&greed index node, alert system, web UI

### E. Optional
- [ ] Demo video (≤ 2 min) showing `python main.py --verbose` in terminal

---

## 15. Evaluation Criteria Mapping

| Criterion | Weight | Design Decisions Addressing It | §13 Link |
|-----------|--------|---------------------------------|----------|
| 🧠 Architectural Design | 30% | Planner→Executor self-loop (§5); conditional edges; typed state schema (§7); 3 Mermaid diagrams | §13.5 |
| ⚙️ Technical Solidity | 30% | CoinGecko free API (§9.1); SQLite DB layer (§8); graceful error handling in all nodes; JSON logging | §13.2, §13.3 |
| 🤝 Agent Collaboration | 20% | Planner emits machine-readable subtask list; Executor returns structured results; Forecaster consumes all; true dependency chain | §13.1, §13.3 |
| 📄 Documentation & Presentation | 20% | This SDD; 3-diagram README; sample output; slide outline using `architecture.png` | §13.4, §13.5 |

---

## 16. Open Questions & Risks

| # | Risk | Likelihood | Resolution |
|---|------|------------|------------|
| R1 | CoinGecko free tier rate limit (10–50 req/min) | Medium | Add `time.sleep(1.2)` between calls in executor; cache results in state |
| R2 | LLM outputs invalid JSON in Planner or Forecaster | Medium | Use `response_format={"type":"json_object"}` on the OpenAI call; fallback parser |
| R3 | SELL signal quantity exceeds held quantity | Low | Add post-parse validation in forecaster: `min(signal.quantity, holding.quantity)` |
| R4 | Tavily API key unavailable | Low | `fetch_news()` auto-falls back to DuckDuckGo — zero code change needed |
| R5 | LangGraph executor loop runs forever on persistent error | Low | Add `max_steps` guard: if `state["step"] > 50` → route to `error_node` |
| R6 | Empty portfolio DB on first run | Medium | `init_db()` in `main.py` seeds default data automatically |

---

*Document prepared as part of the AI Engineer (Agentic AI) Technical Challenge SDD.*  
*Project: CrytptoBros | Pattern: Planner → Executor | Framework: LangGraph | Version 2.1*
