API = "/api/v1"

#1 un operadors no puede cargar reportes 
async def test_operador_no_puede_descarga_reportes(client, operator_headers):
    r = await client.get(f"{API}/reports/inventory.csv", headers= operator_headers)
    assert r.status_code == 403

#2 un nombre que parece formula sale neutralizado en el csv
async def test_csv_neutraliza_formula(client, admin_headers):
    data = {
        "sku": "MALO-001",
        "name": "=1+1",
        "category": "Pruebas",
        "unit_price": 10,
        "min_stock": 1,
        "initial_stock": 5, 
    }
    
    r = await client.post(f"{API}/products", json=data, headers=admin_headers)
    assert r.status_code == 201
    
    r = await client.get(f"{API}/reports/inventory.csv", headers = admin_headers)
    assert r.status_code == 200
    
    assert "'=1+1" in r.text 