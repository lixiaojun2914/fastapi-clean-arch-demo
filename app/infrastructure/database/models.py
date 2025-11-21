from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import String

# 1. 定义声明式基类 (推荐)
# 所有 ORM 模型都将继承自这个 Base
class Base(DeclarativeBase):
    pass

# 2. 定义 ORM 模型
class UserORM(Base):
    __tablename__ = 'users'

    # 使用 Mapped<T> 进行类型提示，SQLAlchemy 自动推断 Column 类型
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50))
    # 唯一性约束和索引也可以这样定义
    email: Mapped[str] = mapped_column(String(100), unique=True, index=True)