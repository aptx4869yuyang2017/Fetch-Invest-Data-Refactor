#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
import logging
from typing import Dict, Any
import akshare as ak

from utils.http_utils import retry_on_http_error
from provider.base_provider import BaseDataProvider


class FundOpenProviderAkshare(BaseDataProvider):
    """Akshare 开放基金数据提供者"""

    def __init__(self):
        super().__init__()

    @retry_on_http_error(max_retries=10, delay=2)
    def _fetch_api(self, symbol: str, indicator: str) -> pd.DataFrame:
        """获取指定指标的开放基金数据

        Args:
            symbol: 基金代码
            indicator: 指标名称，如 "单位净值走势"、"累计净值走势"、"累计收益率走势"等

        Returns:
            基金数据DataFrame
        """
        self.logger.debug(f"开始获取基金 {symbol} 的 {indicator} 数据")
        df = ak.fund_open_fund_info_em(
            symbol=symbol,
            indicator=indicator
        )
        return self._process_data(df, symbol, indicator)

    def _process_data(self, df: pd.DataFrame, symbol: str, indicator: str) -> pd.DataFrame:
        """数据处理通用方法

        Args:
            df: 原始数据DataFrame
            symbol: 基金代码
            indicator: 指标名称

        Returns:
            处理后的数据DataFrame
        """
        if not df.empty:
            # 确保日期列格式正确
            if '净值日期' in df.columns:
                df['净值日期'] = pd.to_datetime(df['净值日期'])
            elif '日期' in df.columns:
                df['日期'] = pd.to_datetime(df['日期'])
                df.rename(columns={'日期': '净值日期'}, inplace=True)

            # 添加基金代码和指标类型标识
            df['fund_code'] = symbol
            df['indicator'] = indicator

            # 排序并重置索引
            if '净值日期' in df.columns:
                df = df.sort_values('净值日期').reset_index(drop=True)
        return df

    def get_data(self, params: dict) -> pd.DataFrame:
        """获取指定开放基金的数据，必须使用params字典形式传入参数

        Args:
            params: 参数字典，支持的参数包括：
                symbol: 基金代码（必需）
                indicator: 指标名称，可选值根据akshare的支持，常见的有：
                    "单位净值走势", "累计净值走势", "累计收益率走势", "阶段涨幅", "年度涨幅", "同类排名", "资产配置", "行业配置"
                    默认值为 "单位净值走势"

        Returns:
            开放基金数据DataFrame
        """
        self.logger.debug(f"开始获取开放基金数据: {params}")
        try:
            # 从参数字典中获取参数
            symbol = params.get('symbol')
            if not symbol:
                self.logger.error("参数中缺少基金代码symbol")
                return pd.DataFrame()

            indicator = '单位净值走势'  # params.get('indicator', '单位净值走势')

            self.logger.debug(
                f"开始获取开放基金数据: symbol={symbol}, indicator={indicator}")

            return self._fetch_api(symbol, indicator)
        except Exception as e:
            # 异常处理
            self.logger.error(f"获取开放基金数据失败: {str(e)}", exc_info=True)
            # 返回空DataFrame
            return pd.DataFrame()
