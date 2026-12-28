from fastapi.testclient import TestClient
from services.catalog.main import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status":"ok"}

def test_ready():
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json() == {"status":"ready"}

def test_get_products():
    response = client.get("/products/1")
    assert response.status_code == 200
    assert response.json()["name"] == "Keyboard"

def test_missing_products():
    response = client.get("/products/99")
    assert response.status_code == 404
    
def test_work():
    response = client.get("/work?iterations=4")
    assert response.status_code == 200
    assert response.json()["result"] == 14


def test_work_rejects_zero():
    response = client.get("/work?iterations=0")
    assert response.status_code == 422

def test_metrics_counts_requests():
    client.get("/products")
    text = client.get("/metrics").text
    assert 'catalog_requests_total{path="/products",status="200"}' in text