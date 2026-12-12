import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from fastapi import HTTPException

from app.db.models import Base
from app.schemas.user import UserSignUp, UserUpdate
from app.services import user as user_service

# We use temporary in-memory SQLite database for fast, isilated test.
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

@pytest_asyncio.fixture()
async def db_session() -> AsyncSession:
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)

    # Create tables before each test
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async_session = async_sessionmaker(engine, expire_on_commit=False)

    async with async_session() as session:
        yield session

    # Delete tables after text
    async with engine.begin() as conn:
        await  conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.mark.asyncio
async def test_create_user_and_password_hashing(db_session: AsyncSession):
    """ Test user creation and verify that the password is stored as a hash."""
    user_data = UserSignUp(
        user_name="TestUser",
        email="test@example.com",
        password="plain_password_123"
    )

    created_user = await user_service.create_new_user(db_session, user_data)
    assert created_user.id is not None
    assert created_user.email == "test@example.com"
    assert created_user.is_active is True

    # Verify that the password is hashed, not stored in plain text
    assert created_user.hashed_password != "plain_password_123"
    assert created_user.hashed_password.startswith("$2b$")


@pytest.mark.asyncio
async def test_get_user_by_id_and_pagination(db_session: AsyncSession):
    """ Test for retrieving a user by ID and for pagination functionality"""
    # Create 3 Users
    for user in range(3):
        await user_service.create_new_user(
            db_session,
            UserSignUp(user_name=f"User_{user}", email=f"user_{user}@example.com", password="password123")
        )

    # Checking pagination (taking 2 records, skipping the 1-st)
    users, total = await user_service.get_all_users(db_session, skip=1, limit=2)
    assert total == 3
    assert len(users) == 2

    # Testing search by ID
    fetched_user = await user_service.get_user_by_id(db_session, users[0].id)
    assert fetched_user is not None
    assert fetched_user.email == users[0].email


@pytest.mark.asyncio
async def test_update_user(db_session: AsyncSession):
    """User data update test"""
    user = await user_service.create_new_user(
        db_session,
        UserSignUp(user_name="OldName", email="update@example.com", password="oldpassword123")
    )

    old_hash = user.hashed_password

    update_data = UserUpdate(user_name="NewName", password="newpassword123")
    updated_user = await  user_service.update_existing_user(db_session, user.id, update_data)

    assert updated_user is not None
    assert updated_user.user_name == "NewName"
    assert updated_user.hashed_password != old_hash


@pytest.mark.asyncio
async def test_delete_user(db_session: AsyncSession):
    """User deletion test"""
    user = await user_service.create_new_user(
        db_session,
        UserSignUp(user_name="ToDelete", email="delete@example.com", password="password123")
    )

    is_deleted = await user_service.delete_user_by_id(db_session, user.id)
    assert is_deleted is True

    # We verify that the user is no longer is the database.
    deleted_user = await user_service.get_user_by_id(db_session, user.id)
    assert deleted_user is None


@pytest.mark.asyncio
async def test_duplicate_email_error(db_session: AsyncSession):
    """Test of error handling when attempting to create a duplicate email"""
    user_data = UserSignUp(user_name="User1", email="dup@example.com", password="password123")
    await user_service.create_new_user(db_session, user_data)

    # Attempting to create a second user with the same email should raise an HTTPException 400
    with pytest.raises(HTTPException) as exc_info:
        await user_service.create_new_user(db_session, user_data)

    assert exc_info.value.status_code == 400








