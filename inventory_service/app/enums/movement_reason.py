from enum import StrEnum

class MovementReason(StrEnum):
    ORDER_DEDUCTION = "ORDER_DEDUCTION"
    ORDER_FAILED = "ORDER_FAILED"
    RESTOCK = "RESTOCK"