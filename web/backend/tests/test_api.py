from datetime import date, timedelta

API = "/api/v1"


async def test_a_full_day_of_use_through_the_api(client, auth_headers):
    async def call(method, path, **kwargs):
        response = await client.request(method, API + path, headers=auth_headers, **kwargs)
        assert response.status_code < 300, response.text
        return response.json()

    checkin = (await call("POST", "/checkins", json={"mood_score": 4, "energy_score": 3, "note": "fine"}))["data"]
    assert (await call("GET", "/checkins/today"))["data"]["id"] == checkin["id"]
    await call("PATCH", f"/checkins/{checkin['id']}", json={"mood_score": 5})
    assert (await call("GET", "/checkins?days=7"))["data"][0]["mood_score"] == 5
    assert (await call("GET", "/checkins/streak"))["data"] == {
        "current_streak": 1,
        "longest_streak": 1,
        "checked_in_today": True,
    }

    tag = (await call("POST", "/tags", json={"name": "Work"}))["data"]
    entry = (await call("POST", "/journal", json={"title": "Day", "content": "Busy", "tag_ids": [tag["id"]]}))["data"]
    assert [t["name"] for t in entry["tags"]] == ["work"]

    page = await call("GET", "/journal", params={"tag_ids": [tag["id"]], "search": "bus"})
    assert (page["total"], page["total_pages"], page["data"][0]["id"]) == (1, 1, entry["id"])
    await call("PUT", f"/journal/{entry['id']}", json={"tag_ids": []})
    assert (await call("GET", f"/journal/{entry['id']}"))["data"]["tags"] == []
    assert (await call("GET", "/tags"))["data"][0]["entry_count"] == 0

    habit = (await call("POST", "/habits", json={"name": "Walk", "target_per_week": 5}))["data"]
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    await call("POST", f"/habits/{habit['id']}/log", json={"completed_date": yesterday})
    toggled = (await call("POST", f"/habits/{habit['id']}/log", json={}))["data"]
    assert (toggled["completed"], toggled["current_streak"]) == (True, 2)
    assert (await call("GET", "/habits"))["data"][0]["completed_today"] is True

    dashboard = (await call("GET", "/dashboard/summary?days=7"))["data"]
    assert (dashboard["checkin_count"], dashboard["journal_count"], dashboard["longest_active_streak"]) == (1, 1, 2)
    insights = (await call("GET", "/insights/summary?days=7"))["data"]
    assert len(insights["weekday"]) == 7

    export = (await call("GET", "/users/me/export"))["data"]
    assert export["counts"]["habit_logs"] == 2

    await call("PUT", "/users/me", json={"full_name": "Renamed"})
    assert (await call("GET", "/users/me"))["data"]["full_name"] == "Renamed"

    await call("DELETE", f"/journal/{entry['id']}")
    await call("DELETE", f"/tags/{tag['id']}")
    await call("DELETE", f"/habits/{habit['id']}")
    await call("DELETE", f"/checkins/{checkin['id']}")
    assert (await call("GET", "/checkins/today"))["data"] is None


async def test_password_change_and_account_deletion(client, auth_headers):
    response = await client.put(
        f"{API}/users/me/password",
        json={"current_password": "wrong-one", "new_password": "NewPass123"},
        headers=auth_headers,
    )
    assert response.status_code == 401

    response = await client.put(
        f"{API}/users/me/password",
        json={"current_password": "TestPass123", "new_password": "NewPass123"},
        headers=auth_headers,
    )
    assert response.status_code == 200

    response = await client.request(
        "DELETE", f"{API}/users/me", json={"password": "NewPass123", "confirm": "DELETE"}, headers=auth_headers
    )
    assert response.json()["data"]["removed"]["refresh_tokens"] == 1
    assert (await client.get(f"{API}/users/me", headers=auth_headers)).status_code == 401


async def test_errors_use_the_standard_envelope(client, auth_headers):
    response = await client.get(f"{API}/habits/00000000-0000-0000-0000-000000000000", headers=auth_headers)

    assert response.status_code == 404
    assert response.json() == {"success": False, "error": {"code": "NOT_FOUND", "message": "Habit not found"}}
