import os
import json
from datetime import datetime, timedelta
from typing import Any, Optional

class FileCache:
    def __init__(self, cache_dir: str):
        """初始化文件缓存系统
        
        Args:
            cache_dir: 缓存文件存储的目录路径
        """
        self.cache_dir = cache_dir
        os.makedirs(cache_dir, exist_ok=True)

    def _get_cache_path(self, key: str) -> str:
        """根据缓存键生成完整的缓存文件路径
        
        Args:
            key: 缓存的键
        
        Returns:
            完整的缓存文件路径字符串
        """
        return os.path.join(self.cache_dir, f"{key}.json")

    def get(self, key: str) -> Optional[Any]:
        """从文件缓存中获取数据
        
        Args:
            key: 缓存的键，用于查找对应的缓存项
        
        Returns:
            缓存的原始值，如果缓存不存在或已过期则返回None
        """
        cache_path = self._get_cache_path(key)
        if not os.path.exists(cache_path):
            return None

        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                if datetime.fromisoformat(data['timestamp']) + timedelta(seconds=data['ttl']) < datetime.now():
                    os.remove(cache_path)
                    return None
                return data['value']
        except Exception:
            return None

    def set(self, key: str, value: Any, ttl: int = 86400) -> None:
        """将数据存储到文件缓存中
        
        Args:
            key: 缓存的键，用于唯一标识缓存项，会作为文件名的一部分
            value: 要缓存的值，必须是可JSON序列化的数据
            ttl: 缓存的生存时间(秒)，默认为86400秒(24小时)
                超过这个时间后，缓存会被视为过期并在下次获取时被删除
        """
        cache_path = self._get_cache_path(key)
        data = {
            'value': value,
            'timestamp': datetime.now().isoformat(),
            'ttl': ttl
        }
        with open(cache_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)