import logging
import uuid

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import NotFoundError
from app.enums.movement_reason import MovementReason
from app.models.inventory_item import InventoryItem
from app.models.inventory_movement import InventoryMovement
from app.models.processed_event import ProcessedEvent
from app.schemas.inventory import InventoryItemCreate

logger = logging.getLogger(__name__)


async def create_inventory(
    db: AsyncSession,
    data: InventoryItemCreate,
) -> InventoryItem:

    existing = await db.scalar(
        select(InventoryItem).where(InventoryItem.sku == data.sku)
    )
    if existing is not None:
        raise ValueError(f"Inventory item with sku={data.sku!r} already exists")

    item = InventoryItem(
        sku=data.sku,
        available_quantity=data.available_quantity,
    )

    db.add(item)
    await db.commit()
    await db.refresh(item)

    logger.info(
        "Inventory item created sku=%s available=%s",
        item.sku,
        item.available_quantity,
    )

    return item


async def get_inventory_by_sku(db: AsyncSession, sku: str) -> InventoryItem:
    item = await db.scalar(
        select(InventoryItem).where(InventoryItem.sku == sku)
    )
    if item is None:
        raise NotFoundError(f"Inventory item with sku={sku!r} not found")
    return item


async def deduct_stock(
    db: AsyncSession,
    *,
    event_id: uuid.UUID,
    event_type: str,
    order_id: uuid.UUID,
    sku: str,
    quantity: int,
) -> tuple[bool, int]:
    """
    Intenta descontar stock de forma atómica.

    Returns:
        (deducted, remaining_or_available)
        - deducted=True  -> remaining_or_available es el stock restante
        - deducted=False -> remaining_or_available es el stock disponible actual
    """

    # 1. Idempotencia
    already = await db.scalar(
        select(ProcessedEvent.event_id).where(
            ProcessedEvent.event_id == event_id
        )
    )
    if already is not None:
        current = await db.scalar(
            select(InventoryItem.available_quantity).where(
                InventoryItem.sku == sku
            )
        )
        logger.info(
            "Event already processed event_id=%s sku=%s", event_id, sku
        )
        return (False, current or 0)

    # 2. UPDATE condicional atómico
    stmt = (
        update(InventoryItem)
        .where(InventoryItem.sku == sku)
        .where(InventoryItem.available_quantity >= quantity)
        .values(available_quantity=InventoryItem.available_quantity - quantity)
        .returning(InventoryItem.available_quantity)
    )
    remaining = await db.scalar(stmt)

    if remaining is None:
        # Stock insuficiente o SKU inexistente
        item_exists = await db.scalar(
            select(InventoryItem.id).where(InventoryItem.sku == sku)
        )
        available = 0
        if item_exists is not None:
            available = await db.scalar(
                select(InventoryItem.available_quantity).where(
                    InventoryItem.sku == sku
                )
            ) or 0
            db.add(
                InventoryMovement(
                    sku=sku,
                    order_id=order_id,
                    delta=0,
                    reason=MovementReason.ORDER_FAILED,
                )
            )

        db.add(
            ProcessedEvent(
                event_id=event_id,
                event_type=event_type,
            )
        )
        await db.commit()

        logger.info(
            "Inventory deduction failed order_id=%s sku=%s available=%s",
            order_id,
            sku,
            available,
        )
        return (False, available)

    # 3. Éxito: movimiento + processed_event en la misma transacción
    db.add(
        InventoryMovement(
            sku=sku,
            order_id=order_id,
            delta=-quantity,
            reason=MovementReason.ORDER_DEDUCTION,
        )
    )
    db.add(
        ProcessedEvent(
            event_id=event_id,
            event_type=event_type,
        )
    )
    await db.commit()

    logger.info(
        "Inventory deducted order_id=%s sku=%s qty=%s remaining=%s",
        order_id,
        sku,
        quantity,
        remaining,
    )

    return (True, remaining)