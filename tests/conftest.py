"""Fixtures compartidas por todos los tests.

pytest lee este archivo automaticamente. Cada fixture es una pieza que se
prepara ANTES del test y se limpia DESPUES. Un test las pide por su nombre:

    async def test_algo(client, admin_headers): ...
"""
import os

# 1) Usar una BD SOLO para tests. Debe ir ANTES de importar la app,
#    porque la configuracion se lee al importar (tu inventory.db no se toca).
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_inventory.db"
os.environ["DEMO_MODE"] = "true"
os.environ["SECRET_KEY"] = "clave-solo-para-tests-no-usar-en-produccion"
os.environ["FIRST_ADMIN_PASSWORD"] = "SoloTests123!"

from collections.abc import AsyncIterator  # noqa: E402

import httpx  # noqa: E402
import pytest  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402

API = "/api/v1"


#2 Cliente HTTP con una BD LIMPIA en cada test.
#  Borra todas las tablas -> el lifespan las crea de nuevo y siembra los datos demo
#  (admin, 3 usuarios demo y 8 productos). Asi ningun test depende de otro.
@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    async with app.router.lifespan_context(app):
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
            yield c


#3 Helper: pide un token de demo para el rol indicado y lo arma como header
async def _headers_for(client: httpx.AsyncClient, role: str) -> dict[str, str]:
    r = await client.post(f"{API}/auth/demo-login/{role}")
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture
async def admin_headers(client) -> dict[str, str]:
    return await _headers_for(client, "ADMIN")


@pytest.fixture
async def operator_headers(client) -> dict[str, str]:
    return await _headers_for(client, "OPERATOR")


@pytest.fixture
async def viewer_headers(client) -> dict[str, str]:
    return await _headers_for(client, "VIEWER")
