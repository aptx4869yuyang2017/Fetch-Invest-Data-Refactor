import logging
import os
import yaml
from pathlib import Path


class ConfigLoader:
    """配置文件加载器，用于读取YAML配置文件"""
    
    def __init__(self, config_dir='config'):
        """初始化配置加载器
        
        参数:
            config_dir: 配置文件所在目录
        """
        self.config_dir = Path(config_dir)
        self.logger = logging.getLogger(__name__)
    
    def load_config(self, config_file):
        """加载指定的YAML配置文件
        
        参数:
            config_file: 配置文件名，相对于配置目录
        
        返回:
            配置字典
        """
        config_path = self.config_dir / config_file
        
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                self.logger.info(f'成功加载配置文件: {config_path}')
                return config
        except FileNotFoundError:
            self.logger.error(f'配置文件不存在: {config_path}')
            return {}
        except yaml.YAMLError as e:
            self.logger.error(f'解析配置文件时出错: {config_path}, 错误: {str(e)}')
            return {}
        except Exception as e:
            self.logger.error(f'加载配置文件时出错: {config_path}, 错误: {str(e)}')
            return {}
    
    def get_fund_codes(self):
        """获取基金代码列表
        
        返回:
            基金代码列表
        """
        config = self.load_config('fund_config.yaml')
        # 从items列表中提取基金代码
        fund_items = config.get('fund', {}).get('items', [])
        
        if fund_items:
            # 如果有items配置，则从每个item中提取code字段
            return [item.get('code') for item in fund_items if 'code' in item]
        else:
            # 向后兼容：如果没有items配置，尝试使用旧的codes配置
            codes = config.get('fund', {}).get('codes', [])
            return codes if codes else ['003765']
    
    def get_funds(self):
        """获取完整的基金列表，包含名称和代码
        
        返回:
            基金列表，每个元素是包含name和code的字典
        """
        config = self.load_config('fund_config.yaml')
        fund_items = config.get('fund', {}).get('items', [])
        
        if fund_items:
            # 过滤出同时包含name和code的有效配置
            return [item for item in fund_items if 'name' in item and 'code' in item]
        else:
            # 向后兼容：如果没有items配置，使用默认的基金信息
            codes = config.get('fund', {}).get('codes', ['003765'])
            # 为旧格式的代码列表创建默认的名称
            return [{'name': f'基金{code}', 'code': code} for code in codes]