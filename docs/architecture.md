# CrytptoBros Architecture Diagrams

## Diagram 1: High-Level Architecture Flowchart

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

## Diagram 2: Runtime Sequence Diagram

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

    loop For each pending subtask (executor loop)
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

## Diagram 3: State Lifecycle — Field Evolution

```mermaid
stateDiagram-v2
    [*] --> Initial: user invokes graph

    state Initial {
        task_id ✓
        portfolio ✓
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
        execution_results: []
        trading_signals: []
        status: success
    }

    AfterPlanner --> AfterExecutor: executor_node ×7

    state AfterExecutor {
        subtasks: [7 items, completed=true]
        execution_results: [7 results]
        trading_signals: []
        status: success
    }

    AfterExecutor --> AfterForecaster: forecaster_node

    state AfterForecaster {
        subtasks: [7 items, completed=true]
        execution_results: [7 results]
        trading_signals: [3 signals]
        status: success
    }

    AfterForecaster --> Final: reporter_node

    state Final {
        final_report: "# CrytptoBros Trading Brief..."
        status: success
    }

    Final --> [*]
```
