"""
资金流向采集器
"""
import logging
from typing import List, Optional, Any

logger = logging.getLogger(__name__)

# Try to import akshare, but make it optional
try:
    import akshare as ak
    AKSHARE_AVAILABLE = True
except ImportError:
    AKSHARE_AVAILABLE = False
    ak = None

from ..models.entities import CapitalFlow, SectorFlow
from ..utils.config import load_settings


class FundCollector:
    """资金流向采集器"""

    def __init__(self):
        self.config = load_settings()

    def collect(self, trading_date: Optional[str] = None) -> CapitalFlow:
        """
        采集资金流向数据

        Args:
            trading_date: 交易日期，格式 YYYY-MM-DD

        Returns:
            CapitalFlow对象
        """
        try:
            # 获取全市场资金流向
            df = ak.stock_market_fund_flow()

            # 计算主力净流入
            net_main = 0.0
            net_retail = 0.0

            if '主力净流入-净额' in df.columns:
                net_main = self._parse_value(df['主力净流入-净额'].iloc[-1]) if not df.empty else 0.0
            if '小单净流入-净额' in df.columns:
                net_retail = self._parse_value(df['小单净流入-净额'].iloc[-1]) if not df.empty else 0.0

            # 获取流入最多的行业
            top_in = self._get_top_sectors(df, '净流入', ascending=False)

            # 获取流出最多的行业
            top_out = self._get_top_sectors(df, '净流入', ascending=True)

            return CapitalFlow(
                net_inflow_main=net_main,
                net_inflow_retail=net_retail,
                top_sectors_in=top_in[:5],
                top_sectors_out=top_out[:5]
            )

        except Exception as e:
            logger.warning(f"[WARN] Failed to fetch fund flow data: {e}")
            # 返回空的CapitalFlow而不是抛出异常
            return CapitalFlow()

    def collect_industry_flow(self, trading_date: Optional[str] = None) -> List[SectorFlow]:
        """
        采集行业资金流向

        Args:
            trading_date: 交易日期

        Returns:
            SectorFlow列表
        """
        try:
            df = ak.stock_fund_flow_industry()

            sectors = []
            for _, row in df.iterrows():
                name = row.get('行业', row.iloc[1] if len(row) > 1 else str(_))
                net_flow = self._parse_value(row.get('净额', 0))

                sectors.append(SectorFlow(
                    name=str(name),
                    net_capital_flow=net_flow
                ))

            return sorted(sectors, key=lambda x: x.net_capital_flow, reverse=True)

        except Exception as e:
            logger.warning(f"[WARN] Failed to fetch industry flow: {e}")
            return []

    def collect_concept_flow(self, trading_date: Optional[str] = None) -> List[SectorFlow]:
        """
        采集概念资金流向

        Args:
            trading_date: 交易日期

        Returns:
            SectorFlow列表
        """
        try:
            # 尝试获取概念资金流向
            df = ak.stock_concept_fund_flow()

            sectors = []
            for _, row in df.iterrows():
                name = row.get('名称', row.iloc[0])
                net_flow = self._parse_value(row.get('净流入', 0))

                sectors.append(SectorFlow(
                    name=str(name),
                    net_capital_flow=net_flow
                ))

            return sorted(sectors, key=lambda x: x.net_capital_flow, reverse=True)

        except Exception as e:
            logger.warning(f"[WARN] Failed to fetch concept flow: {e}")
            return []

    def _get_top_sectors(self, df: Any, column: str, ascending: bool) -> List[SectorFlow]:
        """
        获取资金流入/流出最多的行业
        """
        sectors = []

        # 确定行业列名
        name_col = '行业' if '行业' in df.columns else df.columns[0]

        for _, row in df.iterrows():
            try:
                name = row[name_col]
                net_flow = self._parse_value(row.get(column, 0))

                sectors.append(SectorFlow(
                    name=str(name),
                    net_capital_flow=net_flow
                ))
            except (KeyError, IndexError):
                continue

        return sorted(sectors, key=lambda x: x.net_capital_flow, reverse=not ascending)

    def _parse_value(self, value) -> float:
        """解析资金数值"""
        if value == '-' or value is None:
            return 0.0
        try:
            if isinstance(value, str):
                value = value.replace(',', '').strip()
                if value.endswith('亿'):
                    return float(value[:-1]) * 1e8
                elif value.endswith('万'):
                    return float(value[:-1]) * 1e4
                return float(value)
            return float(value)
        except (ValueError, TypeError):
            return 0.0
