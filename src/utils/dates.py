"""
交易日工具函数
"""
import pandas as pd
from datetime import datetime, date, timedelta
from typing import Optional, List


def is_trading_day(trading_date: date) -> bool:
    """
    判断是否为交易日
    简化判断：周一至周五为交易日，周六周日为非交易日
    实际需要根据节假日日历判断
    """
    # 周末判断
    if trading_date.weekday() >= 5:
        return False

    # 简化处理：可以使用 akshare 的交易日历
    # 这里先返回简化判断
    return True


def get_trading_days(start_date: date, end_date: date) -> List[date]:
    """
    获取日期范围内的所有交易日
    """
    trading_days = []
    current = start_date

    while current <= end_date:
        if is_trading_day(current):
            trading_days.append(current)
        current += timedelta(days=1)

    return trading_days


def get_last_trading_day(reference_date: Optional[date] = None) -> date:
    """
    获取最近一个交易日
    """
    if reference_date is None:
        reference_date = date.today()

    # 向回查找直到找到交易日
    for i in range(1, 10):  # 最多查找9天（覆盖两个周末加节假日）
        check_date = reference_date - timedelta(days=i)
        if is_trading_day(check_date):
            return check_date

    return reference_date


def get_next_trading_day(reference_date: Optional[date] = None) -> date:
    """
    获取下一个交易日
    """
    if reference_date is None:
        reference_date = date.today()

    # 向前查找直到找到交易日
    for i in range(1, 10):
        check_date = reference_date + timedelta(days=i)
        if is_trading_day(check_date):
            return check_date

    return reference_date


def is_monday(trading_date: date) -> bool:
    """
    判断是否为周一
    """
    return trading_date.weekday() == 0


def is_first_after_holiday(trading_date: date, holiday_dates: Optional[List[date]] = None) -> bool:
    """
    判断是否为节假日后首个交易日
    """
    if holiday_dates is None:
        # 默认检测周一是否紧跟在周末后（周末本身就是假期）
        if is_monday(trading_date):
            return True
        return False

    return trading_date in holiday_dates


def get_chinese_weekday(trading_date: date) -> str:
    """
    获取中文星期几
    """
    weekdays = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
    return weekdays[trading_date.weekday()]


def format_date(trading_date: date, format: str = "%Y-%m-%d") -> str:
    """
    格式化日期
    """
    return trading_date.strftime(format)
