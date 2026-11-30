from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Ticket:
    """One kitchen slip. The queue keeps its unique ticket_id across redeliveries."""

    ticket_id: str
    order_id: str
    restaurant_id: str
    items: tuple[str, ...]


class Printer(Protocol):
    def submit(self, ticket: Ticket) -> None:
        ...


def deliver(ticket: Ticket, printer: Printer, *, attempts: int = 2) -> bool:
    """Deliver one queue message. Raise on failure so the worker can requeue it."""
    if attempts < 1:
        raise ValueError("attempts must be positive")

    for attempt in range(1, attempts + 1):
        try:
            printer.submit(ticket)
        except TimeoutError:
            if attempt == attempts:
                raise
        else:
            return True
