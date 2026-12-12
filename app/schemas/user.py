from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, EmailStr, Field, ConfigDict


# 1. Base User Schema ( shared fields for many operations )
class UserBase(BaseModel):
    user_name: str = Field( min_length=3, max_length=50, examples=["Tom"])
    email: EmailStr = Field( examples=["max@example.com"])

# 2. SingUp Request model (Registration/Create)
class UserSignUp(UserBase):
    password: str = Field(min_length=8, max_length=100, examples=["secret_password123"])

# 3. SingIn Request model ( Log in )
class UserSigIn(BaseModel):
    email: EmailStr = Field(examples=["max@examle.com"])
    password: str = Field(examples=["secret_password123"])

# 4. UserUpdate Request model ( Profile update )
class UserUpdate(BaseModel):
    user_name: Optional [str] = Field(None, min_length=3, max_length=50, examples=["new_Tom"], serialization_alias="user_name")
    email: Optional [EmailStr] = Field(None, examples=["new_email@example.com"])
    password: Optional [str] = Field(None, min_length=8, max_length=100)
    is_active: Optional [bool] = None

# 5. UserDetail Response ( Detail user information int the output )
class UserDetail(UserBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    # Configuration for Pydantic v2 to automatically read data from SQLAlchemy ORM
    model_config = ConfigDict(from_attributes=True)

# 6. UserList Response (Returning a list of users with pagination)
class UserList(BaseModel):
    users: List[UserDetail]
    total: int

    model_config = ConfigDict(from_attributes=True)






