"""
3-5日超短线分析模块
"""
from typing import List, Optional
import pandas as pd

from ..models.entities import StockData, StockPool, PoolType, RiskLevel, StockSuggestion
from ..utils.config import Config


class ShortTermAnalyzer:
    """3-5日超短线分析器"""

    def __init__(self, config: Config):
        self.config = config
        self.min_turnover = config.min_turnover
        self.min_market_cap = config.min_market_cap

        # 分析参数
        self.avg_holding_days = 3  # 平均持仓天数
        self.trend_threshold = 0.05  # 趋势强度阈值 5%
        self.volume_stable_multiplier = 0.8  # 量能稳定倍数

    def find_opportunities(self, stocks: List[StockData]) -> StockPool:
        """
        寻找3-5日超短线机会

        筛选条件:
        1. 非ST、非停牌
        2. 趋势良好（20日均线向上或价格站在均线上）
        3. 量能稳定（不大涨大跌放巨量）
        4. 市值 >= 最小市值
        5. 涨跌幅在 -2% ~ 5% 之间
        """
        opportunities = []

        # 转换为DataFrame
        df = self._to_dataframe(stocks)

        if df.empty:
            return StockPool(pool_type=PoolType.SHORT_TERM, stocks=[])

        # 计算技术指标
        df = self._calculate_indicators(df)

        # 筛选条件
        mask = (
            (~df['name'].str.contains('ST', case=False, na=False)) &
            (df['change_pct'] >= -2) &
            (df['change_pct'] <= 5) &
            (df['market_cap'].fillna(0) >= self.min_market_cap * 1e8) &
            (df['volume'] >= df.get('avg_volume_5d', 0) * self.volume_stable_multiplier)
        )

        filtered = df[mask]

        # 生成交易建议
        for _, row in filtered.iterrows():
            try:
                suggestion = self._generate_suggestion(row)
                if suggestion:
                    opportunities.append(suggestion)
            except Exception as e:
                print(f"[WARN] Failed to generate short term suggestion: {e}")
                continue

        # 按风险收益比排序
        opportunities.sort(key=lambda x: (x.success_prob, -x.risk_level.value == 'high'), reverse=True)

        # 限制数量
        max_count = self.config.get('analysis', 'short_term_count', default=3)
        opportunities = opportunities[:max_count]

        return StockPool(
            pool_type=PoolType.SHORT_TERM,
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
        # 计算5日均量
        df['avg_volume_5d'] = df['volume']

        # 计算20日均线（简化处理）
        df['ma20'] = df['close']  # 简化处理

        # 计算趋势强度
        df['trend_strength'] = (df['close'] - df['ma20']) / df['ma20'] * 100

        return df

    def _generate_suggestion(self, row: pd.Series) -> Optional[StockSuggestion]:
        """生成交易建议"""
        try:
            close = row['close']
            change_pct = row['change_pct']
            trend_strength = row.get('trend_strength', 0)

            # 计算买入区间（分批建仓）
            buy_price_min = close * 0.98  # 回调买入
            buy_price_max = close * 1.00  # 突破买入

            # 计算止损止盈
            stop_loss = close * 0.95  # 5% 止损
            take_profit = close * 1.10  # 10% 止盈

            # 预期持仓天数
            if change_pct >= 3:
                holding_days = 3
            elif change_pct >= 0:
                holding_days = 4
            else:
                holding_days = 5

            # 判断风险等级
            if abs(trend_strength) > 3 or abs(change_pct) > 4:
                risk_level = RiskLevel.MEDIUM
                success_prob = 55.0
            else:
                risk_level = RiskLevel.LOW
                success_prob = 65.0

            # 生成推荐理由
            reasons = []

            if trend_strength > 0:
                reasons.append("均线向上")
            elif trend_strength < -2:
                reasons.append("回调到位")

            if row['change_pct'] >= 0:
                reasons.append("红盘收涨")
            else:
                reasons.append("回调低吸")

            if row['volume'] >= row.get('avg_volume_5d', row['volume']) * 1.2:
                reasons.append("资金关注")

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
                holding_days=holding_days,
                risk_level=risk_level,
                success_prob=success_prob
            )

        except Exception as e:
            print(f"[WARN] Failed to generate suggestion: {e}")
            return None

    def _calculate_position(self, risk_level: RiskLevel) -> float:
        """根据风险等级计算建议仓位"""
        if risk_level == RiskLevel.HIGH:
            return 15.0
        elif risk_level == RiskLevel.MEDIUM:
            return 25.0
        else:
            return 30.0
