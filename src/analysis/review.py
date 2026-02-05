"""
历史建议点评模块
"""
from datetime import date, datetime, timedelta
from typing import List, Optional

from ..models.entities import (
    DailyReport, StockPool, HistoryReview, ReviewItem, StockSuggestion
)
from ..storage.sqlite import SQLiteStorage
from ..storage.file_io import JSONFileStorage
from ..utils.dates import get_last_trading_day


class ReviewAnalyzer:
    """历史建议点评分析器"""

    def __init__(self, db_path: str = "data/stock_analysis.db"):
        self.storage = SQLiteStorage(db_path=db_path)
        self.file_storage = JSONFileStorage()

    def generate_review(self, current_report_date: date) -> Optional[HistoryReview]:
        """
        生成历史建议点评

        对比昨日建议与今日实际走势
        """
        # 获取昨日交易日期
        yesterday = current_report_date - timedelta(days=1)

        # 找到最近一个有报告的交易日
        recent_reports = self.file_storage.list_reports(
            start_date=yesterday - timedelta(days=7),
            end_date=yesterday
        )

        if not recent_reports:
            print(f"[WARN] No recent reports found for review")
            return None

        # 获取昨日报告
        last_report_date = recent_reports[0][0]  # report_date
        yesterday_report = self.file_storage.load_report(last_report_date)

        if not yesterday_report:
            print(f"[WARN] Failed to load report for {last_report_date}")
            return None

        # 收集点评项
        review_items = []
        total_executed = 0
        total_profit = 0.0

        # 点评隔日交易建议
        if yesterday_report.day_trade_pool:
            for suggestion in yesterday_report.day_trade_pool.stocks:
                item = self._review_suggestion(suggestion, "day_trade")
                if item:
                    review_items.append(item)
                    if item.executed:
                        total_executed += 1
                        if item.result == "profit":
                            total_profit += 3.0  # 简化：假设每只盈利3%
                        elif item.result == "loss":
                            total_profit -= 2.0  # 简化：假设每只亏损2%

        # 点评3-5日超短建议
        if yesterday_report.short_term_pool:
            for suggestion in yesterday_report.short_term_pool.stocks:
                item = self._review_suggestion(suggestion, "short_term")
                if item:
                    review_items.append(item)

        # 创建Review对象
        review = HistoryReview(
            review_date=current_report_date,
            reviewed_date=yesterday_report.target_date,
            suggestions=review_items,
            total_executed=total_executed,
            total_profit=total_profit
        )

        # 计算命中率
        review.calculate_stats()

        # 生成总结
        review.summary = self._generate_summary(review)

        return review

    def _review_suggestion(self, suggestion: StockSuggestion,
                          suggestion_type: str) -> Optional[ReviewItem]:
        """
        点评单个建议
        """
        # 获取今日实际走势
        today_report = self._get_today_report()

        if not today_report:
            return ReviewItem(
                stock_code=suggestion.stock_code,
                stock_name=suggestion.stock_name,
                suggestion_type=suggestion_type,
                suggested_action="买入",
                actual_price_change=0.0,
                executed=False,
                result="pending"
            )

        # 查找今日该股票数据
        today_stock = self._find_stock_in_report(today_report, suggestion.stock_code)

        if not today_stock:
            return ReviewItem(
                stock_code=suggestion.stock_code,
                stock_name=suggestion.stock_name,
                suggestion_type=suggestion_type,
                suggested_action="买入",
                actual_price_change=0.0,
                executed=False,
                result="missed"
            )

        actual_change = today_stock.change_pct

        # 判断是否应该执行
        should_execute = (
            actual_change >= suggestion.buy_price_min * 0.99 and
            actual_change <= suggestion.buy_price_max * 1.01
        )

        # 判断结果
        result = "pending"
        if actual_change > 1:  # 上涨超过1%
            result = "profit"
        elif actual_change < -1:  # 下跌超过1%
            result = "loss"
        else:
            result = "flat"

        # 偏差分析
        deviation = self._analyze_deviation(suggestion, today_stock)

        return ReviewItem(
            stock_code=suggestion.stock_code,
            stock_name=suggestion.stock_name,
            suggestion_type=suggestion_type,
            suggested_action="买入",
            actual_price_change=actual_change,
            executed=should_execute,
            result=result,
            deviation=deviation
        )

    def _get_today_report(self) -> Optional[DailyReport]:
        """获取今日报告"""
        today = date.today()
        reports = self.file_storage.list_reports(
            start_date=today,
            end_date=today
        )

        if reports:
            return self.file_storage.load_report(reports[0][0])

        return None

    def _find_stock_in_report(self, report: DailyReport, code: str):
        """在报告中查找股票"""
        # 简化实现：返回None，实际应该从数据库获取真实数据
        return None

    def _analyze_deviation(self, suggestion: StockSuggestion,
                          actual_stock) -> str:
        """
        分析建议与实际的偏差
        """
        if not actual_stock:
            return "无法获取实际走势数据"

        actual_change = actual_stock.change_pct

        if abs(actual_change - suggestion.buy_price_min) < 2:
            return "符合预期"
        elif actual_change > suggestion.buy_price_max + 2:
            return "实际走势强于预期"
        elif actual_change < suggestion.stop_loss:
            return "触发止损，走势弱于预期"
        else:
            return "走势基本符合预期"

    def _generate_summary(self, review: HistoryReview) -> str:
        """生成点评总结"""
        if not review.suggestions:
            return "无历史建议可点评"

        lines = []

        if review.total_executed > 0:
            lines.append(f"执行率: {review.total_executed}/{len(review.suggestions)} ({review.total_executed/len(review.suggestions)*100:.0f}%)")
        else:
            lines.append("执行率: 0% (无可执行建议)")

        if review.hit_rate > 0:
            lines.append(f"命中率: {review.hit_rate:.0f}%")
        else:
            lines.append("命中率: N/A")

        if review.total_profit > 0:
            lines.append(f"预估收益: +{review.total_profit:.1f}%")
        elif review.total_profit < 0:
            lines.append(f"预估收益: {review.total_profit:.1f}%")
        else:
            lines.append("预估收益: 0%")

        return " | ".join(lines)

    def get_historical_reviews(self, start_date: date,
                               end_date: date) -> List[HistoryReview]:
        """
        获取历史点评列表
        """
        reports = self.file_storage.list_reports(start_date, end_date)
        reviews = []

        for report_date, target_date, _ in reports:
            report = self.file_storage.load_report(report_date)
            if report and report.previous_review:
                reviews.append(report.previous_review)

        return reviews
