API = "/api/v1"

#el registro siempre crea viewer, aunque alguien intente cambiar al rol de admin
async def test_registro_crea_viewer(client):
    #arranque(prepara)
    data = {
        "email": "Hacker@Test.com",
        "full_name": "Hacker",
        "password": "Passw0rd!",
        "role": "ADMIN",  #Intento de escalar privilegios
    }
    #Act(actual)
    r = await client.post(f"{API}/auth/register", json=data)
    #Assert(verifica)
    assert r.status_code == 201
    body = r.json()
    assert body["role"] == "VIEWER"
    assert body["email"] == "hacker@test.com" #se normalizo
    
#un viewer no puede crear productos
async def test_viewer_no_crea_producto(client, viewer_headers):
    data = {
        "sku": "X-1",
        "name": "Test",
        "category": "Test",
        "unit_price": 10,
        "initial_stock": 1,
        "min_stock": 5,
    }
    r = await client.post(f"{API}/products", json=data, headers=viewer_headers)
    assert r.status_code == 403
    
async def test_registro_duplicado_da_409(client):
    data = {
        "email": "ana@test.com",
        "full_name": "Ana",
        "password": "password",
    }   
    #act: registra dos iguales
    primero = await client.post(f"{API}/auth/register", json=data)
    segundo = await client.post(f"{API}/auth/register", json=data)
    
    #assert> entra el primero, el segundo lo rechaza
    assert primero.status_code == 201
    assert segundo.status_code == 409

async def test_login_con_password_incorrecta_da_401(client):
    # data= (no json=) porque OAuth2PasswordRequestForm espera un FORMULARIO
    r = await client.post(
        f"{API}/auth/login",
        data={"username": "admin@inventario.com", "password": "incorrecta"},
    )
    assert r.status_code == 401
    assert "access_token" not in r.json()   # y por supuesto, sin token

async def test_me_devuelve_permisos_del_operador(client, operator_headers):
    r = await client.get(f"{API}/auth/me", headers=operator_headers)

    assert r.status_code == 200
    body = r.json()
    assert body["role"] == "OPERATOR"
    # Lo que SÍ puede hacer
    assert "stock:move" in body["permissions"]
    # Lo que NO puede hacer (igual de importante)
    assert "user:manage" not in body["permissions"]
    assert "stock:adjust" not in body["permissions"]