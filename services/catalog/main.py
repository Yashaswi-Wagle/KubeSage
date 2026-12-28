from fastapi import FastAPI, HTTPException, Query
import time
from fastapi import Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

app = FastAPI(title = "KubeSage catalog")
REQUESTS = Counter("catalog_requests_total", "Total requests", ["path", "status"])
DURATION = Histogram("catalog_request_seconds", "Request duration", ["path"])


@app.middleware("http")
async def record_metrics(request: Request, call_next):
    start = time.perf_counter()
    status = 500                      # assume failure until we get a response
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        route = request.scope.get("route")
        path = route.path if route else "unmatched"
        if path not in ("/health", "/ready", "/metrics"):
            REQUESTS.labels(path=path, status=status).inc()
            DURATION.labels(path=path).observe(time.perf_counter() - start)


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/health")
def health():
    return {"status":"ok"}


@app.get("/ready")
def ready():
    return {"status":"ready"}

PRODUCTS = [
    {"id": 1, "name": "Keyboard", "price": 1200},
    {"id": 2, "name": "Mouse", "price": 600},
]

@app.get("/products")
def list_products():
    return PRODUCTS

@app.get("/products/{product_id}")
def get_product(product_id:int):
    for product in PRODUCTS:
        if product["id"]==product_id:
            return product
    raise HTTPException(status_code = 404, detail = "Product not found")

@app.get("/work")
def work(iterations: int = Query(10000, ge=1, le=1_000_000)):
    total = 0
    for i in range(iterations):
        total += i * i
    return {"iterations": iterations, "result": total}
