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


class MacroGdpProviderTushare(BaseDataProvider):
    """基于Tushare的GDP数据提供者实现"""

    def __init__(self):
        """初始化GDP数据提供者

        Args:
            source: 数据源，默认使用'Tushare'
        """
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
    def _fetch_api(self, start_q, end_q, fields):
        """内部方法，用于获取GDP数据并支持重试"""
        # 使用Tushare API查询GDP数据
        df = self.pro.cn_gdp(
            start_q=start_q,
            end_q=end_q,
            fields=fields
        )
        return df

    def get_data(self, params) -> pd.DataFrame:
        """获取GDP数据，支持传入参数

        Args:
            **kwargs: 支持的参数包括：
                start_q: 开始季度，格式为'YYYYQX'
                end_q: 结束季度，格式为'YYYYQX'
                fields: 要获取的字段，如'quarter,gdp,gdp_yoy'

        Returns:
            GDP数据DataFrame
        """
        # 设置默认参数
        start_q = params.get('start_q', '1992Q1')  # 中国季度GDP数据通常从1992年开始
        end_q = params.get('end_q', self._get_current_quarter())
        fields = params.get(
            'fields', 'quarter,gdp,gdp_yoy,pi,pi_yoy,si,si_yoy,ti,ti_yoy')
        self.logger.debug(
            f"开始获取GDP数据: start_q={start_q}, end_q={end_q}, fields={fields}")
        try:
            # 调用带重试机制的内部方法获取数据
            df = self._fetch_api(start_q, end_q, fields)

            # 处理日期列
            if 'quarter' in df.columns:
                # 将季度格式'YYYYQX'转换为日期格式
                df['quarter_date'] = df['quarter'].apply(self._quarter_to_date)

            # 处理可能的NaN值
            df = df.fillna(0)

            # 按照季度排序
            if 'quarter_date' in df.columns:
                df = df.sort_values('quarter_date')

            self.logger.debug(
                f"成功获取GDP数据，最终数据包含 {len(df)} 行")
            return df

        except Exception as e:
            # 异常处理
            self.logger.error(
                f"获取GDP数据失败: {str(e)}", exc_info=True)
            # 返回空DataFrame
            return pd.DataFrame()

    def _get_current_quarter(self):
        """获取当前季度，格式为'YYYYQX'"""
        now = pd.Timestamp.now()
        year = now.year
        quarter = (now.month - 1) // 3 + 1
        return f"{year}Q{quarter}"

    def _quarter_to_date(self, quarter_str):
        """将季度字符串转换为日期对象
        例如：'2018Q1' -> datetime.date(2018, 1, 1)
        """
        year = int(quarter_str[:4])
        quarter = int(quarter_str[5])
        month = (quarter - 1) * 3 + 1
        return pd.Timestamp(f"{year}-{month}-01").date()
