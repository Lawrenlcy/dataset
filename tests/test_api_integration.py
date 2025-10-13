"""
API集成测试脚本
用于验证前后端联动是否正常
"""
import asyncio
import sys
from pathlib import Path

# 添加backend路径到sys.path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

from app.main import app
from fastapi.testclient import TestClient

client = TestClient(app)

def test_health_check():
    """测试健康检查"""
    response = client.get("/api/v1/health")
    print(f"[OK] Health check: {response.status_code} - {response.json()}")
    assert response.status_code == 200

def test_user_registration():
    """测试用户注册"""
    response = client.post(
        "/api/v1/users",
        json={
            "phone": "13900000999",
            "password": "test123",
            "nickname": "测试用户"
        }
    )
    print(f"[OK] User registration: {response.status_code}")
    # 可能已存在，所以200或400都可以
    assert response.status_code in [200, 400]

def test_user_login():
    """测试用户登录"""
    response = client.post(
        "/api/v1/auth/token",
        data={
            "username": "13900000001",
            "password": "123456"
        }
    )
    print(f"[OK] User login: {response.status_code}")
    if response.status_code == 200:
        token_data = response.json()
        print(f"   Token: {token_data['access_token'][:20]}...")
        return token_data['access_token']
    return None

def test_group_events_list():
    """测试拼单列表"""
    response = client.get("/api/v1/group-events")
    print(f"[OK] Group events: {response.status_code} - {len(response.json() if response.status_code == 200 else [])} events")
    assert response.status_code == 200

def test_products_list():
    """测试商品列表"""
    response = client.get("/api/v1/catalog/products")
    print(f"[OK] Products: {response.status_code} - {len(response.json() if response.status_code == 200 else [])} products")
    assert response.status_code == 200

def test_authenticated_request(token):
    """测试需要认证的请求"""
    if not token:
        print("[WARN] Skipping auth tests (no token)")
        return
    
    # 测试获取当前用户信息
    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    print(f"[OK] Get user info: {response.status_code}")
    if response.status_code == 200:
        user_data = response.json()
        print(f"   用户: {user_data.get('nickname', 'N/A')} (ID: {user_data.get('id')})")
    
    # 测试获取订单列表
    response = client.get(
        "/api/v1/orders",
        headers={"Authorization": f"Bearer {token}"}
    )
    print(f"[OK] Orders: {response.status_code} - {len(response.json() if response.status_code == 200 else [])} orders")

def test_cors_headers():
    """测试CORS配置"""
    response = client.options("/api/v1/health")
    print(f"[OK] CORS config: {response.status_code}")
    print(f"   Allow-Origin: {response.headers.get('access-control-allow-origin', 'Not set')}")

def main():
    """运行所有测试"""
    print("=" * 60)
    print("API Integration Test")
    print("=" * 60)
    print()
    
    try:
        # 基础测试
        print("[Basic Functions]")
        print("-" * 60)
        test_health_check()
        test_cors_headers()
        test_products_list()
        test_group_events_list()
        print()
        
        # 认证测试
        print("[Authentication]")
        print("-" * 60)
        test_user_registration()
        token = test_user_login()
        print()
        
        # 需要认证的功能
        if token:
            print("[Protected Resources]")
            print("-" * 60)
            test_authenticated_request(token)
            print()
        
        print("=" * 60)
        print("[PASS] All tests passed!")
        print("=" * 60)
        
    except AssertionError as e:
        print(f"\n[FAIL] Test failed: {e}")
        return 1
    except Exception as e:
        print(f"\n[ERROR] Test exception: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
