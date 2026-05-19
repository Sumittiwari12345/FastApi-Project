#!/usr/bin/env python3
"""
Project Verification Script
Checks that all required files and endpoints are present
"""

import os
import sys
from pathlib import Path

def check_file_exists(filepath: str, description: str) -> bool:
    """Check if a file exists."""
    if Path(filepath).exists():
        print(f"✅ {description}: {filepath}")
        return True
    else:
        print(f"❌ {description}: {filepath} (MISSING)")
        return False

def check_directory_exists(dirpath: str, description: str) -> bool:
    """Check if a directory exists."""
    if Path(dirpath).is_dir():
        print(f"✅ {description}: {dirpath}")
        return True
    else:
        print(f"❌ {description}: {dirpath} (MISSING)")
        return False

def check_file_contains(filepath: str, text: str, description: str) -> bool:
    """Check if a file contains specific text."""
    try:
        with open(filepath, 'r') as f:
            content = f.read()
            if text in content:
                print(f"✅ {description}")
                return True
            else:
                print(f"❌ {description} (NOT FOUND)")
                return False
    except FileNotFoundError:
        print(f"❌ {description} (FILE NOT FOUND)")
        return False

def main():
    """Run all verification checks."""
    checks = []
    
    print("\n" + "="*60)
    print("FastAPI Assignment - Project Verification")
    print("="*60 + "\n")
    
    # Check main files
    print("📁 Checking main files...")
    checks.append(check_file_exists("README.md", "README"))
    checks.append(check_file_exists("QUICK_START.md", "Quick Start Guide"))
    checks.append(check_file_exists("ASSIGNMENT_CHECKLIST.md", "Assignment Checklist"))
    checks.append(check_file_exists("DEPLOYMENT_GUIDE.md", "Deployment Guide"))
    checks.append(check_file_exists(".env.example", "Environment Template"))
    checks.append(check_file_exists("requirements.txt", "Requirements"))
    checks.append(check_file_exists("pytest.ini", "Pytest Config"))
    checks.append(check_file_exists("alembic.ini", "Alembic Config"))
    checks.append(check_file_exists("docker-compose.yml", "Docker Compose"))
    checks.append(check_file_exists("Dockerfile", "Dockerfile"))
    
    # Check directories
    print("\n📂 Checking directories...")
    checks.append(check_directory_exists("app", "App Directory"))
    checks.append(check_directory_exists("tests", "Tests Directory"))
    checks.append(check_directory_exists("alembic", "Alembic Directory"))
    checks.append(check_directory_exists("alembic/versions", "Migrations Directory"))
    
    # Check app structure
    print("\n🏗️  Checking app structure...")
    checks.append(check_directory_exists("app/cache", "Cache Module"))
    checks.append(check_directory_exists("app/config", "Config Module"))
    checks.append(check_directory_exists("app/models", "Models Module"))
    checks.append(check_directory_exists("app/routes", "Routes Module"))
    checks.append(check_directory_exists("app/schemas", "Schemas Module"))
    checks.append(check_directory_exists("app/services", "Services Module"))
    checks.append(check_directory_exists("app/utils", "Utils Module"))
    
    # Check model files
    print("\n🗄️  Checking models...")
    checks.append(check_file_exists("app/models/user.py", "User Model"))
    checks.append(check_file_exists("app/models/post.py", "Post Model"))
    checks.append(check_file_contains("app/models/user.py", "class User", "User Model Definition"))
    checks.append(check_file_contains("app/models/post.py", "class Post", "Post Model Definition"))
    
    # Check route files
    print("\n🛣️  Checking routes...")
    checks.append(check_file_exists("app/routes/auth.py", "Auth Routes"))
    checks.append(check_file_exists("app/routes/users.py", "User Routes"))
    checks.append(check_file_exists("app/routes/posts.py", "Post Routes"))
    checks.append(check_file_contains("app/routes/users.py", "POST", "Create User Endpoint"))
    checks.append(check_file_contains("app/routes/users.py", "GET", "Get User Endpoint"))
    checks.append(check_file_contains("app/routes/users.py", "PUT", "Update User Endpoint"))
    checks.append(check_file_contains("app/routes/users.py", "DELETE", "Delete User Endpoint"))
    checks.append(check_file_contains("app/routes/users.py", "search", "Search Endpoint"))
    checks.append(check_file_contains("app/routes/users.py", "stats", "Stats Endpoint"))
    
    # Check service files
    print("\n⚙️  Checking services...")
    checks.append(check_file_exists("app/services/auth_service.py", "Auth Service"))
    checks.append(check_file_exists("app/services/user_service.py", "User Service"))
    checks.append(check_file_exists("app/services/post_service.py", "Post Service"))
    checks.append(check_file_contains("app/services/user_service.py", "create_user", "Create User Service"))
    checks.append(check_file_contains("app/services/user_service.py", "list_users", "List Users Service"))
    checks.append(check_file_contains("app/services/user_service.py", "get_stats", "Stats Service"))
    
    # Check schema files
    print("\n📝 Checking schemas...")
    checks.append(check_file_exists("app/schemas/auth.py", "Auth Schemas"))
    checks.append(check_file_exists("app/schemas/user.py", "User Schemas"))
    checks.append(check_file_exists("app/schemas/post.py", "Post Schemas"))
    checks.append(check_file_contains("app/schemas/user.py", "UserStats", "User Stats Schema"))
    checks.append(check_file_contains("app/schemas/post.py", "PostCountByUser", "Post Count Schema"))
    
    # Check cache
    print("\n💾 Checking caching...")
    checks.append(check_file_exists("app/cache/redis.py", "Redis Cache"))
    checks.append(check_file_contains("app/cache/redis.py", "init_redis", "Redis Init"))
    checks.append(check_file_contains("app/cache/redis.py", "get_json", "Cache Get"))
    checks.append(check_file_contains("app/cache/redis.py", "set_json", "Cache Set"))
    checks.append(check_file_contains("app/cache/redis.py", "CACHE HIT", "Cache Hit Logging"))
    
    # Check utilities
    print("\n🔧 Checking utilities...")
    checks.append(check_file_exists("app/utils/exceptions.py", "Exceptions"))
    checks.append(check_file_exists("app/utils/security.py", "Security"))
    checks.append(check_file_exists("app/utils/logging.py", "Logging"))
    checks.append(check_file_contains("app/utils/exceptions.py", "NotFoundError", "Not Found Exception"))
    checks.append(check_file_contains("app/utils/exceptions.py", "ConflictError", "Conflict Exception"))
    
    # Check main app
    print("\n🚀 Checking main app...")
    checks.append(check_file_exists("app/main.py", "Main App"))
    checks.append(check_file_exists("app/database.py", "Database"))
    checks.append(check_file_contains("app/main.py", "FastAPI", "FastAPI App"))
    checks.append(check_file_contains("app/main.py", "include_router", "Router Inclusion"))
    checks.append(check_file_contains("app/main.py", "init_redis", "Redis Init"))
    
    # Check tests
    print("\n🧪 Checking tests...")
    checks.append(check_file_exists("tests/test_api.py", "Test File"))
    checks.append(check_file_contains("tests/test_api.py", "test_user_crud_flow", "User CRUD Test"))
    checks.append(check_file_contains("tests/test_api.py", "test_posts_flow", "Posts Test"))
    checks.append(check_file_contains("tests/test_api.py", "@pytest.mark.asyncio", "Async Tests"))
    
    # Check migrations
    print("\n🔄 Checking migrations...")
    checks.append(check_file_exists("alembic/env.py", "Alembic Env"))
    checks.append(check_file_exists("alembic/versions/202605190001_initial.py", "Initial Migration"))
    checks.append(check_file_contains("alembic/versions/202605190001_initial.py", "users", "Users Table Migration"))
    checks.append(check_file_contains("alembic/versions/202605190001_initial.py", "posts", "Posts Table Migration"))
    
    # Summary
    print("\n" + "="*60)
    passed = sum(checks)
    total = len(checks)
    percentage = (passed / total) * 100 if total > 0 else 0
    
    print(f"\n📊 Results: {passed}/{total} checks passed ({percentage:.1f}%)")
    
    if passed == total:
        print("\n✅ All checks passed! Project is ready for submission.")
        return 0
    else:
        print(f"\n⚠️  {total - passed} checks failed. Please review the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
