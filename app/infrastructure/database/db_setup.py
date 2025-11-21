import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker # <-- 关键变更
from typing import AsyncGenerator
import redis.asyncio as redis

# --- 配置 (通常来自环境变量) ---
DATABASE_URL = os.getenv("MYSQL_URL", "mysql+aiomysql://root:root@localhost:3306/clean_arch_db")
REDIS_HOST = os.getenv("REDIS_HOST", "localhost")
REDIS_PORT = int(os.getenv("REDIS_PORT", 6379))

# --- 数据库设置 (MySQL + Async SQLAlchemy) ---

# 1. 异步引擎
engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_size=20,
    max_overflow=0
)

# 2. 异步会话工厂 (使用 async_sessionmaker)
# 这是 SQLAlchemy 2.0+ 推荐的方式，它内部已经设置 class_=AsyncSession
AsyncSessionLocal = async_sessionmaker(
    bind=engine, # 绑定到 AsyncEngine
    autocommit=False,
    autoflush=False,
    expire_on_commit=False, # 避免在 commit 后立即加载过期对象
)

# 3. 初始化数据库结构 (不变)
# ... (init_db, get_async_session, setup_redis, get_redis_client, close_redis 保持不变)

# 3. 初始化数据库结构 (在应用启动时调用)
async def init_db():
    """创建所有表结构。"""
    from app.infrastructure.database.models import Base
    async with engine.begin() as conn:
        # 注意：这里会删除并重新创建表。在生产环境中需使用数据库迁移工具（如 Alembic）
        # await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    print("MySQL 数据库初始化完成。")


# 4. 异步会话依赖函数 (供 FastAPI Depends 使用)
async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """
    提供一个异步数据库会话给 FastAPI 依赖注入。
    使用 try...finally 确保会话被关闭。
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            # 在发生异常时，如果事务未提交，则回滚
            await session.rollback()
            raise
        finally:
            await session.close()

# --- Redis 设置 ---

# 1. Redis 客户端实例
redis_client = None

async def setup_redis():
    """初始化 Redis 客户端连接池。"""
    global redis_client
    redis_client = redis.Redis(
        host=REDIS_HOST,
        port=REDIS_PORT,
        decode_responses=True # 自动将结果解码为字符串
    )
    try:
        await redis_client.ping()
        print("Redis 连接成功。")
    except Exception as e:
        print(f"Redis 连接失败: {e}")
        # 实际应用中，可能需要决定是否停止应用启动

# 2. Redis 客户端依赖函数 (供 FastAPI Depends 使用)
async def get_redis_client():
    """提供 Redis 客户端给 FastAPI 依赖注入。"""
    if redis_client is None:
        # 确保在首次使用时初始化
        await setup_redis()
    return redis_client

# 3. 关闭 Redis 连接 (在应用关闭时调用)
async def close_redis():
    """关闭 Redis 连接。"""
    if redis_client:
        await redis_client.close()
        print("Redis 连接已关闭。")