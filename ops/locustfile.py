import os
import random

from locust import HttpUser, between, task


class Reader(HttpUser):
    wait_time = between(0.5, 2)

    @task
    def search(self):
        self.client.get(
            "/search",
            params={"q": random.choice(["traffic", "attention", "recommendation"])},
            headers={"Authorization": "Bearer " + os.environ["READER_KEY"]},
            name="search",
        )
