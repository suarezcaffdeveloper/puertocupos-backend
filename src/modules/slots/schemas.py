from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, field_validator
import re
from src.modules.slots.models import SlotStatus


# ----------------------------------------------------
# SCHEMAS PARA LOS DETALLES DEL CAMIÓN (TruckDetails)
# ----------------------------------------------------

class TruckDetailsBase(BaseModel):
    truck_plate: str = Field(..., description="Patente/Placa del camión")
    driver_name: str = Field(..., min_length=5, max_length=100)
    driver_id: str = Field(..., description="Documento de identidad del chofer")
    waybill_number: str = Field(..., description="Número único de la Carta de Porte")
    estimated_weight: float = Field(..., gt=1.0, lt=60.0, description="Peso estimado en toneladas (Entre 1 y 60)")

    @field_validator("truck_plate")
    @classmethod
    def validate_plate(cls, value: str) -> str:
        """
        Limpia la patente quitando espacios/guiones y la pasa a mayúsculas.
        Garantiza que no envíen caracteres extraños.
        """
        cleaned = re.sub(r"[\s-]", "", value).upper()
        if not cleaned.isalnum():
            raise ValueError("La patente solo debe contener letras y números")
        return cleaned


class TruckDetailsCreate(TruckDetailsBase):
    pass


class TruckDetailsResponse(TruckDetailsBase):
    id: int
    weight_in: Optional[float] = None
    weight_out: Optional[float] = None

    class Config:
        from_attributes = True


# ----------------------------------------------------
# SCHEMAS PARA LAS RESERVAS (SlotReservation)
# ----------------------------------------------------

class SlotReserveRequest(BaseModel):
    """
    Paso 1: El usuario solo pide reservar el lugar enviando el ID horaria de la terminal.
    Esto debe ser ultra rápido en Redis.
    """
    terminal_capacity_id: int
    user_id: str = Field(..., description="ID o CUIT de la empresa transportista")


class SlotConfirmRequest(BaseModel):
    """
    Paso 2: El usuario envía los datos del camión para confirmar el cupo bloqueado.
    """
    truck_details: TruckDetailsCreate


class SlotReservationResponse(BaseModel):
    """
    Respuesta que se le devuelve al usuario con el estado del cupo.
    """
    id: int
    terminal_capacity_id: int
    user_id: str
    status: SlotStatus
    reserved_at: datetime
    expires_at: datetime
    qr_code_token: Optional[str] = None
    truck_details: Optional[TruckDetailsResponse] = None

    model_config = {
        "from_attributes": True,
    }

class SlotReservationMinimalResponse(BaseModel):
    """Respuesta optimizada para la fase de reserva inicial (Ultra rápida)"""
    id: int
    terminal_capacity_id: int
    user_id: str
    status: SlotStatus
    reserved_at: datetime
    expires_at: datetime

    class Config:
        from_attributes = True

class TruckWeightRequest(BaseModel):
    """Datos enviados por el sistema automático de balanzas del puerto"""
    weight_in: float = Field(..., gt=5.0, lt=80.0, description="Peso bruto de entrada en toneladas")
    weight_out: float = Field(..., gt=5.0, lt=40.0, description="Peso tara de salida (camión vacío)")