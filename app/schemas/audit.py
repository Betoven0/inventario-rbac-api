from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.audit import MovementType


#1 lo que envia el  operador o admin para registrar una entrada, salida o ajuste
class StockMovementCreate(BaseModel):
    movement_type: MovementType
    quantity: int = Field(..., ge=0, description = 'IN/OUT: unidades a mover. ADJUST: conteo fisico final')
    reason: str = Field(...,min_length=3, max_length=255, description = 'Motivo contable del movimiento')
    
    @model_validator(mode= 'after')
    def validate_quantity(self):
        if self.movement_type in (MovementType.IN, MovementType.OUT) and self.quantity == 0:
            raise ValueError("Las entradas y salidas deben mover al menos 1 unidad")
        return self
#2 Registro inmutable que devuelve la bitacora de audiotria 
class AuditLogResponse(BaseModel):
    id: int
    product_id: int
    user_id: int
    movement_type: MovementType
    quantity: int
    previous_stock: int
    new_stock: int
    reason: str
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)

#3 Bitacora "enriquecida": incluye datos legibles del producto y del usuario
#  (el frontend y el reporte CSV la muestran sin hacer peticiones extra)
class AuditLogDetailResponse(AuditLogResponse):
    product_sku: str
    product_name: str
    user_email: str