from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")

#1 respuesta paginada reutilizada para cualguier listado
# El frontend siempre recibe la misma forma : items + datos a paginar
class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int #total de registros que cumplen el filtro
    limit: int #cuantos se pidieron
    offset: int #desde donde se empezo
    