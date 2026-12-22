API = "/api/v1"

#datos de un product valido (Reutilizables en varios tests)
NUEVO = {
    "sku": "  nuevo-001 ",          # con espacios y minusculas a proposito
    "name": "Producto nuevo",
    "category": "Pruebas",
    "unit_price": 99.5,
    "min_stock": 2,
    "initial_stock": 10,
}


#1 el filtro de low_stock solo devuelve productos en alerta

async def test_filtro_low_stock(client, viewer_headers):
    r = await client.get(f"{API}/products?low_stock=true", headers=viewer_headers)
    assert r.status_code == 200
    assert r.json()["total"] == 3
    
#2 el admin crea un producto: el SKU se normaliza y el stock inicial se respeta
async def test_admin_crea_producto(client, admin_headers):
    r = await client.post(f"{API}/products", json=NUEVO, headers=admin_headers) 
    assert r.status_code == 201 
    body = r.json()
    assert body["sku"] == "NUEVO-001"  
    assert body["stock"] == 10  

#3 no se pueden crear dos productos con el mismo sku
async def test_sku_duplicado_da_409(client, admin_headers):
    r1= await client.post(f"{API}/products" , json=NUEVO, headers=admin_headers)
    r2= await client.post(f"{API}/products" , json=NUEVO, headers=admin_headers)
    
    assert r1.status_code == 201
    assert r2.status_code == 409
    