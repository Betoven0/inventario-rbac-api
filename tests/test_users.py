API = "/api/v1"

async def mi_id(client, headers):
    r = await client.get(f"{API}/auth/me", headers=headers)
    assert r.status_code == 200, r.text
    return r.json()["id"]

async def crear_ana(client):
    data = {"email": "ana@test.com", "full_name": "Ana", "password": "passw0rd!"}
    await client.post(f"{API}/auth/register", json=data)
    r = await client.post(
        f"{API}/auth/login",
        data = { "username": data["email"], "password": data["password"]},
        )
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


# Un Admin no puede Cambiar su propio Rol
async def test_admin_no_puede_cambiar_su_rol(client, admin_headers):
    admin_id = await mi_id(client, admin_headers)
    r = await client.patch(
        f"{API}/users/{admin_id}/role",
        json={"role": "VIEWER"},
        headers=admin_headers,
    )
    assert r.status_code == 403
    
# Una cuenta "Demo" esta Protegida 
async def test_cuenta_demo_protegida(client, admin_headers, operator_headers):
    operator_id = await mi_id(client, operator_headers)
    r = await client.patch(
        f"{API}/users/{operator_id}/status",
        json={"is_active": False},
        headers=admin_headers,
    )
    assert r.status_code == 403
    
# Desactiva invalia el token
async def test_desactivar_invalida_el_token(client, admin_headers):
    ana_headers = await crear_ana(client)
    ana_id = await mi_id(client, ana_headers)
    
    r = await client.patch(
        f"{API}/users/{ana_id}/status",
        json={"is_active": False},
        headers=admin_headers,
    )
    assert r.status_code == 200 #El admin si pudo activarla
    
    r = await client.get(f"{API}/auth/me", headers=ana_headers)
    assert r.status_code == 403 #el token de ana ya no sirve