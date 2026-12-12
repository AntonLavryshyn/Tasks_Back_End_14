from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import  AsyncSession

# Importing sessions to get database session ( configured in your db folder )
from app.db.session import get_db_session

# Importing Pydantic schemas
from app.schemas.user import UserSignUp, UserUpdate, UserDetail, UserList

# Importing the last services layer with business-logic
from app.services import user as user_service

router = APIRouter(
    prefix="/users",
    tags=["Users"]
)

# 1. Retrieving all users
@router.get("/", response_model=UserList)
async def get_users(
        skip: int = Query(0, ge=0, description="How many records to skip"),
        limit: int = Query(10, ge=1, le=100, description="Maximum number of records per page"),
        db: AsyncSession = Depends(get_db_session)
):
        users, total = await user_service.get_all_users(db, skip=skip, limit=limit)
        return UserList(users=users, total=total)

# 2. Getting user by ID
@router.get("/{user_id}", response_model=UserDetail)
async def get_user(user_id: int, db: AsyncSession = Depends(get_db_session)):
    user = await user_service.get_user_by_id(db, user_id)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user

# 3. Creating new user ( on input UserSingUP, on output UserDetail)
@router.post("/", response_model=UserDetail, status_code=status.HTTP_201_CREATED)
async def create_user(user_in: UserSignUp, db: AsyncSession = Depends(get_db_session)):
    existing_user = await user_service.get_user_by_email(db, user_in.email)
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The user has already registered with this email"
        )

    new_user = await user_service.create_new_user(db, user_in)
    return new_user

# 4. Updating user data ( on input UserUpdate, on output UserDetail)
@router.put("/{user_id}", response_model=UserDetail)
async def update_user(user_id: int, user_in: UserUpdate, db: AsyncSession = Depends(get_db_session)):
    updated_user = await user_service.update_existing_user(db, user_id, user_in)
    if not updated_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found for updating"
        )
    return updated_user

# 5. Deleting a user
@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id: int, db: AsyncSession = Depends(get_db_session)):
    success = await user_service.delete_user_by_id(db, user_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found for deleting"
        )
    return  None

