#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tushare as ts
import pandas as pd
import logging
import os
import time
from typing import Dict, Any, Optional
from dotenv import load_dotenv

from utils.http_utils import retry_on_http_error
from provider.base_provider import BaseDataProvider


class MacroSocialFinanceProviderTushare(BaseDataProvider):
    """基于Tushare的社会融资规模数据提供者实现"""

    def __init__(self):
        """初始化社会融资规模数据提供者"""
        super().__init__()
        # 加载环境变量
        load_dotenv()

        # 从环境变量获取Tushare API Token
        tushare_token = os.environ.get('TUSHARE_TOKEN')
        if not tushare_token:
            self.logger.error("未找到TUSHARE_TOKEN环境变量")
            raise ValueError("TUSHARE_TOKEN环境变量未设置")
        # 初始化Tushare API
        self.pro = ts.pro_api(tushare_token)

    @retry_on_http_error(max_retries=20, delay=2)
    def _fetch_api(self, start_m, end_m, fields):
        """内部方法，用于获取社会融资规模数据并支持重试"""
        # 使用Tushare API查询社会融资规模数据
        df = self.pro.sf_month(
            start_m=start_m,
            end_m=end_m,
            fields=fields
        )
        return df

    def get_data(self, params) -> pd.DataFrame:
        """获取社会融资规模数据，支持传入参数

        Args:
            **kwargs: 支持的参数包括：
                start_m: 开始月份，格式为'YYYYMM'
                end_m: 结束月份，格式为'YYYYMM'
                fields: 要获取的字段，如'month,inc_month,inc_cumval,stk_endval'

        Returns:
            社会融资规模数据DataFrame
        """
        # 设置默认参数
        start_m = params.get('start_m', '200001')  # 社融数据从2010年开始有较完整记录
        end_m = params.get('end_m', pd.Timestamp.now().strftime('%Y%m'))
        fields = params.get('fields', 'month,inc_month,inc_cumval,stk_endval')
        self.logger.debug(
            f"开始获取社会融资规模数据: start_m={start_m}, end_m={end_m}, fields={fields}")
        try:
            # 调用带重试机制的内部方法获取数据
            df = self._fetch_api(start_m, end_m, fields)

            # 处理日期列
            if 'month' in df.columns:
                df['month'] = pd.to_datetime(
                    df['month'], format='%Y%m', errors='coerce').dt.date

            # 处理可能的NaN值
            df = df.fillna(0)

            # 按照月份排序
            if 'month' in df.columns:
                df = df.sort_values('month')

            self.logger.debug(
                f"成功获取社会融资规模数据，最终数据包含 {len(df)} 行")
            return df

        except Exception as e:
            # 异常处理
            self.logger.error(
                f"获取社会融资规模数据失败: {str(e)}", exc_info=True)
            # 返回空DataFrame
            return pd.DataFrame()
