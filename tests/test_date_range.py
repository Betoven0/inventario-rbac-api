from datetime import datetime

import pytest
from sqlalchemy import update

from app.db.session import AsyncSessionLocal
from app.models.audit import AuditLog

API = "/api/v1"
MEXICO = "America/Mexico_City"


# Las 02:00 UTC del 31 de diciembre son las 20:00 del dia 30 en Mexico
@pytest.fixture
async def movimientos_de_noche(client):
    async with AsyncSessionLocal() as db:
        await db.execute(update(AuditLog).values(created_at=datetime(2026, 12, 31, 2, 0)))
        await db.commit()


async def _total(client, headers, day, tz):
    params = {"date_from": day, "date_to": day, "tz": tz}
    r = await client.get(f"{API}/audit-logs", params=params, headers=headers)
    assert r.status_code == 200, r.text
    return r.json()["total"]


async def test_filtro_respeta_la_zona_horaria(client, admin_headers, movimientos_de_noche):
    assert await _total(client, admin_headers, "2026-12-30", MEXICO) == 7
    assert await _total(client, admin_headers, "2026-12-31", MEXICO) == 0
    assert await _total(client, admin_headers, "2026-12-31", "UTC") == 7


async def test_csv_usa_la_hora_local(client, admin_headers, movimientos_de_noche):
    params = {"date_from": "2026-12-30", "date_to": "2026-12-30", "tz": MEXICO}
    r = await client.get(f"{API}/reports/audit-logs.csv", params=params, headers=admin_headers)
    assert r.status_code == 200
    assert r.text.count("2026-12-30T20:00:00") == 7


@pytest.mark.parametrize(
    "params",
    [
        {"date_from": "2026-12-31", "date_to": "2026-12-30"},
        {"tz": "Marte/Olimpo"},
        {"tz": "../etc/passwd"},
        {"date_to": "9999-12-31"},
    ],
)
async def test_fechas_invalidas_dan_422(client, admin_headers, params):
    for path in ("audit-logs", "reports/audit-logs.csv"):
        r = await client.get(f"{API}/{path}", params=params, headers=admin_headers)
        assert r.status_code == 422
