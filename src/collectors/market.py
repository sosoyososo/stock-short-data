"""
大盘指数采集器
使用腾讯财经API获取大盘指数数据
"""
import logging
from datetime import datetime
from typing import List, Optional

from ..models.entities import MarketIndex
from ..utils.config import load_settings
from ..utils.validators import validate_market_index
from .tencent import TencentCollector, tencent_to_market_index

logger = logging.getLogger(__name__)


class MarketCollector:
    """大盘指数采集器 - 使用腾讯API"""

    def __init__(self):
        self.config = load_settings()
        self.tencent_collector = TencentCollector()
        # 指数代码映射 (标准代码 -> 名称)
        self.index_mapping = {
            '000001.SH': '上证指数',
            '399001.SZ': '深证成指',
            '399006.SZ': '创业板指',
            '000688.SH': '科创50',
            '899050.BJ': '北证50'
        }

    def collect(self, trading_date: Optional[str] = None) -> List[MarketIndex]:
        """
        采集大盘指数数据

        Args:
            trading_date: 交易日期，格式 YYYY-MM-DD (腾讯API使用实时数据，此参数暂未使用)

        Returns:
            MarketIndex列表
        """
        indices = []

        try:
            # 使用腾讯API获取指数数据
            tencent_indices = self.tencent_collector.get_indices()

            for tencent_idx in tencent_indices:
                # 转换代码格式: sh000001 -> 000001.SH
                code = self._convert_code(tencent_idx.code)
                name = self.index_mapping.get(code, tencent_idx.name)

                if code in self.index_mapping:
                    index = tencent_to_market_index(tencent_idx)
                    index.code = code
                    index.name = name

                    # 验证数据
                    is_valid, error = validate_market_index(index)
                    if is_valid:
                        indices.append(index)
                    else:
                        logger.warning(f"[WARN] Invalid market index {code}: {error}")

            if indices:
                logger.info(f"[OK] Successfully collected {len(indices)} market indices from Tencent API")
            else:
                logger.warning("[WARN] No market indices collected - Tencent API may have returned empty data")

        except Exception as e:
            logger.error(f"[ERROR] Failed to fetch market indices from Tencent: {e}")
            raise RuntimeError(f"Failed to collect market indices: {e}")

        return indices

    def _convert_code(self, tencent_code: str) -> str:
        """
        转换腾讯API代码格式为标准格式
        sh000001 -> 000001.SH
        sz399001 -> 399001.SZ
        """
        if tencent_code.startswith('sh'):
            return f"{tencent_code[2:]}.SH"
        elif tencent_code.startswith('sz'):
            return f"{tencent_code[2:]}.SZ"
        return tencent_code.upper()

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
