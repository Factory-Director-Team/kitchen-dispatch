import unittest
from functools import partial
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from kitchen.dispatch import Ticket, deliver
from kitchen.ledger import DeliveryLedger
from kitchen.printers import P1Printer, P2Printer


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.ticket = Ticket("K-14", "O-7", "R03", ("Пепперони",))
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "delivered.sqlite3"
        self.deliver = partial(deliver, ledger=DeliveryLedger(self.path))

    def test_sends_ticket_to_p1(self):
        send = Mock()
        self.assertTrue(self.deliver(self.ticket, P1Printer(send)))
        send.assert_called_once_with({
            "ticket_id": "K-14",
            "order_id": "O-7",
            "restaurant_id": "R03",
            "lines": ["Пепперони"],
        })

    def test_retries_timed_out_request_to_p2(self):
        send = Mock(side_effect=[TimeoutError(), None])
        self.assertTrue(self.deliver(self.ticket, P2Printer(send)))
        self.assertEqual(send.call_count, 2)
        for request in send.call_args_list:
            self.assertEqual(request.args[0], {
                "ticket_id": "K-14",
                "order_id": "O-7",
                "restaurant_id": "R03",
                "items": [{"title": "Пепперони"}],
            })

    def test_returns_last_timeout_to_queue_worker(self):
        send = Mock(side_effect=TimeoutError())
        with self.assertRaises(TimeoutError):
            self.deliver(self.ticket, P1Printer(send), attempts=3)
        self.assertEqual(send.call_count, 3)

    def test_permanent_error_is_returned_immediately(self):
        send = Mock(side_effect=ValueError("invalid media"))
        with self.assertRaisesRegex(ValueError, "invalid media"):
            self.deliver(self.ticket, P2Printer(send))
        self.assertEqual(send.call_count, 1)

    def test_redelivered_message_is_skipped_after_restart(self):
        send = Mock()
        printer = P1Printer(send)
        self.assertTrue(self.deliver(self.ticket, printer))
        self.assertFalse(deliver(self.ticket, printer, ledger=DeliveryLedger(self.path)))
        send.assert_called_once()

    def test_another_order_is_still_delivered(self):
        send = Mock()
        printer = P1Printer(send)
        other = Ticket("K-15", "O-8", "R03", ("Салат",))
        self.assertTrue(self.deliver(self.ticket, printer))
        self.assertTrue(self.deliver(other, printer))
        self.assertEqual(send.call_count, 2)

    def test_queue_can_resend_after_transient_failure(self):
        send = Mock(side_effect=[TimeoutError(), None])
        printer = P2Printer(send)
        with self.assertRaises(TimeoutError):
            self.deliver(self.ticket, printer, attempts=1)
        self.assertTrue(self.deliver(self.ticket, printer))
        self.assertEqual(send.call_count, 2)


if __name__ == "__main__":
    unittest.main()
