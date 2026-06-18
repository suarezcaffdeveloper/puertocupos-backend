from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status
from src.modules.terminals.models import Terminal, TerminalCapacity
from src.modules.terminals.schemas import TerminalCreate, TerminalCapacityCreate


async def create_terminal(db: AsyncSession, terminal_data: TerminalCreate) -> Terminal:
    """
    Crea una nueva terminal portuaria si el nombre no existe previamente.
    """
    # 1. Verificar si ya existe una terminal con el mismo nombre
    query = select(Terminal).where(Terminal.name == terminal_data.name)
    result = await db.execute(query)
    existing_terminal = result.scalar_one_or_none()

    if existing_terminal:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe una terminal portuaria con el nombre '{terminal_data.name}'"
        )

    # 2. Si no existe, crear la nueva instancia
    new_terminal = Terminal(
        name=terminal_data.name,
        grain_type_supported=terminal_data.grain_type_supported
    )
    
    db.add(new_terminal)
    await db.commit()

    # Recarga el objeto incluyendo la relación capacities para evitar lazy loading
    result = await db.execute(
        select(Terminal)
        .options(selectinload(Terminal.capacities))
        .where(Terminal.id == new_terminal.id)
    )
    return result.scalar_one()


async def get_all_terminals(db: AsyncSession) -> list[Terminal]:
    """
    Retorna la lista de todas las terminales incluyendo sus capacidades asociadas.
    """
    query = select(Terminal).options(selectinload(Terminal.capacities))
    result = await db.execute(query)
    return list(result.scalars().unique().all())


async def create_terminal_capacity(
    db: AsyncSession, 
    terminal_id: int, 
    capacity_data: TerminalCapacityCreate
) -> TerminalCapacity:
    """
    Configura el límite máximo de camiones para una franja horaria específica de una terminal.
    """
    # 1. Verificar que la terminal realmente exista
    terminal_query = select(Terminal).where(Terminal.id == terminal_id)
    terminal_result = await db.execute(terminal_query)
    if not terminal_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"La terminal con ID {terminal_id} no existe."
        )

    # 2. Verificar si ya existe una regla de capacidad para esa misma fecha y hora (Evita violar el UniqueConstraint)
    capacity_query = select(TerminalCapacity).where(
        TerminalCapacity.terminal_id == terminal_id,
        TerminalCapacity.date == capacity_data.date,
        TerminalCapacity.slot_time == capacity_data.slot_time
    )
    capacity_result = await db.execute(capacity_query)
    if capacity_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe una capacidad configurada para la terminal {terminal_id} en la fecha y hora seleccionadas."
        )

    # 3. Guardar la nueva capacidad
    new_capacity = TerminalCapacity(
        terminal_id=terminal_id,
        date=capacity_data.date,
        slot_time=capacity_data.slot_time,
        max_trucks=capacity_data.max_trucks
    )
    
    db.add(new_capacity)
    await db.commit()
    await db.refresh(new_capacity)
    return new_capacity