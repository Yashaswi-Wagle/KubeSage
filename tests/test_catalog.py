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