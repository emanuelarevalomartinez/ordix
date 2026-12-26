import enum

class InventoryEventType(str, enum.Enum):
    INVENTORY_DEDUCTED = "inventory.deducted"
    INVENTORY_FAILED = "inventory.failed"
    INVENTORY_STATUS = "inventory.status"