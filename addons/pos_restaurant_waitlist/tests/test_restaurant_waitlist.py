from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase


class TestRestaurantWaitlist(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.floor = cls.env["restaurant.floor"].create({"name": "Main Floor"})
        cls.table = cls.env["restaurant.table"].create(
            {
                "floor_id": cls.floor.id,
                "table_number": 7,
                "seats": 4,
            }
        )

    def test_create_sets_sequence_and_floor(self):
        entry = self.env["restaurant.waitlist"].create(
            {
                "customer_name": "Family Demo",
                "party_size": 4,
                "table_id": self.table.id,
            }
        )

        self.assertNotEqual(entry.name, "New")
        self.assertEqual(entry.floor_id, self.floor)

    def test_seat_requires_table(self):
        entry = self.env["restaurant.waitlist"].create(
            {
                "customer_name": "Walk In",
                "party_size": 2,
            }
        )

        with self.assertRaises(UserError):
            entry.action_seat_party()

    def test_status_flow(self):
        entry = self.env["restaurant.waitlist"].create(
            {
                "customer_name": "Late Lunch",
                "party_size": 3,
                "table_id": self.table.id,
            }
        )

        entry.action_call_party()
        self.assertEqual(entry.status, "called")

        entry.action_seat_party()
        self.assertEqual(entry.status, "seated")
        self.assertTrue(entry.seated_at)

        entry.action_reset_waiting()
        self.assertEqual(entry.status, "waiting")
        self.assertFalse(entry.table_id)
        self.assertFalse(entry.seated_at)

    def test_create_from_pos_and_get_pos_waitlist(self):
        self.env["restaurant.waitlist"].create_from_pos(
            {
                "customer_name": "Demo POS",
                "phone": "555-0101",
                "party_size": 5,
                "quoted_wait_minutes": 20,
                "floor_id": self.floor.id,
            }
        )

        result = self.env["restaurant.waitlist"].get_pos_waitlist()

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["customer_name"], "Demo POS")
        self.assertEqual(result[0]["floor_id"], self.floor.id)

    def test_action_seat_party_from_pos(self):
        entry = self.env["restaurant.waitlist"].create(
            {
                "customer_name": "POS Seating",
                "party_size": 2,
            }
        )

        result = self.env["restaurant.waitlist"].action_seat_party_from_pos(
            entry.id, self.table.id
        )

        entry.invalidate_recordset()
        self.assertEqual(entry.status, "seated")
        self.assertEqual(entry.table_id, self.table)
        self.assertEqual(result["table_id"], self.table.id)
