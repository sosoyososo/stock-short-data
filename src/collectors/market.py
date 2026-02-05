"""
大盘指数采集器
"""
import logging
from datetime import datetime
from typing import List, Optional

from ..models.entities import MarketIndex
from ..utils.config import load_settings
from ..utils.validators import validate_market_index
from ..utils.network import get_direct_session, retry_request, RetryableRequestException

logger = logging.getLogger(__name__)


class MarketCollector:
    """大盘指数采集器"""

    def __init__(self):
        self.config = load_settings()
        self.index_mapping = {
            '000001.SH': '上证指数',
            '399001.SZ': '深证成指',
            '399006.SZ': '创业板指',
            '000688.SH': '科创50',
            '899050.BJ': '北证50'
        }
        # Use direct session with config proxy settings
        self.session = get_direct_session(
            proxy=self.config.proxy,
        )

    def collect(self, trading_date: Optional[str] = None) -> List[MarketIndex]:
        """
        采集大盘指数数据

        Args:
            trading_date: 交易日期，格式 YYYY-MM-DD

        Returns:
            MarketIndex列表
        """
        indices = []

        try:
            # 直接调用东方财富API获取实时行情
            url = "https://push2.eastmoney.com/api/qt/clist/get"
            params = {
                'pn': '1',
                'pz': '100',
                'po': '1',
                'np': '1',
                'ut': 'bd1d9ddb04089700cf9c27f6f7426281',
                'fltt': '2',
                'invt': '2',
                'fid': 'f12',
                'fs': 'm:1+t:1',  # 指数
                'fields': 'f1,f2,f3,f4,f5,f6,f7,f8,f9,f10,f12,f13,f14,f15,f16,f17,f18,f20,f21,f23,f24,f25,f26,f22,f33,f11,f62,f128,f136,f115,f152'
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
                df_data = data['data']['list']

                for code, name in self.index_mapping.items():
                    try:
                        # 匹配指数代码
                        for item in df_data:
                            if item.get('f12') == code.split('.')[0]:
                                index = MarketIndex(
                                    code=code,
                                    name=name,
                                    close=float(item.get('f2', 0)),
                                    change_pct=float(item.get('f3', 0)),
                                    volume=int(item.get('f6', 0)),
                                    turnover=float(item.get('f8', 0)) if item.get('f8') else 0.0,
                                    timestamp=datetime.now()
                                )

                                # 验证数据
                                is_valid, error = validate_market_index(index)
                                if is_valid:
                                    indices.append(index)
                                else:
                                    logger.warning(f"[WARN] Invalid market index {code}: {error}")
                                break
                    except (KeyError, IndexError, ValueError) as e:
                        logger.warning(f"[WARN] Failed to collect index {code}: {e}")
                        continue

            if indices:
                logger.info(f"[OK] Successfully collected {len(indices)} market indices")
            else:
                logger.warning("[WARN] No market indices collected - API may have returned empty data")

        except RetryableRequestException as e:
            logger.error(f"[ERROR] Failed to fetch market indices after retries: {e}")
            raise RuntimeError(f"Failed to collect market indices after multiple attempts: {e}")
        except Exception as e:
            logger.error(f"[ERROR] Unexpected error fetching market indices: {e}")
            raise RuntimeError(f"Failed to collect market indices: {e}")

        return indices

    def collect_single(self, code: str) -> Optional[MarketIndex]:
        """
        采集单个指数

        Args:
            code: 指数代码

        Returns:
            MarketIndex 或 None
        """
        name = self.index_mapping.get(code)

        if not name:
            print(f"[WARN] Unknown index code: {code}")
            return None

        indices = self.collect()
        for idx in indices:
            if idx.code == code:
                return idx

        return None
