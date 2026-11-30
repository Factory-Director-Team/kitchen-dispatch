import unittest
from unittest.mock import Mock

from kitchen.dispatch import Ticket, deliver
from kitchen.printers import P1Printer, P2Printer


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.ticket = Ticket("K-14", "O-7", "R03", ("Пепперони",))

    def test_sends_ticket_to_p1(self):
        send = Mock()
        self.assertTrue(deliver(self.ticket, P1Printer(send)))
        send.assert_called_once_with({
            "ticket_id": "K-14",
            "order_id": "O-7",
            "restaurant_id": "R03",
            "lines": ["Пепперони"],
        })

    def test_retries_timed_out_request_to_p2(self):
        send = Mock(side_effect=[TimeoutError(), None])
        self.assertTrue(deliver(self.ticket, P2Printer(send)))
        self.assertEqual(send.call_count, 2)
        for request in send.call_args_list:
            job = request.args[0].copy()
            self.assertTrue(job.pop("job_key"))
            self.assertEqual(job, {
                "ticket_id": "K-14",
                "order_id": "O-7",
                "restaurant_id": "R03",
                "items": [{"title": "Пепперони"}],
            })

    def test_returns_last_timeout_to_queue_worker(self):
        send = Mock(side_effect=TimeoutError())
        with self.assertRaises(TimeoutError):
            deliver(self.ticket, P1Printer(send), attempts=3)
        self.assertEqual(send.call_count, 3)

    def test_permanent_error_is_returned_immediately(self):
        send = Mock(side_effect=ValueError("invalid media"))
        with self.assertRaisesRegex(ValueError, "invalid media"):
            deliver(self.ticket, P2Printer(send))
        self.assertEqual(send.call_count, 1)


if __name__ == "__main__":
    unittest.main()
