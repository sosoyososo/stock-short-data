"""
数据验证工具
"""
from typing import Optional
from ..models.entities import MarketIndex, StockData, StockSuggestion


def validate_market_index(index: MarketIndex) -> tuple[bool, Optional[str]]:
    """
    验证大盘指数数据的有效性
    返回: (是否有效, 错误信息)
    """
    if not index.code:
        return False, "指数代码为空"

    if not index.name:
        return False, "指数名称为空"

    if not isinstance(index.close, (int, float)):
        return False, "收盘价不是数字"

    if index.change_pct < -10 or index.change_pct > 10:
        return False, f"涨跌幅超出正常范围: {index.change_pct}%"

    if index.volume < 0:
        return False, "成交量不能为负"

    if index.turnover < 0:
        return False, "成交额不能为负"

    return True, None


def validate_stock_data(stock: StockData) -> tuple[bool, Optional[str]]:
    """
    验证个股数据的有效性
    返回: (是否有效, 错误信息)
    """
    if not stock.code:
        return False, "股票代码为空"

    if not stock.name:
        return False, "股票名称为空"

    if not isinstance(stock.close, (int, float)):
        return False, "收盘价不是数字"

    # 涨跌停检查
    if stock.change_pct < -20 or stock.change_pct > 20:
        return False, f"涨跌幅超出正常范围: {stock.change_pct}%"

    if stock.volume < 0:
        return False, "成交量不能为负"

    if stock.turnover < 0:
        return False, "成交额不能为负"

    # 价关系检查
    if stock.high < stock.low:
        return False, "最高价低于最低价"

    if stock.close < stock.low or stock.close > stock.high:
        return False, "收盘价超出当日价格范围"

    return True, None


def validate_price_range(buy_price_min: float, buy_price_max: float,
                         stop_loss: float, take_profit: float) -> tuple[bool, Optional[str]]:
    """
    验证交易参数价格区间的有效性
    """
    if buy_price_min <= 0:
        return False, "买入价下限必须大于0"

    if buy_price_max <= 0:
        return False, "买入价上限必须大于0"

    if buy_price_min > buy_price_max:
        return False, "买入价下限不能大于上限"

    if stop_loss <= 0:
        return False, "止损价必须大于0"

    if take_profit <= 0:
        return False, "止盈价必须大于0"

    if stop_loss >= buy_price_min:
        return False, "止损价必须低于买入价下限"

    if take_profit <= buy_price_max:
        return False, "止盈价必须高于买入价上限"

    return True, None


def validate_position(position_pct: float) -> tuple[bool, Optional[str]]:
    """
    验证仓位比例的有效性
    """
    if position_pct < 0:
        return False, "仓位不能为负"

    if position_pct > 100:
        return False, "仓位不能超过100%"

    return True, None


def validate_probability(success_prob: float) -> tuple[bool, Optional[str]]:
    """
    验证成功概率的有效性
    """
    if success_prob < 0:
        return False, "成功率不能为负"

    if success_prob > 100:
        return False, "成功率不能超过100%"

    return True, None


def validate_stock_suggestion(suggestion: StockSuggestion) -> tuple[bool, Optional[str]]:
    """
    验证股票建议的完整性
    """
    if not suggestion.stock_code:
        return False, "股票代码为空"

    if not suggestion.stock_name:
        return False, "股票名称为空"

    if not suggestion.reason:
        return False, "推荐理由为空"

    is_valid, error = validate_price_range(
        suggestion.buy_price_min,
        suggestion.buy_price_max,
        suggestion.stop_loss,
        suggestion.take_profit
    )
    if not is_valid:
        return False, error

    is_valid, error = validate_position(suggestion.position_pct)
    if not is_valid:
        return False, error

    is_valid, error = validate_probability(suggestion.success_prob)
    if not is_valid:
        return False, error

    return True, None


def sanitize_stock_code(code: str) -> str:
    """
    清理股票代码，确保格式正确
    """
    code = code.strip().upper()

    # 移除后缀
    if code.endswith('.SH') or code.endswith('.SZ'):
        return code

    # 根据代码长度添加后缀
    if len(code) == 6:
        if code[0] in ['0', '3']:
            return code + '.SZ'
        elif code[0] in ['5', '6', '8', '9']:
            return code + '.SH'

    return code
