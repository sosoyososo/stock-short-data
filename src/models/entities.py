"""
数据实体定义
"""
from dataclasses import dataclass, field
from datetime import datetime, date
from typing import Optional, List
from enum import Enum
import uuid


class PoolType(str, Enum):
    """股票池类型"""
    DAY_TRADE = "day_trade"
    SHORT_TERM = "short_term"


class RiskLevel(str, Enum):
    """风险等级"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class ActionType(str, Enum):
    """操作类型"""
    BUY = "buy"
    SELL = "sell"
    HOLD = "hold"


@dataclass
class TradingDay:
    """交易日实体"""
    date: date
    is_first_after_holiday: bool = False
    is_monday: bool = False
    special_event: Optional[str] = None

    def __post_init__(self):
        if isinstance(self.date, str):
            self.date = datetime.strptime(self.date, "%Y-%m-%d").date()
        self.is_monday = self.date.weekday() == 0


@dataclass
class MarketIndex:
    """大盘指数实体"""
    code: str
    name: str
    close: float
    change_pct: float
    volume: int
    turnover: float
    timestamp: datetime = field(default_factory=datetime.now)

    def is_positive(self) -> bool:
        return self.change_pct > 0

    def is_negative(self) -> bool:
        return self.change_pct < 0


@dataclass
class StockData:
    """个股数据实体"""
    code: str
    name: str
    close: float
    open: float
    high: float
    low: float
    change_pct: float
    volume: int
    turnover: float
    market_cap: Optional[float] = None
    is_limit_up: bool = False
    is_limit_down: bool = False
    consecutive_days: int = 0

    def __post_init__(self):
        # 判断涨跌停（简化处理，实际需要根据前日收盘价计算）
        if self.change_pct >= 9.9:
            self.is_limit_up = True
        elif self.change_pct <= -9.9:
            self.is_limit_down = True

    @property
    def is_st(self) -> bool:
        """判断是否为ST股票"""
        return "ST" in self.name.upper() or "ST" in self.name


@dataclass
class StockSuggestion:
    """股票建议实体"""
    stock_code: str
    stock_name: str
    reason: str
    buy_price_min: float
    buy_price_max: float
    stop_loss: float
    take_profit: float
    position_pct: float
    holding_days: int
    risk_level: RiskLevel
    success_prob: float  # 预估成功率 0-100

    def validate(self) -> bool:
        """验证建议参数的有效性"""
        if self.buy_price_min < self.stop_loss:
            return False
        if self.take_profit <= self.buy_price_max:
            return False
        if not 0 <= self.position_pct <= 100:
            return False
        if not 0 <= self.success_prob <= 100:
            return False
        return True


@dataclass
class TradeSuggestion:
    """交易建议实体"""
    stock: StockSuggestion
    action: ActionType
    target_date: date
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class StockPool:
    """股票池实体"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    trading_date: date = field(default_factory=date.today)
    pool_type: PoolType = PoolType.DAY_TRADE
    stocks: List[StockSuggestion] = field(default_factory=list)
    total_count: int = 0

    def __post_init__(self):
        self.total_count = len(self.stocks)


@dataclass
class MarketSummary:
    """大盘概况"""
    indices: List[MarketIndex]
    market_sentiment: str
    sentiment_score: float  # 0-100


@dataclass
class UpDownStats:
    """涨跌统计"""
    total: int = 0
    up: int = 0
    down: int = 0
    flat: int = 0
    limit_up: int = 0
    limit_down: int = 0

    @property
    def up_ratio(self) -> float:
        if self.total == 0:
            return 0.0
        return round(self.up / self.total * 100, 2)


@dataclass
class SectorFlow:
    """行业资金流向"""
    name: str
    net_capital_flow: float


@dataclass
class CapitalFlow:
    """资金流向"""
    net_inflow_main: float = 0.0
    net_inflow_retail: float = 0.0
    top_sectors_in: List[SectorFlow] = field(default_factory=list)
    top_sectors_out: List[SectorFlow] = field(default_factory=list)


@dataclass
class HotSector:
    """热点板块"""
    name: str
    change_pct: float
    up_count: int = 0
    total_count: int = 0
    net_capital_flow: float = 0.0


@dataclass
class ReviewItem:
    """建议点评项"""
    stock_code: str
    stock_name: str
    suggestion_type: str  # day_trade / short_term
    suggested_action: str
    actual_price_change: float
    executed: bool = False
    executed_price: Optional[float] = None
    result: str = "pending"  # profit/loss/flat/missed/pending
    deviation: str = ""


@dataclass
class HistoryReview:
    """历史点评"""
    review_date: date
    reviewed_date: date
    suggestions: List[ReviewItem] = field(default_factory=list)
    total_executed: int = 0
    total_profit: float = 0.0
    hit_rate: float = 0.0
    summary: str = ""

    def calculate_stats(self):
        """计算统计数据"""
        if not self.suggestions:
            return
        executed = [s for s in self.suggestions if s.executed]
        profitable = [s for s in executed if s.result == "profit"]

        self.total_executed = len(executed)
        self.hit_rate = round(len(profitable) / len(executed) * 100, 2) if executed else 0.0


@dataclass
class DailyReport:
    """每日报告"""
    report_date: date
    target_date: date
    market_summary: Optional[MarketSummary] = None
    up_down_stats: Optional[UpDownStats] = None
    capital_flow: Optional[CapitalFlow] = None
    hot_sectors: List[HotSector] = field(default_factory=list)
    day_trade_pool: Optional[StockPool] = None
    short_term_pool: Optional[StockPool] = None
    generated_at: datetime = field(default_factory=datetime.now)
    previous_review: Optional[HistoryReview] = None
