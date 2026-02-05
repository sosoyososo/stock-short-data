"""
龙虎榜数据采集器
"""
import akshare as ak
from datetime import datetime, date
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from enum import Enum

from ..models.entities import StockData
from ..utils.validators import sanitize_stock_code


class LHBType(Enum):
    """龙虎榜类型"""
    BUY = "买入"
    SELL = "卖出"


@dataclass
class LHBEntry:
    """龙虎榜条目"""
    stock_code: str
    stock_name: str
    broker: str
    net_amount: float
    buy_sell_type: LHBType
    rank: int  # 排名


@dataclass
class LHBData:
    """龙虎榜数据"""
    trading_date: date
    stock: Optional[StockData]
    entries: List[LHBEntry]
    total_buy: float
    total_sell: float
    net_amount: float


class TradeCollector:
    """龙虎榜数据采集器"""

    def __init__(self):
        pass

    def collect(self, trading_date: Optional[str] = None) -> List[LHBData]:
        """
        采集龙虎榜数据

        Args:
            trading_date: 交易日期，格式 YYYY-MM-DD

        Returns:
            LHBData列表
        """
        lhb_data_list = []

        try:
            # 获取当日龙虎榜数据
            if trading_date:
                # 格式化日期为 YYYYMMDD
                date_str = trading_date.replace('-', '')
                df = ak.stock_lhb_detail_em(start_date=date_str, end_date=date_str)
            else:
                # 获取最近的数据
                df = ak.stock_lhb_detail_em()

            if df is None or df.empty:
                print(f"[WARN] No LHB data for date: {trading_date}")
                return []

            # 获取所有上榜股票
            stocks = df.groupby(['代码', '名称'])

            for (code, name), group in stocks:
                stock_code = sanitize_stock_code(str(code))
                stock_name = str(name)

                entries = []
                total_buy = 0.0
                total_sell = 0.0

                for idx, row in group.iterrows():
                    try:
                        broker = row.get('营业部名称', '')
                        net_amount = self._parse_amount(row.get('净买入额', 0))
                        buy_sell = LHBType.BUY if net_amount > 0 else LHBType.SELL

                        if buy_sell == LHBType.BUY:
                            total_buy += abs(net_amount)
                        else:
                            total_sell += abs(net_amount)

                        entries.append(LHBEntry(
                            stock_code=stock_code,
                            stock_name=stock_name,
                            broker=broker,
                            net_amount=net_amount,
                            buy_sell_type=buy_sell,
                            rank=len(entries) + 1
                        ))
                    except (KeyError, ValueError) as e:
                        print(f"[WARN] Failed to parse LHB entry: {e}")
                        continue

                # 创建简化的StockData（仅包含代码和名称）
                stock = StockData(
                    code=stock_code,
                    name=stock_name,
                    close=0,  # 龙虎榜数据可能不包含价格
                    open=0,
                    high=0,
                    low=0,
                    change_pct=0,
                    volume=0,
                    turnover=0
                )

                lhb_data_list.append(LHBData(
                    trading_date=date.today(),
                    stock=stock,
                    entries=entries,
                    total_buy=total_buy,
                    total_sell=total_sell,
                    net_amount=total_buy - total_sell
                ))

        except Exception as e:
            print(f"[ERROR] Failed to fetch LHB data: {e}")
            # 返回空列表而不是抛出异常
            return []

        return lhb_data_list

    def collect_top_buyers(self, trading_date: Optional[str] = None,
                          limit: int = 10) -> List[LHBEntry]:
        """
        采集净买入最多的龙虎榜条目

        Args:
            trading_date: 交易日期
            limit: 返回数量限制

        Returns:
            LHBEntry列表
        """
        lhb_data_list = self.collect(trading_date)

        all_entries = []
        for lhb_data in lhb_data_list:
            all_entries.extend(lhb_data.entries)

        # 按净买入额排序
        buyers = [e for e in all_entries if e.buy_sell_type == LHBType.BUY]
        buyers.sort(key=lambda x: x.net_amount, reverse=True)

        return buyers[:limit]

    def collect_top_sellers(self, trading_date: Optional[str] = None,
                           limit: int = 10) -> List[LHBEntry]:
        """
        采集净卖出最多的龙虎榜条目

        Args:
            trading_date: 交易日期
            limit: 返回数量限制

        Returns:
            LHBEntry列表
        """
        lhb_data_list = self.collect(trading_date)

        all_entries = []
        for lhb_data in lhb_data_list:
            all_entries.extend(lhb_data.entries)

        # 按净卖出额排序
        sellers = [e for e in all_entries if e.buy_sell_type == LHBType.SELL]
        sellers.sort(key=lambda x: x.net_amount)

        return sellers[:limit]

    def get_institutional_flow(self, trading_date: Optional[str] = None) -> Dict[str, float]:
        """
        获取机构买卖净额

        Args:
            trading_date: 交易日期

        Returns:
            机构名称 -> 净额
        """
        lhb_data_list = self.collect(trading_date)

        broker_flow = {}

        for lhb_data in lhb_data_list:
            for entry in lhb_data.entries:
                if entry.broker in broker_flow:
                    broker_flow[entry.broker] += entry.net_amount
                else:
                    broker_flow[entry.broker] = entry.net_amount

        # 按净额排序
        sorted_flow = dict(sorted(broker_flow.items(),
                                  key=lambda x: x[1],
                                  reverse=True))

        return sorted_flow

    def _parse_amount(self, value) -> float:
        """解析金额"""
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
