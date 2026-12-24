from datetime import UTC, datetime

from pydantic import NaiveDatetime
from sqlalchemy import CheckConstraint
from sqlmodel import Field, SQLModel

from src.enums import SUPPORTED_COUNTRIES, OrderStatus, ShippingMethod


def utcnow() -> datetime:
    # all datetimes are naive UTC; columns are TIMESTAMP WITHOUT TIME ZONE
    return datetime.now(UTC).replace(tzinfo=None)


def _in(col: str, values) -> str:
    return f"{col} IN ({', '.join(repr(str(v)) for v in values)})"


class Order(SQLModel, table=True):
    __tablename__ = "orders"
    __table_args__ = (
        CheckConstraint(_in("status", OrderStatus), name="ck_order_status"),
        CheckConstraint(_in("shipping_method", ShippingMethod), name="ck_order_shipping_method"),
        CheckConstraint(_in("delivery_country", SUPPORTED_COUNTRIES), name="ck_order_country"),
        CheckConstraint("total_cents >= 0", name="ck_order_total"),
        CheckConstraint(
            "(status IN ('delivered', 'returned')) = (delivered_at IS NOT NULL)",
            name="ck_order_delivered_at",
        ),
    )
    id: int | None = Field(default=None, primary_key=True)  # the order number
    customer_id: int = Field(foreign_key="customers.id")
    status: str
    shipping_method: str
    total_cents: int
    items_json: str  # JSON list of {sku, name, qty, price_cents, final_sale}
    ordered_at: NaiveDatetime = Field(default_factory=utcnow)
    shipped_at: NaiveDatetime | None = None
    delivered_at: NaiveDatetime | None = None
    carrier: str | None = None
    tracking_number: str | None = None
    tracking_updated_at: NaiveDatetime | None = None
    delivery_name: str  # recipient, may differ from the customer (ADDR-3)
    delivery_street: str
    delivery_city: str
    delivery_postal_code: str
    delivery_country: str
    # null until the agent changes the address (ADDR-8); JSON {at, conversation_id, old_address} (TOOL-3)
    address_change_log: str | None = None
    # ID-11: 5 failed verifications lock the order for 24h
    failed_verifications: int = 0
    verification_locked_until: NaiveDatetime | None = None
