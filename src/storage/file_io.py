"""
JSON文件存储层
"""
import json
import os
from datetime import datetime, date
from pathlib import Path
from typing import Optional, List, Dict, Any

from ..models.entities import DailyReport, StockPool


class JSONFileStorage:
    """JSON文件存储类"""

    def __init__(self, report_dir: str = "data/reports"):
        self.report_dir = Path(report_dir)
        self.report_dir.mkdir(parents=True, exist_ok=True)

    def _get_report_path(self, report_date: date) -> Path:
        """获取报告文件路径"""
        return self.report_dir / f"report_{report_date.isoformat()}.json"

    def save_report(self, report: DailyReport):
        """保存报告到JSON文件"""
        filepath = self._get_report_path(report.report_date)

        report_data = {
            'report_date': report.report_date.isoformat(),
            'target_date': report.target_date.isoformat(),
            'generated_at': report.generated_at.isoformat(),
            'market_summary': None if report.market_summary is None else {
                'market_sentiment': report.market_summary.market_sentiment,
                'sentiment_score': report.market_summary.sentiment_score,
                'indices': [
                    {
                        'code': idx.code,
                        'name': idx.name,
                        'close': idx.close,
                        'change_pct': idx.change_pct,
                        'volume': idx.volume,
                        'turnover': idx.turnover
                    }
                    for idx in report.market_summary.indices
                ]
            },
            'up_down_stats': None if report.up_down_stats is None else {
                'total': report.up_down_stats.total,
                'up': report.up_down_stats.up,
                'down': report.up_down_stats.down,
                'flat': report.up_down_stats.flat,
                'limit_up': report.up_down_stats.limit_up,
                'limit_down': report.up_down_stats.limit_down
            },
            'hot_sectors': [
                {'name': s.name, 'change_pct': s.change_pct,
                 'up_count': s.up_count, 'total_count': s.total_count}
                for s in report.hot_sectors
            ],
            'day_trade_pool': self._pool_to_dict(report.day_trade_pool) if report.day_trade_pool else None,
            'short_term_pool': self._pool_to_dict(report.short_term_pool) if report.short_term_pool else None,
            'previous_review': None if report.previous_review is None else {
                'review_date': report.previous_review.review_date.isoformat(),
                'reviewed_date': report.previous_review.review_date.isoformat(),
                'summary': report.previous_review.summary,
                'hit_rate': report.previous_review.hit_rate
            }
        }

        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2, default=str)

    def load_report(self, report_date: date) -> Optional[DailyReport]:
        """从JSON文件加载报告"""
        filepath = self._get_report_path(report_date)

        if not filepath.exists():
            return None

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)

            from ..models.entities import MarketSummary, MarketIndex, UpDownStats, HotSector, HistoryReview

            report = DailyReport(
                report_date=datetime.fromisoformat(data['report_date']).date(),
                target_date=datetime.fromisoformat(data['target_date']).date(),
                generated_at=datetime.fromisoformat(data['generated_at'])
            )

            if data.get('market_summary'):
                ms_data = data['market_summary']
                indices = [MarketIndex(**idx) for idx in ms_data['indices']]
                report.market_summary = MarketSummary(
                    indices=indices,
                    market_sentiment=ms_data['market_sentiment'],
                    sentiment_score=ms_data['sentiment_score']
                )

            if data.get('up_down_stats'):
                uds_data = data['up_down_stats']
                report.up_down_stats = UpDownStats(**uds_data)

            report.hot_sectors = [HotSector(**s) for s in data.get('hot_sectors', [])]

            if data.get('previous_review'):
                pr_data = data['previous_review']
                report.previous_review = HistoryReview(
                    review_date=datetime.fromisoformat(pr_data['review_date']).date(),
                    reviewed_date=datetime.fromisoformat(pr_data['reviewed_date']).date(),
                    summary=pr_data['summary'],
                    hit_rate=pr_data['hit_rate']
                )

            return report

        except (json.JSONDecodeError, KeyError) as e:
            print(f"Error loading report: {e}")
            return None

    def list_reports(self, start_date: Optional[date] = None,
                     end_date: Optional[date] = None) -> List[tuple]:
        """列出所有报告"""
        reports = []

        for filepath in self.report_dir.glob("report_*.json"):
            try:
                report_date = datetime.strptime(filepath.stem.split('_')[1], "%Y-%m-%d").date()

                if start_date and report_date < start_date:
                    continue
                if end_date and report_date > end_date:
                    continue

                # 读取生成时间
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    generated_at = datetime.fromisoformat(data['generated_at'])

                reports.append((report_date, report_date, generated_at))

            except (ValueError, KeyError, json.JSONDecodeError):
                continue

        return sorted(reports, key=lambda x: x[0], reverse=True)

    def delete_report(self, report_date: date) -> bool:
        """删除报告"""
        filepath = self._get_report_path(report_date)

        if filepath.exists():
            filepath.unlink()
            return True
        return False

    def _pool_to_dict(self, pool: StockPool) -> Dict[str, Any]:
        """将股票池转为字典"""
        from ..models.entities import StockSuggestion

        return {
            'id': pool.id,
            'trading_date': pool.trading_date.isoformat(),
            'pool_type': pool.pool_type.value,
            'total_count': pool.total_count,
            'stocks': [
                {
                    'stock_code': s.stock_code,
                    'stock_name': s.stock_name,
                    'reason': s.reason,
                    'buy_price_min': s.buy_price_min,
                    'buy_price_max': s.buy_price_max,
                    'stop_loss': s.stop_loss,
                    'take_profit': s.take_profit,
                    'position_pct': s.position_pct,
                    'holding_days': s.holding_days,
                    'risk_level': s.risk_level.value,
                    'success_prob': s.success_prob
                }
                for s in pool.stocks
            ]
        }
