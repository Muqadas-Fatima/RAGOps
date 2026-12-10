import random
from locust import HttpUser, task, between

QUESTIONS = [
    "What does the insurance policy cover?",
    "What are the exclusions under the policy?",
    "How can a policyholder submit a claim?",
    "What documents are required for a claim?",
    "When does the insurance coverage become effective?",
    "What is the annual coverage limit?",
    "What expenses are the member responsible for?",
    "Does the policy cover cosmetic surgery?",
    "Are experimental procedures covered?",
    "What happens after the deductible is met?"
]

class RAGUser(HttpUser):
    wait_time = between(1, 2)

    @task
    def ask_question(self):
        with self.client.post(
            "/ask",
            json={
                "question": random.choice(QUESTIONS),
                "top_k": 5
            },
            name="/ask",
            catch_response=True
        ) as response:
            if response.status_code != 200:
                response.failure(f"HTTP {response.status_code}")
            else:
                try:
                    data = response.json()
                    if "answer" not in data:
                        response.failure("Answer missing")
                    else:
                        response.success()
                except ValueError:
                    response.failure("Invalid JSON")
