from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.domain.models import User
from app.applicaiton.user_cases import GetUserUseCase, CreateUserUseCase
from app.infrastructure.database.repositories import SQLAlchemyUserRepository, RedisCacheService
from app.infrastructure.database.db_setup import get_async_session, get_redis_client
from app.presentation.api.v1.schema import UserCreateRequest

router = APIRouter()


# 依赖注入函数 (Dependency Injection)
# 这是在 FastAPI 中将基础设施层连接到应用层用例的关键步骤
def get_user_repo(session: AsyncSession = Depends(get_async_session)) -> SQLAlchemyUserRepository:
    return SQLAlchemyUserRepository(session)


def get_cache_service(redis_client=Depends(get_redis_client)) -> RedisCacheService:
    return RedisCacheService(redis_client)


@router.post("/users", response_model=User, status_code=status.HTTP_201_CREATED)
async def create_user_endpoint(
        request_data: UserCreateRequest,
        user_repo=Depends(get_user_repo)
):
    # 1. 创建 Use Case 实例并注入依赖
    use_case = CreateUserUseCase(user_repo=user_repo)

    try:
        # 2. 执行 Use Case
        user = await use_case.execute(username=request_data.username, email=request_data.email)
        return user
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))


@router.get("/users/{user_id}", response_model=User)
async def get_user_endpoint(
        user_id: int,
        user_repo: SQLAlchemyUserRepository = Depends(get_user_repo),
        cache_service: RedisCacheService = Depends(get_cache_service)
):
    use_case = GetUserUseCase(user_repo=user_repo, cache_service=cache_service)

    try:
        user = await use_case.execute(user_id=user_id)
        return user
    except FileNotFoundError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")