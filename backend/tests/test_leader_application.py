import pytest

from app.core.security import get_password_hash
from app.models import LeaderStatus, User, UserRole


@pytest.mark.asyncio
async def test_leader_application_approval_flow(client, session_maker):
    user_phone = "16600000001"
    user_password = "leader123"

    register_response = await client.post(
        "/api/v1/users",
        json={"phone": user_phone, "password": user_password, "nickname": "申请团长"},
    )
    assert register_response.status_code == 200

    login_response = await client.post(
        "/api/v1/auth/token",
        data={"username": user_phone, "password": user_password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert login_response.status_code == 200
    user_token = login_response.json()["access_token"]

    apply_response = await client.post(
        "/api/v1/leaders/apply",
        json={"name": "张团长", "id_card": "440301199001011234", "bank_account": "6222020000000000"},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert apply_response.status_code == 201, apply_response.text
    leader_id = apply_response.json()["id"]
    assert apply_response.json()["status"] == LeaderStatus.PENDING.value

    me_response = await client.get(
        "/api/v1/leaders/me",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert me_response.status_code == 200
    assert me_response.json()["status"] == LeaderStatus.PENDING.value

    admin_phone = "19900000099"
    admin_password = "admin123"
    async with session_maker() as session:
        admin_user = User(
            phone=admin_phone,
            password_hash=get_password_hash(admin_password),
            nickname="超级管理员",
            role=UserRole.ADMIN,
        )
        session.add(admin_user)
        await session.commit()

    admin_login = await client.post(
        "/api/v1/auth/token",
        data={"username": admin_phone, "password": admin_password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert admin_login.status_code == 200
    admin_token = admin_login.json()["access_token"]

    review_response = await client.put(
        f"/api/v1/leaders/{leader_id}/review",
        json={"approved": True},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert review_response.status_code == 200, review_response.text
    assert review_response.json()["status"] == LeaderStatus.APPROVED.value

    me_after_review = await client.get(
        "/api/v1/leaders/me",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert me_after_review.status_code == 200
    assert me_after_review.json()["status"] == LeaderStatus.APPROVED.value
    assert me_after_review.json()["verified"] is True

    profile_response = await client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert profile_response.status_code == 200
    assert profile_response.json()["role"] == "leader"

    duplicate_apply = await client.post(
        "/api/v1/leaders/apply",
        json={"name": "张团长", "id_card": "440301199001011234", "bank_account": "6222020000000000"},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert duplicate_apply.status_code == 400
