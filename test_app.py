import unittest

from app import adherence_score, coach_message


class AppLogicTests(unittest.TestCase):
    def test_adherence_score(self):
        logs = [{"status": "done"}, {"status": "partial"}, {"status": "missed"}]
        self.assertEqual(adherence_score(logs), 50.0)

    def test_coach_message_motivador(self):
        msg = coach_message("motivador", "Caminar", "done")
        self.assertIn("Caminar", msg)
        self.assertIn("¡Tú puedes!", msg)


if __name__ == "__main__":
    unittest.main()
