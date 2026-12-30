import logging

import grpc

from app.core.config import settings
from app.core.exceptions import GrpcGatewayError
from app.grpc.generated.audit_service import audit_service_pb2_grpc
from app.grpc.generated.inventory_service import inventory_service_pb2_grpc
from app.grpc.generated.order_service import order_service_pb2_grpc

logger = logging.getLogger(__name__)

_GRPC_STATUS_TO_HTTP: dict[grpc.StatusCode, tuple[int, str]] = {
    grpc.StatusCode.INVALID_ARGUMENT: (400, "bad_request"),
    grpc.StatusCode.NOT_FOUND: (404, "not_found"),
    grpc.StatusCode.ALREADY_EXISTS: (409, "conflict"),
    grpc.StatusCode.ABORTED: (409, "conflict"),
    grpc.StatusCode.FAILED_PRECONDITION: (409, "conflict"),
    grpc.StatusCode.UNAUTHENTICATED: (401, "unauthenticated"),
    grpc.StatusCode.PERMISSION_DENIED: (403, "forbidden"),
    grpc.StatusCode.DEADLINE_EXCEEDED: (504, "gateway_timeout"),
    grpc.StatusCode.UNAVAILABLE: (503, "service_unavailable"),
    grpc.StatusCode.INTERNAL: (500, "internal_error"),
    grpc.StatusCode.UNKNOWN: (500, "internal_error"),
}


def _map_grpc_error(exc: grpc.aio.AioRpcError) -> GrpcGatewayError:
    status = exc.code()
    status_code, code = _GRPC_STATUS_TO_HTTP.get(
        status, (500, "internal_error")
    )
    message = exc.details() or status.name.replace("_", " ").lower()
    logger.warning(
        "gRPC call failed status=%s details=%s", status.name, message
    )
    return GrpcGatewayError(message, status_code=status_code, code=code)


async def call_grpc(rpc, request, *, timeout: float = 10.0):
    try:
        return await rpc(request, timeout=timeout)
    except grpc.aio.AioRpcError as exc:
        raise _map_grpc_error(exc) from exc


class GrpcClients:

    def __init__(self) -> None:
        self._channels: list[grpc.aio.Channel] = []
        self.order_stub: order_service_pb2_grpc.OrderServiceStub | None = None
        self.inventory_stub: inventory_service_pb2_grpc.InventoryServiceStub | None = None
        self.audit_stub: audit_service_pb2_grpc.AuditServiceStub | None = None

    async def start(self) -> None:
        if self.order_stub is not None:
            return

        order_channel = grpc.aio.insecure_channel(
            f"{settings.order_service_grpc_host}:{settings.order_service_grpc_port}"
        )
        inventory_channel = grpc.aio.insecure_channel(
            f"{settings.inventory_service_grpc_host}:{settings.inventory_service_grpc_port}"
        )
        audit_channel = grpc.aio.insecure_channel(
            f"{settings.audit_service_grpc_host}:{settings.audit_service_grpc_port}"
        )

        self.order_stub = order_service_pb2_grpc.OrderServiceStub(order_channel)
        self.inventory_stub = inventory_service_pb2_grpc.InventoryServiceStub(
            inventory_channel
        )
        self.audit_stub = audit_service_pb2_grpc.AuditServiceStub(audit_channel)
        self._channels = [order_channel, inventory_channel, audit_channel]

        logger.info(
            "Gateway gRPC channels created (order=%s:%s inventory=%s:%s audit=%s:%s)",
            settings.order_service_grpc_host,
            settings.order_service_grpc_port,
            settings.inventory_service_grpc_host,
            settings.inventory_service_grpc_port,
            settings.audit_service_grpc_host,
            settings.audit_service_grpc_port,
        )

    async def stop(self) -> None:
        channels = self._channels
        self._channels = []
        self.order_stub = None
        self.inventory_stub = None
        self.audit_stub = None
        for channel in channels:
            await channel.close()


grpc_clients = GrpcClients()
