import pytest


@pytest.mark.asyncio
async def test_change_password_flow(client):
    phone = "19900000001"
    initial_password = "123456"
    new_password = "654321"

    register_response = await client.post(
        "/api/v1/users",
        json={"phone": phone, "password": initial_password, "nickname": "测试用户"},
    )
    assert register_response.status_code == 200, register_response.text

    login_response = await client.post(
        "/api/v1/auth/token",
        data={"username": phone, "password": initial_password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert login_response.status_code == 200, login_response.text
    token = login_response.json()["access_token"]

    change_response = await client.post(
        "/api/v1/users/change-password",
        json={"current_password": initial_password, "new_password": new_password},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert change_response.status_code == 200, change_response.text
    assert change_response.json()["message"] == "Password updated successfully"

    old_login_response = await client.post(
        "/api/v1/auth/token",
        data={"username": phone, "password": initial_password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert old_login_response.status_code == 401, old_login_response.text

    new_login_response = await client.post(
        "/api/v1/auth/token",
        data={"username": phone, "password": new_password},
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert new_login_response.status_code == 200, new_login_response.text
    new_token = new_login_response.json()["access_token"]

    invalid_change_response = await client.post(
        "/api/v1/users/change-password",
        json={"current_password": initial_password, "new_password": "777777"},
        headers={"Authorization": f"Bearer {new_token}"},
    )
    assert invalid_change_response.status_code == 400, invalid_change_response.text
    assert invalid_change_response.json()["detail"] == "Current password is incorrect"
