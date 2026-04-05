import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.database import Base, get_db
from app import models, schemas

# Setup Test Database
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_finance.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield

def test_register_and_login():
    # Register Admin
    response = client.post("/auth/register", json={
        "username": "testadmin",
        "password": "testpassword",
        "role": "admin"
    })
    assert response.status_code == 200
    assert response.json()["username"] == "testadmin"

    # Login
    response = client.post("/auth/login", data={
        "username": "testadmin",
        "password": "testpassword"
    })
    assert response.status_code == 200
    assert "access_token" in response.json()

def get_admin_token():
    client.post("/auth/register", json={
        "username": "admin",
        "password": "password",
        "role": "admin"
    })
    response = client.post("/auth/login", data={"username": "admin", "password": "password"})
    return response.json()["access_token"]

def get_viewer_token():
    client.post("/auth/register", json={
        "username": "viewer",
        "password": "password",
        "role": "viewer"
    })
    response = client.post("/auth/login", data={"username": "viewer", "password": "password"})
    return response.json()["access_token"]

def test_transaction_crud():
    token = get_admin_token()
    headers = {"Authorization": f"Bearer {token}"}

    # Create
    response = client.post("/transactions/", 
        headers=headers,
        json={"amount": 1000.0, "type": "income", "category": "Salary", "description": "Test Salary"}
    )
    assert response.status_code == 200
    tx_id = response.json()["id"]

    # Read All
    response = client.get("/transactions/", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) > 0

    # Update
    response = client.put(f"/transactions/{tx_id}", 
        headers=headers,
        json={"amount": 1200.0}
    )
    assert response.status_code == 200
    assert response.json()["amount"] == 1200.0

    # Delete
    response = client.delete(f"/transactions/{tx_id}", headers=headers)
    assert response.status_code == 200

def test_rbac_restrictions():
    admin_token = get_admin_token()
    viewer_token = get_viewer_token()

    # Viewer tries to create (should fail)
    response = client.post("/transactions/", 
        headers={"Authorization": f"Bearer {viewer_token}"},
        json={"amount": 100.0, "type": "expense", "category": "Food"}
    )
    assert response.status_code == 403

    # Viewers can now see their own personal analytics summary
    response = client.get("/analytics/summary", headers={"Authorization": f"Bearer {viewer_token}"})
    assert response.status_code == 200

def test_analytics_summary():
    token = get_admin_token()
    headers = {"Authorization": f"Bearer {token}"}

    # Add data
    client.post("/transactions/", headers=headers, json={"amount": 5000, "type": "income", "category": "Salary"})
    client.post("/transactions/", headers=headers, json={"amount": 1500, "type": "expense", "category": "Rent"})

    response = client.get("/analytics/summary", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total_income"] == 5000
    assert data["total_expenses"] == 1500
    assert data["current_balance"] == 3500

def test_csv_export():
    token = get_admin_token()
    headers = {"Authorization": f"Bearer {token}"}
    
    # Add some data
    client.post("/transactions/", headers=headers, json={"amount": 100, "type": "income", "category": "Gift"})
    
    response = client.get("/transactions/export/csv", headers=headers)
    assert response.status_code == 200
    assert response.headers["content-type"] == "text/csv; charset=utf-8"
    assert "ID,Amount,Type,Category,Date,Description" in response.text
    assert "Gift" in response.text

def test_csv_import():
    token = get_admin_token()
    headers = {"Authorization": f"Bearer {token}"}
    
    csv_content = "Amount,Type,Category,Date,Description\n50,expense,Transport,2026-04-05 10:00:00,Bus\n200,income,Salary,2026-04-05 11:00:00,Job"
    files = {"file": ("test.csv", csv_content, "text/csv")}
    
    response = client.post("/transactions/import/csv", headers=headers, files=files)
    assert response.status_code == 200
    assert response.json()["imported_count"] == 2
    
    # Verify imported
    resp = client.get("/transactions/", headers=headers)
    data = resp.json()
    assert any(tx["category"] == "Transport" for tx in data)
    assert any(tx["category"] == "Salary" for tx in data)
