import unittest

from fastapi.testclient import TestClient

from supportdesk_openenv.server import app


class SupportDeskSmokeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    def test_tasks_endpoint_lists_three_tasks(self) -> None:
        response = self.client.get("/tasks")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 3)

    def test_reset_step_grade_flow(self) -> None:
        reset_response = self.client.post("/reset", json={"task_id": "billing_duplicate_charge"})
        self.assertEqual(reset_response.status_code, 200)
        episode_id = reset_response.json()["episode_id"]

        step_response = self.client.post(
            "/step",
            json={
                "episode_id": episode_id,
                "action": {"action_type": "open_ticket", "ticket_id": "T-1001"},
            },
        )
        self.assertEqual(step_response.status_code, 200)
        self.assertEqual(step_response.json()["reward"], 0.04)

        grade_response = self.client.post("/grader", json={"episode_id": episode_id})
        self.assertEqual(grade_response.status_code, 200)
        self.assertAlmostEqual(grade_response.json()["score"], 0.05)


if __name__ == "__main__":
    unittest.main()
