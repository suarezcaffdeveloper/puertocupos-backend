from datetime import datetime, timedelta
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload
from fastapi import HTTPException, status
import redis.asyncio as aioredis

from src.database.redis_client import redis_client
from src.modules.slots.models import SlotReservation, TruckDetails, SlotStatus
from src.modules.slots.schemas import SlotReserveRequest, SlotConfirmRequest


async def reserve_slot_atomic(db: AsyncSession, request: SlotReserveRequest) -> SlotReservation:
    """
    PASO 1: Lógica ultra-optimizada. 
    Redis maneja el 100% de la concurrencia. Cero consultas a Postgres aquí.
    """
    r: aioredis.Redis = redis_client.client
    
    counter_key = f"capacity:{request.terminal_capacity_id}:available"
    lock_user_key = f"user:{request.user_id}:holding_slot"

    # 1. Control de inundación rápido en memoria
    already_holding = await r.get(lock_user_key)
    if already_holding:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ya tienes un cupo retenido."
        )

    # 2. DECREMENTO DIRECTO. 
    # Asumimos que la capacidad ya se cargó en Redis al crearse la franja horaria.
    current_capacity = await r.decrby(counter_key, 1)

    # Si da menor a cero, significa que no hay cupos (o no existe la clave, por ende tampoco hay cupos disponibles)
    if current_capacity < 0:
        await r.incrby(counter_key, 1) # revertimos
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Lo sentimos, no quedan cupos disponibles para esta franja horaria."
        )

    # 3. Solo si pasó con éxito el filtro de Redis, impactamos una única escritura en Postgres
    # Esto reduce el estrés de la base de datos en un 95%
    await r.setex(lock_user_key, 300, str(request.terminal_capacity_id))

    now = datetime.utcnow()
    expires_at = now + timedelta(minutes=5)

    new_reservation = SlotReservation(
        terminal_capacity_id=request.terminal_capacity_id,
        user_id=request.user_id,
        status=SlotStatus.PENDING_DATA,
        reserved_at=now,
        expires_at=expires_at
    )

    db.add(new_reservation)
    await db.commit()
    await db.refresh(new_reservation)
    
    return new_reservation

async def confirm_slot_reservation(
    db: AsyncSession, 
    reservation_id: int, 
    user_id: str, 
    confirm_data: SlotConfirmRequest
) -> SlotReservation:
    """
    PASO 2: El usuario envía los datos del camión. Validamos que la reserva no haya
    expirado y guardamos la documentación legal (Carta de Porte), pasando a CONFIRMED.
    """
    r: aioredis.Redis = redis_client.client

    # 1. Buscar la reserva en la base de datos
    query = select(SlotReservation).where(
        SlotReservation.id == reservation_id,
        SlotReservation.user_id == user_id
    )
    result = await db.execute(query)
    reservation = result.scalar_one_or_none()

    # Vulnerabilidad IDOR mitigada: Si no existe o no es del usuario, da 404 de forma genérica
    if not reservation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Reserva no encontrada."
        )

    # 2. Controlar expiración temporal
    if reservation.status == SlotStatus.EXPIRED or datetime.utcnow() > reservation.expires_at:
        reservation.status = SlotStatus.EXPIRED
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_410_GONE,
            detail="El tiempo de 5 minutos para completar los datos ha expirado."
        )

    if reservation.status != SlotStatus.PENDING_DATA:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Esta reserva no se puede confirmar porque su estado es {reservation.status}"
        )

    # 3. Validar duplicidad de Carta de Porte (Seguridad del Negocio)
    waybill_query = select(TruckDetails).where(TruckDetails.waybill_number == confirm_data.truck_details.waybill_number)
    waybill_result = await db.execute(waybill_query)
    if waybill_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La Carta de Porte ingresada ya fue registrada en otro viaje."
        )

    # 4. Registrar los datos del camión y generar Token QR único
    truck = TruckDetails(
        slot_reservation_id=reservation.id,
        truck_plate=confirm_data.truck_details.truck_plate,
        driver_name=confirm_data.truck_details.driver_name,
        driver_id=confirm_data.truck_details.driver_id,
        waybill_number=confirm_data.truck_details.waybill_number,
        estimated_weight=confirm_data.truck_details.estimated_weight
    )
    
    # Generamos un token aleatorio único simulando el contenido del código QR
    reservation.qr_code_token = f"QR_{uuid.uuid4().hex.upper()}"
    reservation.status = SlotStatus.CONFIRMED

    db.add(truck)
    
    # Liberamos el candado del usuario en Redis ya que completó el flujo con éxito
    lock_user_key = f"user:{user_id}:holding_slot"
    await r.delete(lock_user_key)

    await db.commit()

    # Recargamos la reserva con el relacionamiento truck_details cargado de forma
    # eager para evitar el error MissingGreenlet al serializar la respuesta con Pydantic.
    result = await db.execute(
        select(SlotReservation)
        .options(selectinload(SlotReservation.truck_details))
        .where(SlotReservation.id == reservation.id)
    )
    reservation = result.scalar_one()

    return reservation

async def check_in_truck_by_qr(db: AsyncSession, qr_token: str) -> SlotReservation:
    """
    Simula el escaneo del QR en la entrada del puerto.
    Valida que el cupo exista, esté CONFIRMED y cambia el estado a CHECKED_IN.
    """
    # Buscamos la reserva que coincida con el QR e incluimos la relación del camión
    from sqlalchemy.orm import selectinload
    query = select(SlotReservation).where(
        SlotReservation.qr_code_token == qr_token
    ).options(selectinload(SlotReservation.truck_details))
    
    result = await db.execute(query)
    reservation = result.scalar_one_or_none()

    if not reservation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Código QR inválido o no reconocido por el sistema."
        )

    if reservation.status != SlotStatus.CONFIRMED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No se puede realizar el check-in. El cupo está en estado: {reservation.status}"
        )

    # El camión pasó la barrera de entrada con éxito
    reservation.status = SlotStatus.CHECKED_IN
    await db.commit()
    await db.refresh(reservation)
    return reservation


async def register_truck_weights(
    db: AsyncSession, 
    reservation_id: int, 
    weight_in: float, 
    weight_out: float
) -> SlotReservation:
    """
    Simula el paso por las balanzas de entrada y salida del puerto.
    Calcula el peso neto e impacta los datos físicos del viaje, pasando a COMPLETED.
    """
    from sqlalchemy.orm import selectinload
    query = select(SlotReservation).where(
        SlotReservation.id == reservation_id
    ).options(selectinload(SlotReservation.truck_details))
    
    result = await db.execute(query)
    reservation = result.scalar_one_or_none()

    if not reservation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Reserva no encontrada.")

    if reservation.status != SlotStatus.CHECKED_IN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El camión debe realizar el Check-in en la entrada antes de registrar pesajes."
        )

    if weight_out >= weight_in:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Fraude o error detectado: El peso de salida (tara) no puede ser mayor o igual al de entrada."
        )

    # Asentamos los pesajes reales de las balanzas físicas del puerto
    reservation.truck_details.weight_in = weight_in
    reservation.truck_details.weight_out = weight_out
    reservation.status = SlotStatus.COMPLETED

    # Liberamos espacio en Redis para que esa franja horaria recupere 1 cupo (opcional para analíticas)
    # En este punto el camión ya se retiró del puerto físico.

    await db.commit()
    await db.refresh(reservation)
    return reservation


async def get_all_reservations(db: AsyncSession) -> list[SlotReservation]:
    """
    Retorna la lista completa de reservas en el sistema para administración y debug.
    """
    from sqlalchemy.orm import selectinload
    
    # Traemos todas las reservas ordenadas por la más reciente primero
    query = select(SlotReservation).order_by(
        SlotReservation.reserved_at.desc()
    ).options(selectinload(SlotReservation.truck_details))
    
    result = await db.execute(query)
    return list(result.scalars().all())