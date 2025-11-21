from app.domain.models import User
from app.applicaiton.interfaces.user_repository import AbstractUserRepository
from app.applicaiton.interfaces.user_repository import AbstractCacheService


class CreateUserUseCase:
    """
    用例：处理创建用户的所有应用特定业务逻辑。
    """

    # 通过构造函数注入抽象依赖 (Dependency Inversion Principle, DIP)
    def __init__(self, user_repo: AbstractUserRepository):
        self._user_repo = user_repo

    async def execute(self, username: str, email: str) -> User:
        """
        执行创建用户的业务流程。

        Args:
            username: 用户名。
            email: 用户的电子邮件。

        Returns:
            创建成功的 User 实体对象。
        """

        # 1. 创建领域实体对象并执行领域规则校验
        # 领域层确保数据结构和基础规则的完整性
        new_user = User(username=username, email=email)

        # 示例业务规则：检查邮件格式（假设 is_valid_email 包含详细检查）
        if not new_user.is_valid_email():
            # 在用例层抛出业务相关的异常
            raise ValueError("Email format is invalid or missing required parts.")

        # 2. 调用抽象存储库（Gateway）进行数据持久化
        # Use Case 协调数据流，将实体交给 Repository
        created_user = await self._user_repo.create_user(new_user)

        # 3. 返回结果给上层（Presentation Layer）
        return created_user

class GetUserUseCase:
    def __init__(self, user_repo: AbstractUserRepository, cache_service: AbstractCacheService):
        self._user_repo = user_repo
        self._cache_service = cache_service
        self.CACHE_EXPIRATION_SECONDS = 3600  # 缓存过期时间

    async def execute(self, user_id: int) -> User:
        cache_key = f"user:{user_id}"

        # --- 1. 尝试从缓存获取 (Cache Hit) ---
        cached_data = await self._cache_service.get(cache_key)

        if cached_data:
            print(f"Cache Hit for user ID: {user_id}")
            try:
                # 反序列化：将 JSON 字符串转换回 User Pydantic 模型
                user = User.model_validate_json(cached_data)
                return user
            except Exception as e:
                # 缓存数据损坏或格式错误时，记录错误并继续从数据库获取
                print(f"Error validating cached data for {cache_key}: {e}")
                # 实际应用中可能需要删除损坏的缓存

        print(f"Cache Miss for user ID: {user_id}. Fetching from DB...")

        # --- 2. 从数据库获取 (Cache Miss) ---
        user = await self._user_repo.get_user_by_id(user_id)

        if not user:
            raise FileNotFoundError(f"User with ID {user_id} not found.")

        # --- 3. 写入缓存 (Cache Set) ---

        # 序列化：将 User Pydantic 模型转换成 JSON 字符串
        user_json_data = user.model_dump_json()

        # 异步写入 Redis
        await self._cache_service.set(
            key=cache_key,
            value=user_json_data,
            expire=self.CACHE_EXPIRATION_SECONDS
        )
        print(f"Successfully set cache for user ID: {user_id}")

        return user