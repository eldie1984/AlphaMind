from typing import Optional, TypedDict


class Holding(TypedDict):
    symbol: str
    coingecko_id: str
    quantity: float
    avg_buy_price: float


class Subtask(TypedDict):
    id: str
    type: str
    params: dict
    completed: bool
    result: Optional[dict]


class TradingSignal(TypedDict):
    symbol: str
    current_price: float
    avg_buy_price: float
    pnl_pct: float
    signal: str
    quantity: float
    confidence: str
    rationale: str
    price_target: Optional[float]
    stop_loss: Optional[float]


class TradingState(TypedDict):
    task_id: str
    portfolio: list[str]
    holdings: list[Holding]
    subtasks: list[Subtask]
    execution_results: list[dict]
    trading_signals: list[TradingSignal]
    portfolio_summary: Optional[dict]
    final_report: Optional[str]
    status: str
    errors: list[str]
    step: int
