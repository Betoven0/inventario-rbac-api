from app.db.init_db import SAMPLE_USERS

API = "/api/v1"


async def test_admin_puede_modificar_empleados_de_ejemplo(client, admin_headers):
    for email, _, _ in SAMPLE_USERS:
        r = await client.get(f"{API}/users", params={"search": email}, headers=admin_headers)
        user_id = r.json()["items"][0]["id"]

        r = await client.patch(
            f"{API}/users/{user_id}/role", json={"role": "ADMIN"}, headers=admin_headers
        )
        assert r.status_code == 200
        assert r.json()["role"] == "ADMIN"

        r = await client.patch(
            f"{API}/users/{user_id}/status", json={"is_active": False}, headers=admin_headers
        )
        assert r.status_code == 200
        assert r.json()["is_active"] is False
