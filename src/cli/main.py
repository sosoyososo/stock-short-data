"""
命令行入口
"""
import sys
from datetime import date
import click

from .collect import collect_group, collect
from .analyze import analyze_group, analyze
from .report import report_group, report
from .run import run
from .review import review_group, review


@click.group()
def main():
    """
    A股市场自动分析系统
    """
    pass


# 注册子命令
main.add_command(collect_group, 'collect')
main.add_command(collect, 'collect')

main.add_command(analyze_group, 'analyze')
main.add_command(analyze, 'analyze')

main.add_command(report_group, 'report')
main.add_command(report, 'report')

main.add_command(run, 'run')

main.add_command(review_group, 'review')
main.add_command(review, 'review')


if __name__ == '__main__':
    main()
