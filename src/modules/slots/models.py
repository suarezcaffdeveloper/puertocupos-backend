import enum
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Integer, ForeignKey, DateTime, Enum, Numeric
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.database.postgres import Base

class SlotStatus(str, enum.Enum):
    PENDING_DATA = "PENDING_DATA"  # Reservado en Redis, esperando datos del camión
    CONFIRMED = "CONFIRMED"        # Datos completos y QR generado
    EXPIRED = "EXPIRED"            # Pasaron los 5 minutos y no completó los datos
    CHECKED_IN = "CHECKED_IN"      # El camión ya entró al puerto (Balanza de entrada)
    COMPLETED = "COMPLETED"        # El camión descargó y se retiró (Balanza de salida)

class SlotReservation(Base):
    """
    Maneja el estado y la persistencia de un cupo asignado a un camión.
    """
    __tablename__ = "slots_reservations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    
    # Relación con la capacidad horaria del módulo de terminales
    terminal_capacity_id: Mapped[int] = mapped_column(
        ForeignKey("terminal_capacities.id", ondelete="RESTRICT"), nullable=False
    )
    
    user_id: Mapped[str] = mapped_column(String(50), nullable=False) # ID del transportista/agencia
    status: Mapped[SlotStatus] = mapped_column(
        Enum(SlotStatus), nullable=False, default=SlotStatus.PENDING_DATA
    )
    
    reserved_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    qr_code_token: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, unique=True)

    # Relación uno-a-uno: Una reserva tiene un solo camión asociado
    truck_details: Mapped[Optional["TruckDetails"]] = relationship(
        "TruckDetails", back_populates="reservation", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<SlotReservation id={self.id} status={self.status}>"


class TruckDetails(Base):
    """
    Guarda la información física, legal y de pesaje del camión.
    """
    __tablename__ = "truck_details"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    slot_reservation_id: Mapped[int] = mapped_column(
        ForeignKey("slots_reservations.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    
    truck_plate: Mapped[str] = mapped_column(String(20), nullable=False)       # Patente / Placa del camión
    driver_name: Mapped[str] = mapped_column(String(100), nullable=False)      # Nombre del chofer
    driver_id: Mapped[str] = mapped_column(String(20), nullable=False)         # DNI / Licencia
    waybill_number: Mapped[str] = mapped_column(String(50), nullable=False, unique=True) # Carta de Porte Única
    
    # Datos de pesaje (Se completan en el puerto en formato decimal, ej: 45.30 toneladas)
    estimated_weight: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    weight_in: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True)  # Peso Bruto
    weight_out: Mapped[Optional[float]] = mapped_column(Numeric(5, 2), nullable=True) # Tara (Camión vacío)

    # Relación inversa
    reservation: Mapped["SlotReservation"] = relationship("SlotReservation", back_populates="truck_details")

    def __repr__(self) -> str:
        return f"<TruckDetails plate={self.truck_plate} waybill={self.waybill_number}>"