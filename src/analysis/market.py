"""
市场分析模块
"""
from typing import List, Optional
from dataclasses import dataclass

from ..models.entities import (
    MarketIndex, StockData, MarketSummary, UpDownStats, HotSector
)
from ..utils.config import Config


@dataclass
class MarketAnalyzer:
    """市场分析器"""
    config: Config

    def analyze_market_summary(self, indices: List[MarketIndex]) -> MarketSummary:
        """
        分析大盘概况
        """
        if not indices:
            return MarketSummary(
                indices=[],
                market_sentiment="未知",
                sentiment_score=50
            )

        # 计算市场情绪
        positive_count = sum(1 for idx in indices if idx.is_positive())
        sentiment_score = int(positive_count / len(indices) * 100)

        # 根据指数表现判断情绪
        avg_change = sum(idx.change_pct for idx in indices) / len(indices)

        if sentiment_score >= 80:
            sentiment = "极度乐观"
        elif sentiment_score >= 60:
            sentiment = "偏乐观"
        elif sentiment_score >= 40:
            sentiment = "中性"
        elif sentiment_score >= 20:
            sentiment = "偏悲观"
        else:
            sentiment = "极度悲观"

        return MarketSummary(
            indices=indices,
            market_sentiment=sentiment,
            sentiment_score=sentiment_score
        )

    def analyze_up_down_stats(self, stocks: List[StockData]) -> UpDownStats:
        """
        分析涨跌统计
        """
        stats = UpDownStats()

        if not stocks:
            return stats

        stats.total = len(stocks)
        stats.up = sum(1 for s in stocks if s.change_pct > 0)
        stats.down = sum(1 for s in stocks if s.change_pct < 0)
        stats.flat = stats.total - stats.up - stats.down
        stats.limit_up = sum(1 for s in stocks if s.is_limit_up)
        stats.limit_down = sum(1 for s in stocks if s.is_limit_down)

        return stats

    def analyze_hot_sectors(self, stocks: List[StockData],
                            sector_col: str = "行业") -> List[HotSector]:
        """
        分析热点板块
        """
        # 按板块分组统计
        sector_stats = {}

        for stock in stocks:
            # 简化处理：使用股票代码前缀作为板块
            # 实际应该从数据源获取真实的行业分类
            if stock.code.startswith('6'):
                sector = "沪市主板"
            elif stock.code.startswith('0'):
                sector = "深市主板"
            elif stock.code.startswith('3'):
                sector = "创业板"
            elif stock.code.startswith('8') or stock.code.startswith('4'):
                sector = "科创/北交所"
            else:
                sector = "其他"

            if sector not in sector_stats:
                sector_stats[sector] = {
                    'total': 0,
                    'up': 0,
                    'change_sum': 0.0,
                    'change_pct': 0.0
                }

            sector_stats[sector]['total'] += 1
            if stock.change_pct > 0:
                sector_stats[sector]['up'] += 1
            sector_stats[sector]['change_sum'] += stock.change_pct

        # 计算板块涨跌
        hot_sectors = []
        for sector, stat in sector_stats.items():
            if stat['total'] > 0:
                avg_change = stat['change_sum'] / stat['total']
                up_ratio = stat['up'] / stat['total'] * 100

                hot_sectors.append(HotSector(
                    name=sector,
                    change_pct=avg_change,
                    up_count=stat['up'],
                    total_count=stat['total'],
                    net_capital_flow=avg_change * stat['total'] * 1e6  # 估算
                ))

        # 按涨幅排序
        hot_sectors.sort(key=lambda x: x.change_pct, reverse=True)

        return hot_sectors[:10]

    def calculate_sentiment_score(self, indices: List[MarketIndex],
                                  up_stats: UpDownStats,
                                  capital_flow: float) -> int:
        """
        综合计算市场情绪评分 (0-100)
        """
        if not indices or up_stats.total == 0:
            return 50

        # 指数贡献
        index_score = sum(idx.change_pct for idx in indices) / len(indices)
        index_contribution = max(min(index_score * 5, 25), -25)  # -25 to 25

        # 涨跌贡献
        up_ratio = up_stats.up / up_stats.total
        up_contribution = (up_ratio - 0.5) * 40  # -20 to 20

        # 涨跌停贡献
        limit_ratio = (up_stats.limit_up - up_stats.limit_down) / max(up_stats.total, 1) * 100
        limit_contribution = max(min(limit_ratio * 2, 15), -15)  # -15 to 15

        # 资金贡献
        flow_contribution = max(min(capital_flow / 1e8 * 10, 20), -20)  # 估算

        # 综合评分
        score = 50 + index_contribution + up_contribution + limit_contribution + flow_contribution
        score = max(min(int(score), 100), 0)

        return score
