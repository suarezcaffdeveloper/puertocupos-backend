from datetime import date, time
from pydantic import BaseModel, Field, field_validator


# ----------------------------------------------------
# SCHEMAS PARA CAPACIDAD HORARIA (TerminalCapacity)
# ----------------------------------------------------

class TerminalCapacityBase(BaseModel):
    date: date
    slot_time: time
    max_trucks: int = Field(..., gt=0, description="La capacidad máxima de camiones debe ser mayor a 0")


class TerminalCapacityCreate(TerminalCapacityBase):
    """Esquema para recibir los datos al crear una capacidad horaria"""
    pass


class TerminalCapacityResponse(TerminalCapacityBase):
    """Esquema para devolver los datos de una capacidad horaria"""
    id: int

    class Config:
        from_attributes = True  # Permite a Pydantic leer modelos de SQLAlchemy directamente


# ----------------------------------------------------
# SCHEMAS PARA LA TERMINAL PORTUARIA (Terminal)
# ----------------------------------------------------

class TerminalBase(BaseModel):
    name: str = Field(..., min_length=3, max_length=100, description="Nombre de la terminal portuaria")
    grain_type_supported: str = Field(..., description="Tipo de grano: SOJA, MAIZ o TRIGO")

    @field_validator("grain_type_supported")
    @classmethod
    def validate_grain_type(cls, value: str) -> str:
        """Validador personalizado para asegurar que solo se ingresen granos válidos"""
        allowed_grains = ["SOJA", "MAIZ", "TRIGO"]
        upper_value = value.strip().upper()
        
        if upper_value not in allowed_grains:
            raise ValueError(f"Tipo de grano inválido. Valores permitidos: {', '.join(allowed_grains)}")
        
        return upper_value


class TerminalCreate(TerminalBase):
    """Esquema de entrada para crear una terminal desde 0"""
    pass


class TerminalResponse(TerminalBase):
    """Esquema de salida que devuelve los datos completos de la terminal"""
    id: int
    # Incluimos de forma anidada sus capacidades horarias si existieran
    capacities: list[TerminalCapacityResponse] = []

    class Config:
        from_attributes = True