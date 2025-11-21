from pydantic import BaseModel, Field, ConfigDict
from email_validator import validate_email, EmailNotValidError


# 实体 (Entity) - 核心业务对象
class User(BaseModel):
    id: int | None = Field(None, description="用户唯一ID")
    username: str = Field(..., max_length=50)
    email: str = Field(..., max_length=100)

    model_config = ConfigDict(from_attributes=True)

    # 可以在这里添加业务方法
    def is_valid_email(self) -> bool:
        try:
            # 使用 email-validator 库进行邮箱验证
            v = validate_email(self.email)
            # 如果需要，可以更新 email 字段为规范化后的值
            self.email = v.normalized
            return True
        except EmailNotValidError as e:
            # 邮箱格式不正确
            return False