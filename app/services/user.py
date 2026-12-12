import bcrypt
import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError, IntegrityError
from sqlalchemy.future import select
from sqlalchemy import func
from typing import Optional, Sequence
from fastapi import HTTPException, status

# Importing user ORM-model
from app.db.models import User

# Importing our valid Pydantic-schemas
from app.schemas.user import UserSignUp, UserUpdate

# Initialized logger for this module
logger = logging.getLogger(__name__)


# === Utility for working with passwords ===
def hash_password(password: str) -> str:
    """ Hashing password by means of bcrypt before saving in database. """
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')


# === Services CRUD-operations ===

async def get_all_users(db: AsyncSession, skip: int = 0, limit: int = 100) -> tuple[Sequence[User], int]:
    """1. Getting all users from database"""
    try:
        # Get the total number of users for pagination
        total_result = await db.execute(select(func.count(User.id)))
        total = total_result.scalar_one()

        # Retrieve a specific page of users
        result = await db.execute(select(User).offset(skip).limit(limit))
        users = result.scalars().all()

        return users,total

    except SQLAlchemyError as e:
        logger.error(f"Database error while fetching all users: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while creating the user list"
        )


async def get_user_by_id(db: AsyncSession, user_id: int) -> Optional[User]:
    """2. Searching for a user by their ID """
    try:
        result = await db.execute(select(User).where(User.id == user_id))
        return result.scalar_one_or_none()
    except SQLAlchemyError as e:
        logger.error(f"Database error while fetching user ID {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while searching for a user"
        )


async def get_user_by_email(db: AsyncSession, email: str) -> Optional[User]:
    """ Additional function: Search by email to check for uniqueness """
    try:
        result = await db.execute(select(User).where(User.email == email))
        return result.scalar_one_or_none()
    except SQLAlchemyError as e:
        logger.error(f"Database error while fetching user ID {email} : {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error during email verification"
        )

async def create_new_user(db: AsyncSession, user_in: UserSignUp) -> User:
    """3. Creating new user with necessary password hashing"""
    try:
        # hashing the password before passing the data to the database
        hashed_pwd = hash_password(user_in.password)

        # Create object of ORM-model
        # noinspection argument-list
        db_user = User(
            user_name=user_in.user_name,
            email=user_in.email,
            hashed_password=hashed_pwd,  # Store the hash, NOT the plain-text password!
            is_active=True
        )

        db.add(db_user)
        await db.commit()
        await db.refresh(db_user)
        return db_user

    except IntegrityError as e:
        await db.rollback() # Make sure to roll back the transaction in case of an error !!!
        logger.warning(f"Integrity error while creating user ({user_in.email}): {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email or user_name already exists "
        )
    except SQLAlchemyError as e:
        await db.rollback()
        logger.error(f"Database error while creating user ({user_in.email}): {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create user due to a database error"
        )


async def update_existing_user(db: AsyncSession, user_id: int, user_in: UserUpdate) -> Optional[User]:
    """4. Updating existing user data """
    db_user = await get_user_by_id(db, user_id)
    if not db_user:
        return None

    # Updating only those fields, that the client passed in request
    update_data = user_in.model_dump(exclude_unset=True)
    if not update_data:
        return db_user

    try:
        for key,value in update_data.items():
            if key == "password":
                # if user decide to update password - hashing new password
                db_user.hashed_password = hash_password(value)
            else:
                # update any other fields (user_name, email, is_active)
                setattr(db_user, key, value)

        await db.commit()
        await db.refresh(db_user)

        # We log exactly which fields were changed ( without outputing the password itself!)
        updated_fields = list(update_data.keys())
        logger.info(f"Updated user ID={user_id}. Modified fields: {updated_fields}")
        return db_user

    except IntegrityError as e:
        await db.rollback()
        logger.warning(f"Integrity error while updating user ID={user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The new email or username is already taken by another user"
        )

    except SQLAlchemyError as e:
        await db.rollback()
        logger.error(f"Database error while updating user ID={user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while updating user"
        )

async def delete_user_by_id(db: AsyncSession, user_id: int) -> bool:
    """5. Deleting a user from the database by their ID. """
    db_user = await get_user_by_id(db, user_id)
    if not db_user:
        logger.warning(f"Delete failed: User with ID: {user_id} not found")
        return False

    try:
        await db.delete(db_user)
        await db.commit()

        # Log the deletion of a record from database
        logger.info(f"Deleted user: ID={user_id}, email='{db_user.email}'")
        return True

    except SQLAlchemyError as e:
        await db.rollback()
        logger.error(f"Database error while deleting user ID= {user_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while deleting user"
        )
