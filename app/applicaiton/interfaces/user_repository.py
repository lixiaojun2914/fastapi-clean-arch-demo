from abc import ABC, abstractmethod
from typing import List
from app.domain.models import User


# 定义抽象存储库接口 (Gateway)
class AbstractUserRepository(ABC):
    @abstractmethod
    async def create_user(self, user: User) -> User:
        """创建用户"""
        pass

    @abstractmethod
    async def get_user_by_id(self, user_id: int) -> User | None:
        """根据 ID 获取用户"""
        pass

    @abstractmethod
    async def get_all_users(self) -> List[User]:
        """获取所有用户"""
        pass


# 抽象缓存接口 (Redis Cache Example)
class AbstractCacheService(ABC):
    @abstractmethod
    async def set(self, key: str, value: str, expire: int = 3600) -> None:
        pass

    @abstractmethod
    async def get(self, key: str) -> str | None:
        pass

    @abstractmethod
    async def delete(self, key: str) -> int:
        pass