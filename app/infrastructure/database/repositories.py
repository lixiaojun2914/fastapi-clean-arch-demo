import redis
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List  # 引入 List
from app.domain.models import User
from app.applicaiton.interfaces.user_repository import AbstractUserRepository, AbstractCacheService
from app.infrastructure.database.models import UserORM


# ... (其他导入)

class SQLAlchemyUserRepository(AbstractUserRepository):
    def __init__(self, session: AsyncSession):
        self._session = session

    async def create_user(self, user: User) -> User:
        # ... (现有实现)
        user_orm = UserORM(username=user.username, email=user.email)
        self._session.add(user_orm)
        await self._session.commit()
        await self._session.refresh(user_orm)

        return User.model_validate(user_orm)

    async def get_user_by_id(self, user_id: int) -> User | None:
        # ... (现有实现)
        stmt = select(UserORM).where(UserORM.id == user_id)
        result = await self._session.execute(stmt)
        user_orm = result.scalars().first()

        if user_orm:
            return User.model_validate(user_orm)
        return None

    # VITAL: 补齐缺失的抽象方法 get_all_users
    async def get_all_users(self) -> List[User]:
        """获取所有用户并返回 Pydantic 实体列表"""

        # 1. 构造 SELECT 语句
        stmt = select(UserORM).order_by(UserORM.id)

        # 2. 执行查询
        result = await self._session.execute(stmt)

        # 3. 获取所有结果 (scalars().all() 返回 ORM 实例列表)
        user_orms = result.scalars().all()

        # 4. 转换：ORM 实例列表 -> Pydantic 实体列表
        # 使用列表推导式进行批量转换
        users = [User.model_validate(user_orm) for user_orm in user_orms]

        return users


# Redis 缓存服务的具体实现
class RedisCacheService(AbstractCacheService):
    """
    具体的 Redis 缓存服务实现，依赖于 redis.asyncio 客户端。
    """

    def __init__(self, redis_client: redis.Redis):
        # 注入 Redis 客户端实例
        self._client = redis_client

    # ----------------------------------------------------
    # 实现 AbstractCacheService 中的 set 方法
    # ----------------------------------------------------
    async def set(self, key: str, value: str, expire: int = 3600) -> None:
        """
        设置键值对到 Redis，并设置过期时间。

        Args:
            key: 键。
            value: 值（已序列化为 JSON 字符串）。
            expire: 过期时间（秒）。
        """
        # 使用 set 方法，通过 ex 参数设置过期时间
        await self._client.set(key, value, ex=expire)

    # ----------------------------------------------------
    # 实现 AbstractCacheService 中的 get 方法
    # ----------------------------------------------------
    async def get(self, key: str) -> str | None:
        """
        从 Redis 获取值。

        Returns:
            如果找到，返回 JSON 字符串；否则返回 None。
        """
        # 由于我们在 db_setup 中设置了 decode_responses=True，
        # 结果将是字符串或 None
        result = await self._client.get(key)

        # 确保返回 None 而不是 NoneType
        return result if result is not None else None

    # ----------------------------------------------------
    # 示例：添加一个删除方法（非抽象接口必需，但实用）
    # ----------------------------------------------------
    async def delete(self, key: str) -> int:
        """从 Redis 中删除一个或多个键。"""
        return await self._client.delete(key)