from typing import Any, Callable
from uuid import uuid4

from .dispatch import Ticket


Send = Callable[[dict[str, Any]], None]


class P1Printer:
    def __init__(self, send: Send):
        self.send = send

    def submit(self, ticket: Ticket) -> None:
        self.send({
            "ticket_id": ticket.ticket_id,
            "order_id": ticket.order_id,
            "restaurant_id": ticket.restaurant_id,
            "lines": list(ticket.items),
        })


class P2Printer:
    def __init__(self, send: Send):
        self.send = send

    def submit(self, ticket: Ticket) -> None:
        self.send({
            "ticket_id": ticket.ticket_id,
            "job_key": uuid4().hex,
            "order_id": ticket.order_id,
            "restaurant_id": ticket.restaurant_id,
            "items": [{"title": item} for item in ticket.items],
        })
