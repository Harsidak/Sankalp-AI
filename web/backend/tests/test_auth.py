from app.core.rate_limit import MAX_ATTEMPTS

REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
REFRESH = "/api/v1/auth/refresh"


async def register(client, email="user@test.dev", password="TestPass123"):
    return await client.post(REGISTER, json={"email": email, "password": password, "full_name": "Test User"})


async def test_register_returns_a_token_pair(client):
    response = await register(client)

    assert response.status_code == 201
    assert {"access_token", "refresh_token"} <= response.json()["data"].keys()


async def test_duplicate_email_is_a_conflict(client):
    await register(client)
    response = await register(client, password="Different123")

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "CONFLICT"


async def test_login(client):
    await register(client)

    assert (await client.post(LOGIN, json={"email": "user@test.dev", "password": "TestPass123"})).status_code == 200
    assert (await client.post(LOGIN, json={"email": "user@test.dev", "password": "WrongPass1"})).status_code == 401
    assert (await client.post(LOGIN, json={"email": "nobody@test.dev", "password": "TestPass123"})).status_code == 401


async def test_profile_requires_a_valid_access_token(client):
    token = (await register(client)).json()["data"]["access_token"]

    response = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.json()["data"]["email"] == "user@test.dev"

    assert (await client.get("/api/v1/users/me")).status_code == 401
    assert (await client.get("/api/v1/users/me", headers={"Authorization": "Bearer junk"})).status_code == 401


async def test_refresh_token_cannot_be_used_as_access_token(client):
    refresh_token = (await register(client)).json()["data"]["refresh_token"]

    response = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {refresh_token}"})
    assert response.status_code == 401


async def test_refresh_rotates_the_token_after_a_fresh_read(client, db_session):
    original = (await register(client)).json()["data"]["refresh_token"]
    db_session.expire_all()  # force a real read of the stored token row

    response = await client.post(REFRESH, json={"refresh_token": original})

    assert response.status_code == 200
    assert response.json()["data"]["refresh_token"] != original


async def test_a_rotated_refresh_token_cannot_be_replayed(client):
    original = (await register(client)).json()["data"]["refresh_token"]
    await client.post(REFRESH, json={"refresh_token": original})

    assert (await client.post(REFRESH, json={"refresh_token": original})).status_code == 401


async def test_logout_revokes_the_refresh_token(client):
    tokens = (await register(client)).json()["data"]
    headers = {"Authorization": f"Bearer {tokens['access_token']}"}

    await client.post("/api/v1/auth/logout", json={"refresh_token": tokens["refresh_token"]}, headers=headers)

    assert (await client.post(REFRESH, json={"refresh_token": tokens["refresh_token"]})).status_code == 401


async def test_login_is_rate_limited(client):
    for _ in range(MAX_ATTEMPTS):
        await client.post(LOGIN, json={"email": "user@test.dev", "password": "WrongPass1"})

    response = await client.post(LOGIN, json={"email": "user@test.dev", "password": "WrongPass1"})
    assert response.status_code == 429


async def test_health(client):
    response = await client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json()["status"] in ("healthy", "degraded")
