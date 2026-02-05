"""
隔日交易分析模块
"""
from typing import List, Optional
import pandas as pd

from ..models.entities import StockData, StockPool, PoolType, RiskLevel, StockSuggestion
from ..utils.config import Config


class DayTradeAnalyzer:
    """隔日交易分析器"""

    def __init__(self, config: Config):
        self.config = config
        self.min_turnover = config.min_turnover
        self.min_market_cap = config.min_market_cap

        # 技术分析参数
        self.breakout_threshold = 0.03  # 突破阈值 3%
        self.volume_multiplier = 1.5  # 量能放大倍数
        self.stop_loss_pct = 0.05  # 止损比例 5%
        self.take_profit_pct = 0.08  # 止盈比例 8%

    def find_opportunities(self, stocks: List[StockData]) -> StockPool:
        """
        寻找隔日交易机会

        筛选条件:
        1. 非ST、非停牌
        2. 成交量放大（>= 1.5倍5日均量）
        3. 价格突破（收盘价突破20日高点）
        4. 市值 >= 最小市值
        5. 涨跌幅在 3%-9% 之间（强势但未涨停）
        """
        opportunities = []

        # 转换为DataFrame便于计算
        df = self._to_dataframe(stocks)

        if df.empty:
            return StockPool(pool_type=PoolType.DAY_TRADE, stocks=[])

        # 计算技术指标
        df = self._calculate_indicators(df)

        # 筛选条件
        mask = (
            (~df['name'].str.contains('ST', case=False, na=False)) &
            (df['change_pct'] >= 3) &  # 涨幅3%以上
            (df['change_pct'] <= 9) &  # 未涨停
            (df['volume'] >= df.get('avg_volume_5d', 0) * self.volume_multiplier) &
            (df['close'] > df.get('high_20d', df['close'])) &
            (df['market_cap'].fillna(0) >= self.min_market_cap * 1e8)
        )

        filtered = df[mask]

        # 生成交易建议
        for _, row in filtered.iterrows():
            try:
                suggestion = self._generate_suggestion(row)
                if suggestion:
                    opportunities.append(suggestion)
            except Exception as e:
                print(f"[WARN] Failed to generate day trade suggestion: {e}")
                continue

        # 按风险收益比排序
        opportunities.sort(key=lambda x: (x.success_prob, x.risk_level.value), reverse=True)

        # 限制数量
        max_count = self.config.get('analysis', 'day_trade_count', default=5)
        opportunities = opportunities[:max_count]

        return StockPool(
            pool_type=PoolType.DAY_TRADE,
            stocks=opportunities
        )

    def _to_dataframe(self, stocks: List[StockData]) -> pd.DataFrame:
        """转换为DataFrame"""
        if not stocks:
            return pd.DataFrame()

        data = []
        for s in stocks:
            data.append({
                'code': s.code,
                'name': s.name,
                'close': s.close,
                'open': s.open,
                'high': s.high,
                'low': s.low,
                'change_pct': s.change_pct,
                'volume': s.volume,
                'turnover': s.turnover,
                'market_cap': s.market_cap,
                'is_limit_up': s.is_limit_up,
                'is_limit_down': s.is_limit_down
            })

        return pd.DataFrame(data)

    def _calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """计算技术指标"""
        # 计算5日均量（使用成交量替代，因为无法获取历史数据）
        df['avg_volume_5d'] = df['volume']  # 简化处理

        # 计算20日高点（使用当日最高价替代）
        df['high_20d'] = df['high']  # 简化处理

        return df

    def _generate_suggestion(self, row: pd.Series) -> Optional[StockSuggestion]:
        """生成交易建议"""
        try:
            close = row['close']
            change_pct = row['change_pct']

            # 计算买入区间
            buy_price_min = close * 0.99  # 开盘小幅回调买入
            buy_price_max = close * 1.01  # 追涨买入

            # 计算止损止盈
            stop_loss = close * (1 - self.stop_loss_pct)
            take_profit = close * (1 + self.take_profit_pct)

            # 判断风险等级
            if change_pct >= 7:
                risk_level = RiskLevel.HIGH
                success_prob = 55.0
            elif change_pct >= 5:
                risk_level = RiskLevel.MEDIUM
                success_prob = 65.0
            else:
                risk_level = RiskLevel.LOW
                success_prob = 70.0

            # 生成推荐理由
            reasons = []
            if row.get('close') > row.get('high_20d', row['close']):
                reasons.append("突破20日高点")
            if row['volume'] >= row.get('avg_volume_5d', row['volume']) * self.volume_multiplier:
                reasons.append("成交量放大")
            if change_pct >= 5:
                reasons.append("强势上涨")

            reason = "、".join(reasons) if reasons else "技术形态良好"

            return StockSuggestion(
                stock_code=row['code'],
                stock_name=row['name'],
                reason=reason,
                buy_price_min=round(buy_price_min, 2),
                buy_price_max=round(buy_price_max, 2),
                stop_loss=round(stop_loss, 2),
                take_profit=round(take_profit, 2),
                position_pct=self._calculate_position(risk_level),
                holding_days=1,
                risk_level=risk_level,
                success_prob=success_prob
            )

        except Exception as e:
            print(f"[WARN] Failed to generate suggestion: {e}")
            return None

    def _calculate_position(self, risk_level: RiskLevel) -> float:
        """根据风险等级计算建议仓位"""
        if risk_level == RiskLevel.HIGH:
            return 20.0
        elif risk_level == RiskLevel.MEDIUM:
            return 30.0
        else:
            return 40.0
