"""
一键执行命令
"""
import logging
from datetime import date, datetime
from typing import Optional

import click

from ..collectors.market import MarketCollector
from ..collectors.stocks import StockCollector
from ..collectors.funds import FundCollector
from ..analysis.market import MarketAnalyzer
from ..analysis.day_trade import DayTradeAnalyzer
from ..analysis.short_term import ShortTermAnalyzer
from ..analysis.review import ReviewAnalyzer
from ..storage.sqlite import SQLiteStorage
from ..storage.file_io import JSONFileStorage
from ..models.entities import DailyReport
from ..utils.dates import get_last_trading_day
from ..utils.config import load_settings

logger = logging.getLogger(__name__)


@click.command()
@click.option('--date', '-d', 'input_date', type=str, help='指定日期，格式 YYYY-MM-DD')
@click.option('--output', '-o', type=click.Choice(['markdown', 'json', 'all']),
              default='markdown', help='输出格式')
@click.option('--include-review', '-r', is_flag=True, default=True,
              help='包含历史点评')
@click.option('--strict/--lenient', 'strict_mode', default=False,
              help='严格模式: 所有数据源必须成功; 宽松模式: 允许部分失败')
def run(input_date: Optional[str], output: str, include_review: bool, strict_mode: bool):
    """
    一键执行全部流程：采集 -> 分析 -> 生成报告

    示例:
        python -m src.cli.main run
        python -m src.cli.main run --date 2026-02-05
        python -m src.cli.main run --lenient  # 即使部分数据源失败也继续
    """
    from datetime import datetime as dt

    start_time = datetime.now()

    # 解析日期
    report_date = date.today()
    if input_date:
        try:
            report_date = dt.strptime(input_date, '%Y-%m-%d').date()
        except ValueError:
            click.echo(f"[ERROR] 无效的日期格式: {input_date}")
            return

    target_date = get_last_trading_day(report_date)
    config = load_settings()
    storage = SQLiteStorage(db_path=config.db_path)
    file_storage = JSONFileStorage()

    click.echo(f"[INFO] 开始执行市场分析: {target_date}")
    click.echo("=" * 60)

    # 收集采集状态
    collection_status = {
        'market_indices': {'success': False, 'count': 0},
        'stocks': {'success': False, 'count': 0},
        'capital_flow': {'success': False},
    }

    # ===== 步骤1: 采集数据 =====
    click.echo("\n[STEP 1] 数据采集")
    click.echo("-" * 40)

    indices = []
    stocks = []
    capital_flow = None

    try:
        # 大盘指数
        click.echo("[INFO] 采集大盘指数...")
        market_collector = MarketCollector()
        indices = market_collector.collect()
        if indices:
            storage.save_market_indices(target_date, indices)
            collection_status['market_indices']['success'] = True
            collection_status['market_indices']['count'] = len(indices)
            click.echo(f"[OK] 大盘指数: {len(indices)} 条")
        else:
            click.echo("[WARN] 未获取到大盘指数")
    except Exception as e:
        logger.error(f"[ERROR] 大盘指数采集失败: {e}")
        click.echo(f"[ERROR] 大盘指数采集失败: {e}")

    try:
        # 个股数据
        click.echo("[INFO] 采集个股数据...")
        stock_collector = StockCollector()
        stocks = stock_collector.collect()
        if stocks:
            storage.save_stock_data(target_date, stocks)
            collection_status['stocks']['success'] = True
            collection_status['stocks']['count'] = len(stocks)
            click.echo(f"[OK] 个股数据: {len(stocks)} 只")
        else:
            click.echo("[WARN] 未获取到个股数据")
    except Exception as e:
        logger.error(f"[ERROR] 个股数据采集失败: {e}")
        click.echo(f"[ERROR] 个股数据采集失败: {e}")

    try:
        # 资金流向
        click.echo("[INFO] 采集资金流向...")
        fund_collector = FundCollector()
        capital_flow = fund_collector.collect()
        collection_status['capital_flow']['success'] = True
        click.echo(f"[OK] 资金流向完成")
    except Exception as e:
        logger.error(f"[ERROR] 资金流向采集失败: {e}")
        click.echo(f"[ERROR] 资金流向采集失败: {e}")

    # ===== 检查是否有可用数据 =====
    has_market_data = bool(indices)
    has_stock_data = bool(stocks)

    if not has_market_data and not has_stock_data:
        if strict_mode:
            click.echo("\n[ERROR] 无市场数据可供分析 (严格模式)")
            return
        else:
            click.echo("\n[WARN] 无市场数据，但将继续尝试其他分析...")
            click.echo("[INFO] 提示: 使用 --strict 参数会在缺少数据时停止")

    # ===== 步骤2: 市场分析 =====
    click.echo("\n[STEP 2] 市场分析")
    click.echo("-" * 40)

    analyzer = MarketAnalyzer(config)
    day_trade_analyzer = DayTradeAnalyzer(config)
    short_term_analyzer = ShortTermAnalyzer(config)

    # 大盘分析
    market_summary = None
    if has_market_data:
        try:
            market_summary = analyzer.analyze_market_summary(indices)
            click.echo(f"[OK] 大盘分析: {market_summary.market_sentiment}")
        except Exception as e:
            click.echo(f"[ERROR] 大盘分析失败: {e}")
    else:
        click.echo("[--] 跳过大盘分析 (无数据)")

    # 涨跌统计和热点板块
    up_down_stats = None
    hot_sectors = []
    if has_stock_data:
        try:
            up_down_stats = analyzer.analyze_up_down_stats(stocks)
            hot_sectors = analyzer.analyze_hot_sectors(stocks)
            click.echo(f"[OK] 涨跌统计: 上涨 {up_down_stats.up} / 下跌 {up_down_stats.down}")
        except Exception as e:
            click.echo(f"[ERROR] 涨跌统计分析失败: {e}")
    else:
        click.echo("[--] 跳过涨跌统计 (无数据)")

    # 隔日交易
    day_trade_pool = None
    if has_stock_data:
        try:
            click.echo("[INFO] 分析隔日交易机会...")
            day_trade_pool = day_trade_analyzer.find_opportunities(stocks)
            click.echo(f"[OK] 隔日交易: {day_trade_pool.total_count} 只")
        except Exception as e:
            click.echo(f"[ERROR] 隔日交易分析失败: {e}")
    else:
        click.echo("[--] 跳过隔日交易分析 (无数据)")

    # 3-5日超短
    short_term_pool = None
    if has_stock_data:
        try:
            click.echo("[INFO] 分析3-5日超短机会...")
            short_term_pool = short_term_analyzer.find_opportunities(stocks)
            click.echo(f"[OK] 3-5日超短: {short_term_pool.total_count} 只")
        except Exception as e:
            click.echo(f"[ERROR] 3-5日分析失败: {e}")
    else:
        click.echo("[--] 跳过3-5日超短分析 (无数据)")

    # ===== 步骤3: 历史点评 =====
    previous_review = None
    if include_review:
        click.echo("\n[STEP 3] 历史点评")
        click.echo("-" * 40)

        try:
            click.echo("[INFO] 生成历史点评...")
            review_analyzer = ReviewAnalyzer(db_path=config.db_path)
            previous_review = review_analyzer.generate_review(report_date)
            if previous_review:
                click.echo(f"[OK] 点评完成: {previous_review.summary}")
            else:
                click.echo("[--] 暂无历史数据")
        except Exception as e:
            click.echo(f"[WARN] 历史点评生成失败: {e}")

    # ===== 步骤4: 保存并输出报告 =====
    click.echo("\n[STEP 4] 生成报告")
    click.echo("-" * 40)

    # 创建报告
    report = DailyReport(
        report_date=report_date,
        target_date=target_date,
        market_summary=market_summary,
        up_down_stats=up_down_stats,
        capital_flow=capital_flow,
        hot_sectors=hot_sectors,
        day_trade_pool=day_trade_pool,
        short_term_pool=short_term_pool,
        previous_review=previous_review
    )

    # 保存报告
    try:
        file_storage.save_report(report)
        click.echo(f"[OK] 报告已保存: data/reports/report_{target_date}.json")
    except Exception as e:
        click.echo(f"[ERROR] 报告保存失败: {e}")

    # 输出报告
    if output in ('markdown', 'all'):
        from .report import generate_markdown_report
        click.echo("\n" + "=" * 60)
        click.echo(generate_markdown_report(report, include_review))

    # 完成
    elapsed = (datetime.now() - start_time).total_seconds()

    # 汇总采集状态
    click.echo("\n" + "=" * 60)
    click.echo(f"[SUMMARY] 数据采集状态:")
    for source, status in collection_status.items():
        icon = "[OK]" if status['success'] else "[FAIL]"
        count_info = f" ({status['count']})" if 'count' in status else ""
        click.echo(f"  {icon} {source.replace('_', ' ').title()}{count_info}")

    click.echo(f"[SUCCESS] 分析完成! 耗时: {elapsed:.2f}秒")
    click.echo("=" * 60)
