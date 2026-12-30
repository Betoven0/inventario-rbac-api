from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import Depends, HTTPException, Query, status
from sqlalchemy import Select


#1 Rango de fechas ya convertido a UTC, que es como se guardan en la BD.
#  Ejemplo: el 30 de diciembre en Mexico (UTC-6) va de las 06:00 UTC
#  del dia 30 a las 06:00 UTC del dia 31.
@dataclass(frozen=True)
class DateRange:
    start: datetime | None  # incluido
    end: datetime | None    # NO incluido
    zone: ZoneInfo

    def apply(self, query: Select, column) -> Select:
        if self.start is not None:
            query = query.where(column >= self.start)
        if self.end is not None:
            query = query.where(column < self.end)
        return query

    def to_local(self, value: datetime) -> datetime:
        """Convierte una fecha de la BD a la hora local del usuario"""
        if value.tzinfo is None:  # SQLite la devuelve sin zona, pero es UTC
            value = value.replace(tzinfo=UTC)
        return value.astimezone(self.zone).replace(tzinfo=None)


def _invalid(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=detail)


#2 Dependencia compartida por /audit-logs y /reports/audit-logs.csv
def get_date_range(
    date_from: Annotated[date | None, Query(description="Desde (incluido), AAAA-MM-DD")] = None,
    date_to: Annotated[date | None, Query(description="Hasta (incluido), AAAA-MM-DD")] = None,
    tz: Annotated[
        str, Query(max_length=64, description="Zona horaria, por ejemplo America/Mexico_City")
    ] = "UTC",
) -> DateRange:
    if date_from and date_to and date_from > date_to:
        raise _invalid("La fecha Desde no puede ser posterior a la fecha Hasta")

    try:
        zone = ZoneInfo(tz)
    except (KeyError, ValueError, OSError):
        raise _invalid("Zona horaria no valida")

    def midnight_utc(day: date) -> datetime:
        return datetime.combine(day, time.min, tzinfo=zone).astimezone(UTC)

    try:
        return DateRange(
            start=midnight_utc(date_from) if date_from else None,
            # medianoche del dia SIGUIENTE: asi se incluye todo el dia date_to
            end=midnight_utc(date_to + timedelta(days=1)) if date_to else None,
            zone=zone,
        )
    except OverflowError:
        raise _invalid("Fecha fuera de rango")


AuditDateRange = Annotated[DateRange, Depends(get_date_range)]
