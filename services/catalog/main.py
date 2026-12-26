from fastapi import FastAPI, HTTPException, Query

app = FastAPI(title = "KubeSage catalog")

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
