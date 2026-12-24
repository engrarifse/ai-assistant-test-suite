"""Load test. How does the service behave when several customers ask at the same time?

    python -m locust -f tools/locustfile.py --headless -u 3 -r 1 -t 1m --host http://127.0.0.1:8000
"""
import random

from locust import HttpUser, between, task

from evaluation.runner import load_cases

QUESTIONS = [c["question"] for c in load_cases()["customers"]]


class Customer(HttpUser):
    wait_time = between(1, 5)

    @task
    def ask(self):
        with self.client.post("/ask", json={"question": random.choice(QUESTIONS)}, catch_response=True) as reply:
            if reply.status_code != 200:
                reply.failure(f"status {reply.status_code}")
            elif not reply.json()["answer"]:
                reply.failure("empty answer")
