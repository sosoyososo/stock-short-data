"""
个股数据采集器
"""
import logging
from datetime import datetime
from typing import List, Optional

from ..models.entities import StockData
from ..utils.config import load_settings
from ..utils.validators import validate_stock_data, sanitize_stock_code
from ..utils.network import get_direct_session, retry_request, RetryableRequestException

logger = logging.getLogger(__name__)


class StockCollector:
    """个股数据采集器"""

    def __init__(self):
        self.config = load_settings()
        self.min_turnover = self.config.min_turnover
        self.min_market_cap = self.config.min_market_cap
        # Use direct session with config proxy settings
        self.session = get_direct_session(
            proxy=self.config.proxy,
        )

    def collect(self, trading_date: Optional[str] = None) -> List[StockData]:
        """
        采集全市场个股数据

        Args:
            trading_date: 交易日期，格式 YYYY-MM-DD

        Returns:
            StockData列表
        """
        stocks = []

        try:
            # 直接调用东方财富API获取全A股实时数据
            url = "https://push2.eastmoney.com/api/qt/clist/get"
            params = {
                'pn': '1',
                'pz': '5000',
                'po': '1',
                'np': '1',
                'ut': 'bd1d9ddb04089700cf9c27f6f7426281',
                'fltt': '2',
                'invt': '2',
                'fid': 'f12',
                'fs': 'm:0+t:6,m:0+t:80,m:1+t:2,m:1+t:23,m:0+t:81',
                'fields': 'f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f24,f25,f22,f11,f62,f128,f136,f115,f152'
            }

            # Use retry_request for robust connection handling
            response = retry_request(
                url,
                self.session,
                params=params,
                max_retries=5,
                initial_delay=1.0,
                max_delay=30.0,
            )
            response.raise_for_status()
            data = response.json()

            if data.get('data') and data['data'].get('list'):
                stock_list = data['data']['list']

                for item in stock_list:
                    try:
                        code = sanitize_stock_code(str(item.get('f12', '')))
                        name = str(item.get('f14', ''))

                        # 跳过无效数据
                        close = item.get('f2', 0)
                        if close == 0 or close == '-':
                            continue

                        # 过滤ST股票
                        if 'ST' in name.upper() or '*ST' in name.upper():
                            continue

                        # 解析涨跌幅
                        change_pct = item.get('f3', 0)
                        if change_pct == '-':
                            change_pct = 0

                        # 解析成交量
                        volume = item.get('f6', 0)

                        # 解析成交额
                        turnover = item.get('f8', 0)
                        if turnover == '-':
                            turnover = 0

                        stock = StockData(
                            code=code,
                            name=name,
                            close=float(close),
                            open=float(item.get('f4', 0)) if item.get('f4') != '-' else 0.0,
                            high=float(item.get('f15', 0)) if item.get('f15') != '-' else 0.0,
                            low=float(item.get('f16', 0)) if item.get('f16') != '-' else 0.0,
                            change_pct=float(change_pct),
                            volume=int(volume) if volume else 0,
                            turnover=float(turnover) if turnover else 0.0
                        )

                        # 验证数据
                        is_valid, error = validate_stock_data(stock)
                        if is_valid:
                            stocks.append(stock)
                        else:
                            logger.warning(f"[WARN] Invalid stock data {code}: {error}")

                    except (KeyError, ValueError, TypeError) as e:
                        logger.warning(f"[WARN] Failed to process stock: {e}")
                        continue

            if stocks:
                logger.info(f"[OK] Successfully collected {len(stocks)} stocks")
            else:
                logger.warning("[WARN] No stocks collected - API may have returned empty data")

        except RetryableRequestException as e:
            logger.error(f"[ERROR] Failed to fetch stock data after retries: {e}")
            raise RuntimeError(f"Failed to collect stock data after multiple attempts: {e}")
        except Exception as e:
            logger.error(f"[ERROR] Unexpected error fetching stock data: {e}")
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
