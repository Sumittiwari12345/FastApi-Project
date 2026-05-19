import os
from datetime import datetime, timedelta, timezone

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["REDIS_URL"] = "redis://localhost:6379/15"
os.environ["ADMIN_EMAIL"] = "admin@example.com"
os.environ["ADMIN_PASSWORD"] = "secret123"

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.database import Base, get_db
from app.main import app

test_engine = create_async_engine(os.environ["DATABASE_URL"], connect_args={"check_same_thread": False})
TestingSessionLocal = async_sessionmaker(test_engine, expire_on_commit=False, class_=AsyncSession)


async def override_get_db():
    async with TestingSessionLocal() as session:
        yield session


@pytest_asyncio.fixture(autouse=True)
async def setup_database():
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


async def auth_headers(client: AsyncClient) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/token",
        json={"email": "admin@example.com", "password": "secret123"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


# ==================== Health Check Tests ====================

@pytest.mark.asyncio
async def test_health_check(client: AsyncClient):
    """Test health check endpoint."""
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


# ==================== Authentication Tests ====================

@pytest.mark.asyncio
async def test_auth_token_creation(client: AsyncClient):
    """Test JWT token creation with valid credentials."""
    response = await client.post(
        "/api/v1/auth/token",
        json={"email": "admin@example.com", "password": "secret123"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"


@pytest.mark.asyncio
async def test_auth_invalid_credentials(client: AsyncClient):
    """Test JWT token creation with invalid credentials."""
    response = await client.post(
        "/api/v1/auth/token",
        json={"email": "admin@example.com", "password": "wrong-password"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_auth_invalid_email_format(client: AsyncClient):
    """Test JWT token creation with invalid email format."""
    response = await client.post(
        "/api/v1/auth/token",
        json={"email": "invalid-email", "password": "secret123"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_protected_endpoint_without_token(client: AsyncClient):
    """Test that protected endpoints require authentication."""
    response = await client.post(
        "/api/v1/users",
        json={"name": "Test", "email": "test@example.com"},
    )
    assert response.status_code == 403


# ==================== User CRUD Tests ====================

@pytest.mark.asyncio
async def test_user_creation(client: AsyncClient):
    """Test creating a new user."""
    headers = await auth_headers(client)
    response = await client.post(
        "/api/v1/users",
        json={"name": "John Doe", "email": "john@example.com"},
        headers=headers,
    )
    assert response.status_code == 201
    user = response.json()
    assert user["name"] == "John Doe"
    assert user["email"] == "john@example.com"
    assert "id" in user
    assert "created_at" in user


@pytest.mark.asyncio
async def test_user_creation_invalid_email(client: AsyncClient):
    """Test creating a user with invalid email."""
    headers = await auth_headers(client)
    response = await client.post(
        "/api/v1/users",
        json={"name": "John Doe", "email": "invalid-email"},
        headers=headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_user_creation_empty_name(client: AsyncClient):
    """Test creating a user with empty name."""
    headers = await auth_headers(client)
    response = await client.post(
        "/api/v1/users",
        json={"name": "", "email": "john@example.com"},
        headers=headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_user_creation_duplicate_email(client: AsyncClient):
    """Test creating a user with duplicate email."""
    headers = await auth_headers(client)
    
    # Create first user
    response1 = await client.post(
        "/api/v1/users",
        json={"name": "John Doe", "email": "john@example.com"},
        headers=headers,
    )
    assert response1.status_code == 201
    
    # Try to create second user with same email
    response2 = await client.post(
        "/api/v1/users",
        json={"name": "Jane Doe", "email": "john@example.com"},
        headers=headers,
    )
    assert response2.status_code == 409
    assert "already exists" in response2.json()["message"]


@pytest.mark.asyncio
async def test_get_user(client: AsyncClient):
    """Test fetching a single user."""
    headers = await auth_headers(client)
    
    # Create user
    create_response = await client.post(
        "/api/v1/users",
        json={"name": "John Doe", "email": "john@example.com"},
        headers=headers,
    )
    user_id = create_response.json()["id"]
    
    # Get user
    response = await client.get(f"/api/v1/users/{user_id}")
    assert response.status_code == 200
    user = response.json()
    assert user["id"] == user_id
    assert user["name"] == "John Doe"
    assert user["email"] == "john@example.com"


@pytest.mark.asyncio
async def test_get_user_not_found(client: AsyncClient):
    """Test fetching a non-existent user."""
    response = await client.get("/api/v1/users/999")
    assert response.status_code == 404
    assert "not found" in response.json()["message"]


@pytest.mark.asyncio
async def test_update_user(client: AsyncClient):
    """Test updating a user."""
    headers = await auth_headers(client)
    
    # Create user
    create_response = await client.post(
        "/api/v1/users",
        json={"name": "John Doe", "email": "john@example.com"},
        headers=headers,
    )
    user_id = create_response.json()["id"]
    
    # Update user
    update_response = await client.put(
        f"/api/v1/users/{user_id}",
        json={"name": "Jane Doe", "email": "jane@example.com"},
        headers=headers,
    )
    assert update_response.status_code == 200
    updated_user = update_response.json()
    assert updated_user["name"] == "Jane Doe"
    assert updated_user["email"] == "jane@example.com"


@pytest.mark.asyncio
async def test_update_user_partial(client: AsyncClient):
    """Test partial update of a user (only name)."""
    headers = await auth_headers(client)
    
    # Create user
    create_response = await client.post(
        "/api/v1/users",
        json={"name": "John Doe", "email": "john@example.com"},
        headers=headers,
    )
    user_id = create_response.json()["id"]
    
    # Partial update
    update_response = await client.put(
        f"/api/v1/users/{user_id}",
        json={"name": "Jane Doe"},
        headers=headers,
    )
    assert update_response.status_code == 200
    updated_user = update_response.json()
    assert updated_user["name"] == "Jane Doe"
    assert updated_user["email"] == "john@example.com"  # Email unchanged


@pytest.mark.asyncio
async def test_update_user_not_found(client: AsyncClient):
    """Test updating a non-existent user."""
    headers = await auth_headers(client)
    response = await client.put(
        "/api/v1/users/999",
        json={"name": "Jane Doe"},
        headers=headers,
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_user(client: AsyncClient):
    """Test deleting a user."""
    headers = await auth_headers(client)
    
    # Create user
    create_response = await client.post(
        "/api/v1/users",
        json={"name": "John Doe", "email": "john@example.com"},
        headers=headers,
    )
    user_id = create_response.json()["id"]
    
    # Delete user
    delete_response = await client.delete(f"/api/v1/users/{user_id}", headers=headers)
    assert delete_response.status_code == 204
    
    # Verify user is deleted
    get_response = await client.get(f"/api/v1/users/{user_id}")
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_delete_user_not_found(client: AsyncClient):
    """Test deleting a non-existent user."""
    headers = await auth_headers(client)
    response = await client.delete("/api/v1/users/999", headers=headers)
    assert response.status_code == 404


# ==================== Pagination Tests ====================

@pytest.mark.asyncio
async def test_list_users_pagination(client: AsyncClient):
    """Test pagination of user list."""
    headers = await auth_headers(client)
    
    # Create 15 users
    for i in range(15):
        await client.post(
            "/api/v1/users",
            json={"name": f"User {i}", "email": f"user{i}@example.com"},
            headers=headers,
        )
    
    # Test page 1
    response1 = await client.get("/api/v1/users?page=1&limit=10")
    assert response1.status_code == 200
    data1 = response1.json()
    assert data1["page"] == 1
    assert data1["limit"] == 10
    assert data1["total"] == 15
    assert len(data1["items"]) == 10
    
    # Test page 2
    response2 = await client.get("/api/v1/users?page=2&limit=10")
    assert response2.status_code == 200
    data2 = response2.json()
    assert data2["page"] == 2
    assert len(data2["items"]) == 5
    
    # Test limit
    response3 = await client.get("/api/v1/users?page=1&limit=5")
    assert response3.status_code == 200
    data3 = response3.json()
    assert len(data3["items"]) == 5


@pytest.mark.asyncio
async def test_list_users_invalid_pagination(client: AsyncClient):
    """Test pagination with invalid parameters."""
    # Invalid page
    response1 = await client.get("/api/v1/users?page=0&limit=10")
    assert response1.status_code == 422
    
    # Invalid limit (too high)
    response2 = await client.get("/api/v1/users?page=1&limit=200")
    assert response2.status_code == 422


# ==================== Search and Filter Tests ====================

@pytest.mark.asyncio
async def test_search_users_by_name(client: AsyncClient):
    """Test searching users by name."""
    headers = await auth_headers(client)
    
    # Create test users
    await client.post(
        "/api/v1/users",
        json={"name": "John Doe", "email": "john@example.com"},
        headers=headers,
    )
    await client.post(
        "/api/v1/users",
        json={"name": "Jane Smith", "email": "jane@example.com"},
        headers=headers,
    )
    
    # Search by name
    response = await client.get("/api/v1/users/search?name=john")
    assert response.status_code == 200
    users = response.json()
    assert len(users) == 1
    assert users[0]["name"] == "John Doe"


@pytest.mark.asyncio
async def test_search_users_by_name_case_insensitive(client: AsyncClient):
    """Test that name search is case-insensitive."""
    headers = await auth_headers(client)
    
    # Create test user
    await client.post(
        "/api/v1/users",
        json={"name": "John Doe", "email": "john@example.com"},
        headers=headers,
    )
    
    # Search with different case
    response = await client.get("/api/v1/users/search?name=JOHN")
    assert response.status_code == 200
    users = response.json()
    assert len(users) == 1
    assert users[0]["name"] == "John Doe"


@pytest.mark.asyncio
async def test_search_users_by_created_after(client: AsyncClient):
    """Test filtering users by created_after date."""
    headers = await auth_headers(client)
    
    # Create test user
    await client.post(
        "/api/v1/users",
        json={"name": "John Doe", "email": "john@example.com"},
        headers=headers,
    )
    
    # Search with past date (should find user)
    yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).date()
    response1 = await client.get(f"/api/v1/users/search?created_after={yesterday}")
    assert response1.status_code == 200
    users1 = response1.json()
    assert len(users1) == 1
    
    # Search with future date (should find nothing)
    tomorrow = (datetime.now(timezone.utc) + timedelta(days=1)).date()
    response2 = await client.get(f"/api/v1/users/search?created_after={tomorrow}")
    assert response2.status_code == 200
    users2 = response2.json()
    assert len(users2) == 0


@pytest.mark.asyncio
async def test_search_users_combined_filters(client: AsyncClient):
    """Test searching with multiple filters."""
    headers = await auth_headers(client)
    
    # Create test users
    await client.post(
        "/api/v1/users",
        json={"name": "John Doe", "email": "john@example.com"},
        headers=headers,
    )
    await client.post(
        "/api/v1/users",
        json={"name": "John Smith", "email": "johnsmith@example.com"},
        headers=headers,
    )
    
    # Search with combined filters
    yesterday = (datetime.now(timezone.utc) - timedelta(days=1)).date()
    response = await client.get(f"/api/v1/users/search?name=john&created_after={yesterday}")
    assert response.status_code == 200
    users = response.json()
    assert len(users) == 2


# ==================== User Statistics Tests ====================

@pytest.mark.asyncio
async def test_user_stats(client: AsyncClient):
    """Test user statistics endpoint."""
    headers = await auth_headers(client)
    
    # Create test users with different domains
    await client.post(
        "/api/v1/users",
        json={"name": "User 1", "email": "user1@gmail.com"},
        headers=headers,
    )
    await client.post(
        "/api/v1/users",
        json={"name": "User 2", "email": "user2@gmail.com"},
        headers=headers,
    )
    await client.post(
        "/api/v1/users",
        json={"name": "User 3", "email": "user3@yahoo.com"},
        headers=headers,
    )
    
    # Get stats
    response = await client.get("/api/v1/users/stats")
    assert response.status_code == 200
    stats = response.json()
    assert stats["total_users"] == 3
    assert stats["users_created_last_7_days"] == 3
    assert stats["grouped_by_email_domain"]["gmail.com"] == 2
    assert stats["grouped_by_email_domain"]["yahoo.com"] == 1


@pytest.mark.asyncio
async def test_user_stats_empty(client: AsyncClient):
    """Test user statistics with no users."""
    response = await client.get("/api/v1/users/stats")
    assert response.status_code == 200
    stats = response.json()
    assert stats["total_users"] == 0
    assert stats["users_created_last_7_days"] == 0
    assert stats["grouped_by_email_domain"] == {}


# ==================== Post CRUD Tests ====================

@pytest.mark.asyncio
async def test_create_post(client: AsyncClient):
    """Test creating a new post."""
    headers = await auth_headers(client)
    
    # Create user
    user_response = await client.post(
        "/api/v1/users",
        json={"name": "John Doe", "email": "john@example.com"},
        headers=headers,
    )
    user_id = user_response.json()["id"]
    
    # Create post
    post_response = await client.post(
        "/api/v1/posts",
        json={"user_id": user_id, "title": "First Post", "content": "Post content"},
        headers=headers,
    )
    assert post_response.status_code == 201
    post = post_response.json()
    assert post["user_id"] == user_id
    assert post["title"] == "First Post"
    assert post["content"] == "Post content"
    assert "id" in post
    assert "created_at" in post


@pytest.mark.asyncio
async def test_create_post_invalid_user(client: AsyncClient):
    """Test creating a post for non-existent user."""
    headers = await auth_headers(client)
    
    response = await client.post(
        "/api/v1/posts",
        json={"user_id": 999, "title": "First Post", "content": "Post content"},
        headers=headers,
    )
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_create_post_invalid_data(client: AsyncClient):
    """Test creating a post with invalid data."""
    headers = await auth_headers(client)
    
    # Create user
    user_response = await client.post(
        "/api/v1/users",
        json={"name": "John Doe", "email": "john@example.com"},
        headers=headers,
    )
    user_id = user_response.json()["id"]
    
    # Create post with empty title
    response = await client.post(
        "/api/v1/posts",
        json={"user_id": user_id, "title": "", "content": "Post content"},
        headers=headers,
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_list_posts(client: AsyncClient):
    """Test listing posts."""
    headers = await auth_headers(client)
    
    # Create user
    user_response = await client.post(
        "/api/v1/users",
        json={"name": "John Doe", "email": "john@example.com"},
        headers=headers,
    )
    user_id = user_response.json()["id"]
    
    # Create posts
    await client.post(
        "/api/v1/posts",
        json={"user_id": user_id, "title": "Post 1", "content": "Content 1"},
        headers=headers,
    )
    await client.post(
        "/api/v1/posts",
        json={"user_id": user_id, "title": "Post 2", "content": "Content 2"},
        headers=headers,
    )
    
    # List posts
    response = await client.get("/api/v1/posts")
    assert response.status_code == 200
    posts = response.json()
    assert len(posts) == 2


@pytest.mark.asyncio
async def test_list_posts_by_user(client: AsyncClient):
    """Test listing posts filtered by user."""
    headers = await auth_headers(client)
    
    # Create two users
    user1_response = await client.post(
        "/api/v1/users",
        json={"name": "User 1", "email": "user1@example.com"},
        headers=headers,
    )
    user1_id = user1_response.json()["id"]
    
    user2_response = await client.post(
        "/api/v1/users",
        json={"name": "User 2", "email": "user2@example.com"},
        headers=headers,
    )
    user2_id = user2_response.json()["id"]
    
    # Create posts for both users
    await client.post(
        "/api/v1/posts",
        json={"user_id": user1_id, "title": "User 1 Post", "content": "Content"},
        headers=headers,
    )
    await client.post(
        "/api/v1/posts",
        json={"user_id": user2_id, "title": "User 2 Post", "content": "Content"},
        headers=headers,
    )
    
    # List posts for user 1
    response = await client.get(f"/api/v1/posts?user_id={user1_id}")
    assert response.status_code == 200
    posts = response.json()
    assert len(posts) == 1
    assert posts[0]["user_id"] == user1_id


# ==================== Post Statistics Tests ====================

@pytest.mark.asyncio
async def test_post_stats(client: AsyncClient):
    """Test post statistics endpoint."""
    headers = await auth_headers(client)
    
    # Create two users
    user1_response = await client.post(
        "/api/v1/users",
        json={"name": "User 1", "email": "user1@example.com"},
        headers=headers,
    )
    user1_id = user1_response.json()["id"]
    
    user2_response = await client.post(
        "/api/v1/users",
        json={"name": "User 2", "email": "user2@example.com"},
        headers=headers,
    )
    user2_id = user2_response.json()["id"]
    
    # Create posts
    await client.post(
        "/api/v1/posts",
        json={"user_id": user1_id, "title": "Post 1", "content": "Content"},
        headers=headers,
    )
    await client.post(
        "/api/v1/posts",
        json={"user_id": user1_id, "title": "Post 2", "content": "Content"},
        headers=headers,
    )
    await client.post(
        "/api/v1/posts",
        json={"user_id": user2_id, "title": "Post 1", "content": "Content"},
        headers=headers,
    )
    
    # Get stats
    response = await client.get("/api/v1/posts/stats")
    assert response.status_code == 200
    stats = response.json()
    assert len(stats) == 2
    
    # Find stats for each user
    user1_stat = next(s for s in stats if s["user_id"] == user1_id)
    user2_stat = next(s for s in stats if s["user_id"] == user2_id)
    
    assert user1_stat["posts_count"] == 2
    assert user2_stat["posts_count"] == 1


@pytest.mark.asyncio
async def test_post_stats_with_no_posts(client: AsyncClient):
    """Test post statistics when user has no posts."""
    headers = await auth_headers(client)
    
    # Create user without posts
    await client.post(
        "/api/v1/users",
        json={"name": "User", "email": "user@example.com"},
        headers=headers,
    )
    
    # Get stats
    response = await client.get("/api/v1/posts/stats")
    assert response.status_code == 200
    stats = response.json()
    assert len(stats) == 1
    assert stats[0]["posts_count"] == 0


# ==================== Post Deletion and Cascade Tests ====================

@pytest.mark.asyncio
async def test_delete_user_deletes_posts_cascade(client: AsyncClient):
    """Test that deleting a user deletes their posts (cascade)."""
    headers = await auth_headers(client)
    
    # Create user
    user_response = await client.post(
        "/api/v1/users",
        json={"name": "John Doe", "email": "john@example.com"},
        headers=headers,
    )
    user_id = user_response.json()["id"]
    
    # Create post
    await client.post(
        "/api/v1/posts",
        json={"user_id": user_id, "title": "Post", "content": "Content"},
        headers=headers,
    )
    
    # Verify post exists
    list_response1 = await client.get(f"/api/v1/posts?user_id={user_id}")
    assert len(list_response1.json()) == 1
    
    # Delete user
    await client.delete(f"/api/v1/users/{user_id}", headers=headers)
    
    # Verify posts are deleted
    list_response2 = await client.get(f"/api/v1/posts?user_id={user_id}")
    assert len(list_response2.json()) == 0


# ==================== CRUD Flow Tests ====================

@pytest.mark.asyncio
async def test_user_crud_flow(client: AsyncClient):
    """Test complete user CRUD flow."""
    headers = await auth_headers(client)

    # Create
    create_response = await client.post(
        "/api/v1/users",
        json={"name": "Sumit", "email": "sumit@example.com"},
        headers=headers,
    )
    assert create_response.status_code == 201
    user = create_response.json()
    assert user["email"] == "sumit@example.com"

    # Test duplicate email constraint
    duplicate_response = await client.post(
        "/api/v1/users",
        json={"name": "Sumit 2", "email": "sumit@example.com"},
        headers=headers,
    )
    assert duplicate_response.status_code == 409

    # Read (list)
    list_response = await client.get("/api/v1/users?page=1&limit=10")
    assert list_response.status_code == 200
    assert list_response.json()["total"] == 1

    # Read (single)
    detail_response = await client.get(f"/api/v1/users/{user['id']}")
    assert detail_response.status_code == 200
    assert detail_response.json()["name"] == "Sumit"

    # Update
    update_response = await client.put(
        f"/api/v1/users/{user['id']}",
        json={"name": "Updated Sumit"},
        headers=headers,
    )
    assert update_response.status_code == 200
    assert update_response.json()["name"] == "Updated Sumit"

    # Delete
    delete_response = await client.delete(f"/api/v1/users/{user['id']}", headers=headers)
    assert delete_response.status_code == 204

    # Verify deletion
    missing_response = await client.get(f"/api/v1/users/{user['id']}")
    assert missing_response.status_code == 404


@pytest.mark.asyncio
async def test_posts_flow(client: AsyncClient):
    """Test complete posts flow with user and relationships."""
    headers = await auth_headers(client)
    
    user_response = await client.post(
        "/api/v1/users",
        json={"name": "Post Owner", "email": "owner@example.com"},
        headers=headers,
    )
    user_id = user_response.json()["id"]

    post_response = await client.post(
        "/api/v1/posts",
        json={"user_id": user_id, "title": "First Post", "content": "Post content"},
        headers=headers,
    )
    assert post_response.status_code == 201

    list_response = await client.get(f"/api/v1/posts?user_id={user_id}")
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1

    stats_response = await client.get("/api/v1/posts/stats")
    assert stats_response.status_code == 200
    assert stats_response.json()[0]["posts_count"] == 1
