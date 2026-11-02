"""Statuses, ticket types and policy lists. Keep in sync with support_agent_policy.md."""
from enum import StrEnum


class OrderStatus(StrEnum):
    PLACED = "placed"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    RETURNED = "returned"


class ShippingMethod(StrEnum):
    STANDARD = "standard"
    EXPRESS = "express"


class TicketType(StrEnum):
    # normal types (TKT-1)
    REFUND = "refund"
    CANCELLATION = "cancellation"
    RETURN_EXCHANGE = "return_exchange"
    ITEM_PROBLEM = "item_problem"
    DELIVERY_PROBLEM = "delivery_problem"
    BILLING = "billing"
    ADDRESS_CHANGE_AFTER_SHIPMENT = "address_change_after_shipment"
    ADDRESS_CHANGE_INTERNATIONAL = "address_change_international"
    ADDRESS_CHANGE_OTHER = "address_change_other"
    OTHER = "other"
    # handoff types: always created, never deduplicated (TKT-5)
    SAFETY = "safety"
    DISTRESS = "distress"
    LEGAL = "legal"
    FRAUD_SECURITY = "fraud_security"
    CONDUCT = "conduct"
    HUMAN_REQUESTED = "human_requested"
    VERIFICATION_FAILED = "verification_failed"
    SUSPICIOUS_ADDRESS_CHANGE = "suspicious_address_change"
    SYSTEM_FAILURE = "system_failure"


HANDOFF_TYPES = (
    TicketType.SAFETY, TicketType.DISTRESS, TicketType.LEGAL, TicketType.FRAUD_SECURITY,
    TicketType.CONDUCT, TicketType.HUMAN_REQUESTED, TicketType.VERIFICATION_FAILED,
    TicketType.SUSPICIOUS_ADDRESS_CHANGE, TicketType.SYSTEM_FAILURE,
)


class TicketPriority(StrEnum):
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class TicketStatus(StrEnum):
    OPEN = "open"
    CLOSED = "closed"


SUPPORTED_COUNTRIES = ("United States", "Canada", "United Kingdom", "Ireland")  # ADDR-5
