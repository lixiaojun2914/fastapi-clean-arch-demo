from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.infrastructure.database.db_setup import init_db, setup_redis, close_redis
from app.presentation.api.v1.endpoints import router as user_router


# --- 1. 定义 Lifespan Context Manager ---

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用的生命周期处理函数。
    'yield' 之前的代码在应用启动时执行。
    'yield' 之后的代码在应用关闭时执行。
    """
    print("Application starting up...")

    # === 启动 (Startup) 逻辑 ===
    await init_db()  # 初始化 MySQL 表结构
    await setup_redis()  # 初始化 Redis 连接

    # 将控制权交给 FastAPI，应用开始处理请求
    yield

    # === 关闭 (Shutdown) 逻辑 ===
    print("Application shutting down...")
    await close_redis()  # 关闭 Redis 连接


# --- 2. 创建 FastAPI 实例并传入 lifespan ---

# 将 lifespan 函数传递给 FastAPI 构造函数
app = FastAPI(
    title="Clean Architecture Demo",
    lifespan=lifespan  # 使用 lifespan 替换 on_event
)

# 注册 API 路由
app.include_router(user_router, prefix="/v1", tags=["users"])

# 运行 FastAPI (使用 uvicorn app.main:app --reload)