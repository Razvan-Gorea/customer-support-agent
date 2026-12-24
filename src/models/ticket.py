from pydantic import NaiveDatetime
from sqlalchemy import CheckConstraint, Index, text
from sqlmodel import Field, SQLModel

from src.enums import HANDOFF_TYPES, TicketPriority, TicketStatus, TicketType
from src.models.order import _in, utcnow


class Ticket(SQLModel, table=True):
    __tablename__ = "tickets"
    __table_args__ = (
        CheckConstraint(_in("type", TicketType), name="ck_ticket_type"),
        CheckConstraint(_in("priority", TicketPriority), name="ck_ticket_priority"),
        CheckConstraint(_in("status", TicketStatus), name="ck_ticket_status"),
        # TKT-5: one open ticket per (order, type); handoff types are exempt
        Index(
            "uq_open_ticket_per_order_type", "order_id", "type", unique=True,
            postgresql_where=text(f"status = 'open' AND NOT ({_in('type', HANDOFF_TYPES)})"),
        ),
    )
    id: int | None = Field(default=None, primary_key=True)
    order_id: int | None = Field(default=None, foreign_key="orders.id")  # null when unverified
    type: str
    priority: str = TicketPriority.NORMAL
    status: str = TicketStatus.OPEN
    summary: str
    requested_outcome: str | None = None
    created_at: NaiveDatetime = Field(default_factory=utcnow)
