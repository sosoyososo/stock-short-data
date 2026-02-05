"""
个股数据采集器
使用腾讯财经API获取个股数据
"""
import logging
from datetime import datetime
from typing import List, Optional

from ..models.entities import StockData
from ..utils.config import load_settings
from ..utils.validators import validate_stock_data, sanitize_stock_code
from .tencent import TencentCollector, tencent_to_stock_data

logger = logging.getLogger(__name__)


class StockCollector:
    """个股数据采集器 - 使用腾讯API"""

    def __init__(self):
        self.config = load_settings()
        self.min_turnover = self.config.min_turnover
        self.min_market_cap = self.config.min_market_cap
        self.tencent_collector = TencentCollector()

    def collect(self, trading_date: Optional[str] = None) -> List[StockData]:
        """
        采集全市场个股数据

        Args:
            trading_date: 交易日期，格式 YYYY-MM-DD (腾讯API使用实时数据，此参数暂未使用)

        Returns:
            StockData列表
        """
        stocks = []

        try:
            # 使用腾讯API获取全A股数据
            tencent_quotes = self.tencent_collector.get_stocks()

            for quote in tencent_quotes:
                name = quote.name

                # 过滤ST股票
                if 'ST' in name.upper() or '*ST' in name.upper():
                    continue

                stock = tencent_to_stock_data(quote)

                # 验证数据
                is_valid, error = validate_stock_data(stock)
                if is_valid:
                    stocks.append(stock)
                else:
                    logger.warning(f"[WARN] Invalid stock data {stock.code}: {error}")

            if stocks:
                logger.info(f"[OK] Successfully collected {len(stocks)} stocks from Tencent API")
            else:
                logger.warning("[WARN] No stocks collected - Tencent API may have returned empty data")

        except Exception as e:
            logger.error(f"[ERROR] Failed to fetch stock data from Tencent: {e}")
            raise RuntimeError(f"Failed to collect stock data: {e}")

        return stocks

    def collect_by_codes(self, codes: List[str], trading_date: Optional[str] = None) -> List[StockData]:
        """
        按股票代码采集数据

        Args:
            codes: 股票代码列表
            trading_date: 交易日期

        Returns:
            StockData列表
        """
        all_stocks = self.collect(trading_date)
        code_set = set(sanitize_stock_code(c) for c in codes)

        return [s for s in all_stocks if s.code in code_set]

    def get_limit_up_stocks(self, trading_date: Optional[str] = None) -> List[StockData]:
        """
        获取涨停股票列表
        """
        stocks = self.collect(trading_date)
        return [s for s in stocks if s.is_limit_up]

    def get_limit_down_stocks(self, trading_date: Optional[str] = None) -> List[StockData]:
        """
        获取跌停股票列表
        """
        stocks = self.collect(trading_date)
        return [s for s in stocks if s.is_limit_down]
