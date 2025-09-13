#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import logging
from typing import Dict, Any, Optional, Type
from abc import ABC

logger = logging.getLogger(__name__)


class ProviderFactory:
    """数据provider工厂类，用于创建各种数据provider实例"""

    _providers: Dict[str, Type] = {}

    @classmethod
    def register_provider(cls, name: str, provider_class: Type) -> None:
        """注册一个新的数据provider类

        Args:
            name: provider名称，用于后续创建实例
            provider_class: provider类
        """
        if name in cls._providers:
            logger.warning(f"provider '{name}' 已经存在，将被覆盖")

        # 检查是否是有效的provider类
        if not (isinstance(provider_class, type) and ABC not in provider_class.__bases__):
            raise TypeError(f"provider类 '{provider_class.__name__}' 必须是非抽象的类")

        cls._providers[name] = provider_class
        logger.info(f"已注册provider: '{name}'")

    @classmethod
    def create_provider(cls, name: str, **kwargs) -> Any:
        """根据名称创建数据provider实例

        Args:
            name: provider名称
            **kwargs: 创建provider实例时传递的参数

        Returns:
            创建的provider实例

        Raises:
            ValueError: 当找不到指定名称的provider时
        """
        provider_class = cls._providers.get(name)

        if provider_class is None:
            available_providers = ', '.join(cls._providers.keys())
            raise ValueError(
                f"未知的provider: '{name}'。可用的provider: {available_providers}")

        try:
            provider = provider_class(**kwargs)
            print("\n")
            logger.info(f"已创建provider实例: '{name}'")
            return provider
        except Exception as e:
            logger.error(f"创建provider '{name}' 实例失败: {str(e)}")
            raise

    @classmethod
    def get_available_providers(cls) -> Dict[str, Type]:
        """获取所有可用的provider

        Returns:
            provider名称到provider类的映射
        """
        return cls._providers.copy()

    @classmethod
    def unregister_provider(cls, name: str) -> bool:
        """注销一个provider

        Args:
            name: 要注销的provider名称

        Returns:
            成功注销返回True，否则返回False
        """
        if name in cls._providers:
            del cls._providers[name]
            logger.info(f"已注销provider: '{name}'")
            return True

        logger.warning(f"provider '{name}' 不存在")
        return False


# 尝试自动注册已有的provider
# 这部分会在应用启动时调用

def register_existing_providers():
    """自动注册项目中已有的数据provider"""

    # 注册主营业务provider
    try:
        from provider.fin_a_main_business_provider import FinAMainBusinessProvider
        ProviderFactory.register_provider(
            "fin_a_main_business", FinAMainBusinessProvider)
    except ImportError:
        logger.warning("未能导入 FinAMainBusinessProvider")

    # 注册货币供应量provider
    try:
        from provider.macro_money_supply_provider_tushare import MacroMoneySupplyProviderTushare
        ProviderFactory.register_provider(
            "macro_money_supply", MacroMoneySupplyProviderTushare)
    except ImportError:
        logger.warning("未能导入 MacroMoneySupplyProviderTushare")
    
    # 注册社会融资规模provider
    try:
        from provider.macro_social_finance_provider_tushare import MacroSocialFinanceProviderTushare
        ProviderFactory.register_provider(
            "macro_social_finance", MacroSocialFinanceProviderTushare)
    except ImportError:
        logger.warning("未能导入 MacroSocialFinanceProviderTushare")
        
    # 注册GDP数据provider
    try:
        from provider.macro_gdp_provider_tushare import MacroGdpProviderTushare
        ProviderFactory.register_provider(
            "macro_gdp", MacroGdpProviderTushare)
    except ImportError:
        logger.warning("未能导入 MacroGdpProviderTushare")
    
    # 注册开放基金数据provider
    try:
        from provider.fund_open_provider_akshare import FundOpenProviderAkshare
        ProviderFactory.register_provider(
            "fund_open_akshare", FundOpenProviderAkshare)
    except ImportError:
        logger.warning("未能导入 FundOpenProviderAkshare")


# 默认调用自动注册函数
register_existing_providers()
