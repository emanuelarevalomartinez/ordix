from enum import StrEnum

class InventoryEventType(StrEnum):
    INVENTORY_DEDUCTED = "inventory.deducted"
    INVENTORY_FAILED = "inventory.failed"