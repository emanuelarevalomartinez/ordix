import uuid
from datetime import timezone

from fastapi import APIRouter, status

from app.core.exceptions import BadRequestError
from app.enums.order_status import OrderStatus
from app.grpc.clients import call_grpc, grpc_clients
from app.grpc.generated.order_service import order_service_pb2
from app.schemas.order_schemas.order import OrderCreate, OrderResponse

router = APIRouter(prefix="/orders", tags=["orders"])


def _to_order_response(message: order_service_pb2.OrderResponse) -> OrderResponse:
    try:
        order_id = uuid.UUID(message.id)
        order_status = OrderStatus(message.status)
        created_at = message.created_at.ToDatetime(tzinfo=timezone.utc)
        updated_at = message.updated_at.ToDatetime(tzinfo=timezone.utc)
    except (ValueError, AttributeError) as exc:
        raise BadRequestError("Invalid order response from order_service") from exc

    return OrderResponse(
        id=order_id,
        customer_id=message.customer_id,
        sku=message.sku,
        quantity=message.quantity,
        status=order_status,
        created_at=created_at,
        updated_at=updated_at,
    )


@router.post(
    "/",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_order(data: OrderCreate) -> OrderResponse:
    request = order_service_pb2.CreateOrderRequest(
        customer_id=data.customer_id,
        sku=data.sku,
        quantity=data.quantity,
    )
    reply = await call_grpc(grpc_clients.order_stub.CreateOrder, request)
    return _to_order_response(reply)


@router.get(
    "/generate-uuid",
    status_code=status.HTTP_200_OK,
)
async def generate_uuid() -> dict[str, str]:
    return {"uuid": str(uuid.uuid4())}


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    status_code=status.HTTP_200_OK,
)
async def get_order(order_id: uuid.UUID) -> OrderResponse:
    request = order_service_pb2.GetOrderRequest(order_id=str(order_id))
    reply = await call_grpc(grpc_clients.order_stub.GetOrder, request)
    return _to_order_response(reply)
