from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession
from src.database.postgres import get_db
from src.modules.slots.schemas import (
    SlotReserveRequest, 
    SlotConfirmRequest, 
    SlotReservationResponse,
    SlotReservationMinimalResponse
)
from src.modules.slots import service
from src.modules.slots.schemas import TruckWeightRequest

router = APIRouter(prefix="/slots", tags=["Cupos y Concurrencia (Slots)"])


@router.post(
    "/reserve", 
    response_model=SlotReservationMinimalResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Fase 1: Reservar y bloquear un cupo de forma atómica"
)
async def reserve_slot(
    request_in: SlotReserveRequest, 
    db: AsyncSession = Depends(get_db)
):
    """
    Intenta descontar un cupo de forma atómica en memoria (Redis). 
    Si hay disponibilidad, crea la reserva en estado **PENDING_DATA** y le otorga 
    al usuario una ventana de 5 minutos para cargar los datos del camión.
    """
    return await service.reserve_slot_atomic(db=db, request=request_in)


@router.post(
    "/{reservation_id}/confirm", 
    response_model=SlotReservationResponse, 
    summary="Fase 2: Confirmar la reserva con los datos del camión"
)
async def confirm_slot(
    reservation_id: int,
    user_id: str,  # En un entorno real, este dato vendría del Token JWT de autenticación
    confirm_in: SlotConfirmRequest, 
    db: AsyncSession = Depends(get_db)
):
    """
    Recibe la documentación legal (Carta de Porte) y los datos vehiculares del camión.
    Valida que los 5 minutos no hayan expirado, genera el token único del código QR 
    y pasa el estado del cupo a **CONFIRMED**.
    """
    return await service.confirm_slot_reservation(
        db=db, 
        reservation_id=reservation_id, 
        user_id=user_id, 
        confirm_data=confirm_in
    )

@router.post(
    "/check-in", 
    response_model=SlotReservationResponse, 
    summary="Operativo Puerto: Escanear QR en la entrada del puerto"
)
async def check_in_truck(qr_token: str, db: AsyncSession = Depends(get_db)):
    """
    Simula la lectura del QR del chofer al llegar a la barrera de acceso.
    """
    return await service.check_in_truck_by_qr(db=db, qr_token=qr_token)


@router.post(
    "/{reservation_id}/weights", 
    response_model=SlotReservationResponse, 
    summary="Operativo Puerto: Registrar pesajes de balanza (Entrada y Salida)"
)
async def register_weights(
    reservation_id: int, 
    weights_in: TruckWeightRequest, 
    db: AsyncSession = Depends(get_db)
):
    """
    Registra el peso bruto de entrada y la tara de salida del camión para cerrar el ciclo del viaje.
    """
    return await service.register_truck_weights(
        db=db, 
        reservation_id=reservation_id, 
        weight_in=weights_in.weight_in, 
        weight_out=weights_in.weight_out
    )

@router.get(
    "/admin/list", 
    response_model=list[SlotReservationResponse], # O SlotReservationMinimalResponse según prefieras
    summary="Herramienta Visual: Listar todas las reservas y ver sus Tokens QR"
)
async def list_reservations(db: AsyncSession = Depends(get_db)):
    """
    Endpoint administrativo para ver el estado de todos los cupos, 
    copiar los tokens QR y debuggear el flujo de check-in.
    """
    return await service.get_all_reservations(db=db)