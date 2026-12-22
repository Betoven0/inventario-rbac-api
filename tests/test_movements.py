API = "/api/v1"


# Helper (no es un test: no empieza con "test_"). Busca la laptop Dell y la devuelve
async def stock_laptop(client, headers):
    r = await client.get(f"{API}/products?search=LAP-DELL-001", headers=headers)
    return r.json()["items"][0]


# 1. Una salida valida resta stock y registra el antes y el despues
async def test_salida_resta_stock(client, operator_headers):
    laptop = await stock_laptop(client, operator_headers)
    data = {"movement_type": "OUT", "quantity": 5, "reason": "Venta de prueba"}

    r = await client.post(
        f"{API}/products/{laptop['id']}/movements", json=data, headers=operator_headers
    )

    assert r.status_code == 201
    body = r.json()
    assert body["previous_stock"] == 12
    assert body["new_stock"] == 7


# 2. Si no hay suficiente stock, se rechaza Y el stock no cambia
async def test_salida_sin_stock_suficiente(client, operator_headers):
    # a) busca la laptop con el helper
    # b) intenta una salida (OUT) de 999 unidades
    # c) comprueba el codigo de error
    # d) vuelve a buscar la laptop y comprueba que "stock" sigue en 12
    laptop = await stock_laptop(client, operator_headers)
    data = {"movement_type": "OUT", "quantity": 999, "reason": "Venta imposible"}
    r = await client.post(
        f"{API}/products/{laptop['id']}/movements", json=data, headers=operator_headers
    )
    assert r.status_code == 409
    after = await stock_laptop(client, operator_headers)
    assert after["stock"] == 12



# 3. Un operador no puede hacer un ajuste manual
async def test_operador_no_puede_ajustar(client, operator_headers):
    # Pista: igual que el test 1, pero cambia el movement_type y el codigo esperado
    laptop = await stock_laptop(client, operator_headers)
    data = {"movement_type": "ADJUSTMENT", "quantity": 5, "reason": "Ajuste de prueba"}
    r = await client.post(
        f"{API}/products/{laptop['id']}/movements", json=data, headers=operator_headers
    )
    assert r.status_code == 422