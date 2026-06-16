# 📊 CrytptoBros — Autonomous Cryptocurrency Trading Agent

**CrytptoBros** is a proof-of-concept multi-agent system that analyzes your cryptocurrency portfolio and generates actionable trading recommendations. It uses a **Planner → Executor** agentic pattern built on **LangGraph** to decompose complex analysis into manageable subtasks, gather live market data, and synthesize recommendations using GPT-4o.

## The Problem

Making informed cryptocurrency trading decisions requires analyzing multiple data streams simultaneously:
- **Live market prices** — How much is each asset worth right now?
- **Historical trends** — Is the price trending up or down over 30 days?
- **Market sentiment** — What are traders and analysts saying about this asset?
- **Portfolio context** — How much do I own, what was my cost basis, and what's my P&L?

Doing this manually for even 3–5 assets is time-consuming and error-prone. **CrytptoBros automates this analysis** by coordinating multiple agents to gather and synthesize the data, then deliver a structured trading brief with specific BUY/SELL/HOLD signals and quantities.

## Key Features

✅ **Reads your portfolio from a local SQLite database** — No cloud infrastructure required  
✅ **Planner agent decomposes analysis into subtasks** — Dynamic task generation based on portfolio size  
✅ **Executor agent loops through data-gathering tasks** — Fetches prices, history, and sentiment  
✅ **Forecaster agent generates BUY/SELL/HOLD signals** — With confidence levels and rationale  
✅ **Reporter formats output as a Markdown trading brief** — P&L table + signal details  
✅ **Structured JSON logging** — Trace every agent transition and LLM call  
✅ **Works with free APIs only** — CoinGecko (no key) + Tavily fallback to DuckDuckGo  
✅ **Single-command execution** — `python main.py` to analyze all holdings  

## Architecture

### Agentic Pattern: Planner → Executor Loop

```
Portfolio DB
     │
     ▼
┌─────────────┐     subtask list      ┌──────────────────┐
│   PLANNER   │ ──────────────────►   │    EXECUTOR      │
│  (strategist)│ ◄─────────────────── │  (data gatherer) │
└─────────────┘     results           └──────────────────┘
        ↓                                      │
        └──────────────────────────────────────┘
                   (loop until done)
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

**Why this pattern?**
- The **Planner** reads your portfolio and decides what data is needed (e.g., "fetch price", "get 30-day history", "search for sentiment")
- The **Executor** runs each subtask in a loop, gathering results without LLM calls (pure data fetching)
- The loop is self-managed by **LangGraph** — the graph automatically re-enters the Executor until all subtasks are done
- Once complete, the **Forecaster** analyzes all gathered data and generates signals
- The **Reporter** formats the output as human-readable Markdown

### System Diagram

![Architecture Overview](docs/architecture.md)

See `docs/architecture.md` for three detailed Mermaid diagrams:
1. **High-Level Architecture** — All nodes, edges, and external systems
2. **Runtime Sequence** — Message flow between DB, APIs, LLM, and agents
3. **State Lifecycle** — How `TradingState` evolves field-by-field through each node

## Setup

### Prerequisites

- **Python 3.11+**
- **Google API key** (required for Gemini LLM calls)
- **LangSmith API key** (for cloud tracing dashboard)
- Optional: **Tavily API key** (for premium news search; DuckDuckGo is the free fallback)

### Installation

```bash
# Clone the repo
git clone https://github.com/yourusername/CrytptoBros.git
cd CrytptoBros

# Create a virtual environment
python -m venv venv
source venv/bin/activate  # on Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template and fill in your keys
cp .env.example .env
# Edit .env with:
#   - GOOGLE_API_KEY (from https://aistudio.google.com/app/apikey)
#   - LANGCHAIN_API_KEY (from https://smith.langchain.com)
#   - Optional: TAVILY_API_KEY (from https://www.tavily.com)
```

### Environment Variables

```env
# Required
GOOGLE_API_KEY=...            # Your Google API key (from Google AI Studio)
GOOGLE_MODEL=gemini-1.5-flash # or gemini-1.5-pro for higher quality

# LangSmith Tracing (all required for cloud dashboard)
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=ls__...     # Your LangSmith API key
LANGCHAIN_PROJECT=CrytptoBros-poc

# Optional
TAVILY_API_KEY=tvly-...       # Premium news search (free fallback: DuckDuckGo)
DB_PATH=CrytptoBros.db
```

### Initialize the Database

The first run will automatically create `CrytptoBros.db` and seed it with sample holdings (BTC: 0.5, ETH: 3.0, SOL: 20). To use your own holdings, edit `db/schema.sql` before running.

## Usage

### Basic Analysis

```bash
# Analyze all holdings in the database
python main.py

# Analyze specific assets only
python main.py --symbols BTC ETH

# See live progress dashboard
python main.py --verbose

# Save report to outputs/
python main.py --save
```

### Sample Output

```
🚀 CrytptoBros starting... analyzing 3 asset(s): BTC, ETH, SOL

# 📊 CrytptoBros Trading Brief
**Task ID:** a1b2c3d4 | **Generated:** 2025-01-15 10:30 UTC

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

---
*This is advisory output only. Perform your own due diligence before trading.*

⏱️  Total time: 4.2s
🧠 LLM tokens: 1842 input + 612 output = 2454 total
💰 Estimated cost (Gemini): $0.0011
```

## Technical Stack

| Layer | Technology | Why? |
|-------|-----------|------|
| **Orchestration** | LangGraph 0.2.x | Typed state, conditional routing, self-loop executor pattern |
| **LLM** | Google Gemini 1.5 (Flash/Pro) | Strong reasoning, low latency, cost-effective |
| **Tracing** | LangSmith | Real-time dashboard, token tracking, error debugging |
| **Portfolio DB** | SQLite | Zero infrastructure, perfect for local POC |
| **Market Data** | CoinGecko Free API | No API key required, covers price + 30d history |
| **News/Sentiment** | Tavily (premium) / DuckDuckGo (free) | Current news for sentiment analysis |
| **Logging** | Python `logging` + JSON formatter | Structured logs, cloud tracing via LangSmith |
| **CLI** | argparse + rich | Standard argument parsing + optional dashboard |

## Agent Nodes

### 🧠 Planner Node
**Role:** Strategist / Task Decomposer

Given portfolio holdings, the Planner uses an LLM to produce a structured list of subtasks:
1. `fetch_price` — Get current USD prices for all symbols
2. `fetch_history` — Get 30-day OHLCV data per symbol
3. `fetch_news` — Get recent news and sentiment per symbol

**LLM calls:** 1 per run  
**Output:** List of subtasks with type, params, and unique IDs

### ⚙️ Executor Node
**Role:** Data Gatherer / Task Runner

Processes **one subtask per invocation** in a loop:
- Dispatches to the appropriate tool (CoinGecko or news API)
- Marks subtask complete and stores result
- Returns to graph, which checks for pending subtasks
- If more remain → re-enter Executor; if all done → advance to Forecaster

**LLM calls:** 0 (pure tool dispatch)  
**Output:** Appends result to `execution_results` list

### 📈 Forecaster Node
**Role:** Trading Signal Generator

Analyzes all gathered data and generates BUY/SELL/HOLD signals per asset:
- Considers current price, 30-day trend, news sentiment, and portfolio P&L
- Outputs structured signal with confidence, quantity, rationale, and optional price targets

**LLM calls:** 1 per run  
**Output:** List of `TradingSignal` objects

### 📄 Reporter Node
**Role:** Output Formatter

Formats the trading brief as Markdown:
- Portfolio summary table (P&L per asset)
- One section per asset with signal, confidence, rationale, and targets
- Footer with disclaimer

**LLM calls:** 0 (template formatting)  
**Output:** Markdown string, optionally saved to file

### ⚠️ Error Node
**Role:** Error Handler

Gracefully catches and reports accumulated errors from any failed node.

**LLM calls:** 0  
**Output:** Error report as Markdown

## Observability

### Layer 1: Structured JSON Logs

Every node entry, LLM call, tool invocation, and error is logged as JSON:

```json
{"timestamp": "2025-01-15T10:30:00Z", "level": "INFO", "agent": "planner_node", "message": "entry", "task_id": "abc-123", "step": 0}
{"timestamp": "2025-01-15T10:30:02Z", "level": "INFO", "agent": "planner_node", "message": "plan_ready", "task_id": "abc-123", "subtask_count": 7}
{"timestamp": "2025-01-15T10:30:03Z", "level": "INFO", "agent": "executor_node", "message": "executing_subtask", "subtask_type": "fetch_price", "subtask_id": "t1"}
{"timestamp": "2025-01-15T10:30:04Z", "level": "INFO", "agent": "coingecko_tool", "message": "price_fetched", "symbols": ["bitcoin","ethereum","solana"], "status": 200}
```

Logs go to **stderr** by default. Capture with:
```bash
python main.py 2> logs.json
```

### Layer 2: LangSmith Cloud Tracing (Enabled by Default)

Full cloud tracing is pre-configured in `.env.example`. Set your LangSmith API key to see:
- Real-time node execution traces
- LLM prompts and responses
- Token usage per call
- Error debugging
- Performance metrics

In your `.env`:
```env
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=ls__...           # Get from https://smith.langchain.com
LANGCHAIN_PROJECT=CrytptoBros-poc
```

Then visit your LangSmith project dashboard to see traces appear in real-time as you run the agent.

### Layer 3: Rich CLI Dashboard

```bash
python main.py --verbose
```

Shows a live table with agent status and elapsed time:

```
🚀 CrytptoBros starting... analyzing 3 asset(s): BTC, ETH, SOL

[0.5s] ✅ planner_node: (7 subtasks)
[1.2s] ✅ executor_node: (1/7)
[2.1s] ✅ executor_node: (2/7)
[2.9s] ✅ executor_node: (3/7)
[3.7s] ✅ executor_node: (4/7)
[4.5s] ✅ executor_node: (5/7)
[5.3s] ✅ executor_node: (6/7)
[6.1s] ✅ executor_node: (7/7)
[6.9s] ✅ forecaster_node: (3 signals)
[7.2s] ✅ reporter_node: (1 report)
```

## How to Extend

The system is designed for **zero-modification extension**. Add new data sources or analysis nodes without touching existing code.

### Add a New Data Source (e.g., `fetch_onchain_metrics`)

**Step 1:** Create a new tool in `tools/`:

```python
# tools/onchain_tool.py
def fetch_onchain_metrics(symbol: str) -> dict:
    """Fetch on-chain metrics (whale addresses, transaction volume, etc.)"""
    # Call some API and return structured data
    return {"symbol": symbol, "whale_addresses": 42, "tx_volume": 1_000_000}
```

**Step 2:** Register in `agents/executor_agent.py` (that's it!):

```python
DISPATCH = {
    "fetch_price": fetch_price,
    "fetch_history": fetch_history,
    "fetch_news": fetch_news,
    "fetch_onchain": fetch_onchain_metrics,  # ← add one line
}
```

**Step 3:** The Planner can now emit subtasks with `type: "fetch_onchain"` — no changes to graph, orchestrator, or other agents needed.

### Add a New Agent Node (e.g., `risk_analyzer_node`)

**Step 1:** Create the node in `agents/`:

```python
# agents/risk_agent.py
def risk_analyzer_node(state: TradingState) -> dict:
    """Analyze portfolio risk (correlations, volatility, etc.)"""
    # Process state["trading_signals"] and state["holdings"]
    risk_assessment = { ... }
    return {"risk_assessment": risk_assessment, "status": "success", "step": state["step"] + 1}
```

**Step 2:** Add to the graph in `orchestrator/graph.py` (2 lines):

```python
graph.add_node("risk_analyzer_node", risk_analyzer_node)
graph.add_edge("forecaster_node", "risk_analyzer_node")
graph.add_edge("risk_analyzer_node", "reporter_node")
```

**Step 3:** Update `TradingState` in `utils/schemas.py` if needed (optional field):

```python
class TradingState(TypedDict):
    ...
    risk_assessment: Optional[dict]  # ← add
```

## LLM Efficiency

**Hard requirement: ≤ 3 LLM calls per run**, regardless of portfolio size.

| Node | Calls | Justification |
|------|-------|---------------|
| Planner | 1 | Task decomposition requires language reasoning |
| Executor | 0 | Tool dispatch is deterministic |
| Forecaster | 1 | Signal generation requires financial reasoning |
| Reporter | 0 | Template formatting, no LLM needed |
| **Total** | **≤ 3** | Hard ceiling |

**Token budgets** (targets, logged and tracked):
- Planner: < 500 input, < 400 output
- Forecaster: < 2000 input, < 600 output
- Total per run: < 4000 input, < 1800 output

Run any command and see token usage at the end:

```
🧠 LLM tokens: 1842 input + 612 output = 2454 total
💰 Estimated cost: $0.0042
```

## File Structure

```
CrytptoBros/
├── README.md                        # This file
├── SPEC.md                          # Full system specification
├── main.py                          # Entry point
├── .env.example                     # Environment template
├── requirements.txt                 # Dependencies
│
├── db/
│   ├── schema.sql                   # CREATE TABLE + seed data
│   └── portfolio_db.py              # get_holdings(), init_db()
│
├── agents/
│   ├── planner_agent.py             # Task decomposer
│   ├── executor_agent.py            # Subtask dispatcher + loop
│   ├── forecaster_agent.py          # Signal generator
│   ├── reporter_agent.py            # Output formatter
│   └── error_agent.py              # Error handler
│
├── tools/
│   ├── coingecko_tool.py            # fetch_price(), fetch_history()
│   └── news_tool.py                 # fetch_news() with fallback
│
├── orchestrator/
│   └── graph.py                     # LangGraph StateGraph setup
│
├── utils/
│   ├── schemas.py                   # TypedDict definitions
│   └── logger.py                    # JSON structured logger
│
├── docs/
│   └── architecture.md              # Three Mermaid diagrams
│
└── outputs/                         # Generated reports (gitignored)
```

## Limitations & Next Steps

### Current Limitations
- **Advisory only** — Does not execute real trades
- **Portfolio DB is local SQLite** — No multi-user support
- **Polling prices only** — No real-time streaming (sufficient for POC)
- **No fine-tuned financial models** — Relies on LLM reasoning

### Future Extensions
- 🔄 **Real exchange integration** — Connect to Binance or Coinbase APIs for live order execution
- 📊 **Fear & Greed Index node** — Add sentiment index as an additional data source
- 🚨 **Alert system** — Push notifications when signals trigger
- 🖥️ **Web UI** — Django/FastAPI dashboard with portfolio management
- 💾 **Signal history** — Track past recommendations and actual outcomes
- 🧪 **Backtesting framework** — Evaluate signal quality on historical data

## Evaluating CrytptoBros

### Design Excellence
✅ **Evolutionary design** — Add new subtask types or agent nodes with zero modifications to existing code  
✅ **Observability** — Structured JSON logs, LangSmith tracing, rich CLI dashboard  
✅ **LLM efficiency** — Hard ceiling of 3 LLM calls per run, regardless of portfolio size  
✅ **Creative application** — Real live market data, actionable signals, personal portfolio analysis  
✅ **Visual documentation** — 3 Mermaid diagrams showing architecture, sequence, and state lifecycle  

### Technical Solidity
✅ **LangGraph** — Typed state, conditional routing, self-loop executor pattern  
✅ **Error handling** — Graceful fallbacks and error node routing  
✅ **Structured logging** — JSON format, optional cloud tracing  
✅ **Free APIs** — CoinGecko (no key) + DuckDuckGo fallback  
✅ **Type hints** — Full type annotations via TypedDict  

### Demo Script (30 seconds)

```bash
# 1. Show the database
cat db/schema.sql | head -10
# "BTC: 0.5, ETH: 3.0, SOL: 20"

# 2. Run the analysis
python main.py --verbose

# 3. See output
# → Planner creates 7 subtasks
# → Executor loops 7 times, fetching prices, history, news
# → Forecaster generates 3 signals
# → Reporter formats trading brief with P&L table
```

## License

MIT License — See LICENSE file for details.

## Contact

For questions or feedback, reach out to the project maintainers.

---

*Built with LangGraph. Trades crypto data, not real money.* 🚀📊
