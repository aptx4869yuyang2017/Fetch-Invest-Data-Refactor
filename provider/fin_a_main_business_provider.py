#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import tushare as ts
import pandas as pd
import logging
import os
import time
from typing import Dict, Any, Optional
from dotenv import load_dotenv

from utils.stock_utils import get_full_symbol
from utils.http_utils import retry_on_http_error
from utils.df_utils import safe_concat
from provider.base_provider import BaseDataProvider


class FinAMainBusinessProvider(BaseDataProvider):
    """基于Tushare的主营业务构成数据提供者实现"""

    def __init__(self, source='tushare'):
        """初始化主营业务构成数据提供者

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
    def _fetch_api(self, full_symbol, start_date, end_date, data_type):
        """内部方法，用于获取主营业务构成数据并支持重试"""
        # 使用Tushare API查询主营业务构成数据
        df = self.pro.fina_mainbz(
            ts_code=full_symbol,
            start_date=start_date,
            end_date=end_date,
            type=data_type,
            fields='ts_code,end_date,bz_item,bz_sales,bz_profit,bz_cost,curr_type,update_flag'
        )
        return df

    def _get_data(self, symbol: str, data_type: str) -> pd.DataFrame:
        """内部方法，获取指定类型的主营业务构成数据

        Args:
            symbol: 股票代码，格式为 "600000"（不带市场前缀）
            data_type: 数据类型，'P'按产品，'D'按地区，'I'按行业

        Returns:
            主营业务构成数据DataFrame，包含报告期和各项指标
        """
        self.logger.debug(f"开始获取股票 {symbol} 的按{data_type}分类主营业务构成数据")
        try:
            # 使用固定的开始日期和当前日期作为结束日期
            start_date = '20000101'
            end_date = pd.Timestamp.now().strftime('%Y%m%d')

            # 获取完整股票代码（后缀格式）
            full_symbol = get_full_symbol(symbol, type='suffix')

            # 调用带重试机制的内部方法获取数据
            df = self._fetch_api(
                full_symbol, start_date, end_date, data_type)

            # 处理日期列

            if 'end_date' in df.columns:
                df['end_date'] = pd.to_datetime(
                    df['end_date'], errors='coerce').dt.date

            # 处理可能的NaN值
            df = df.fillna("")

            # 重命名ts_code字段为symbol_full
            if 'ts_code' in df.columns:
                df = df.rename(
                    columns={'ts_code': 'symbol_full'})

            # 添加原始symbol信息
            df['symbol'] = symbol

            self.logger.debug(
                f"成功处理股票 {symbol} 的按{data_type}分类主营业务构成数据，最终数据包含 {len(df)} 行")
            return df

        except Exception as e:
            # 异常处理
            self.logger.error(
                f"获取股票 {symbol} 的按{data_type}分类主营业务构成数据失败: {str(e)}", exc_info=True)
            # 返回空DataFrame
            return pd.DataFrame()

    def get_data(self, params: dict) -> pd.DataFrame:
        """获取所有类型（产品、地区、行业）的主营业务构成数据

        Args:
            symbol: 股票代码，格式为 "600000"（不带市场前缀）

        Returns:
            合并后的主营业务构成数据DataFrame，包含报告期、类型标识和各项指标
        """
        # 从参数字典中获取参数
        symbol = params.get('symbol')
        if not symbol:
            self.logger.error("参数中缺少股票代码symbol")
            return pd.DataFrame()

        self.logger.debug(f"开始获取股票 {symbol} 的所有类型主营业务构成数据")
        try:
            # 直接使用内部方法获取所有类型的数据
            df_product = self._get_data(symbol, 'P')
            df_region = self._get_data(symbol, 'D')
            df_industry = self._get_data(symbol, 'I')

            # 添加类型标识
            df_product['business_type'] = '产品'
            df_region['business_type'] = '地区'
            df_industry['business_type'] = '行业'

            # 合并所有DataFrame
            all_dfs = [df_product, df_region, df_industry]
            df_merged = safe_concat(all_dfs)

            self.logger.debug(
                f"成功处理股票 {symbol} 的所有类型主营业务构成数据，最终数据包含 {len(df_merged)} 行")
            return df_merged

        except Exception as e:
            # 异常处理
            self.logger.error(
                f"获取股票 {symbol} 的所有类型主营业务构成数据失败: {str(e)}", exc_info=True)
            # 返回空DataFrame
            return pd.DataFrame()
