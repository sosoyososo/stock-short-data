"""
市场分析命令
"""
from datetime import date, datetime
from typing import Optional

import click

from ..collectors.market import MarketCollector
from ..collectors.stocks import StockCollector
from ..collectors.funds import FundCollector
from ..analysis.market import MarketAnalyzer
from ..utils.dates import get_last_trading_day
from ..utils.config import load_settings
from ..storage.sqlite import SQLiteStorage


@click.group()
def analyze_group():
    """执行市场分析"""
    pass


@analyze_group.command()
@click.option('--date', '-d', type=str, help='指定日期，格式 YYYY-MM-DD')
@click.option('--strategies', '-s', type=str, default='all',
              help='分析策略: market, day_trade, short_term, all')
@click.option('--output', '-o', type=click.Choice(['json', 'human']), default='human',
              help='输出格式')
def analyze(date: Optional[str], strategies: str, output: str):
    """
    执行市场分析

    示例:
        python -m src.cli.main analyze
        python -m src.cli.main analyze --strategies market
        python -m src.cli.main analyze --strategies day_trade --output json
    """
    from datetime import datetime as dt

    # 解析日期
    trading_date = date.today()
    if date:
        try:
            trading_date = datetime.strptime(date, '%Y-%m-%d').date()
        except ValueError:
            click.echo(f"[ERROR] 无效的日期格式: {date}")
            return

    last_trading_day = get_last_trading_day(trading_date)
    config = load_settings()
    storage = SQLiteStorage(db_path=config.db_path)

    results = {
        'date': last_trading_day.isoformat(),
        'market_summary': None,
        'day_trade_pool': None,
        'short_term_pool': None
    }

    click.echo(f"[INFO] 开始分析 {last_trading_day} 的市场数据...")

    # 从数据库获取数据
    indices = storage.get_market_indices(last_trading_day)
    stocks = storage.get_stock_data(last_trading_day)

    if not indices and not stocks:
        click.echo("[ERROR] 未找到采集的数据，请先运行 'collect' 命令")
        return

    # 市场概况分析
    if strategies in ('all', 'market'):
        try:
            click.echo("[INFO] 分析市场概况...")
            analyzer = MarketAnalyzer(config)
            fund_collector = FundCollector()
            capital_flow = fund_collector.collect()

            # 分析大盘
            market_summary = analyzer.analyze_market_summary(indices)
            up_down_stats = analyzer.analyze_up_down_stats(stocks)
            hot_sectors = analyzer.analyze_hot_sectors(stocks)

            results['market_summary'] = {
                'indices': [
                    {
                        'code': idx.code,
                        'name': idx.name,
                        'close': idx.close,
                        'change_pct': idx.change_pct
                    }
                    for idx in market_summary.indices
                ],
                'sentiment': market_summary.market_sentiment,
                'sentiment_score': market_summary.sentiment_score,
                'up_stats': {
                    'total': up_down_stats.total,
                    'up': up_down_stats.up,
                    'down': up_down_stats.down,
                    'limit_up': up_down_stats.limit_up,
                    'limit_down': up_down_stats.limit_down,
                    'up_ratio': up_down_stats.up_ratio
                }
            }

            if output == 'human':
                click.echo("\n" + "="*50)
                click.echo(f"大盘概况 - {last_trading_day}")
                click.echo("="*50)

                for idx in market_summary.indices:
                    sign = '+' if idx.change_pct > 0 else ''
                    click.echo(f"  {idx.name}: {idx.close:,.2f} ({sign}{idx.change_pct:.2f}%)")

                click.echo(f"\n市场情绪: {market_summary.market_sentiment} ({market_summary.sentiment_score}/100)")
                click.echo(f"涨跌统计: 上涨 {up_down_stats.up} / 下跌 {up_down_stats.down} / 涨停 {up_down_stats.limit_up} / 跌停 {up_down_stats.limit_down}")

        except Exception as e:
            click.echo(f"[ERROR] 市场分析失败: {e}")

    # 隔日交易分析
    if strategies in ('all', 'day_trade'):
        try:
            click.echo("[INFO] 分析隔日交易机会...")
            from ..analysis.day_trade import DayTradeAnalyzer
            day_trade_analyzer = DayTradeAnalyzer(config)
            day_trade_pool = day_trade_analyzer.find_opportunities(stocks)

            results['day_trade_pool'] = {
                'count': day_trade_pool.total_count,
                'stocks': [
                    {
                        'code': s.stock_code,
                        'name': s.stock_name,
                        'reason': s.reason,
                        'buy_range': f"{s.buy_price_min:.2f}-{s.buy_price_max:.2f}",
                        'stop_loss': s.stop_loss,
                        'take_profit': s.take_profit,
                        'risk': s.risk_level.value,
                        'success_prob': s.success_prob
                    }
                    for s in day_trade_pool.stocks
                ]
            }

            if output == 'human':
                click.echo(f"\n{'='*50}")
                click.echo("隔日交易推荐")
                click.echo("="*50)

                if day_trade_pool.stocks:
                    for s in day_trade_pool.stocks:
                        click.echo(f"\n  {s.stock_code} {s.stock_name}")
                        click.echo(f"    理由: {s.reason}")
                        click.echo(f"    买入: {s.buy_price_min:.2f}-{s.buy_price_max:.2f}")
                        click.echo(f"    止损: {s.stop_loss:.2f} | 止盈: {s.take_profit:.2f}")
                        click.echo(f"    风险: {s.risk_level.value} | 胜率: {s.success_prob:.0f}%")
                else:
                    click.echo("  未找到符合条件的股票")

        except Exception as e:
            click.echo(f"[ERROR] 隔日交易分析失败: {e}")

    # 3-5日超短分析
    if strategies in ('all', 'short_term'):
        try:
            click.echo("[INFO] 分析3-5日超短机会...")
            from ..analysis.short_term import ShortTermAnalyzer
            short_term_analyzer = ShortTermAnalyzer(config)
            short_term_pool = short_term_analyzer.find_opportunities(stocks)

            results['short_term_pool'] = {
                'count': short_term_pool.total_count,
                'stocks': [
                    {
                        'code': s.stock_code,
                        'name': s.stock_name,
                        'reason': s.reason,
                        'buy_range': f"{s.buy_price_min:.2f}-{s.buy_price_max:.2f}",
                        'stop_loss': s.stop_loss,
                        'take_profit': s.take_profit,
                        'holding_days': s.holding_days,
                        'risk': s.risk_level.value
                    }
                    for s in short_term_pool.stocks
                ]
            }

            if output == 'human':
                click.echo(f"\n{'='*50}")
                click.echo("3-5日超短线推荐")
                click.echo("="*50)

                if short_term_pool.stocks:
                    for s in short_term_pool.stocks:
                        click.echo(f"\n  {s.stock_code} {s.stock_name}")
                        click.echo(f"    理由: {s.reason}")
                        click.echo(f"    买入: {s.buy_price_min:.2f}-{s.buy_price_max:.2f}")
                        click.echo(f"    止损: {s.stop_loss:.2f} | 止盈: {s.take_profit:.2f}")
                        click.echo(f"    持仓: {s.holding_days}天 | 风险: {s.risk_level.value}")
                else:
                    click.echo("  未找到符合条件的股票")

        except Exception as e:
            click.echo(f"[ERROR] 3-5日分析失败: {e}")

    # 输出JSON结果
    if output == 'json':
        import json
        click.echo(json.dumps(results, indent=2, ensure_ascii=False, default=str))
