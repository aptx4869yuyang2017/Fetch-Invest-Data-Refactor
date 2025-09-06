#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import logging
import time
from functools import wraps

logger = logging.getLogger(__name__)


def retry_on_http_error(max_retries=3, delay=1):
    """HTTP请求重试装饰器
    :param max_retries: 最大重试次数
    :param delay: 初始重试间隔时间（秒）

    延迟策略：
    - 前三次重试：使用固定的参数时间
    - 第4-5次重试：使用设定参数时间的3倍
    - 第6-8次重试：使用设定参数时间的5倍
    - 8次以上重试：使用设定参数时间的10倍
    - 12次以上重试：使用设定参数时间的20倍
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            retries = 0
            while retries < max_retries:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    retries += 1
                    if retries == max_retries:
                        raise
                    # 只有当重试次数超过总次数一半时候，才显示警告日志
                    if retries > max_retries / 2:
                        logger.warning(f'请求失败，正在进行第 {retries} 次重试: {str(e)}')

                    # 检查是否是接口访问次数限制错误
                    if '每分钟最多访问该接口' in str(e):
                        current_delay = 60  # 直接延迟1分钟
                        logger.debug(f'检测到接口访问次数限制，将延迟1分钟后重试')
                    # 否则根据重试次数确定延迟倍数
                    elif retries <= 3:
                        current_delay = delay
                    elif 4 <= retries <= 5:
                        current_delay = delay * 3
                    elif 6 <= retries <= 8:
                        current_delay = delay * 5
                    elif 9 <= retries <= 12:
                        current_delay = delay * 10
                    else:
                        current_delay = delay * 20

                    time.sleep(current_delay)
            return func(*args, **kwargs)
        return wrapper
    return decorator
