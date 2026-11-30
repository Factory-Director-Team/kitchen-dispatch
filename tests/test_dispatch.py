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
            self.assertEqual(request.args[0], {
                "ticket_id": "K-14",
                "job_key": "K-14",
                "order_id": "O-7",
                "restaurant_id": "R03",
                "items": [{"title": "Пепперони"}],
            })

    def test_p2_reuses_key_when_another_worker_redelivers_the_message(self):
        first_send = Mock(side_effect=TimeoutError())
        with self.assertRaises(TimeoutError):
            deliver(self.ticket, P2Printer(first_send), attempts=1)

        reloaded = Ticket("K-14", "O-7", "R03", ("Пепперони",))
        second_send = Mock()
        self.assertTrue(deliver(reloaded, P2Printer(second_send)))
        self.assertEqual(
            first_send.call_args.args[0]["job_key"],
            second_send.call_args.args[0]["job_key"],
        )

    def test_separate_tickets_on_the_same_order_have_different_p2_keys(self):
        jobs = []
        printer = P2Printer(jobs.append)
        addition = Ticket("K-15", "O-7", "R03", ("Пепперони",))
        deliver(self.ticket, printer)
        deliver(addition, printer)
        self.assertEqual([job["job_key"] for job in jobs], ["K-14", "K-15"])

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
