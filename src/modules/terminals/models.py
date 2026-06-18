from datetime import date, time
from typing import List
from sqlalchemy import String, Integer, Date, Time, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from src.database.postgres import Base

class Terminal(Base):
    """
    Representa una Terminal Portuaria (ej: Terminal 6, Puerto San Martín, etc.)
    """
    __tablename__ = "terminals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True)
    grain_type_supported: Mapped[str] = mapped_column(String(50), nullable=False) # ej: "SOJA", "MAIZ", "TRIGO"

    # Relación uno-a-muchos: Una terminal tiene muchas configuraciones de capacidad horaria
    capacities: Mapped[List["TerminalCapacity"]] = relationship(
        "TerminalCapacity", 
        back_populates="terminal", 
        cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<Terminal name={self.name} grain={self.grain_type_supported}>"


class TerminalCapacity(Base):
    """
    Representa la capacidad máxima de camiones permitidos en un bloque de 1 hora.
    Ejemplo: El 2026-06-15 a las 08:00:00, la Terminal 1 soporta máximo 15 camiones.
    """
    __tablename__ = "terminal_capacities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    terminal_id: Mapped[int] = mapped_column(ForeignKey("terminals.id", ondelete="CASCADE"), nullable=False)
    
    date: Mapped[date] = mapped_column(Date, nullable=False)
    slot_time: Mapped[time] = mapped_column(Time, nullable=False) # ej: 08:00:00, 09:00:00
    max_trucks: Mapped[int] = mapped_column(Integer, nullable=False, default=10)

    # Relación inversa hacia Terminal
    terminal: Mapped["Terminal"] = relationship("Terminal", back_populates="capacities")

    # Restricción Única: No puede haber dos reglas de capacidad para la misma terminal en la misma fecha y hora
    __table_args__ = (
        UniqueConstraint("terminal_id", "date", "slot_time", name="uq_terminal_date_slot"),
    )

    def __repr__(self) -> str:
        return f"<TerminalCapacity date={self.date} time={self.slot_time} max={self.max_trucks}>"