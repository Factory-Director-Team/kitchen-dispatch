import argparse
import json
import sys
from urllib.error import URLError
from urllib.request import Request, urlopen

from .dispatch import Ticket, deliver
from .ledger import DeliveryLedger
from .printers import P1Printer, P2Printer


def send_job(url, job):
    request = Request(
        url,
        data=json.dumps(job, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=3) as response:
            response.read()
    except URLError as error:
        if isinstance(error.reason, TimeoutError):
            raise error.reason from error
        raise


def main():
    parser = argparse.ArgumentParser(description="Send a kitchen queue message from stdin")
    parser.add_argument("--model", choices=("P1", "P2"), required=True)
    parser.add_argument("--url", required=True, help="print queue endpoint")
    parser.add_argument("--ledger", default="kitchen-deliveries.sqlite3", help="delivery database")
    args = parser.parse_args()
    message = json.load(sys.stdin)
    ticket = Ticket(
        ticket_id=message["ticket_id"],
        order_id=message["order_id"],
        restaurant_id=message["restaurant_id"],
        items=tuple(message["items"]),
    )
    adapter = {"P1": P1Printer, "P2": P2Printer}[args.model]
    printer = adapter(lambda job: send_job(args.url, job))
    deliver(ticket, printer, ledger=DeliveryLedger(args.ledger))


if __name__ == "__main__":
    main()
