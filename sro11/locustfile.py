"""Read-only catalogue workload for the local reverse proxy."""

from locust import HttpUser, between, task


class ProxyUser(HttpUser):
    wait_time = between(0.02, 0.05)

    @task(3)
    def get_items_through_proxy(self):
        with self.client.get("/proxy/api/items", name="proxy catalogue", catch_response=True) as response:
            try:
                valid = response.status_code == 200 and len(response.json()) == 3
            except (ValueError, TypeError):
                valid = False
            if valid:
                response.success()
            else:
                response.failure("Proxy returned an invalid catalogue response")

    @task
    def inspect_headers_through_proxy(self):
        with self.client.get("/proxy/api/inspect", name="proxy header inspection", catch_response=True) as response:
            try:
                valid = response.status_code == 200 and "x_forwarded_for" in response.json()
            except (ValueError, TypeError):
                valid = False
            if valid:
                response.success()
            else:
                response.failure("Proxy returned an invalid inspection response")
