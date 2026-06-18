
from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from src.database.postgres import get_db
from src.modules.terminals.schemas import (
    TerminalCreate, 
    TerminalResponse, 
    TerminalCapacityCreate, 
    TerminalCapacityResponse
)
from src.modules.terminals import service

router = APIRouter(prefix="/terminals", tags=["Terminales Portuarias"])


@router.post(
    "", 
    response_model=TerminalResponse, 
    status_code=status.HTTP_201_CREATED,
    summary="Crear una nueva terminal"
)
async def create_terminal(
    terminal_in: TerminalCreate, 
    db: AsyncSession = Depends(get_db)
):
    """
    Crea una nueva terminal portuaria en el sistema para recibir tipos de grano específicos (SOJA, MAIZ, TRIGO).
    """
    return await service.create_terminal(db=db, terminal_data=terminal_in)


@router.get(
    "", 
    response_model=list[TerminalResponse], 
    summary="Listar todas las terminales"
)
async def list_terminals(db: AsyncSession = Depends(get_db)):
    """
    Obtiene un listado de todas las terminales operativas junto con sus configuraciones de cupos.
    """
    return await service.get_all_terminals(db=db)


@router.post(
    "/{terminal_id}/capacities", 
    response_model=TerminalCapacityResponse, 
    status_code=status.HTTP_201_CREATED,
    summary="Configurar capacidad horaria para una terminal"
)
async def create_capacity(
    terminal_id: int, 
    capacity_in: TerminalCapacityCreate, 
    db: AsyncSession = Depends(get_db)
):
    """
    Establece el número máximo de camiones que pueden reservar turno en una franja horaria y fecha determinada.
    """
    return await service.create_terminal_capacity(
        db=db, 
        terminal_id=terminal_id, 
        capacity_data=capacity_in
    )