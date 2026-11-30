from dataclasses import dataclass
from typing import Protocol

from .ledger import DeliveryLedger


@dataclass(frozen=True)
class Ticket:
    ticket_id: str
    order_id: str
    restaurant_id: str
    items: tuple[str, ...]


class Printer(Protocol):
    def submit(self, ticket: Ticket) -> None:
        ...


def deliver(ticket: Ticket, printer: Printer, *, ledger: DeliveryLedger, attempts: int = 2) -> bool:
    """Return True for a delivery or False for an already completed order."""
    if attempts < 1:
        raise ValueError("attempts must be positive")
    if ledger.has_order(ticket.order_id):
        return False

    for attempt in range(1, attempts + 1):
        try:
            printer.submit(ticket)
        except TimeoutError:
            if attempt == attempts:
                raise
        else:
            ledger.record_order(ticket.order_id)
            return True
