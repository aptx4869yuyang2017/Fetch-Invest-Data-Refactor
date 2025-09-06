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
from provider.base_provider import NonSymbolDataProvider


class MacroMoneySupplyProviderTushare(NonSymbolDataProvider):
    """基于Tushare的货币供应量数据提供者实现"""

    def __init__(self, source='tushare'):
        """初始化货币供应量数据提供者

        Args:
            source: 数据源，默认使用'Tushare'
        """
        super().__init__()
        # 加载环境变量
        load_dotenv()

        if source.upper() == 'TUSHARE':
            # 从环境变量获取Tushare API Token
            tushare_token = os.environ.get('TUSHARE_TOKEN')
            if not tushare_token:
                self.logger.error("未找到TUSHARE_TOKEN环境变量")
                raise ValueError("TUSHARE_TOKEN环境变量未设置")
            # 初始化Tushare API
            self.pro = ts.pro_api(tushare_token)
            self.source = source
        else:
            self.logger.error(f"不支持的数据源: {source}")
            raise ValueError(f"不支持的数据源: {source}")

    @retry_on_http_error(max_retries=20, delay=2)
    def _fetch_api(self, start_m, end_m, fields):
        """内部方法，用于获取货币供应量数据并支持重试"""
        # 使用Tushare API查询货币供应量数据
        df = self.pro.cn_m(
            start_m=start_m,
            end_m=end_m,
            fields=fields
        )
        return df

    def get_data(self) -> pd.DataFrame:
        """获取货币供应量数据，默认获取最近5年的数据

        Returns:
            货币供应量数据DataFrame，包含月份和各项货币供应量指标
        """
        self.logger.debug(f"开始获取默认货币供应量数据")
        try:
            # 默认获取最近5年的数据
            end_m = pd.Timestamp.now().strftime('%Y%m')
            start_m = '201003'
            fields = 'month,m0,m0_yoy,m1,m1_yoy,m2,m2_yoy'
            self.logger.info(f'get_data')
            return self.get_data_with_params(start_m=start_m, end_m=end_m, fields=fields)

        except Exception as e:
            # 异常处理
            self.logger.error(
                f"获取默认货币供应量数据失败: {str(e)}", exc_info=True)
            # 返回空DataFrame
            return pd.DataFrame()

    def get_data_with_params(self, **kwargs) -> pd.DataFrame:
        """获取货币供应量数据，支持传入参数

        Args:
            **kwargs: 支持的参数包括：
                start_m: 开始月份，格式为'YYYYMM'
                end_m: 结束月份，格式为'YYYYMM'
                fields: 要获取的字段，如'month,m0,m1,m2'

        Returns:
            货币供应量数据DataFrame
        """
        # 设置默认参数
        start_m = kwargs.get('start_m', '195001')
        end_m = kwargs.get('end_m', pd.Timestamp.now().strftime('%Y%m'))
        fields = kwargs.get('fields', 'month,m0,m0_yoy,m1,m1_yoy,m2,m2_yoy')
        self.logger.debug(
            f"开始获取货币供应量数据: start_m={start_m}, end_m={end_m}, fields={fields}")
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
                f"成功获取货币供应量数据，最终数据包含 {len(df)} 行")
            return df

        except Exception as e:
            # 异常处理
            self.logger.error(
                f"获取货币供应量数据失败: {str(e)}", exc_info=True)
            # 返回空DataFrame
            return pd.DataFrame()
