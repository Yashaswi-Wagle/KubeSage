from locust import HttpUser, constant, task


class ShopUser(HttpUser):
    wait_time = constant(1)      # pause 1 second between requests

    def on_start(self):
        self.client.headers["Connection"] = "close"
        
    @task(3)                     # chosen 3 times as often
    def view_products(self):
        self.client.get("/products")

    @task(1)
    def do_work(self):
        self.client.get("/work?iterations=10000")